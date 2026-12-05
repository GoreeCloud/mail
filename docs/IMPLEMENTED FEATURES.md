# Implemented features

## 0.1.0-dev.1 — synthetic development foundation

- Rust workspace and dependency-free typed model; bounded identifiers and redacted debug output.
- In-memory account-scoped message/membership storage and unread counts; guarded checkpoint batch validation with atomic in-memory application, stale and generation mismatch rejection.
- Submission outcome state machine, including no retry from uncertain and pre-submission cancellation only.
- Native executable CLI: --help, --version, doctor, fixture; no real account or send support.
- 16 core contract tests and 3 CLI tests passed locally on Rust 1.85.0; format, Clippy with warnings denied and optimized build passed. Hosted CI tracked separately.

No real message bodies, durable storage, authentication, tenant authorization, provider integration, GUI, CLI mail operations, API, MCP, extension, deployment or release is implemented. This is not a qualified mail service.
