#!/usr/bin/env python3
"""Tests the Mail service with a real PostgreSQL and with a made-up GoreeCloud Identity: who gets in, who does not, and that nobody
reaches anything of somebody else. Usage: tests/service.py FOLDER-OF-CODI [SEED]. All people are made up. It needs PostgreSQL's
programs, Go and OpenSSL. The sign-in service and the database helper come from Codi's own tests. SPDX-License-Identifier: Apache-2.0"""
import concurrent.futures, http.client, json, os, random, re, shutil, ssl, subprocess, sys, tempfile, time, urllib.parse
from pathlib import Path
HOME = Path(sys.argv[1]).resolve(); SEED = int(sys.argv[2]) if len(sys.argv) > 2 else random.randrange(1 << 32); R = random.Random(SEED); sys.path.insert(0, str(HOME/'tests')); sys.argv = sys.argv[:1]
import net, openid, postgres
from net import ok, run, until
from mail_service import NAME, Browser, Mail, build, database
import mail_service

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    t = Path(t); os.chmod(t, 0o755); certs = t/'certs'; certs.mkdir(); r = subprocess.run(['go', 'build', '-o', str(t/'peer'), '.'], cwd=HOME/'tests/net/peer', capture_output=True, text=True, env={**os.environ, 'GOFLAGS': '-mod=mod', 'GOTOOLCHAIN': 'local'}); ok(r.returncode == 0, 'the certificates are made', r.stderr); run(t/'peer', 'certs', certs)
    program = t/'mail-service'; build(HOME, program) or sys.exit(1)
    does = lambda *a: (lambda r: (r.returncode, (r.stdout + r.stderr).decode()))(run(program, *a))

    # Keys. They are only for the one who runs the server, and are never replaced.
    r, said = does('keys', t/'keys'); public = json.loads(said)['keys'][0]; ok(r == 0 and 'd' not in public and all((t/'keys'/n).stat().st_mode & 0o777 == 0o600 for n in ('main.key', 'identity.key')) and (t/'keys').stat().st_mode & 0o77 == 0, 'the keys are made, and nobody else can read them', said)
    before = (t/'keys/main.key').read_text(); r, said = does('keys', t/'keys'); ok(r != 0 and 'is there already' in said and (t/'keys/main.key').read_text() == before, 'keys are never replaced', said); ok(before.strip() not in said, 'and never shown')

    pg = database(t, certs); boss = lambda q: pg.sql(q, 'mail')
    def app(q, person=None):
        """What the user of the service could do if the program asked the wrong question."""
        r = subprocess.run([pg.bins/'psql', '-h', '127.0.0.1', '-p', str(pg.port), '-U', 'mail_app', '-d', 'mail', '-qAtX', '-v', 'ON_ERROR_STOP=1', '-c', q], capture_output=True, text=True, env={**os.environ, 'PGPASSWORD': 'app-word', **({'PGOPTIONS': f'-c mail.person={person}'} if person is not None else {})}); return r.stdout.strip() if r.returncode == 0 else 'error: ' + r.stderr
    p = openid.Provider(t, certs, (NAME, 'https://mail.example/signed-in'), public); base = mail_service.settings(t, pg, p.issuer, trust_file=str(certs/'root.pem'))
    def settings(name='s', **change):
        s = json.loads(json.dumps(base))
        for k, v in change.items(): a, _, b = k.partition('__'); (s[a].__setitem__(b, v) if b else s.__setitem__(a, v))
        (t/f'{name}.json').write_text(json.dumps(s)); return t/f'{name}.json'
    S = settings()

    # It does not start when something is not safe.
    r, said = does('serve', S); ok(r != 0 and 'mail-service upgrade' in said, 'not without its tables', said); ok(does('upgrade', S) == (0, '2 steps done\n') and does('upgrade', S) == (0, '0 steps done\n'), 'the tables are made once')
    for what, says, change in (('as the owner of the tables', 'owns nothing', dict(database__user='mail_owner', database__password_file=str(t/'owner.word'))), ('as somebody who may do everything', 'owns nothing', dict(database__user='boss', database__password_file=str(t/'boss.word'))), ('without encryption for others', 'certificate', dict(address='0.0.0.0')), ('without an address', '`home`', dict(home='')), ('with an address that is not encrypted', '`home`', dict(home='http://mail.example')), ('without a name at Identity', 'identity.name', dict(identity__name=''))):
        r, said = does('serve', settings('bad', **change)); ok(r != 0 and says in said and 'word' not in said.replace('password', ''), f'it does not start {what}', said)
    os.chmod(t/'keys/main.key', 0o604); r, said = does('serve', S); ok(r != 0 and 'everybody on this computer can read' in said, 'nor with a key that everybody can read', said); os.chmod(t/'keys/main.key', 0o600)
    boss('alter table accounts disable row level security'); r, said = does('serve', S); ok(r != 0 and 'not guarded' in said, 'nor when the database does not look', said); boss('alter table accounts enable row level security')

    m = Mail(program, S); ok(m.port > 0, 'it starts', m.said) or sys.exit(1); new = lambda: Browser(m.port)
    def person(who, name, roles=('mailUser',), claims=None): return {'sub': f'id-of-{who}', 'name': name, 'email': f'{who}@reed.example', 'email_verified': True, **(claims if claims is not None else {'roles': list(roles)})}
    def sign_in(who, b=None, to='/'):
        b = b or new(); p.who = who; r = b.go('/in?to=' + urllib.parse.quote(to)); return b, b.go(p.enter(r.to))
    ADA, BOB = person('ada', 'Ada'), person('bob', 'Bob')

    # Who gets in.
    ok(new().go('/health').text == 'ok\n' and all(new().go(x).status == 401 and new().go(x).j == {'error': 'signed_out'} for x in ('/api/me', '/api/accounts', '/api/sessions', '/api/nothing', '/api/')), 'nobody is signed in at first')
    a, r = sign_in(ADA, to='/inbox?x=1'); ok(r.status == 303 and r.to == '/inbox?x=1' and a.go('/api/me').j == {'name': 'Ada', 'email': 'ada@reed.example'}, 'Ada signs in', (r.status, r.text, m.said)); c = next(v for k, v in r.getheaders() if k == 'Set-Cookie' and 'Max-Age=0' not in v); ok(c.startswith('__Host-') and 'HttpOnly' in c and 'Secure' in c and 'SameSite=Lax' in c, 'the cookie is safe', c)
    r = a.go('/api/me'); ok(r.getheader('Cache-Control') == 'no-store' and r.getheader('X-Content-Type-Options') == 'nosniff' and "default-src 'none'" in r.getheader('Content-Security-Policy'), 'private answers are not kept', r.getheaders()); b, r = sign_in(BOB); ok(b.go('/api/me').j['name'] == 'Bob', 'Bob signs in'); ok(boss('select count(*) from people') == '2', 'two people')
    for what, claims in (('no role at all', {}), ('another role', {'roles': ['mailuser', 'mailUser2', 'admin', '']}), ('a role that is no list', {'roles': 'mailUser'}), ('roles that are no words', {'roles': [None, 1, ['mailUser'], {'mailUser': True}]}), ('roles that are a record', {'roles': {'mailUser': True}}), ('a role for everything', {'realm_access': {'roles': ['mailUser']}}), ('a role in another app', {'resource_access': {'goreecloud-drive': {'roles': ['mailUser']}}}), ('a claim with this name', {'mailUser': True})):
        x, r = sign_in(person('eve', 'Eve', claims=claims)); ok(r.status == 403 and 'no access' in r.text and x.go('/api/me').status == 401 and '__Host-session' not in str(r.getheaders()), f'nobody gets in with {what}', (r.status, r.text))
    ok(boss('select count(*) from people') == '2' and boss('select count(*) from sessions') == '2', 'and nothing is kept about them')
    for path in ('/signup', '/register', '/api/people', '/api/invites', '/api/users'): ok(new().go(path, 'POST', {'name': 'Eve'}).status in (401, 404) and a.go(path, 'POST', {'name': 'Eve'}).status == 404, f'no account can be made at {path}')
    x = new(); x.jar = {k: v[:-3] + 'AAA' for k, v in a.jar.items()}; ok(x.go('/api/me').status == 401, 'a cookie that was changed is worth nothing')

    # Other websites, and another name for this one.
    for h in ({'Origin': 'https://evil.example'}, {'Sec_Fetch_Site': 'cross-site'}, {'Origin': 'null'}): ok(a.go('/api/accounts', 'POST', {}, **h).status == 403 and a.go('/out', 'POST', '', **h).status == 403, f'other websites can do nothing here: {h}')
    ok(a.go('/api/me', Host='evil.example').status in (400, 403, 421), 'only its own name is answered', a.go('/api/me', Host='evil.example').status); ok(a.go('/api/me').status == 200, 'Ada is still here')

    # Accounts. The password goes in and never comes out.
    good = {'name': 'Work', 'address': 'ada@kiln.example', 'host': 'imap.kiln.example', 'password': 'Tr0ub4dor & "3" é'}; r = a.go('/api/accounts', 'POST', good); first = r.j; ok(r.status == 201 and first == {'id': first['id'], 'name': 'Work', 'address': 'ada@kiln.example', 'host': 'imap.kiln.example', 'port': 993, 'login': 'ada@kiln.example', 'trouble': None, 'fetched': None}, 'Ada adds an account', (r.status, r.text)); ok(a.go('/api/accounts').j == [first] and b.go('/api/accounts').j == [], 'it is there, and only for her')
    kept = bytes.fromhex(boss("select encode(secret, 'hex') from accounts")); ok(len(kept) == len(good['password'].encode()) + 29 and kept[0] == 1 and b'Tr0ub' not in kept, 'the password is locked', kept); dump = boss('select t::text from people t') + boss('select t::text from accounts t') + boss('select t::text from sessions t'); ok('Tr0ub' not in dump and all(v not in dump for v in a.jar.values()), 'neither passwords nor cookies are in the database')
    for field, value in (('address', ''), ('address', 'ada'), ('address', 'a@b@kiln.example'), ('address', 'a b@kiln.example'), ('address', 'ada@kiln.example\r\nBcc: x'), ('address', '<a@kiln.example>'), ('address', 7), ('host', ''), ('host', 'localhost'), ('host', '127.0.0.1'), ('host', '10.0.0.1'), ('host', '0x7f.1'), ('host', '[::1]'), ('host', 'imap.kiln.example:80'), ('host', 'imap.kiln.example/x'), ('host', 'a..b'), ('host', '-a.example'), ('host', 'kiln\0.example'), ('host', 'x' * 64 + '.example'), ('port', 0), ('port', 65536), ('port', -1), ('port', 'x'), ('login', 'a\r\nb'), ('login', 'x' * 400), ('name', 'x' * 201), ('name', 'a\nb'), ('password', ''), ('password', 'a\r\nb'), ('password', 'x' * 1001), ('password', None)): r = a.go('/api/accounts', 'POST', {**good, 'address': 'new@kiln.example', field: value}); ok(r.status == 422 and r.j == {'error': field}, f'a wrong {field}: {value!r}'[:70], (r.status, r.text))
    ok(a.go('/api/accounts', 'POST', good).j == {'error': 'already_there'}, 'no account twice'); ok(b.go('/api/accounts', 'POST', good).status == 201, 'but Bob may have the same one'); ok([a.go('/api/accounts', 'POST', x).status for x in ('{', '', '[]', '7')] == [400, 400, 422, 422], 'what is no account', [a.go('/api/accounts', 'POST', x).status for x in ('{', '', '[]', '7')])
    codes = [a.go('/api/accounts', 'POST', {**good, 'address': f'a{i}@kiln.example'}).status for i in range(20)]; ok(codes == [201] * 19 + [422], 'at most 20 accounts', codes); [a.go(f'/api/accounts/{x["id"]}', 'DELETE') for x in a.go('/api/accounts').j[1:]]; ok(a.go('/api/accounts').j == [first], 'and they can be removed')

    # Nobody reaches anything of somebody else: through the service, and then with the user of the service itself.
    his = b.go('/api/accounts').j[0]; ok(a.go(f'/api/accounts/{his["id"]}', 'DELETE').status == 404 and b.go('/api/accounts').j == [his], "Ada can't remove Bob's account"); hers, theirs = a.go('/api/sessions').j, b.go('/api/sessions').j; ok(len(hers) == len(theirs) == 1 and hers[0]['here'] and a.go(f'/api/sessions/{theirs[0]["id"]}', 'DELETE').status == 404 and b.go('/api/me').status == 200, "nor sign him out", (hers, theirs))
    for x in ('0', '-1', '99999999999999999999', 'x', '1 or 1=1', '%27', '1.0', ''): ok(a.go('/api/accounts/' + urllib.parse.quote(x), 'DELETE').status == 404, f'no account named {x!r}')
    ida, idb = boss("select id from people where identity = 'id-of-ada'"), boss("select id from people where identity = 'id-of-bob'")
    ok(all(app(f'select count(*) from {x}') == '0' for x in ('people', 'sessions', 'accounts')), 'a question that names nobody finds nothing', [app(f'select count(*) from {x}') for x in ('people', 'sessions', 'accounts')]); ok(all(app(f'select count(*) from {x}', ida) == '1' for x in ('people', 'sessions', 'accounts')) and app('select address from accounts', ida) == 'ada@kiln.example' and app(f'select count(*) from accounts where person = {idb}', ida) == '0', 'one that forgets to ask whose it is finds only her own')
    for what, q in (('change', f"update accounts set secret = null where id = {his['id']} returning id"), ('remove', f"delete from accounts where id = {his['id']} returning id"), ('sign out', f'delete from sessions where person = {idb} returning id')): ok(app(q, ida) == '', f"the database lets nobody {what} Bob's things for Ada", app(q, ida))
    for what, q in (('put an account under his name', f"insert into accounts (person, name, address, host, port, login) values ({idb}, 'x', 'x', 'x', 1, 'x')"), ('sign in as him', f"insert into sessions values ('x', {idb}, 1, 1)"), ('take over an account', f'update accounts set person = {ida}'), ('change who somebody is', "update people set identity = 'x'"), ('change a key', "update people set key = ''"), ('take back a block', 'update people set blocked = false'), ('remove a person', 'delete from people'), ('switch the rules off', 'alter table accounts disable row level security'), ('make a table', 'create table x (y int)'), ('drop one', 'drop table accounts'), ('change a function', "create or replace function this_person() returns bigint language sql as 'select 1::bigint'"), ('become the owner', 'set role mail_owner')): got = app(q, ida); ok(got.startswith('error: ') and ('denied' in got or 'policy' in got or 'must be owner' in got), f'the user of the service can not {what}', got)
    boss(f"begin; create temp table k as select id, key from people; update people p set key = (select key from k where k.id <> p.id); commit"); ok(a.go('/api/me').status == 500 and b.go('/api/me').status == 500, 'keys that were swapped in the database do not open'); boss(f"begin; create temp table k as select id, key from people; update people p set key = (select key from k where k.id <> p.id); commit"); ok(a.go('/api/me').status == 200, 'and work again in their place')

    # Many at once on few connections. What one asks never colors the answer of another.
    def ask(i): x, who, own = ((a, 'Ada', first), (b, 'Bob', his))[i % 2]; y = new(); y.jar = dict(x.jar); path = R.choice(['/api/me', '/api/accounts']); r = y.go(path); return r.status == 200 and (r.j['name'] == who if path == '/api/me' else r.j == [own])
    with concurrent.futures.ThreadPoolExecutor(40) as pool: good_ones = sum(pool.map(ask, range(1500))); ok(good_ones == 1500, '1,500 questions of two people, 40 at once, each with its own answer', good_ones)

    # Signing out, here and everywhere.
    a2, _ = sign_in(ADA); l = a2.go('/api/sessions').j; other = next(x for x in l if not x['here']); ok(len(l) == 2 and a2.go(f'/api/sessions/{other["id"]}', 'DELETE').status == 200 and a.go('/api/me').status == 401 and a2.go('/api/me').status == 200, 'Ada signs out her other browser', l); r = a2.go('/out', 'POST', ''); ok(r.status == 303 and r.to.startswith(p.issuer + '/logout') and a2.go('/api/me').status == 401, 'and then this one', (r.status, r.to))
    a, _ = sign_in(ADA); a3, _ = sign_in(ADA); say = lambda token: new().go('/ended', 'POST', urllib.parse.urlencode({'logout_token': token}), Content_Type='application/x-www-form-urlencoded').status; ok(say('x') == 400 and say(p.ended('id-of-ada', aud='other')) == 400 and a.go('/api/me').status == 200, 'a false message of Identity changes nothing'); ok(say(p.ended('id-of-ada')) == 200 and a.go('/api/me').status == 401 and a3.go('/api/me').status == 401 and b.go('/api/me').status == 200, 'a real one signs Ada out everywhere, and nobody else'); ok(say(p.ended('id-of-nobody')) == 200, 'somebody who was never here')
    a, _ = sign_in(ADA); a3, r = sign_in(person('ada', 'Ada', roles=())); ok(r.status == 403 and a.go('/api/me').status == 401, 'whoever loses the role is signed out everywhere at the next attempt', r.status); a, r = sign_in(person('ada', 'Ada Lovelace')); ok(a.go('/api/me').j['name'] == 'Ada Lovelace' and a.go('/api/accounts').j == [first], 'with the role back, everything is there, and a new name too')
    r, said = does('people', S); ok(r == 0 and 'Ada Lovelace  ada@reed.example  accounts: 1' in said and 'Bob' in said, 'the one who runs the server sees who uses it', said); ok(does('block', S, ida) == (0, 'done\n') and a.go('/api/me').status == 401 and sign_in(ADA)[1].status == 403 and b.go('/api/me').status == 200 and 'BLOCKED' in does('people', S)[1], 'and can block somebody at once'); ok(does('allow', S, ida)[0] == 0 and sign_in(ADA)[1].status == 303, 'and let them in again'); ok(does('block', S, 999)[0] != 0, 'but nobody who is not there')
    a, _ = sign_in(ADA); boss(f'update people set blocked = true where id = {ida}'); ok(a.go('/api/me').status == 401 and a.go('/api/accounts').status == 401, 'a block counts even while a sign-in is left'); boss(f'update people set blocked = false where id = {ida}'); ok(a.go('/api/me').status == 200, 'and not a moment longer')
    a, _ = sign_in(ADA); boss('update sessions set since = since - 86400::bigint * 1000000000 - 1'); ok(a.go('/api/me').status == 401 and b.go('/api/me').status == 401, 'after a day, everybody signs in again')

    # Trouble around it.
    a, _ = sign_in(ADA); pg.stop('immediate'); ok(a.go('/api/me').status == 500 and new().go('/health').status == 500, 'without the database it says so'); pg.start(); ok(until(lambda: a.go('/api/me').status == 200), 'and goes on when it is back'); m.end(); ok(m.p.returncode == 0, 'it stops when it is asked to', m.p.returncode); log = ''.join(m.said); m = Mail(program, S); a.port = m.port; ok(a.go('/api/me').status == 200, 'whoever is signed in stays so after a restart', m.said); m.end(); log += ''.join(m.said)
    leaks = [x for x in ('Tr0ub', 'Ada', 'Bob', 'reed.example', 'kiln.example', 'id-of-', 'app-word', before.strip(), 'secret-access', *a.jar.values(), *b.jar.values()) if x in log]; ok(not leaks and 'signed in: person ' in log and 'refused: ' in log, 'its log names nobody and holds no secret', (leaks, log[:800]))
    ok(not p.wrong, 'it always proved itself to Identity in the right way', p.wrong[:2]); p.down(); pg.stop()
print(f'{net.done} checks, {net.bad} failed, seed {SEED}'); sys.exit(net.bad > 0)
