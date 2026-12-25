//! Reads mail messages for the Mail service. A message is hostile until proven otherwise, so each one is read by a new process
//! that can't open files, call anybody or start anything, and that has fixed limits. If a message breaks it, only that process
//! ends, and the answer says so. SPDX-License-Identifier: Apache-2.0
//!
//!     mail-reader ADDRESS:PORT      waits for the service. Only for a network that nobody else can reach
//!     mail-reader one               reads one question from standard input. The first form starts this one
//!
//! A question is one line and then the bytes of the message: `message LENGTH` or `part NUMBER LENGTH`.
//! The answer to the first is JSON. The answer to the second is `ok LENGTH`, a new line and the decoded bytes, or `no REASON`.
mod lock;
mod message;

use std::io::{self, BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::process::{Command, ExitCode, Stdio};
use std::sync::{Arc, Condvar, Mutex, MutexGuard};
use std::time::{Duration, Instant};

/// The largest message, in bytes.
pub const LARGEST: usize = 50_000_000;
/// How long one message may take, and how long the service may take to hand it over.
const TIME: Duration = Duration::from_secs(10);
const HANDOVER: Duration = Duration::from_secs(60);
/// How many messages are read at the same time. The others wait.
const AT_ONCE: usize = 4;
/// How many may wait. The service asks for a few at a time, so more would be a mistake, and is turned away.
const WAITING: usize = 64;
/// The most that a locked process may answer. A decoded part is never larger than its message.
const ANSWER: u64 = 64_000_000;

#[derive(Debug, PartialEq)]
enum Question {
    Message(usize),
    Part(u32, usize),
}
fn question(line: &str) -> Option<Question> {
    let number = |t: &str| if t.is_empty() || t.len() > 9 || !t.bytes().all(|b| b.is_ascii_digit()) { None } else { t.parse::<usize>().ok() };
    let words: Vec<&str> = line.strip_suffix('\n')?.split(' ').collect();
    let q = match words[..] {
        ["message", n] => Question::Message(number(n)?),
        ["part", p, n] => Question::Part(u32::try_from(number(p)?).ok()?, number(n)?),
        _ => return None,
    };
    (q.length() <= LARGEST).then_some(q)
}
impl Question {
    fn length(&self) -> usize {
        match self { Question::Message(n) | Question::Part(_, n) => *n }
    }
    fn line(&self) -> String {
        match self { Question::Message(n) => format!("message {n}\n"), Question::Part(p, n) => format!("part {p} {n}\n") }
    }
    /// The answer when a message could not be read.
    fn sorry(&self, why: &str) -> Vec<u8> {
        match self { Question::Message(_) => format!("{{\"error\":\"{why}\"}}"), Question::Part(..) => format!("no {why}\n") }.into_bytes()
    }
}
fn first_line(from: &mut impl BufRead) -> io::Result<String> {
    let mut line = String::new();
    from.take(40).read_line(&mut line)?;
    Ok(line)
}

/// The locked process. It locks itself in before it reads anything.
fn one() -> ExitCode {
    if lock::in_place(LARGEST).is_err() { return ExitCode::from(3) }
    let mut from = BufReader::new(io::stdin().lock());
    let Some(q) = first_line(&mut from).ok().and_then(|l| question(&l)) else { return ExitCode::from(2) };
    let mut raw = Vec::with_capacity(q.length());
    if from.take(q.length() as u64).read_to_end(&mut raw).is_err() || raw.len() != q.length() { return ExitCode::from(2) }
    #[cfg(feature = "probe")]
    if let Some(what) = raw.strip_prefix(b"PROBE ") { return lock::probe(std::str::from_utf8(what).unwrap_or("")) }
    let answer = match q {
        Question::Message(_) => message::read(&raw).into_bytes(),
        Question::Part(n, _) => match message::part(&raw, n) {
            Some(data) => [format!("ok {}\n", data.len()).as_bytes(), &data].concat(),
            None => q.sorry("missing"),
        },
    };
    let mut to = io::stdout().lock();
    if to.write_all(&answer).and_then(|_| to.flush()).is_ok() { ExitCode::SUCCESS } else { ExitCode::from(4) }
}

/// Hands a message to a new locked process, and gives its answer. Whatever happens to that process, there is an answer.
fn ask(q: &Question, raw: Vec<u8>) -> Vec<u8> {
    let start = Instant::now();
    let Ok(program) = std::env::current_exe() else { return q.sorry("unavailable") };
    let Ok(mut child) = Command::new(program).arg("one").env_clear().stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn() else { return q.sorry("unavailable") };
    let (Some(mut to), Some(from)) = (child.stdin.take(), child.stdout.take()) else { return q.sorry("unavailable") };
    let line = q.line();
    // If the process ends early, writing fails. What counts is how it ended.
    let writer = std::thread::spawn(move || { let _ = to.write_all(line.as_bytes()).and_then(|_| to.write_all(&raw)); });
    let reader = std::thread::spawn(move || {
        let mut out = Vec::new();
        from.take(ANSWER + 1).read_to_end(&mut out).map(|_| out).unwrap_or_default()
    });
    let ended = loop {
        match child.try_wait() {
            Ok(Some(status)) => break Some(status),
            Ok(None) if start.elapsed() < TIME => std::thread::sleep(Duration::from_millis(if start.elapsed().as_millis() < 50 { 1 } else { 10 })),
            _ => {
                let _ = child.kill();
                let _ = child.wait();
                break None;
            }
        }
    };
    let _ = writer.join();
    let out = reader.join().unwrap_or_default();
    match ended {
        None => q.sorry("time"),
        Some(s) if s.success() && !out.is_empty() && out.len() as u64 <= ANSWER => out,
        Some(_) => q.sorry("stopped"),
    }
}

/// Counts who is in, and lets the others wait. A place is given back in every case.
struct Gate { taken: Mutex<usize>, sign: Condvar }
struct Place<'a>(&'a Gate);
impl Gate {
    fn new() -> Gate { Gate { taken: Mutex::new(0), sign: Condvar::new() } }
    fn count(&self) -> MutexGuard<'_, usize> { self.taken.lock().unwrap_or_else(|e| e.into_inner()) }
    fn enter(&self, most: usize) -> Place<'_> {
        let mut n = self.sign.wait_while(self.count(), |n| *n >= most).unwrap_or_else(|e| e.into_inner());
        *n += 1;
        Place(self)
    }
    fn try_enter(&self, most: usize) -> bool {
        let mut n = self.count();
        let free = *n < most;
        *n += usize::from(free);
        free
    }
}
impl Drop for Place<'_> {
    fn drop(&mut self) {
        *self.0.count() -= 1;
        self.0.sign.notify_one();
    }
}

fn serve(c: &TcpStream, gate: &Gate) -> io::Result<()> {
    c.set_read_timeout(Some(HANDOVER))?;
    c.set_write_timeout(Some(HANDOVER))?;
    let mut to = c;
    // Memory is only taken for a message whose turn it is.
    let _place = gate.enter(AT_ONCE);
    let mut from = BufReader::new(c);
    let Some(q) = question(&first_line(&mut from)?) else { return to.write_all(b"no question\n") };
    let mut raw = Vec::with_capacity(q.length());
    from.take(q.length() as u64).read_to_end(&mut raw)?;
    if raw.len() != q.length() { return Ok(()) }
    to.write_all(&ask(&q, raw))
}

fn main() -> ExitCode {
    let word = std::env::args().nth(1).unwrap_or_default();
    if word == "one" { return one() }
    let Ok(listener) = TcpListener::bind(&word) else {
        eprintln!("usage: mail-reader ADDRESS:PORT");
        return ExitCode::from(2);
    };
    // Nothing of a message may stay behind in a file.
    lock::no_core();
    if let Ok(at) = listener.local_addr() {
        println!("ready on {at}");
        let _ = io::stdout().flush();
    }
    let (gate, waiting) = (Arc::new(Gate::new()), Arc::new(Gate::new()));
    for c in listener.incoming() {
        let Ok(c) = c else {
            std::thread::sleep(Duration::from_millis(10));
            continue;
        };
        if !waiting.try_enter(WAITING) { continue }
        let (gate, waiting) = (gate.clone(), waiting.clone());
        std::thread::spawn(move || {
            let _place = Place(&waiting);
            let _ = serve(&c, &gate);
        });
    }
    ExitCode::SUCCESS
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn questions() {
        assert_eq!(question("message 12\n"), Some(Question::Message(12)));
        assert_eq!(question("part 3 12\n"), Some(Question::Part(3, 12)));
        assert_eq!(question("message 50000000\n"), Some(Question::Message(LARGEST)));
        for bad in ["", "\n", "message\n", "message 12", "message -1\n", "message +1\n", "message 1 2\n", "message 50000001\n", "message 99999999999999999999\n", "part 1\n", "message  1\n", "message 1\r\n", "MESSAGE 1\n"] {
            assert_eq!(question(bad), None, "{bad:?}");
        }
    }
}
