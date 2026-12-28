# GoreeCloud Mail

<img src="brand/app-icon.svg" alt="" width="96" height="96">

**Mail that gets to the point.**

A private, self-hosted email app for a household, on Linux, Android and the web. It works with the mail accounts you already have. No mail server is needed.

It is free and open source. There are no ads, trackers or paid features.

> **Early development.** The [code engine](docs/CODE-ENGINE.md) exists and is tested on Linux, WebAssembly and Android. The [program that reads messages](docs/READER.md) exists too. The first part of the [service](docs/SERVICE.md) can sign people in, fetch their mail and [give it to an app](docs/JMAP.md). The first app is [the web app](docs/WEB.md), for reading only. There is no release yet.

## What will set it apart

| | |
| --- | --- |
| **Codes in the list** | Copy a sign-in code from the message list, a notification or a widget, without opening the message |
| **Held-back codes** | A code is not offered when its sender cannot be proven, and Mail says why |
| **Filters you can read** | A sentence that shows what it would catch before you save it, with undo for a whole run |
| **Why is this here?** | Every message explains its filter, label, sender check and notification |
| **Made for a household** | Separate people, shared mailboxes and optional child accounts |

Labels, nested folders, conversations, snooze, send later, search, encryption and much more are in [Planned features](docs/PLANNED%20FEATURES.md).

## How it is built

| Part | Choice |
| --- | --- |
| Service, which you host | Codi, PostgreSQL, containers. It connects to IMAP and SMTP accounts |
| Android | Kotlin, Jetpack Compose |
| Linux | Qt Quick 6.12 |
| Web and PWA | React, TypeScript |

The reasons are in [Architecture](docs/ARCHITECTURE.md).

## Find your way around

- [Roadmap](docs/ROADMAP.md)
- [Planned features](docs/PLANNED%20FEATURES.md) and [implemented features](docs/IMPLEMENTED%20FEATURES.md)
- [Competitive objectives](docs/COMPETITIVE-OBJECTIVES.md) and [objectives](docs/OBJECTIVES.md)
- [Code engine](docs/CODE-ENGINE.md)
- [Reading a message](docs/READER.md)
- [The web app](docs/WEB.md)
- [The service](docs/SERVICE.md) and [what the apps get](docs/JMAP.md)
- [Filtering, sorting, grouping and snoozing](docs/ORGANIZING.md)
- [Integrations](docs/INTEGRATIONS.md)
- [Security and privacy](SECURITY.md)
- [Changelogs](docs/CHANGELOGS.md)

## Running your own

You will run Mail on your own server, with your own accounts and developer credentials. No GoreeCloud address, account or key is a default.

## License

[Apache-2.0](LICENSE) for the source and documents. The fonts in `web/fonts` are Inter and JetBrains Mono, under the SIL Open Font License. The icon in `brand/` comes from [GoreeCloud/brand-assets](https://github.com/GoreeCloud/brand-assets/tree/main/products/mail) and has no separate artwork or trademark license.

| Document control | Value |
| --- | --- |
| Status | Early development |
| Internal document revision | rev.10 |
| External document version | 1.0.0 |
| Last edited | 2026-12-28T02:03:28+00:00 |
