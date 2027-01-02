# What the apps get

The apps for Linux, Android and the web read mail from the [service](SERVICE.md) over JMAP, an open standard ([RFC 8620](https://www.rfc-editor.org/rfc/rfc8620), [RFC 8621](https://www.rfc-editor.org/rfc/rfc8621)). One request can hold a whole page: the list, its conversations and their folders.

> **Development.** Reading works. Nothing can be changed over it yet. The [web app](WEB.md) uses it.

## What works

| Question | What it gives |
| --- | --- |
| `Mailbox/get`, `query`, `changes` | Folders inside each other, what each one is for, and how much in it is unread |
| `Email/query` | Lists and search, sorted, page by page, one line for each conversation if wanted |
| `Email/get`, `changes` | Messages: for a list in a moment, and with text, HTML and attachments when somebody opens one |
| `Thread/get`, `changes` | Conversations, the oldest message first |
| `SearchSnippet/get` | Why something was found, with the words marked |

| Address | What it does |
| --- | --- |
| `GET /.well-known/jmap`, `GET /api/jmap` | Says what there is |
| `POST /api/jmap` | Up to 32 questions at once, which can use each other's answers |
| `GET /api/blob/ACCOUNT/BLOB` | A whole message as it came, or an attachment. Always as a file that no browser shows |
| `GET /api/events` | Says at once when something is new. It names no message |

## All accounts together

Each mail account of a person is an account in JMAP. The account `all` puts them together, for one inbox with everything. A role such as `inbox` may be there once, so in `all` a folder says what it is for under `kind`.

## What Mail adds

With the capability `urn:goreecloud:mail`:

- **Codes:** `code`, `codeExpires`, `codeSite` and `codeHeld`. The filter `hasCode` finds the codes that work now.
- **Proof of the sender:** `trust` and `trustReason`.
- **Picture of the sender:** `senderPicture` is a mark for `GET /api/picture/MARK`, or nothing if there is none. An app hears about a picture that comes later. It should not show one for spam.
- **Search as people type it:** the filter `sentence` takes the words of the [filters](ORGANIZING.md), such as `from:maya is:unread newer_than:7d`. So a search and a filter find the same. `clock` says how many minutes the reader's clock is before UTC.
- **What is missing:** `isWhole`, `missing`, `isDamaged` and `trouble`, so an app never shows half a message as a whole one.

## How search works

What a message says is locked in the database. So the service opens one message after another, the newest first, and stops when it has a page. The database first leaves out what can't fit, such as other folders or times. Accents and capitals don't count. Of each message, the first 100,000 bytes of text can be found.

Measured on December 27, 2026, with 5,000 made-up messages and two processor cores:

| Question | Time |
| --- | --- |
| First page of a folder, by conversation | 29 ms |
| 50 messages for a list | 14 ms |
| A word that is often there | 92 ms |
| A word that is nowhere, so every message is opened | 187 ms |
| A sentence with a name and `is:unread` | 329 ms |

A mailbox that is ten times as large takes about ten times as long for the last three.

## Conversations

Messages belong together if one names the other or both name the same one, and if the subject is the same without `Re:`. An answer with a new subject starts a new conversation. Two conversations are never put together later, because an app may already show them.

## Results, December 27, 2026

`tests/jmap.py` asks the service like an app, with a real PostgreSQL and made-up mail: 133 checks, none failed.

| Test | Result |
| --- | --- |
| 600 random searches, sorted and cut at random, next to a second version in Python that shares nothing with the service | The same answers |
| An app that keeps a copy, and after 40 rounds of random changes at the mail server asks only for what is new | Its copy was right each time |
| 2,000 questions full of rubbish, eight at a time | Each got a proper answer |
| Somebody else's messages, folders, conversations and files, through every question | Not found |
| Signing out | News stop within seconds |

The test found a fault: an “or” without any condition found everything instead of nothing.

Twelve faults were planted on purpose. Eleven were noticed, one of them only after a test was added. **The twelfth shows that the second look works:** the program no longer asked whose messages they were, and still nobody saw anything of somebody else, because the database stopped it. With both looks switched off, the messages of somebody else did not open, because each person has a key of their own.

The same assistant wrote the service and the tests, so this is not an independent check.

## Limits

- **Only reading.** Marking as read, moving, labels, filters and sending come in phase 3. Every question that would change something is refused.
- Used by Mail’s own [web app](WEB.md), but not tried with any app or library for JMAP that others have made. `bodyStructure`, `queryChanges` and most forms of `header:` are missing, and an app that asks for them is told so.
- A message that came while the reading program was away gets a new name when it is read, because its conversation is only known then.
- 20 windows of one person hear about news at the same time.
- For `sentence`, one difference to UTC counts for all times, also across a change of the clocks.
- HTML comes as it was sent. It is not safe to show before the app has cleaned it, as the [web app](WEB.md#how-a-message-is-shown) does.

| Document control | Value |
| --- | --- |
| Status | Development |
| Internal document revision | rev.4 |
| External document version | 1.0.0 |
| Last edited | 2027-01-02T01:46:56+00:00 |
