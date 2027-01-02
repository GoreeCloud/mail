# Roadmap

A phase ends when its gate passes, not on a date.

| Phase | Work | Gate | State |
| --- | --- | --- | --- |
| 0. Foundations | Icon, drawings, records, repository, audits of Hmelj and of mail parsers, threat model, remaining competitors | I approve the drawings. The parser choice is recorded with its license | In progress. The audits, the parser choice and the threat model were finished on December 25, 2026. Some drawings are left |
| 1. Code engine | Shared Codi library for codes, sender checks and filters, with a synthetic test set | The code targets pass from one source on Android, web and Linux | **The gate is passed**, December 25, 2026. In the fourth exam with unseen messages, 99.0% of codes were found and every stamp was right. Those codes were all numbers; the third exam, with mixed letters too, found 74.3%. Linux, WebAssembly and Android give the same answers. The rules for filtering, sorting, grouping and snoozing are done |
| 2. Read | Service, sign-in, Gmail and IMAP sync, web app, codes in the list, sender pictures, conversations, search, safe view | Two people use test accounts for seven days with no missed mail and no access to each other's | In progress. The program that reads messages, signing in, fetching mail over IMAP, lists, conversations and search for the apps, the web app for reading, its setup and tips, and pictures of senders from their websites are done. Gmail’s own sign-in is missing, and it was not tried with a real provider |
| 3. Act | Writing, large files as links, optional rewriting with AI, labels, folders, filters, snooze, send later, undo, newsletters, offline outbox, PWA | No lost or doubled message in failure tests. Undoing a filter restores every message | Planned |
| 4. Android | Full app, notifications, three widgets, app lock | The seven-day notification test passes on a real phone. Screens match the drawings | Planned |
| 5. Linux | Qt Quick app, tray, shortcuts, packages | Install, update, remove and visual checks pass | Planned |
| 6. Household | Shared mailboxes, child accounts, Outlook.com, Sunday delivery, Paper trail | My family completes its daily tasks without help | Planned |
| 7. Candidate | Encryption, protected messages, all six platform systems assessed, security tests, restore rehearsal, comparison tests | Release Candidate entry with evidence. Every feature passes “match, surpass, prove” | Planned |
| 8. Own mail server | Private, app and public mail with an engine beside Mail, sending reputation, unlimited masked addresses | Private mail first. Public mail needs my separate yes | Started January 2, 2027. [Mailboxes for private mail](OWN-SERVER.md) work in the tests. App mail and real public delivery are missing |

**Build order:** service and web together, then Android, then Linux. Windows, macOS, iOS and iPadOS follow, then a watch app for codes and quick replies. TV is left out, because reading private mail there has little use.

**About phase 8:** Stalwart passed the first tests. It speaks JMAP, IMAP and SMTP, and is AGPL-3.0 beside a paid license. [Version 1.0.0](https://newreleases.io/project/github/stalwartlabs/stalwart/release/v1.0.0) came out on October 26, 2026. Its new test suites are private, which counts against it. Getting mail delivered reliably from a small server is the harder problem.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.15 |
| External document version | 1.0.0 |
| Last edited | 2027-01-02T08:32:31+00:00 |
