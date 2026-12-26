# The service

The apps talk to one service. It knows who is signed in, and keeps the mail accounts of each person. Written in [Codi](https://github.com/GoreeCloud/codi).

> **Development.** Signing in and keeping accounts work. It does not fetch mail yet, has no web page, and is not installed anywhere.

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
| The keys | Each person has a key of their own, locked with the main key. Passwords of mail accounts are locked with it, and tied to their account |

A question that forgets the person finds nothing, instead of everything. **This does not stop somebody who controls the whole program or the server.**

## Setting it up

This needs PostgreSQL 15 or newer, OpenSSL 3, and a program in front that takes care of the encryption.

1. Build it: `codi build service/main.codi -o mail-service`
2. Make the keys: `mail-service keys FOLDER`. It prints what to register at Identity. **Keep a copy of `main.key` apart from the database.** Without it, all stored passwords are lost.
3. Make two users and a database: `create role mail_owner login password '…'; create role mail_app login password '…'; create database mail owner mail_owner;`
4. Write the settings, as below. Secrets are in files that only their owner can read.
5. `mail-service upgrade SETTINGS`, and again after every update
6. `mail-service serve SETTINGS`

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
| `identity.scopes`, `identity.trust_file` | Another sign-in service may need `openid profile email` to send a name. A certificate of your own |

The running service does not need the owner's password. Leave that file out where it runs.

**For the one who runs it:** `mail-service people SETTINGS` lists who uses Mail. `mail-service block SETTINGS ID` keeps somebody out at once, and `allow` takes that back.

**At Identity,** Mail has to be registered as a web app that signs in with a key, with the role `mailUser`, and with that role and the name in its ID token. Identity's list of apps has no such entry yet.

## For the apps

| Address | What it does |
| --- | --- |
| `GET /in?to=/page`, `POST /out` | Signs in and out |
| `GET /api/me` | Name and email address |
| `GET /api/accounts`, `POST /api/accounts`, `DELETE /api/accounts/ID` | The mail accounts. A password goes in and never comes out |
| `GET /api/sessions`, `DELETE /api/sessions/ID` | Where somebody is signed in |
| `GET /health` | `ok` if the database answers |

Mail itself will be read over JMAP, see [Architecture](ARCHITECTURE.md).

## Results, December 26, 2026

`tests/service.py` runs the service with a real PostgreSQL 16 and a made-up Identity: 153 checks, none failed. Among them are 12 things that the user of the service must not be able to do in the database, and 1,500 questions of two people at the same time.

Eight faults were planted on purpose. Seven were noticed, one of them only after a test was added. **The eighth is the proof for the second look:** the program no longer asked whose accounts they were, and still nobody saw anything of somebody else, because the database stopped it. With both looks switched off, seven checks failed.

`tests/service_identity.py` signs in with the real engine that Identity is built from. GitHub runs both tests at every change. The same assistant wrote the service and the tests, so this is not an independent check.

## Limits

- Only tested on Linux with x86-64.
- It answers 200 connections at a time.
- Changing the main key has no command yet.
- An address for incoming mail is checked for its form only. Before the service calls one, it will also check that it does not lead into a private network.

| Document control | Value |
| --- | --- |
| Status | Development |
| Internal document revision | rev.1 |
| External document version | 1.0.0 |
| Last edited | 2026-12-26T09:52:15+00:00 |
