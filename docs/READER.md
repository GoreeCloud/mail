# Reading a message

Every message is hostile until proven otherwise. So the Mail service does not read messages itself. It hands each one to `mail-reader`, a small program beside it, and gets the answer as JSON.

> **Development.** It works and is tested. No service uses it yet.

## How it is locked in

For each message, a new process starts, locks itself in and only then reads the first byte. If a message breaks it, only that process ends. The service hears that this message can't be shown, and the original is kept.

| It can't | Because |
| --- | --- |
| Open or write a file, call anybody, start a program or a thread, or reach another process | The system ends it at the first try (seccomp). Fifteen calls are allowed, and everything else is not |
| Load new code | Memory that can be run is refused |
| Take more than 250 MB of memory, or more than 10 seconds | Fixed limits of the system, and the process that started it watches the time |
| Keep anything | There is no file, and a crash writes nothing down |

It has no keys and no settings. Put it into a network that only the Mail service can reach.

## What it gives

Subject, date, senders, receivers, message numbers for conversations, ways to leave a list, text, HTML, text made from the HTML, the first words, and all attachments with name, kind and size. The bytes of one attachment come with a second question. `reader/src/main.rs` describes the questions.

- **More than one sender line** is reported, because it can show somebody else than who was checked.
- **Nothing stays hidden.** Parts that the rules of mail would leave out are listed as attachments.
- **`missing` says what was not read:** `headers`, `parts`, `nesting` or `length`. The app has to show that. `damaged` says that a part was broken.
- **HTML comes as it is.** It is not safe to show before it has been cleaned.

## Limits

| What | Most |
| --- | --- |
| A message | 50 MB |
| Parts, and parts inside each other | 10,000, and 64 levels |
| Head | 1 MB, 20,000 fields and 50,000 addresses and other values |
| Text, and HTML | 5 MB each. More is cut |
| At the same time | 4 messages. Others wait |

## Results, December 25, 2026

`tests/reader.py` makes all messages itself.

RESULTS

It runs on Linux only. GitHub runs the same tests at every change, on x86-64 and on 64-bit ARM, and asks [osv.dev](https://osv.dev) whether a library in it has a published flaw.

## What reads the message

[mail-parser](https://github.com/stalwartlabs/mail-parser) 1.1.1, in Rust, under Apache-2.0 or MIT. See [Architecture](ARCHITECTURE.md#reading-messages-the-parser) for why. A reader written in Codi replaces it later.

| Document control | Value |
| --- | --- |
| Status | Development |
| Internal document revision | rev.1 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T23:10:42+00:00 |
