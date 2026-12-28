# Filtering, sorting, grouping and snoozing

Part of the shared engine, so every app gives the same list and the same times. It is written in [Codi](https://github.com/GoreeCloud/codi), beside the [code engine](CODE-ENGINE.md). It reads and changes no mail by itself: an app or the service hands it messages and carries out the result.

> **Development.** No app uses it yet. The screens are [drawn](https://claude.ai/artifact/D2r6mCBFNRCG3zaA9CvE2x) and wait for approval.

## One language for searching and filtering

The same words work in search, in the bar above a list and in a saved filter. An example:

`from:shop.example is:unread -subject:"weekly offers" (larger:5M OR has:attachment)`

| Write | To find |
| --- | --- |
| `word`, `"two words"` | Text in the sender, subject, preview or labels. Accents and capitals don't matter: `cafe` finds `Café` |
| `from:` `to:` `subject:` `account:` | Text in that place |
| `label:` or `in:` | A label or folder, with everything inside it |
| `is:` or `has:` | `unread`, `read`, `starred`, `pinned`, `attachment` or `file`, `code`, `answered`, `muted`, `newsletter`, `important`, `snoozed`, `invitation`, `held` |
| `larger:5M` `smaller:200K` | A size |
| `after:2026-12-01` `before:2026-12-24` | A date |
| `newer_than:7d` `older_than:1y` | An age, in `d`, `w`, `m` or `y` |
| `-` or `NOT`, `OR`, brackets | Everything but, either, and what belongs together |

A filter that can't be read says why, and the list stays as it was.

## Sorting and grouping

- **Sort by** date, sender, recipient, subject, size, account, unread, starred or attachment, in both directions.
- **Group by** day, sender, company, subject, account, label, size or unread. `news.shop.example` and `shop.example` are one company. `Re:`, `Fwd:`, `AW:` and `回复：` don't split a subject.
- Any sort goes with any group. Days and sizes keep their own order. Pinned messages can stand on top.
- Equal messages are always told apart in the same way, so every device shows the same order.

## Snoozing

An app can offer fixed choices, or let me type: `later today`, `tomorrow 9am`, `fri 14:30`, `weekend`, `next month`, `in 2 hours`, `dec 28` or `2027-01-05 8:00`. A moment that has passed is refused. My own morning and evening are settings.

It works on my own clock. The app or service adds the time zone and its summer time.

## Results, December 24, 2026

- **9,743 checks pass** on Linux. 3,600 random filters, sorts and groups give the same answer as a second version written separately in Python, and 6,000 snooze times agree with Python's calendar.
- **Mistakes planted on purpose** in the dates, filters, order and groups are all noticed. Two were not at first, so tests were added for the edges of a day and for the year 2100.
- 40,000 rubbish filters and phrases never stop it, and all memory is given back.
- WebAssembly and Android give the same answers to all 12,744 questions.
- 20,000 messages are filtered, sorted and grouped in about 0.1 seconds on a server.

## Limits

- Snooze phrases and day names are read in English only. Apps translate the names of the groups.
- Letters outside the Latin alphabet sort by their number, not by the rules of each language.
- For very large mailboxes the service has to do the same work in its database. That is not built.
- Saved filters don't act on mail yet. Undo, history and preview belong to the service.

| Document control | Value |
| --- | --- |
| Status | Development |
| Internal document revision | rev.1 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T00:24:39+00:00 |
