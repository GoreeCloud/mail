// SPDX-License-Identifier: GPL-3.0-or-later
//! Dependency-free synthetic mail domain foundation. No network or message bodies. Unix fixture journal only.
#[cfg(unix)]
pub mod journal;
pub mod send;
pub mod sync;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    InvalidIdentifier,
    InvalidGeneration,
    InvalidTransition,
    DuplicateAccount,
    UnknownAccount,
    StaleCheckpoint,
    WrongGeneration,
    DuplicateMutation,
    MissingMessage,
    LimitExceeded,
}
impl std::fmt::Display for Error {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let message = match self {
            Self::InvalidIdentifier => "invalid identifier",
            Self::InvalidGeneration => "invalid generation",
            Self::InvalidTransition => "invalid transition",
            Self::DuplicateAccount => "account already exists",
            Self::UnknownAccount => "unknown account",
            Self::StaleCheckpoint => "stale checkpoint",
            Self::WrongGeneration => "provider generation mismatch",
            Self::DuplicateMutation => "duplicate mutation",
            Self::MissingMessage => "message missing",
            Self::LimitExceeded => "fixture limit exceeded",
        };
        f.write_str(message)
    }
}
impl std::error::Error for Error {}

fn valid_identifier(value: &str) -> bool {
    !value.is_empty()
        && value.len() <= 128
        && value
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'-' | b'_' | b'.' | b':' | b'@'))
}

macro_rules! identifier {
    ($name:ident) => {
        #[derive(Clone, PartialEq, Eq, PartialOrd, Ord, Hash)]
        pub struct $name(String);
        impl $name {
            pub fn new(value: &str) -> Result<Self, Error> {
                if !valid_identifier(value) {
                    return Err(Error::InvalidIdentifier);
                }
                Ok(Self(value.to_owned()))
            }
        }
        impl std::fmt::Debug for $name {
            fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
                f.write_str(concat!(stringify!($name), "([redacted])"))
            }
        }
    };
}
identifier!(AccountId);
identifier!(MessageId);
identifier!(MailboxId);

/// Opaque cursor bytes, never displayed or logged by Debug.
#[derive(Clone, PartialEq, Eq)]
pub struct Cursor(Vec<u8>);
impl Cursor {
    pub fn new(value: &[u8]) -> Result<Self, Error> {
        if value.is_empty() || value.len() > 4096 {
            return Err(Error::InvalidIdentifier);
        }
        Ok(Self(value.to_vec()))
    }
}
impl std::fmt::Debug for Cursor {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("Cursor([redacted])")
    }
}
