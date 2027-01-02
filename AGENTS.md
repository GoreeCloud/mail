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
- `main` is protected. Every change needs a pull request with all required checks passing.
- Update the affected files in `docs/` in the same pull request.

Verify: `python3 scripts/check_docs.py` and `CODI=/path/to/codi python3 tests/engine.py`. After a change to lists or snoozing, `tests/organize.py`. After a change to the reader, `tests/reader.py`. After a change to the service, `tests/service.py FOLDER-OF-CODI`. After a change to fetching, `tests/fetch.py FOLDER-OF-CODI PROGRAM-THAT-READS-MAIL`. After a change to pictures of senders, `tests/pictures.py` with the same two. After a change to mailboxes on the own server, `tests/own_server.py` with the same two and the mail engine. After a change to what the apps get or to the tables, `tests/jmap.py FOLDER-OF-CODI PROGRAM-THAT-READS-MAIL`. After a change to the web app or to how it is handed out, `npm run check` and `npm run build` in `web/`, then `tests/web.py FOLDER-OF-CODI PROGRAM-THAT-READS-MAIL`. After a change to the engine, `codi lock` in `service/`. After any change to the engine, also `tests/engine.py --others FOLDER` and `tests/android.py`

- The web app never puts HTML or styles into a page as text, and its page never allows `unsafe-inline`. A new element, attribute or style in `web/src/clean.ts` needs a line in `tests/web.py`.
- The web app keeps no mail in the browser. A button is shown only when it works.
- Every new table of the service has a rule of the database for its person, a place in `tables.check`, and a test that somebody else finds nothing in it.
- Fetching never changes anything at a mail provider, and nothing that a mail server says enters a log.
- The reader gets no new permission in `reader/src/lock.rs` without a test that shows why it is needed.
- Every new word in `engine/words.codi` is tested by itself. A new rule also needs a message that must get no code.
- Never put real mail in this repository, not even with the codes changed. Write a made-up message that shows the same thing.
- Measure a change to the rules with messages written after it. Never look at single misses in the unseen projects of `tests/others.py`.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.12 |
| External document version | 1.0.0 |
| Last edited | 2027-01-02T08:32:31+00:00 |
