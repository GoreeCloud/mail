# Code engine

The part of Mail that every app shares. It finds a sign-in code in a message and decides whether its sender is proven. It is written in [Codi](https://github.com/GoreeCloud/codi), so Linux, the web and Android can use one source. It has no access to files, the network or the clock.

> **Development.** No app uses it yet, and it does not meet its goal for finding codes yet. See the results below.

## Try it

You need the Codi compiler, clang with `wasm-ld`, Node and Python 3.

```sh
CODI=/path/to/codi python3 tests/engine.py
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

## How a code is copied

As the message shows it. A dash stays, because a site may ask for it. A space goes, and so does `G-`.

## Results with real mail, December 24, 2026

The founder let his own mailbox be used. 29 messages were tested: 18 with a code and 11 without. Codes, names, addresses and links were replaced first, the copies were deleted afterwards, and nothing from them is in this repository.

| | First try | After the fixes |
| --- | --- | --- |
| Codes offered exactly as shown | 14 of 18 | 18 of 18 |
| Codes offered without their dash | 2 | 0 |
| Codes not offered | 2 | 0 |
| Codes offered in messages without one | 0 of 11 | 0 of 11 |

**The first try is the fair result.** It did not reach either goal below. The faults were a dash that was dropped, a sender that Gmail had proven through its parent domain, and a code in capital and small letters. The second column only shows that these are fixed: the rules have now seen these messages. They are few, all in English, and from one mailbox.

## Results with made-up mail, December 24, 2026

The same person wrote the rules and these messages, so they say less than real mail.

| Set | Messages | First try: stamps that were right | First try: codes found | Now |
| --- | --- | --- | --- | --- |
| Known, written with the rules | 640 (558 at first) | 306 of 306 | 98.7% | All right, all found |
| Second | 360 | 144 of 152 (94.7%) | 72.0% | All right, all found |
| Third | 376 | 204 of 204 | 94.4% | All right, all found |
| **Final, rules not changed for it** | 224 | **92 of 92** | **71.9%** | The same |

- **At least 98% of stamps right: met** in the final set.
- **At least 95% of codes found: not met** on wording it has not seen. It fails by staying silent, never by a wrong stamp.
- No code was offered in 1,120 messages from 28 kinds of failed sender.
- Linux and WebAssembly gave the same answers for every message.
- Most messages take well under a millisecond. One of 3 MB took 81 ms, because only the first 20,000 bytes are read.

The final set must keep giving no wrong stamp. Its share of found codes is printed on every run and does not stop the build, so the gap stays visible.

## Limits

- Android is not tested yet.
- A message that never uses a word for “code” gives no stamp.
- Only the digits 0 to 9 are read, not Arabic or full-width ones.
- Lower-case codes without digits are not found. Codes that mix capital and small letters are found only with a digit and on a line of their own.
- Filters are not part of the engine yet.

| Document control | Value |
| --- | --- |
| Status | Development |
| Internal document revision | rev.2 |
| External document version | 1.0.0 |
| Last edited | 2026-12-24T23:13:49+00:00 |
