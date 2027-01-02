"""A household with made-up mail and the whole service, for looking at the web app and for testing it. SPDX-License-Identifier: Apache-2.0"""
import json, os, socket, ssl, struct, subprocess, sys, threading, time, zlib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import format_datetime
from pathlib import Path
import net, openid
from net import ok, run
from mail_service import NAME, Browser, Jmap, Mail, build, database
from mail_servers import HOST, MadeUp, Websites, certificates
import mail_service
ROOT = Path(__file__).resolve().parent.parent
def sign(ground, ink, at, side=96):
    """A made-up sign of a company. `at` says for two numbers from -1 to 1 whether there is ink."""
    rows = b''.join(b'\0' + b''.join(bytes(ink if at(2 * x / side - 1, 2 * y / side - 1) else ground) for x in range(side)) for y in range(side)); part = lambda n, d: struct.pack('>I', len(d)) + n + d + struct.pack('>I', zlib.crc32(n + d)); return b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', side, side, 8, 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(rows)) + part(b'IEND', b'')
SIGNS = {'northpass.example': sign((15, 110, 132), (255, 255, 255), lambda x, y: abs(x) * 2.1 + abs(y) < .62), 'harborcu.example': sign((31, 92, 60), (255, 255, 255), lambda x, y: .26 < (x * x + y * y) ** .5 < .42 and y > -.1 or abs(x) < .07 and -.5 < y < .4), 'cedarlibrary.example': sign((63, 67, 160), (255, 255, 255), lambda x, y: .05 < abs(x) < .5 and -.34 < y - abs(x) * .2 + .05 < .36), 'rivethosting.example': sign((29, 42, 68), (255, 154, 77), lambda x, y: (abs(x) - .28) ** 2 + (abs(y) - .28) ** 2 < .035)}
def png(color, w=60, h=40): row = b'\0' + bytes(color) * w; part = lambda n, d: struct.pack('>I', len(d)) + n + d + struct.pack('>I', zlib.crc32(n + d)); return b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(row * h)) + part(b'IEND', b'')

class Front:
    """The program in front of the service that takes care of the encryption. It can be switched off, like a connection that is gone."""
    def __init__(self, pem, key):
        self.to, self.up, self.open = 0, True, set(); self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); self.tls.load_cert_chain(pem, key); self.s = socket.create_server(('127.0.0.1', 0)); self.port = self.s.getsockname()[1]; threading.Thread(target=self.serve, daemon=True).start()
    def serve(self):
        while True:
            try: c, _ = self.s.accept()
            except OSError: return
            if not self.up: c.close(); continue
            threading.Thread(target=self.talk, args=(c,), daemon=True).start()
    def talk(self, c):
        try:
            c.settimeout(20); a = self.tls.wrap_socket(c, server_side=True); b = socket.create_connection(('127.0.0.1', self.to)); a.settimeout(None); self.open |= {a, b}
            def pump(x, y):
                try:
                    while d := x.recv(65536): y.sendall(d)
                except OSError: pass
                for z in (x, y):
                    try: z.shutdown(socket.SHUT_RDWR)
                    except OSError: pass
            t = threading.Thread(target=pump, args=(b, a), daemon=True); t.start(); pump(a, b); t.join(); a.close(); b.close(); self.open -= {a, b}
        except OSError: c.close()
    def switch(self, on):
        self.up = on
        if not on:
            for x in list(self.open):
                try: x.shutdown(socket.SHUT_RDWR)
                except OSError: pass

class Visitor(Browser):
    """A browser without a screen, for setting things up."""
    def __init__(self, port, name): super().__init__(port); self.name = name
    def go(self, path, method='GET', body=None, **head): return super().go(path, method, body, Host=self.name, **head)

class Household:
    """Ada with two mail accounts and Bob with one, their mail, and everything that runs for it."""
    def __init__(self, home, reader, t, dist, sites=None):
        self.t = t; certs = t/'certs'; certs.mkdir(); r = subprocess.run(['go', 'build', '-o', str(t/'peer'), '.'], cwd=home/'tests/net/peer', capture_output=True, text=True, env={**os.environ, 'GOFLAGS': '-mod=mod', 'GOTOOLCHAIN': 'local'}); ok(r.returncode == 0, 'the certificates are made', r.stderr); run(t/'peer', 'certs', certs); own = t/'mail-certs'; own.mkdir(); certificates(own)
        self.program = Path(os.environ.get('MAIL_SERVICE') or t/'mail-service'); self.program.exists() or build(home, self.program) or sys.exit(1); public = json.loads(run(self.program, 'keys', t/'keys').stdout)['keys'][0]
        # Everything is on this computer, so a real browser needs no name from outside.
        self.front = Front(certs/'good.pem', certs/'good.key'); self.address = f'https://localhost:{self.front.port}'
        self.pg = database(t, certs); self.identity = openid.Provider(t, certs, (NAME, self.address + '/signed-in'), public); self.reader = subprocess.Popen([reader, '127.0.0.1:0'], stdout=subprocess.PIPE, text=True); port = int(self.reader.stdout.readline().rsplit(':', 1)[1])
        # `new` belongs to nobody yet. Its domain leads to it, as the person who runs the server would write it down.
        self.home, self.work, self.bob, self.new = MadeUp(own), MadeUp(own), MadeUp(own), MadeUp(own)
        self.sites = Websites(own); websites = {}
        for name, data in SIGNS.items(): at = '/' + name.split('.')[0] + '/'; websites[name] = self.sites.at + at; self.sites.page(at, '<link rel="apple-touch-icon" href="sign.png">'); self.sites.picture(at + 'sign.png', data)
        self.S = t/'s.json'; self.S.write_text(json.dumps({**mail_service.settings(t, self.pg, self.identity.issuer, trust_file=str(certs/'root.pem')), 'home': self.address, 'behind_proxy': True, 'web': str(dist), 'reader': {'port': port}, 'fetch': {'every': 300, 'inside': True, 'trust_file': str(own/'trusted.pem'), 'providers': {HOST: 'mx.kiln.example'}, 'servers': {'kiln.example': f'{HOST}:{self.new.port}', 'nothing.example': f'{HOST}:1'}}, 'pictures': {'websites': {**websites, **(sites or {})}}})); r = run(self.program, 'upgrade', self.S); ok(r.returncode == 0, 'the tables are made', r.stderr)
        self.start(); self.count = 0; self.now = datetime.now(timezone.utc).replace(microsecond=0)
    def start(self): self.service = Mail(self.program, self.S); self.front.to = self.service.port; ok(self.service.port > 0, 'the service starts', self.service.said)
    def be(self, who, name=None): self.identity.who = {'sub': f'id-of-{who}', 'name': name or who.title(), 'email': f'{who}@reed.example', 'email_verified': True, 'roles': ['mailUser']}
    def signed_in(self, who, name=None, guide=3):
        """Somebody who is past the setup and the tips, unless `guide` says something else."""
        self.be(who, name); b = Visitor(self.service.port, self.address[8:]); b.go(self.identity.enter(b.go('/in?to=/').to)); assert b.go('/api/guide', 'POST', {'step': guide}).status == 200; return b
    def account(self, b, server, name, address, **more): r = b.go('/api/accounts', 'POST', {'name': name, 'address': address, 'host': HOST, 'port': server.port, 'login': 'ada@kiln.example', 'password': 'first word', **more}); assert r.status == 201, r.text; return r.j['id']
    def write(self, server, folder, who, subject, text=None, html=None, ago=0, to='Ada Reed <ada@reed.example>', seen=False, star=False, trust='pass', files=(), inside=(), answers=None, head=''):
        """Puts one message into a folder. `ago` is in minutes, `trust` what the mail server says about its sender."""
        self.count += 1; when = self.now - timedelta(minutes=ago); m = EmailMessage(); m['From'], m['To'], m['Subject'], m['Date'] = who, to, subject, format_datetime(when); number = f'{self.count}@{who.rsplit("@", 1)[1].strip("<>")}'; m['Message-ID'] = f'<{number}>'
        if answers: m['In-Reply-To'] = f'<{answers[-1]}>'; m['References'] = ' '.join(f'<{x}>' for x in answers)
        if text is not None: m.set_content(text)
        if html is not None:
            m.add_alternative(html, subtype='html') if text is not None else m.set_content(html, subtype='html'); part = m.get_payload()[-1] if text is not None else m
            for cid, data in inside: part.add_related(data, maintype='image', subtype='png', cid=f'<{cid}>')
        for name, data, kind in files: m.add_attachment(data, maintype=kind.split('/')[0], subtype=kind.split('/')[1], filename=name)
        domain = who.rsplit('@', 1)[1].strip('<>'); proof = f'Authentication-Results: mx.kiln.example; dkim={trust} header.d={domain}; spf={trust}; dmarc={trust} header.from={domain}\n' if trust else ''
        server.add(folder, (proof + head + m.as_string()).replace('\r\n', '\n').replace('\n', '\r\n').encode(), ' '.join(['\\Seen'] * seen + ['\\Flagged'] * star), when.strftime('%d-%b-%Y %H:%M:%S +0000')); return (answers or []) + [number]
    def look(self): self.pg.sql('update accounts set next_at = now(), holder = null, held_until = null', 'mail'); r = run(self.program, 'fetch', self.S, 'once', timeout=600); return ok(r.returncode == 0, 'a look ends well', (r.stdout + r.stderr).decode())
    def fetching(self):
        """Fetches all the time, as it does for a household. Ends with `terminate`."""
        return subprocess.Popen([self.program, 'fetch', self.S], stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    def end(self):
        self.service.end(); self.reader.terminate(); self.identity.down(); self.pg.stop()

INVOICE = '''<html><head><title>Invoice</title><style>.t{width:600px;margin:0 auto;font-family:Arial,sans-serif;background:#ffffff}.h{background:#1b2740;color:#ffffff;padding:22px;font-size:20px}.b{padding:20px;color:#1b2740}@media (max-width:480px){.t{width:100%}}</style></head><body style="margin:0;background:#eef1f6"><table class="t" cellpadding="0" cellspacing="0"><tr><td class="h"><img src="cid:logo" width="60" height="40" alt="Rivet"> Rivet Hosting</td></tr><tr><td class="b"><h2>Your December invoice</h2><p>Paid with the card on file. There is nothing you need to do.</p><table width="100%" style="border-collapse:collapse"><tr><td style="border-bottom:1px solid #ccd3e0;padding:8px 0">Small server</td><td align="right" style="border-bottom:1px solid #ccd3e0">$12.00</td></tr><tr><td style="padding:8px 0"><b>Total</b></td><td align="right"><b>$12.00</b></td></tr></table><p><a href="https://rivet.example/invoice?id=7&utm_source=mail&fbclid=x1" style="background:#e2752b;color:#ffffff;padding:12px 20px;border-radius:6px;text-decoration:none">See the invoice</a></p><img src="https://track.rivet.example/open.gif?who=ada" width="1" height="1"></td></tr></table></body></html>'''
def fill(h):
    """The mail of the drawings, and more that a real mailbox has."""
    s, w = h.home, h.work
    for n, k in (('House', ''), ('House/Fence', ''), ('House/Garden', ''), ('Receipts', ''), ('Archive', '\\Archive'), ('Sent', '\\Sent'), ('Drafts', '\\Drafts'), ('Spam', '\\Junk'), ('Trash', '\\Trash')): s.create(n, k)
    for n, k in (('Archive', '\\Archive'), ('Sent', '\\Sent')): w.create(n, k)
    h.write(s, 'INBOX', 'Northpass <signin@northpass.example>', 'Your sign-in code', 'Use this code to finish signing in:\n\n482913\n\nIt works for 10 minutes. If you did not try to sign in, you can ignore this message.\n', ago=1)
    h.write(s, 'INBOX', 'Harbor Credit Union <alerts@harborcu.example>', 'Confirm it is you', 'Your verification code is 7K294Q. It expires in 5 minutes.\n\nWe will never call and ask you for it.\n', ago=2)
    h.write(s, 'INBOX', 'Maya Reed <maya@reedfamily.example>', 'Christmas dinner: who is bringing what?', 'Hi everyone,\n\nI have the ham and the rolls. We still need a salad, something green that is not salad, and at least one pie that Theo will eat.\n\nDoors open at three. Bring slippers, the floor is freezing.\n\nLove,\nMaya\n', ago=95, to='Ada Reed <ada@reed.example>, Theo <theo@reedfamily.example>')
    h.write(s, 'INBOX', 'Parcel Desk Support <support@parcel-desk-help.example>', 'Your verification code', 'Your verification code is 118204.\n\nEnter it on our page to get what is waiting for you.\n\nhttps://parcel-desk-help.example/pay\n', ago=180, trust='fail')
    h.write(s, 'INBOX', 'Cedar Public Library <holds@cedarlibrary.example>', 'Two holds are ready for pickup', 'The Salt Path and A Field Guide to Owls are waiting at the front desk.\n\nWe close at 4 PM today and reopen on Monday. See https://cedarlibrary.example/holds (you can renew there).\n', ago=300, seen=True)
    day = 1440; c = h.write(s, 'Sent', 'Ada Reed <ada@reed.example>', 'Fence quote', 'Hi Okoro,\n\nOur back fence is leaning. Could you come and have a look before Christmas?\n\nAda\n', ago=14 * day, to='Okoro Bell <okoro@bellfencing.example>', seen=True, trust='')
    c = h.write(s, 'INBOX', 'Okoro Bell <okoro@bellfencing.example>', 'Re: Fence quote', 'Hi Ada, I can come on Tuesday at ten. Please clear the bikes so I can walk the line.\n', ago=13 * day, seen=True, answers=c)
    c = h.write(s, 'INBOX', 'Okoro Bell <okoro@bellfencing.example>', 'Re: Fence quote', 'Eighty feet of cedar, with and without the gate. The numbers are in the file.\n', ago=9 * day, seen=True, answers=c, files=[('Fence quote.pdf', b'%PDF-1.4 made up' * 15000, 'application/pdf')])
    c = h.write(s, 'Sent', 'Ada Reed <ada@reed.example>', 'Re: Fence quote', 'Thanks for the quote. We like the cedar better than the pine, even if it takes a week longer.\n', ago=6 * day, to='Okoro Bell <okoro@bellfencing.example>', seen=True, answers=c, trust='')
    h.write(s, 'INBOX', 'Okoro Bell <okoro@bellfencing.example>', 'Re: Fence quote', 'Cedar would add about a week, but it will outlast the pine by years.\n\nIf you are happy with the line we walked on Tuesday, I can order the posts after New Year.\n\nOkoro\n\nOn Monday, Ada Reed wrote:\n> Thanks for the quote. We like the cedar better than the pine,\n> even if it takes a week longer.\n', ago=day + 60, seen=True, star=True, answers=c)
    h.write(s, 'INBOX', 'Rivet Hosting <billing@rivethosting.example>', 'Your December invoice', 'Paid with the card on file.\n', INVOICE, ago=day + 200, seen=True, inside=[('logo', png((226, 117, 43)))], files=[('Invoice 2212.pdf', b'%PDF-1.4 made up' * 3000, 'application/pdf')])
    h.write(s, 'INBOX', 'Zoë Müller <zoe@gardenclub.example>', 'Tulip bulbs, last chance', None, '<p>Hi Ada,</p><p>I still have <b>forty bulbs</b> left. The ground freezes on Thursday, so tell me by <i>Wednesday</i>.</p><p>Zoë</p><blockquote type="cite"><p>Do you have any bulbs left?</p></blockquote>', ago=2 * day, seen=True)
    h.write(w, 'INBOX', 'Jonas Berg <jonas@bergworks.example>', 'Kiln schedule for January', 'The big kiln is free from the 8th. Shall I put you down for two firings?\n', ago=70, to='ada@kilnworks.example')
    h.write(w, 'INBOX', 'Weekly Clay <news@weeklyclay.example>', 'Glazes that forgive you', 'Five glazes that forgive a careless hand.\n', ago=3 * day, seen=True, to='ada@kilnworks.example', head='List-Id: <weekly.weeklyclay.example>\n')
    h.write(s, 'Spam', 'Prize Desk <win@prize-desk.example>', 'You have won, answer today', None, '<h1>You have won!</h1><p>Your code is <b>551 882</b>. <a href="https://prize-desk.example/claim">Claim it</a></p>', ago=400, trust='fail'); h.write(s, 'Trash', 'Old Shop <hello@oldshop.example>', 'We miss you', 'Come back.\n', ago=5 * day, seen=True)
    for i in range(180): h.write(s, 'Archive' if i % 3 else 'Receipts', ('Corner Bakery <hello@cornerbakery.example>', 'Tallow and Pine <orders@tallow.example>', 'Trail Club <news@trail.example>')[i % 3], ('Your receipt', 'Your order has shipped', 'News from the trail')[i % 3] + f' {i + 1}', 'Thank you. This is made-up mail number %d.\n' % (i + 1), ago=(8 + i) * day // 2, seen=i % 5 > 0)
    h.write(s, 'House/Garden', 'Zoë Müller <zoe@gardenclub.example>', 'Compost day', 'Bring a bucket on Saturday.\n', ago=20 * day, seen=True)
    h.write(h.bob, 'INBOX', 'Secret Santa <santa@reedfamily.example>', 'Only for Bob', 'Ada gets a telescope.\n', ago=30)

if __name__ == '__main__': sys.exit('tests/web.py uses this')
