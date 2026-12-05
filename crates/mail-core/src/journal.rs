// SPDX-License-Identifier: GPL-3.0-or-later
//! Linux/Unix synthetic fixture journal. Never use for actual mail or credentials.
//! The directory is trusted, owner-private, local storage; hostile same-UID writers
//! and filesystem power-loss semantics are outside this prototype's qualification.
use crate::sync::{Batch, Change, Message, Store};
use crate::{AccountId, Cursor, Error, MailboxId, MessageId};
use std::fs::{self, File, OpenOptions};
use std::io::{Read, Write};
use std::os::unix::fs::{DirBuilderExt, OpenOptionsExt, PermissionsExt};
use std::path::{Path, PathBuf};

const MAX_RECORDS: usize = 256;
const MAX_MUTATIONS: usize = 32;
const MAX_BYTES: usize = 256;
const HEADER: &[u8; 4] = b"GCJ1";

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Mutation {
    Upsert {
        message: u16,
        unread: bool,
        starred: bool,
        memberships: u8,
    },
    Remove {
        message: u16,
    },
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Operation {
    Register {
        account: u8,
        generation: u64,
    },
    Apply {
        account: u8,
        generation: u64,
        expected: u64,
        next: u64,
        mutations: Vec<Mutation>,
    },
}
#[derive(Debug, PartialEq, Eq)]
pub enum JournalError {
    Io,
    Busy,
    Corrupt,
    Limit,
    UnsafeDirectory,
    RecoveryRequired,
    Domain(Error),
}
impl From<Error> for JournalError {
    fn from(e: Error) -> Self {
        Self::Domain(e)
    }
}
impl std::fmt::Display for JournalError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::Io => f.write_str("fixture journal I/O failure"),
            Self::Busy => f.write_str("fixture journal already locked"),
            Self::Corrupt => f.write_str("invalid fixture journal"),
            Self::Limit => f.write_str("fixture journal limit exceeded"),
            Self::UnsafeDirectory => {
                f.write_str("fixture directory not private or not a directory")
            }
            Self::RecoveryRequired => {
                f.write_str("fixture journal requires offline reconciliation")
            }
            Self::Domain(e) => write!(f, "fixture rejected: {e}"),
        }
    }
}
impl std::error::Error for JournalError {}

fn account(n: u8) -> Result<AccountId, JournalError> {
    if n >= 16 {
        return Err(JournalError::Limit);
    }
    Ok(AccountId::new(&format!("fixture-account-{n}"))?)
}
fn message(n: u16) -> Result<MessageId, JournalError> {
    Ok(MessageId::new(&format!("fixture-message-{n}"))?)
}
fn cursor(n: u64) -> Result<Cursor, JournalError> {
    Ok(Cursor::new(&n.to_be_bytes())?)
}

fn apply(store: &mut Store, op: &Operation) -> Result<(), JournalError> {
    match op {
        Operation::Register {
            account: a,
            generation,
        } => store.register(account(*a)?, *generation)?,
        Operation::Apply {
            account: a,
            generation,
            expected,
            next,
            mutations,
        } => {
            if mutations.len() > MAX_MUTATIONS {
                return Err(JournalError::Limit);
            }
            if expected.checked_add(1) != Some(*next) {
                return Err(JournalError::Domain(Error::StaleCheckpoint));
            }
            let mut changes = Vec::with_capacity(mutations.len());
            for m in mutations {
                changes.push(match m {
                    Mutation::Upsert {
                        message: n,
                        unread,
                        starred,
                        memberships,
                    } => {
                        if *memberships == 0 {
                            return Err(JournalError::Corrupt);
                        }
                        let mailboxes = (0..8)
                            .filter(|bit| memberships & (1 << bit) != 0)
                            .map(|bit| MailboxId::new(&format!("fixture-mailbox-{bit}")))
                            .collect::<Result<_, _>>()?;
                        Change::Upsert(Message {
                            id: message(*n)?,
                            unread: *unread,
                            starred: *starred,
                            mailboxes,
                        })
                    }
                    Mutation::Remove { message: n } => Change::Remove(message(*n)?),
                });
            }
            store.apply(Batch {
                account: account(*a)?,
                generation: *generation,
                expected: if *expected == 0 {
                    None
                } else {
                    Some(cursor(*expected)?)
                },
                next: cursor(*next)?,
                changes,
            })?;
        }
    }
    Ok(())
}
fn encode(op: &Operation) -> Result<Vec<u8>, JournalError> {
    let mut out = HEADER.to_vec();
    match op {
        Operation::Register {
            account,
            generation,
        } => {
            out.extend([0, *account]);
            out.extend(generation.to_be_bytes());
        }
        Operation::Apply {
            account,
            generation,
            expected,
            next,
            mutations,
        } => {
            if mutations.len() > MAX_MUTATIONS {
                return Err(JournalError::Limit);
            }
            out.extend([1, *account]);
            out.extend(generation.to_be_bytes());
            out.extend(expected.to_be_bytes());
            out.extend(next.to_be_bytes());
            out.push(mutations.len() as u8);
            for m in mutations {
                match m {
                    Mutation::Upsert {
                        message,
                        unread,
                        starred,
                        memberships,
                    } => {
                        out.push(0);
                        out.extend(message.to_be_bytes());
                        out.push(u8::from(*unread) | (u8::from(*starred) << 1));
                        out.push(*memberships);
                    }
                    Mutation::Remove { message } => {
                        out.push(1);
                        out.extend(message.to_be_bytes());
                    }
                }
            }
        }
    }
    Ok(out)
}
fn take<const N: usize>(b: &mut &[u8]) -> Result<[u8; N], JournalError> {
    let (head, tail) = b.split_at_checked(N).ok_or(JournalError::Corrupt)?;
    *b = tail;
    head.try_into().map_err(|_| JournalError::Corrupt)
}
fn decode(mut b: &[u8]) -> Result<Operation, JournalError> {
    if take::<4>(&mut b)? != *HEADER {
        return Err(JournalError::Corrupt);
    }
    let [kind, a] = take::<2>(&mut b)?;
    let generation = u64::from_be_bytes(take(&mut b)?);
    let op = match kind {
        0 => Operation::Register {
            account: a,
            generation,
        },
        1 => {
            let expected = u64::from_be_bytes(take(&mut b)?);
            let next = u64::from_be_bytes(take(&mut b)?);
            let [count] = take::<1>(&mut b)?;
            if usize::from(count) > MAX_MUTATIONS {
                return Err(JournalError::Limit);
            }
            let mut mutations = Vec::new();
            for _ in 0..count {
                let [kind] = take::<1>(&mut b)?;
                let message = u16::from_be_bytes(take(&mut b)?);
                mutations.push(match kind {
                    0 => {
                        let [flags, memberships] = take::<2>(&mut b)?;
                        if flags > 3 || memberships == 0 {
                            return Err(JournalError::Corrupt);
                        }
                        Mutation::Upsert {
                            message,
                            unread: flags & 1 != 0,
                            starred: flags & 2 != 0,
                            memberships,
                        }
                    }
                    1 => Mutation::Remove { message },
                    _ => return Err(JournalError::Corrupt),
                });
            }
            Operation::Apply {
                account: a,
                generation,
                expected,
                next,
                mutations,
            }
        }
        _ => return Err(JournalError::Corrupt),
    };
    if !b.is_empty() {
        return Err(JournalError::Corrupt);
    }
    Ok(op)
}
fn private_directory(path: &Path) -> Result<(), JournalError> {
    let m = fs::symlink_metadata(path).map_err(|_| JournalError::Io)?;
    if !m.is_dir() || m.permissions().mode() & 0o077 != 0 {
        return Err(JournalError::UnsafeDirectory);
    }
    Ok(())
}
fn sync_directory(path: &Path) -> Result<(), JournalError> {
    File::open(path)
        .and_then(|f| f.sync_all())
        .map_err(|_| JournalError::Io)
}
fn record_name(index: usize) -> String {
    format!("{index:08}.commit")
}

pub struct Recovery {
    store: Store,
    records: usize,
    interrupted: bool,
}
impl Recovery {
    pub fn records(&self) -> usize {
        self.records
    }
    pub fn interrupted(&self) -> bool {
        self.interrupted
    }
    pub fn unread_count(&self, n: u8) -> Result<usize, JournalError> {
        Ok(self.store.unread_count(&account(n)?)?)
    }
}
/// Read committed records in sequence, ignoring staging files. Run only with the
/// writer stopped. Reports interrupted state, never clears a lock or deletes data.
pub fn recover(path: &Path) -> Result<Recovery, JournalError> {
    private_directory(path)?;
    let mut indices = Vec::new();
    let mut interrupted = false;
    for entry in fs::read_dir(path).map_err(|_| JournalError::Io)? {
        let entry = entry.map_err(|_| JournalError::Io)?;
        let name = entry.file_name();
        let name = name.to_str().ok_or(JournalError::Corrupt)?;
        if !entry.file_type().map_err(|_| JournalError::Io)?.is_file() {
            return Err(JournalError::Corrupt);
        }
        if matches!(name, "writer.lock" | ".pending") {
            interrupted = true;
            continue;
        }
        let index = name
            .strip_suffix(".commit")
            .ok_or(JournalError::Corrupt)?
            .parse::<usize>()
            .map_err(|_| JournalError::Corrupt)?;
        if index == 0 || index > MAX_RECORDS || record_name(index) != name {
            return Err(JournalError::Corrupt);
        }
        indices.push(index);
        if indices.len() > MAX_RECORDS {
            return Err(JournalError::Limit);
        }
    }
    indices.sort_unstable();
    let mut store = Store::default();
    for (i, index) in indices.iter().enumerate() {
        if *index != i + 1 {
            return Err(JournalError::Corrupt);
        }
        let p = path.join(record_name(*index));
        let m = fs::symlink_metadata(&p).map_err(|_| JournalError::Io)?;
        if !m.is_file() || m.permissions().mode() & 0o077 != 0 || m.len() > MAX_BYTES as u64 {
            return Err(JournalError::Corrupt);
        }
        let mut bytes = Vec::new();
        File::open(p)
            .map_err(|_| JournalError::Io)?
            .take((MAX_BYTES + 1) as u64)
            .read_to_end(&mut bytes)
            .map_err(|_| JournalError::Io)?;
        if bytes.len() > MAX_BYTES {
            return Err(JournalError::Corrupt);
        }
        apply(&mut store, &decode(&bytes)?).map_err(|_| JournalError::Corrupt)?;
    }
    Ok(Recovery {
        store,
        records: indices.len(),
        interrupted,
    })
}

pub struct Journal {
    path: PathBuf,
    store: Store,
    records: usize,
    poisoned: bool,
}
impl Journal {
    /// Create a new private fixture directory. Parent must already exist and be trusted.
    pub fn create(path: &Path) -> Result<Self, JournalError> {
        let mut b = fs::DirBuilder::new();
        b.mode(0o700);
        b.create(path).map_err(|_| JournalError::Io)?;
        if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
            sync_directory(parent)?;
        }
        Self::open(path)
    }
    /// Open a clean journal with exclusive create-new lock. Interrupted writes
    /// require an offline operator review; no lock stealing or automatic cleanup.
    pub fn open(path: &Path) -> Result<Self, JournalError> {
        private_directory(path)?;
        let path = path.canonicalize().map_err(|_| JournalError::Io)?;
        let lock = path.join("writer.lock");
        let file = OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(&lock)
            .map_err(|e| {
                if e.kind() == std::io::ErrorKind::AlreadyExists {
                    JournalError::Busy
                } else {
                    JournalError::Io
                }
            })?;
        // The lock is deliberately preserved on failed open: recovery is explicit.
        file.sync_all()
            .map_err(|_| JournalError::RecoveryRequired)?;
        sync_directory(&path).map_err(|_| JournalError::RecoveryRequired)?;
        if path.join(".pending").exists() {
            return Err(JournalError::RecoveryRequired);
        }
        let state = recover(&path)?;
        Ok(Self {
            path,
            store: state.store,
            records: state.records,
            poisoned: false,
        })
    }
    pub fn unread_count(&self, n: u8) -> Result<usize, JournalError> {
        if self.poisoned {
            return Err(JournalError::RecoveryRequired);
        }
        Ok(self.store.unread_count(&account(n)?)?)
    }
    pub fn records(&self) -> usize {
        self.records
    }
    /// Validate against a cloned fixture state, fsync staging, publish without
    /// overwrite using a hard link, sync directory, remove staging, sync again.
    /// Any I/O ambiguity poisons the writer; do not retry without reconciliation.
    pub fn commit(&mut self, op: Operation) -> Result<(), JournalError> {
        if self.poisoned {
            return Err(JournalError::RecoveryRequired);
        }
        if self.records >= MAX_RECORDS {
            return Err(JournalError::Limit);
        }
        let mut staged = self.store.clone();
        apply(&mut staged, &op)?;
        let bytes = encode(&op)?;
        let pending = self.path.join(".pending");
        let next = self.path.join(record_name(self.records + 1));
        let write = || -> Result<(), JournalError> {
            let mut f = OpenOptions::new()
                .write(true)
                .create_new(true)
                .mode(0o600)
                .open(&pending)
                .map_err(|_| JournalError::Io)?;
            f.write_all(&bytes)
                .and_then(|_| f.sync_all())
                .map_err(|_| JournalError::Io)?;
            fs::hard_link(&pending, &next).map_err(|_| JournalError::Io)?;
            sync_directory(&self.path)?;
            fs::remove_file(&pending).map_err(|_| JournalError::Io)?;
            sync_directory(&self.path)?;
            Ok(())
        };
        if write().is_err() {
            self.poisoned = true;
            return Err(JournalError::RecoveryRequired);
        }
        self.records += 1;
        self.store = staged;
        Ok(())
    }
}
impl Drop for Journal {
    fn drop(&mut self) {
        if !self.poisoned {
            // Best effort; a leftover lock is fail-closed.
            let _ = fs::remove_file(self.path.join("writer.lock"));
            let _ = sync_directory(&self.path);
        }
    }
}
