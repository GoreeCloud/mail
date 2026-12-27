# Implemented features

There is no app, build or release yet, and the service is not installed anywhere.

| Capability | State | Evidence |
| --- | --- | --- |
| Finding sign-in codes | Development. On its first try with real mail it offered 14 of 18 codes exactly right; those faults are fixed. In four exams with unseen messages by other projects, every stamp was right, and 93.2%, 91.0%, 74.3% and then 99.0% of codes were found. The goal is 95%. The third exam had codes in capital and small letters, which are now found too, but less surely | [Code engine](CODE-ENGINE.md), `tests/engine.py` |
| Proving the sender and holding codes back | Development. Tested with 28 kinds of failed sender | The same |
| Filtering, sorting, grouping and snooze times | Development. The rules only: nothing acts on mail yet. 9,743 checks | [Organizing](ORGANIZING.md), `tests/organize.py` |
| Signing in with GoreeCloud Identity | Development. Only with the role that the one who runs the server gives. Nobody can make an account | [The service](SERVICE.md), `tests/service.py`, `tests/service_identity.py` |
| Keeping people apart | Development. Checked by the program and again by the database. A key for each person | [The service](SERVICE.md), `tests/service.py` |
| Fetching mail over IMAP | Development. Every message once, also when lines break, folders move or passwords change. Changes nothing at the provider. Tested with Dovecot and made-up servers, not with a real provider | [The service](SERVICE.md#fetching-mail), `tests/fetch.py` |
| Lists, search and news for the apps | Development. Over JMAP, for one account or all together, only for reading. Search goes through the whole text and takes the words of the filters. An app hears about news at once. No app uses it yet | [What the apps get](JMAP.md), `tests/jmap.py` |
| Conversations | Development. A new subject starts a new one | The same |
| Codes and sender proof for fetched mail | Development. A code is locked, offered only for a proven sender, and removed when it is over | [The service](SERVICE.md#fetching-mail), `tests/fetch.py` |
| Reading a hostile message safely | Development. Each message is read in a locked process of its own, with fixed limits | [Reading a message](READER.md), `tests/reader.py` |

Tested on Linux, WebAssembly and one Android 17 phone. The reader runs on Linux only.

A feature is listed here only when a test drives it, with the version, platform and evidence.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.10 |
| External document version | 1.0.0 |
| Last edited | 2026-12-27T22:44:19+00:00 |
