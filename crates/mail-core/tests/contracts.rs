// SPDX-License-Identifier: GPL-3.0-or-later
use gc_mail_core::send::{Event, State, Submission};
use gc_mail_core::sync::{Batch, Change, Message, Store};
use gc_mail_core::{AccountId, Cursor, Error, MailboxId, MessageId};

fn account(s: &str) -> AccountId {
    AccountId::new(s).unwrap()
}
fn id(s: &str) -> MessageId {
    MessageId::new(s).unwrap()
}
fn cursor(s: &str) -> Cursor {
    Cursor::new(s.as_bytes()).unwrap()
}
fn message(s: &str, unread: bool) -> Message {
    Message {
        id: id(s),
        unread,
        starred: false,
        mailboxes: [MailboxId::new("inbox").unwrap()].into(),
    }
}
fn batch(a: &AccountId, expected: Option<&str>, next: &str, changes: Vec<Change>) -> Batch {
    Batch {
        account: a.clone(),
        generation: 1,
        expected: expected.map(cursor),
        next: cursor(next),
        changes,
    }
}
#[test]
fn identifiers_and_cursors_are_bounded_and_redacted() {
    assert_eq!(AccountId::new(""), Err(Error::InvalidIdentifier));
    assert_eq!(MessageId::new("a\nb"), Err(Error::InvalidIdentifier));
    assert_eq!(
        MailboxId::new(&"x".repeat(129)),
        Err(Error::InvalidIdentifier)
    );
    assert_eq!(Cursor::new(&[]), Err(Error::InvalidIdentifier));
    assert_eq!(Cursor::new(&vec![0; 4097]), Err(Error::InvalidIdentifier));
    assert!(!format!("{:?}", cursor("fixture-secret")).contains("fixture-secret"));
    assert!(!format!("{:?}", account("fixture-secret")).contains("fixture-secret"));
}
#[test]
fn duplicate_accounts_and_invalid_generations_rejected() {
    let mut s = Store::default();
    let a = account("a");
    assert_eq!(s.register(a.clone(), 0), Err(Error::InvalidGeneration));
    s.register(a.clone(), 1).unwrap();
    assert_eq!(s.register(a, 1), Err(Error::DuplicateAccount));
}
#[test]
fn account_scope_and_membership_no_duplicate() {
    let mut s = Store::default();
    let a = account("a");
    let b = account("b");
    s.register(a.clone(), 1).unwrap();
    s.register(b.clone(), 1).unwrap();
    let mut m = message("shared-id", true);
    m.mailboxes.insert(MailboxId::new("label").unwrap());
    s.apply(batch(&a, None, "1", vec![Change::Upsert(m)]))
        .unwrap();
    assert_eq!(s.unread_count(&a), Ok(1));
    assert_eq!(s.unread_count(&b), Ok(0));
    assert!(s.message(&b, &id("shared-id")).unwrap().is_none());
    s.apply(batch(
        &b,
        None,
        "2",
        vec![Change::Upsert(message("shared-id", false))],
    ))
    .unwrap();
    assert_eq!(s.unread_count(&b), Ok(0));
    assert_eq!(
        s.message(&a, &id("shared-id"))
            .unwrap()
            .unwrap()
            .mailboxes
            .len(),
        2
    );
}
#[test]
fn unknown_account_denied() {
    let mut s = Store::default();
    let a = account("a");
    assert_eq!(
        s.apply(batch(&a, None, "1", vec![])),
        Err(Error::UnknownAccount)
    );
    assert_eq!(s.unread_count(&a), Err(Error::UnknownAccount));
}
#[test]
fn stale_checkpoint_and_replay_denied() {
    let mut s = Store::default();
    let a = account("a");
    s.register(a.clone(), 1).unwrap();
    let b = batch(&a, None, "1", vec![Change::Upsert(message("m", true))]);
    s.apply(b.clone()).unwrap();
    assert_eq!(s.apply(b), Err(Error::StaleCheckpoint));
    assert_eq!(
        s.apply(batch(&a, Some("1"), "1", vec![])),
        Err(Error::StaleCheckpoint)
    );
    assert_eq!(s.checkpoint(&a).unwrap(), Some(&cursor("1")));
}
#[test]
fn wrong_generation_denied_without_mutation() {
    let mut s = Store::default();
    let a = account("a");
    s.register(a.clone(), 2).unwrap();
    assert_eq!(
        s.apply(batch(
            &a,
            None,
            "1",
            vec![Change::Upsert(message("m", true))]
        )),
        Err(Error::WrongGeneration)
    );
    assert_eq!(s.unread_count(&a), Ok(0));
    assert_eq!(s.checkpoint(&a), Ok(None));
}
#[test]
fn partial_batch_failure_is_atomic() {
    let mut s = Store::default();
    let a = account("a");
    s.register(a.clone(), 1).unwrap();
    let r = s.apply(batch(
        &a,
        None,
        "1",
        vec![
            Change::Upsert(message("m", true)),
            Change::Remove(id("missing")),
        ],
    ));
    assert_eq!(r, Err(Error::MissingMessage));
    assert_eq!(s.checkpoint(&a), Ok(None));
    assert_eq!(s.unread_count(&a), Ok(0));
}
#[test]
fn conflicting_batch_mutations_denied() {
    let mut s = Store::default();
    let a = account("a");
    s.register(a.clone(), 1).unwrap();
    assert_eq!(
        s.apply(batch(
            &a,
            None,
            "1",
            vec![Change::Upsert(message("m", true)), Change::Remove(id("m"))]
        )),
        Err(Error::DuplicateMutation)
    );
    assert_eq!(s.checkpoint(&a), Ok(None));
}
#[test]
fn successful_update_and_remove() {
    let mut s = Store::default();
    let a = account("a");
    s.register(a.clone(), 1).unwrap();
    s.apply(batch(
        &a,
        None,
        "1",
        vec![Change::Upsert(message("m", true))],
    ))
    .unwrap();
    s.apply(batch(
        &a,
        Some("1"),
        "2",
        vec![Change::Upsert(message("m", false))],
    ))
    .unwrap();
    assert_eq!(s.unread_count(&a), Ok(0));
    s.apply(batch(&a, Some("2"), "3", vec![Change::Remove(id("m"))]))
        .unwrap();
    assert!(s.message(&a, &id("m")).unwrap().is_none());
}
#[test]
fn batch_and_membership_limits() {
    let mut s = Store::default();
    let a = account("a");
    s.register(a.clone(), 1).unwrap();
    let changes = (0..1001)
        .map(|n| Change::Upsert(message(&format!("m{n}"), true)))
        .collect();
    assert_eq!(
        s.apply(batch(&a, None, "1", changes)),
        Err(Error::LimitExceeded)
    );
    let mut m = message("m", true);
    for n in 0..33 {
        m.mailboxes
            .insert(MailboxId::new(&format!("f{n}")).unwrap());
    }
    assert_eq!(
        s.apply(batch(&a, None, "1", vec![Change::Upsert(m)])),
        Err(Error::LimitExceeded)
    );
    assert_eq!(s.checkpoint(&a), Ok(None));
}
#[test]
fn account_limit() {
    let mut s = Store::default();
    for i in 0..16 {
        s.register(account(&format!("a{i}")), 1).unwrap();
    }
    assert_eq!(s.register(account("extra"), 1), Err(Error::LimitExceeded));
}
#[test]
fn message_limit_atomic() {
    let mut s = Store::default();
    let a = account("a");
    s.register(a.clone(), 1).unwrap();
    for n in 0..10 {
        let before = (n > 0).then(|| format!("c{}", n - 1));
        let changes = (0..1000)
            .map(|m| Change::Upsert(message(&format!("m{}", n * 1000 + m), true)))
            .collect();
        s.apply(batch(&a, before.as_deref(), &format!("c{n}"), changes))
            .unwrap();
    }
    assert_eq!(
        s.apply(batch(
            &a,
            Some("c9"),
            "overflow",
            vec![Change::Upsert(message("extra", true))]
        )),
        Err(Error::LimitExceeded)
    );
    assert_eq!(s.unread_count(&a), Ok(10000));
    assert_eq!(s.checkpoint(&a).unwrap(), Some(&cursor("c9")));
}
#[test]
fn send_acceptance_is_terminal() {
    let mut s = Submission::default();
    assert_eq!(s.transition(Event::Begin), Err(Error::InvalidTransition));
    assert_eq!(s.transition(Event::Queue), Ok(State::Queued));
    assert_eq!(s.transition(Event::Begin), Ok(State::Submitting));
    assert_eq!(s.transition(Event::AcceptedByProvider), Ok(State::Accepted));
    assert_eq!(s.transition(Event::Queue), Err(Error::InvalidTransition));
}
#[test]
fn uncertain_cannot_retry_or_cancel() {
    let mut s = Submission::default();
    s.transition(Event::Queue).unwrap();
    s.transition(Event::Begin).unwrap();
    s.transition(Event::OutcomeUnknown).unwrap();
    for e in [
        Event::Queue,
        Event::Begin,
        Event::Cancel,
        Event::AcceptedByProvider,
    ] {
        assert_eq!(s.transition(e), Err(Error::InvalidTransition));
    }
    assert_eq!(s.state(), State::Uncertain);
    assert_eq!(s.transition(Event::ReconcileAccepted), Ok(State::Accepted));
}
#[test]
fn uncertain_rejected_terminal() {
    let mut s = Submission::default();
    s.transition(Event::Queue).unwrap();
    s.transition(Event::Begin).unwrap();
    s.transition(Event::OutcomeUnknown).unwrap();
    assert_eq!(s.transition(Event::ReconcileRejected), Ok(State::Failed));
    assert_eq!(s.transition(Event::Queue), Err(Error::InvalidTransition));
}
#[test]
fn cancel_only_before_submission() {
    let mut s = Submission::default();
    s.transition(Event::Queue).unwrap();
    assert_eq!(s.transition(Event::Cancel), Ok(State::Canceled));
    assert_eq!(s.transition(Event::Begin), Err(Error::InvalidTransition));
    let mut t = Submission::default();
    t.transition(Event::Queue).unwrap();
    t.transition(Event::Begin).unwrap();
    assert_eq!(t.transition(Event::Cancel), Err(Error::InvalidTransition));
    assert_eq!(t.transition(Event::DefinitivelyRejected), Ok(State::Failed));
}
