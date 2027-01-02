"""Mail servers for tests/fetch.py: a real one (Dovecot), one made up here that can also misbehave, and a line that breaks. SPDX-License-Identifier: Apache-2.0"""
import base64, datetime, imaplib, os, random, re, socket, ssl, subprocess, threading, time
HOST = 'imap.kiln.example'

def certificates(t):
    """An authority, a server with the right name, and one that nobody knows."""
    def call(*a): subprocess.run(['openssl', *map(str, a)], check=True, capture_output=True, cwd=t)
    for name in ('trusted', 'stranger'):
        call('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', 2, '-subj', f'/CN={name}', '-keyout', f'{name}.key', '-out', f'{name}.pem', '-addext', 'basicConstraints=critical,CA:TRUE', '-addext', 'keyUsage=critical,keyCertSign')
        call('req', '-newkey', 'rsa:2048', '-nodes', '-subj', f'/CN={HOST}', '-keyout', f'{name}-server.key', '-out', f'{name}.csr'); (t/f'{name}.ext').write_text(f'subjectAltName=DNS:{HOST},DNS:localhost\nextendedKeyUsage=serverAuth\nbasicConstraints=CA:FALSE\n')
        call('x509', '-req', '-in', f'{name}.csr', '-CA', f'{name}.pem', '-CAkey', f'{name}.key', '-CAcreateserial', '-days', 2, '-extfile', f'{name}.ext', '-out', f'{name}-server.pem')

def wide(name):
    """A folder name in the form of IMAP."""
    out, run = '', ''
    for c in name + '\0':
        if ' ' <= c <= '~' or c == '\0':
            if run: out += '&' + base64.b64encode(run.encode('utf-16-be')).decode().rstrip('=').replace('/', ',') + '-'; run = ''
            out += '&-' if c == '&' else c if c != '\0' else ''
        else: run += c
    return out
def q(name): return '"' + wide(name).replace('\\', '\\\\').replace('"', '\\"') + '"'

class Dovecot:
    """A real mail server, for one person, without any rights of its own."""
    def __init__(self, t, certs):
        self.t = t/'dovecot'; self.t.mkdir(); me = subprocess.run(['id', '-un'], capture_output=True, text=True).stdout.strip(); group = subprocess.run(['id', '-gn'], capture_output=True, text=True).stdout.strip()
        with socket.create_server(('127.0.0.1', 0)) as s: self.port = s.getsockname()[1]
        self.made = []; self.login, self.word = 'ada@kiln.example', 'first word'; self.set_word(self.word); d = self.t; (d/'home').mkdir()
        (d/'c.conf').write_text(f'''base_dir = {d}/run
state_dir = {d}/run
log_path = {d}/log
protocols = imap
listen = 127.0.0.1
default_internal_user = {me}
default_login_user = {me}
default_internal_group = {group}
ssl = required
ssl_cert = <{certs}/trusted-server.pem
ssl_key = <{certs}/trusted-server.key
auth_username_format = %u
mail_location = maildir:{d}/home/mail
mail_max_userip_connections = 100
first_valid_uid = {os.getuid()}
namespace inbox {{
  inbox = yes
  separator = /
  mailbox Sent {{
    special_use = \\Sent
    auto = subscribe
  }}
  mailbox Trash {{
    special_use = \\Trash
    auto = subscribe
  }}
}}
passdb {{
  driver = passwd-file
  args = scheme=PLAIN username_format=%u {d}/words
}}
userdb {{
  driver = static
  args = uid={os.getuid()} gid={os.getgid()} home={d}/home
}}
service imap-login {{
  chroot =
  inet_listener imap {{
    port = 0
  }}
  inet_listener imaps {{
    port = {self.port}
    ssl = yes
  }}
}}
service anvil {{
  chroot =
}}
service stats {{
  chroot =
}}
''')
        self.p = subprocess.Popen(['dovecot', '-F', '-c', str(d/'c.conf')], stdout=subprocess.PIPE, stderr=subprocess.STDOUT); end = time.time() + 20
        while time.time() < end:
            try: socket.create_connection(('127.0.0.1', self.port), 1).close(); break
            except OSError: time.sleep(.1)
        self.tls = ssl.create_default_context(cafile=certs/'trusted.pem')
    def set_word(self, word): self.word = word; (self.t/'words').write_text(f'{self.login}:{word}:\n')
    def talk(self):
        c = imaplib.IMAP4_SSL(HOST, self.port, ssl_context=self.tls); c.authenticate('PLAIN', lambda _: f'\0{self.login}\0{self.word}'.encode()); return c
    def do(self, *steps):
        """Changes something, as another mail program would. Each step is a function that gets the connection."""
        c = self.talk(); out = []
        for s in steps: r = s(c); assert r[0] == 'OK', r; out.append(r)
        c.logout(); return out
    def add(self, folder, raw, flags='', when=None): self.do(lambda c: c.append(q(folder), f'({flags})', f'"{when}"' if when else None, raw))
    def add_all(self, folder, raws): self.do(*(lambda c, r=r: c.append(q(folder), None, None, r) for r in raws))
    def in_folder(self, folder, *steps): self.do(lambda c: c.select(q(folder)), *steps)
    def create(self, name): self.made.append(name); self.do(lambda c: c.create(q(name)))
    def rename(self, a, b): self.do(lambda c: c.rename(q(a), q(b)))
    def delete(self, name): self.do(lambda c: c.delete(q(name)))
    def move(self, uid, a, b): self.in_folder(a, lambda c: c.uid('MOVE', str(uid), q(b)))
    def copy(self, uid, a, b): self.in_folder(a, lambda c: c.uid('COPY', str(uid), q(b)))
    def flag(self, uid, folder, how, flags): self.in_folder(folder, lambda c: c.uid('STORE', str(uid), how, f'({flags})'))
    def remove(self, uid, folder): self.in_folder(folder, lambda c: c.uid('STORE', str(uid), '+FLAGS', '(\\Deleted)'), lambda c: c.uid('EXPUNGE', str(uid)))
    def state(self):
        """Everything at the server, with all flags."""
        c = self.talk(); out = {}
        for name in ('INBOX', 'Sent', 'Trash', *self.made):
            assert c.select(q(name), readonly=True)[0] == 'OK'; r = c.uid('FETCH', '1:*', '(FLAGS)')[1]; out[name] = sorted(re.sub(rb'^\d+ | ?\\Recent ?|MODSEQ \(\d+\)', b'', x) for x in r if x)
        c.logout(); return out
    def end(self):
        self.p.terminate()
        try: self.p.wait(10)
        except subprocess.TimeoutExpired: self.p.kill()

class Line:
    """Passes everything on to a mail server, and breaks after so many bytes from there, if it is told to."""
    def __init__(self, port):
        self.to, self.cut, self.calls, self.bytes = port, None, 0, 0; self.s = socket.create_server(('127.0.0.1', 0)); self.port = self.s.getsockname()[1]; threading.Thread(target=self.serve, daemon=True).start()
    def serve(self):
        while True:
            try: c, _ = self.s.accept()
            except OSError: return
            self.calls += 1; threading.Thread(target=self.pass_on, args=(c, self.cut), daemon=True).start()
    def pass_on(self, c, cut):
        try: d = socket.create_connection(('127.0.0.1', self.to))
        except OSError: c.close(); return
        def back():
            sent = 0
            try:
                while x := d.recv(65536):
                    if cut is not None and sent + len(x) > cut: c.sendall(x[:cut - sent]); break
                    c.sendall(x); sent += len(x); self.bytes += len(x)
            except OSError: pass
            for s in (c, d):
                try: s.shutdown(socket.SHUT_RDWR)
                except OSError: pass
        t = threading.Thread(target=back, daemon=True); t.start()
        try:
            while x := c.recv(65536): d.sendall(x)
        except OSError: pass
        try: d.shutdown(socket.SHUT_RDWR)
        except OSError: pass
        t.join(5); c.close(); d.close()

class MadeUp:
    """A small mail server that keeps to the rules, writes things in unusual but correct ways, and remembers every command."""
    def __init__(self, certs, word='first word', can='IMAP4rev1 AUTH=PLAIN', who='trusted'):
        self.word, self.can, self.said, self.folders, self.next_validity, self.lock = word, can, [], {}, 1000, threading.RLock(); self.odd = random.Random(5); self.broken = set(); self.create('INBOX')
        self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); self.tls.load_cert_chain(certs/f'{who}-server.pem', certs/f'{who}-server.key'); self.s = socket.create_server(('127.0.0.1', 0)); self.port = self.s.getsockname()[1]; self.calls = 0; self.passwords = []
        threading.Thread(target=self.serve, daemon=True).start()
    def create(self, name, marks=''): self.next_validity += 1; self.folders[name] = {'validity': self.next_validity, 'next': 1, 'all': {}, 'marks': marks}
    def add(self, folder, raw, flags='', when='26-Dec-2026 10:20:30 +0000', size=None):
        with self.lock: f = self.folders[folder]; f['all'][f['next']] = [raw, flags, when, size]; f['next'] += 1; return f['next'] - 1
    def renumber(self, folder):
        with self.lock: f = self.folders[folder]; old = list(f['all'].values()); self.next_validity += 1; f.update(validity=self.next_validity, next=1, all={}); [self.add(folder, *m) for m in old]
    def serve(self):
        while True:
            try: c, _ = self.s.accept()
            except OSError: return
            self.calls += 1; threading.Thread(target=self.greet, args=(c,), daemon=True).start()
    def greet(self, c):
        c.settimeout(60)
        try:
            with self.tls.wrap_socket(c, server_side=True) as s: self.talk(s, s.makefile('rb'))
        except (OSError, ValueError, IndexError): pass
    def text(self, t):
        """The same text, in one of the ways that IMAP allows."""
        b = t if isinstance(t, bytes) else t.encode()
        return b'{%d}\r\n' % len(b) + b if self.odd.random() < .4 or any(x in b for x in b'\r\n') or max(b, default=0) > 126 else b'"' + b.replace(b'\\', b'\\\\').replace(b'"', b'\\"') + b'"'
    def talk(self, s, f):
        s.sendall(b'* OK [CAPABILITY IMAP4rev1] (hello {3}\r\n'); box = None
        while line := f.readline():
            while m := re.search(rb'\{(\d+)\}\r\n$', line): s.sendall(b'+ go on\r\n'); line = line[:m.start()] + f.read(int(m[1])) + f.readline()
            tag, _, rest = line.rstrip(b'\r\n').decode('utf-8', 'replace').partition(' '); word = rest.split(' ')[0].upper(); self.said.append(rest); say = lambda *a: s.sendall(b''.join(x if isinstance(x, bytes) else x.encode() for x in a) + b'\r\n'); ok = lambda more='': say(f'{tag} OK {more}done')
            if word == 'CAPABILITY': say('* CAPABILITY ', self.can); ok()
            elif word in ('AUTHENTICATE', 'LOGIN'):
                if word == 'AUTHENTICATE': s.sendall(b'+ \r\n'); login, given = base64.b64decode(f.readline()).decode().split('\0')[1:]
                else: self.said[-1] = 'LOGIN'; m = re.fullmatch(r'LOGIN (ada@kiln\.example) (.*)', rest, re.S); login, given = m[1], m[2]
                self.passwords.append(given); good = login == 'ada@kiln.example' and given == self.word; ok() if good else say(f'{tag} NO [AUTHENTICATIONFAILED] no')
            elif word == 'LIST':
                for n, x in list(self.folders.items()): say(f'* LIST ({x["marks"]}) "/" ', self.text(wide(n)))
                say('* LIST (\\Noselect \\HasChildren) "/" "only a parent"'); ok()
            elif word == 'EXAMINE':
                name = re.match(r'EXAMINE "((?:[^"\\]|\\.)*)"', rest)[1].replace('\\"', '"').replace('\\\\', '\\'); box = next((x for n, x in self.folders.items() if wide(n) == name), None)
                if not box: say(f'{tag} NO there is no such folder'); continue
                say('* FLAGS (\\Seen)'); say(f'* {len(box["all"])} EXISTS'); say('* 0 RECENT'); say('* OK [PERMANENTFLAGS ()] none (at all'); say(f'* OK [UIDVALIDITY {box["validity"]}] ok'); say(f'* OK [UIDNEXT {box["next"]}] ok'); 'CONDSTORE' in self.can and say(f'* OK [HIGHESTMODSEQ {box["next"] + 100 + 1000 * box.get("bump", 0)}] ok'); ok('[READ-ONLY] ')
            elif word == 'UID':
                m = re.fullmatch(r'UID FETCH (\S+) \((.*)\)', rest)
                with self.lock: all_of = dict(box['all'])
                want = list(all_of) if m[1] == '1:*' else [int(x) for x in m[1].split(',')]; bad = False
                for n, u in enumerate(all_of, 1):
                    if u not in want: continue
                    raw, flags, when, size = all_of[u]; parts = [(b'UID ', str(u).encode())]
                    if 'FLAGS' in m[2]: parts.append((b'FLAGS ', f'({flags})'.encode()))
                    if 'INTERNALDATE' in m[2]: parts.append((b'INTERNALDATE ', f'"{when}"'.encode()))
                    if 'SIZE' in m[2]: parts.append((b'RFC822.SIZE ', str(size or len(raw)).encode()))
                    if 'BODY' in m[2]:
                        if u in self.broken: bad = True; continue
                        cut = re.search(r'<0\.(\d+)>', m[2]); parts.append((b'BODY[]<0> ' if cut else b'BODY[] ', self.text(raw[:int(cut[1])] if cut else raw)))
                    self.odd.shuffle(parts); s.sendall(b'* %d FETCH (' % n + b' '.join(a + b for a, b in parts) + b')\r\n')
                    if self.odd.random() < .1: say('* OK Still here, "with {5} odd (signs')
                ok() if not bad else say(f'{tag} NO [SERVERBUG] one is broken')
            else: say(f'{tag} BAD what')
    def end(self): self.s.close()

class Websites:
    """Websites that answer what `pages` says: for each path a status, headers and a body, or something to call with the connection."""
    def __init__(self, certs, port=0):
        self.pages, self.asked = {}, []; self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); self.tls.load_cert_chain(certs/'trusted-server.pem', certs/'trusted-server.key'); self.s = socket.create_server(('127.0.0.1', port)); self.port = self.s.getsockname()[1]; self.at = f'https://{HOST}:{self.port}'; threading.Thread(target=self.serve, daemon=True).start()
    def serve(self):
        while True:
            try: c, _ = self.s.accept()
            except OSError: return
            threading.Thread(target=self.talk, args=(c,), daemon=True).start()
    def talk(self, c):
        c.settimeout(20)
        try:
            with self.tls.wrap_socket(c, server_side=True) as s:
                f = s.makefile('rb'); first = f.readline().decode().split(' '); head = {}
                while (line := f.readline().decode().strip()): k, _, v = line.partition(':'); head[k.lower()] = v.strip()
                self.asked.append((first[1], head)); a = self.pages.get(first[1], (404, {}, b'no'))
                if callable(a): return a(s)
                status, more, body = a; s.sendall(f'HTTP/1.1 {status} x\r\nContent-Length: {len(body)}\r\n'.encode() + b''.join(f'{k}: {v}\r\n'.encode() for k, v in more.items()) + b'\r\n' + body)
        except (OSError, ValueError, IndexError): pass
    def page(self, path, head, **more): self.pages[path] = (200, {'Content-Type': 'text/html; charset=utf-8', **more}, f'<!doctype html><html><head><title>x</title>{head}</head><body>hi</body></html>'.encode())
    def picture(self, path, data, kind='image/png'): self.pages[path] = (200, {'Content-Type': kind}, data)
    def end(self): self.s.close()

class Rude:
    """Says something fixed after the greeting, whatever it is asked."""
    def __init__(self, certs, answers):
        self.answers, self.said, self.calls = answers, [], 0; self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); self.tls.load_cert_chain(certs/'trusted-server.pem', certs/'trusted-server.key'); self.s = socket.create_server(('127.0.0.1', 0)); self.port = self.s.getsockname()[1]; threading.Thread(target=self.serve, daemon=True).start()
    def serve(self):
        while True:
            try: c, _ = self.s.accept()
            except OSError: return
            self.calls += 1; threading.Thread(target=self.talk, args=(c,), daemon=True).start()
    def talk(self, c):
        c.settimeout(20)
        try:
            with self.tls.wrap_socket(c, server_side=True) as s:
                f = s.makefile('rb'); s.sendall(self.answers.get('hello', b'* OK hi\r\n'))
                while line := f.readline():
                    self.said.append(line); tag, _, rest = line.partition(b' '); word = rest.split(b' ')[0].strip().upper(); a = self.answers.get(word.decode('latin-1'), {b'CAPABILITY': b'* CAPABILITY IMAP4rev1 AUTH=PLAIN\r\nTAG OK\r\n', b'AUTHENTICATE': b'+ \r\n'}.get(word, b'TAG OK\r\n'))
                    if callable(a): a(s, tag); continue
                    if word == b'AUTHENTICATE': s.sendall(a); self.said.append(f.readline()); a = b'TAG OK\r\n'
                    s.sendall(a.replace(b'TAG', tag))
        except (OSError, ValueError): pass
    def end(self): self.s.close()
