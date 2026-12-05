// SPDX-License-Identifier: GPL-3.0-or-later
#![cfg(unix)]
use gc_mail_core::journal::{recover, Journal, JournalError, Mutation, Operation};
use gc_mail_core::Error;
use std::fs;
use std::os::unix::fs::{symlink, DirBuilderExt, PermissionsExt};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};

struct Temp(PathBuf);
impl Temp {
    fn new() -> Self {
        static NEXT: AtomicUsize = AtomicUsize::new(0);
        loop {
            let p = std::env::temp_dir().join(format!(
                "gc-mail-fixture-{}-{}",
                std::process::id(),
                NEXT.fetch_add(1, Ordering::Relaxed)
            ));
            match fs::DirBuilder::new().mode(0o700).create(&p) {
                Ok(()) => return Self(p),
                Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => continue,
                Err(e) => panic!("{e}"),
            }
        }
    }
    fn path(&self) -> PathBuf {
        self.0.join("journal")
    }
}
impl Drop for Temp {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}
fn register(account: u8) -> Operation {
    Operation::Register {
        account,
        generation: 1,
    }
}
fn batch(account: u8, expected: u64, mutations: Vec<Mutation>) -> Operation {
    Operation::Apply {
        account,
        generation: 1,
        expected,
        next: expected + 1,
        mutations,
    }
}
fn upsert(message: u16) -> Mutation {
    Mutation::Upsert {
        message,
        unread: true,
        starred: false,
        memberships: 3,
    }
}
fn init(p: &Path) -> Journal {
    let mut j = Journal::create(p).unwrap();
    j.commit(register(0)).unwrap();
    j
}
#[test]
fn reopen_and_replay() {
    let t = Temp::new();
    let p = t.path();
    let mut j = init(&p);
    j.commit(register(1)).unwrap();
    j.commit(batch(0, 0, vec![upsert(1), upsert(2)])).unwrap();
    j.commit(batch(1, 0, vec![upsert(1)])).unwrap();
    assert_eq!(j.unread_count(0), Ok(2));
    drop(j);
    let r = recover(&p).unwrap();
    assert_eq!(r.records(), 4);
    assert!(!r.interrupted());
    assert_eq!(r.unread_count(1), Ok(1));
    let mut j = Journal::open(&p).unwrap();
    j.commit(batch(0, 1, vec![Mutation::Remove { message: 1 }]))
        .unwrap();
    drop(j);
    assert_eq!(recover(&p).unwrap().unread_count(0), Ok(1));
}
#[test]
fn stale_and_partial_batch_do_not_publish() {
    let t = Temp::new();
    let p = t.path();
    let mut j = init(&p);
    assert_eq!(
        j.commit(batch(
            0,
            0,
            vec![upsert(1), Mutation::Remove { message: 2 }]
        )),
        Err(JournalError::Domain(Error::MissingMessage))
    );
    assert_eq!(j.records(), 1);
    assert_eq!(j.unread_count(0), Ok(0));
    j.commit(batch(0, 0, vec![upsert(1)])).unwrap();
    assert_eq!(
        j.commit(batch(0, 0, vec![upsert(2)])),
        Err(JournalError::Domain(Error::StaleCheckpoint))
    );
    drop(j);
    assert_eq!(recover(&p).unwrap().records(), 2);
}
#[test]
fn monotonic_cursor_rejects_cycles() {
    let t = Temp::new();
    let p = t.path();
    let mut j = init(&p);
    assert_eq!(
        j.commit(Operation::Apply {
            account: 0,
            generation: 1,
            expected: 0,
            next: 5,
            mutations: vec![]
        }),
        Err(JournalError::Domain(Error::StaleCheckpoint))
    );
}
#[test]
fn exclusive_writer() {
    let t = Temp::new();
    let p = t.path();
    let j = init(&p);
    assert!(matches!(Journal::open(&p), Err(JournalError::Busy)));
    drop(j);
    assert!(Journal::open(&p).is_ok());
}
#[test]
fn interrupted_staging_is_not_committed() {
    let t = Temp::new();
    let p = t.path();
    let j = init(&p);
    drop(j);
    fs::write(p.join(".pending"), b"partial").unwrap();
    let r = recover(&p).unwrap();
    assert!(r.interrupted());
    assert_eq!(r.records(), 1);
    assert_eq!(r.unread_count(0), Ok(0));
    assert!(matches!(
        Journal::open(&p),
        Err(JournalError::RecoveryRequired)
    ));
    assert!(p.join(".pending").exists());
    assert!(p.join("writer.lock").exists());
}
#[test]
fn published_record_with_pending_is_recovered() {
    let t = Temp::new();
    let p = t.path();
    let mut j = init(&p);
    j.commit(batch(0, 0, vec![upsert(2)])).unwrap();
    drop(j);
    fs::hard_link(p.join("00000002.commit"), p.join(".pending")).unwrap();
    fs::write(p.join("writer.lock"), b"").unwrap();
    let r = recover(&p).unwrap();
    assert!(r.interrupted());
    assert_eq!(r.records(), 2);
    assert_eq!(r.unread_count(0), Ok(1));
    assert!(matches!(Journal::open(&p), Err(JournalError::Busy)));
}
#[test]
fn missing_record_fails_closed() {
    let t = Temp::new();
    let p = t.path();
    let mut j = init(&p);
    j.commit(batch(0, 0, vec![upsert(1)])).unwrap();
    drop(j);
    fs::remove_file(p.join("00000001.commit")).unwrap();
    assert!(matches!(recover(&p), Err(JournalError::Corrupt)));
}
#[test]
fn truncated_or_trailing_record_fails_closed() {
    let t = Temp::new();
    let p = t.path();
    let j = init(&p);
    drop(j);
    let f = p.join("00000001.commit");
    let original = fs::read(&f).unwrap();
    fs::write(&f, &original[..original.len() - 1]).unwrap();
    assert!(matches!(recover(&p), Err(JournalError::Corrupt)));
    let mut extra = original;
    extra.push(0);
    fs::write(&f, extra).unwrap();
    assert!(matches!(recover(&p), Err(JournalError::Corrupt)));
}
#[test]
fn invalid_record_kind_and_large_input() {
    let t = Temp::new();
    let p = t.path();
    let j = init(&p);
    drop(j);
    let f = p.join("00000001.commit");
    let mut b = fs::read(&f).unwrap();
    b[4] = 99;
    fs::write(&f, b).unwrap();
    assert!(matches!(recover(&p), Err(JournalError::Corrupt)));
    fs::write(&f, vec![0; 257]).unwrap();
    assert!(matches!(recover(&p), Err(JournalError::Corrupt)));
}
#[test]
fn refuses_public_and_symlink_directory() {
    let t = Temp::new();
    let p = t.path();
    fs::create_dir(&p).unwrap();
    fs::set_permissions(&p, fs::Permissions::from_mode(0o755)).unwrap();
    assert!(matches!(
        Journal::open(&p),
        Err(JournalError::UnsafeDirectory)
    ));
    fs::set_permissions(&p, fs::Permissions::from_mode(0o700)).unwrap();
    let s = t.0.join("link");
    symlink(&p, &s).unwrap();
    assert!(matches!(
        Journal::open(&s),
        Err(JournalError::UnsafeDirectory)
    ));
}
#[test]
fn rejects_record_symlink_and_unknown_files() {
    let t = Temp::new();
    let p = t.path();
    let j = init(&p);
    drop(j);
    let f = p.join("00000001.commit");
    let original = t.0.join("original");
    fs::rename(&f, &original).unwrap();
    symlink(&original, &f).unwrap();
    assert!(matches!(recover(&p), Err(JournalError::Corrupt)));
    fs::remove_file(&f).unwrap();
    fs::rename(&original, &f).unwrap();
    fs::write(p.join("unknown"), b"").unwrap();
    assert!(matches!(recover(&p), Err(JournalError::Corrupt)));
}
#[test]
fn publication_conflict_poisoned_and_does_not_overwrite() {
    let t = Temp::new();
    let p = t.path();
    let mut j = init(&p);
    let f = p.join("00000002.commit");
    fs::write(&f, b"sentinel").unwrap();
    assert_eq!(
        j.commit(batch(0, 0, vec![upsert(1)])),
        Err(JournalError::RecoveryRequired)
    );
    assert_eq!(fs::read(&f).unwrap(), b"sentinel");
    assert_eq!(j.unread_count(0), Err(JournalError::RecoveryRequired));
    drop(j);
    assert!(p.join("writer.lock").exists());
    assert!(p.join(".pending").exists());
}
#[test]
fn fixed_fixture_bounds() {
    let t = Temp::new();
    let p = t.path();
    let mut j = init(&p);
    assert_eq!(j.commit(register(16)), Err(JournalError::Limit));
    assert_eq!(
        j.commit(batch(0, 0, (0..33).map(upsert).collect())),
        Err(JournalError::Limit)
    );
    assert_eq!(j.records(), 1);
    for n in 0..255 {
        j.commit(batch(0, n, vec![])).unwrap();
    }
    assert_eq!(j.commit(batch(0, 255, vec![])), Err(JournalError::Limit));
    drop(j);
    assert_eq!(recover(&p).unwrap().records(), 256);
}
#[test]
fn owner_only_records() {
    let t = Temp::new();
    let p = t.path();
    let j = init(&p);
    drop(j);
    assert_eq!(fs::metadata(&p).unwrap().permissions().mode() & 0o077, 0);
    assert_eq!(
        fs::metadata(p.join("00000001.commit"))
            .unwrap()
            .permissions()
            .mode()
            & 0o077,
        0
    );
}
