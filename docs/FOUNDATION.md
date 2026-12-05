# Rust foundation contract

Current milestone: 0.1.0-dev.2; see [synthetic journal](JOURNAL.md) for the added fixture persistence. This is a dependency-free, synthetic development preview, not a real provider adapter.

- Typed account, message, mailbox and cursor identifiers with bounded input and redacted Debug output.
- Per-account in-memory message map; a single message can have multiple memberships. The provider adapter must map protocol-specific identifiers to stable account-scoped IDs; this is not an IMAP UID implementation.
- Checkpoint batches compare current cursor and generation, reject duplicate mutations, reject missing deletion targets and commit only after validating the entire staged map. Fixture limits: 16 accounts, 10,000 messages per account, 1,000 mutations per batch, 32 mailbox memberships per message. Opaque cursors capped at 4 KiB. Immediate stale replay is rejected; arbitrary historical cursor cycles are not modeled. Generation mismatch is rejected, not resynchronized.
- Submission state transitions distinguish Draft, Queued, Submitting, Accepted, Uncertain, Failed and Canceled. An uncertain result cannot be automatically submitted again; reconciliation requires an explicit event (authoritative evidence is not implemented). Cancellation is pre-submission only. No network or sending.
- The store trusts its caller; account namespace isolation is not a tenant authorization layer. The fixture clones an account map to demonstrate atomicity; production needs durable transactions, resource limits and an independently qualified access boundary.
- CLI doctor and fixture expose no private data. Unsupported arguments fail with status 2 and are not echoed. No secret ingestion.
- Current tests use synthetic data and run without external packages. CI verifies format, lint, tests, release-profile compilation and the fixture. No installable package, official icon, signed release or production deployment.

Next: design production database storage and qualify crash recovery, provider identity/cursor reconciliation, audited MIME parsing and a bounded fake provider interface before any real IMAP/SMTP integration. Then build service/web against authorized contracts. No historical code or assets are included here.
