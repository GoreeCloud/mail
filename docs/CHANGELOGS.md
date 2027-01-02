# Changelogs

## Unreleased

**2027-01-02**

- [Mailboxes on your own server](OWN-SERVER.md), with a mail engine beside Mail: private mail between the people there, rules for public mail, and no second password for anybody. The person who runs the server gives them out. Not installed anywhere, and nobody can write from the app yet.
- **After this update, run `mail-service upgrade` once.**

**2027-01-01**

- [Pictures of senders](SERVICE.md#pictures-of-senders): the icon of the sender's website stands beside each message, only for proven senders and never for spam. The server fetches it, draws it again and keeps it. Logos with a certificate, photos of contacts and pictures of your own come later.
- [Setup and tips](WEB.md#the-first-start), after the approved drawings: adding a mail account, choosing the look beside a live view of the inbox, and tips that point at the real thing. Nothing has to be answered, and both can be seen again from the settings.
- The service [finds the mail server](SERVICE.md#adding-an-account) of an address without asking anybody outside, tries the password before it keeps anything, and can leave out mail that is older than somebody wants.
- Each account has a color, which marks its messages in the list of all accounts.
- In the very compact list, the time no longer touches the box with a code.
- **After this update, run `mail-service upgrade` once.** The service does not start with the older tables.

**2026-12-27**

- [The web app](WEB.md), after the approved drawings: signing in, all accounts in one inbox, codes to copy from the list, conversations, folders, search and settings, on a computer, a tablet and a phone. Only for reading. Hostile messages were tested against three walls. Not installed anywhere.
- Search: `has:file` finds the same as `has:attachment`.
- The service can be reached at another port than usual.
- [What the apps get](JMAP.md): lists, conversations, search, codes and news over JMAP, from one account or all together. Only for reading so far. Tested next to a second version in Python, not yet with an app.
- Messages that are marked as deleted at the provider are out of sight, even if the provider has not cleared them away yet.
- Security problems are reported to GoreeCloud Support, in private.

**2026-12-26**

- [Fetching mail](SERVICE.md#fetching-mail): every message arrives once, also after a broken line, a moved folder or a changed password. Messages are locked with the key of their person. Tested with a real mail server and made-up mail, not yet with a provider.
- [The service](SERVICE.md), first part: people sign in with GoreeCloud Identity if they have the role for Mail, and keep their mail accounts. The program and the database both check that nobody sees anything of somebody else.

**2026-12-25**

- [Reading a message](READER.md): a small program that reads each message in a locked process of its own, with fixed limits. Not used by a service yet.
- Code engine: codes in capital and small letters are found behind a label, and two more spellings of the word for a code are known. A third exam found 74.3% of codes because of such codes. A fourth, with five new projects and number codes, found 99.0%. Every stamp was right in both.
- Parser chosen after a test with hostile messages: mail-parser, in a separate program with fixed limits. The plan to connect it through Codi's C interface was wrong and is corrected.
- Threat model written. Five more competitors studied.

**2026-12-24**

- Planned at the founder's request: a photo, logo or website icon for every proven sender.
- Planned at the founder's request: large files as links through GoreeCloud Drive or other services, and optional rewriting with AI. Both moved to phase 3.
- Redesign asked for by the founder and drawn: the box with sign-in codes, and sign-in pages about email instead of paper mail.
- [Filtering, sorting, grouping and snoozing](ORGANIZING.md) added to the engine. Rules only, no app uses them.
- Code engine: codes inside a sentence and in brackets are found. A second exam with four new projects found 91.0% of codes, with every stamp right.
- Code engine: the layout of a message now counts, and the word for a code is known in about 70 languages. On unseen messages by other projects it finds 93.2% of codes instead of 52.8%, with every stamp right. First run on Android, with the same answers as Linux.
- Code engine tested with anonymous copies of real mail. Fixed: dashes in codes are kept, a sender that DMARC proves through its parent domain is accepted, and codes in capital and small letters are found.
- Code engine added: finds sign-in codes, proves senders and holds codes back. Development only, see [Code engine](CODE-ENGINE.md).
- The look of the first screens, all four icon versions and Gmail as the first provider were approved.
- Repository created with the plan. No code, build or release.
- Icon chosen: Sealed, a closed envelope with a checked seal.
- Tagline: “Mail that gets to the point.”
- Rule adopted: every feature matches the best competitor, then beats it in a test.

| Document control | Value |
| --- | --- |
| Status | Planning |
| Internal document revision | rev.15 |
| External document version | 1.0.0 |
| Last edited | 2027-01-02T08:32:31+00:00 |
