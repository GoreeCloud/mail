#!/usr/bin/env python3
"""Tests the pictures of senders: with the real service, a real PostgreSQL, the program that is locked in, and made-up mail and websites.
Usage: tests/pictures.py FOLDER-OF-CODI PROGRAM-THAT-READS-MAIL. It needs what tests/web.py needs, except for a browser,
and must be allowed to open port 443: `sysctl net.ipv4.ip_unprivileged_port_start=443`.
SPDX-License-Identifier: Apache-2.0"""
import json, os, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
HOME, READER = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(); sys.path.insert(0, str(HOME/'tests')); sys.argv = sys.argv[:1]
import mail_stage, net
from mail_stage import HOST, ROOT, SIGNS, Household, Jmap, sign
from mail_servers import Websites
from net import ok, run
RED = sign((226, 60, 40), (226, 60, 40), lambda x, y: False)

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    t = Path(t); os.chmod(t, 0o755); dist = t/'dist'; shutil.copytree(ROOT/'web/dist', dist); h = Household(HOME, READER, t, dist); w = h.sites; bare, bank = Websites(t/'mail-certs'), Websites(t/'mail-certs')
    s = json.loads(h.S.read_text()); site = lambda name: s['pictures']['websites'].get(name + '.example')
    def website(name, server=w): s['pictures']['websites'][name + '.example'] = f'{server.at}/{name}/'; return f'/{name}/'
    def write(box, who, trust='pass', address=None, name=None): h.write(box, 'INBOX', f'{name or who} <{address or f"news@{who}.example"}>', f'From {who}', 'Hello.\n', trust=trust, ago=h.count)
    asked = lambda server=w: [p for p, _ in server.asked]; db = lambda q: h.pg.sql(q, 'mail')
    def due(): db("update pictures set next_at = now(), held_until = null")
    def look(more=None): now = h.S; h.S = t/'now.json'; h.S.write_text(json.dumps(more or s)); h.look(); h.S = now

    # What a website can be like.
    w.picture('/favicon.ico', RED); page = website('plain'); w.page(page, '')
    page = website('moved'); w.pages[page] = (302, {'Location': 'new/'}, b''); w.pages[page + 'new/'] = (301, {'Location': f'http://{HOST}:{w.port}{page}there/?a=1#x'}, b''); w.page(page + 'there/?a=1', '<link rel="icon" sizes="64x64" href="../../icon.png?v=2">'); w.picture(page + 'icon.png?v=2', RED)
    page = website('paths', bare); bare.page(page, '<base href="/deep/er/"><link rel=icon sizes=100x100 href="a.png"><link rel=icon sizes=90x90 href="./b/../c.png"><link rel=icon sizes=80x80 href="/d.png"><link rel=icon sizes=70x70 href="?e=1"><link rel=icon sizes=60x60 href="javascript:alert(1)"><link rel=icon sizes=50x50 href="//' + HOST + f':{bare.port}/f.png">')
    page = website('elsewhere'); w.pages[page] = (302, {'Location': f'https://localhost:{bank.port}/'}, b''); bank.page('/', '<link rel=icon href=/logo.png>'); bank.picture('/logo.png', RED); bank.picture('/favicon.ico', RED)
    usual = Websites(t/'mail-certs', 443); s['pictures']['websites']['usual.example'] = f'https://{HOST}/'
    page = website('circle', bare); bare.pages[page] = (302, {'Location': page}, b'')
    page = website('words', bare); bare.page(page, '<link rel=icon sizes=200x200 href=html.png><link rel=icon sizes=190x190 href=svg.png><link rel=icon sizes=180x180 href=broken.png><link rel=icon sizes=170x170 href=good.png>'); bare.page(page + 'html.png', ''); bare.picture(page + 'svg.png', b'<svg xmlns="http://www.w3.org/2000/svg" width="99" height="99"><script>1</script></svg>'); bare.picture(page + 'broken.png', RED[:80]); bare.picture(page + 'good.png', RED)
    def endless(s):
        s.sendall(b'HTTP/1.1 200 x\r\nContent-Type: text/html\r\n\r\n')
        for _ in range(2000): s.sendall(b'<link rel=icon href=/x.png>' * 400)
    page = website('endless', bare); bare.pages[page] = endless
    page = website('silent', bare); bare.pages[page] = lambda s: time.sleep(15)
    page = website('forger'); w.page(page, '<link rel=icon href=i.png>'); w.picture(page + 'i.png', RED)
    page = website('two'); w.page(page, '<link rel=icon href=i.png>'); w.picture(page + 'i.png', RED)
    good = ('plain', 'moved', 'words', 'cedarlibrary', 'northpass'); none = ('paths', 'elsewhere', 'usual', 'circle', 'endless', 'silent', 'forger', 'nowhere')
    for who in good + none: write(h.home, who, trust='fail' if who == 'forger' else 'pass')
    page = website('pest'); w.page(page, '<link rel=icon href=i.png>'); w.picture(page + 'i.png', RED); h.home.create('Spam', '\\Junk'); h.write(h.home, 'Spam', 'Pest <news@pest.example>', 'From pest', 'Hello.\n', ago=90)
    write(h.home, 'gmail', address='somebody.made-up@gmail.com', name='Made Up'); write(h.home, 'yahoo', address='somebody.made-up@yahoo.co.uk', name='Made Up'); write(h.home, 'news', address='hello@deep.news.cedarlibrary.example')
    ada = h.signed_in('ada'); home = h.account(ada, h.home, 'Home', 'ada@reed.example'); start = time.monotonic(); look(); took = time.monotonic() - start; A = Jmap(ada); states = [A.ask('Mailbox/get', ids=[])['state']]
    def cards(j): return {m['from'][0]['email'].split('@')[1].removesuffix('.example'): m for m in j.get(j.all_of(), properties=['from', 'trust', 'senderPicture'])}
    c = cards(A); has = {k for k, m in c.items() if m['senderPicture']}; ok(has == {*good, 'deep.news.cedarlibrary'}, 'every proven sender with a usable icon has a picture, and nobody else', (sorted(has), sorted(c)))
    def get(b, mark): r = b.go(f'/api/picture/{mark}'); return r
    import http.client
    def raw(b, mark): x = http.client.HTTPConnection('127.0.0.1', b.port, timeout=20); x.request('GET', f'/api/picture/{mark}', headers={'Host': b.name, 'Cookie': '; '.join(f'{k}={v}' for k, v in b.jar.items())}); r = x.getresponse(); d = r.read(); return r, d
    r, d = raw(ada, c['cedarlibrary']['senderPicture']); ok(r.status == 200 and d[:8] == b'\x89PNG\r\n\x1a\n' and d[16:24] == b'\0\0\0\x80' * 2 and d != SIGNS['cedarlibrary.example'] and r.getheader('Content-Type') == 'image/png' and r.getheader('Cache-Control') == 'no-store' and r.getheader('X-Content-Type-Options') == 'nosniff' and "default-src 'none'" in r.getheader('Content-Security-Policy'), 'it is a picture that Mail has drawn itself, and nobody on the way may keep it', (r.status, r.getheaders())); ok(c['deep.news.cedarlibrary']['senderPicture'] == c['cedarlibrary']['senderPicture'] and asked().count('/cedarlibrary/') == 1, 'all senders of one website share it, and it was asked once', asked())

    # What must not happen.
    ok(not any('forger' in p for p in asked()), 'nobody asks the website of a sender who is not proven', asked()); ok(c['pest']['trust'] == 'proven' and not any('pest' in p for p in asked()), 'spam leads to no website, even if its sender is proven', asked()); ok('/elsewhere/' in asked() and bank.asked == [], 'a website cannot borrow the picture of another one by leading there', bank.asked); ok([p for p in asked(bare) if p in ('/deep/er/a.png', '/deep/er/c.png', '/d.png', '/deep/er/?e=1', '/f.png')] == ['/deep/er/a.png', '/deep/er/c.png', '/d.png', '/deep/er/?e=1', '/f.png'] and not any('alert' in p for p in asked(bare)), 'addresses in a page lead where a browser would go', asked(bare)); ok(asked(bare).count('/circle/') == 5 and took < 60, 'who leads in a circle, never ends or never answers does not stop the others', (asked(bare).count('/circle/'), took))
    heads = [x for _, x in w.asked + bare.asked]; ok(all(set(x) <= {'host', 'user-agent', 'accept', 'accept-encoding', 'connection'} and 'GoreeCloud-Mail' in x['user-agent'] for x in heads), 'nothing that is sent could recognize anybody', [x for x in heads if not set(x) <= {'host', 'user-agent', 'accept', 'accept-encoding', 'connection'}][:2])
    n = len(w.asked); [A.get([m['id']], properties=['bodyValues', 'senderPicture'], fetchAllBodyValues=True) for m in c.values()]; look(); ok(len(w.asked) == n, 'opening a message asks nobody, and neither does the next look', w.asked[n:])
    dump = ''.join(db(f'select x::text from {x} x') for x in ('pictures', 'senders')); locked = db("select count(*) from pictures where data is not null and encode(data, 'escape') like '%PNG%'"); ok(all(x not in dump for x in ('cedar', 'plain', 'example')) and locked == '0' and c['cedarlibrary']['senderPicture'] in dump, 'the database does not show whose pictures these are', dump[:300])

    # Two people.
    write(h.bob, 'two'); write(h.bob, 'cedarlibrary'); bob = h.signed_in('bob'); h.account(bob, h.bob, 'Bob', 'bob@reed.example'); n = asked().count('/cedarlibrary/'); look(); b = cards(Jmap(bob)); ok(b['two']['senderPicture'] and b['cedarlibrary']['senderPicture'] not in (None, c['cedarlibrary']['senderPicture']) and asked().count('/cedarlibrary/') == n, 'somebody else gets the same picture under another name, and the website hears nothing of that', b)
    ok(raw(bob, b['cedarlibrary']['senderPicture'])[1] == raw(ada, c['cedarlibrary']['senderPicture'])[1] and [raw(ada, b['two']['senderPicture'])[0].status, raw(bob, c['plain']['senderPicture'])[0].status, raw(ada, 'x')[0].status, raw(ada, '%27')[0].status] == [404] * 4, 'nobody can ask for a picture of somebody else’s sender'); from mail_stage import Visitor; ok(raw(Visitor(h.service.port, h.address[8:]), b['two']['senderPicture'])[0].status == 401, 'nor without signing in')
    app = lambda q, who=None: h.pg.sql((f"set role mail_app; select set_config('mail.person', '{who}', false); " if who else 'set role mail_app; ') + q, 'mail').split('\n')[-1]; ida = db("select id from people where identity = 'id-of-ada'"); ok(app('select count(*) from pictures') == '0' and app('select count(*) from senders') == '0' and app('select count(*) from pictures where data is not null', ida) == '5', 'the database checks that again', (app('select count(*) from pictures'), app('select count(*) from pictures where data is not null', ida)))

    # Later.
    before = A.ask('Mailbox/get', ids=[])['state']; page = website('late'); write(h.home, 'late'); look(); mid = A.ask('Mailbox/get', ids=[])['state']; w.page(page, '<link rel=icon href=i.png>'); w.picture(page + 'i.png', SIGNS['rivethosting.example']); due(); db("update pictures set data = null where id = (select max(id) from pictures)"); look(); after = A.ask('Mailbox/get', ids=[])['state']; ok(cards(A)['late']['senderPicture'] and len({before, mid, after}) == 3, 'an app hears about a picture that came later', (before, mid, after))
    mark = c['plain']['senderPicture']; old = raw(ada, mark)[1]; away = w.pages.pop('/plain/'); w.pages['/plain/'] = lambda s: None; due(); look(); ok(raw(ada, mark)[1] == old and db('select max(tries) from pictures') >= '1', 'a website that is away keeps its picture'); w.pages['/plain/'] = away; w.pages.pop('/favicon.ico'); due(); look(); ok(raw(ada, mark)[0].status == 404 and cards(A)['plain']['senderPicture'] is None, 'one that has none any more loses it')
    ok(len(usual.asked) > 0, 'a website with the usual number is asked'); n = len(w.asked); u = len(usual.asked); due(); q = json.loads(json.dumps(s)); q['fetch'].pop('inside'); db('update accounts set next_at = now() + interval \'1 day\''); r = run(h.program, 'fetch', (lambda p: (p.write_text(json.dumps(q)), p)[1])(t/'outside.json'), 'once', timeout=120); ok(r.returncode == 0 and len(w.asked) == n and len(usual.asked) == u, 'websites in the network of the server itself are not asked, unless the one who runs it allows that', (r.stdout + r.stderr, w.asked[n:])); q = json.loads(json.dumps(s)); q['pictures']['off'] = True; due(); r = run(h.program, 'fetch', (lambda p: (p.write_text(json.dumps(q)), p)[1])(t/'off.json'), 'once', timeout=120); ok(r.returncode == 0 and len(w.asked) == n, 'and all of it can be switched off', r.stderr)
    for bad in ('http://cedar.example/', 'cedar.example', 'https://cedar.example', 7): q['pictures']['websites'] = {'a.example': bad}; (t/'bad.json').write_text(json.dumps(q)); r = run(h.program, 'fetch', t/'bad.json', 'once'); ok(r.returncode != 0 and b'pictures.websites' in r.stdout + r.stderr, f'a wrong setting is refused: {bad!r}', r.stderr)
    ada.go(f'/api/accounts/{home}', 'DELETE'); ok(db(f'select count(*) from senders where account = {home}') == '0', 'with an account, its senders go'); db("update pictures set wanted = now() - interval '2 hours'"); db('select forget_pictures()'); ok(db('select count(*) from pictures') == '2', 'and pictures that nobody needs any more', db('select count(*) from pictures')); said = ''.join(h.service.said); ok(not any(x in said for x in ('cedar', 'plain', 'late', 'sign.png')), 'and the log names nobody', said[-400:]); h.end()
print(f'{net.done} checks, {net.bad} failed'); sys.exit(net.bad > 0)
