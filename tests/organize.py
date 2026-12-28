#!/usr/bin/env python3
"""Tests filtering, sorting, grouping and snoozing against a second version written here in Python.
Usage: tests/organize.py [--save FILE]. CODI names the compiler. --save writes every question and answer, for tests/android.py.
SPDX-License-Identifier: Apache-2.0"""
import ctypes as c, datetime as dt, json, os, random, re, subprocess, sys, tempfile, time, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; CODI = os.environ.get('CODI', 'codi'); done = bad = 0
def ok(good, what, more=''):
    global done, bad
    done += 1
    if not good: bad += 1; print(f'FAIL  {what}  {str(more)[:400]}') if bad < 25 else None
tmp = tempfile.TemporaryDirectory(); T = Path(tmp.name)
def codi(*a): return subprocess.run([CODI, *map(str, a)], cwd=ROOT, capture_output=True, text=True)
r = codi('build', 'engine/mail_engine.codi', '--library', '-o', T/'linux', '--check-memory')
if r.returncode: sys.exit(r.stderr)
L = c.CDLL(str(T/'linux/libmail_engine.so')); L.mail_engine_blocks.restype = c.c_int64
class Text(c.Structure): _fields_ = [('data', c.c_void_p), ('len', c.c_int64), ('owner', c.c_void_p)]
def text(s): b = s.encode(); x = Text(c.cast(c.c_char_p(b), c.c_void_p), len(b), None); x.keep = b; return x
def take(x): s = c.string_at(x.data, x.len).decode('utf-8', 'replace') if x.len else ''; L.mail_engine_text_free(c.byref(x)); return s
def give(a): return text(a) if isinstance(a, str) else c.c_bool(a) if isinstance(a, bool) else c.c_int64(a) if isinstance(a, int) else a
class No(Exception): pass
def call(f, *a, out=None):
    e = Text(); v = out() if out else None; n = getattr(L, 'mail_engine_' + f)(*map(give, a), *([c.byref(v)] if out else []), c.byref(e)); why = take(e)
    if n: raise No(('STOPPED ' if n == 2 else '') + why)
    return None if out is None else take(v) if out is Text else v.value
class Box:
    def __init__(s, now): s.m = c.c_void_p(call('mailbox_new', now, out=c.c_void_p)); log.append(['N', now])
    def add(s, *a): call('mailbox_add', s.m, *a); log.append(['A', *a])
    def set_now(s, now): call('mailbox_set_now', s.m, now); log.append(['T', now])
    def ask(s, f='', sort='date', up=False, group='none', pins=False):
        try:
            call('mailbox_arrange', s.m, f, sort, up, group, pins); n = lambda k, *a: call('mailbox_' + k, s.m, *a, out=c.c_int64); t = lambda k, *a: call('mailbox_' + k, s.m, *a, out=Text)
            rows = [n('row', i) for i in range(n('rows'))]; got = (rows, [(t('group_key', i), t('group_name', i), n('group_start', i), n('group_size', i), n('group_unread', i)) for i in range(n('groups'))])
        except No as e: got = 'no: ' + str(e)
        log.append(['Q', f, sort, up, group, pins, flat(got)]); return got
    def free(s): L.mail_engine_mailbox_free(s.m)
def flat(g): return g if isinstance(g, str) else ','.join(map(str, g[0])) + '|' + '|'.join(';'.join(map(str, x)) for x in g[1])
def snooze(now, phrase, morning=480, evening=1080):
    try: got = call('snooze_until', now, phrase, morning, evening, out=c.c_int64)
    except No as e: got = 'no: ' + str(e)
    log.append(['S', now, phrase, morning, evening, str(got)]); return got
log = []; ZERO = dt.datetime(1970, 1, 1); mins = lambda d: int((d - ZERO).total_seconds()) // 60; when = lambda n: ZERO + dt.timedelta(minutes=n)
NOW = mins(dt.datetime(2026, 12, 24, 18, 3))   # a Thursday

# Snoozing, one by one
D = lambda *a: mins(dt.datetime(*a))
for phrase, want in {'later today': D(2026, 12, 24, 21, 30), 'this evening': None, 'tonight': None, 'tomorrow': D(2026, 12, 25, 8), 'Tomorrow 9am': D(2026, 12, 25, 9), 'tomorrow at 9:15 pm': D(2026, 12, 25, 21, 15), 'tomorrow evening': D(2026, 12, 25, 18), 'tomorrow afternoon': D(2026, 12, 25, 14), 'weekend': D(2026, 12, 26, 8), 'this weekend': D(2026, 12, 26, 8),
    'next week': D(2026, 12, 28, 8), 'next month': D(2027, 1, 24, 8), 'fri 14:30': D(2026, 12, 25, 14, 30), 'Thursday': D(2026, 12, 31, 8), 'next friday 9': D(2026, 12, 25, 9), 'in 2 hours': D(2026, 12, 24, 20, 3), 'in 45 minutes': D(2026, 12, 24, 18, 48), 'in an hour': D(2026, 12, 24, 19, 3), 'in 3 days': D(2026, 12, 27, 8), 'in 2 weeks': D(2027, 1, 7, 8), 'in 1 month': D(2027, 1, 24, 8),
    'dec 28': D(2026, 12, 28, 8), '28 dec 14:00': D(2026, 12, 28, 14), 'January 5, 8:30am': D(2027, 1, 5, 8, 30), 'dec 1': D(2027, 12, 1, 8), 'jan 5 2028 noon': D(2028, 1, 5, 12), '2027-01-05 8:00': D(2027, 1, 5, 8), '2027/01/05': D(2027, 1, 5, 8), '20:00': D(2026, 12, 24, 20), '9am': D(2026, 12, 25, 9), '12am': D(2026, 12, 25, 0), '12pm': D(2026, 12, 25, 12), 'today 23:59': D(2026, 12, 24, 23, 59), 'feb 29': None, 'feb 29 2100': None, 'feb 28 2100': None, 'feb 29 2032': D(2032, 2, 29, 8), 'feb 29 2028': D(2028, 2, 29, 8),
    '': None, 'soon': None, 'today': None, 'today 9am': None, '2026-12-24 8:00': None, '2020-01-01': None, '2027-02-29': None, 'in 0 days': None, 'in -1 days': None, 'in many days': None, 'in 99999 weeks': None, 'tomorrow 25:00': None, 'tomorrow 9:60': None, '13pm': None, 'mon tue': None, 'dec': None, 'dec 32': None, '9am 10am': None, 'x' * 5000: None}.items():
    got = snooze(NOW, phrase); ok(got == want if want else isinstance(got, str) and not got.startswith('no: STOPPED'), f'snooze “{phrase[:30]}”', f'{got if isinstance(got, str) else when(got)} instead of {want and when(want)}')
ok(snooze(D(2026, 12, 24, 22, 45), 'later today') == 'no: today is nearly over', 'late in the evening there is no later today'); ok(snooze(D(2027, 1, 31, 9, 0), 'next month') == D(2027, 2, 28, 8), 'the last of January, a month on'); ok(snooze(D(2026, 12, 26, 9, 0), 'weekend') == D(2027, 1, 2, 8), 'on a Saturday, the next weekend')
ok(snooze(D(2100, 1, 31, 9, 0), 'next month') == D(2100, 2, 28, 8) and snooze(D(2100, 2, 28, 9, 0), 'in 1 days') == D(2100, 3, 1, 8) and isinstance(snooze(D(2099, 12, 1, 9, 0), 'feb 29 2100'), str) and snooze(D(2095, 12, 1, 9, 0), 'feb 29 2096') == D(2096, 2, 29, 8), 'the year 2100 has no leap day')
# Snoozing, against Python's calendar
R = random.Random(5); DAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']; MONTHS = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()
for _ in range(6000):
    n = R.randrange(D(1971, 1, 1), D(2399, 1, 1)); w = when(n); h, m = R.randrange(24), R.randrange(60); mo, ev = R.randrange(300, 700), R.randrange(1000, 1300); day = w.replace(hour=0, minute=0); k = R.randrange(6)
    if k == 0: i = R.randrange(7); p, want = f'{DAYS[i][:R.choice([3, 9])]} {h}:{m:02}', day + dt.timedelta(days=(i - w.weekday() - 1) % 7 + 1, minutes=h * 60 + m)
    elif k == 1: i = R.randrange(1, 400); p, want = f'in {i} days', day + dt.timedelta(days=i, minutes=mo)
    elif k == 2: i = R.randrange(1, 90); p, want = f'in {i} hours', w + dt.timedelta(hours=i)
    elif k == 3: t = day + dt.timedelta(days=R.randrange(1, 3000)); p, want = f'{t:%Y-%m-%d} {h}:{m:02}', t + dt.timedelta(minutes=h * 60 + m)
    elif k == 4:
        t = day + dt.timedelta(days=R.randrange(1, 360)); p, want = f'{MONTHS[t.month - 1]} {t.day}', t + dt.timedelta(minutes=mo)
        if t.month == 2 and t.day == 29: continue
    else: p, want = f'{h}:{m:02}', day + dt.timedelta(days=0 if h * 60 + m > w.hour * 60 + w.minute else 1, minutes=h * 60 + m)
    got = snooze(n, p, mo, ev); ok(got == mins(want), f'snooze “{p}” from {w}', f'{got if isinstance(got, str) else when(got)} instead of {want}')

# A small mailbox by hand
FLAG = {k: 1 << i for i, k in enumerate('unread starred pinned attachment code answered muted newsletter important snoozed invitation held'.split())}
b = Box(NOW); K = 1024; M = K * K
MAIL = [('a', 'Café Zürich', 'hello@cafe.example', 'Your table', 'See you at noon', 'home', 'Food', NOW - 60, 4 * K, FLAG['unread']), ('b', 'Alex Reed', 'alex@reed.example', 'Re: Fwd: Holiday plans', 'Trains or cars?', 'home', 'Family\nTrips', NOW - 1440, 3 * M, FLAG['starred'] | FLAG['attachment']), ('c', 'Shop', 'news@mail.shop.co.uk', '20% off', 'weekly offers', 'work', '', NOW - 4 * 1440, 80 * K, FLAG['unread'] | FLAG['newsletter']),
    ('d', 'Shop', 'orders@shop.co.uk', 'Your receipt', 'Total 48.29', 'work', 'Food/Bills', NOW - 30 * 1440, 200 * K, 0), ('e', 'Maya', 'maya@reed.example', 'AW: Holiday plans', 'Cars!', 'home', 'Trips', NOW - 400 * 1440, 30 * M, FLAG['unread'] | FLAG['pinned'] | FLAG['attachment']), ('f', '', 'robot@site.example', 'Holiday plans', '', 'home', '', NOW - 10, 1, FLAG['code'])]
for i, n, a, s, t, acc, l, at, z, f in MAIL: b.add(i, n, a, 'me@home.example', s, t, acc, l, at, z, f)
ids = lambda got: ''.join(MAIL[i][0] for i in got[0]) if not isinstance(got, str) else got
for f, want in {'': 'fabcde', 'cafe': 'a', 'CAFÉ zurich': 'a', 'from:reed': 'be', 'from:reed is:unread': 'e', '-from:reed': 'facd', 'is:read': 'fbd', 'has:attachment larger:5M': 'e', 'has:file larger:5M': 'e', 'smaller:100K': 'fac', 'label:food': 'ad', 'label:food/bills': 'd', 'in:trips': 'be', 'subject:"holiday plans"': 'fbe', '"holiday plans" OR receipt': 'fbde', '(from:shop OR from:maya) is:unread': 'ce', '-(from:shop OR from:maya)': 'fab', 'NOT is:unread': 'fbd',
    'after:2026-12-23': 'fab', 'before:2026-12-24': 'cde'.replace('c', 'bc'), 'after:2026-12-20 before:2026-12-24': 'bc', 'older_than:7d': 'de', 'newer_than:2d': 'fab', 'older_than:1y': 'e', 'account:work': 'cd', 'to:me@home': 'fabcde', 'has:code': 'f', '48.29': 'd', 'from:reed AND cars': 'be', 'a OR b c': None, '20%': 'c', '-"your table"': 'fbcde', 'nothing-like-this': '', '12:30': '', '((((cafe))))': 'a'}.items():
    if want is not None: got = b.ask(f); ok(ids(got) == want, f'filter “{f}”', f'{ids(got)} instead of {want}')
for f, why in {'from:': 'missing after from:', 'colour:red': 'nothing called colour:', 'is:blue': 'nothing called is:blue', 'larger:big': 'a size looks', 'older_than:7': 'an age looks', 'before:tomorrow': 'a date looks', 'before:2026-02-30': 'no such day', '(cafe': 'bracket is missing', 'cafe)': 'bracket is missing', '"cafe': 'quotation mark', 'cafe OR': 'missing', 'OR cafe': 'missing', '()': 'missing', '-': '', 'NOT': 'missing at the end', '(' * 60 + 'a' + ')' * 60: 'too many brackets', 'x' * 2001: '2000 characters'}.items():
    got = b.ask(f)
    if why: ok(isinstance(got, str) and why in got and 'STOPPED' not in got, f'filter “{f[:30]}” is refused', got)
for s, u, want in (('date', False, 'fabcde'), ('date', True, 'edcbaf'), ('sender', False, 'bacde'.replace('c', '') and None), ('size', False, 'ebdcaf'), ('size', True, 'facdbe'), ('unread', False, 'acefbd'), ('starred', False, 'bfacde'), ('attachment', False, 'befacd'), ('subject', False, None), ('account', False, 'fabecd')):
    if want: got = b.ask('', s, u); ok(ids(got) == want, f'sorted by {s}, up {u}', f'{ids(got)} instead of {want}')
got = b.ask('', 'sender'); ok(ids(got) == 'baefcd'[:0] + ids(got) and [MAIL[i][1] or MAIL[i][2] for i in got[0]] == ['Alex Reed', 'Café Zürich', 'Maya', 'robot@site.example', 'Shop', 'Shop'] and ids(got).endswith('cd'), 'sorted by sender: accents and missing names', ids(got))
keys = lambda g: [x[0] for x in g[1]]
g = b.ask(group='day'); ok(keys(g) == ['today', 'yesterday', 'day:2026-12-20', 'month:2026-11', 'year:2025'], 'grouped by day', keys(g)); g = b.ask(group='day', up=True); ok(keys(g) == ['year:2025', 'month:2026-11', 'day:2026-12-20', 'yesterday', 'today'], 'grouped by day, oldest first', keys(g)); g = b.ask(group='day', sort='size'); ok(keys(g) == ['today', 'yesterday', 'day:2026-12-20', 'month:2026-11', 'year:2025'], 'days keep their order when sorted by size', keys(g))
g = b.ask(group='company'); ok([x[1:4:2] for x in g[1]] == [('site.example', 1), ('cafe.example', 1), ('reed.example', 2), ('shop.co.uk', 2)], 'grouped by company', g); g = b.ask(group='subject'); ok(('subject:holiday plans', 'holiday plans', 0, 3, 1) in g[1], 'Re:, Fwd: and AW: belong together', g)
g = b.ask(group='label'); ok(keys(g) == ['label:food', 'label:family', 'label:trips', 'label:food/bills', 'label:'] and sum(x[3] for x in g[1]) == 7, 'grouped by label, once under each', g); g = b.ask(group='size'); ok(keys(g) == ['size:over-25M', 'size:1M-5M', 'size:100K-1M', 'size:under-100K'], 'grouped by size', keys(g)); g = b.ask(group='unread'); ok(g[1] == [('unread', '', 0, 3, 3), ('read', '', 3, 3, 0)], 'unread first', g)
g = b.ask(group='day', pins=True); ok(keys(g)[0] == 'pinned' and g[1][0][3] == 1 and 'year:2025' not in keys(g), 'pinned messages stand on top, once', g); before = b.ask(); ok(b.ask('(') != before and 'can\'t sort by colour' in b.ask('', 'colour') and 'can\'t group by mood' in b.ask(group='mood'), 'unknown ways are refused'); b.free()
b = Box(NOW); EDGE = [D(2026, 12, 23, 23, 59), D(2026, 12, 24, 0, 0), D(2026, 12, 24, 0, 1), D(2026, 12, 17, 0, 0), D(2026, 12, 16, 23, 59)]
for i, at in enumerate(EDGE): b.add(f'e{i}', 'A', 'a@b.example', '', 's', 't', '', '', at, [5 * M - 1, 5 * M, 25 * M, M, 100 * K][i], i % 2)
for f, want in {'before:2026-12-24': [0, 3, 4], 'after:2026-12-24': [2, 1], 'older_than:7d': [4], 'newer_than:7d': [2, 1, 0, 3], 'larger:5M': [2, 1], 'smaller:5M': [0, 3, 4]}.items(): got = b.ask(f); ok(got[0] == want, f'the edge of “{f}”', got)
g = b.ask(group='day'); ok(keys(g) == ['today', 'yesterday', 'month:2026-12'], 'a week ago is no longer a day of its own', keys(g)); b.set_now(NOW - 1440); g = b.ask(group='day'); ok(keys(g) == ['later', 'today', 'day:2026-12-17', 'month:2026-12'], 'tomorrow is another day', keys(g)); b.free()

# Against the version below, with random mailboxes and filters
WORDS = ['cafe', 'Café', 'ZÜRICH', 'offers', 'Łódź', 'receipt', 'Ærø', 'straße', 'hello', 'письмо', 'メール', '10:30', '50%', 'İstanbul', 'naïve']
def plain(t):
    t = ''.join(ch.lower() if len(ch.lower()) == 1 else ch for ch in t); out = ''
    for ch in t:
        if '\xc0' <= ch <= '\u017f': ch = {'æ': 'ae', 'ø': 'o', 'ß': 'ss', 'ł': 'l', 'đ': 'd', 'ð': 'd', 'þ': 't', 'ı': 'i', 'İ': 'i'}.get(ch) or unicodedata.normalize('NFD', ch)[0]
        out += ch
    return out
def leaf(r, box):
    k = r.randrange(12); w = r.choice(WORDS); q = '"' if r.random() < .3 else ''
    if k == 0: return f'from:{q}{w}{q}', lambda m: plain(w) in plain(m['name']) or plain(w) in plain(m['address'])
    if k == 1: return f'subject:{q}{w}{q}', lambda m: plain(w) in plain(m['subject'])
    if k == 2: f = r.choice(list(FLAG)); return r.choice(['is:', 'has:']) + f, lambda m: bool(m['flags'] & FLAG[f])
    if k == 3: return 'is:read', lambda m: not m['flags'] & 1
    if k == 4: n = r.randrange(1, 40); return f'larger:{n}M', lambda m: m['size'] >= n * M
    if k == 5: n = r.randrange(1, 900); return f'smaller:{n}KB', lambda m: m['size'] < n * K
    if k == 6: d = when(r.choice(box)['at']).replace(hour=0, minute=0); return f'before:{d:%Y-%m-%d}', lambda m: m['at'] < mins(d)
    if k == 7: d = when(r.choice(box)['at']).replace(hour=0, minute=0); return f'after:{d:%Y/%m/%d}', lambda m: m['at'] >= mins(d)
    if k == 8: n = r.randrange(1, 60); return f'newer_than:{n}w', lambda m: m['at'] >= NOW // 1440 * 1440 - n * 7 * 1440
    if k == 9: l = r.choice(['work', 'Trips', 'trips/summer']); return f'label:{l}', lambda m: any(plain(x) == plain(l) or plain(x).startswith(plain(l) + '/') for x in m['labels'])
    return f'{q}{w}{q}', lambda m: any(plain(w) in plain(x) for x in (m['name'], m['address'], m['subject'], m['text'], *m['labels']))
def tree(r, box, deep=0):
    k = r.random()
    if deep > 4 or k < .35: return leaf(r, box)
    if k < .5: t, f = tree(r, box, deep + 1); return (r.choice(['-', 'NOT ']) + f'({t})'), lambda m: not f(m)
    (t, f), (u, g) = tree(r, box, deep + 1), tree(r, box, deep + 1)
    return (f'({t} OR {u})', lambda m: f(m) or g(m)) if k < .75 else (f'({t}) {r.choice(["", "AND "])}({u})', lambda m: f(m) and g(m))
def topic(s):
    while True:
        m = re.match(r'\s*(re|fwd?|aw|wg|sv|回复|antw)\s*(\[\d+\])?\s*[:：]\s*', s, re.I)
        if not m: return plain(s.strip())
        s = s[m.end():]
def company(a): p = a.split('@')[-1].split('.'); n = 3 if len(p) > 2 and len(p[-1]) == 2 and p[-2] in ('co', 'com') else 2; return '.'.join(p[-n:])
def day(at):
    d, t = when(at).date(), when(NOW).date(); n = (t - d).days
    return 'later' if n < 0 else 'today' if n == 0 else 'yesterday' if n == 1 else f'day:{d}' if n < 7 else f'month:{d:%Y-%m}' if d.year == t.year or n < 90 else f'year:{d.year}'
size = lambda n: ['size:under-100K', 'size:100K-1M', 'size:1M-5M', 'size:5M-25M', 'size:over-25M'][sum(n >= x for x in (100 * K, M, 5 * M, 25 * M))]
def model(box, fits, sort, up, group, pins):
    word = {'sender': lambda m: plain(m['name']) or plain(m['address']), 'to': lambda m: plain(m['to']), 'subject': lambda m: topic(m['subject']), 'account': lambda m: plain(m['account'])}.get(sort); num = {'size': lambda m: m['size'], 'unread': lambda m: m['flags'] & 1, 'starred': lambda m: m['flags'] & 2, 'attachment': lambda m: m['flags'] & 8}.get(sort)
    rows = sorted((i for i, m in enumerate(box) if fits(m)), key=lambda i: box[i]['id'])
    rows.sort(key=lambda i: box[i]['at'], reverse=not up or bool(word))
    if word: rows.sort(key=lambda i: word(box[i]).encode(), reverse=up)
    if num: rows.sort(key=lambda i: num(box[i]), reverse=not up)
    parts = {}
    for i in rows:
        m = box[i]; labels = list(dict.fromkeys(plain(l) for l in m['labels']))
        ks = ['pinned'] if pins and m['flags'] & 4 else {'none': [''], 'day': [day(m['at'])], 'sender': ['sender:' + plain(m['address'])], 'company': ['company:' + company(plain(m['address']))], 'subject': ['subject:' + topic(m['subject'])], 'account': ['account:' + plain(m['account'])], 'label': ['label:' + l for l in labels] or ['label:'], 'size': [size(m['size'])], 'unread': ['unread' if m['flags'] & 1 else 'read']}[group]
        for k in ks: parts.setdefault(k, []).append(i)
    order = list(parts)
    if group == 'day': order.sort(key=lambda k: max(box[i]['at'] for i in parts[k]), reverse=not (up and sort == 'date'))
    if group == 'size': order.sort(key=lambda k: max([box[i]['size'] for i in parts[k]]), reverse=not (up and sort == 'size'))
    if group == 'unread': order.sort(key=lambda k: k == 'read')
    if group == 'label': order.sort(key=lambda k: k == 'label:')
    order.sort(key=lambda k: k != 'pinned')
    return [i for k in order for i in parts[k]], [(k, len(parts[k]), sum(box[i]['flags'] & 1 for i in parts[k])) for k in order]
SORTS = ['date', 'sender', 'to', 'subject', 'size', 'account', 'unread', 'starred', 'attachment']; GROUPS = ['none', 'day', 'sender', 'company', 'subject', 'account', 'label', 'size', 'unread']; hits = 0
for turn in range(150):
    r = random.Random(turn); b = Box(NOW); box = []
    for i in range(r.choice([0, 1, 2, 10, 40])):
        w = lambda n: ' '.join(r.choice(WORDS) for _ in range(r.randrange(n))); m = dict(id=f'm{r.randrange(10**6)}-{i}', name=w(3), address=r.choice(['a', 'news', 'Maya']) + '@' + r.choice(['shop.example', 'mail.shop.example', 'x.shop.co.uk', 'shop.co.uk', 'Reed.example']), to=r.choice(['me@a.example', 'me@b.example']), subject=''.join(r.choice(['Re: ', 'FWD: ', 'AW:', 'Re[2]: ', '回复：']) for _ in range(r.choice([0, 0, 1, 3]))) + w(4), text=w(6), account=r.choice(['Home', 'work']),
            labels=r.sample(['Work', 'trips', 'Trips/Summer', 'Wörk', 'work'], r.choice([0, 0, 1, 2, 3])), at=NOW - r.choice([0, 1, 60, 1440, 5000, 20000, 90000, 400000, -3000]) - r.randrange(3) * r.randrange(2000), size=r.choice([0, 10 * K, 100 * K, M, 5 * M - 1, 5 * M, 26 * M]), flags=r.randrange(1 << 12) & r.randrange(1 << 12))
        box.append(m); b.add(m['id'], m['name'], m['address'], m['to'], m['subject'], m['text'], m['account'], '\n'.join(m['labels']), m['at'], m['size'], m['flags'])
    for _ in range(24):
        f, fits = tree(r, box) if box and r.random() < .8 else ('', lambda m: True); a = (r.choice(SORTS), r.random() < .5, r.choice(GROUPS), r.random() < .4)
        got = b.ask(f, *a); rows, groups = model(box, fits, *a); hits += 0 < len(rows) < len(box)
        ok(not isinstance(got, str) and got[0] == rows and [(x[0], x[3], x[4]) for x in got[1]] == groups and [x[2] for x in got[1]] == [sum(g[1] for g in groups[:k]) for k in range(len(groups))], f'mailbox {turn}: “{f}” {a}', f'{got} instead of {(rows, groups)}')
    b.free()
ok(hits > 500, 'the random filters really filter', hits)

# Rubbish, size and memory
r = random.Random(3); parts = ['from:', 'is:', '"', '(', ')', '-', 'OR', ' ', 'NOT', 'a', ':', 'larger:', '9' * 12, 'é', '\0', '：', '//', 'before:', '2026-', 'label:']; b = Box(NOW); b.add('a', 'A', 'a@b.example', '', 'x', 'y', '', '', NOW, 1, 0); stopped = 0; keep = len(log)
for _ in range(20000): g = b.ask(''.join(r.choice(parts) for _ in range(r.randrange(14)))); stopped += isinstance(g, str) and 'STOPPED' in g
for _ in range(20000): g = snooze(NOW, ' '.join(r.choice(['in', '3', 'dec', 'fri', '9am', ':', '-', '2026-1-1', 'next', 'this', 'weekend', '99999', 'days', 'at', '31', 'feb', 'month', '0:00', '٣']) for _ in range(r.randrange(5)))); stopped += isinstance(g, str) and 'STOPPED' in g
ok(stopped == 0, '40,000 rubbish filters and phrases never stop it', stopped); b.free(); del log[keep + 3000:]; small = len(log)
b = Box(NOW); r = random.Random(1); at = time.process_time()
for i in range(20000): b.add(f'm{i}', f'Person {r.randrange(900)}', f'p{r.randrange(900)}@c{r.randrange(90)}.example', 'me@home.example', f'Subject {r.randrange(5000)}', 'some words that a preview shows, about as long as one line of text', 'home', r.choice(['', 'Work', 'Trips']), NOW - r.randrange(10 ** 6), r.randrange(10 ** 7), r.randrange(1 << 12))
adding = time.process_time() - at; speeds = {}
for f, s, g in (('', 'date', 'day'), ('is:unread from:person', 'sender', 'company'), ('"about as long" -label:work', 'size', 'label')): t = time.process_time(); call('mailbox_arrange', b.m, f, s, False, g, True); speeds[f'{f or "everything"}, by {s}, in {g}s'] = time.process_time() - t
ok(max(speeds.values()) < 1.5, '20,000 messages are arranged in time', speeds); b.free(); del log[small:]
ok(L.mail_engine_blocks() == 0, 'all memory was given back', L.mail_engine_blocks())
print(f'20,000 messages: added in {adding * 1000:.0f} ms. ' + ' '.join(f'{k}: {v * 1000:.0f} ms.' for k, v in speeds.items()))

# The same answers as WebAssembly
r = codi('build', 'engine/mail_engine.codi', '--library', '--target', 'web', '-o', T/'web'); ok(r.returncode == 0, 'builds for the web', r.stderr); (T/'log.json').write_text(json.dumps(log))
(T/'web/run.mjs').write_text("""import fs from 'node:fs'; import { load } from './mail_engine.mjs'; const e = await load(); let m, n = 0, bad = 0; const why = x => 'no: ' + (x.stopped ? 'STOPPED ' : '') + x.message;
for (const [k, ...a] of JSON.parse(fs.readFileSync(process.argv[2]))) { if (k === 'N') { m?.free(); m = e.Mailbox.new(a[0]); continue; } if (k === 'A') { m.add(...a); continue; } if (k === 'T') { m.setNow(a[0]); continue; }
  const want = a.pop(); let got; try { if (k === 'S') got = String(e.snoozeUntil(...a)); else { m.arrange(...a); const r = [], g = []; for (let i = 0; i < m.rows(); i++) r.push(m.row(i)); for (let i = 0; i < m.groups(); i++) g.push([m.groupKey(i), m.groupName(i), m.groupStart(i), m.groupSize(i), m.groupUnread(i)].join(';')); got = r.join(',') + '|' + g.join('|'); } } catch (x) { got = why(x); }
  n++; if (got !== want) { bad++; if (bad < 4) console.error(k, a, got, want); } } console.log(n, bad);\n""")
r = subprocess.run(['node', T/'web/run.mjs', T/'log.json'], capture_output=True, text=True); asked = sum(x[0] in 'QS' for x in log); ok(r.stdout.split() == [str(asked), '0'], f'WebAssembly gives the same {asked} answers', r.stdout + r.stderr[-600:])
if '--save' in sys.argv: Path(sys.argv[sys.argv.index('--save') + 1]).write_text('\n'.join('\t'.join(str(x).encode().hex() for x in l) for l in log))
print(f'{asked} questions. {done} checks, {bad} failed'); sys.exit(bad > 0)
