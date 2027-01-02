# The service

The apps talk to one service. It knows who is signed in, keeps the mail accounts of each person, fetches their mail, and gives it to [the apps](JMAP.md). Written in [Codi](https://github.com/GoreeCloud/codi).

> **Development.** Signing in, keeping accounts, fetching mail and reading it from [the web app](WEB.md) work. It is not installed anywhere.

## Who gets in

- **Only through GoreeCloud Identity,** or another OpenID Connect service that knows PKCE and signed proofs. Mail never sees a password for signing in.
- **Only with the role `mailUser`** in this app, which the person who runs the server gives. Identity sends it in the list `roles`. Nothing is kept about anybody else.
- **Nobody can make an account,** invite somebody or add people. There is no address for it.
- At the first sign-in, the service prepares a place and a key for that person.
- Whoever loses the role is signed out everywhere at the next attempt. A message from Identity, or `mail-service block`, does it at once. Without either, a sign-in ends after 12 hours without use, and after 24 hours in any case.

## Nobody sees anything of somebody else

| Look | What it does |
| --- | --- |
| The program | Asks only for what belongs to the person who is signed in |
| The database | Checks that again. For each piece of work, the program says whom it is for, and rows of anybody else are not there (row-level security). The user of the service owns nothing, and the service refuses to start with one who could look past the rules |
| The keys | Each person has a key of their own, locked with the main key. Passwords, messages, folder names, labels and codes are locked with it, and tied to their place |

A question that forgets the person finds nothing, instead of everything. **This does not stop somebody who controls the whole program or the server.**

**What the database shows without a key:** how many messages and folders there are, their sizes and times, what each folder is for, whether a message was read, answered or marked, and which messages belong to one conversation. The names and addresses of the people and of their mail accounts are not locked either. It does not show who wrote to them, or about what. It shows how many websites have a picture here, and whether two people get mail from the same one, but not which one.

## Fetching mail

`mail-service fetch` is a program of its own beside `mail-service serve`. It takes one account after another, looks into every folder, and then waits for news in the inbox. Servers that know IDLE say at once when something comes. Others are asked every minute.

- **It only looks.** Folders are opened for reading only, so nothing changes at the mail provider, not even what counts as read.
- **Every message arrives once.** Each one is kept by itself, together with its place. When a line breaks, the next look goes on where the last one ended.
- **A message is kept once,** however many folders it is in. That is also why a moved message, a folder with a new name, or new numbers from the server double nothing.
- **What was removed at the provider** is out of sight at once, and kept for 30 more days in case of a mistake. A server that suddenly shows no inbox changes nothing here.
- **A wrong password** is tried again after an hour, then more rarely, because providers lock people out otherwise. A new one in Mail counts at once.
- **The newest messages come first.**
- **Encrypted lines only.** The mail server has to prove who it is before the password is sent. Addresses in the network of your own server are refused, unless you allow them.
- **Every answer of a mail server counts as hostile:** it has limits in size and time, and no name from it can become a command.
- Each message is read by [the program that is locked in](READER.md). If that is away, the message is kept and read later.
- A code of a proven sender is kept for as long as it works, or for an hour if the message doesn't say, and then removed.

**Proof of a sender** needs the name that the mail provider signs its results with. For Gmail it is built in. For others, write it into `fetch.providers`. Without it, Mail says “not checked”.

## Pictures of senders

When mail of a new sender arrives, `mail-service fetch` asks the website of that domain for its icon, once for everybody here. A newsletter from `news.shop.example` has the icon of `shop.example`.

- **Only for a proven sender,** and not because of spam. A website that is asked could learn that somebody is there.
- **No provider of mail for everybody,** such as Gmail. Its logo says nothing about the person who wrote, so they have a letter.
- **The website learns nothing about a reader.** The question comes from the server, without cookies and without a name. Opening a message asks nobody. But a sender with a domain of its own for each receiver could learn that its first message arrived.
- **A page may only lead to itself.** Otherwise somebody could lead `bank-alerts.example` to the real bank and get its picture.
- **Nothing is passed on as it came.** [The program that is locked in](READER.md#pictures) draws each picture again, 128 pixels wide. SVG is left out for now.
- **Only encrypted,** never in the network of the server itself unless `fetch.inside` allows it, with limits for size, time and the number of steps.
- A picture is renewed after 30 days. A website without one is asked again after 7 days, and one that is away after an hour, then more rarely. A picture goes when nobody has mail from there any more.

**A picture proves nothing by itself.** Anybody can put a copied icon on a website of their own and send proven mail from there. What counts is the address that stands in the message.

Three senders whose mail comes from another domain than their website are built in: Facebook, Meta and Reddit. More can be added with `pictures.websites`.

## Adding an account

- **Finding the server:** the service calls `imap.`, `mail.` and the domain itself, and takes the first one that answers and proves who it is. For a few large providers it knows the name, but none of them was called in a test. **Nobody else is asked about an address.** For a domain whose server is elsewhere, write it into `fetch.servers`.
- **Trying the password:** with `"try": true`, the service signs in once before it keeps anything. The password is only sent to a server that has proved who it is.
- **How far back:** `days` leaves out what is older. That mail stays at the provider. The day is fixed when the account is added, so nothing disappears later.
- **How much there is** is counted before the first look, so that an app can show how far it is.
- Nobody gets more than three such calls at the same time.

For this, the running service calls mail servers itself. Before, only `mail-service fetch` did.

## Mail on your own server

Mail can have [mailboxes of its own](OWN-SERVER.md), which the person who runs the server gives out.

## Setting it up

This needs PostgreSQL 15 or newer, OpenSSL 3, and a program in front that takes care of the encryption.

1. Build it: `codi build service/main.codi -o mail-service`
2. Make the keys: `mail-service keys FOLDER`. It prints what to register at Identity. **Keep a copy of `main.key` apart from the database.** Without it, all stored passwords and messages can't be read any more.
3. Make two users and a database: `create role mail_owner login password '…'; create role mail_app login password '…'; create database mail owner mail_owner;`
4. Write the settings, as below. Secrets are in files that only their owner can read.
5. `mail-service upgrade SETTINGS`, and again after every update
6. `mail-service serve SETTINGS`
7. For fetching mail, [the program that reads messages](READER.md) and `mail-service fetch SETTINGS`. With `once` at the end, it looks once and ends

```json
{
  "home": "https://mail.example",
  "port": 8080,
  "main_key_file": "/secrets/main.key",
  "identity": { "issuer": "https://identity.example/realms/family", "name": "goreecloud-mail", "key_file": "/secrets/identity.key" },
  "database": { "host": "db.example", "name": "mail", "user": "mail_app", "password_file": "/secrets/app" },
  "owner": { "user": "mail_owner", "password_file": "/secrets/owner" }
}
```

| More settings | What they do |
| --- | --- |
| `address`, `behind_proxy` | Listens on another address than `127.0.0.1`. `behind_proxy` says that a program in front does the encryption, and that only it can reach this one |
| `database.port`, `database.plain`, `database.trust_file` | Another port, no encryption for a database on the same computer or a private network, or a certificate of your own |
| `web` | The folder with the finished [web app](WEB.md#building-it). Without it, there is none |
| `reader.host`, `reader.port` | Where the program that reads messages is. Without them, port 8081 on the same computer |
| `fetch.every`, `fetch.at_once` | Seconds between two looks into all folders, 300 without it. How many accounts are looked at together, 50 without it |
| `fetch.providers` | For each mail server, the name that it signs its results with, as in `{ "imap.example.com": "mx.example.com" }` |
| `fetch.servers` | For a domain, the server that its addresses belong to, as in `{ "example.com": "imap.provider.example" }`. With `:` and a number for another port |
| `fetch.inside`, `fetch.trust_file` | Allows mail servers in your own network. A certificate of your own |
| `pictures.websites`, `pictures.off` | For a domain that only sends mail, the website it belongs to, as in `{ "example-mail.com": "https://www.example.com/" }`. `true` for `pictures.off` asks no website at all |
| `own` | [Mail on your own server](OWN-SERVER.md#setting-it-up) |
| `identity.scopes`, `identity.trust_file` | Another sign-in service may need `openid profile email` to send a name. A certificate of your own |

The running service does not need the owner's password. Leave that file out where it runs.

**For the one who runs it:** `mail-service people SETTINGS` lists who uses Mail. `mail-service block SETTINGS ID` keeps somebody out at once, and `allow` takes that back. `mail-service mailbox` gives somebody a [mailbox on your own server](OWN-SERVER.md).

**At Identity,** Mail has to be registered as a web app that signs in with a key, with the role `mailUser`, and with that role and the name in its ID token. Identity's list of apps has no such entry yet.

## For the apps

| Address | What it does |
| --- | --- |
| `GET /in?to=/page`, `POST /out` | Signs in and out |
| `GET /api/me`, `POST /api/guide` | Name and email address, and how far somebody is with the setup: 0 new, 1 past the first account, 2 past the setup, 3 past the tips |
| `POST /api/servers` | What an `address` needs: `password` with a server, `google`, `microsoft` or `unknown` |
| `GET /api/accounts`, `POST /api/accounts`, `DELETE /api/accounts/ID` | The mail accounts. A password goes in and never comes out. `trouble` says what is wrong: `password`, `server`, `certificate`, `inside` or `mail`. With `try`, the same words come back as `refused_password` and so on. `total` and `here` say how far the first look is |
| `POST /api/accounts/ID/password` | A new password, after it was changed at the provider |
| `GET /api/picture/MARK` | The picture of a sender, as PNG. The mark comes with each message and is another one for each person |
| `GET /api/sessions`, `DELETE /api/sessions/ID` | Where somebody is signed in |
| `GET /health` | `ok` if the database answers |

Mail itself, with lists, conversations, search, codes and news, comes over JMAP: see [What the apps get](JMAP.md). The pages of the [web app](WEB.md) have addresses such as `/inbox`, and its files are under `/a/`.

## Results, January 1, 2027

`tests/service.py` runs the service with a real PostgreSQL 16 and a made-up Identity: 170 checks, none failed. Among them are 12 things that the user of the service must not be able to do in the database, and 1,500 questions of two people at the same time.

Eight faults were planted on purpose. Seven were noticed, one of them only after a test was added. **The eighth is the proof for the second look:** the program no longer asked whose accounts they were, and still nobody saw anything of somebody else, because the database stopped it. With both looks switched off, seven checks failed.

`tests/service_identity.py` signs in with the real engine that Identity is built from. GitHub runs all tests at every change.

`tests/fetch.py` fetches mail from **Dovecot, a real mail server,** and from made-up ones: around 200 checks, none failed. All mail in it is made up.

| Test | Result |
| --- | --- |
| Line that broke at a random place, again and again, during 60 messages | It broke 18 times. All 60 arrived once, byte for byte |
| Moved and copied messages, a folder with a new name, one that was made again, new numbers for a whole folder | Nothing twice, nothing lost |
| Changed password | The person hears about it. With the new one it goes on, and nothing is there twice |
| News while it waits | There after 0.3 to 0.9 seconds |
| A full mailbox with 3,006 messages, six of them with 20 MB | 59 seconds on a busy computer, and at most 287 MB of memory |
| 16 servers that lie, such as a size beyond everything or endless answers | Each one is only trouble for its own account |
| A folder name that carries a command | The folder is left out, and the command never sent |
| What was asked | Only questions that change nothing |
| Database and log | No name, sender, subject, text, code or password in either |

Ten faults were planted on purpose, such as a folder that counts as done while a message is missing. All ten were noticed, one of them only after a test was added. Six more were planted in what adding an account brought. Five were noticed, and the database stopped the sixth, which wrote the step of one person to everybody. The same assistant wrote the service and the tests, so this is not an independent check.

`tests/pictures.py` goes the whole way of a picture, from a made-up website to the app: 40 checks, none failed. Some of its websites lead elsewhere, in a circle, never end, never answer, or hand out something else than a picture. The log and the database named none of them.

Once, by hand, the same program also asked the websites of 15 well-known senders, such as Facebook, Instagram, Amazon and DHL. 14 gave their icon, and each was the right one or its usual sign. LinkedIn turned it away. No real mail was part of that.

Ten faults were planted on purpose, here and in the web app. Eight were noticed, two of them only after a test was repaired that had passed for the wrong reason. The other two were stopped by a second protection: the database showed no picture of somebody else's sender, and an address without encryption was asked with it anyway.

## Limits

- Some companies turn away every program, so their senders keep a letter.
- If spam is moved to the inbox, its sender gets a picture only with the next message.

- Only tested on Linux with x86-64.
- It answers 200 connections at a time.
- Changing the main key has no command yet.
- Fetching was tested with Dovecot 2.3 only, and never with a real provider. Gmail and Outlook.com need their own way to sign in, which comes later.
- Gmail shows a message once for each label. It is kept once here, but fetched several times. Labels of Gmail are not understood yet.
- Counting before the first look takes a moment for a very large mailbox, and only then the first message arrives.
- The server of a domain is not looked up in DNS records for mail (RFC 6186).
- Messages of more than 50 MB: only the first million bytes are kept, and the app has to say so.
- If the server of the household has public IPv6 addresses, Mail can't tell that they belong to it. A firewall has to protect them.
- A message that breaks the reading program stays unread, also after an update of that program.
- For each message, the list shows what was read when it came.

| Document control | Value |
| --- | --- |
| Status | Development |
| Internal document revision | rev.7 |
| External document version | 1.0.0 |
| Last edited | 2027-01-02T08:32:31+00:00 |
