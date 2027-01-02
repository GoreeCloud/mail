# Security and privacy

> Mostly planned. Rules 4 and 5 are in the [service](docs/SERVICE.md) and tested, also for fetched mail and for every question of [the apps](docs/JMAP.md), and so are the limits for [reading a message](docs/READER.md). The web app has rule 1 and blocks all pictures from the web, see [How a message is shown](docs/WEB.md#how-a-message-is-shown).

**Main threats:** hostile messages, stolen provider tokens, one person reaching another's mail, phishing codes, and a stolen device.

## Threat model

Written December 25, 2026, before the service is built. It is checked again at the start of every phase.

| Threat | What stops it | Phase |
| --- | --- | --- |
| A message built to exhaust the server | Messages are read in a separate program without network or keys, with fixed limits. If it stops, only that message is marked, and the original is kept | 2 |
| A message that runs code | The cleaner, the sandbox and the rules of the page. The cleaner is tested alone, and the other two without it. Done for the web app | 2 |
| A message that hides something | One parser for all checks. More than one sender line counts as “not proven”. A message that was not fully read says so | 2 |
| A forged sender | Only the result of my own provider counts. Codes and logos are held back for senders that are not proven | 1, 2 |
| One person reaching another's mail | Every request is checked for its person, and the database checks again | 2 |
| Stolen provider tokens | A separate key for each person, tokens never sent to an app, removal at once | 2 |
| The server used to reach a private network | One place fetches everything from outside. It refuses private addresses, also after a redirect. Done for fetching mail and for pictures of senders | 2 |
| Sending twice or to the wrong person | A key for each message that prevents double sending, a pause for undo, and a check before sending | 3 |
| Text in a message that gives orders to AI or an add-on | None can send, forward or delete without a separate permission | 3 |
| A stolen or lent device | App lock, remote sign-out, hidden previews | 4 |
| Someone in a shared mailbox does more than allowed | The server enforces the roles. Notes are stored apart from messages | 6 |
| A flaw in a library | Fixed versions, a check for known flaws in every build | all |

**What this does not stop:** someone with full control of the server, and the mail provider itself.

## Rules

1. **Message bodies** pass a strict allowlist cleaner, then open in a sandbox with scripts, forms and network access off. The rules of the page forbid the same once more. In the web app, the sandbox has the address of the app, because the app measures how tall a letter is. SVG inside messages is removed. Android and Linux use an isolated web view with scripts off.
2. **Remote pictures** are blocked. When allowed, the service fetches them without cookies or the reader's address, and refuses private network addresses.
3. **Links** show their real destination. Look-alike domains are pointed out.
4. **Tokens and passwords** are encrypted with a separate key for each person, never sent back to an app, and can be removed at once.
5. **Separation:** every request is authorized for its person, and the database enforces the same rule again.
6. **Attachments** are never opened automatically.
7. **Devices:** app lock, a screenshot setting that starts on block, a separate setting for the recent-apps picture, and remote sign-out.
8. **Cryptography** comes from maintained libraries only.
9. **AI, add-ons and automation** treat message text as untrusted. None can send, delete or forward without a separate permission.
10. **Sender pictures** appear only for proven senders. The service fetches them without cookies, refuses private network addresses, and redraws them so that nothing inside can run. Done for [icons of websites](docs/SERVICE.md#pictures-of-senders). An icon is no proof, because anybody can copy one.

## What privacy means here

Nobody can read another person's mail in the app, including an administrator. That has a limit, and the app must say so: the service reads mail to sync, search and filter it, so someone with full control of the server could reach it. Encryption protects disks and backups, not a server that has been taken over. Mail kept at Gmail or another provider can also be read by that provider.

Analytics are off until a person agrees. They never include message content, addresses, subjects or codes.

## Tests that block a release

- A hostile-message set, including the 2026 Roundcube cases, run with the cleaner on and off
- Attempts to reach another person's mail through every endpoint
- Forged sender results and look-alike domains
- A search of logs, backups and exports for secrets and codes
- Malformed messages from a fuzzer
- Known vulnerabilities in the exact release and its dependencies

## Report a problem

Security problems in Mail go to **GoreeCloud Support**, like those of every GoreeCloud product. Please do not open a public issue.

1. Open the [private form](https://github.com/GoreeCloud/support/security/advisories/new). Only GoreeCloud can read what you write there. You need a GitHub account.
2. Write “Mail” and the version, or the commit that you use.
3. Say what happens. Leave out passwords, keys and mail of other people. A made-up message that shows it helps most.

Trouble with somebody else's own server goes to the person who runs it.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.8 |
| External document version | 1.0.0 |
| Last edited | 2027-01-02T01:46:56+00:00 |
