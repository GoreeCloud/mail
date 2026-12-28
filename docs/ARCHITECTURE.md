# Architecture

> Mostly planned. The [service](SERVICE.md), the [program that reads messages](READER.md) and the [web app](WEB.md) exist in their first parts.

## Two parts

Mail is a service that I host, and three apps that talk to it. A web page cannot open an IMAP or SMTP connection, so the web app needs a service in any case. One service also gives every device the same filters, keeps provider passwords in one protected place, and lets phones receive mail without holding several IMAP connections open.

```text
Linux app (Qt Quick)  ─┐
Android app (Compose) ─┼─ HTTPS, JMAP ─ Mail service ─┬─ IMAP and SMTP: Gmail, Outlook.com, others
Web app and PWA       ─┘                              ├─ PostgreSQL and encrypted message store
                                                      └─ Later: my own mail server
```

The apps and the service speak JMAP ([RFC 8620](https://www.rfc-editor.org/rfc/rfc8620), [RFC 8621](https://www.rfc-editor.org/rfc/rfc8621)). It already covers changes, labels, search, sending and push. A future mail server that speaks JMAP can be added as another account type without rewriting the apps.

The service exists in its first parts, see [The service](SERVICE.md) and [What the apps get](JMAP.md).

## Stack

| Part | Choice | Reason |
| --- | --- | --- |
| Service | Codi, PostgreSQL, containers | First-party language. Its roadmap lists encrypted connections, web services and PostgreSQL as done |
| Shared library | Codi | Codes, sender checks and filters, written once. The GoreeMark parser already runs from one Codi source on Android, web and Linux |
| Android | Kotlin, Jetpack Compose, Material 3 Expressive | GoreeCloud's Android standard |
| Linux | Qt Quick 6.12.0, with Qt WebEngine for message bodies | Approved framework, and the first with a GoreeCloud window adapter |
| Web and PWA | React, TypeScript, GoreeCloud UI | Approved framework, and the one planned for Contacts |
| Offline storage | SQLite on Android and Linux, IndexedDB on the web | Recent mail, drafts and the outbox. The web app keeps no mail yet |

**The main risk:** Codi has no mail libraries. IMAP and SMTP are text protocols that I can write in Codi. IMAP is written. MIME, the format of a message, is where hostile input arrives. If Codi blocks a phase, the gap goes into Codi's planned features, and another language covers it only until then.

## Reading messages: the parser

**Decided December 25, 2026:** the open-source library [mail-parser](https://github.com/stalwartlabs/mail-parser), in a small program of its own beside the Mail service. A parser written in Codi replaces it later. The program exists, see [Reading a message](READER.md).

**Correction:** an earlier version of this page said that the parser would connect “through Codi's C interface”. That was wrong. Other languages can call Codi, but [Codi cannot call C code yet](https://github.com/GoreeCloud/codi/blob/main/docs/LIBRARIES.md). A separate program is also safer: it has no network, no keys and a fixed limit on memory and time, so a hostile message can stop only that program.

**Why this one:** on December 25, 2026, version 1.1.0 read 13 synthetic messages, 12 of them hostile, such as 20,000 parts inside each other or a million addresses. It finished all of them and never used more than 22 MB. It is licensed under Apache-2.0 or MIT, is maintained and comes with fuzz tests. Two flaws were published in December 2026 and repaired in 1.0.5 and 1.0.6, so older versions are not used. Version 1.1.1, of the same day, is in use now and passed 17 hostile messages. Other parsers were compared for license, upkeep and known flaws.

**Correction:** an earlier version of this page said that the library drops later lines without a word when a head is far too long. That was wrong. It marks such a message, and the program around it reports that as “not fully read”.

**Can it be written in Codi?** Yes. Codi's text can hold any bytes, and it already has Base64. Missing are the tables for old character sets. Very deep nesting has to be read without recursion, because that would stop a Codi program.

## Finding codes

1. Fixed rules, no AI. Mail looks for a code near words such as “verification code”, first in the subject and then in the text.
2. It accepts 4 to 10 letters or digits, with spaces or dashes, and codes split across separate boxes.
3. It rejects order numbers, prices, dates, phone numbers, postcodes, tracking numbers and years.
4. When two candidates score alike, no code is offered. No code is better than a wrong one.
5. A code is stored encrypted and deleted after it expires. It never enters logs, analytics, exported settings or AI requests.
6. “Not a code” and “Missed a code” correct mistakes on my own service only.

**Proving a sender:** Mail reads the SPF, DKIM and DMARC result added by my own mail provider, and ignores copies of that header added by anyone else. The domain must match the visible sender. When a provider gives no result, Mail says “not checked”.

**Copying:** Android marks the clipboard entry as sensitive. Android and Linux clear it after 60 seconds if it still holds the code. A web page can clear the clipboard only while it is in use, so the web app says that the code may stay. Android 16 [hides codes on the lock screen](https://www.androidauthority.com/android-16-sensitive-notifications-lock-screen-3501564). Mail keeps that, and asks for an unlock before copying.

## Labels and folders by provider

| Account | Labels | Folders |
| --- | --- | --- |
| Gmail | Real Gmail labels, through [Google's IMAP extension](https://developers.google.com/gmail/imap/imap-extensions) | Gmail has only labels, so moving means changing them. Mail explains this once |
| Servers that accept custom keywords | Stored on the server | Real folders |
| Other servers | Kept in Mail, marked “only in GoreeCloud Mail” | Real folders |

## Connecting accounts

| Provider | Method | Verified on December 24, 2026 |
| --- | --- | --- |
| Gmail | Google sign-in, with the owner's own Google project | In “Testing”, access [ends after seven days](https://support.google.com/cloud/answer/15549945), so the project must be “In production”. Google lists [personal use as an exception](https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification) to verification, and unverified apps have a [100-user cap](https://support.google.com/cloud/answer/13463817) |
| Outlook.com | Microsoft sign-in | Password-only access [ended in September 2024](https://support.microsoft.com/office/c5d65390-9676-4763-b41f-d7986499a90d). Some new accounts [cannot send through SMTP](https://learn.microsoft.com/answers/a/13079626), so sending needs a Microsoft Graph fallback |
| Others | IMAP and SMTP with an app password | Settings are found automatically where possible |

Setup tests receiving and sending separately, and names the exact problem.

## Data

| Record | Holds |
| --- | --- |
| Person | Sign-in identity, settings, encryption key reference |
| Account | Provider, addresses, encrypted token, sync position |
| Membership | Person, shared mailbox, role |
| Message | Provider ID, conversation, sender, dates, flags, sender result, encrypted body location |
| Label, folder | Name, color, shape, parent, provider link |
| Filter, filter run | Rules, order, affected messages, undo data |
| Code | Message, encrypted value, site, expiry, state |
| Outbox | Draft, attachments, send time, attempts, a key that prevents double sending |

The provider stays the authority for mail, and Mail's copy can be rebuilt. Settings, filters, notes and labels that exist only in Mail are what backups must protect.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.7 |
| External document version | 1.0.0 |
| Last edited | 2026-12-28T02:03:28+00:00 |
