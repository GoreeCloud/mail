"""What the tests of the Mail service share: a browser, the running service, its keys, its database and its settings. SPDX-License-Identifier: Apache-2.0"""
import http.client, json, os, subprocess, threading, time
from pathlib import Path
import postgres
from net import ok, run
ROOT = Path(__file__).resolve().parent.parent; NAME = 'goreecloud-mail'

class Browser:
    """Keeps cookies like a browser."""
    def __init__(self, port): self.port, self.jar = port, {}
    def go(self, path, method='GET', body=None, **head):
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=30); h = {'Host': 'mail.example', **({'Cookie': '; '.join(f'{k}={v}' for k, v in self.jar.items())} if self.jar else {}), **{k.replace('_', '-'): v for k, v in head.items()}}
        c.request(method, path, json.dumps(body) if isinstance(body, (dict, list)) else body, h); r = c.getresponse(); r.text = r.read().decode(); r.to = r.getheader('Location'); c.close()
        for k, v in r.getheaders():
            if k == 'Set-Cookie': name, _, rest = v.partition('='); self.jar.pop(name, None) if 'Max-Age=0' in v else self.jar.__setitem__(name, rest.split(';')[0])
        r.j = json.loads(r.text) if 'json' in (r.getheader('Content-Type') or '') else None; return r

class Mail:
    """The running service."""
    def __init__(self, program, settings):
        self.p = subprocess.Popen([program, 'serve', settings], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); self.said = []; first = self.p.stdout.readline(); self.port = int(first.split()[-1]) if first.startswith('ready') else 0; self.said.append(first)
        threading.Thread(target=lambda: self.said.extend(self.p.stdout), daemon=True).start()
    def end(self): self.p.terminate(); return self.p.wait(20)

class Jmap:
    """What an app asks for mail."""
    USING = ['urn:ietf:params:jmap:core', 'urn:ietf:params:jmap:mail', 'urn:goreecloud:mail']
    def __init__(self, browser): self.b = browser
    def raw(self, calls, using=None): return self.b.go('/api/jmap', 'POST', {'using': self.USING if using is None else using, 'methodCalls': calls})
    def many(self, *calls): r = self.raw([[n, a, str(i)] for i, (n, a) in enumerate(calls)]); assert r.status == 200, (r.status, r.text); return [(x[0], x[1]) for x in r.j['methodResponses']]
    def ask(self, name, account='all', **args): n, a = self.many((name, {'accountId': account, **{k.replace('_', '#') if k.startswith('_') else k: v for k, v in args.items()}}))[0]; return a if n == name else {'error': a['type'], **a}
    def boxes(self, account='all'): return self.ask('Mailbox/get', account, ids=None)['list']
    def all_of(self, account='all', filter=None, size=200, **args):
        out = []
        while True:
            r = self.ask('Email/query', account, filter=filter, limit=size, position=len(out), **{'sort': [{'property': 'receivedAt', 'isAscending': False}], **args}); assert 'ids' in r, r; out += r['ids']
            if len(r['ids']) < size: return out
    def get(self, ids, account='all', properties=None, **args):
        out = []
        for i in range(0, len(ids), 50): r = self.ask('Email/get', account, ids=ids[i:i + 50], **({'properties': properties} if properties else {}), **args); assert 'list' in r, r; out += r['list']
        return out
    def blob(self, blob, account='all'):
        c = http.client.HTTPConnection('127.0.0.1', self.b.port, timeout=60); c.request('GET', f'/api/blob/{account}/{blob}?name=x&type=text/html', headers={'Host': 'mail.example', 'Cookie': '; '.join(f'{k}={v}' for k, v in self.b.jar.items())}); r = c.getresponse(); d = r.read(); c.close(); r.d = d; return r

def build(home, to): r = run(home/'target/release/codi', 'build', ROOT/'service/main.codi', '-o', to); return ok(r.returncode == 0, 'builds', r.stderr.decode())
def database(t, certs):
    """PostgreSQL, with one user who owns the tables and one who only uses them."""
    pg = postgres.Postgres(postgres.programs(), t/'pg', certs); pg.write('pg_hba.conf', 'host all all 127.0.0.1/32 scram-sha-256\n'); pg.call('pg_ctl', '-D', pg.home/'d', 'reload'); time.sleep(.3)
    pg.sql("create role mail_owner login password 'owner-word'; create role mail_app login password 'app-word'", 'postgres'); pg.sql('create database mail owner mail_owner', 'postgres')
    for name, word in (('app', 'app-word'), ('owner', 'owner-word'), ('boss', postgres.WORD)): (t/f'{name}.word').write_text(word + '\n'); os.chmod(t/f'{name}.word', 0o600)
    return pg
def settings(t, pg, issuer, **more):
    return {'home': 'https://mail.example', 'port': 0, 'main_key_file': str(t/'keys/main.key'), 'identity': {'issuer': issuer, 'name': NAME, 'key_file': str(t/'keys/identity.key'), **more},
        'database': {'host': '127.0.0.1', 'port': pg.port, 'name': 'mail', 'user': 'mail_app', 'password_file': str(t/'app.word'), 'plain': True}, 'owner': {'user': 'mail_owner', 'password_file': str(t/'owner.word')}}
