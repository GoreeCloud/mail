# The web app

Mail in a browser, on a computer, a tablet and a phone. It can be installed like an app. Written in TypeScript with React, after the [approved drawings](https://claude.ai/artifact/D2r6mCBFNRCG3zaA9CvE2x), on [GoreeCloud UI](https://github.com/GoreeCloud/gc-ui).

> **Development.** Reading works. Nothing can be changed or sent yet, and it is not installed anywhere. It was only tried with made-up mail.

## What works

- **The inbox of all accounts together,** or of one. The newest message comes first, and a conversation is one line.
- **Codes in the list.** One tap copies a sign-in code, and the message stays closed. The time that is left stands beside it. A code of a sender who is not proven is held back.
- **Conversations.** Older messages fold to one line each. What was quoted is folded away.
- **Folders** inside each other, starred messages, drafts, sent mail, archive, spam and trash.
- **Search,** with the words marked. It takes the words of the [filters](ORGANIZING.md), such as `from:maya is:unread`, and buttons that write them.
- **News by themselves,** without loading the page again.
- **Files** come with their name. Mail never opens one by itself.
- **Settings** for look, text size, space, codes, conversations, keys, accounts and signed-in devices.
- **Light and dark, keys, and very large letters.** It works down to a width of 320 pixels, which is the same as a zoom of 400% on a computer.

## How a message is shown

Every message counts as hostile. Three walls stand between it and the reader, and each is tested alone.

| Wall | What it does |
| --- | --- |
| The cleaner, `web/src/clean.ts` | Takes nothing over as it is. It builds the message again from a short list of harmless elements, attributes and styles. The browser never reads the result as text a second time |
| The frame | Its own sandbox, where no program runs and no form can be sent |
| The rules of the page | The browser may only run Mail's own program, and may not fetch anything from outside for a message |

- **Pictures from the web are off,** because they tell the sender that somebody opened the message. Mail says how many there were. Pictures inside the message are shown.
- **Links** open outside and don't say where somebody comes from. Pieces that follow people around are cut off, such as `utm_source`. If a sender is not proven, links are off.
- **Spam** is shown as plain text, without links.
- **The frame belongs to the same address as the app,** because the app has to measure how tall a letter is. So the sandbox does not separate it by its address, only by what it may do. An earlier plan said “a separate origin”.

## Without a connection

The app opens, says that it is offline, and goes on by itself later. What is on the screen stays there. **No mail is kept in the browser,** so after opening it again without a connection, there is none to read. Keeping mail for that comes with writing, and needs a decision about what may stay on a device.

A new version comes completely or not at all, and starts when somebody says so or opens Mail again. After signing out, only the look is remembered.

## Building it

1. In `web`: `npm ci --ignore-scripts`, then `npm run build`. The result is `web/dist`.
2. Write `"web": "/folder/of/dist"` into the settings of the [service](SERVICE.md), and start it again.

It asks nobody but the service for anything. Its fonts are part of it.

| Command | What it checks |
| --- | --- |
| `npm run check` | The types |
| `python3 tests/web.py FOLDER-OF-CODI PROGRAM-THAT-READS-MAIL` | Everything below. It needs Playwright with its Chromium |

## Results, December 27, 2026

`tests/web.py` uses the app in a real browser, with the real service, a real PostgreSQL and made-up mail: 101 checks, none failed.

| Test | Result |
| --- | --- |
| A message with dozens of attempts to run something, call home, lead away, cover the page or look like a sign-in | Nothing ran, and nobody was asked for anything |
| A program and a picture put into the frame on purpose, past the cleaner | The other two walls stopped both |
| 3,000 random messages made of rubbish | Only harmless pieces left, also when a browser reads them again |
| Every screen on a phone, a small phone and a tablet, light and dark | Everything fits, has a name for screen readers and enough contrast |
| Signed out from elsewhere | The mail is gone from the page within seconds |

**The test found faults, which are repaired:** a message that is 200,000 boxes deep stopped the browser for two minutes, Mail noticed a lost connection far too late, marked words were too pale in the dark, and a new version was not offered in the first window.

Fifteen faults were planted on purpose, such as a code that is copied with a gap, or a frame that may run programs. All were noticed.

The same assistant wrote the app and the tests, so this is not an independent check. The pictures of each screen were compared with the drawings by the same assistant.

## Limits

- **Only reading.** Buttons for writing, archiving, snoozing, starring and labels are left out until they work.
- Opening a message does not mark it as read, because nothing at the provider is changed yet.
- **No setup yet.** An account can be added only through the [service](SERVICE.md#for-the-apps). A wizard and tips come next.
- Pictures of senders are missing. A letter stands there, or a gray shield for a sender who is not proven.
- The browser keeps a copied code until something else is copied. A page may not clear it safely.
- Tried with Chromium only, not with Firefox or Safari, and not on a real phone.
- 20 windows of one person hear about news at once. The others ask once a minute.
- Animations of its own are not drawn yet. An icon that fills the whole shape on Android is missing too.

| Document control | Value |
| --- | --- |
| Status | Development |
| Internal document revision | rev.1 |
| External document version | 1.0.0 |
| Last edited | 2026-12-28T02:03:28+00:00 |
