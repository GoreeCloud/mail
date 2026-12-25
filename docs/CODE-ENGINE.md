# Code engine

The part of Mail that every app shares. It finds a sign-in code in a message and decides whether its sender is proven. It is written in [Codi](https://github.com/GoreeCloud/codi), so Linux, the web and Android can use one source. It has no access to files, the network or the clock.

> **Development.** No app uses it yet, and it narrowly misses its goal for finding codes. See the results below.

## Try it

You need the Codi compiler, clang with `wasm-ld`, Node and Python 3.

```sh
CODI=/path/to/codi python3 tests/engine.py
tests/fetch-others.sh /tmp/others && CODI=/path/to/codi python3 tests/engine.py --others /tmp/others
```

## What an app gets

| Call | Answer |
| --- | --- |
| `Message.read(provider, head, name, subject, text)` | A message that has been read. It never fails |
| `code()` | The code to offer, or an empty text |
| `held()` | True if there is a code that is not offered |
| `trust()` | `proven`, `failed`, `unproven` or `unchecked` |
| `reason()` | A short word that the app turns into a sentence |
| `site()`, `minutes()` | The site the code is for, and how long it works |

**A held-back code never leaves the engine.** An app cannot show it by mistake.

`provider` is the name my mail provider signs its results with. An app must set it for each account. An empty one means that the provider gives no results: codes are then offered, and the app has to say “not checked”.

## When a sender is proven

- The provider's own result says that DMARC passed for the domain in From, or for its parent domain. Gmail names the parent when its rules covered the message. Without a DMARC result, a DKIM signature by that domain or its parent is enough, or SPF for exactly that domain.
- Only the topmost result with the provider's name counts, because the provider writes above everything it received. This relies on the provider always adding one.
- Results inside comments or quotes are ignored. A message with two senders, or with a shown name that claims another domain, fails.
- A code that names its site, as in `@shop.example #482913`, is held back when the sender is somebody else.

## How a code is found

Every number that looks like a code gets points for what stands around it. When two are nearly equal, there is no answer.

- **Clear names,** such as “verification code”, count wherever they are.
- **The bare word** for a code, known in about 70 languages, counts only when the layout agrees: the number stands alone on the line below it, shares brackets with it, closes the same sentence, or stands right behind it in a message about signing in. The same number in the subject and alone in the text helps too.
- **Other kinds of code** take points away: orders, parcels, discounts, bookings, doors, classes and more.

## How a code is copied

As the message shows it. A dash stays, because a site may ask for it. A space goes, and so does `G-`.

## Results with real mail, December 24, 2026

The founder let his own mailbox be used. 29 messages were tested: 18 with a code and 11 without. Codes, names, addresses and links were replaced before the test, and nothing from the messages is in this repository.

| | First try | After the fixes |
| --- | --- | --- |
| Codes offered exactly as shown | 14 of 18 | 18 of 18 |
| Codes offered without their dash | 2 | 0 |
| Codes not offered | 2 | 0 |
| Codes offered in messages without one | 0 of 11 | 0 of 11 |

**The first try is the fair result.** It did not reach either goal below. The faults were a dash that was dropped, a sender that Gmail had proven through its parent domain, and a code in capital and small letters. The second column only shows that these are fixed: the rules have now seen these messages. They are few, all in English, and from one mailbox.

## Results with messages by others, December 24, 2026

Ten open-source projects publish the texts of their emails, translated by many people. The engine reads them with made-up codes in the format that each project uses. Each time, the rules were improved with projects that count as seen, then frozen, and then measured once with new ones.

| Texts | Messages | Language versions, at most | Codes found before | Codes found after | Offered codes that were right |
| --- | --- | --- | --- | --- | --- |
| Keycloak, Hanko: seen first | 370 | 40 | 43.0% | 98.8% | 170 of 170 |
| **Zitadel, Appwrite, Firefox accounts, Ory Kratos: first exam** | 1,662 | 81 | 52.8% | **93.2%** (758 of 813) | **758 of 758** |
| **Ghost, Rocket.Chat, Matrix Authentication Service, a Nextcloud app: second exam** | 432 | 62 | Not measured | **91.0%** (171 of 188) | **171 of 171** |

- **At least 98% of offered codes right: met in both exams.** All 1,093 messages without a code stayed silent too.
- **At least 95% of codes found: not met in either exam.** After the second one, its misses were fixed as well. All ten projects together now reach 99.1% (1,162 of 1,173), but that is no fair result, because the rules have seen them. The next exam needs new projects.
- Eight of the eleven codes still missing stand in translations that lost the word for “code”.
- About half of the Firefox messages also show the code in the subject, which is easier.

`tests/fetch-others.sh` downloads the texts at fixed revisions. They keep their own licenses and are not copied here. **Never look at a single miss in unseen projects and then change a rule.** Once that happens they count as seen, and new ones are needed. All ten count as seen now.

## Results with made-up mail, December 24, 2026

The same person wrote the rules and these messages, so they say less than the others.

| Set | Messages | First try: offered codes that were right | First try: codes found | Now |
| --- | --- | --- | --- | --- |
| Known, written with the rules | 640 (558 at first) | 306 of 306 | 98.7% | All right, all found |
| Second | 360 | 144 of 152 (94.7%) | 72.0% | All right, all found |
| Third | 376 | 204 of 204 | 94.4% | All right, all found |
| Fourth, no longer unseen | 224 | 92 of 92 | 71.9% | All right, 93.8% found |
| Traps: numbers near another kind of code | 234 | 12 wrong of the first 192 | | None wrong |

No code was offered in 1,120 messages from 28 kinds of failed sender.

## Platforms

| Platform | Result |
| --- | --- |
| Linux | 100% of the numbers above. The slowest message took under 3 ms, and one of 3 MB about 150 ms, because only the first 20,000 bytes are read |
| Web | The same answer as Linux for every message |
| Android | The same answer as Linux for 4,347 messages, those by others included, through the Kotlin interface and also from four threads. On a phone with Android 17, half took under 0.6 ms, 99 of 100 under 4.5 ms and the slowest 8 ms |

The Android test runs by hand with `tests/android.py`, because GitHub has no phone. It installs nothing.

## Limits

- A message that never uses a word for “code” gives no code.
- Only the digits 0 to 9 are read, not Arabic or full-width ones.
- Lower-case codes without digits are not found. Codes that mix capital and small letters are found only with a digit and on a line of their own.

| Document control | Value |
| --- | --- |
| Status | Development |
| Internal document revision | rev.6 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T00:51:58+00:00 |
