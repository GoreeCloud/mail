# Mail on your own server

Mail can read accounts at other providers. It can also have mailboxes of its own, on your server, for three kinds of mail:

| Kind | For | State |
| --- | --- | --- |
| **Private** | The people on your server, among themselves. It never leaves, and nobody outside can write to it | Works in the tests. Writing from the app is missing |
| **App** | Your apps write to people, and people write to apps, for example to make a note | Only the addresses are prepared |
| **Public** | Everybody on the internet | The rules are tested. Real delivery is not |

> **Development.** It is not installed anywhere, and was only tried with made-up people.

## How it works

- **The engine** is [Stalwart](https://github.com/stalwartlabs/stalwart), a program of its own under AGPL-3.0. Mail only talks to it over the network, and none of its code is in here. Tested with version 1.4.0.
- **You give out the mailboxes,** with `mail-service mailbox`. Nobody who is signed in can make one or ask for one.
- **Nobody gets a second password.** Mail makes one for each mailbox, keeps it locked like any other, and never shows it, not even to you. People sign in with GoreeCloud Identity as before.
- **A name belongs to one person for good.** Otherwise somebody new would get old mail.
- **The key of Mail** can look up and make mailboxes. It can't read those of others, remove any, or change a rule.

## What is refused

The engine gets its rules from `mail-service prepare`. You don't have to write them yourself.

- Writing to a private address or to an app from outside.
- Using one of your addresses without signing in with it, also in the visible line only.
- Writing from a private address to the internet.
- Writing to the internet at all, as long as there is no public mail.
- Any address that nobody has. Nothing ends up in a mailbox for everything.
- Signing in at the door for the internet. Every other door is encrypted from the first byte.

**Proof of a sender:** whoever writes from your server had to sign in with that very address, so Mail shows them as proven, and their codes can be used. That only counts in a mailbox on your server. Mail from outside counts as proven only if the engine says so. What a sender claims about that is thrown away.

**A trap that is closed:** the engine checks mail from the internet only at the number 25. In a container that door often has another number, and then it checks nothing and says nothing. `prepare` ties these rules to the name of the door.

## Setting it up

Add this to the [settings](SERVICE.md#setting-it-up):

```json
"own": {
  "host": "mx.example.com", "port": 993, "name": "mx.example.com", "url": "https://mx.example.com:8443",
  "private": "mail.example.com", "apps": "apps.example.com",
  "password_file": "/etc/mail/own.word", "trust_file": "/etc/mail/own-ca.pem",
  "recovery_url": "http://127.0.0.1:8080", "recovery_file": "/etc/mail/recovery.word",
  "certificate_file": "/etc/mail/mx.pem", "certificate_key_file": "/etc/mail/mx.key",
  "listen": { "reading": "[::]:993", "writing": "[::]:465", "managing": "[::]:8443" }
}
```

1. Write a long random password into `password_file`, and `boss:` with another one into `recovery_file`. Only their owner may read them.
2. Start the engine with an empty `config.json` store, `STALWART_RECOVERY_MODE=1` and that same `boss:` line as `STALWART_RECOVERY_ADMIN`. This door has no encryption and no limit for wrong passwords, so it has to be reachable from the same computer only.
3. `mail-service prepare SETTINGS`, then start the engine again without those two. After a change, do both again. It adds nothing twice.
4. `mail-service upgrade SETTINGS`, and somebody signs in to Mail once.
5. `mail-service people SETTINGS` shows their number. `mail-service mailbox SETTINGS NUMBER NAME` gives them the mailbox. If something breaks in between, run it again.

| Setting | For |
| --- | --- |
| `host`, `port`, `trust_file` | Where Mail reads. This one place may lie in the own network, even if `fetch.inside` is off |
| `name` | The name that the engine signs its results with |
| `public`, and `listen.arriving` | Leave them out without public mail |
| `listen` | The doors of the engine. Only the one for the internet may be reachable from outside |

## Copies

Stop the engine, copy its folder, and start it again. To bring it back, **the files have to belong to the user that the engine runs as.** The first rehearsal failed because of that. Copy the database of Mail and `main.key` as well.

## Results, January 2, 2027

`tests/own_server.py` runs the real engine with the real service: 106 checks, none failed.

- **Lost and brought back:** the whole store was deleted and came back from a copy. Nothing was missing and nothing was there twice. After a sudden stop, a message that was accepted was still there.
- **Found on the way:** Mail believed a proof that a stranger had written themselves, because of the trap above. It is closed in two ways, and tested.
- **Faults planted on purpose:** eight, such as a missing rule or a key that may do more. All were noticed.

The same assistant wrote the code and the tests, so this is not an independent check.

## Limits

- No real delivery to or from the internet, no update of the engine, no full disk, and no load were tried.
- There is no limit for the size of a mailbox yet.
- Nobody can write from Mail yet. That comes with [phase 3](ROADMAP.md).
- Mail to an app is refused until the first app is connected.
- If somebody is blocked in Mail, their mailbox stays and still receives.

| Document control | Value |
| --- | --- |
| Status | Development |
| Internal document revision | rev.1 |
| External document version | 1.0.0 |
| Last edited | 2027-01-02T08:32:31+00:00 |
