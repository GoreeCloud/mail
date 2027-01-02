#!/usr/bin/env python3
"""Tests the program that reads messages: right answers, next to Python's own reader, hostile and damaged messages, and attempts to
break out. Usage: tests/reader.py [AMOUNT] [SEED]. Every message is made up here. CARGO names the Rust tool. SPDX-License-Identifier: Apache-2.0"""
import base64, concurrent.futures, json, os, random, re, socket, struct, subprocess, sys, tempfile, time, zlib
from email import message_from_bytes, policy
from email.message import EmailMessage
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; AMOUNT = int(sys.argv[1]) if len(sys.argv) > 1 else 300; SEED = int(sys.argv[2]) if len(sys.argv) > 2 else random.randrange(1 << 32); R = random.Random(SEED); CARGO = os.environ.get('CARGO', 'cargo'); done = bad = 0
def ok(good, what, more=''):
    global done, bad
    done += 1; bad += not good
    if not good: print(f'FAIL  {what}  {str(more)[:500]}', flush=True)
    return good
def build(*more, to):
    r = subprocess.run([CARGO, 'build', '--release', '--locked', '--target-dir', str(to), *more], cwd=ROOT/'reader', capture_output=True, text=True); return ok(r.returncode == 0 and 'warning' not in r.stderr, 'builds without a warning', r.stderr[-1500:]) and to/'release/mail-reader'
class Reader:
    def __init__(self, program): self.p = subprocess.Popen([str(program), '127.0.0.1:0'], stdout=subprocess.PIPE, text=True); self.port = int(self.p.stdout.readline().rsplit(':', 1)[1])
    def send(self, *pieces, wait=0):
        with socket.create_connection(('127.0.0.1', self.port), timeout=30) as c:
            for x in pieces: c.sendall(x); time.sleep(wait)
            c.shutdown(socket.SHUT_WR); out = b''
            while d := c.recv(1 << 20): out += d
            return out
    def read(self, raw): return json.loads(self.send(b'message %d\n' % len(raw), raw))
    def icons(self, page): return json.loads(self.send(b'icons %d\n' % len(page), page))
    def picture(self, raw): head, _, data = self.send(b'picture %d\n' % len(raw), raw).partition(b'\n'); return data if head == b'ok %d' % len(data) else head.decode()
    def part(self, raw, n): head, _, data = self.send(b'part %d %d\n' % (n, len(raw)), raw).partition(b'\n'); return data if head == b'ok %d' % len(data) else head.decode()

def chunk(n, d): return struct.pack('>I', len(d)) + n + d + struct.pack('>I', zlib.crc32(n + d))
def png(w, h, at, size=None):
    """A PNG with one color for each point. `size` says something else than what is there."""
    rows = b''.join(b'\0' + b''.join(bytes(at(x, y)) for x in range(w)) for y in range(h)); return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', *(size or (w, h)), 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b'')
def points(data):
    """What a picture of the reader looks like, and that it holds nothing else."""
    at, kinds, raw = 8, [], b''; w, h, *kind = struct.unpack('>IIBBBBB', data[16:29]); assert data[:8] == b'\x89PNG\r\n\x1a\n' and kind == [8, 2, 0, 0, 0], kind
    while at < len(data): n = struct.unpack('>I', data[at:at + 4])[0]; kinds.append(data[at + 4:at + 8]); raw += data[at + 8:at + 8 + n] if kinds[-1] == b'IDAT' else b''; at += 12 + n
    raw = zlib.decompress(raw); out, before = [], bytes(w * 3)
    for y in range(h):
        how, row = raw[y * (w * 3 + 1)], bytearray(raw[y * (w * 3 + 1) + 1:(y + 1) * (w * 3 + 1)])
        for i in range(w * 3):
            a, b, c = row[i - 3] if i > 2 else 0, before[i], before[i - 3] if i > 2 else 0; p = a + b - c; near = min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2]; row[i] = (row[i] + [0, a, b, (a + b) // 2, near][how]) & 255
        out.append([tuple(row[i:i + 3]) for i in range(0, w * 3, 3)]); before = bytes(row)
    return set(kinds), (w, h), out
def ico(*all_): return struct.pack('<HHH', 0, 1, len(all_)) + b''.join(struct.pack('<BBBBHHII', w % 256, w % 256, 0, 0, 1, 32, len(d), 6 + 16 * len(all_) + sum(len(x) for _, x in all_[:i])) for i, (w, d) in enumerate(all_)) + b''.join(d for _, d in all_)
RED = {'JPEG': '/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAA0JCgsKCA0LCgsODg0PEyAVExISEyccHhcgLikxMC4pLSwzOko+MzZGNywtQFdBRkxOUlNSMj5aYVpQYEpRUk//2wBDAQ4ODhMREyYVFSZPNS01T09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT0//wAARCAAwADADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwClRRRXkn2IUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFAH/2Q==',
 'WebP': 'UklGRlAAAABXRUJQVlA4IEQAAADwAwCdASowADAAPrVaqE8nJSOiI4gA4BaJZwDO3oAAFe1l3QyY59QAAP4MHP/Qo2UTFP/+Wf+f3xd6ONOitj85Y6QAAA==', 'GIF': 'R0lGODdhMAAwAIEAAOI8KAAAAAAAAAAAACwAAAAAMAAwAEAITwABCBxIsKDBgwgTKlzIsKHDhxAjSpxIsaLFixgzatzIsaPHjyBDihxJsqTJkyhTqlzJsqXLlzBjypxJs6bNmzhz6tzJs6fPn0CDCh2qMSAAOw=='}
def crlf(t): return t.replace('\n', '\r\n').encode()
HOSTILE = {
 '20,000 multiparts inside each other, closed': lambda: ('Subject: a\r\n' + ''.join(f'Content-Type: multipart/mixed; boundary=b{i}\r\n\r\n--b{i}\r\n' for i in range(20000)) + '\r\nhi\r\n' + ''.join(f'--b{i}--\r\n' for i in reversed(range(20000)))).encode(),
 'the same, cut off': lambda: ('Subject: a\r\n' + ''.join(f'Content-Type: multipart/mixed; boundary=b{i}\r\n\r\n--b{i}\r\n' for i in range(20000))).encode(),
 '50,000 messages inside each other': lambda: b'Content-Type: message/rfc822\r\n\r\n' * 50000,
 '500,000 empty parts': lambda: b'Subject: a\r\nContent-Type: multipart/mixed; boundary=b\r\n\r\n' + b'--b\r\n\r\n' * 500000 + b'--b--\r\n',
 'a million open brackets in an address': lambda: b'Subject: a\r\nFrom: ' + b'(' * 1000000 + b'a@b.example\r\n\r\nhi',
 'a million addresses': lambda: b'To: ' + b'a@b.example, ' * 1000000 + b'\r\nSubject: a\r\n\r\nhi',
 '300,000 encoded words in the subject': lambda: b'Subject: ' + b'=?utf-8?q?a?= ' * 300000 + b'\r\n\r\nhi',
 '200,000 parameters': lambda: b'Subject: a\r\nContent-Type: text/plain' + b''.join(b'; a%d=b' % i for i in range(200000)) + b'\r\n\r\nhi',
 'one line of 20 MB': lambda: b'Subject: a\r\n\r\n' + b'x' * 20000000,
 '250,000 lines that almost match a boundary': lambda: b'Subject: a\r\nContent-Type: multipart/mixed; boundary=' + b'b' * 60 + b'\r\n\r\n' + (b'--' + b'b' * 59 + b'\r\n') * 250000,
 'a million header lines': lambda: b'A: b\r\n' * 1000000 + b'Subject: a\r\n\r\nhi',
 '300,000 address groups inside each other': lambda: b'Subject: a\r\nTo: ' + b'a:' * 300000 + b';' * 300000 + b'\r\n\r\nhi',
 'nothing but zero bytes': lambda: b'\0' * 5000000,
 '3 million open tags': lambda: b'Subject: a\r\nContent-Type: text/html\r\n\r\n' + b'<div>' * 3000000,
 'half a million letters that are written as numbers': lambda: b'Subject: a\r\nContent-Type: text/html\r\n\r\n' + b'&#x1F600;' * 500000,
 'the largest message, in base64': lambda: b'Subject: a\r\nContent-Type: text/plain; charset=utf-16\r\nContent-Transfer-Encoding: base64\r\n\r\n' + b'QUFB' * 12490000,
 'text that grows when it is decoded': lambda: b'Subject: a\r\nContent-Type: text/html; charset=windows-1252\r\n\r\n' + b'\x80' * 49000000,
}

with tempfile.TemporaryDirectory() as t:
    t = Path(t); r = subprocess.run([CARGO, 'test', '--release', '--locked', '--target-dir', str(t/'b')], cwd=ROOT/'reader', capture_output=True, text=True); ok(r.returncode == 0, 'its own tests', (r.stdout + r.stderr)[-800:])
    program = build(to=t/'b'); probe = build('--features', 'probe', to=t/'p')
    if not (program and probe): sys.exit(1)
    x = Reader(program)

    # What is read, and how it is written.
    m = x.read(crlf('''Authentication-Results: mx.example; dmarc=pass
From: =?utf-8?B?TcOkeSBSZWVk?= <maya@kiln.example>
To: "Reed, Alex" <alex@reed.example>, sam@reed.example
Subject: =?iso-8859-1?Q?Caf=E9_=26_Kuchen?=
 =?utf-8?Q?_f=C3=BCr_zwei?=
Date: Thu, 24 Dec 2026 10:20:30 -0600
Message-ID: <1@kiln.example>
In-Reply-To: <0@kiln.example>
References: <a@kiln.example> <0@kiln.example>
List-Id: Pottery <pots.kiln.example>
List-Unsubscribe: <https://kiln.example/u?1>, <mailto:u@kiln.example>
List-Unsubscribe-Post: List-Unsubscribe=One-Click
MIME-Version: 1.0
Content-Type: multipart/mixed; boundary=out

--out
Content-Type: multipart/alternative; boundary=in

--in
Content-Type: text/plain; charset=windows-1252
Content-Transfer-Encoding: quoted-printable

It=92s ready \x80
--in
Content-Type: text/html; charset=utf-8

<p>It’s <b>ready</b></p><img src="cid:pic">
--in--
--out
Content-Type: image/png; name="pic.png"
Content-ID: <pic>
Content-Disposition: inline
Content-Transfer-Encoding: base64

iVBORw0KGgo=
--out
Content-Type: application/pdf
Content-Disposition: attachment; filename*0*=utf-8''Rechnung%20M%C3%A4rz; filename*1=" 2026.pdf"
Content-Transfer-Encoding: base64

JVBERi0=
--out--
'''.replace('\x80', '=80')))
    want = {'subject': 'Café & Kuchen für zwei', 'date': '2026-12-24T10:20:30-06:00', 'time': 1798129230, 'message_id': '1@kiln.example', 'in_reply_to': ['0@kiln.example'], 'references': ['a@kiln.example', '0@kiln.example'], 'from_fields': 1, 'from': [{'name': 'Mäy Reed', 'address': 'maya@kiln.example'}],
        'to': [{'name': 'Reed, Alex', 'address': 'alex@reed.example'}, {'name': None, 'address': 'sam@reed.example'}], 'cc': [], 'one_click': True, 'text': 'It’s ready €', 'missing': [], 'damaged': False}
    for k, v in want.items(): ok(m.get(k) == v, k, f'{m.get(k)!r} instead of {v!r}')
    ok('<p>It’s <b>ready</b></p>' in m['html'] and m['html_text'].strip() == 'It’s ready' and m['preview'].startswith('It’s ready'), 'HTML and preview', m); ok([l['address'] for l in m['list_unsubscribe']] == ['https://kiln.example/u?1', 'mailto:u@kiln.example'], 'ways to leave a list', m['list_unsubscribe'])
    a = m['attachments']; ok([(p['name'], p['type'], p['size'], p['inline'], p['content_id']) for p in a][:1] == [('pic.png', 'image/png', 8, True, 'pic')] and len(a) == 2 and a[1]['type'] == 'application/pdf' and a[1]['name'] == 'Rechnung März 2026.pdf', 'attachments', a)
    raw = b'Subject: a\r\nContent-Type: multipart/mixed; boundary=b\r\n\r\n--b\r\n\r\nhi\r\n--b\r\nContent-Type: application/x; name=f\r\nContent-Disposition: attachment\r\nContent-Transfer-Encoding: base64\r\n\r\nAAEC/w==\r\n--b--\r\n'; m = x.read(raw); n = m['attachments'][0]['part']
    ok(x.part(raw, n) == b'\0\1\2\xff' and raw[m['head']:].startswith(b'--b') and x.part(raw, n + 7) == 'no missing' and x.part(raw, 0) == 'no missing', 'the bytes of an attachment, and none that is not there')
    for what, raw, key, v in (('two senders', b'From: a@a.example\r\nFrom: b@b.example\r\n\r\nx', 'from_fields', 2), ('no date', b'Subject: a\r\n\r\nx', 'date', None), ('a date that does not exist', b'Date: 99 Foo 2026 99:99:99\r\n\r\nx', 'date', None), ('a zero byte', b'Subject: a\r\n\r\na\0b', 'text', 'a\ufffdb'), ('old Japanese', b'Content-Type: text/plain; charset=iso-2022-jp\r\n\r\n\x1b$B$3$s\x1b(B', 'text', 'こん'), ('Chinese', '\r\n\r\n验证码'.join(['Content-Type: text/plain; charset=gb18030', '']).encode('gb18030'), 'text', '验证码'),
      ('Korean', 'Content-Type: text/plain; charset=euc-kr\r\n\r\n인증'.encode('euc-kr'), 'text', '인증'), ('Russian', 'Content-Type: text/plain; charset=koi8-r\r\n\r\nКод'.encode('koi8-r'), 'text', 'Код'), ('bytes that are no letters', b'Content-Type: text/plain; charset=utf-8\r\n\r\na\xff', 'damaged', True), ('an alphabet that does not exist', b'Content-Type: text/plain; charset=nope\r\n\r\na', 'damaged', True), ('HTML only', b'Content-Type: text/html\r\n\r\n<p>a', 'text', None)): m = x.read(raw); ok(m.get(key) == v, what, m)
    for raw in (b'', b'x'): ok(x.read(raw).get('error', 'empty') == 'empty', 'no message at all', raw)
    ok(x.send(b'hello\n') == b'no question\n' and x.send(b'') == b'no question\n' and x.send(b'x' * 100) == b'no question\n' and x.send(b'message 50000001\n') == b'no question\n' and x.send(b'message 10\n', b'abc') == b'', 'what is no question gets no answer')

    # Next to Python's own reader.
    WORDS = {'us-ascii': 'tea milk kiln glaze Tuesday 482913', 'iso-8859-1': 'Käse déjà señor façade', 'utf-8': 'Käse 験証 Привет שלום 😀 “quoted”', 'windows-1252': 'it’s €5 – “ok”', 'koi8-r': 'Привет мир код', 'gb18030': '验证码 您好', 'euc-kr': '안녕 인증', 'iso-2022-jp': '認証 コード', 'shift_jis': '確認 番号', 'big5': '驗證 您好', 'iso-8859-2': 'Žluťoučký kůň', 'windows-1256': 'رمز التحقق'}
    wrong = []
    for i in range(AMOUNT):
        def words(c, n): return ' '.join(R.choice(WORDS[c].split(' ')) for _ in range(R.randint(1, n)))
        c = R.choice(list(WORDS)); e = EmailMessage(policy=policy.SMTP); text, html, subject = words(c, 60) + '\n' + words(c, 9), f'<p>{words(c, 40)}</p>', words(c, 12); name = words(c, 3).replace('“', '').replace('”', '')
        e['From'] = f'=?{c}?b?{base64.b64encode(name.encode(c)).decode()}?= <m{i}@kiln.example>'; e['Message-ID'] = f'<{i}@kiln.example>'; e['Subject'] = 'x'; e.set_content(text, charset=c, cte=R.choice(['base64', 'quoted-printable']))
        if R.random() < .5: e.add_alternative(html, subtype='html', charset=c, cte=R.choice(['base64', 'quoted-printable']))
        else: html = None
        files = [(f'{words(c, 2)}.bin'.replace('“', '').replace('”', '').replace('’', ''), R.randbytes(R.choice([0, 1, 100, 5000]))) for _ in range(R.choice([0, 0, 1, 3]))]
        for n, d in files: e.add_attachment(d, maintype='application', subtype='octet-stream', filename=n)
        raw = re.sub(rb'(?m)^Subject: x\r\n', lambda _: b'Subject: ' + b'\r\n '.join(f'=?{c}?b?{base64.b64encode(subject[k:k + 9].encode(c)).decode()}?='.encode() for k in range(0, len(subject), 9)) + b'\r\n', e.as_bytes(), count=1); m = x.read(raw); theirs = message_from_bytes(raw, policy=policy.default); same = lambda a, b: (a or '').replace('\r\n', '\n').strip() == (b or '').replace('\r\n', '\n').strip()
        got = (same(m['subject'], subject), m['from'] == [{'name': name, 'address': f'm{i}@kiln.example'}], same(m['text'], text), same(m['html'], html), [a['name'] for a in m['attachments']] == [n for n, _ in files], [x.part(raw, a['part']) for a in m['attachments']] == [d for _, d in files], same(theirs.get_body(('plain',)).get_content(), m['text']), not m['damaged'] and not m['missing'])
        if not all(got): wrong.append((c, got, m['subject'], subject, m['from'], name))
    ok(not wrong, f'{AMOUNT} random messages in {len(WORDS)} alphabets are read as they were written ({len(wrong)} not)', wrong[:3])

    # Hostile messages. Each has an answer in time, and the program goes on.
    print(f'{"hostile message":52} seconds  answer')
    for what, make in HOSTILE.items(): raw = make(); start = time.monotonic(); m = x.read(raw); took = time.monotonic() - start; print(f'{what:52} {took:7.2f}  {m.get("error") or ", ".join(m["missing"]) or "read whole"}', flush=True); ok(took < 15 and ('error' not in m or m['error'] in ('time', 'stopped', 'empty')), what, (took, str(m)[:200])); ok(m.get('error') not in ('time', 'stopped'), f'{what}: is read', m.get('error'))
    m = x.read(b'A: b\r\n' * 1000000 + b'Subject: a\r\n\r\nhi'); ok('headers' in m['missing'], 'a message whose head was not read whole says so', m['missing']); m = x.read(HOSTILE['500,000 empty parts']()); ok('parts' in m['missing'], 'and one with too many parts', m['missing']); m = x.read(HOSTILE['text that grows when it is decoded']()); ok(m['missing'] == ['length'] and m['html'] == '€' * (len(m['html'])) and 4999990 < len(m['html'].encode()) <= 5000000, 'and one with too much text, of which the beginning is there', m['missing'])

    # Damaged at random. Nothing may crash.
    base = [b''.join([b'From: a <a@b.example>\r\nTo: b@c.example\r\nSubject: =?utf-8?q?h=C3=A4?=\r\nDate: Thu, 24 Dec 2026 10:20:30 -0600\r\nContent-Type: multipart/mixed; boundary="b"\r\n\r\n--b\r\nContent-Type: text/html; charset=iso-2022-jp\r\nContent-Transfer-Encoding: quoted-printable\r\n\r\n<p>=1B$B$3$s=1B(B</p>\r\n--b\r\nContent-Type: message/rfc822\r\n\r\nSubject: in\r\n\r\nhi\r\n--b\r\nContent-Disposition: attachment; filename*=utf-8\'\'%C3%A4\r\nContent-Transfer-Encoding: base64\r\n\r\nAAEC\r\n--b--\r\n']), raw]
    pieces = [b'--b', b'\r\n', b'\n', b'\r', b'"', b'=?', b'?=', b'=?utf-7?q?+', b'<', b'>', b'(', b';', b':', b'\0', b'\xff', b'\x1b$B', b'=', b'*0*=', b'&#', b'<!--', b'boundary=', b'Content-Type: ', b'%'] ; broke = []
    def damaged(seed):
        q = random.Random(seed); d = bytearray(base[0] if q.random() < .9 else base[1][:5000])
        for _ in range(q.choice([1, 3, 10, 40])):
            at = q.randrange(len(d) + 1); how = q.randrange(4)
            if how == 0 and d: d[at % len(d)] = q.randrange(256)
            elif how == 1: d[at:at] = q.choice(pieces) * q.choice([1, 1, 2, 50])
            elif how == 2: del d[at:at + q.choice([1, 5, 40])]
            else: b = q.randrange(len(d) + 1); d[at:at] = d[b:b + 60]
        m = x.read(bytes(d)); return None if 'error' not in m or m['error'] == 'empty' else (seed, m)
    with concurrent.futures.ThreadPoolExecutor(12) as pool: broke = [b for b in pool.map(damaged, range(SEED, SEED + AMOUNT * 10)) if b]
    ok(not broke, f'{AMOUNT * 10} damaged messages, twelve at a time', broke[:3])
    ok(x.p.poll() is None and x.read(b'Subject: still here\r\n\r\n')['subject'] == 'still here', 'it still works after all that'); left = subprocess.run(['pgrep', '-P', str(x.p.pid)], capture_output=True, text=True).stdout.split(); ok(not left, 'and nothing is left running', left); x.p.kill(); x.p.wait()

    # Pictures of senders. Nothing of the original is left but what it looks like.
    x = Reader(program); full, clear = (226, 60, 40, 255), (0, 255, 0, 0); near = lambda p, want: all(abs(a - b) < 12 for a, b in zip(p, want)); samples = {k: base64.b64decode(v) for k, v in RED.items()} | {'PNG': png(64, 64, lambda a, b: full), 'ICO with a PNG': ico((16, png(16, 16, lambda a, b: (0, 0, 0, 255))), (64, png(64, 64, lambda a, b: full)))}
    for kind, d in samples.items(): got = x.picture(d); kinds, size, all_ = points(got) if isinstance(got, bytes) else (got, 0, 0); ok(kinds == {b'IHDR', b'IDAT', b'IEND'} and size == (128, 128) and all(near(all_[b][a], full) for a, b in ((0, 0), (64, 64), (127, 127))), f'a picture as {kind}', kinds)
    d = samples['PNG']; got = x.picture(d[:33] + chunk(b'tEXt', b'Comment\0<script>secret</script>') + chunk(b'eXIf', b'where it was taken') + d[33:] + b'and something behind it'); ok(isinstance(got, bytes) and got == x.picture(d), 'what is hidden in a picture is gone')
    sign = lambda color: points(x.picture(png(96, 96, lambda a, b: color if (a - 48) ** 2 + (b - 48) ** 2 < 1600 else clear)))[2]; dark, white = sign(full), sign((255, 255, 255, 255)); ok(near(dark[2][2], (255, 255, 255)) and near(dark[64][64], full) and near(white[2][2], (20, 32, 90)) and near(white[64][64], (255, 255, 255)), 'a sign without a ground gets one that it can be seen on', (dark[2][2], white[2][2])); green = [p for row in dark for p in row if p[1] > p[0] + 20]; ok(not green, 'and what cannot be seen does not shine through', green[:3])
    wide = points(x.picture(png(120, 40, lambda a, b: full)))[2]; ok(near(wide[64][64], full) and near(wide[30][64], (255, 255, 255)) and near(wide[64][3], (255, 255, 255)), 'a wide one is not cut', (wide[64][64], wide[30][64]))
    for what, d in {'nothing': b'', 'text': b'hello', 'a drawing': b'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64"/></svg>', 'a tiny one': png(16, 16, lambda a, b: full), 'one that cannot be seen': png(64, 64, lambda a, b: clear), 'one that is cut off': samples['PNG'][:60], 'one that claims to be huge': png(1, 1, lambda a, b: full, (60000, 60000)), 'one that claims a bit much': png(1, 1, lambda a, b: full, (4096, 4096)), 'a small file that grows to 400 MB': b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 10000, 10000, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(bytes(40001) * 2000)) + chunk(b'IEND', b''), 'an icon that leads to itself': struct.pack('<HHH', 0, 1, 65535) + b'\0' * 200}.items(): start = time.monotonic(); got = x.picture(d); ok(got == 'no missing' and time.monotonic() - start < 3, f'no picture: {what}', (got if isinstance(got, str) else len(got), time.monotonic() - start))
    def hurt(seed):
        q = random.Random(seed); d = bytearray(q.choice(list(samples.values())))
        for _ in range(q.choice([1, 2, 5, 20])):
            at = q.randrange(len(d)); how = q.randrange(3)
            if how == 0: d[at] = q.randrange(256)
            elif how == 1: del d[at:at + q.choice([1, 4, 30])]
            else: d[at:at] = q.randbytes(q.choice([1, 4, 30]))
            if not d: break
        got = x.picture(bytes(d)); return None if isinstance(got, bytes) or got == 'no missing' else (seed, got)
    with concurrent.futures.ThreadPoolExecutor(12) as pool: broke = [b for b in pool.map(hurt, range(SEED, SEED + AMOUNT * 10)) if b]
    ok(not broke, f'{AMOUNT * 10} damaged pictures, twelve at a time', (len(broke), broke[:3])); ok(x.icons(b'<link rel=icon href=/a.png><link rel=apple-touch-icon href=b.png>') == {'base': '', 'icons': ['b.png', '/a.png']}, 'a page names its icons'); start = time.monotonic(); got = [x.icons(d) for d in (b'<link ' * 500000, b'<' * 3000000, b'<!--' * 700000, b'<link ' + b'a=b ' * 700000 + b'>', b'<link rel=icon href="' + b'x' * 2000000, b'<script' * 400000, b'<link rel=icon href=/a.png>' * 100000)]; ok(all(len(g['icons']) < 7 for g in got) and time.monotonic() - start < 5, 'hostile pages end soon', time.monotonic() - start)
    homes = {m: x.read(f'From: {m}\r\n\r\nhi'.encode())['home'] for m in ('Shop <a@news.shop.co.uk>', 'a@ada.github.io', 'a@shop.example, b@other.example', 'a@co.uk', 'nobody')}; ok(list(homes.values()) == ['shop.co.uk', 'ada.github.io', None, None, None] and x.read(b'From: a@shop.example\r\nFrom: b@other.example\r\n\r\nhi')['home'] is None, 'the website of the one sender', homes); x.p.kill(); x.p.wait()

    # A message that has taken over the process that reads it.
    y = Reader(probe); ask = lambda what: y.send(b'message %d\n' % (6 + len(what)), b'PROBE ' + what.encode()).decode()
    ok(ask('nothing') == 'nothing: true\n', 'the probe works', ask('nothing'))
    for what in ('file', 'write', 'call', 'start', 'thread', 'kill', 'run', 'crash'): got = ask(what); ok(got == '{"error":"stopped"}', f'locked in: {what}', got)
    ok(not Path('/tmp/mail-reader-probe').exists(), 'nothing was written'); got = ask('memory'); ok(re.fullmatch(r'\d+ MB\n', got) and int(got.split()[0]) < 260 or 'stopped' in got, 'memory has an end', got); start = time.monotonic(); got = ask('time'); took = time.monotonic() - start; ok(got in ('{"error":"time"}', '{"error":"stopped"}') and took < 13, 'and so has time', (got, took)); ok(ask('nothing') == 'nothing: true\n', 'and the next message is read'); y.p.kill(); y.p.wait()
print(f'{done} checks, {bad} failed, seed {SEED}'); sys.exit(bad > 0)
