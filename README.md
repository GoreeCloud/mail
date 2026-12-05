# GoreeCloud Mail

Open-source, local-first native email client and self-hosted mail workspace for personal and family use.

**Status: planning only.** No installable application, mail engine, hosted service, extension or provider integration exists yet. There are no installation instructions or releases.

I will develop a shared Rust mail core, a React web/PWA and native Qt Quick, Kotlin/Compose and SwiftUI clients. IMAP/SMTP first; JMAP and provider-specific APIs after qualification. Planned features include unified inbox, offline sync, search, templates, snooze, scheduled send, rules, attachment management and opt-in AI. Local-only and self-hosted modes will coexist. The service and web application have joint first delivery priority; mobile follows and Linux is first among desktop platforms.

Security: isolate accounts, block untrusted remote content by default, protect credentials, review external transfers, and reconcile uncertain sends. Provider support, encryption and interoperability must be tested before claims. No real mail data or credentials belong in this repository.

See [roadmap](docs/ROADMAP.md), [planned features](docs/PLANNED%20FEATURES.md), [implemented features](docs/IMPLEMENTED%20FEATURES.md), [integrations](docs/INTEGRATIONS.md), [competitive objectives](docs/COMPETITIVE-OBJECTIVES.md), and [changelog](docs/CHANGELOGS.md).

Original GoreeCloud Mail code is licensed GPL-3.0-or-later; see [LICENSE](LICENSE). Third-party components will retain their applicable notices and licenses. No upstream code has been imported.
