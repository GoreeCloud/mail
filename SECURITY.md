# Security and privacy

> Planned. Nothing here is implemented or tested yet.

**Main threats:** hostile messages, stolen provider tokens, one person reaching another's mail, phishing codes, and a stolen device.

## Rules

1. **Message bodies** pass a strict allowlist cleaner, then open in a sandbox on a separate origin with scripts, forms and network access off. SVG inside messages is removed. Android and Linux use an isolated web view with scripts off.
2. **Remote pictures** are blocked. When allowed, the service fetches them without cookies or the reader's address, and refuses private network addresses.
3. **Links** show their real destination. Look-alike domains are pointed out.
4. **Tokens and passwords** are encrypted with a separate key for each person, never sent back to an app, and can be removed at once.
5. **Separation:** every request is authorized for its person, and the database enforces the same rule again.
6. **Attachments** are never opened automatically.
7. **Devices:** app lock, a screenshot setting that starts on block, a separate setting for the recent-apps picture, and remote sign-out.
8. **Cryptography** comes from maintained libraries only.
9. **AI, add-ons and automation** treat message text as untrusted. None can send, delete or forward without a separate permission.
10. **Sender pictures** appear only for proven senders. The service fetches them without cookies, refuses private network addresses, and redraws them so that nothing inside can run.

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

Use [private vulnerability reporting](https://github.com/GoreeCloud/mail/security/advisories/new). Please do not open a public issue for a security problem.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.2 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T02:06:09+00:00 |
