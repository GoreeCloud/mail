// SPDX-License-Identifier: GPL-3.0-or-later
use gc_mail_core::send::{Event, State, Submission};
use gc_mail_core::sync::{Batch, Change, Message, Store};
use gc_mail_core::{AccountId, Cursor, MailboxId, MessageId};
use std::process::ExitCode;

fn fixture() -> Result<(), gc_mail_core::Error> {
    let a = AccountId::new("fixture-account")?;
    let b = AccountId::new("other-fixture")?;
    let mut store = Store::default();
    store.register(a.clone(), 1)?;
    store.register(b.clone(), 1)?;
    store.apply(Batch {
        account: a.clone(),
        generation: 1,
        expected: None,
        next: Cursor::new(b"fixture-cursor")?,
        changes: vec![Change::Upsert(Message {
            id: MessageId::new("fixture-message")?,
            unread: true,
            starred: false,
            mailboxes: [MailboxId::new("inbox")?].into(),
        })],
    })?;
    let mut send = Submission::default();
    send.transition(Event::Queue)?;
    send.transition(Event::Begin)?;
    send.transition(Event::OutcomeUnknown)?;
    if store.unread_count(&a)? != 1
        || store.unread_count(&b)? != 0
        || send.state() != State::Uncertain
        || send.transition(Event::Begin).is_ok()
    {
        return Err(gc_mail_core::Error::InvalidTransition);
    }
    println!("Synthetic fixture passed: account-scoped unread counts; ambiguous submission retry blocked.");
    Ok(())
}

fn main() -> ExitCode {
    let mut args = std::env::args_os().skip(1);
    let first = args.next();
    if args.next().is_some() {
        eprintln!("Unsupported arguments. Use gc-mail --help.");
        return ExitCode::from(2);
    }
    match first.as_deref().and_then(|s| s.to_str()) {
        None if first.is_none() => {
            println!("gc-mail (development fixture only)\nUsage: gc-mail --help | --version | doctor | fixture");
            ExitCode::SUCCESS
        }
        Some("--help") => {
            println!("gc-mail (development fixture only)\nUsage: gc-mail --help | --version | doctor | fixture\nNo real accounts, files, network or sending.");
            ExitCode::SUCCESS
        }
        Some("--version") => {
            println!("gc-mail {}", env!("CARGO_PKG_VERSION"));
            ExitCode::SUCCESS
        }
        Some("doctor") => {
            println!("mail-core: fixture only\nnetwork: not implemented\nstorage: CLI in-memory only; Unix synthetic journal library available\nsend: state model only\nprovider credentials: not accepted");
            ExitCode::SUCCESS
        }
        Some("fixture") => match fixture() {
            Ok(()) => ExitCode::SUCCESS,
            Err(e) => {
                eprintln!("Fixture failed: {e}");
                ExitCode::FAILURE
            }
        },
        _ => {
            eprintln!("Unsupported arguments. Use gc-mail --help.");
            ExitCode::from(2)
        }
    }
}
