# Synthetic checkpoint journal

Version 0.1.0-dev.2. Linux-tested Unix-only library; no real accounts, message content, credentials, encryption, database or provider connections.

The GCJ1 fixed-size-bounded record contract accepts numeric fixture account (0–15), generation, message IDs and up to 32 mutations with up to eight mailbox bits. A fixture cursor advances monotonically by one per account. The journal permits 256 committed records. Replaying a contiguous sequence reconstructs account-scoped message state. Validation is staged against a cloned in-memory model before publication. No user email or arbitrary identifiers can be supplied to this journal API.

On a trusted owner-private local directory, the writer creates an exclusive lock, writes a create-new pending file, syncs its bytes, publishes using a no-overwrite hard link to the next numbered record, syncs the directory, removes staging and syncs again. An I/O ambiguity poisons the writer and leaves the lock/staging for operator reconciliation. A clean close removes the lock best-effort. Offline recover reads committed records and reports pending/lock presence without deleting anything. It refuses malformed records, gaps, extra bytes, unknown names, symlink records and publicly accessible record files. Reopening a locked or interrupted journal fails closed.

This is a **synthetic crash-state model**, not verified physical power-loss recovery, durable SMTP send tracking or production persistence. Actual power interruption, storage rollback/tamper detection (including disappearance of the last record), cryptographic integrity, filesystem portability, hostile same-UID modification, tenant authorization, compaction and stale-lock recovery tooling are not qualified. A private trusted parent and local filesystem with supported hard links/fsync are assumed. Tests simulate interrupted file layouts and publication conflicts; they do not prove actual hardware durability.

Production storage remains planned as audited SQLite/PostgreSQL, with encrypted content, atomic cursor commits, integrity/recovery tests and tenant authorization. SQLite development dependency was unavailable on the local laptop; no unreviewed dependencies were imported. CLI fixture remains in-memory only; the journal is exercised through library tests.

Local verification: Rust 1.85.0, formatting, Clippy, 33 tests (14 new journal tests, 16 prior core tests, 3 CLI tests), optimized build and fixture passed. CI verifies the same test suite. No release, installation or deployment.
