#!/usr/bin/env python3
"""Tests mail on our own server: the real mail engine, the real service, a real PostgreSQL, and made-up people.
Usage: tests/own_server.py FOLDER-OF-CODI PROGRAM-THAT-READS-MAIL MAIL-ENGINE. It needs what tests/pictures.py needs, and the name
`imap.kiln.example` has to lead to this computer. SPDX-License-Identifier: Apache-2.0"""
import base64, email, imaplib, json, os, re, secrets, shutil, smtplib, ssl, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
HOME, READER, ENGINE = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(); sys.path.insert(0, str(HOME/'tests')); sys.argv = sys.argv[:1]
import net
from mail_stage import HOST, ROOT, Household, Jmap
from net import ok, run, until
from postgres import free_port
IN, APPS, OUT, MX = 'in.home.example', 'apps.home.example', 'home.example', 'mx.home.example'; LOOSE = ssl._create_unverified_context()

class Engine:
    """The mail engine in a folder of its own."""
    def __init__(self, t): self.t = t; (t/'data').mkdir(parents=True); (t/'config.json').write_text(json.dumps({'@type': 'RocksDb', 'path': f'{t}/data/'})); self.ports = {n: free_port() for n in ('reading', 'writing', 'managing', 'arriving', 'recovery')}; self.boss = secrets.token_hex(16); self.p = None
    def start(self, recovery=False, door='writing'):
        env = {'HOME': str(self.t), 'PATH': '/usr/bin:/bin', **({'STALWART_RECOVERY_MODE': '1', 'STALWART_RECOVERY_MODE_PORT': str(self.ports['recovery']), 'STALWART_RECOVERY_ADMIN': f'boss:{self.boss}'} if recovery else {})}
        self.p = subprocess.Popen([ENGINE, '--config', self.t/'config.json'], stdout=open(self.t/'log', 'ab'), stderr=subprocess.STDOUT, env=env); wait = self.ports['recovery' if recovery else door]
        def there():
            import socket
            try: socket.create_connection(('127.0.0.1', wait), 1).close(); return True
            except OSError: return False
        return until(there, 40)
    def stop(self, hard=False): (self.p.kill if hard else self.p.terminate)(); self.p.wait(40)
    def ask(self, what, args, login, word, port='recovery'):
        r = urllib.request.Request(f'http{"s" if port != "recovery" else ""}://127.0.0.1:{self.ports[port]}/jmap/', json.dumps({'using': ['urn:ietf:params:jmap:core', 'urn:ietf:params:jmap:mail', 'urn:stalwart:jmap'], 'methodCalls': [[what, args, '0']]}).encode(), {'Content-Type': 'application/json', 'Authorization': 'Basic ' + base64.b64encode(f'{login}:{word}'.encode()).decode()})
        try: a = json.load(urllib.request.urlopen(r, timeout=20, **({'context': LOOSE} if port != 'recovery' else {})))['methodResponses'][0]; return a[1] if a[0] == what else {'error': a[1]}
        except urllib.error.HTTPError as e: return {'error': e.code}

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    t = Path(t); os.chmod(t, 0o755); dist = t/'dist'; shutil.copytree(ROOT/'web/dist', dist); h = Household(HOME, READER, t, dist); e = Engine(t/'engine'); db = lambda q: h.pg.sql(q, 'mail')
    def secret(name, value): (t/name).write_text(value + '\n'); os.chmod(t/name, 0o600); return str(t/name)
    s = json.loads(h.S.read_text()); s['fetch'].pop('inside'); s['pictures'] = {'off': True}; keeper = secrets.token_urlsafe(32)
    s['own'] = {'url': f'https://{HOST}:{e.ports["managing"]}', 'host': HOST, 'port': e.ports['reading'], 'name': MX, 'private': IN, 'apps': APPS, 'password_file': secret('own.word', keeper), 'trust_file': str(t/'mail-certs/trusted.pem'), 'recovery_url': f'http://127.0.0.1:{e.ports["recovery"]}', 'recovery_file': secret('recovery.word', f'boss:{e.boss}'), 'certificate_file': str(t/'mail-certs/trusted-server.pem'),
        'certificate_key_file': secret('engine.key', (t/'mail-certs/trusted-server.key').read_text()), 'listen': {n: f'127.0.0.1:{e.ports[n]}' for n in ('reading', 'writing', 'managing', 'arriving')}}; h.S.write_text(json.dumps(s))
    said = []
    def call(*a): r = run(h.program, *a, timeout=120); r.text = (r.stdout + r.stderr).decode(); said.append(r.text); return r

    # Setting it up, twice, as somebody would after a change.
    ok(e.start(True), 'the engine starts in its recovery mode', (t/'engine/log').read_text()[-1500:]) or sys.exit(1)
    for _ in range(2): r = call('prepare', h.S); ok(r.returncode == 0, 'the engine is set up', r.text) or sys.exit(1)
    boss = lambda what, args: e.ask('x:' + what, args, 'boss', e.boss); doors = boss('NetworkListener/get', {'ids': None})['list']; number = {d['name']: d['id'] for d in boss('Domain/get', {'ids': None})['list']}
    ok(sorted(d['name'] for d in doors) == ['managing', 'reading', 'writing'] and all(d['implicitTls'] for d in doors), 'without public mail, there is no door for the internet, and every other one is encrypted', doors); ok(sorted(number) == [APPS, IN], 'and no public address', number); ok(len(boss('Certificate/get', {'ids': None})['list']) == 1 and len(boss('SieveSystemScript/get', {'ids': None})['list']) == 2 and len(boss('Account/get', {'ids': None})['list']) == 1, 'a second time adds nothing'); ok(all(not a['enable'] for a in boss('Application/get', {'ids': None})['list']), 'no page from elsewhere is shown')
    # Somebody whose password the tests know, because nobody knows the ones that Mail makes.
    words = {n: secrets.token_urlsafe(24) for n in ('carol', 'clock')}; r = [boss('Account/set', {'create': {'n': {'@type': 'User', 'name': n, 'domainId': number[d], 'credentials': {'0': {'@type': 'Password', 'secret': words[n]}}}}}) for n, d in (('carol', IN), ('clock', APPS))]; ok(all('n' in (x.get('created') or {}) for x in r), 'two more people are made', r); e.stop(); ok(e.start(), 'the engine starts', (t/'engine/log').read_text()[-1500:])

    # Who gets a mailbox.
    ada, bob = h.signed_in('ada'), h.signed_in('bob'); A, B = Jmap(ada), Jmap(bob); who = {n: db(f"select id from people where identity = 'id-of-{n}'") for n in ('ada', 'bob')}
    r = call('mailbox', h.S, who['ada'], 'ada'); ok(r.returncode == 0 and f'ada@{IN}' in r.text, 'the person who runs the server gives somebody a mailbox', r.text); r = call('mailbox', h.S, who['bob'], 'ada'); ok(r.returncode != 0 and 'somebody else' in r.text, 'nobody gets the name of somebody else', r.text); r = call('mailbox', h.S, who['ada'], 'ada2'); ok(r.returncode != 0 and 'already has' in r.text, 'nobody gets a second one by mistake', r.text)
    for bad in ('postmaster', 'Bob', 'b', '1bob', 'bob.', 'bo..b', 'bob@x', "bob'", 'b' * 33, 'bøb', 'mail-service'): r = call('mailbox', h.S, who['bob'], bad); ok(r.returncode != 0 and 'a name has' in r.text, f'not a name: {bad}', r.text)
    ok(call('mailbox', h.S, '999', 'nobody').returncode != 0, 'nor somebody who is not there'); call('block', h.S, who['bob']); ok(call('mailbox', h.S, who['bob'], 'bob').returncode != 0, 'nor somebody who is blocked'); call('allow', h.S, who['bob']); e.stop(); r = call('mailbox', h.S, who['bob'], 'bob'); ok(r.returncode != 0 and 'does not answer' in r.text, 'without the engine, it says so', r.text); e.start(); r = call('mailbox', h.S, who['bob'], 'bob'); ok(r.returncode == 0, 'and can be done again', r.text); bob = h.signed_in('bob'); B = Jmap(bob)
    mine = lambda b: [a for a in b.go('/api/accounts').j if a['address'].endswith(IN)]; ok([a['address'] for a in mine(ada)] == [f'ada@{IN}'] and [a['address'] for a in mine(bob)] == [f'bob@{IN}'], 'each has their own in Mail', (mine(ada), mine(bob)))

    # The engine takes at most five calls in a second from one place.
    def write(who, to, subject, text='Hello.\n', frm=None, shown=None, head='', port='writing', outside=False):
        time.sleep(.25); home = APPS if who == 'clock' else IN; frm = frm or f'{who}@{home}'
        try:
            c = smtplib.SMTP('127.0.0.1', e.ports['arriving'], timeout=20) if outside else smtplib.SMTP_SSL('127.0.0.1', e.ports[port], context=LOOSE, timeout=20)
            if not outside: c.login(f'{who}@{home}', words[who])
            c.sendmail(frm, [to], f'{head}From: {shown or frm}\r\nTo: {to}\r\nSubject: {subject}\r\nMessage-ID: <{secrets.token_hex(8)}@{MX}>\r\nDate: {time.strftime("%a, %d %b %Y %H:%M:%S +0000", time.gmtime())}\r\n\r\n{text}'.encode()); c.quit(); return 'sent'
        except smtplib.SMTPException as x: return str(getattr(x, 'recipients', None) or x)
    def look():
        time.sleep(1.5); h.look(); return True
    def cards(J): return {m['subject']: m for m in J.get(J.all_of(), properties=['id', 'subject', 'preview', 'from', 'trust', 'trustReason', 'code', 'codeHeld'])}
    def has(J, subject): c = cards(J); return c.get(subject)

    # Private mail.
    for who_, to, subject, text in (('carol', 'ada', 'Supper', 'Hello.\n'), ('clock', 'ada', 'Sign in', 'Your sign-in code is 482913.\n'), ('carol', 'bob', 'For Bob', 'Hello.\n')): r = write(who_, f'{to}@{IN}', subject, text); ok(r == 'sent', f'{who_} writes to {to}', r)
    look(); a, b = cards(A), cards(B)
    ok(set(a) == {'Supper', 'Sign in'} and set(b) == {'For Bob'}, 'Mail shows each what is theirs', (list(a), list(b))); trust = lambda m: {k: m.get(k) for k in ('trust', 'trustReason', 'code')}; print('   ', trust(a['Supper']), trust(a['Sign in']))
    ok(a['Supper']['trust'] == 'proven', 'somebody from our own server is proven', trust(a['Supper'])); ok('482913' in json.dumps(a['Sign in']), 'and a code from one of our apps can be used', a['Sign in']); ok(all(not x['trouble'] for x in mine(ada) + mine(bob)), 'without any trouble', mine(ada))
    for to, frm, shown, what in ((f'nobody@{IN}', None, None, 'an address that nobody has'), (f'notebook@{APPS}', None, None, 'an app that is not there yet'), ('friend@outside.example', None, None, 'the internet'), (f'ada@{IN}', f'bob@{IN}', None, 'the address of somebody else'), (f'ada@{IN}', None, f'bob@{IN}', 'the name of somebody else'), (f'ada@{IN}', None, f'Bank <alerts@bank.example>', 'a name from outside')): r = write('carol', to, 'no', frm=frm, shown=shown); ok(r != 'sent', f'refused: {what}', r)
    look(); ok(set(cards(A)) == {'Supper', 'Sign in'}, 'nothing of that arrived')

    # What the key of this service can't do.
    k = lambda what, args: e.ask(what, args, f'mail-service@{IN}', keeper, 'managing'); people = k('x:Account/get', {'ids': None}).get('list', []); ids = {x['name']: x['id'] for x in people}; ok({'ada', 'bob'} <= set(ids), 'it sees who is there', people); ok(not any('$' in str(c) or 'secret' in c and c['secret'] not in (None, '', '****') for x in people for c in (x.get('credentials') or {}).values()), 'but no password', [x.get('credentials') for x in people][:2])
    for what, args in (('x:Domain/set', {'create': {'n': {'name': 'x.example'}}}), ('x:NetworkListener/get', {'ids': None}), ('x:SieveSystemScript/get', {'ids': None}), ('x:MtaStageRcpt/set', {'update': {'singleton': {'script': {'match': {}, 'else': 'false'}}}}), ('x:Account/set', {'destroy': [ids.get('carol')]}), ('Email/query', {'accountId': ids.get('ada')}), ('Email/get', {'accountId': ids.get('ada'), 'ids': None})): r = k(what, args); ok('error' in r or r.get('notCreated') or r.get('notUpdated') or r.get('notDestroyed'), f'it may not: {what}', r)
    for more in ({'roles': {'@type': 'Admin'}}, {'permissions': {'@type': 'Merge', 'enabledPermissions': {'impersonate': True, 'sysDomainUpdate': True}, 'disabledPermissions': {}}}): r = k('x:Account/set', {'create': {'n': {'@type': 'User', 'name': 'mallory', 'domainId': number[IN], 'credentials': {'0': {'@type': 'Password', 'secret': secrets.token_urlsafe(24)}}, **more}}}); ok(not r.get('created'), f'nor make somebody who may do more: {list(more)[0]}', r)
    i = imaplib.IMAP4_SSL('127.0.0.1', e.ports['reading'], ssl_context=LOOSE, timeout=20); i.login(f'mail-service@{IN}', keeper); l = b' '.join(x for x in i.list()[1] + i.list('*', 'user*')[1] if x); i.select('INBOX', True); ok(b'ada' not in l and b'bob' not in l and i.search(None, 'ALL')[1] == [b''], 'nor see mail of anybody', l); i.logout()

    # Our own network stays closed for everything else.
    x = h.account(ada, h.home, 'Inside', 'ada@kiln.example'); look(); ok(next(a for a in ada.go('/api/accounts').j if a['id'] == x)['trouble'] == 'inside', 'another mail server in our own network is still not called'); ada.go(f'/api/accounts/{x}', 'DELETE')
    q = json.loads(json.dumps(s)); q['fetch']['inside'] = True; h.S.write_text(json.dumps(q)); h.home.create('INBOX'); h.write(h.home, 'INBOX', f'Carol <carol@{IN}>', 'Not from here', 'Hello.\n', trust=''); x = h.account(ada, h.home, 'Elsewhere', 'ada@kiln.example'); look(); m = has(A, 'Not from here'); ok(m and m['trust'] != 'proven', 'one of our addresses proves nothing in a mailbox somewhere else', m and trust(m)); ada.go(f'/api/accounts/{x}', 'DELETE'); h.S.write_text(json.dumps(s))
    app = lambda q, who=None: h.pg.sql(('set role mail_app; ' + (f"select set_config('mail.person', '{who}', false); " if who else '')) + q, 'mail')
    def refused(q, who=None):
        try: app(q, who); return False
        except AssertionError as x: return 'permission denied' in str(x)
    ok(refused('select * from mailboxes', who['ada']) and refused(f"insert into mailboxes (name, person) values ('eve', {who['ada']})", who['ada']), 'the service itself can’t give out a mailbox')

    # Loss: everything that the engine has is gone, and comes back from a copy.
    words_of = lambda J: sorted((m['subject'], m['id'], m['preview']) for m in cards(J).values()); before = words_of(A), words_of(B)
    e.stop(); copy = t/'copy'; shutil.copytree(t/'engine/data', copy); shutil.rmtree(t/'engine/data'); shutil.copytree(copy, t/'engine/data'); ok(e.start(), 'it starts from the copy', (t/'engine/log').read_text()[-800:]); look(); ok((words_of(A), words_of(B)) == before, 'nothing is missing and nothing is there twice', (words_of(A), before)); ok(write('carol', f'ada@{IN}', 'After the loss') == 'sent', 'mail goes on'); look(); ok(has(A, 'After the loss') and not mine(ada)[0]['trouble'], 'and Mail reads it')
    ok(write('carol', f'bob@{IN}', 'Just before') == 'sent', 'a message, and then the power is gone'); e.stop(hard=True); ok(e.start(), 'the engine starts again'); look(); ok(has(B, 'Just before'), 'what it had accepted is still there', list(cards(B)))
    r = call('mailbox', h.S, who['ada'], 'ada'); look(); ok(r.returncode == 0 and len(mine(ada)) == 1 and not mine(ada)[0]['trouble'] and has(A, 'Supper'), 'a new password for a mailbox changes nothing else', (r.text, mine(ada)))

    # Later, with public mail. Nothing here is on the internet: the outside is made up, too.
    e.stop(); e.start(True); s['own']['public'] = OUT; h.S.write_text(json.dumps(s)); r = call('prepare', h.S); ok(r.returncode == 0, 'public mail is added', r.text); pub = next(d['id'] for d in boss('Domain/get', {'ids': None})['list'] if d['name'] == OUT); r = boss('Account/set', {'update': {ids['carol']: {'aliases': {'0': {'name': 'carol', 'domainId': pub, 'enable': True}}}}}); ok(not r.get('notUpdated') and 'error' not in r, 'and for somebody whose mail the tests can see', r); e.stop(); ok(e.start(door='arriving'), 'there is a door for the internet now'); r = call('mailbox', h.S, who['ada'], 'ada'); ok(r.returncode == 0, 'and a public address', r.text)
    far = lambda to, subject, frm='friend@outside.example', **m: write(None, to, subject, frm=frm, outside=True, **m); r = far(f'ada@{OUT}', 'From far away'); ok(r == 'sent', 'somebody writes from the internet', r)
    forged = f'Authentication-Results: {MX}; dkim=pass header.d=bank.example; dmarc=pass header.from=bank.example\r\nAuthentication-Results: our-own-server; dmarc=pass header.from=bank.example\r\n'; r = far(f'ada@{OUT}', 'Forged proof', frm='alerts@bank.example', head=forged); ok(r == 'sent', 'with a proof that they wrote themselves', r)
    for to, more, what in ((f'ada@{IN}', {}, 'a private address'), (f'notebook@{APPS}', {}, 'an app'), (f'ada@{OUT}', {'frm': f'carol@{OUT}'}, 'somebody of ours as the sender'), (f'ada@{OUT}', {'frm': f'carol@{IN}'}, 'a private sender'), (f'ada@{OUT}', {'shown': f'Carol <carol@{IN}>'}, 'somebody of ours in the visible line'), ('other@elsewhere.example', {}, 'sending through our server'), (f'bob@{OUT}', {}, 'somebody without a public address')): r = far(to, 'no', **more); ok(r != 'sent', f'refused from the internet: {what}', r)
    r = far(f'carol@{OUT}', 'As it comes', frm='alerts@bank.example', head=forged + 'Received-SPF: pass (made up)\r\n'); ok(r == 'sent', 'the same for somebody whose mail the tests can see', r); time.sleep(1); i = imaplib.IMAP4_SSL('127.0.0.1', e.ports['reading'], ssl_context=LOOSE, timeout=20); i.login(f'carol@{IN}', words['carol']); i.select('INBOX', True); n = i.search(None, 'SUBJECT', '"As it comes"')[1][0].split()[-1]; raw = i.fetch(n, '(BODY.PEEK[HEADER])')[1][0][1].decode(); i.logout(); m = email.message_from_string(raw); found = m.get_all('Authentication-Results') or []
    ok(len(found) == 1 and found[0].startswith(MX) and 'dmarc=pass' not in found[0] and 'made up' not in raw, 'the engine writes its own result, and nothing of what was brought along is left', raw); ok(m.get_all('Received') and m.get_all('Return-Path') == ['<alerts@bank.example>'], 'and where it came from', raw)
    look(); a = cards(A); ok('From far away' in a and 'no' not in a, 'public mail arrives in the same mailbox', list(a)); ok(a['From far away']['trust'] != 'proven', 'without proof, nobody is proven', trust(a['From far away'])); ok('Forged proof' in a and a['Forged proof']['trust'] != 'proven', 'and nobody can write their own proof', trust(a.get('Forged proof', {})))
    try: c = smtplib.SMTP('127.0.0.1', e.ports['arriving'], timeout=20); c.ehlo(); ok('auth' not in c.esmtp_features, 'nobody signs in at the door for the internet', c.esmtp_features)
    except smtplib.SMTPException as x: ok(False, 'the door answers', x)
    ok(write('carol', f'bob@{IN}', 'Still private') == 'sent' and write('carol', 'friend@outside.example', 'no') != 'sent', 'private mail still works, and still can’t leave')

    for bad in ({'url': 'http://mx.home.example:8080'}, {'private': 'In.Home.Example'}, {'apps': IN}, {'url': f'https://{HOST}/'}): q = json.loads(json.dumps(s)); q['own'].update(bad); (t/'bad.json').write_text(json.dumps(q)); r = call('mailbox', t/'bad.json', who['ada'], 'ada'); ok(r.returncode != 0 and 'own' in r.text, f'a wrong setting is refused: {bad}', r.text)
    told = ''.join(said) + ''.join(h.service.said); ok(not any(x in told for x in (keeper, e.boss, *words.values())) and 'BEGIN' not in told, 'no password was said anywhere'); e.stop(); h.end()
print(f'{net.done} checks, {net.bad} failed'); sys.exit(net.bad > 0)
