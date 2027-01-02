#!/usr/bin/env python3
"""Tests fetching mail from a real mail server (Dovecot) and from made-up ones that follow the rules, break or lie: every message
arrives once, whatever happens in between. Usage: tests/fetch.py FOLDER-OF-CODI PROGRAM-THAT-READS-MAIL [SEED]. All mail is made up.
Besides what tests/service.py needs, it needs Dovecot 2.3, and `imap.kiln.example` has to lead to this computer, for example with the
line `127.0.0.1 imap.kiln.example` in /etc/hosts. MAIL_SERVICE names a program that is built already. SPDX-License-Identifier: Apache-2.0"""
import json, os, random, re, socket, subprocess, sys, tempfile, threading, time
from collections import Counter
from email.message import EmailMessage
from email.utils import format_datetime
from datetime import datetime, timedelta, timezone
from pathlib import Path
HOME, READER = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(); SEED = int(sys.argv[3]) if len(sys.argv) > 3 else random.randrange(1 << 32); R = random.Random(SEED); sys.path.insert(0, str(HOME/'tests')); sys.argv = sys.argv[:1]
import net, openid
from net import ok, run, until
from mail_service import NAME, Browser, Jmap, Mail, build, database
from mail_servers import HOST, Dovecot, Line, MadeUp, Rude, certificates
import mail_service
if socket.gethostbyname(HOST) != '127.0.0.1': sys.exit(f'{HOST} has to lead to this computer')
NOW = datetime.now(timezone.utc)

def mail(subject, text='hello', name='Maya Reed', address='maya@pottery.example', head='', files=0, when=NOW):
    m = EmailMessage(); m['From'] = f'{name} <{address}>'; m['To'] = 'ada@kiln.example'; m['Subject'] = subject; m['Date'] = format_datetime(when); m['Message-ID'] = f'<{R.getrandbits(64):x}@pottery.example>'; m.set_content(text)
    for i in range(files): m.add_attachment(R.randbytes(R.choice([0, 10, 5000, 200000])), maintype='application', subtype='octet-stream', filename=f'file {i}.bin')
    return (head + m.as_string()).replace('\r\n', '\n').replace('\n', '\r\n').encode()

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    t = Path(t); os.chmod(t, 0o755); certs = t/'certs'; certs.mkdir(); r = subprocess.run(['go', 'build', '-o', str(t/'peer'), '.'], cwd=HOME/'tests/net/peer', capture_output=True, text=True, env={**os.environ, 'GOFLAGS': '-mod=mod', 'GOTOOLCHAIN': 'local'}); ok(r.returncode == 0, 'the certificates are made', r.stderr); run(t/'peer', 'certs', certs); own = t/'mail-certs'; own.mkdir(); certificates(own)
    program = Path(os.environ.get('MAIL_SERVICE') or t/'mail-service'); program.exists() or build(HOME, program) or sys.exit(1); r = run(program, 'keys', t/'keys'); public = json.loads(r.stdout)['keys'][0]
    pg = database(t, certs); boss = lambda q: pg.sql(q, 'mail'); p = openid.Provider(t, certs, (NAME, 'https://mail.example/signed-in'), public)
    reader = [None]
    def start_reader(port=0): reader[0] = subprocess.Popen([READER, f'127.0.0.1:{port}'], stdout=subprocess.PIPE, text=True); return int(reader[0].stdout.readline().rsplit(':', 1)[1])
    reader_port = start_reader(); base = mail_service.settings(t, pg, p.issuer, trust_file=str(certs/'root.pem')); base |= {'pictures': {'off': True}, 'reader': {'port': reader_port}, 'fetch': {'every': 300, 'inside': True, 'trust_file': str(own/'trusted.pem'), 'providers': {HOST: 'mx.kiln.example'}}}
    def settings(name, **more): s = json.loads(json.dumps(base)); s['fetch'].update(more); s['fetch'] = {k: v for k, v in s['fetch'].items() if v is not None}; (t/f'{name}.json').write_text(json.dumps(s)); return t/f'{name}.json'
    S = settings('s'); r = run(program, 'upgrade', S); ok(r.stdout == b'5 steps done\n', 'the tables are made', r.stderr); m = Mail(program, S)
    def sign_in(who): b = Browser(m.port); p.who = {'sub': f'id-of-{who}', 'name': who.title(), 'email': f'{who}@reed.example', 'email_verified': True, 'roles': ['mailUser']}; b.go(p.enter(b.go('/in?to=/').to)); return b
    a, b = sign_in('ada'), sign_in('bob'); logs = []; count = [0]
    def account(port, who=None, word='first word'): count[0] += 1; r = (who or a).go('/api/accounts', 'POST', {'address': f'box{count[0]}@kiln.example', 'host': HOST, 'port': port, 'login': 'ada@kiln.example', 'password': word}); assert r.status == 201, r.text; return r.j['id']
    def look(s=S, now=True, timeout=300):
        """One look into every account that is due."""
        if now: boss('update accounts set next_at = now(), holder = null, held_until = null')
        r = run(program, 'fetch', s, 'once', timeout=timeout); said = (r.stdout + r.stderr).decode(); logs.append(said); ok(r.returncode == 0, 'a look ends well', (r.returncode, said)); return said
    def state(i, who=None): return next(x for x in (who or a).go('/api/accounts').j if x['id'] == i)
    def folders(i, who=None):
        """All folders of an account, under their whole names."""
        l = Jmap(who or a).boxes(f'a{i}'); by = {f['id']: f for f in l}; whole = lambda f: (whole(by[f['parentId']]) + '/' if f['parentId'] else '') + ('INBOX' if f['role'] == 'inbox' else f['name']); return {whole(f): {'id': f['id'], 'role': f['role'] or '', 'messages': f['totalEmails'], 'unread': f['unreadEmails']} for f in l}
    def listed(i, folder, who=None):
        """What an app sees of the messages in a folder, the newest first."""
        m = Jmap(who or a); l = m.get(m.all_of(f'a{i}', {'inMailbox': folders(i, who)[folder]['id']}), f'a{i}', ['subject', 'from', 'preview', 'size', 'receivedAt', 'keywords', 'isWhole', 'trouble', 'code', 'trust', 'codeHeld']); bits = {'$seen': 1, '$answered': 2, '$flagged': 4, '$draft': 16}
        return [{'id': x['id'], 'at': x['receivedAt'], 'size': x['size'], 'whole': x['isWhole'], 'trouble': x['trouble'], 'code': x['code'], 'flags': sum(bits.get(k, 0) for k in x['keywords']), 'labels': sorted(k for k in x['keywords'] if k not in bits),
            'card': None if x['trouble'] else {'subject': x['subject'], 'from': [{'name': p['name'], 'address': p['email']} for p in x['from'] or []], 'preview': x['preview'], 'trust': x['trust'], 'code_held': x['codeHeld']}} for x in l]
    def subjects(i, folder): return sorted(x['card']['subject'] for x in listed(i, folder))
    def original(x, who=None): r = Jmap(who or a).blob(x); return (r.status, r.d, r.getheader('Content-Disposition'))
    def once(i, what):
        """Everything is here once: as many messages as different ones at the server, each with its own bytes."""
        n = boss(f'select count(*), count(distinct mark), count(card), count(*) filter (where gone is null) from messages where account = {i}'); return n

    # The same things, with a real server and with a made-up one.
    def common(kind, server, port, i):
        first = {f'{kind} {n}': mail(f'{kind} {n}', f'text of {n}\n' * R.randrange(1, 50), files=R.choice([0, 0, 0, 1, 3])) for n in range(45)}; names = ['Entwürfe & Pläne', 'Kinder/Schule', 'with "quotes" and \\', '日本語 🎈', 'empty']
        if kind == 'real': names[2] = 'with "quotes"'
        for n in names: server.create(n)
        items = list(first.items()); parts = {'INBOX': items[:30], names[0]: items[30:35], names[1]: items[35:40], names[2]: items[40:42], names[3]: items[42:45], 'empty': []}
        for f, l in parts.items():
            if kind == 'real': server.add_all(f, [r for _, r in l]) if l else None
            else: [server.add(f, r) for _, r in l]
        before = server.state() if kind == 'real' else None; said = look(); s = state(i); ok(s['trouble'] is None and s['fetched'] and 'trouble' not in said, f'{kind}: the first look ends without trouble', (s, said))
        f = folders(i); ok(set(parts) <= set(f) and 'only a parent' not in f and f['INBOX']['role'] == 'inbox', f'{kind}: all folders are here, with their real names', list(f)); ok(all(subjects(i, n) == sorted(x for x, _ in l) for n, l in parts.items()), f'{kind}: every message is in its folder, once', {n: subjects(i, n) for n in parts}); ok(once(i, '') == '45|45|45|45', f'{kind}: 45 messages', once(i, ''))
        got = {x['card']['subject']: original(x['id']) for n in parts for x in listed(i, n)}; ok(all(got[n][:2] == (200, r) for n, r in first.items()), f'{kind}: every byte is as it was sent', [n for n in first if got.get(n, ('', ''))[1] != first[n]][:3]); ok('attachment' in got[items[0][0]][2], 'an original is only given as a file')
        x = next(x for x in listed(i, 'INBOX') if x['card']['subject'] == items[0][0]); ok(x['card']['from'] == [{'name': 'Maya Reed', 'address': 'maya@pottery.example'}] and x['card']['preview'].startswith('text of 0') and x['size'] == len(items[0][1]) and x['whole'], f'{kind}: a list has what it needs', x)
        if before: ok(server.state() == before, 'real: nothing changed at the server, not even what counts as read')
        ids = lambda: {x['card']['subject']: x['id'] for n in folders(i) for x in listed(i, n)}; old = ids(); look(); ok(ids() == old and once(i, '') == '45|45|45|45', f'{kind}: a second look finds nothing new')
        return parts, names, ids, old

    certs2 = own; d = Dovecot(t, own); line = Line(d.port); i = account(line.port)
    parts, names, ids, old = common('real', d, line.port, i); quiet = line.bytes; look(); ok(line.bytes - quiet < 12000, 'real: a look at a mailbox without news needs few bytes', line.bytes - quiet)
    ok({n: f['role'] for n, f in folders(i).items() if f['role']} == {'INBOX': 'inbox', 'Sent': 'sent', 'Trash': 'trash'}, 'real: the server says which folder is for what', folders(i))

    # What other mail programs do there.
    d.add('INBOX', mail('real new'), '\\Seen \\Flagged Holiday', '24-Dec-2026 23:59:58 -0600'); d.flag(1, 'INBOX', '+FLAGS', '\\Seen \\Answered $Label1'); d.move(2, 'INBOX', names[0]); d.copy(3, 'INBOX', names[1]); d.remove(4, 'INBOX'); look(); box = {x['card']['subject']: x for x in listed(i, 'INBOX')}
    x = box['real new']; ok(x['flags'] == 5 and x['labels'] == ['Holiday'] and x['at'] == '2026-12-25T05:59:58Z', 'real: a new message, with its marks, its label and the time when it came', x); ok(box['real 0']['flags'] == 3 and box['real 0']['labels'] == ['$Label1'], 'real: marks that changed', box['real 0'])
    ok('real 1' not in box and [x['id'] for x in listed(i, names[0]) if x['card']['subject'] == 'real 1'] == [old['real 1']], 'real: a moved message is in its new folder, and still the same one'); ok(box['real 2']['id'] == old['real 2'] and 'real 2' in subjects(i, names[1]), 'real: a copy is one message in two folders'); ok('real 3' not in box and once(i, '') == '46|46|46|45' and original(old['real 3'])[0] == 404, 'real: a removed message is out of sight, and kept for a while', once(i, ''))
    d.flag(1, 'INBOX', '-FLAGS', '\\Seen $Label1'); look(); x = next(x for x in listed(i, 'INBOX') if x['id'] == old['real 0']); ok(x['flags'] == 2 and x['labels'] == [], 'real: marks that were taken away', x)
    boss(f"update messages set gone = now() - interval '29 days' where gone is not null"); look(); ok(once(i, '') == '46|46|46|45', 'after 29 days it is still there'); boss(f"update messages set gone = now() - interval '31 days' where gone is not null"); look(); ok(once(i, '') == '45|45|45|45' and original(old['real 3'])[0] == 404, 'after 30 days it is removed here too', once(i, ''))

    # Folders that move, end and start again.
    was = folders(i)[names[1]]['id']; now = ids(); quiet = line.bytes; d.rename(names[1], 'Archiv/Schule 2026'); look(); f = folders(i); ok(names[1] not in f and f['Archiv/Schule 2026']['id'] == was and ids() == now and once(i, '') == '45|45|45|45', 'real: a folder with a new name is the same folder', f); ok(line.bytes - quiet < 700000, 'real: and its messages are not fetched again', line.bytes - quiet)
    d.delete(names[3]); d.create(names[3]); d.add(names[3], mail('real reborn')); look(); ok(subjects(i, names[3]) == ['real reborn'], 'real: a folder that was made again starts from the beginning', subjects(i, names[3])); d.delete(names[3]); look(); ok(names[3] not in folders(i) and once(i, '').endswith('|42'), 'real: a folder that is gone', (list(folders(i)), once(i, '')))

    # A line that breaks somewhere, again and again.
    d.create('many'); more = [mail(f'real many {n}', 'x' * R.randrange(20000), files=R.choice([0, 0, 1])) for n in range(60)]; d.add_all('many', more); breaks = 0; seen = set()
    for n in range(200):
        line.cut = R.randrange(3000, 400000); said = look(); s = state(i); seen.add(s['trouble']); breaks += s['trouble'] is not None; c = boss(f'select count(*), count(distinct (folder, uid)) from places where person = 1').split('|'); assert c[0] == c[1]
        if s['trouble'] is None and len(listed(i, 'many')) == 60: break
    line.cut = None; look(); l = listed(i, 'many'); ok(breaks > 3 and seen <= {None, 'server'}, f'real: the line broke {breaks} times', seen); ok(Counter(x['card']['subject'] for x in l) == Counter(f'real many {n}' for n in range(60)) and sorted(original(x['id'])[1] for x in l) == sorted(more), 'real: and every message arrived once and whole', len(l)); n = once(i, '').split('|'); ok(n[0] == n[1] == n[2], 'real: none is there twice', n)

    # A password that was changed.
    d.set_word('second "word" ü'); time.sleep(1.1); look(); s = state(i); calls = line.calls; ok(s['trouble'] == 'password', 'real: the person hears that the password is wrong', s); look(now=False); ok(line.calls == calls, 'and it is not tried again and again'); wait = float(boss(f"select extract(epoch from next_at - now()) from accounts where id = {i}")); ok(3000 < wait <= 3600, 'but in an hour', wait)
    ok(a.go(f'/api/accounts/{i}/password', 'POST', {'password': 'a\r\nb'}).j == {'error': 'password'} and a.go(f'/api/accounts/{i}/password', 'POST', '{').status == 400 and b.go(f'/api/accounts/{i}/password', 'POST', {'password': 'x'}).status == 404 and a.go('/api/accounts/x/password', 'POST', {'password': 'x'}).status == 404, 'a wrong new password, and somebody else'); ok(state(i)['trouble'] == 'password', 'Bob changed nothing')
    now = ids(); d.add('INBOX', mail('real after')); ok(a.go(f'/api/accounts/{i}/password', 'POST', {'password': d.word}).status == 200, 'the new one'); look(now=False); s = state(i); ok(s['trouble'] is None and {**now, 'real after': ids().get('real after')} == ids() and ids()['real after'], 'real: with the new password it goes on at once, and nothing is there twice', s)
    del now

    # The made-up server: old, without extras, and with every way to write things.
    f = MadeUp(own); j = account(f.port); f.create('Post', '\\Junk'); parts, names, ids, old = common('made-up', f, f.port, j)
    ok(folders(j)['Post']['role'] == 'junk', 'made-up: what the server says about a folder'); bodies = lambda: sum('BODY' in x for x in f.said); n = bodies(); look(); ok(bodies() == n, 'made-up: nothing is fetched twice, also from a server that does not count changes')
    f.folders[names[1] + ' neu'] = f.folders.pop(names[1]); n = bodies(); was = folders(j)[names[1]]['id']; look(); ok(folders(j)[names[1] + ' neu']['id'] == was and bodies() == n + 1 and ids() == old, 'made-up: a new name costs one message', bodies() - n)
    f.renumber('INBOX'); look(); ok(ids() == old and once(j, '') == '45|45|45|45', 'made-up: new numbers for everything, and still each message once', once(j, ''))
    f.add('INBOX', mail('made-up good 1')); f.broken.add(f.add('INBOX', mail('made-up broken'))); f.add('INBOX', mail('made-up good 2')); look(); ok({'made-up good 1', 'made-up good 2'} <= set(subjects(j, 'INBOX')) and state(j)['trouble'] is None and 'made-up broken' not in subjects(j, 'INBOX'), 'a message that the server can not give keeps nobody else away', state(j)); f.broken.clear(); look(); ok('made-up broken' in subjects(j, 'INBOX'), 'and it comes as soon as it can')
    o = MadeUp(own, can='IMAP4rev1 AUTH=PLAIN CONDSTORE'); w = account(o.port); o.add('INBOX', mail('one')); o.broken.add(o.add('INBOX', mail('two'))); look(); first = subjects(w, 'INBOX'); o.broken.clear(); look(); ok(first == ['one'] and subjects(w, 'INBOX') == ['one', 'two'], 'the same with a server that counts changes: a folder is not done while one is missing', (first, subjects(w, 'INBOX')))
    n = len(o.said); look(); ok(not any('FETCH' in x for x in o.said[n:]), 'and when it is done, nothing is asked twice', o.said[n:]); boss(f'delete from accounts where id = {w}'); o.end()
    big = mail('made-up large', 'y' * 70 + '\n' + 'z' * 100); f.add('INBOX', big + b'q' * 1200000, size=60_000_000); look(); x = next(x for x in listed(j, 'INBOX') if x['card'] and x['card']['subject'] == 'made-up large'); ok(not x['whole'] and x['size'] == 60_000_000 and len(original(x['id'])[1]) == 1_000_000, 'of a message that is too large, the beginning is here', {k: v for k, v in x.items() if k != 'card'})
    for n, bad in enumerate((b'', b'\0' * 100, bytes(range(256)) * 20, b'no head at all', b'Subject: only a head', b'From: a@b.example\r\nFrom: c@d.example\r\n\r\ntwo')): f.add('INBOX', bad)
    look(); ok(boss(f'select count(*) from places p join folders f on f.id = p.folder where f.account = {j}') == str(sum(len(x['all']) for x in f.folders.values())) and state(j)['trouble'] is None, 'odd messages arrive too', state(j)); keep = [original(x['id'])[1] for x in listed(j, 'INBOX')]; ok(bytes(range(256)) * 20 in keep and b'' in keep, 'with every byte')
    f.create('zwei'); [f.add('zwei', mail(f'zwei {n}')) for n in range(3)]; look(); v = f.folders.pop('zwei')['validity']; f.create('drei'); f.folders['drei']['validity'] = v; [f.add('drei', mail(f'drei {n}')) for n in range(3)]; look(); ok(subjects(j, 'drei') == ['drei 0', 'drei 1', 'drei 2'] and 'zwei' not in folders(j), 'another folder with the same numbers is not taken for the old one', subjects(j, 'drei'))
    allowed = re.compile(r'CAPABILITY|AUTHENTICATE PLAIN|LIST "" "\*"|EXAMINE "[^\r\n]*"|UID FETCH [\d,:*]+ \((UID FLAGS( INTERNALDATE)?|UID INTERNALDATE RFC822\.SIZE|UID BODY\.PEEK\[\](<0\.1000000>)?)\)'); ok(f.said and all(allowed.fullmatch(x) for x in f.said), 'only questions were asked that change nothing', [x for x in f.said if not allowed.fullmatch(x)][:5])
    g = MadeUp(own, can='IMAP4rev1', word='pä"ss\\ {3} x'); w = account(g.port, word=g.word); g.add('INBOX', mail('by login')); look(); ok(subjects(w, 'INBOX') == ['by login'] and g.passwords == [g.word], 'a server that only knows the old way to sign in', (state(w), g.passwords))

    # Only the mail of the last days, how far the first look is, and a password that is tried before it is kept.
    day = lambda n: (datetime.now(timezone.utc) - timedelta(days=n)).strftime('%d-%b-%Y %H:%M:%S +0000'); shop = MadeUp(own); shop.create('Old'); [shop.add('INBOX', mail(f'day {n}'), when=day(n)) for n in (1, 10, 29, 31, 400)]; [shop.add('Old', mail(f'old {n}'), when=day(n)) for n in (5, 90)]; shop.add('INBOX', mail('thrown away'), '\\Deleted', when=day(2)); tried = lambda **more: a.go('/api/accounts', 'POST', {'address': 'days@kiln.example', 'host': HOST, 'port': shop.port, 'login': 'ada@kiln.example', 'password': 'first word', 'days': 30, 'try': True, **more}); many = boss('select count(*) from accounts')
    ok(tried(password='other').j == {'error': 'refused_password'} and shop.passwords == ['other'] and tried(port=1).j == {'error': 'refused_server'} and boss('select count(*) from accounts') == many, 'a wrong password or server is heard of at once, and nothing is kept'); odd = MadeUp(own, who='stranger'); ok(tried(port=odd.port).j == {'error': 'refused_certificate'} and not odd.passwords and not odd.said, 'a stranger never gets the password'); odd.end()
    young = tried().j['id']; x = state(young); ok(x['total'] is None and x['here'] == 0 and x['fetched'] is None, 'nothing is counted yet', x); look(); x = state(young); ok(subjects(young, 'INBOX') == ['day 1', 'day 10', 'day 29'] and subjects(young, 'Old') == ['old 5'] and x['total'] == 4 and x['here'] is None and x['fetched'], 'only what is young enough arrives, and that is what was counted', (subjects(young, 'INBOX'), subjects(young, 'Old'), x))
    shop.add('INBOX', mail('late, but old'), when=day(200)); shop.add('INBOX', mail('new'), when=day(0)); look(); ok(subjects(young, 'INBOX') == ['day 1', 'day 10', 'day 29', 'new'], 'later looks leave the old ones out, too', subjects(young, 'INBOX')); shop.renumber('INBOX'); look(); ok(subjects(young, 'INBOX') == ['day 1', 'day 10', 'day 29', 'new'], 'also after new numbers'); boss(f"update accounts set since = since - interval '2 days' where id = {young}"); [shop.add('INBOX', mail('one more'), when=day(0))]; look(); ok('day 31' in subjects(young, 'INBOX') and 'day 400' not in subjects(young, 'INBOX'), 'an earlier day gets more', subjects(young, 'INBOX'))
    ok(all(allowed.fullmatch(x) for x in shop.said), 'and only questions were asked that change nothing', [x for x in shop.said if not allowed.fullmatch(x)][:5]); boss(f'delete from accounts where id = {young}'); shop.end()

    # Codes, and who may offer one.
    good = 'Authentication-Results: mx.kiln.example; dkim=pass header.d=bank.example; spf=pass; dmarc=pass header.from=bank.example\n'; code = dict(text='Your verification code is 482913. It expires in 10 minutes.', name='Bank', address='no-reply@bank.example'); stamp = datetime.now(timezone.utc).strftime('%d-%b-%Y %H:%M:%S +0000')
    f.add('INBOX', mail('Your code', head=good, **code), when=stamp); f.add('INBOX', mail('Forged code', head=good.replace('mx.kiln', 'mx.evil'), **code), when=stamp); f.add('INBOX', mail('Old code', head=good, **code), when='20-Dec-2026 10:00:00 +0000'); look(); l = {x['card']['subject']: x for x in listed(j, 'INBOX') if x['card'] and x['card'].get('subject')}
    ok(l['Your code']['code'] == '482913' and l['Your code']['card']['trust'] == 'proven', 'a code of a proven sender', l['Your code']); ok(l['Forged code']['code'] is None and l['Forged code']['card']['trust'] != 'proven' and l['Forged code']['card']['code_held'], 'none of somebody who only says so', l['Forged code']); ok(l['Old code']['code'] is None and l['Old code']['card']['trust'] == 'proven', 'none that is over', l['Old code'])
    boss("update messages set code_until = now() - interval '1 second' where code is not null"); ok(next(x for x in listed(j, 'INBOX') if x['id'] == l['Your code']['id'])['code'] is None, 'a code is not shown any more when it is over'); boss('select forget_codes()'); ok(boss('select count(*) from messages where code is not null or code_until is not null') == '0', 'and is forgotten')

    # The program that reads messages is away.
    reader[0].terminate(); reader[0].wait(); f.add('INBOX', mail('nobody reads')); look(); n = boss(f"select count(*) from messages where account = {j} and trouble = 'unavailable' and card is null"); ok(n == '1' and state(j)['trouble'] is None, 'without the reading program, the message is kept', n); start_reader(reader_port); look(); ok('nobody reads' in [x['card'].get('subject') for x in listed(j, 'INBOX') if x['card']], 'and it is read later')

    # A mailbox that is already full, with a few large messages in it. It must not take more memory than the largest ones need.
    f.create('full'); [f.add('full', mail(f'full {n}', 'word ' * R.randrange(400))) for n in range(3000)]; [f.add('full', mail(f'full large {n}', ('z' * 76 + '\n') * 260000)) for n in range(6)]; boss('update accounts set next_at = now(), holder = null, held_until = null')
    start = time.monotonic(); s = subprocess.Popen([program, 'fetch', S, 'once'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT); logs.append(s.stdout.read().decode()); _, _, used = os.wait4(s.pid, 0); took = time.monotonic() - start; s.returncode = 0; full = f"3,006 messages took {took:.0f} seconds and at most {used.ru_maxrss // 1024} MB of memory"; ok(folders(j)['full']['messages'] == 3006 and used.ru_maxrss < 400_000, full, logs[-1])

    # Servers that nobody should talk to, and servers that lie.
    c = MadeUp(own, who='stranger'); k = account(c.port); inside = MadeUp(own); before = inside.calls; q = account(inside.port); look(); ok(state(k)['trouble'] == 'certificate' and not c.passwords and not c.said, 'a server that can not prove who it is never gets the password', (state(k), c.said)); calls = inside.calls; look(settings('outside', inside=None)); ok(state(q)['trouble'] == 'inside' and inside.calls == calls, 'the network of the server itself is not called, unless the one who runs it wants that', (state(q), inside.calls - calls)); look(); ok(state(q)['trouble'] is None and calls == before + 1, 'and with that wish it is')
    for x in (i, j, k, q, w): boss(f"delete from accounts where id = {x}")
    lines = lambda n: lambda s, tag: s.sendall(b'* OK more\r\n' * n)
    def forever(s, tag):
        while True: s.sendall(b'* 1 FETCH (UID 1 FLAGS ())\r\n' * 1000)
    LIST = b'* LIST () "/" INBOX\r\nTAG OK\r\n'; BOX = b'* 1 EXISTS\r\n* OK [UIDVALIDITY 5] x\r\n* OK [UIDNEXT 2] x\r\nTAG OK\r\n'
    lies = {'nothing but noise': {'hello': bytes(R.randrange(256) for _ in range(5000)) + b'\r\n'}, 'a goodbye': {'hello': b'* BYE no\r\n'}, 'the way of the web': {'hello': b'HTTP/1.1 400 Bad\r\n\r\n'}, 'a line without an end': {'hello': b'* OK ' + b'x' * 2000000}, 'another name for a question': {'CAPABILITY': b'm99 OK\r\n'}, 'an endless list of brackets': {'LIST': b'* LIST ' + b'(' * 500000 + b'\r\n'}, 'brackets that never opened': {'LIST': b'* LIST )))\r\n'}, 'a size beyond everything': {'LIST': b'* LIST () "/" {99999999999999999999}\r\n'}, 'a very large size': {'LIST': b'* LIST () "/" {900000000000}\r\n'}, 'a negative size': {'LIST': b'* LIST () "/" {-1}\r\n'}, 'no folders at all': {'LIST': b'TAG OK\r\n'}, 'no inbox': {'LIST': b'* LIST () "/" Sent\r\nTAG OK\r\n'},
        'more folders than anybody has': {'LIST': b''.join(b'* LIST () "/" f%d\r\n' % n for n in range(6000)) + LIST}, 'no number for the folder': {'LIST': LIST, 'EXAMINE': b'* 1 EXISTS\r\nTAG OK\r\n'}, 'numbers that are none': {'LIST': LIST, 'EXAMINE': BOX.replace(b'5]', b'-5]')}, 'more marks than there are messages': {'LIST': LIST, 'EXAMINE': BOX, 'UID': forever}}
    boxes = {}
    for what, answers in lies.items(): s = Rude(own, answers); boxes[what] = (s, account(s.port)); look(timeout=280); st = state(boxes[what][1]); ok(st['trouble'] in ('server', 'mail'), f'a server that sends {what}', st); s.end(); a.go(f'/api/accounts/{boxes[what][1]}', 'DELETE')
    # A name that carries a command.
    s = Rude(own, {'LIST': b'* LIST () "/" INBOX\r\n* LIST () "/" {27}\r\nx"\r\nm9 DELETE INBOX\r\nm10 "y\r\nTAG OK\r\n', 'EXAMINE': BOX, 'UID': b'* 1 FETCH (UID 1 FLAGS (\\Seen "a b" x) RFC822.SIZE 5 INTERNALDATE "99-Foo-0000 99:99:99 +9999" BODY[] {5}\r\nA: b\n)\r\n* 7 FETCH (UID 77 FLAGS () RFC822.SIZE 5 BODY[] {5}\r\nC: d\n)\r\nTAG OK\r\n'}); k = account(s.port); look(); ok(not any(b'DELETE' in x for x in s.said) and state(k)['trouble'] is None and list(folders(k)) == ['INBOX'], 'a folder name can not turn into a command', (s.said, state(k))); ok(boss(f'select count(*) from messages where account = {k}') == '2', 'a time that is none keeps no message away', boss(f'select count(*) from messages where account = {k}'))
    s.end(); a.go(f'/api/accounts/{k}', 'DELETE'); ok(boss(f'select (select count(*) from folders where account = {k}) + (select count(*) from messages where account = {k})') == '0' and boss('select count(*) from places') == '0', 'with an account, all its mail goes', boss('select count(*) from places'))

    # All the time, for two people, with news that arrive while it waits.
    d.set_word('first word'); time.sleep(1.1); i = account(d.port); g = MadeUp(own); g.add('INBOX', mail('of Bob')); k = account(g.port, b); every = settings('all', every=3)
    s = subprocess.Popen([program, 'fetch', every], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); said = []; threading.Thread(target=lambda: said.extend(s.stdout), daemon=True).start(); ok(until(lambda: state(i)['fetched'] and state(k, b)['fetched'], 60), 'both people get their mail', (state(i), state(k, b), said)); s.terminate(); s.wait(20)
    s = subprocess.Popen([program, 'fetch', settings('slow', every=600)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); threading.Thread(target=lambda: said.extend(s.stdout), daemon=True).start(); boss('update accounts set next_at = now(), fetched = null'); ok(until(lambda: state(i)['fetched'], 60), 'it starts again after an end in the middle', (state(i), said)); time.sleep(3); times = []
    for n in range(8): d.add('INBOX', mail(f'news {n}')); start = time.monotonic(); got = until(lambda: f'news {n}' in subjects(i, 'INBOX'), 30); times.append(time.monotonic() - start); ok(got, f'news {n} arrives while it waits', said)
    print(full); print(f'the line broke {breaks} times, and news arrived after {min(times):.1f} to {max(times):.1f} seconds'); ok(sorted(times)[4] < 5, 'and soon', times)
    ok(b.go('/api/accounts').j[0]['id'] == k and [x['card']['subject'] for x in listed(k, 'INBOX', b)] == ['of Bob'], 'Bob has his own')
    r = run(program, 'block', S, boss("select id from people where identity = 'id-of-bob'")); boss('update accounts set next_at = now(), holder = null, held_until = null where person = 2'); calls = g.calls; time.sleep(4); ok(g.calls == calls, 'nothing is fetched for somebody who is blocked'); run(program, 'allow', S, '2'); s.terminate(); s.wait(20); logs += said; b = sign_in('bob')

    # Nobody sees anything of somebody else: through the service, and then with the user of the service itself.
    mine = listed(i, 'INBOX')[0]['id']; ok(original(mine)[0] == 200 and original(mine, b)[0] == 404 and Browser(m.port).go(f'/api/blob/all/{mine}').status == 401, "Bob finds nothing of Ada's mail"); mine = mine[1:]
    def app(q, person=None): r = subprocess.run([pg.bins/'psql', '-h', '127.0.0.1', '-p', str(pg.port), '-U', 'mail_app', '-d', 'mail', '-qAtX', '-v', 'ON_ERROR_STOP=1', '-c', q], capture_output=True, text=True, env={**os.environ, 'PGPASSWORD': 'app-word', **({'PGOPTIONS': f'-c mail.person={person}'} if person is not None else {})}); return r.stdout.strip() if r.returncode == 0 else 'error: ' + r.stderr
    three = ('folders', 'messages', 'places', 'links', 'removed'); ok(all(app(f'select count(*) from {x}') == '0' for x in three), 'a question that names nobody finds no mail'); ok(all(app(f'select count(*) from {x}', 2) == boss(f'select count(*) from {x} where person = 2') and (x == 'removed' or boss(f'select count(*) from {x} where person = 2') != '0') and app(f'select count(*) from {x} where person = 1', 2) == '0' for x in three), 'one that forgets to ask whose it is finds only his own')
    for what, q in (('put a message into her account', f"insert into messages (person, account, mark, at, size, whole, raw) values (2, {i}, 'x', now(), 1, true, '')"), ('put one under her name', f"insert into messages (person, account, mark, at, size, whole, raw) values (1, {i}, 'x', now(), 1, true, '')"), ('put her message into his folder', f"insert into places (person, folder, uid, message, flags) select 2, id, 999, {mine}, 0 from folders limit 1"), ('make a folder in her account', f"insert into folders (person, account, role, validity) values (2, {i}, '', 1)"), ('change what somebody wrote', "update messages set raw = ''"), ('give a message to somebody else', 'update messages set person = 1'), ('change whose folder it is', 'update folders set person = 1')): got = app(q, 2); ok(got.startswith('error: ') and any(x in got for x in ('denied', 'policy', 'foreign key')), f'for Bob, the user of the service can not {what}', got)
    ok(app(f'delete from messages where id = {mine} returning id', 2) == '' and app(f'update messages set gone = now() where id = {mine} returning id', 2) == '' and boss(f'select gone is null from messages where id = {mine}') == 't', 'nor remove her mail')
    boss('begin; create temp table x as select id, raw from messages where person = 1 order by id limit 2; update messages m set raw = (select raw from x where x.id <> m.id) where id in (select id from x); commit'); y = boss('select id from messages where person = 1 order by id limit 1'); ok(original(f'm{y}')[0] == 500, 'messages that were swapped in the database do not open', original(y)[0])
    whole = ''.join(boss(f'select t::text from {x} t') for x in ('people', 'accounts', *three)); words = ['news', 'of Bob', 'pottery', 'Maya', 'INBOX', 'Entw', 'Holiday', 'first word', 'Sent']; ok(not [x for x in words if x in whole or x.encode().hex() in whole], 'the database shows neither names, senders, subjects nor text', [x for x in words if x in whole or x.encode().hex() in whole])
    m.end(); logs += m.said; log = ''.join(logs); leaks = [x for x in ('kiln', 'pottery', 'Maya', 'news', 'INBOX', 'Entw', 'word', 'ada', 'Bob', '482913', 'id-of', 'only a parent') if x in log.replace('password', '')]; ok(not leaks and 'trouble: account ' in log, 'the log names accounts by number, and nothing else', (leaks, [x for x in log.split('\n') if any(y in x for y in leaks)][:5]))
    d.end(); p.down(); pg.stop(); reader[0].terminate()
print(f'{net.done} checks, {net.bad} failed, seed {SEED}'); sys.exit(net.bad > 0)
