// SPDX-License-Identifier: GPL-3.0-or-later
//! Model of guarded submission outcomes. No SMTP connection or outbound send exists.
use crate::Error;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum State {
    Draft,
    Queued,
    Submitting,
    Accepted,
    Uncertain,
    Failed,
    Canceled,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Event {
    Queue,
    Begin,
    AcceptedByProvider,
    DefinitivelyRejected,
    OutcomeUnknown,
    Cancel,
    ReconcileAccepted,
    ReconcileRejected,
}
#[derive(Debug)]
pub struct Submission {
    state: State,
}
impl Default for Submission {
    fn default() -> Self {
        Self {
            state: State::Draft,
        }
    }
}
impl Submission {
    pub fn state(&self) -> State {
        self.state
    }
    /// Reconciliation events require authoritative evidence in a future transport.
    /// No transition from Uncertain to Queued/Submitting is permitted.
    pub fn transition(&mut self, event: Event) -> Result<State, Error> {
        use Event::*;
        let next = match (self.state, event) {
            (State::Draft, Queue) => State::Queued,
            (State::Queued, Begin) => State::Submitting,
            (State::Draft | State::Queued, Cancel) => State::Canceled,
            (State::Submitting, AcceptedByProvider) => State::Accepted,
            (State::Submitting, DefinitivelyRejected) => State::Failed,
            (State::Submitting, OutcomeUnknown) => State::Uncertain,
            (State::Uncertain, ReconcileAccepted) => State::Accepted,
            (State::Uncertain, ReconcileRejected) => State::Failed,
            _ => return Err(Error::InvalidTransition),
        };
        self.state = next;
        Ok(next)
    }
}
