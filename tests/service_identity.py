#!/usr/bin/env python3
"""Signs in to the Mail service with the real engine that GoreeCloud Identity is built from, in a container that is thrown away. The app is
registered there as Identity does it. Usage: tests/service_identity.py FOLDER-OF-CODI IMAGE. SPDX-License-Identifier: Apache-2.0"""
import html, http.client, json, os, re, secrets, subprocess, sys, tempfile, urllib.parse
from pathlib import Path
CODI_HOME, IMAGE = Path(sys.argv[1]).resolve(), sys.argv[2]; sys.path.insert(0, str(CODI_HOME/'tests')); sys.argv = sys.argv[:1]
import net
from net import ok, run, until
from postgres import free_port
from mail_service import NAME, Browser, Mail, build, database, settings

boss, word, box, port = secrets.token_urlsafe(16), secrets.token_urlsafe(16), f'mail-identity-{secrets.token_hex(4)}', free_port(); engine = f'http://localhost:{port}'; MAIL = 'https://mail.example'
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    t = Path(t); os.chmod(t, 0o755); certs = t/'certs'; certs.mkdir(); r = subprocess.run(['go', 'build', '-o', str(t/'peer'), '.'], cwd=CODI_HOME/'tests/net/peer', capture_output=True, text=True, env={**os.environ, 'GOFLAGS': '-mod=mod', 'GOTOOLCHAIN': 'local'}); ok(r.returncode == 0, 'the certificates are made', r.stderr); run(t/'peer', 'certs', certs)
    program = t/'mail-service'; build(CODI_HOME, program) or sys.exit(1); public = run(program, 'keys', t/'keys').stdout.decode(); pg = database(t, certs); (t/'s.json').write_text(json.dumps(settings(t, pg, engine + '/realms/family'))); r = run(program, 'upgrade', t/'s.json'); ok(r.returncode == 0, 'the tables are made', r.stderr)
    # As `build_browser_app` and `_sign_in_with_key` of GoreeCloud Identity do it: only the scope `basic`, the roles of this one app as `roles`, and the name.
    shown = lambda kind, name, **c: {'name': name, 'protocol': 'openid-connect', 'protocolMapper': kind, 'config': {'id.token.claim': 'true', 'access.token.claim': 'false', 'userinfo.token.claim': 'false', 'introspection.token.claim': 'false', **c}}
    client = {'clientId': NAME, 'enabled': True, 'publicClient': False, 'clientAuthenticatorType': 'client-jwt', 'standardFlowEnabled': True, 'implicitFlowEnabled': False, 'directAccessGrantsEnabled': False, 'fullScopeAllowed': False, 'redirectUris': [MAIL + '/signed-in'], 'defaultClientScopes': ['basic'], 'optionalClientScopes': [],
        'attributes': {'use.jwks.string': 'true', 'jwks.string': public, 'token.endpoint.auth.signing.alg': 'ES256', 'pkce.code.challenge.method': 'S256', 'post.logout.redirect.uris': MAIL + '/'},
        'protocolMappers': [shown('oidc-usermodel-client-role-mapper', 'own-roles', **{'claim.name': 'roles', 'jsonType.label': 'String', 'multivalued': 'true', 'usermodel.clientRoleMapping.clientId': NAME}), shown('oidc-full-name-mapper', 'full-name')]}
    other = {**client, 'clientId': 'other-app', 'redirectUris': ['https://other.example/x'], 'protocolMappers': []}; person = lambda who, **more: {'username': who, 'enabled': True, 'firstName': who.title(), 'lastName': 'Reed', 'email': f'{who}@reed.example', 'emailVerified': True, 'credentials': [{'type': 'password', 'value': word, 'temporary': False}], **more}
    realm = {'realm': 'family', 'enabled': True, 'sslRequired': 'none', 'registrationAllowed': False, 'clients': [client, other], 'roles': {'realm': [{'name': 'mailUser'}], 'client': {NAME: [{'name': 'mailUser'}], 'other-app': [{'name': 'mailUser'}]}}, 'users': [person('ada', clientRoles={NAME: ['mailUser']}), person('eve', realmRoles=['mailUser'], clientRoles={'other-app': ['mailUser']}), person('bob')]}
    (t/'import').mkdir(); (t/'import/family.json').write_text(json.dumps(realm)); os.chmod(t/'import', 0o755); os.chmod(t/'import/family.json', 0o644); m = None
    r = subprocess.run(['docker', 'run', '--rm', '--detach', '--pull', 'never', '--name', box, '--network', 'host', '--memory', '1100m', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', '--user', '0:0', '-e', 'KC_BOOTSTRAP_ADMIN_USERNAME', '-e', 'KC_BOOTSTRAP_ADMIN_PASSWORD', '-v', f'{t}/import:/opt/keycloak/data/import:ro', '--entrypoint', '/opt/keycloak/bin/kc.sh', IMAGE,
        'start-dev', '--db=dev-mem', '--import-realm', '--http-host=127.0.0.1', f'--http-port={port}', f'--hostname={engine}'], capture_output=True, text=True, env={**os.environ, 'KC_BOOTSTRAP_ADMIN_USERNAME': 'boss', 'KC_BOOTSTRAP_ADMIN_PASSWORD': boss}); ok(r.returncode == 0, 'the container starts', r.stderr)
    def there(url, form=None, jar=None, **head):
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=60); u = urllib.parse.urlsplit(url); h = {'Host': f'localhost:{port}', **({'Cookie': '; '.join(f'{k}={v}' for k, v in jar.items())} if jar else {}), **({'Content-Type': 'application/x-www-form-urlencoded'} if form is not None else {}), **head}
        c.request('GET' if form is None else 'POST', u.path + (f'?{u.query}' if u.query else ''), None if form is None else urllib.parse.urlencode(form), h); r = c.getresponse(); r.text = r.read().decode(); r.to = r.getheader('Location'); c.close()
        for k, v in r.getheaders():
            if k.lower() == 'set-cookie' and jar is not None: name, _, rest = v.partition('='); jar[name] = rest.split(';')[0]
        return r
    def awake():
        try: return there(engine + '/realms/family/.well-known/openid-configuration').status == 200
        except OSError: return False
    try:
        if not ok(until(awake, 240), 'the engine answers', subprocess.run(['docker', 'logs', '--tail', '40', box], capture_output=True, text=True).stdout): sys.exit(1)
        m = Mail(program, t/'s.json'); ok(m.port > 0, 'the service starts', m.said) or sys.exit(1)
        def sign_in(who, password=word):
            b = Browser(m.port); jar = {}; r = b.go('/in?to=/inbox'); r = there(r.to, jar=jar); f = re.search(r'action="([^"]*login-actions/authenticate[^"]*)"', r.text)
            if not ok(f, 'the engine asks for the password', (r.status, r.to, r.text[:600])): return b, r
            r = there(html.unescape(f[1]), {'username': who, 'password': password, 'credentialId': ''}, jar)
            return b, b.go(r.to.removeprefix(MAIL)) if (r.to or '').startswith(MAIL + '/signed-in') else r
        a, r = sign_in('ada'); ok(r.status == 303 and r.to == '/inbox' and a.go('/api/me').j == {'name': 'Ada Reed', 'email': None, 'guide': 0}, 'somebody with the role signs in, and Mail knows the name', (r.status, r.text, m.said))
        for who, why in (('bob', 'without the role'), ('eve', 'with a role of the same name elsewhere')): b, r = sign_in(who); ok(r.status == 403 and 'no access' in r.text and b.go('/api/me').status == 401, f'nobody gets in {why}', (r.status, r.text))
        b, r = sign_in('ada', 'wrong'); ok(b.go('/api/me').status == 401, 'nor with a wrong password'); ok(pg.sql('select count(*) from people', 'mail') == '1', 'and nobody else is known')
        # The owner takes the role away. At the next sign-in, everything of that person is closed.
        token = json.loads(there(engine + '/realms/master/protocol/openid-connect/token', {'grant_type': 'password', 'client_id': 'admin-cli', 'username': 'boss', 'password': boss}).text)['access_token']; ask = lambda path: json.loads(there(engine + '/admin/realms/family' + path, Authorization=f'Bearer {token}').text)
        ada = ask('/users?username=ada')[0]['id']; app = ask(f'/clients?clientId={NAME}')[0]['id']; role = ask(f'/clients/{app}/roles/mailUser'); c = http.client.HTTPConnection('127.0.0.1', port, timeout=60); c.request('DELETE', f'/admin/realms/family/users/{ada}/role-mappings/clients/{app}', json.dumps([role]), {'Host': f'localhost:{port}', 'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}); ok(c.getresponse().status == 204, 'the owner takes the role away')
        ok(a.go('/api/me').status == 200, 'until the next sign-in, an open one goes on'); b, r = sign_in('ada'); ok(r.status == 403 and a.go('/api/me').status == 401, 'then it is over everywhere', (r.status, a.go('/api/me').status))
    finally:
        if m: m.end()
        subprocess.run(['docker', 'rm', '--force', box], capture_output=True); pg.stop()
    ok(not subprocess.run(['docker', 'ps', '--all', '--quiet', '--filter', f'name={box}'], capture_output=True, text=True).stdout, 'nothing is left')
print(f'signing in with the real engine: {net.done} checks, {net.bad} failed'); sys.exit(net.bad > 0)
