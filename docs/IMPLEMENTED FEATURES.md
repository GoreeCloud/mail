# Implemented features

There is no app, service, build or release yet.

| Capability | State | Evidence |
| --- | --- | --- |
| Finding sign-in codes | Development. On its first try with real mail it offered 14 of 18 codes exactly right; those faults are fixed. In four exams with unseen messages by other projects, every stamp was right, and 93.2%, 91.0%, 74.3% and then 99.0% of codes were found. The goal is 95%. The third exam had codes in capital and small letters, which are now found too, but less surely | [Code engine](CODE-ENGINE.md), `tests/engine.py` |
| Proving the sender and holding codes back | Development. Tested with 28 kinds of failed sender | The same |
| Filtering, sorting, grouping and snooze times | Development. The rules only: nothing acts on mail yet. 9,743 checks | [Organizing](ORGANIZING.md), `tests/organize.py` |

Tested on Linux, WebAssembly and one Android 17 phone.

A feature is listed here only when a test drives it, with the version, platform and evidence.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.6 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T16:01:40+00:00 |
