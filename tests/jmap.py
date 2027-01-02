#!/usr/bin/env python3
"""Tests what the apps get: lists, conversations, search, codes and news over JMAP. Random questions are answered a second time by a small
version in Python that shares nothing with the service. Usage: tests/jmap.py FOLDER-OF-CODI PROGRAM-THAT-READS-MAIL [SEED]. All mail is
made up. It needs what tests/service.py needs, and `imap.kiln.example` has to lead to this computer. MAIL_SERVICE names a program that is
built already, and QUESTIONS how many random ones there are. SPDX-License-Identifier: Apache-2.0"""
import base64, concurrent.futures, http.client, json, os, random, re, socket, subprocess, sys, tempfile, threading, time, unicodedata
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import format_datetime
from pathlib import Path
HOME, READER = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(); SEED = int(sys.argv[3]) if len(sys.argv) > 3 else random.randrange(1 << 32); R = random.Random(SEED); QUESTIONS = int(os.environ.get('QUESTIONS', 600)); sys.path.insert(0, str(HOME/'tests')); sys.argv = sys.argv[:1]
import net, openid
from net import ok, run, until
from mail_service import NAME, Browser, Jmap, Mail, build, database
from mail_servers import HOST, MadeUp, certificates
import mail_service
if socket.gethostbyname(HOST) != '127.0.0.1': sys.exit(f'{HOST} has to lead to this computer')
NOW = datetime.now(timezone.utc).replace(microsecond=0); WORDS = 'kiln glaze Müller café invoice garden Straße lunch 日本 report weekly offers tomorrow ticket Ødegård clay oven'.split(); LABELS = ['Holiday', 'Work', '$Forwarded']
PEOPLE = [('Maya Reed', 'maya@pottery.example'), ('José Álvarez', 'jose@shop.example'), ('Weekly Offers', 'news@offers.example'), ('Zoë', 'zoe@garden.example'), ('', 'plain@kiln.example')]
def plain(t):
    """Small letters without accents, written apart from the one in the service."""
    one = lambda c: {'ß': 'ss', 'Ø': 'o', 'ø': 'o'}.get(c) or ''.join(d for d in unicodedata.normalize('NFKD', c) if not unicodedata.combining(d)).lower()
    return ''.join(map(one, t))
def stamp(t): return t.strftime('%d-%b-%Y %H:%M:%S +0000')
def z(t): return t.strftime('%Y-%m-%dT%H:%M:%SZ')

class World:
    """What is at the mail server, as this test knows it."""
    def __init__(self, server): self.s, self.all, self.count = server, [], 0
    def write(self, folders, when=None, reply=None, subject=None, text=None, who=None, flags=None, labels=None, head='', html=None, files=0, cc=None):
        self.count += 1; when = when or NOW - timedelta(minutes=R.randrange(5, 60 * 24 * 400)); who = who or R.choice(PEOPLE); subject = (('Re: ' if R.random() < .7 else 'AW: Re: ') + reply['topic'] if reply else ' '.join(R.sample(WORDS, R.randrange(1, 4))) + f' {self.count}') if subject is None else subject
        text = ' '.join(R.choice(WORDS) for _ in range(R.randrange(1, 120))) if text is None else text; m = EmailMessage(); m['From'] = f'{who[0]} <{who[1]}>' if who[0] else who[1]; m['To'] = R.choice(['ada@kiln.example', 'Ada <ada@kiln.example>, team@kiln.example']); number = f'{self.count}.{R.getrandbits(40):x}@pottery.example'
        if cc: m['Cc'] = cc
        m['Subject'] = subject; m['Date'] = format_datetime(when - timedelta(minutes=R.randrange(3))); m['Message-ID'] = f'<{number}>'; refs = (reply['refs'] + [reply['number']]) if reply else []
        if refs: m['In-Reply-To'] = f'<{refs[-1]}>'; m['References'] = ' '.join(f'<{x}>' for x in refs)
        m.set_content(text)
        if html: m.add_alternative(html, subtype='html')
        data = [R.randbytes(R.choice([1, 300, 70000])) for _ in range(files)]
        for i, d in enumerate(data): m.add_attachment(d, maintype='application', subtype='pdf', filename=f'plan {i} é.pdf')
        raw = (head + m.as_string()).replace('\r\n', '\n').replace('\n', '\r\n').encode(); flags = R.choice([0, 0, 1, 1, 3, 5]) if flags is None else flags; labels = [l for l in LABELS if R.random() < .15] if labels is None else labels
        x = {'n': self.count, 'raw': raw, 'at': when, 'who': who, 'subject': subject, 'topic': reply['topic'] if reply else subject, 'text': text, 'html': html, 'number': number, 'refs': refs, 'flags': flags, 'labels': labels, 'files': data, 'to': str(m['To']), 'cc': cc or '', 'places': {}, 'root': reply['root'] if reply else self.count, 'size': len(raw)}
        for f in folders: x['places'][f] = self.s.add(f, raw, self.words(x), stamp(when))
        self.all.append(x); return x
    def words(self, x): return ' '.join([w for b, w in ((1, '\\Seen'), (2, '\\Answered'), (4, '\\Flagged'), (16, '\\Draft')) if x['flags'] & b] + x['labels'])
    def mark(self, x, flags=None, labels=None):
        x['flags'] = x['flags'] if flags is None else flags; x['labels'] = x['labels'] if labels is None else labels
        for f, u in x['places'].items(): self.s.folders[f]['all'][u][1] = self.words(x)
    def take(self, x, folder): del self.s.folders[folder]['all'][x['places'].pop(folder)]
    def put(self, x, folder): x['places'][folder] = self.s.add(folder, x['raw'], self.words(x), stamp(x['at']))
    def there(self): return [x for x in self.all if x['places']]

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    t = Path(t); os.chmod(t, 0o755); certs = t/'certs'; certs.mkdir(); r = subprocess.run(['go', 'build', '-o', str(t/'peer'), '.'], cwd=HOME/'tests/net/peer', capture_output=True, text=True, env={**os.environ, 'GOFLAGS': '-mod=mod', 'GOTOOLCHAIN': 'local'}); ok(r.returncode == 0, 'the certificates are made', r.stderr); run(t/'peer', 'certs', certs); own = t/'mail-certs'; own.mkdir(); certificates(own)
    program = Path(os.environ.get('MAIL_SERVICE') or t/'mail-service'); program.exists() or build(HOME, program) or sys.exit(1); public = json.loads(run(program, 'keys', t/'keys').stdout)['keys'][0]
    pg = database(t, certs); boss = lambda q: pg.sql(q, 'mail'); p = openid.Provider(t, certs, (NAME, 'https://mail.example/signed-in'), public); reader = subprocess.Popen([READER, '127.0.0.1:0'], stdout=subprocess.PIPE, text=True); port = int(reader.stdout.readline().rsplit(':', 1)[1])
    S = t/'s.json'; S.write_text(json.dumps({**mail_service.settings(t, pg, p.issuer, trust_file=str(certs/'root.pem')), 'pictures': {'off': True}, 'reader': {'port': port}, 'fetch': {'every': 300, 'inside': True, 'trust_file': str(own/'trusted.pem'), 'providers': {HOST: 'mx.kiln.example'}}})); r = run(program, 'upgrade', S); ok(r.returncode == 0, 'the tables are made', r.stderr); m = Mail(program, S); logs = []
    def sign_in(who): b = Browser(m.port); p.who = {'sub': f'id-of-{who}', 'name': who.title(), 'email': f'{who}@reed.example', 'email_verified': True, 'roles': ['mailUser']}; b.go(p.enter(b.go('/in?to=/').to)); return b
    a, b = sign_in('ada'), sign_in('bob'); A, B = Jmap(a), Jmap(b)
    def account(s, who=a): n = R.getrandbits(40); r = who.go('/api/accounts', 'POST', {'name': 'Pottery', 'address': f'box{n:x}@kiln.example', 'host': HOST, 'port': s.port, 'login': 'ada@kiln.example', 'password': 'first word'}); assert r.status == 201, r.text; return f"a{r.j['id']}"
    def look(): boss('update accounts set next_at = now(), holder = null, held_until = null'); r = run(program, 'fetch', S, 'once', timeout=600); said = (r.stdout + r.stderr).decode(); logs.append(said); return ok(r.returncode == 0 and 'trouble' not in said, 'a look ends well', said)

    # Before there is any account.
    e = A.ask('Mailbox/get', ids=None); ok(e['list'] == [] and e['state'] == 'none' and A.ask('Email/query')['ids'] == [], 'an empty beginning', e)

    # Two mailboxes of Ada and one of Bob.
    s1, s2, s3 = MadeUp(own, can='IMAP4rev1 AUTH=PLAIN CONDSTORE'), MadeUp(own), MadeUp(own); W, W2, W3 = World(s1), World(s2), World(s3)
    for n, k in (('Work', ''), ('Work/Kilns', ''), ('Work/Kilns/Müller & Co', ''), ('Gone/Child', ''), ('Archive', '\\Archive'), ('Junk', '\\Junk'), ('Second Junk', '\\Junk'), ('Trash', '\\Trash')): s1.create(n, k)
    s2.create('Archive', '\\Archive')
    for w, folders, n in ((W, ['INBOX', 'INBOX', 'INBOX', 'Work', 'Work/Kilns', 'Archive', 'Junk'], 260), (W2, ['INBOX', 'Archive'], 40), (W3, ['INBOX'], 25)):
        for i in range(n): reply = R.choice(w.all) if w.all and R.random() < .35 else None; w.write(sorted({R.choice(folders) for _ in range(R.choice([1, 1, 1, 2]))}), reply=reply, when=max(reply['at'] + timedelta(minutes=R.randrange(1, 5000)), NOW - timedelta(days=500)) if reply else None, files=R.choice([0] * 6 + [1, 2]), cc=R.choice([None] * 5 + ['Zoë <zoe@garden.example>']))
    c1, c2, c3 = account(s1), account(s2), account(s3, b); look()

    # What an app asks first.
    r = a.go('/.well-known/jmap'); j = a.go('/api/jmap').j; ok(r.status == 303 and r.to == '/api/jmap' and j['capabilities']['urn:ietf:params:jmap:core']['maxCallsInRequest'] == 32 and set(j['accounts']) == {c1, c2, 'all'} and all(x['isReadOnly'] and x['isPersonal'] for x in j['accounts'].values()) and j['username'] == 'ada@reed.example' and j['apiUrl'] == 'https://mail.example/api/jmap', 'the session says what there is', j); ok(all(k in j[u] for u, ks in (('downloadUrl', ('{accountId}', '{blobId}', '{name}', '{type}')), ('eventSourceUrl', ('{types}', '{closeafter}', '{ping}'))) for k in ks), 'with all addresses')
    for what, body, kind in (('no JSON', '{', 'notJSON'), ('a list', '[]', 'notRequest'), ('no questions', {'using': []}, 'notRequest'), ('questions that are none', {'using': [], 'methodCalls': [1]}, 'notRequest'), ('half a question', {'using': [], 'methodCalls': [['a', {}]]}, 'notRequest'), ('an unknown capability', {'using': ['x'], 'methodCalls': []}, 'unknownCapability'), ('too many questions', {'using': [], 'methodCalls': [['Core/echo', {}, '0']] * 33}, 'limit')): r = a.go('/api/jmap', 'POST', body); ok(r.status == 400 and r.getheader('Content-Type') == 'application/problem+json' and json.loads(r.text)['type'] == 'urn:ietf:params:jmap:error:' + kind, f'a request with {what}', r.text)
    ok(a.go('/api/jmap', 'POST', '{}', Content_Length='1100000').status == 413 and a.go('/api/jmap', 'POST', '[' * 900000).status == 400, 'a request that is too large, and one that is too deep'); ok(Browser(m.port).go('/api/jmap').status == 401 and Browser(m.port).go('/api/jmap', 'POST', {}).status == 401 and a.go('/api/jmap', 'POST', {}, Origin='https://evil.example').status == 403, 'only for those who are signed in, and not from another website')
    q = A.many(('Core/echo', {'accountId': 'x', 'y': [1, None, {'z': 'é'}]}), ('Email/fly', {'accountId': c1}), ('Email/get', {'accountId': 'a999', 'ids': []}), ('Email/set', {'accountId': c1, 'destroy': ['m1']}), ('Email/set', {'accountId': 'a999'}), ('Email/queryChanges', {'accountId': c1}), ('Email/get', {'accountId': c1}), ('Email/get', {'accountId': c1, 'ids': 'm1'}), ('Email/get', {'accountId': c1, 'ids': [], 'properties': ['secret']}), ('Email/get', {'accountId': c1, 'ids': [], 'more': 1}), ('Email/get', {'accountId': c1, 'ids': ['m1'] * 501}), ('Email/query', {'accountId': c1, 'filter': {'fly': 1}}), ('Email/query', {'accountId': c1, 'sort': [{'property': 'fly'}]}), ('Email/query', {'accountId': c1, 'anchor': 'm99999'}))
    ok(q[0] == ('Core/echo', {'accountId': 'x', 'y': [1, None, {'z': 'é'}]}) and [x[1].get('type') for x in q[1:]] == ['unknownMethod', 'accountNotFound', 'accountReadOnly', 'accountNotFound', 'cannotCalculateChanges', 'requestTooLarge', 'invalidArguments', 'invalidArguments', 'invalidArguments', 'requestTooLarge', 'unsupportedFilter', 'unsupportedSort', 'anchorNotFound'], 'each mistake has its name, and does not stop the other questions', q[1:]); ok(A.raw([['Email/query', {'accountId': c1}, '0']], ['urn:ietf:params:jmap:core']).j['methodResponses'][0][1]['type'] == 'unknownMethod', 'mail only for those who say that they know it')

    # Folders.
    l = {x['name']: x for x in A.boxes(c1)}; ok(set(l) == {'Inbox', 'Work', 'Kilns', 'Müller & Co', 'Gone/Child', 'Archive', 'Junk', 'Second Junk', 'Trash'} and l['Kilns']['parentId'] == l['Work']['id'] and l['Müller & Co']['parentId'] == l['Kilns']['id'] and l['Gone/Child']['parentId'] is None and l['Work']['parentId'] is None, 'folders stand inside each other', l); ok([l[x]['role'] for x in ('Inbox', 'Work', 'Archive', 'Junk', 'Second Junk', 'Trash')] == ['inbox', None, 'archive', 'junk', None, 'trash'], 'each role is there once')
    ok(all(not v or k == 'mayReadItems' for k, v in l['Inbox']['myRights'].items()) and l['Inbox']['myRights']['mayReadItems'], 'for now, folders can only be read'); every = A.boxes(); ok(len(every) == 11 and all(x['role'] is None for x in every) and sorted(x['account'] for x in every if x['kind'] == 'inbox') == sorted([c1, c2]), 'all accounts together, with both inboxes', every); path = {'INBOX': l['Inbox']['id'], 'Work': l['Work']['id'], 'Work/Kilns': l['Kilns']['id'], 'Archive': l['Archive']['id'], 'Junk': l['Junk']['id'], 'Trash': l['Trash']['id']}
    def threads(w, folder=None, unread=False): return len({x['root'] for x in w.there() if (folder is None or folder in x['places']) and (not unread or not x['flags'] & 1)})
    for f, i in path.items(): x = next(y for y in every if y['id'] == i); here = [y for y in W.there() if f in y['places']]; ok((x['totalEmails'], x['unreadEmails'], x['totalThreads'], x['unreadThreads']) == (len(here), sum(not y['flags'] & 1 for y in here), threads(W, f), threads(W, f, True)), f'the numbers of {f}', (x, len(here), threads(W, f)))
    q = A.ask('Mailbox/query', c1); ok(q['ids'][:4] == [l[x]['id'] for x in ('Inbox', 'Archive', 'Junk', 'Trash')] and A.ask('Mailbox/query', c1, filter={'role': 'inbox'})['ids'] == [path['INBOX']] and A.ask('Mailbox/query', c1, filter={'parentId': l['Work']['id']})['ids'] == [l['Kilns']['id']] and A.ask('Mailbox/query', c1, filter={'name': 'muller'}, calculateTotal=True)['total'] == 1 and A.ask('Mailbox/query', c1, position=-1, limit=5)['ids'] == q['ids'][-1:], 'folders can be looked for', q); r = A.ask('Mailbox/get', c1, ids=['f999999', path['Work'], 'x'], properties=['name']); ok(r['list'] == [{'id': path['Work'], 'name': 'Work'}] and r['notFound'] == ['f999999', 'x'], 'only what was asked for', r)

    # Every message, with all that it says.
    by = {}
    for acc, w in ((c1, W), (c2, W2)):
        got = A.get(A.all_of(acc), acc); ok(len(got) == len(w.all), f'all {len(w.all)} messages', len(got)); num = {x['number']: x for x in w.all}
        for g in got: x = num[g['messageId'][0]]; x['id'], x['thread'], x['acc'] = g['id'], g['threadId'], acc; by[g['id']] = x; x['got'] = g
    wrong = []
    for x in by.values():
        g = x['got']; names = {'$seen': 1, '$answered': 2, '$flagged': 4, '$draft': 16}; f = {'INBOX': None} ; boxes = {b['id'] for b in every if b['account'] == x['acc'] and ('INBOX' if b['kind'] == 'inbox' else {v: k for k, v in path.items()}.get(b['id'], b['name'])) in x['places']}
        want = {'from': [{'name': x['who'][0] or None, 'email': x['who'][1]}], 'subject': x['subject'] or None, 'receivedAt': z(x['at']), 'size': x['size'], 'inReplyTo': x['refs'][-1:] or None, 'references': x['refs'] or None, 'keywords': {**{k: True for k, bit in names.items() if x['flags'] & bit}, **{k: True for k in x['labels']}}, 'mailboxIds': {i: True for i in boxes}, 'hasAttachment': bool(x['files']), 'cc': [{'name': 'Zoë', 'email': 'zoe@garden.example'}] if x['cc'] else None, 'blobId': x['id']}
        if any(g[k] != v for k, v in want.items()) or len(g['attachments']) != len(x['files']) or [y['name'] for y in g['attachments']] != [f'plan {i} é.pdf' for i in range(len(x['files']))]: wrong.append({k: (g[k], v) for k, v in want.items() if g[k] != v} or g['attachments'])
    ok(not wrong, f'{len(by)} messages say what was written', wrong[:3]); ok(len({x['thread'] for x in by.values()}) == len({(x['acc'], x['root']) for x in by.values()}) and all(len({y['thread'] for y in by.values() if (y['acc'], y['root']) == k}) == 1 for k in {(x['acc'], x['root']) for x in by.values()}), 'conversations hold together, also when their messages came in any order')
    big = max(by.values(), key=lambda x: sum(y['root'] == x['root'] and y['acc'] == x['acc'] for y in by.values())); r = A.ask('Thread/get', ids=[big['thread'], 't999999', 'u1', 'x']); ok(r['list'] == [{'id': big['thread'], 'emailIds': [y['id'] for y in sorted((y for y in by.values() if y['thread'] == big['thread']), key=lambda y: (y['at'], int(y['id'][1:])))]}] and r['notFound'] == ['t999999', 'u1', 'x'], 'a conversation, the oldest first', r)
    x = next(y for y in by.values() if y['files']); r = A.get([x['id']], properties=['attachments', 'headers', 'header:message-id', 'bodyValues', 'textBody', 'htmlBody'], fetchTextBodyValues=True)[0]; ok([A.blob(y['blobId']).d for y in r['attachments']] == x['files'] and A.blob(x['id']).d == x['raw'], 'attachments and the whole message, byte for byte'); h = A.blob(r['attachments'][0]['blobId']); ok(h.getheader('Content-Type') == 'application/octet-stream' and h.getheader('Content-Disposition') == 'attachment' and h.getheader('X-Content-Type-Options') == 'nosniff' and h.getheader('Cache-Control') == 'no-store', 'always as a file, whatever is asked for', h.getheaders())
    ok(r['header:message-id'].strip() == f"<{x['number']}>" and any(y['name'] == 'Subject' for y in r['headers']) and r['bodyValues']['text']['value'].split() == x['text'].split() and r['textBody'][0]['partId'] == 'text' and r['htmlBody'] == r['textBody'], 'the lines above the text, and the text', r); ok(all(A.blob(y).status in (400, 404) for y in ('m999999', 'x', x['id'] + '.999', x['id'] + '-1', x['id'] + '.1.1', 'm0', f"{x['id']}.-1", '..')) and A.blob(x['id'], 'a999').status == 404 and A.blob(x['id'], c2 if x['acc'] == c1 else c1).status == 404, 'and nothing under a wrong name', [(y, A.blob(y).status) for y in ('m999999', 'x', x['id'] + '.999', x['id'] + '-1', x['id'] + '.1.1', 'm0', f"{x['id']}.-1", '..')])
    y = W.write(['INBOX'], subject='two ways', text='only words', html='<p>only <b>words</b></p><script>alert(1)</script>', when=NOW); look(); i = A.all_of(c1, {'subject': 'two ways'})[0]; r = A.get([i], properties=['bodyValues', 'textBody', 'htmlBody', 'account'], fetchAllBodyValues=True, maxBodyValueBytes=6)[0]; ok(r['bodyValues'] == {'text': {'value': 'only w', 'isEncodingProblem': False, 'isTruncated': True}, 'html': {'value': '<p>onl', 'isEncodingProblem': False, 'isTruncated': True}} and r['htmlBody'][0]['type'] == 'text/html' and r['account'] == c1, 'text and HTML, cut where the app wants it', r); g = A.get([i])[0]; num = {y['number']: y}; y['id'], y['thread'], y['acc'], y['got'] = i, g['threadId'], c1, g; by[i] = y

    # Random questions, answered twice.
    def fits(f, x):
        if 'operator' in f: l = [fits(c, x) for c in f['conditions']]; return all(l) if f['operator'] == 'AND' else any(l) if f['operator'] == 'OR' else not any(l)
        name, where = ' '.join([plain(x['who'][0]), x['who'][1]]), plain(x['text']); full = '\n'.join([plain(x['who'][0]), x['who'][1], plain(x['to'] + ' ' + x['cc']), plain(x['subject']), where])
        test = {'text': lambda v: plain(v) in full, 'from': lambda v: any(plain(v) in y for y in (plain(x['who'][0]), x['who'][1])), 'to': lambda v: plain(v) in plain(x['to']), 'cc': lambda v: plain(v) in plain(x['cc']), 'subject': lambda v: plain(v) in plain(x['subject']), 'body': lambda v: plain(v) in where, 'before': lambda v: z(x['at']) < v, 'after': lambda v: z(x['at']) >= v, 'minSize': lambda v: x['size'] >= v, 'maxSize': lambda v: x['size'] < v, 'hasAttachment': lambda v: bool(x['files']) == v,
            'hasKeyword': lambda v: has(x, v), 'notKeyword': lambda v: not has(x, v), 'inMailbox': lambda v: v in x['got']['mailboxIds'], 'inMailboxOtherThan': lambda v: any(i not in v for i in x['got']['mailboxIds']), 'someInThreadHaveKeyword': lambda v: any(has(y, v) for y in kin(x)), 'allInThreadHaveKeyword': lambda v: all(has(y, v) for y in kin(x)), 'noneInThreadHaveKeyword': lambda v: not any(has(y, v) for y in kin(x))}
        return all(test[k](v) for k, v in f.items())
    has = lambda x, v: v in x['got']['keywords']; families = {}
    for x in by.values(): families.setdefault(x['thread'], []).append(x)
    kin = lambda x: families[x['thread']]
    def condition():
        k = R.choice(['text', 'text', 'from', 'to', 'cc', 'subject', 'body', 'before', 'after', 'minSize', 'maxSize', 'hasAttachment', 'hasKeyword', 'notKeyword', 'inMailbox', 'inMailbox', 'inMailboxOtherThan', 'someInThreadHaveKeyword', 'allInThreadHaveKeyword', 'noneInThreadHaveKeyword']); word = lambda: R.choice([R.choice(WORDS), R.choice(WORDS).upper(), 'mul', 'reed', 'JOSE', 'strasse', 'team@', 'x' * 9, R.choice(WORDS)[:3]])
        return {k: word() if k in ('text', 'from', 'to', 'cc', 'subject', 'body') else z(NOW - timedelta(minutes=R.randrange(60 * 24 * 420))) if k in ('before', 'after') else R.choice([300, 700, 1200, 90000]) if 'Size' in k else R.random() < .5 if k == 'hasAttachment' else R.choice(['$seen', '$flagged', '$answered']) if 'Thread' in k else R.choice(['$seen', '$flagged', '$answered', 'Holiday', 'Work', 'nothing']) if 'eyword' in k else R.choice(list(path.values())) if k == 'inMailbox' else R.sample(list(path.values()), 2)}
    def tree(deep=0): return condition() if deep > 2 or R.random() < .55 else {**condition(), **condition()} if R.random() < .3 else {'operator': R.choice(['AND', 'OR', 'NOT']), 'conditions': [tree(deep + 1) for _ in range(R.randrange(1, 4))]}
    keys = {'receivedAt': lambda x: z(x['at']), 'size': lambda x: x['size'], 'subject': lambda x: plain(x['topic']), 'from': lambda x: plain(x['who'][0]) or x['who'][1], 'sentAt': lambda x: x['got']['sentAt']}
    def second(q, acc):
        """The answer of the version in Python."""
        l = [x for x in by.values() if (acc == 'all' or x['acc'] == acc) and (not q.get('filter') or fits(q['filter'], x))]; sort = q.get('sort') or [{'property': 'receivedAt', 'isAscending': False}]; quick = len(sort) == 1 and sort[0]['property'] in ('receivedAt', 'size')
        l.sort(key=lambda x: (x['at'], int(x['id'][1:])), reverse=True)
        if quick: l.sort(key=lambda x: (keys[sort[0]['property']](x), int(x['id'][1:])), reverse=not sort[0]['isAscending'])
        else:
            for s in reversed(sort): l.sort(key=(lambda x: has(x, s['keyword'])) if s['property'] == 'hasKeyword' else (lambda x: datetime.fromisoformat(x['got']['sentAt'])) if s['property'] == 'sentAt' else keys[s['property']], reverse=not s['isAscending'])
        if q.get('collapseThreads'): seen = set(); l = [x for x in l if not (x['thread'] in seen or seen.add(x['thread']))]
        ids = [x['id'] for x in l]; total = len(ids)
        if 'anchor' in q:
            if q['anchor'] not in ids: return {'type': 'anchorNotFound'}
            start = max(0, ids.index(q['anchor']) + q.get('anchorOffset', 0))
        else: start = q.get('position', 0); start = max(0, total + start) if start < 0 else start
        return {'ids': ids[start:start + q['limit']], 'position': start, **({'total': total} if q.get('calculateTotal') else {})}
    wrong = []; kinds = {'found': 0, 'empty': 0}
    for n in range(QUESTIONS):
        acc = R.choice(['all', 'all', c1, c1, c2]); q = {'limit': R.choice([1, 5, 50, 500])}
        if R.random() < .9: q['filter'] = tree()
        if R.random() < .6: q['sort'] = [{'property': k, 'isAscending': R.random() < .5, **({'keyword': R.choice(['$seen', '$flagged', 'Holiday'])} if k == 'hasKeyword' else {})} for k in R.sample(['receivedAt', 'size', 'subject', 'from', 'sentAt', 'hasKeyword'], R.choice([1, 1, 1, 2]))]
        if R.random() < .4: q['collapseThreads'] = True
        if R.random() < .4: q['calculateTotal'] = True
        if R.random() < .3: q['position'] = R.choice([0, 3, 40, 1000, -1, -7, -1000])
        elif R.random() < .2: q['anchor'], q['anchorOffset'] = R.choice(list(by)), R.choice([0, -3, 2])
        got, want = A.ask('Email/query', acc, **q), second(q, acc); got = {k: got.get(k) for k in want}
        if got != want: wrong.append((acc, q, got, want))
        kinds['found' if want.get('ids') else 'empty'] += 1
    ok(not wrong, f'{QUESTIONS} random questions, answered like the second version', (len(wrong), min((str(x) for x in wrong), key=len, default='')[:1500])); ok(kinds['found'] > QUESTIONS / 5 and kinds['empty'] > QUESTIONS / 20, 'and they were neither all empty nor all full', kinds)

    # The words that people type, as in the filters of the apps.
    asked = lambda s, **k: set(A.all_of('all', {'sentence': s}, **k)); says = lambda f: {x['id'] for x in by.values() if f(x)}
    for s, f in (('is:unread', lambda x: not x['flags'] & 1), ('is:starred -from:reed', lambda x: x['flags'] & 4 and 'reed' not in plain(x['who'][0])), ('has:attachment larger:50K', lambda x: x['files'] and x['size'] >= 51200), ('subject:"cafe" OR subject:muller', lambda x: 'cafe' in plain(x['subject']) or 'muller' in plain(x['subject'])), ('in:work', lambda x: 'Work' in x['labels'] or any(k == 'Work' or k.startswith('Work/') for k in x['places'])), ('label:holiday', lambda x: 'Holiday' in x['labels']), ('newer_than:30d', lambda x: x['at'] >= NOW.replace(hour=0, minute=0, second=0) - timedelta(days=30)), ('account:pottery is:answered', lambda x: x['flags'] & 2)): got = asked(s); want = says(f); ok(got == want or s.startswith('newer') and abs(len(got) - len(want)) < 4, f'“{s}” finds {len(want)}', (len(got), len(want), list(got ^ want)[:3]))
    e = A.ask('Email/query', filter={'sentence': 'from:'}); ok(e['error'] == 'invalidArguments' and 'sentence' in e['description'], 'a sentence that can not be read says why', e); two = A.many(('Email/query', {'accountId': 'all', 'filter': {'sentence': 'is:unread subject:kiln'}, 'limit': 5}), ('Email/get', {'accountId': 'all', '#ids': {'resultOf': '0', 'name': 'Email/query', 'path': '/ids'}, 'properties': ['threadId']}), ('Thread/get', {'accountId': 'all', '#ids': {'resultOf': '1', 'name': 'Email/get', 'path': '/list/*/threadId'}}), ('Email/get', {'accountId': 'all', '#ids': {'resultOf': '2', 'name': 'Thread/get', 'path': '/list/*/emailIds'}, 'properties': ['id']}))
    ok(two[0][1]['ids'] and [x['id'] for x in two[1][1]['list']] == two[0][1]['ids'] and {x['id'] for x in two[3][1]['list']} == {y['id'] for i in two[0][1]['ids'] for y in kin(by[i])}, 'one request for a whole page of conversations', two[3]); bad = [{'resultOf': '9', 'name': 'Email/query', 'path': '/ids'}, {'resultOf': '0', 'name': 'Email/get', 'path': '/ids'}, {'resultOf': '0', 'name': 'Email/query', 'path': 'ids'}, {'resultOf': '0', 'name': 'Email/query', 'path': '/ids/99'}, {'resultOf': '0', 'name': 'Email/query', 'path': '/fly'}, {'resultOf': '0', 'name': 'Email/query', 'path': '/*' * 20}, 7]
    ok(all(A.many(('Email/query', {'accountId': 'all', 'limit': 2}), ('Email/get', {'accountId': 'all', '#ids': x}))[1][1]['type'] == 'invalidResultReference' for x in bad) and A.many(('Email/query', {'accountId': 'all'}), ('Email/get', {'accountId': 'all', 'ids': [], '#ids': bad[0]}))[1][1]['type'] == 'invalidArguments', 'and none that leads nowhere')
    x = W.write(['INBOX'], subject='Große <b>Überraschung</b> & more', text='Nothing here. ' * 60 + 'The hidden Schlüssel is <i>under</i> the oven.', when=NOW, who=PEOPLE[0]); look(); i = A.all_of(c1, {'subject': 'grosse'})[0]; r = A.ask('SearchSnippet/get', emailIds=[i, 'm999'], filter={'operator': 'AND', 'conditions': [{'text': 'SCHLUSSEL'}, {'subject': 'uberr'}, {'operator': 'NOT', 'conditions': [{'text': 'nothing'}]}]})
    ok(r['notFound'] == ['m999'] and r['list'][0]['subject'] == 'Große &lt;b&gt;<mark>Überr</mark>aschung&lt;/b&gt; &amp; more' and '<mark>Schlüssel</mark> is &lt;i&gt;under&lt;/i&gt;' in r['list'][0]['preview'] and '<mark>Nothing' not in r['list'][0]['preview'], 'why something was found, with nothing that could be HTML', r); W.take(x, 'INBOX')

    # An answer about something else starts a conversation of its own, and one with only `Re:` does not.
    x = W.write(['INBOX'], subject='Oven plans', when=NOW - timedelta(minutes=9)); y = W.write(['INBOX'], subject='AW: RE: oven plans', reply=x, when=NOW - timedelta(minutes=8)); q = W.write(['INBOX'], subject='Lunch on Friday', reply=x, when=NOW - timedelta(minutes=7)); look(); g = {z_['subject']: z_['threadId'] for z_ in A.get(A.all_of(c1, {'after': z(NOW - timedelta(minutes=10))}), properties=['subject', 'threadId'])}; ok(g['Oven plans'] == g['AW: RE: oven plans'] != g['Lunch on Friday'], 'a new subject is a new conversation', g); [W.take(k, 'INBOX') for k in (x, y, q)]; look()

    # Codes.
    good = 'Authentication-Results: mx.kiln.example; dkim=pass header.d=bank.example; spf=pass; dmarc=pass header.from=bank.example\n'; x = W.write(['INBOX'], subject='Your code', text='Your verification code is 482913. It expires in 10 minutes.', who=('Bank', 'no-reply@bank.example'), when=datetime.now(timezone.utc), head=good, flags=0, labels=[]); y = W.write(['INBOX'], subject='Your code', text='Your verification code is 771204.', who=('Bank', 'no-reply@bank.example'), when=datetime.now(timezone.utc), flags=0, labels=[]); look(); l = A.all_of('all', {'hasCode': True}); g = A.get(l, properties=['code', 'codeExpires', 'trust', 'trustReason', 'codeSite', 'codeHeld']); ok(len(g) == 1 and g[0]['code'] == '482913' and g[0]['trust'] == 'proven' and g[0]['codeSite'] == 'bank.example' and 0 < (datetime.fromisoformat(g[0]['codeExpires']) - datetime.now(timezone.utc)).total_seconds() <= 600, 'the codes that work now, for the list', g)
    g = A.get(A.all_of(c1, {'operator': 'AND', 'conditions': [{'subject': 'your code'}, {'hasCode': False}]}), properties=['code', 'codeHeld', 'trust']); ok([(z_['code'], z_['codeHeld'], z_['trust'] != 'proven') for z_ in g] == [(None, True, True)], 'and none of a sender who is not proven', g); boss("update messages set code_until = now() - interval '1 second' where code is not null"); ok(A.all_of('all', {'hasCode': True}) == [] and [q['code'] for q in A.get(l, properties=['code'])] == [None], 'nor one that is over'); [W.take(q, 'INBOX') for q in (x, y)]; look()

    # An app that keeps a copy. After every change it asks only for what is new, and then has what is really there.
    copy = {}
    def full(acc): return {'Email': {x['id']: x for x in A.get(A.all_of(acc), acc, ['mailboxIds', 'keywords', 'threadId'])}, 'Mailbox': {x['id']: x for x in A.boxes(acc)}}
    def states(acc): return {k: A.ask(f'{k}/get', acc, ids=[])['state'] for k in ('Email', 'Mailbox', 'Thread')}
    def threads_of(c): out = {}; [out.setdefault(x['threadId'], set()).add(i) for i, x in c['Email'].items()]; return out
    def follow(acc):
        c, was = copy[acc]; old = threads_of(c); n = 0
        for kind in ('Email', 'Mailbox', 'Thread'):
            d = A.ask(f'{kind}/changes', acc, sinceState=was[kind])
            if 'error' in d: return d
            n += len(d['created'] + d['updated'] + d['destroyed'])
            if kind == 'Thread': heard = d; continue
            for i in d['destroyed']: c[kind].pop(i, None)
            new = d['created'] + d['updated']; got = A.get(new, acc, ['mailboxIds', 'keywords', 'threadId']) if kind == 'Email' else A.ask('Mailbox/get', acc, ids=new)['list']; assert not set(d['destroyed']) & {x['id'] for x in got}; c[kind].update({x['id']: x for x in got}); was[kind] = d['newState']
        now = threads_of(c); was['Thread'] = heard['newState']; return {'n': n, 'threads': {i for i in set(old) | set(now) if old.get(i) != now.get(i)} <= set(heard['created'] + heard['updated'] + heard['destroyed']), 'made': set(now) - set(old) <= set(heard['created']) | set(heard['updated']), 'gone': set(old) - set(now) <= set(heard['destroyed'])}
    for acc in (c1, 'all'): copy[acc] = (full(acc), states(acc))
    def change():
        """What another mail program could do."""
        x = R.choice(W.there()); k = R.random(); f = R.choice(list(x['places'])); other = [y for y in path if y not in x['places']]
        if k < .25: W.mark(x, flags=x['flags'] ^ R.choice([1, 4, 2]))
        elif k < .35: W.mark(x, labels=R.sample(LABELS, R.randrange(3)))
        elif k < .5 and other: W.take(x, f); W.put(x, R.choice(other))
        elif k < .6 and other: W.put(x, R.choice(other))
        elif k < .7: W.take(x, f)
        elif k < .75: gone = [y for y in W.all if not y['places']]; gone and W.put(R.choice(gone), 'INBOX')
        elif k < .8: s1.renumber(R.choice(list(path)))
        elif k < .84: n = f'New {R.getrandbits(30)}'; s1.create(n)
        elif k < .87: l = [n for n in s1.folders if n.startswith('New')]; l and s1.folders.pop(R.choice(l))
        else: W.write([R.choice(list(path))], reply=R.choice(W.there()) if R.random() < .5 else None, when=NOW - timedelta(minutes=R.randrange(5000)))
        for w in W.all: w['places'] = {q: next((u for u, v in s1.folders[q]['all'].items() if v[0] is w['raw']), None) for q in w['places'] if q in s1.folders}
    bad, said = [], []
    for n in range(40):
        [change() for _ in range(R.choice([0, 1, 1, 2, 6]))]
        # A server that counts changes would count these as well.
        for q in s1.folders.values(): q['bump'] = q.get('bump', 0) + 1
        look()
        for acc in copy:
            r = follow(acc); real = full(acc)
            if 'error' in r or copy[acc][0] != real or not (r['threads'] and r['made'] and r['gone']): bad.append((n, acc, r, [(k, i, copy[acc][0][k].get(i), real[k].get(i)) for k in real for i in set(real[k]) | set(copy[acc][0][k]) if copy[acc][0][k].get(i) != real[k].get(i)][:3])); copy[acc] = (real, states(acc))
            said.append(r.get('n', 0))
    ok(not bad, 'after 40 rounds of changes, a copy that only asks for what is new is still right', bad[:2]); ok(max(said) > 0 and 0 in said, 'and nothing is told twice', said); there = {x['number'] for x in W.there()}; got = {x['messageId'][0] for x in A.get(A.all_of(c1), c1, ['messageId'])}; ok(got == there, 'and it is what the mail server has', (len(got), len(there)))
    x = W.write(['INBOX'], subject='boomerang', when=NOW); look(); one = A.all_of(c1, {'subject': 'boomerang'}); W.take(x, 'INBOX'); look(); W.put(x, 'INBOX'); look(); two = A.all_of(c1, {'subject': 'boomerang'}); ok(len(one) == len(two) == 1 and one != two and A.ask('Email/get', c1, ids=one)['notFound'] == one and A.blob(one[0]).status == 404 and A.blob(two[0]).d == x['raw'], 'a message that was gone and came back has a new name, because apps have forgotten the old one', (one, two))
    st = states(c1)['Email']; ok(all(A.ask('Email/changes', c1, sinceState=x)['error'] == 'cannotCalculateChanges' for x in ('x', '-1', '99999999', '1.2')) and A.ask('Email/changes', c1, sinceState='0', maxChanges=3)['error'] == 'cannotCalculateChanges' and A.ask('Email/changes', 'all', sinceState='999.1')['error'] == 'cannotCalculateChanges', 'an app that missed too much asks for everything'); boss("update removed set at = now() - interval '31 days'"); look(); ok(boss('select count(*) from removed where person = 1') == '0' and A.ask('Email/changes', c1, sinceState='1')['error'] == 'cannotCalculateChanges' and A.ask('Email/changes', c1, sinceState=st)['updated'] == [], 'what is gone is remembered for 30 days')

    # News, as they happen.
    def listen(who, more=''):
        """Reads what comes in, until the end."""
        c = http.client.HTTPConnection('127.0.0.1', m.port, timeout=60); c.request('GET', f'/api/events?types=*&closeafter=no&ping=5{more}', headers={'Host': 'mail.example', 'Cookie': '; '.join(f'{k}={v}' for k, v in who.jar.items())}); line = c.sock; r = c.getresponse(); out = {'line': line, 'status': r.status, 'kind': r.getheader('Content-Type'), 'said': [], 'end': False}
        def go():
            name = None
            try:
                for l in r:
                    l = l.decode().strip()
                    if l.startswith('event: '): name = l[7:]
                    if l.startswith('data: '): out['said'].append((time.monotonic(), name, json.loads(l[6:])))
            except (OSError, http.client.HTTPException): pass
            out['end'] = True
        threading.Thread(target=go, daemon=True).start(); return out
    e, f = listen(a), listen(b); once = listen(a, '&closeafter=state'.replace('&', '&', 1)); ok(until(lambda: e['said'] and f['said'], 10) and e['kind'] == 'text/event-stream' and e['said'][0][2]['changed'][c1]['Email'] == states(c1)['Email'] and set(f['said'][0][2]['changed']) == {c3, 'all'}, 'an app hears how far everything is', (e['said'][:1], f['said'][:1])); time.sleep(6.5); ok([x[1] for x in e['said']] == ['state', 'ping'], 'and otherwise only that the line is there', e['said']); n = len(f['said']); W.write(['INBOX'], when=NOW, subject='ring'); look(); start = time.monotonic(); ok(until(lambda: e['said'][-1][1] == 'state' and len([x for x in e['said'] if x[1] == 'state']) > 1, 10) and all(x[1] == 'ping' for x in f['said'][n:]), "Ada hears about a new message at once, and Bob does not", (e['said'][-2:], f['said'][n:]))
    x = sign_in('ada'); g = listen(x); until(lambda: g['said'], 10); x.go('/out', 'POST', ''); ok(until(lambda: g['end'], 15) and not e['end'], 'who signs out hears nothing more', g['said'][-1:]); ok(listen(Browser(m.port))['status'] == 401 and 'pottery' not in str(e['said']) and 'ring' not in str(e['said']), 'nobody else hears anything, and nothing about the messages themselves'); many = [listen(a) for _ in range(25)]; ok(sorted({x['status'] for x in many}) == [200, 429], 'not more than somebody needs', [x['status'] for x in many]); [x['line'].shutdown(socket.SHUT_RDWR) for x in many if x['status'] == 200]; ok(until(lambda: listen(a)['status'] == 200, 20), 'and room again when they are closed')

    # Bob, and everybody who tries.
    mine, his = A.all_of(c1)[:3], B.all_of(c3); ok(len(his) == len(W3.all) and B.all_of() and not set(B.all_of()) & set(A.all_of()), 'Bob has his own'); tries = [B.ask('Email/get', acc, ids=mine) for acc in ('all', c3)] + [B.ask('Thread/get', ids=[big['thread']]), B.ask('Mailbox/get', ids=list(path.values())), B.ask('SearchSnippet/get', emailIds=mine, filter={'text': 'a'})]; ok(all(r['list'] == [] and r['notFound'] for r in tries) and all(B.ask(x, c1, **k)['error'] == 'accountNotFound' for x, k in (('Email/get', {'ids': mine}), ('Email/query', {}), ('Email/changes', {'sinceState': '0'}), ('Mailbox/get', {}), ('Thread/get', {'ids': []}), ('Mailbox/changes', {'sinceState': '0'}), ('Mailbox/query', {}), ('SearchSnippet/get', {'emailIds': mine}))), "nobody finds anything of Ada's", tries); ok(B.ask('Email/query', filter={'inMailbox': path['INBOX']})['ids'] == [] and B.ask('Email/query', anchor=mine[0])['error'] == 'anchorNotFound' and all(B.blob(x, acc).status == 404 for x in mine for acc in ('all', c1, c3)), 'nor by asking for her folder, her message or her file')
    def junk(deep=0): k = R.random(); return R.choice([None, True, 0, -1, 7, 2 ** 40, 1.5, '', 'x', 'm1', 'f1', '$seen', '\0', "' or 1=1 --", '%', 'é' * 50, '9' * 30]) if deep > 3 or k < .6 else [junk(deep + 1) for _ in range(R.randrange(4))] if k < .8 else {R.choice(['operator', 'conditions', 'text', 'inMailbox', 'property', 'ids', 'x', 'resultOf', 'path', '']): junk(deep + 1) for _ in range(R.randrange(4))}
    names = ['ids', 'properties', 'filter', 'sort', 'position', 'anchor', 'anchorOffset', 'limit', 'calculateTotal', 'collapseThreads', 'clock', 'sinceState', 'maxChanges', 'emailIds', '#ids', 'fetchAllBodyValues', 'maxBodyValueBytes']; methods = ['Mailbox/get', 'Mailbox/query', 'Mailbox/changes', 'Email/get', 'Email/query', 'Email/changes', 'Thread/get', 'Thread/changes', 'SearchSnippet/get', 'Email/set', 'Core/echo']; fails = []
    def poke(seed):
        q = random.Random(seed); calls = [[q.choice(methods), {**({'accountId': q.choice(['all', c1])} if q.random() < .95 else {}), **{k: junks[q.randrange(len(junks))] for k in q.sample(names, q.randrange(4))}}, str(i)] for i in range(5)]; r = Jmap(a).raw(calls); return [] if r.status == 200 and not any(x[1].get('type') == 'serverFail' for x in r.j['methodResponses']) else [(r.status, calls, r.text[:300])]
    junks = [junk() for _ in range(3000)]
    with concurrent.futures.ThreadPoolExecutor(8) as pool: fails = sum(pool.map(poke, range(SEED % 1000, SEED % 1000 + 400)), [])
    ok(not fails, '2,000 questions full of rubbish, and each gets a proper answer', fails[:2]); hard = {'operator': 'AND', 'conditions': [{'text': 'a'}]}
    for _ in range(30): hard = {'operator': 'OR', 'conditions': [hard]}
    ok(A.ask('Email/query', filter=hard)['error'] == 'invalidArguments' and A.ask('Email/query', filter={'operator': 'OR', 'conditions': [{'minSize': 1}] * 5000})['error'] == 'invalidArguments' and A.ask('Email/query', filter={'operator': 'OR', 'conditions': []})['ids'] == [] and len(A.ask('Email/query', filter={'operator': 'AND', 'conditions': []}, limit=3)['ids']) == 3, 'filters that are too deep or too long, and empty ones', [A.ask('Email/query', filter=hard), A.ask('Email/query', filter={'operator': 'OR', 'conditions': [{'minSize': 1}] * 5000}), A.ask('Email/query', filter={'operator': 'OR', 'conditions': []}), len(A.ask('Email/query', filter={'operator': 'AND', 'conditions': []}, limit=3).get('ids', []))])

    # When something around it is away, and what is left behind.
    reader.terminate(); reader.wait(); r = A.ask('Email/get', ids=mine[:1], properties=['bodyValues']); ok(r['error'] == 'serverUnavailable' and A.ask('Email/get', ids=mine[:1])['error'] == 'serverUnavailable' and A.ask('Email/get', ids=mine[:1], properties=['subject'])['list'], 'without the reading program, lists still work', r); m.end(); ok(m.p.returncode == 0, 'it stops, also while apps are listening', m.p.returncode); logs += m.said; log = ''.join(logs)
    leaks = [x for x in ('pottery', 'Maya', 'kiln', 'INBOX', 'ada', 'Bob', '482913', 'ring', 'plan', 'Holiday') if x in log]; ok(not leaks, 'the log names nobody and nothing', [x for x in log.split('\n') if any(y in x for y in leaks)][:4]); whole = ''.join(boss(f'select t::text from {x} t') for x in ('messages', 'places', 'folders', 'links', 'removed')); ok(not [x for x in ('pottery', 'Maya', 'glaze', 'Holiday', 'Archive ', 'INBOX', by[next(iter(by))]['number']) if x in whole or x.encode().hex() in whole], 'the database shows neither words, names, labels nor message numbers')
    p.down(); pg.stop()
print(f'{net.done} checks, {net.bad} failed, seed {SEED}'); sys.exit(net.bad > 0)
