# Implemented features

There is no app, service, build or release yet.

| Capability | State | Evidence |
| --- | --- | --- |
| Finding sign-in codes | Development. On its first try with real mail it offered 14 of 18 codes exactly right; those faults are fixed. On 1,662 unseen messages by other projects in 81 languages, all 758 stamps were right and 93.2% of codes were found. The goal is 95% | [Code engine](CODE-ENGINE.md), `tests/engine.py` |
| Proving the sender and holding codes back | Development. Tested with 28 kinds of failed sender | The same |

Tested on Linux, WebAssembly and one Android 17 phone.

A feature is listed here only when a test drives it, with the version, platform and evidence.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.4 |
| External document version | 1.0.0 |
| Last edited | 2026-12-24T23:48:15+00:00 |
