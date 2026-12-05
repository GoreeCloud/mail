# GoreeCloud Mail

Open-source, local-first native email client and self-hosted mail workspace for personal and family use.

**Status: 0.1.0-dev.2 — executable synthetic foundation, not a connected mail client.** The Rust workspace contains an in-memory synchronization contract and a guarded submission-state model, plus a small diagnostic CLI and a Unix-only numeric synthetic checkpoint journal. No real account setup, email import, sending, production database, networking, GUI, API, MCP, deployment or installable release exists in this repository.

## Developer verification

Requires Rust 1.85 or compatible newer Rust. This first-party workspace has no external Rust dependencies. From the repository root:

```sh
cargo test --workspace --locked --offline
cargo clippy --workspace --all-targets --locked --offline -- -D warnings
cargo run --locked --offline -p gc-mail -- doctor
cargo run --locked --offline -p gc-mail -- fixture
```

The CLI accepts only help, version, doctor and synthetic fixture commands. It cannot connect to an account or send mail. In-memory checkpoint application is atomic at the fixture-model level, not durable storage or an authentication boundary. Submission acceptance is not proof of recipient delivery. The Linux-tested synthetic journal uses create-only publication and ordered replay; it is not encrypted production storage or proven power-loss recovery. See [journal contract](docs/JOURNAL.md) and [foundation contract](docs/FOUNDATION.md).

I will develop a shared Rust mail core, a React web/PWA and native Qt Quick, Kotlin/Compose and SwiftUI clients. IMAP/SMTP first; JMAP and provider-specific APIs after qualification. Planned features include unified inbox, offline sync, search, templates, snooze, scheduled send, rules, attachment management and opt-in AI. Local-only and self-hosted modes will coexist. Service and web have joint first delivery priority; mobile follows and Linux is first among desktop platforms.

No real mail data or credentials belong in this repository. See [roadmap](docs/ROADMAP.md), [planned features](docs/PLANNED%20FEATURES.md), [implemented features](docs/IMPLEMENTED%20FEATURES.md), [integrations](docs/INTEGRATIONS.md), [competitive objectives](docs/COMPETITIVE-OBJECTIVES.md), and [changelog](docs/CHANGELOGS.md).

Original GoreeCloud Mail code is licensed GPL-3.0-or-later; see [LICENSE](LICENSE). No external source has been imported. Third-party components will retain applicable notices and licenses.
