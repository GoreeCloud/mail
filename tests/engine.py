#!/usr/bin/env python3
"""Tests the code engine on Linux and as WebAssembly. Usage: tests/engine.py [-v] [--save FILE] [--others FOLDER]. CODI names the compiler.
--save writes every question and answer, for tests/android.py. --others also measures the messages of tests/fetch-others.sh.
SPDX-License-Identifier: Apache-2.0"""
import collections, ctypes as c, json, os, random, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import messages
ROOT = Path(__file__).resolve().parent.parent; CODI = os.environ.get('CODI', 'codi'); HOST = 'mx.mailhost.example'
SETS = [('known', messages.make())]
import second, third, fourth, traps; SETS += [('second', second.make()), ('third', third.make()), ('fourth', fourth.make())]
done = bad = 0
def ok(good, what, more=''):
    global done, bad
    done += 1
    if not good: bad += 1; print(f'FAIL  {what}  {str(more)[:300]}')

tmp = tempfile.TemporaryDirectory(); T = Path(tmp.name)
def codi(*a): r = subprocess.run([CODI, *map(str, a)], cwd=ROOT, capture_output=True, text=True); return r
r = codi('build', 'engine/mail_engine.codi', '--library', '-o', T / 'linux', '--check-memory')
if r.returncode: sys.exit(r.stderr)
L = c.CDLL(str(T / 'linux/libmail_engine.so')); L.mail_engine_blocks.restype = c.c_int64
class Text(c.Structure): _fields_ = [('data', c.c_void_p), ('len', c.c_int64), ('owner', c.c_void_p)]
def text(s): b = s.encode('utf-8', 'surrogateescape'); x = Text(c.cast(c.c_char_p(b), c.c_void_p), len(b), None); x.keep = b; return x
def take(x): s = c.string_at(x.data, x.len).decode('utf-8', 'replace') if x.len else ''; L.mail_engine_text_free(c.byref(x)); return s
def call(f, *a, out):
    v, e = out(), Text(); n = getattr(L, 'mail_engine_message_' + f)(*a, c.byref(v), c.byref(e)); why = take(e)
    if n: raise RuntimeError(why)
    return take(v) if out is Text else v.value
def read(head, subject, body, name='Service', provider=HOST):
    m = c.c_void_p(call('read', *map(text, (provider, head, name, subject, body)), out=c.c_void_p))
    try: return {k: call(k, m, out=t) for k, t in (('code', Text), ('held', c.c_bool), ('trust', Text), ('reason', Text), ('site', Text), ('minutes', c.c_int64))}
    finally: L.mail_engine_message_free(m)

# Codes
good = messages.head('northpass.example'); everything = []; slow = 0
for title, set_ in SETS:
    n = collections.Counter(); lang = collections.defaultdict(collections.Counter)
    for group, s, t, want in set_:
        at = time.process_time(); got = read(good, s, t); slow = max(slow, time.process_time() - at); everything.append([HOST, good, 'Service', s, t, got])
        code = got['code']; what = 'right' if want and code == want else 'missed' if want and not code else 'wrong' if code else 'nothing'
        n[what] += 1; lang[group.split(',')[0] if want else 'nothing'][what] += 1
        if '-v' in sys.argv and what in ('missed', 'wrong'): print(f'  {what:7}{group}: wanted {want}, got {code!r}')
    offered = n['right'] + n['wrong']; real = n['right'] + n['missed'] + sum(1 for g, s, t, w in set_ if w) - n['right'] - n['missed']
    precise = n['right'] / max(offered, 1); found = n['right'] / max(real, 1)
    print(f"{title}: {len(set_)} messages in {len(lang) - 1} languages. {offered} stamps offered, {precise:.1%} right. {found:.1%} of {real} real codes found. {n['wrong']} wrong, {n['missed']} missed.")
    ok(precise >= .98, f'{title}: at least 98% of stamps are right', precise); 
    # The fourth set was unseen once. Its share is printed, not required.
    if title != 'fourth': ok(found >= .95, f'{title}: at least 95% of codes are found', found)
wrong = 0
for group, s, t, want in traps.make(): got = read(good, s, t); everything.append([HOST, good, 'Service', s, t, got]); wrong += bool(got['code'])
ok(wrong == 0, f'no code is offered in {len(traps.make())} messages with a number below another kind of code', wrong)
ok(len(SETS[0][1]) >= 600, 'at least 600 messages', len(SETS[0][1]))

if '--others' in sys.argv:
    import others
    for title, names in (('seen', others.SEEN), ('unseen', others.UNSEEN)):
        home = Path(sys.argv[sys.argv.index('--others') + 1]); names = [x for x in names if x not in others.PACKS or (home/x).exists() or print(f'  {x}: not downloaded, see tests/fetch-packs.py')]
        n = collections.Counter(); langs = set()
        for name, set_ in others.make(home, names).items():
            before = n.copy()
            ok(len(set_) > 3, f'{name}: has messages', len(set_))
            for lang, group, s, t, want in set_: got = read(good, s, t); everything.append([HOST, good, 'Service', s, t, got]); code = got['code']; n['right' if want and code == want else 'missed' if want and not code else 'wrong' if code else 'nothing'] += 1; langs.add(lang)
            own = n - before; print(f"  {name}: {own['right']} of {own['right'] + own['missed']} codes found, {own['wrong']} wrong, {own['nothing']} silent")
        precise = n['right'] / max(1, n['right'] + n['wrong']); found = n['right'] / max(1, n['right'] + n['missed'])
        print(f"By others, {title}: {n.total()} messages in {len(langs)} languages. {n['right'] + n['wrong']} stamps offered, {precise:.1%} right. {found:.1%} of {n['right'] + n['missed']} real codes found. {n['nothing']} without a code stayed silent.")
        ok(precise >= .98, f'by others, {title}: at least 98% of stamps are right', precise); ok(found >= .95, f'by others, {title}: at least 95% of codes are found', found)

# Senders. The same message each time; only the head changes.
S, B = 'Your sign-in code', 'Your verification code is 482913. It expires in 10 minutes.'
def sender(what, trust, reason, head, name='Service', provider=HOST):
    g = read(head, S, B, name, provider); offered = trust in ('proven', 'unchecked')
    ok(g['trust'] == trust and g['reason'] == reason and g['held'] != offered and g['code'] == ('482913' if offered else ''), what, g); everything.append([provider, head, name, S, B, g])
h = messages.head; d = 'northpass.example'
sender('DMARC passes', 'proven', 'proven', h(d))
sender('DMARC passes, in capitals and over two lines', 'proven', 'proven', 'AUTHENTICATION-RESULTS: MX.MailHost.example 1;\r\n\tdmarc=PASS (p=REJECT) header.from=NorthPass.example\r\nFrom: no-reply@NORTHPASS.example\r\n')
sender('no DMARC, but signed by the same domain', 'proven', 'proven', h(d, 'dkim=pass header.d={d}'))
sender('no DMARC, signed by the parent domain', 'proven', 'proven', h('mail.' + d, 'dkim=pass header.i=@northpass.example'))
sender('no DMARC, sent by the same domain', 'proven', 'proven', h(d, 'spf=pass smtp.mailfrom=bounce@{d}'))
sender('DMARC passes for the parent domain', 'proven', 'proven', h('mail.' + d, 'dmarc=pass (p=REJECT) header.from=northpass.example'))
sender('DMARC passes for the parent domain, sent on by a second provider', 'proven', 'proven', h('mail.' + d, 'dkim=pass header.i=@mail.northpass.example; dkim=pass header.i=@relay.example; spf=pass smtp.mailfrom=bounce@relay.example; dmarc=pass header.from=northpass.example') + 'Authentication-Results: relay.example; dmarc=pass header.from=mail.northpass.example\r\n')
sender('no provider results are expected', 'unchecked', 'unchecked', f'From: a@{d}\r\n', provider='')
FAILED = [
 ('DMARC fails', 'failed', 'failed', h(d, 'dmarc=fail header.from={d}; dkim=pass header.d={d}')),
 ('DMARC fails, but SPF passes', 'failed', 'failed', h(d, 'spf=pass smtp.mailfrom=a@{d}; dmarc=fail header.from={d}')),
 ('DMARC passes for another domain', 'failed', 'other_domain', h(d, 'dmarc=pass header.from=elsewhere.example')),
 ('DMARC passes for a part of the domain', 'failed', 'other_domain', h(d, 'dmarc=pass header.from=user.{d}')),
 ('DMARC passes for a name that only ends the same', 'failed', 'other_domain', h(d, 'dmarc=pass header.from=pass.example')),
 ('DMARC passes for `example`', 'failed', 'other_domain', h(d, 'dmarc=pass header.from=example')),
 ('DMARC passes without a domain', 'failed', 'other_domain', h(d, 'dmarc=pass')),
 ('two DMARC results that differ', 'failed', 'failed', h(d, 'dmarc=pass header.from={d}; dmarc=none header.from={d}')),
 ('signed by a stranger', 'unproven', 'unproven', h(d, 'dkim=pass header.d=elsewhere.example')),
 ('signed by a name that only ends the same', 'unproven', 'unproven', h(d, 'dkim=pass header.d=pass.example')),
 ('signed by a part of the domain', 'unproven', 'unproven', h(d, 'dkim=pass header.d=user.{d}')),
 ('signed by `example`', 'unproven', 'unproven', h(d, 'dkim=pass header.d=example')),
 ('sent by a stranger', 'unproven', 'unproven', h(d, 'spf=pass smtp.mailfrom=a@elsewhere.example')),
 ('nothing passes', 'unproven', 'unproven', h(d, 'dkim=none; spf=softfail smtp.mailfrom=a@{d}; dmarc=none header.from={d}')),
 ('the DMARC lookup broke', 'unproven', 'unproven', h(d, 'dkim=pass header.d={d}; dmarc=temperror header.from={d}')),
 ('no results at all', 'unproven', 'unproven', f'From: a@{d}\r\n'),
 ('results by somebody else', 'unproven', 'unproven', h(d, provider='mx.evil.example')),
 ('results by a name that only begins the same', 'unproven', 'unproven', h(d, provider=HOST + '.evil.example')),
 ('a forged second result below the real one', 'failed', 'failed', h(d, 'dmarc=fail header.from={d}') + f'Authentication-Results: {HOST}; dmarc=pass header.from={d}\r\n'),
 ('a pass hidden in a comment', 'unproven', 'unproven', h(d, 'spf=none (x; dmarc=pass header.from={d}) smtp.mailfrom=a@b.example')),
 ('a pass hidden in quotes', 'unproven', 'unproven', h(d, 'spf=none smtp.mailfrom="x; dmarc=pass header.from={d}; "@b.example')),
 ('a comment that never ends', 'unproven', 'unreadable', h(d, 'spf=none (x; dmarc=pass header.from={d}')),
 ('a pass in the text below the head', 'unproven', 'unproven', f'From: a@{d}\r\n\r\nAuthentication-Results: {HOST}; dmarc=pass header.from={d}\r\n'),
 ('two From fields', 'failed', 'no_single_sender', h(d) + 'From: a@elsewhere.example\r\n'),
 ('two addresses in From', 'failed', 'no_single_sender', f'Authentication-Results: {HOST}; dmarc=pass header.from={d}\r\nFrom: a@{d}, b@elsewhere.example\r\n'),
 ('two addresses in brackets', 'failed', 'no_single_sender', f'Authentication-Results: {HOST}; dmarc=pass header.from={d}\r\nFrom: <a@{d}> <b@elsewhere.example>\r\n'),
 ('no From', 'failed', 'no_single_sender', f'Authentication-Results: {HOST}; dmarc=pass header.from={d}\r\n'),
 ('look-alike letters in the domain', 'failed', 'no_single_sender', f'Authentication-Results: {HOST}; dmarc=pass header.from=northp\u0430ss.example\r\nFrom: a@northp\u0430ss.example\r\n'),
]
for x in FAILED: sender(*x)
sender('a name that claims another domain', 'failed', 'name_claims_other', h('elsewhere.example'), name='help@northpass.example')
sender('a name that claims another domain, without provider results', 'failed', 'name_claims_other', 'From: a@elsewhere.example\r\n', name='Northpass (help@northpass.example)', provider='')
sender('a name that repeats its own domain', 'proven', 'proven', h(d), name='help@mail.northpass.example')
offered = sum(bool(read(x[3], s, t)['code']) for x in FAILED for g, s, t, w in SETS[0][1][:40]); ok(offered == 0, f'no code is offered in {len(FAILED) * 40} messages from failed senders', offered)

# A message that names the site itself, and details.
g = read(h(d), S, 'Your code is 111222.\n\n@northpass.example #482913'); ok(g['code'] == '482913' and g['site'] == d, 'a code bound to its site', g)
g = read(h(d), S, 'Your code is below.\n\n@bank.example #482913'); ok(g['held'] and not g['code'] and g['reason'] == 'other_site' and g['site'] == 'bank.example', 'a code for another site is held back', g)
for t, want in (('It expires in 10 minutes.', 10), ('Valid for 2 hours.', 120), ('Er ist 15 Minuten gültig.', 15), ('有効期限は30分です。', 30), ('Il expire dans 1 heure.', 60), ('Do not share it.', 0)):
    g = read(h(d), S, f'Verification code: 482913\n{t}'); ok(g['minutes'] == want and g['code'] == '482913', f'time: {t}', g)
for s, t, want, what in (('Code', 'Your verification code is 482913 10 minutes', '482913', 'a number right behind the code'), ('Sign in', 'Your verification code: 2024', '2024', 'a code that looks like a year'), ('Sign in', 'Sign in before December 31, 2026 to keep your code.', '', 'a year'), ('x', 'Your verification code: 482913.', '482913', 'a full stop behind it'), ('Sign in', 'In order to sign in, enter this code: 482913', '482913', '“in order to”'),
    ('x', 'Verification code: 482.913', '', 'a decimal number'), ('x', 'Verification code: 48291348291', '', 'too long'), ('x', 'Verification code: 123', '', 'too short'), ('', '', '', 'an empty message'), ('Security code', 'Visit https://x.example/482913', '', 'a number in a link')):
    g = read(h(d), s, t); ok(g['code'] == want, what, g)

# A code is copied as the message shows it: a dash stays, a space goes. Taken from what real messages look like.
for s, t, want, what in (('Your sign-in code', 'Use this code to sign in:\n\nRWTK-52H7\n\nIt expires in 10 minutes.', 'RWTK-52H7', 'letters and digits with a dash'), ('Kiln confirmation code: 482-913', 'Please use the code below.\n482-913\nThank you.', '482-913', 'a dash in the subject and in the text'),
    ('Confirmation code: 482913', 'Please use the code below.\n482-913', '482913', 'the same code with and without a dash'), ('Your sign-in code', 'Verification code: 482 913', '482913', 'a space'), ('Your code', 'Your verification code is G-482913', '482913', '`G-` is not part of the code'),
    ('Your temporary login code', 'Log in to Kiln\nT4mxru\nSign in with a link\nNever share this code.', 'T4mxru', 'capital and small letters on a line of their own'), ('Your temporary login code', 'Log in to Kiln with T4mxru today.', '', 'the same inside a sentence'),
    ('Your temporary login code', 'Never share this code.\nMcKinley\nKiln Team', '', 'a name on a line of its own'), ('Your new iPhone17', 'Never share this with anyone.\niPhone17\nSee you soon.', '', 'a product on a line of its own'), ('Sign-in code', 'Call 512-555-0142 for help.', '', 'a phone number'),
    ('Verify your account', 'Verification code: aK3mQ9xTz4\nContinue on the page.', 'aK3mQ9xTz4', 'capital and small letters behind a colon'), ('Dein Zugang', 'Zum Anmelden bitte eingeben.\nBestätigungscode: hT4xWq', 'hT4xWq', 'the same in German'), ('Iniciar sesión', 'Código de verificación: Rm7kPz', 'Rm7kPz', 'the same, with words between'), ('ログイン', '認証コード：Zk4mTq', 'Zk4mTq', 'the same in Japanese'),
    ('Sign in', 'Verification code: aQmTzKrW', 'aQmTzKrW', 'letters only that change often'), ('Your sign-in code', 'Use this:\nqWmTzK\nIt works once.', 'qWmTzK', 'the same on a line of its own'), ('Prijava', 'Kontrolni kôd: gkMkkeCFY6', 'gkMkkeCFY6', 'a Croatian spelling'), ('Пријава на налог', 'Кôд за потврђивање: GSpBEoC2sr', 'GSpBEoC2sr', 'a Serbian spelling'), ('เข้าสู่ระบบ', 'รหัส: k3n7sg', 'k3n7sg', 'small letters and digits behind a colon'),
    ('Sign in', 'Verification code: McKinley', '', 'a name behind a colon'), ('Sign in', 'Verification code: YouTube', '', 'a site behind a colon'), ('Sign in', 'Your code: iPhone15 and more', '', 'a product inside a line'),
    ('Sign in', 'Verification code: see kLmN4pQr below in the app', '', 'the same in the middle of a line'), ('Weekly call', 'Join the meeting\nMeeting ID: 812 3456 7890\nPasscode: aB3xYz', '', 'the passcode of a meeting'), ('New sign-in', 'Your verification code is 482913.\nDevice: iPhone15\nUsername: aK3mQ9xT', '482913', 'a device and a name below the code'), ('Verify your account', 'Enter your verification code on the page.\nUsername: aK3mQ9xT', '', 'a name on the next line'), ('Sign in', 'Verification code for: Maya82', '', 'a name with a number'), ('Sign in to save', 'Voucher code: aB3xYzQ4', '', 'a voucher'), ('Sign in to your account', 'Tracking code: aB3xYzQ4', '', 'a parcel'), ('Sign in', 'Invite code: hT4xWqLp', '', 'an invitation'), ('Your licence', 'Sign in to download it.\nLicence key code: hT4xWqLp', '', 'a licence')):
    g = read(h(d), s, t); ok(g['code'] == want, what, g); everything.append([HOST, h(d), 'Service', s, t, g])

# Every word in the lists does its job.
src = (ROOT / 'engine/words.codi').read_text(encoding='utf-8')
def words(name): return next(l for l in src.split('\n') if l.startswith(f'pub const {name} ')).split('"')[1].split('\\n')
for w in words('STRONG'): g = read(h(d), 'Hello', f'{w}: 482913'); ok(g['code'] == '482913', f'a code after “{w}”', g)
for w in words('SOFT'): g = read(h(d), 'Sign in', f'{w} 482913'); ok(g['code'] == '482913', f'a code after “{w}” in a message about signing in', g); g = read(h(d), 'Hello', f'{w} 482913'); ok(not g['code'], f'no code after “{w}” in another message', g)
for w in words('TYPE'): g = read(h(d), 'Sign in', f'{w} 482913'); ok(g['code'] == '482913', f'a code after “{w}”', g); g = read(h(d), 'Sign in', f'{w} 482913 for a discount'); ok(not g['code'], f'no code after “{w}” in a sale', g)
for w in words('OTHER'): g = read(h(d), 'Sign in to see your verification code', f'{w} 482913'); ok(not g['code'], f'no code after “{w}”', g)

# Rubbish never stops it, and every piece of memory comes back.
r = random.Random(7); parts = ['Authentication-Results:', HOST, ';', 'dmarc=pass', 'From:', '<', '>', '@', '"', '(', ')', '\\', '\r\n', '\n ', 'code is ', '482913', 'G-', '-', '\u0130', '验证码', '\udcff', '\udcc3', '\0', ' ', '#', '9' * 30, 'ß', '😀']
broke = 0
for _ in range(4000):
    a = [''.join(r.choice(parts) for _ in range(r.randint(0, 40))) for _ in range(4)]
    try: read(*a[:3], name=a[3])
    except RuntimeError as e: broke += 1; print('   ', e, a) if broke < 4 else None
ok(broke == 0, '4,000 messages of rubbish', broke)
big = 'Your verification code is 482913. ' + 'word 1234 code ' * 200000; at = time.process_time(); read(h(d), S * 5000, big); took = time.process_time() - at; ok(took < 1, 'a message of 3 MB takes under a second', took)
ok(L.mail_engine_blocks() == 0, 'all memory was given back', L.mail_engine_blocks())
print(f'Slowest message: {slow * 1000:.1f} ms. The 3 MB one: {took * 1000:.0f} ms.')

# What it may do, and the same answers as WebAssembly.
r = codi('permissions', 'engine/mail_engine.codi'); ok('nothing' in r.stdout.lower() or 'no permission' in r.stdout.lower(), 'needs no permission', r.stdout)
r = codi('build', 'engine/mail_engine.codi', '--library', '--target', 'web', '-o', T / 'web'); ok(r.returncode == 0, 'builds for the web', r.stderr)
(T / 'all.json').write_text(json.dumps([e for e in everything if not any('\ud800' <= x <= '\udfff' for y in e[:5] for x in y)]))
(T / 'web/run.mjs').write_text("import fs from 'node:fs'; import { load } from './mail_engine.mjs'; const e = await load(); let n = 0, bad = 0;\nfor (const [p, h, a, s, t, w] of JSON.parse(fs.readFileSync(process.argv[2]))) { const m = e.Message.read(p, h, a, s, t); const g = { code: m.code(), held: m.held(), trust: m.trust(), reason: m.reason(), site: m.site(), minutes: Number(m.minutes()) }; m.free(); n++; if (JSON.stringify(g) !== JSON.stringify(w)) { bad++; if (bad < 4) console.error(s, g, w); } }\nconsole.log(n, bad);\n")
r = subprocess.run(['node', T / 'web/run.mjs', T / 'all.json'], capture_output=True, text=True); ok(r.returncode == 0 and r.stdout.split() == [str(len(everything)), '0'], f'WebAssembly gives the same {len(everything)} answers', r.stdout + r.stderr)
if '--save' in sys.argv:
    hexed = lambda x: x.encode().hex()
    Path(sys.argv[sys.argv.index('--save') + 1]).write_text('\n'.join('\t'.join(map(hexed, [*e[:5], '\1'.join([e[5]['code'], str(e[5]['held']).lower(), e[5]['trust'], e[5]['reason'], e[5]['site'], str(e[5]['minutes'])])])) for e in everything if not any('\ud800' <= x <= '\udfff' for y in e[:5] for x in y)))
print(f'{done} checks, {bad} failed'); sys.exit(bad > 0)
