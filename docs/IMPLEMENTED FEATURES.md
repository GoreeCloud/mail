# Implemented features

There is no app, service, build or release yet.

| Capability | State | Evidence |
| --- | --- | --- |
| Finding sign-in codes | Development. On its first try with real mail it offered 14 of 18 codes exactly right; those faults are fixed. In two exams with unseen messages by other projects, every stamp was right, and 93.2% and then 91.0% of codes were found. The goal is 95% | [Code engine](CODE-ENGINE.md), `tests/engine.py` |
| Proving the sender and holding codes back | Development. Tested with 28 kinds of failed sender | The same |
| Filtering, sorting, grouping and snooze times | Development. The rules only: nothing acts on mail yet. 9,743 checks | [Organizing](ORGANIZING.md), `tests/organize.py` |

Tested on Linux, WebAssembly and one Android 17 phone.

A feature is listed here only when a test drives it, with the version, platform and evidence.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.5 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T00:24:39+00:00 |
