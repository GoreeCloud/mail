# Working on GoreeCloud Mail

- Codes, sender checks and filters live in the shared Codi library, with a test for the refusal as well as the success.
- Never offer a code when its sender check failed, or when two candidates score alike.
- Codes, message text, addresses and tokens never enter logs, analytics, fixtures or AI requests. Test data is synthetic.
- Treat every message as hostile. Never run its scripts, and never switch off the message sandbox.
- Every request is checked for its person in the service and again in the database.
- Sending, deleting and forwarding need their own permission. Message text, AI output and add-ons never grant it.
- No hidden read receipts, link tracking, telemetry, ads or paid plans.
- No GoreeCloud address, account or key is a default.
- Screens follow approved drawings and GoreeCloud UI. Every package carries the official Mail icon from GoreeCloud/brand-assets.
- Say that Mail beats a competitor only with a dated test.
- Keep private addresses, device names and credentials out of this repository.
- `main` is protected. Every change needs a pull request with the `docs` and `engine` checks passing.
- Update the affected files in `docs/` in the same pull request.

Verify: `python3 scripts/check_docs.py` and `CODI=/path/to/codi python3 tests/engine.py`

- Every new word in `engine/words.codi` is tested by itself. A new rule also needs a message that must get no code.
- Never put real mail in this repository, not even with the codes changed. Write a made-up message that shows the same thing.
- Measure a change to the rules with messages written after it. Never tune the rules to `tests/final.py`; write a new set.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.3 |
| External document version | 1.0.0 |
| Last edited | 2026-12-24T23:13:49+00:00 |
