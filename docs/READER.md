# Reading a message

Every message is hostile until proven otherwise. So the Mail service does not read messages itself. It hands each one to `mail-reader`, a small program beside it, and gets the answer as JSON.

> **Development.** It works and is tested. The [service](SERVICE.md#fetching-mail) uses it for every message that it fetches, and for [pictures of senders](#pictures).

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

## Pictures

A website and its icon are as hostile as a message, so they are read here, too, in a locked process for each one. It can't do more than the one for a message.

- **The page:** it lists up to six icons, the best first. Nothing in the page runs.
- **The picture:** PNG, JPEG, GIF, WebP, BMP and ICO. It is drawn again as a PNG of 128 by 128 pixels, and nothing else that was in the file is left. A dark sign gets a white ground, and a white one a dark ground.
- **Left out:** SVG, because it can hold programs, and pictures with less than 32 or more than 4,096 pixels on a side.

For each message, `home` names the domain that somebody owns, such as `shop.co.uk` for `news.shop.co.uk`. That comes from the [Public Suffix List](https://publicsuffix.org).

## Limits

| What | Most |
| --- | --- |
| A page, and a picture | 3 MB and 2 MB from the service |
| A message | 50 MB |
| Parts, and parts inside each other | 10,000, and 64 levels |
| Head | 1 MB, 20,000 fields and 50,000 addresses and other values |
| Text, and HTML | 5 MB each. More is cut |
| At the same time | 4 messages. Others wait |

## Results, January 1, 2027

`tests/reader.py` makes all messages itself.

| Test | Result |
| --- | --- |
| 1,000 random messages in 12 alphabets, also next to Python's reader | All read as they were written, attachments included |
| 17 hostile messages, such as 20,000 parts inside each other, a million addresses or 50 MB of base64 | All answered in under half a second each, and marked where something was left out |
| 10,000 messages damaged at random, twelve at a time | No crash |
| 10 attempts to break out, as if a message had taken over the process: files, network, programs, threads, other processes, memory to run code in, a crash, all memory, all time | All stopped, and the next message was read |
| 3,000 pictures damaged at random, in six kinds, and hostile ones, such as a small file that claims to be huge | No crash. Each was drawn or refused |

The times are from the home server and only a rough guide. The same assistant wrote the program and the tests, so this is not an independent check.

It runs on Linux only. GitHub runs the same tests at every change, on x86-64 and on 64-bit ARM, and asks [osv.dev](https://osv.dev) whether a library in it has a published flaw.

## What reads the message

[mail-parser](https://github.com/stalwartlabs/mail-parser) 1.1.1, in Rust, under Apache-2.0 or MIT. See [Architecture](ARCHITECTURE.md#reading-messages-the-parser) for why. A reader written in Codi replaces it later.

Pictures are read by [image](https://github.com/image-rs/image) 0.25, under Apache-2.0 or MIT. The domain that somebody owns is found by [psl](https://github.com/addr-rs/psl) 2, under the same licenses. The list inside it is under MPL-2.0.

| Document control | Value |
| --- | --- |
| Status | Development |
| Internal document revision | rev.3 |
| External document version | 1.0.0 |
| Last edited | 2027-01-02T01:46:56+00:00 |
