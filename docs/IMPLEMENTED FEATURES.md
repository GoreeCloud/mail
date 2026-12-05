# Implemented features

## 0.1.0-dev.2 — synthetic checkpoint persistence

- Dependency-free Rust core; typed bounded identifiers and redacted debug output.
- In-memory account-scoped message/membership storage and unread counts; guarded checkpoint batch validation with atomic in-memory application, stale and generation mismatch rejection.
- Submission outcome state machine, including no retry from uncertain and pre-submission cancellation only.
- Unix-only numeric synthetic fixture journal: exclusive writer, staged fsync, create-only publication, sequential replay, interrupted state reporting and fail-closed validation. Linux-tested; not actual mail storage, SQLite, encryption or authenticated integrity.
- Native executable CLI: --help, --version, doctor, fixture; no real account or send support.
- 33 local tests (16 core, 14 journal, 3 CLI), formatting, Clippy with warnings denied and optimized build passed on Rust 1.85.0. Hosted CI independently recorded.

No real message bodies, production durable database, authentication, tenant authorization, provider integration, GUI, CLI mail operations, API, MCP, extension, deployment or release is implemented. This is not a qualified mail service.
