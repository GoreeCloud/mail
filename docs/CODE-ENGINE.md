# Code engine

The part of Mail that every app shares. It finds a sign-in code in a message and decides whether its sender is proven. It is written in [Codi](https://github.com/GoreeCloud/codi), so Linux, the web and Android can use one source. It has no access to files, the network or the clock.

> **Development.** No app uses it yet. It reached its goals in the fourth exam, with number codes. See the results below.

## Try it

You need the Codi compiler, clang with `wasm-ld`, Node and Python 3.

```sh
CODI=/path/to/codi python3 tests/engine.py
tests/fetch-others.sh /tmp/others
tests/fetch-packs.py /tmp/others    # by hand only: two more projects, without a fixed revision
CODI=/path/to/codi python3 tests/engine.py --others /tmp/others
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
- **Capital and small letters together,** as in `aK3mQ9xTz4`, count inside a line only at its end, right behind a label for a code and a colon. A name such as `iPhone15` does not count.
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

## Results with messages by others, December 24 and 25, 2026

Twenty-two open-source projects publish the texts of their emails, translated by many people. The engine reads them with made-up codes in the format that each project uses. Each time, the rules were improved with projects that count as seen, then frozen, and then measured once with new ones.

| Texts | Messages | Language versions, at most | Codes found before | Codes found after | Offered codes that were right |
| --- | --- | --- | --- | --- | --- |
| Keycloak, Hanko: seen first | 370 | 40 | 43.0% | 98.8% | 170 of 170 |
| **Zitadel, Appwrite, Firefox accounts, Ory Kratos: first exam** | 1,662 | 81 | 52.8% | **93.2%** (758 of 813) | **758 of 758** |
| **Ghost, Rocket.Chat, Matrix Authentication Service, a Nextcloud app: second exam** | 432 | 62 | Not measured | **91.0%** (171 of 188) | **171 of 171** |
| **EmailAuth of MediaWiki, Odoo, authentik, Rallly, HumHub, Nextcloud Registration, Cal.com: third exam** | 459 | 93 | Not measured | **74.3%** (194 of 261) | **194 of 194** |
| **GitLab, Documenso, Moodle, WordPress Two-Factor, EspoCRM: fourth exam** | 99 | 78 | Not measured | **99.0%** (98 of 99) | **98 of 98** |

- **At least 98% of offered codes right: met in all four exams.** All 1,221 offered codes were right. All 1,291 messages without a code stayed silent too.
- **At least 95% of codes found: met in the fourth exam, not in the first three.**
- **The third exam failed because of one kind of code.** HumHub and Nextcloud Registration use capital and small letters, and the engine offered none of those inside a line: 1 of 63 found. The five projects with number codes reached 97.5% (193 of 198). A rule for such codes was written before that exam, from the way both projects make their codes, and was added and made stricter after it. Both now count as seen, and 56 of their 63 codes are found.
- **What the fourth exam does not show:** all its codes are numbers. How many codes in capital and small letters are found in unseen mail is not measured.
- The misses in the other ten projects of the last two exams were never looked at.
- All twelve seen projects together reach 98.5% (1,218 of 1,236). That is no fair result, because the rules have seen them.
- Eight of the eleven codes still missing in the first ten projects stand in translations that lost the word for “code”.
- About half of the Firefox messages also show the code in the subject, which is easier.

In the last two exams, a language counts only when the sentence with the code is really translated. Projects were chosen for their translations, before a single result was known. GitLab was picked for the third exam at first and then moved to the fourth. The code length was read in each project's source, except for authentik, Documenso and EmailAuth, where 6 digits are assumed.

`tests/fetch-others.sh` downloads the texts at fixed revisions. Moodle and WordPress keep no fixed ones, so `tests/fetch-packs.py` gets those by hand and prints a checksum; on December 25 it began with `f7bf0a06`. The texts keep their own licenses and are not copied here. **Never look at a single miss in unseen projects and then change a rule.** Once that happens they count as seen, and new ones are needed. The twelve in `SEEN` of `tests/others.py` do.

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
| Android | The same answer as Linux for 4,926 messages, those by others included, through the Kotlin interface and also from four threads. On a phone with Android 17, half took under 0.6 ms, 99 of 100 under 4.9 ms and the slowest 24 ms |

The Android test runs by hand with `tests/android.py`, because GitHub has no phone. It installs nothing.

## Limits

- A message that never uses a word for “code” gives no code.
- Only the digits 0 to 9 are read, not Arabic or full-width ones.
- Lower-case codes without digits are not found. Codes that mix capital and small letters are found alone on a line or at the end of a line behind a label. Without a digit, or with digits only at the end, their letters must change often, or they could be a name.
- Codes with `_` in them are not found.

| Document control | Value |
| --- | --- |
| Status | Development |
| Internal document revision | rev.7 |
| External document version | 1.0.0 |
| Last edited | 2026-12-25T16:01:40+00:00 |
