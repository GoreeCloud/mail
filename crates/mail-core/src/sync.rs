// SPDX-License-Identifier: GPL-3.0-or-later
//! In-memory model of atomic, account-scoped checkpoint application.
//! This is a fixture contract, not a durable provider sync implementation.
use crate::{AccountId, Cursor, Error, MailboxId, MessageId};
use std::collections::{BTreeMap, BTreeSet};

const MAX_ACCOUNTS: usize = 16;
const MAX_MESSAGES: usize = 10_000;
const MAX_CHANGES: usize = 1000;
const MAX_MEMBERSHIPS: usize = 32;

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Message {
    pub id: MessageId,
    pub unread: bool,
    pub starred: bool,
    pub mailboxes: BTreeSet<MailboxId>,
}

#[derive(Clone, Debug)]
pub enum Change {
    Upsert(Message),
    Remove(MessageId),
}

#[derive(Clone, Debug)]
pub struct Batch {
    pub account: AccountId,
    pub generation: u64,
    pub expected: Option<Cursor>,
    pub next: Cursor,
    pub changes: Vec<Change>,
}

#[derive(Clone, Default)]
struct AccountState {
    generation: u64,
    checkpoint: Option<Cursor>,
    messages: BTreeMap<MessageId, Message>,
}

#[derive(Clone, Default)]
pub struct Store {
    accounts: BTreeMap<AccountId, AccountState>,
}

impl Store {
    pub fn register(&mut self, id: AccountId, generation: u64) -> Result<(), Error> {
        if generation == 0 {
            return Err(Error::InvalidGeneration);
        }
        if self.accounts.contains_key(&id) {
            return Err(Error::DuplicateAccount);
        }
        if self.accounts.len() >= MAX_ACCOUNTS {
            return Err(Error::LimitExceeded);
        }
        self.accounts.insert(
            id,
            AccountState {
                generation,
                ..Default::default()
            },
        );
        Ok(())
    }

    pub fn checkpoint(&self, id: &AccountId) -> Result<Option<&Cursor>, Error> {
        Ok(self
            .accounts
            .get(id)
            .ok_or(Error::UnknownAccount)?
            .checkpoint
            .as_ref())
    }

    pub fn message(&self, account: &AccountId, id: &MessageId) -> Result<Option<&Message>, Error> {
        Ok(self
            .accounts
            .get(account)
            .ok_or(Error::UnknownAccount)?
            .messages
            .get(id))
    }

    pub fn unread_count(&self, account: &AccountId) -> Result<usize, Error> {
        Ok(self
            .accounts
            .get(account)
            .ok_or(Error::UnknownAccount)?
            .messages
            .values()
            .filter(|m| m.unread)
            .count())
    }

    /// Reject stale, mixed-generation or malformed batches before committing any changes.
    /// The caller is trusted fixture code; actual authorization must be enforced at the
    /// future service boundary. A generation mismatch requires a separate resync design.
    pub fn apply(&mut self, batch: Batch) -> Result<(), Error> {
        let state = self
            .accounts
            .get_mut(&batch.account)
            .ok_or(Error::UnknownAccount)?;
        if state.generation != batch.generation {
            return Err(Error::WrongGeneration);
        }
        if state.checkpoint != batch.expected || batch.expected.as_ref() == Some(&batch.next) {
            return Err(Error::StaleCheckpoint);
        }
        if batch.changes.len() > MAX_CHANGES {
            return Err(Error::LimitExceeded);
        }
        let mut seen = BTreeSet::new();
        let mut staged = state.messages.clone();
        for change in batch.changes {
            let id = match &change {
                Change::Upsert(m) => &m.id,
                Change::Remove(id) => id,
            };
            if !seen.insert(id.clone()) {
                return Err(Error::DuplicateMutation);
            }
            match change {
                Change::Upsert(m) => {
                    if m.mailboxes.len() > MAX_MEMBERSHIPS {
                        return Err(Error::LimitExceeded);
                    }
                    staged.insert(m.id.clone(), m);
                }
                Change::Remove(id) => {
                    if staged.remove(&id).is_none() {
                        return Err(Error::MissingMessage);
                    }
                }
            }
        }
        if staged.len() > MAX_MESSAGES {
            return Err(Error::LimitExceeded);
        }
        state.messages = staged;
        state.checkpoint = Some(batch.next);
        Ok(())
    }
}
