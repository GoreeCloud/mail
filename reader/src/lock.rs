//! Locks a process in: fixed limits, and only the few things that reading a message from standard input needs. This is the only
//! file that talks to the system itself. SPDX-License-Identifier: Apache-2.0
use std::io;

/// Memory for the process, beside the largest message.
const MEMORY: usize = 200_000_000;
const SECONDS: u64 = 10;

fn limit(what: libc::__rlimit_resource_t, most: u64) -> io::Result<()> {
    let l = libc::rlimit { rlim_cur: most, rlim_max: most };
    // SAFETY: `l` lives through the call, and the system only reads it.
    if unsafe { libc::setrlimit(what, &l) } == 0 { Ok(()) } else { Err(io::Error::last_os_error()) }
}
/// A crash writes nothing down.
pub fn no_core() { let _ = limit(libc::RLIMIT_CORE, 0); }

/// What stays allowed. Everything else ends the process at once.
const ALLOWED: &[libc::c_long] = &[
    libc::SYS_read, libc::SYS_write, libc::SYS_mmap, libc::SYS_munmap, libc::SYS_mremap, libc::SYS_mprotect, libc::SYS_madvise, libc::SYS_brk,
    libc::SYS_rt_sigreturn, libc::SYS_rt_sigaction, libc::SYS_rt_sigprocmask, libc::SYS_sigaltstack, libc::SYS_futex, libc::SYS_exit, libc::SYS_exit_group,
];
/// The kind of processor, as the system names it to a filter.
#[cfg(target_arch = "x86_64")]
const ARCH: u32 = 0xC000_003E;
#[cfg(target_arch = "aarch64")]
const ARCH: u32 = 0xC000_00B7;

fn filter() -> Vec<libc::sock_filter> {
    let step = |code: u32, jt: u8, jf: u8, k: u32| libc::sock_filter { code: code as u16, jt, jf, k };
    let (load, same) = (libc::BPF_LD | libc::BPF_W | libc::BPF_ABS, libc::BPF_JMP | libc::BPF_JEQ | libc::BPF_K);
    let (stop, go) = (step(libc::BPF_RET | libc::BPF_K, 0, 0, libc::SECCOMP_RET_KILL_PROCESS), step(libc::BPF_RET | libc::BPF_K, 0, 0, libc::SECCOMP_RET_ALLOW));
    // The number of a call is at 0, and the kind of processor at 4. It comes first, because the same number means something else on another one.
    let mut f = vec![step(load, 0, 0, 4), step(same, 1, 0, ARCH), stop, step(load, 0, 0, 0)];
    // No memory that can be run, neither new nor changed. What the memory may be used for is the third argument, at 32.
    for call in [libc::SYS_mmap, libc::SYS_mprotect] {
        f.extend([step(same, 0, 4, call as u32), step(load, 0, 0, 32), step(libc::BPF_JMP | libc::BPF_JSET | libc::BPF_K, 0, 1, libc::PROT_EXEC as u32), stop, step(load, 0, 0, 0)]);
    }
    for call in ALLOWED { f.extend([step(same, 0, 1, *call as u32), go]) }
    f.push(stop);
    f
}

/// From here on, there is no way back for this process.
pub fn in_place(largest: usize) -> io::Result<()> {
    limit(libc::RLIMIT_CORE, 0)?;
    limit(libc::RLIMIT_AS, (MEMORY + largest) as u64)?;
    limit(libc::RLIMIT_CPU, SECONDS)?;
    limit(libc::RLIMIT_FSIZE, 0)?;
    limit(libc::RLIMIT_NOFILE, 3)?;
    let mut f = filter();
    let p = libc::sock_fprog { len: f.len() as u16, filter: f.as_mut_ptr() };
    // SAFETY: both calls only read their arguments, and `f` lives until the end of this function.
    unsafe {
        if libc::prctl(libc::PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0 || libc::prctl(libc::PR_SET_SECCOMP, libc::SECCOMP_MODE_FILTER, &p, 0, 0) != 0 { return Err(io::Error::last_os_error()) }
    }
    Ok(())
}

/// Tries what a hostile message would try if it had taken over this process.
#[cfg(feature = "probe")]
pub fn probe(what: &str) -> std::process::ExitCode {
    let done = match what {
        "nothing" => true,
        "file" => std::fs::read("/etc/hostname").is_ok(),
        "write" => std::fs::write("/tmp/mail-reader-probe", "x").is_ok(),
        "call" => std::net::TcpStream::connect("127.0.0.1:1").is_ok(),
        "start" => std::process::Command::new("/bin/true").status().is_ok(),
        "thread" => std::thread::Builder::new().spawn(|| ()).is_ok(),
        // SAFETY: none of these touches memory of this program.
        "kill" => unsafe { libc::kill(libc::getppid(), 0) == 0 },
        "run" => unsafe { libc::mmap(std::ptr::null_mut(), 4096, libc::PROT_WRITE | libc::PROT_EXEC, libc::MAP_PRIVATE | libc::MAP_ANONYMOUS, -1, 0) != libc::MAP_FAILED },
        "memory" => {
            let mut all: Vec<Vec<u8>> = Vec::new();
            while all.len() < 1000 {
                let mut v = Vec::new();
                if v.try_reserve_exact(1_000_000).is_err() { break }
                v.resize(1_000_000, 1);
                all.push(v);
            }
            println!("{} MB", all.len());
            return std::process::ExitCode::SUCCESS;
        }
        "time" => loop { std::hint::spin_loop() },
        "crash" => panic!("asked to"),
        _ => false,
    };
    println!("{what}: {done}");
    std::process::ExitCode::SUCCESS
}
