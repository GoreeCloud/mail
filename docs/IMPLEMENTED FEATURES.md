# Implemented features

There is a web app for reading, but no release yet, and nothing is installed anywhere.

| Capability | State | Evidence |
| --- | --- | --- |
| Finding sign-in codes | Development. On its first try with real mail it offered 14 of 18 codes exactly right; those faults are fixed. In four exams with unseen messages by other projects, every stamp was right, and 93.2%, 91.0%, 74.3% and then 99.0% of codes were found. The goal is 95%. The third exam had codes in capital and small letters, which are now found too, but less surely | [Code engine](CODE-ENGINE.md), `tests/engine.py` |
| Proving the sender and holding codes back | Development. Tested with 28 kinds of failed sender | The same |
| Filtering, sorting, grouping and snooze times | Development. The rules only: nothing acts on mail yet. 9,743 checks | [Organizing](ORGANIZING.md), `tests/organize.py` |
| Signing in with GoreeCloud Identity | Development. Only with the role that the one who runs the server gives. Nobody can make an account | [The service](SERVICE.md), `tests/service.py`, `tests/service_identity.py` |
| Keeping people apart | Development. Checked by the program and again by the database. A key for each person | [The service](SERVICE.md), `tests/service.py` |
| Fetching mail over IMAP | Development. Every message once, also when lines break, folders move or passwords change. Changes nothing at the provider. Tested with Dovecot and made-up servers, not with a real provider | [The service](SERVICE.md#fetching-mail), `tests/fetch.py` |
| Lists, search and news for the apps | Development. Over JMAP, for one account or all together, only for reading. Search goes through the whole text and takes the words of the filters. An app hears about news at once | [What the apps get](JMAP.md), `tests/jmap.py` |
| Conversations | Development. A new subject starts a new one | The same |
| Web app for reading | Development. The inbox of all accounts, conversations, folders, search, settings, light and dark, from a phone to a computer. Can be installed, and opens without a connection, but then shows no mail. Tried with Chromium and made-up mail only | [The web app](WEB.md), `tests/web.py` |
| Setup and tips | Development. Adding an account whose server Mail finds by itself, a color and a start date for it, the look beside a live view, and tips at the real buttons. Goes on where somebody stopped. Not for Gmail and Outlook.com yet, and not tried with a real provider or a screen reader | [The first start](WEB.md#the-first-start), `tests/web.py`, `tests/service.py`, `tests/fetch.py` |
| Codes to copy from the list | Development. One tap, and the message stays closed. Held back if the sender is not proven | The same |
| Pictures of senders | Development. The icon of the sender's website, only if the sender is proven and it is no spam. Fetched by the server, drawn again and kept. Tried with made-up websites, and once with 15 real ones, of which 14 gave an icon. Logos with a certificate, contacts and own pictures are missing | [The service](SERVICE.md#pictures-of-senders), `tests/pictures.py`, `tests/web.py` |
| Mailboxes on your own server | Development. Private mail arrives and can be read, and rules keep strangers out. Tried with the real engine and made-up people. Writing from the app, app mail and real public delivery are missing | [Your own server](OWN-SERVER.md), `tests/own_server.py` |
| Showing a hostile message safely | Development. A cleaner, a frame without programs and the rules of the page, each tested alone | The same |
| Codes and sender proof for fetched mail | Development. A code is locked, offered only for a proven sender, and removed when it is over | [The service](SERVICE.md#fetching-mail), `tests/fetch.py` |
| Reading a hostile message safely | Development. Each message is read in a locked process of its own, with fixed limits | [Reading a message](READER.md), `tests/reader.py` |

Tested on Linux, WebAssembly and one Android 17 phone. The reader runs on Linux only.

A feature is listed here only when a test drives it, with the version, platform and evidence.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.14 |
| External document version | 1.0.0 |
| Last edited | 2027-01-02T08:32:31+00:00 |
