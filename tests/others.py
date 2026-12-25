"""Messages written by other people: the sign-in emails of open-source projects, in every language they come in.
Their texts are not copied here. tests/fetch-others.sh downloads them at a fixed revision, and this file only reads them.
SPDX-License-Identifier: Apache-2.0"""
import html, json, random, re
from pathlib import Path
from messages import number

SEEN = ('keycloak', 'hanko', 'zitadel', 'appwrite', 'firefox', 'kratos', 'ghost', 'rocketchat', 'matrix', 'nextcloud', 'humhub', 'registration')    # The rules may be improved with these.
UNSEEN = ('emailauth', 'odoo', 'authentik', 'rallly', 'calcom', 'gitlab', 'documenso', 'moodle', 'wordpress', 'espocrm')    # Only for measuring. Never look at a single miss here and then change a rule.
UPPER = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
PACKS = ('moodle', 'wordpress')    # Only there after tests/fetch-packs.py.
READABLE = 'abcdefgijkmnopqrstwxyzABCDEFGHJKLMNPQRSTWXYZ23456789'; URLSAFE = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'    # What Nextcloud and Yii draw their codes from.
SAMPLE = {'user': 'Maya', 'project': 'Kiln', 'team': 'Potters', 'owner': 'Alex', 'phrase': 'Quiet river', 'agentClient': 'Firefox', 'agentDevice': 'Desktop', 'agentOs': 'Linux', 'b': '', '/b': '', 'date': 'December 24', 'year': '2026', 'time': '13:52:07',
    'device': 'Firefox on Linux', 'ipAddress': '203.0.113.57', 'country': 'Norway', 'type': 'CSV', 'size': '482913', 'domain': 'kiln.example', 'attempt': '3', 'error': 'timeout', 'redirect': 'https://kiln.example/r/482913', 'DisplayName': 'Maya Reed', 'PreferredLoginName': 'maya@kiln.example', 'Domain': 'northpass.example',
    'Username': 'maya', 'TempUsername': 'maya@4829135.kiln.example', 'ApplicationName': 'Kiln', 'Expiry': '5m0s', 'ServiceName': 'Kiln', 'TTL': '5', 'serviceName': 'Kiln', 'email': 'maya@kiln.example', 'numberRemaining': '2'}
def upper(r, n):
    while True:
        s = ''.join(r.choice(UPPER) for _ in range(n))
        if re.search('[A-Z]', s) and re.search('[0-9]', s): return s
def fill(t, **more): return re.sub(r'\{\{-?\s*\.?(/?\w+)\s*-?\}\}', lambda m: {**SAMPLE, **more}.get(m[1], ''), t)
def lines(*parts): return '\n\n'.join(p.strip() for p in parts if p and p.strip())

def keycloak(home, r):
    for p in sorted(home.glob('themes/src/main/resources*/theme/base/email/messages/messages_*.properties')):
        lang = p.stem.split('_', 1)[1]; d = {}
        for l in re.sub(r'\\\n\s*', '', p.read_text(encoding='utf-8')).split('\n'):
            if '=' in l and not l.startswith('#'): k, v = l.split('=', 1); d[k.strip()] = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m[1], 16)), v).replace('\\n', '\n').replace("''", "'")
        put = lambda k, *a: re.sub(r'\{(\d)(,[^}]*)?\}', lambda m: a[int(m[1])] if int(m[1]) < len(a) else '', d.get(k, ''))
        if 'emailVerificationBodyCode' in d:
            for c in (number(r, 6), upper(r, 8)): yield lang, 'verify', put('emailVerificationSubject'), put('emailVerificationBodyCode', c), c
        link = f'https://kiln.example/realms/main/login-actions/action-token?key=eyJ{upper(r, 40)}&tab_id={number(r, 6)}'
        for k, a in (('passwordReset', (link, '5', 'Kiln', '5 minutes')), ('emailVerification', (link, '5', 'Kiln', '5 minutes')), ('eventLoginError', ('24/12/2026, 13:52', '203.0.113.57')), ('eventUpdatePassword', ('24/12/2026, 13:52', '203.0.113.57')), ('executeActions', (link, '720', 'Kiln', 'Update password', '12 hours'))):
            if k + 'Body' in d: yield lang, k, put(k + 'Subject'), put(k + 'Body', *a), None

def hanko(home, r):
    import yaml
    for p in sorted(home.glob('backend/mail/locales/passcode.*.yaml')):
        lang = p.name.split('.')[1]; d = {k: v['other'] for k, v in yaml.safe_load(p.read_text(encoding='utf-8')).items() if isinstance(v, dict) and 'other' in v}
        for s, t in (('email_subject_login', 'login_text'), ('subject_login', 'login_text'), ('subject_email_verification', 'email_verification_text'), ('subject_recovery', 'recovery_text')):
            if s in d and t in d: c = number(r, 6); yield lang, s, fill(d[s], Code=c), lines(d[t], c, fill(d.get('ttl_text', ''))), c; c = number(r, 6); yield lang, t + ', only in the text', 'Kiln', lines(d[t], c, fill(d.get('ttl_text', ''))), c
        for s, t in (('subject_email_login_attempted', 'email_login_attempted_text'), ('subject_email_registration_attempted', 'email_registration_attempted_text')):
            if s in d and t in d: yield lang, s, fill(d[s]), fill(d[t]), None

def zitadel(home, r):
    import yaml
    for p in sorted(home.glob('internal/notification/static/i18n/*.yaml')):
        for name, v in yaml.safe_load(p.read_text(encoding='utf-8')).items():
            if not isinstance(v, dict) or 'Text' not in v: continue
            has = re.search(r'\{\{\s*\.(Code|OTP)', v['Text']); c = (number(r, 8) if has[1] == 'OTP' else upper(r, 6)) if has else ''
            f = lambda k: re.sub(r'<[^>]+>', '', html.unescape(fill(v.get(k) or '', Code=c, OTP=c)).replace('<br>', '\n')); yield p.stem, name, f('Subject'), lines(f('Greeting'), f('Text'), f('ButtonText')), c or None

def appwrite(home, r):
    for p in sorted(home.glob('app/config/locale/translations/*.json')):
        d = json.loads(p.read_text(encoding='utf-8')); f = lambda k, c='': fill(d.get(k, ''), otp=c)
        for g in ('otpSession', 'otpVerification', 'otpRecovery', 'mfaChallenge'):
            k = f'emails.{g}.'
            if k + 'description' not in d or k + 'subject' not in d: continue
            for hidden in (False, True):
                c = number(r, 6); yield p.stem, g + (', with the hidden preview' if hidden else ''), f(k + 'subject'), lines(f(k + 'preview', c) if hidden else '', f(k + 'heading'), f(k + 'hello'), f(k + 'description'), c, f(k + 'clientInfo'), f(k + 'thanks') + '\n' + f(k + 'signature'), f(k + 'securityPhrase')), c
        for g in ('verification', 'magicSession', 'sessionAlert', 'recovery', 'dataExport.success', 'dataExport.failure', 'invitation', 'certificate'):
            k = f'emails.{g}.'
            if k + 'subject' in d and (k + 'body' in d or k + 'optionUrl' in d): yield p.stem, g, f(k + 'subject'), lines(*(f(k + x) for x in ('hello', 'body', 'optionButton', 'optionUrl', 'listDevice', 'listIpAddress', 'listCountry', 'clientInfo', 'securityPhrase', 'footer', 'thanks', 'signature')), 'https://kiln.example/v1/verify?userId=' + number(r, 8) + '&secret=' + upper(r, 32)), None

def firefox(home, r):
    CODES = {'login': ('verifyLoginCode-subject-line-3', ['verifyLoginCode-title-2', 'verifyLoginCode-safe', 'verifyLoginCode-prompt-3', None, 'verifyLoginCode-expiry-notice']), 'account': ('verifyShortCode-subject-4', ['verifyShortCode-title-3', 'verifyShortCode-title-subtext-2', 'verifyShortCode-prompt-3', None, 'verifyShortCode-expiry-notice']),
        'second address': ('verifySecondaryCode-subject-2', ['verifySecondaryCode-title-2', 'verifySecondaryCode-explainer-2', 'verifySecondaryCode-prompt-2', None, 'verifySecondaryCode-expiry-notice-2']), 'unblock': ('unblockCode-subject-2', ['unblockCode-title', 'unblockCode-prompt', None, 'unblockCode-report-plaintext']), 'password': ('password-forgot-otp-subject-2', ['password-forgot-otp-code-2', None])}
    for p in sorted(home.glob('locale/*/emails.ftl')):
        lang = p.parent.name; d = {m[1]: re.sub(r'\n +', '\n', m[2]).strip() for m in re.finditer(r'^([\w-]+) =(.*(?:\n[ ]+.*)*)', p.read_text(encoding='utf-8'), re.M)}
        def f(k, c=''): t = re.sub(r'\{ *\$(code|unblockCode) *\}', c, d[k]); t = re.sub(r'\{ *\$(\w+) *\}', lambda m: SAMPLE.get(m[1], '7'), t); return re.sub(r'\{ *-[\w-]+(\([^)]*\))? *\}', 'Mozilla', re.sub(r'<[^>]+>', '', t))
        plain = lambda k: k in d and '->' not in d[k]
        for g, (s, body) in CODES.items():
            if all(plain(k) for k in [s, *filter(None, body)]):
                c = upper(r, 8) if g == 'unblock' else number(r, 6); yield lang, g, f(s, c), lines(*(f(k) if k else c for k in body)), c
                c = upper(r, 8) if g == 'unblock' else number(r, 6); yield lang, g + ', only in the text', 'Mozilla', lines(*(f(k) if k else c for k in body)), c
        for g in ('postSigninRecoveryCode', 'postConsumeRecoveryCode', 'postNewRecoveryCodes', 'newDeviceLogin', 'passwordChanged', 'postAddTwoStepAuthentication', 'postVerifySecondary', 'lowRecoveryCodes'):
            keys = [k for k in d if k.startswith(g + '-') and plain(k)]
            if len(keys) > 2: yield lang, g, f(next((k for k in keys if 'subject' in k), keys[0])), lines(*(f(k) for k in keys if 'subject' not in k), 'Firefox, Linux\n203.0.113.57\n13:52 (UTC), 24.12.2026'), None

def kratos(home, r):
    base = home/'courier/template/courier/builtin/templates'
    for p in sorted(base.glob('**/*body*.gotmpl')):
        if 'test_stub' in str(p) or p.name == 'email.body.gotmpl': continue
        raw = p.read_text(encoding='utf-8'); s = p.parent/'email.subject.gotmpl'; subject = s.read_text(encoding='utf-8') if s.exists() and 'email' in p.name else ''
        var = re.search(r'\{\{-?\s*\.(\w*Code|OTP)\b', raw); c = number(r, 6) if var else ''; at = 'kiln.example/self-service/recovery?flow=' + number(r, 8)
        f = lambda t: fill(t, **({var[1]: c} if var else {}), ExpiresInMinutes='15', To='maya@kiln.example', RecoveryURL='https://' + at, VerificationURL='https://' + at, RequestURLDomain='northpass.example')
        yield 'en', str(p.parent.relative_to(base)) + ' ' + p.name.split('.')[0], f(subject), f(raw).strip(), c or None

def braces(t, **more): return re.sub(r'\{(\w+)\}', lambda m: {**SAMPLE, 'siteTitle': 'Kiln', 'cloud': 'kiln.example', **more}.get(m[1], '7'), t)

def ghost(home, r):
    LINK = 'https://kiln.example/members/?token='
    for p in sorted(home.glob('packages/i18n/locales/*/ghost.json')):
        d = json.loads(p.read_text(encoding='utf-8')); g = lambda k, **m: braces(d[k], **m); has = lambda *ks: all(d.get(k) for k in ks); lang = p.parent.name
        k = ('Sign in to {siteTitle} with code {otc}', "Welcome back! Here's your code to sign in to {siteTitle}", 'Or, skip the code and sign in directly')
        if has(*k): c = number(r, 6); yield lang, 'code in the subject', g(k[0], otc=c), lines(g(k[1]), c, g(k[2]), LINK + upper(r, 32)), c
        k = ('Your verification code for {siteTitle}', 'For security verification, enter the code below to sign in to {siteTitle}:')
        if has(*k): c = number(r, 6); yield lang, 'code below', g(k[0]), lines(g(k[1]), c), c
        k = 'Welcome back to {siteTitle}! Your verification code is {otc}.'
        if has(k): c = number(r, 6); yield lang, 'in a sentence', 'Kiln', g(k, otc=c), c
        for s, *body in (('Complete your sign up to {siteTitle}!', 'Tap the link below to complete the signup process for {siteTitle}, and be automatically signed in:', 'For your security, the link will expire in 24 hours time.'), ('Confirm your email address', 'Please confirm your email address with this link:'), ('Confirm your subscription to {siteTitle}', "You're one tap away from subscribing to {siteTitle} — please confirm your email address with this link:"), ('Kiln', 'Your subscription will expire on {date}.')):
            if has(*(x for x in (s, *body) if x != 'Kiln')): yield lang, s, g(s) if s != 'Kiln' else s, lines(*(g(x, date='24.12.2026') for x in body), LINK + number(r, 8) + '&uuid=' + number(r, 6)), None

def rocketchat(home, r):
    for p in sorted(home.glob('packages/i18n/src/locales/*.i18n.json')):
        d = json.loads(p.read_text(encoding='utf-8')); k = ('Here_is_your_authentication_code', 'Do_not_provide_this_code_to_anyone', 'If_you_didnt_try_to_login_in_your_account_please_ignore_this_email')
        if all(d.get(x) for x in k[:1]): c = number(r, 6); yield p.name.split('.')[0], 'code', d.get('Authentication_code') or 'Kiln', lines(d[k[0]], c, *(d.get(x, '') for x in k[1:])), c

def matrix(home, r):
    for p in sorted(home.glob('translations/*.json')):
        e = json.loads(p.read_text(encoding='utf-8')).get('mas', {}).get('emails', {}); v, q = e.get('verify', {}), e.get('recovery', {})
        f = lambda t, c='': re.sub(r'%\((\w+)\)s', lambda m: {'code': c, 'username': 'maya', 'server_name': 'kiln.example', 'mxid': '@maya:kiln.example'}[m[1]], t)
        if 'subject' in v and 'body_text' in v:
            c = number(r, 6); yield p.stem, 'code in the subject', f(v['subject'], c), lines(f(e.get('greeting', '')), f(v['body_text'], c)), c
            c = number(r, 6); yield p.stem, 'only in the text', 'Kiln', lines(f(e.get('greeting', '')), f(v['body_text'], c)), c
        if 'subject' in q and 'headline' in q: yield p.stem, 'recovery', f(q['subject']), lines(*(f(q.get(x, '')) for x in ('headline', 'copy_link')), 'https://kiln.example/recover?ticket=' + number(r, 8), f(q.get('you_can_ignore', ''))), None

def nextcloud(home, r):
    for p in sorted(home.glob('l10n/*.json')):
        d = json.loads(p.read_text(encoding='utf-8'))['translations']; k = ('Login attempt for %s', 'Your two-factor authentication code for {cloud} is:', 'The code is valid for {validity} minutes.')
        if d.get(k[1]):
            for s in dict.fromkeys((d.get(k[0], 'Kiln').replace('%s', 'maya @ kiln.example'), 'Kiln')): c = number(r, 6); yield p.stem, 'code' if s != 'Kiln' else 'code, plain subject', s, lines(braces(d[k[1]]), c, braces(d.get(k[2], ''), validity='10')), c

# Below here, a missing translation shows in English, as in the real product. A language counts only when the sentence with the code is translated.
def tongues(home, pattern, read, key, english, name=lambda p: p.stem):
    """English once, then every language whose own words introduce the code."""
    yield 'en', english
    for p in sorted(home.glob(pattern)):
        d = {k: v for k, v in read(p).items() if isinstance(v, str) and v.strip()}
        if d.get(key) and d[key].strip() != english[key].strip(): yield name(p), {**english, **d}
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def bare(t): return re.sub(r'\n[ \t]*(\n[ \t]*)+', '\n\n', re.sub(r'(?m)^[ \t]+', '', html.unescape(re.sub(r'<[^>]+>', '', t)))).strip()
def po(p, only=("",)):
    """The finished translations of a .po file. Those marked as unsure are left out. `only` skips everything without one of these words."""
    d = {}
    for part in re.split(r'\n\s*\n', p.read_text(encoding='utf-8')):
        if not any(x in part for x in only) or re.search(r'^#,.*fuzzy', part, re.M) or 'msgid_plural' in part: continue
        got = {k: ''.join(json.loads(x) for x in re.findall(r'^"(?:[^"\\]|\\.)*"', '\n'.join(v), re.M)) for k, v in ((m[1], [m[2], m[3]]) for m in re.finditer(r'^(msgid|msgstr) (".*")((?:\n".*")*)', part, re.M))}
        if got.get('msgid') and got.get('msgstr'): d[got['msgid']] = got['msgstr']
    return d

def emailauth(home, r):
    k = 'emailauth-email-'; a = 'emailauth-accountrecovery-'
    def f(t, *v):
        t = re.sub(r'\{\{PLURAL:[^|}]*\|(?:[^|}]*\|)*([^|}]*)\}\}', r'\1', t, flags=re.I); t = re.sub(r'\{\{GENDER:[^|}]*\|([^|}]*)[^}]*\}\}', r'\1', t, flags=re.I)
        return re.sub(r'\$(\d)', lambda m: v[int(m[1]) - 1] if int(m[1]) <= len(v) else '', re.sub(r'\{\{SITENAME\}\}', 'Kiln', re.sub(r'\{\{GRAMMAR:[^|}]*\|((?:\{\{\w+\}\}|[^{}])*)\}\}', r'\1', t, flags=re.I)))
    for lang, d in tongues(home, 'i18n/[!q]*.json', load, k + 'body-code-text', load(home/'i18n/en.json')):
        c = number(r, 6); yield lang, 'code', f(d[k + 'subject'], 'Kiln'), lines(f(d[k + 'body-intro'], 'Maya', 'Kiln'), d[k + 'body-code-text'], c, f(d[k + 'body-warning'], '10 min'), '\n'.join((d[k + 'body-attack-heading'], d[k + 'body-attack-p1'], d[k + 'body-attack-p2'])), f(d[k + 'body-help-text'], 'https://kiln.example/help/482913')), c
        yield lang, 'recovery', f(d[a + 'confirmation-subject']), f(d[a + 'confirmation-body'], 'Maya', '24 h', 'https://kiln.example/recover/' + number(r, 8)), None

def odoo(home, r):
    base = home/'addons/auth_totp_mail/i18n'; source = {m: m for m in re.findall(r'^msgid ((?:".*"\n)+)msgstr', next(base.glob('*.pot')).read_text(encoding='utf-8'), re.M)}
    english = {(k := ''.join(json.loads(x) for x in s.strip().split('\n'))): k for s in source}; body = next(k for k in english if '_get_totp_mail_code' in k); invite = next(k for k in english if 'get_totp_invite_url' in k and k != body)
    def f(t, c=''):
        t = re.sub(r'<t t-set="[^"]*"[^>]*>[^<]*</t>', '', t)
        for k, v in (('partner_id.name', 'Maya'), ('user.name', 'Alex'), ("'location'", 'Oslo, Norway'), ("'device'", 'Linux'), ("'browser'", 'Firefox 146'), ("'ip'", '203.0.113.57'), ('"expiration"', '1 h')): t = re.sub(r'<t t-out="[^>]*' + k.strip('"') + r'[^>]*></t>', v, t)
        return bare(re.sub(r'<br\s*/?>', '\n', re.sub(r'<span t-out="code"[^>]*></span>', c, t)))
    for lang, d in tongues(home, 'addons/auth_totp_mail/i18n/*.po', po, body, english):
        c = number(r, 6); yield lang, 'code', d['Your two-factor authentication code'], f(d[body], c), c
        yield lang, 'invitation', d['Invitation to activate two-factor authentication on your Odoo account'], f(d[invite]), None

def authentik(home, r):
    head, low, asked, unasked = '\nEmail MFA code\n', '\nIf you did not request this code, please ignore this email. The code above is valid for %(expires)s.\n', '\nYou recently requested to change your password for your authentik account. Use the link below to set a new password.\n', '\nIf you did not request a password change, please ignore this email. The link above is valid for %(expires)s.\n'
    english = {k: k for k in ('authentik Sign-in code', 'Hi %(username)s,', head, low, asked, unasked)}; f = lambda t: t.replace('%(username)s', 'maya').replace('%(expires)s', '30 min')
    for lang, d in tongues(home, 'locale/*/LC_MESSAGES/django.po', po, head, english, lambda p: p.parent.parent.name):
        c = number(r, 6); yield lang, 'code', d['authentik Sign-in code'], f"{f(d['Hi %(username)s,'])}\n\n{d[head]}\n{c}\n{f(d[low])}\n\n-- \nPowered by goauthentik.io.\n", c
        yield lang, 'password', 'authentik', f"{f(d['Hi %(username)s,'])}\n{d[asked]}\nhttps://kiln.example/if/flow/recovery/?flow_token={upper(r, 32)}\n{f(d[unasked])}\n\n-- \nPowered by goauthentik.io.\n", None

def rallly(home, r):
    f = lambda t, c='': braces(re.sub(r'<domain ?/>', 'kiln.example', re.sub(r'</?[a-z0-9]+>', '', t)), code=c, supportEmail='help@kiln.example', title='Pottery night')
    base = 'packages/emails/locales/'; english = load(home/base/'en/emails.json')
    for lang, d in tongues(home, base + '*/emails.json', load, 'register_text', english, lambda p: p.parent.name):
        for g, foot in (('register', 'login_content2'), ('changeEmail', 'changeEmail_content2')):
            if lang != 'en' and d[g + '_text'] == english[g + '_text']: continue
            c = number(r, 6); yield lang, g, f(d[g + '_subject']), lines(f(d[g + '_preview'], c), f(d[g + '_heading']), f(d[g + '_text']), c, f(d[g + '_codeValid']), f(d[foot])), c
        yield lang, 'password', f(d['resetPassword_subject']), lines(*(f(d['resetPassword_' + x]) for x in ('preview', 'heading', 'content', 'button', 'content2')), 'https://kiln.example/reset-password?token=' + upper(r, 32)), None
        yield lang, 'poll', f(d['newPoll_subject']), lines(*(f(d['newPoll_' + x]) for x in ('preview', 'heading', 'content', 'button')), 'https://kiln.example/invite/' + number(r, 8)), None

def humhub(home, r):
    k = ('Your login verification code', 'Hello {displayName}!', 'Your account is secured by a two-factor authentication system. Please use the following code to proceed.', 'Date and time:', 'Code:')
    q = lambda s: re.sub(r"\\(['\\])", r'\1', s); php = lambda p: {q(m[1]): q(m[2]) for m in re.finditer(r"'((?:[^'\\]|\\.)*)'\s*=>\s*'((?:[^'\\]|\\.)*)'", p.read_text(encoding='utf-8'))}
    for lang, d in tongues(home, 'messages/*/base.php', php, k[2], {x: x for x in k}, lambda p: p.parent.name):
        c = ''.join(r.choice(URLSAFE) for _ in range(6)); yield lang, 'code', d[k[0]], lines(braces(d[k[1]], displayName='Maya Reed'), d[k[2]], f'{d[k[3]]} 24.12.2026 - 13:52', f'{d[k[4]]} {c}'), c

def registration(home, r):
    k = ('Verify your %s registration request', 'Registration', 'Email address verified, you can now complete your registration.', 'Click the button below to continue.', 'Verification code: %s', 'Continue registration')
    for lang, d in tongues(home, 'l10n/*.json', lambda p: load(p)['translations'], k[4], {x: x for x in k}):
        c = ''.join(r.choice(READABLE) for _ in range(10)); yield lang, 'code', d[k[0]].replace('%s', 'Kiln'), lines(d[k[1]], d[k[2]] + ' ' + d[k[3]], d[k[4]].replace('%s', c), d[k[5]] + ': https://kiln.example/apps/registration/verify/' + upper(r, 32)), c

def calcom(home, r):
    base = 'packages/i18n/locales/'; f = lambda t: fill(t, appName='Kiln', companyName='Kiln', name='Maya')
    for lang, d in tongues(home, base + '*/common.json', load, 'verify_email_by_code_email_body', load(home/base/'en/common.json'), lambda p: p.parent.name):
        for s in ('verify_email_subject', 'verify_email_subject_verifying_email'):
            c = number(r, 6); yield lang, s, f(d[s]), lines(f(d['verify_email_email_header']), f(d['hi_user_name']) + '!', f(d['verify_email_by_code_email_body']), c, f(d['happy_scheduling']) + '\n' + f(d['the_calcom_team'])), c
        yield lang, 'link', f(d['verify_email_subject']), lines(f(d['verify_email_email_header']), f(d['hi_user_name']) + '!', f(d['verify_email_email_body']), 'https://kiln.example/api/auth/verify-email?token=' + upper(r, 32)), None
        yield lang, 'password', f(d['reset_password_subject']), lines(f(d['someone_requested_password_reset']), 'https://kiln.example/auth/forgot-password/' + number(r, 8), f(d['password_reset_instructions'])), None

def gitlab(home, r):
    w = 'IdentityVerification|'; k = [w + x for x in ('Verify your identity', 'Help us protect your account', 'Before you sign in, we need to verify your identity. Enter the following code on the sign-in page.', 'If you have not recently tried to sign into GitLab, we recommend changing your password and setting up Two-Factor Authentication to keep your account safe.', 'Your verification code expires after %{expires_in_minutes} minutes.')]
    for lang, d in tongues(home, 'locale/*/gitlab.po', lambda p: po(p, (w,)), k[2], {x: x for x in k}, lambda p: p.parent.name):
        f = lambda x: d[x].removeprefix(w).replace('%{expires_in_minutes}', '60'); c = number(r, 6); yield lang, 'code', f(k[0]), lines(f(k[1]), f(k[2]), c, f(k[3]) + '\n' + f(k[4])), c

def documenso(home, r):
    k = ('Your two-factor authentication code', 'Your verification code is {code}', 'Verification Code Required', 'Hi {userName}, you need to enter a verification code to complete the document "{documentTitle}".', 'Your verification code:', '{expiresInMinutes, plural, one {This code will expire in # minute.} other {This code will expire in # minutes.}}', "If you didn't request this verification code, you can safely ignore this email.")
    for lang, d in tongues(home, 'packages/lib/translations/*/web.po', lambda p: po(p, ('erification code', 'erification Code', 'This code will', 'two-factor authentication code')), k[4], {x: x for x in k}, lambda p: p.parent.name):
        c = number(r, 6); last = re.search(r'other \{([^}]*)\}', d[k[5]]); f = lambda x: braces(d[x], code=c, userName='Maya', documentTitle='Studio lease')
        yield lang, 'code', d[k[0]], lines(f(k[1]), f(k[2]), f(k[3]), f(k[4]), c, last[1].replace('#', '10') if last else '', f(k[6])), c

def moodle(home, r):
    def read(p): return {m[1]: re.sub(r"\\(['\\])", r'\1', m[2]) for m in re.finditer(r"^\$string\['([^']+)'\]\s*=\s*'((?:[^'\\]|\\.)*)';", p.read_text(encoding='utf-8'), re.M | re.S)}
    english = read(home/'en.php') if (home/'en.php').exists() else MOODLE
    for lang, d in tongues(home, '*.php', read, 'email:message', english):
        c = number(r, 6); f = lambda k, a='': bare(re.sub(r'\{\$a(?:->(\w+))?\}', lambda m: {'sitename': 'Kiln', 'siteurl': 'https://kiln.example'}.get(m[1], a), d[k]))
        yield lang, 'code', f('email:subject'), lines(f('email:greeting', 'Maya'), f('email:message'), c, f('email:validity', '30 min') + '\n' + f('email:loginlink', f('email:link')), f('email:revokelink', f('email:stoploginlink')), f('email:ipinfo'), f('email:originatingip', '203.0.113.57'), f('email:geoinfo') + ' Oslo, Norway', f('email:uadescription'), 'Mozilla/5.0 (X11; Linux x86_64; rv:146.0) Gecko/20100101 Firefox/146.0'), c

def wordpress(home, r):
    k = ('[%1$s] Login confirmation code: %2$s', 'Please complete the login by entering the verification code below:', 'This code will expire in %d minutes.', "A user from IP address %1$s has successfully authenticated as %2$s. If this wasn't you, please change your password.")
    for lang, d in tongues(home, '*.po', po, k[1], {x: x for x in k}):
        c = number(r, 8); f = lambda x, *v: re.sub(r'%(?:(\d)\$)?[sd]', lambda m: v[int(m[1] or 1) - 1], d[x]); yield lang, 'code', f(k[0], 'Kiln', c), lines(d[k[1]], c, f(k[2], '15'), f(k[3], '203.0.113.57', 'maya')), c

def espocrm(home, r):
    base = home/'application/Espo/Resources/templates/twoFactorCode'; read = lambda p: {'body': p.read_text(encoding='utf-8'), 'subject': (p.parent/'subject.tpl').read_text(encoding='utf-8')}
    for lang, d in tongues(base, '*/body.tpl', read, 'body', read(base/'en_US/body.tpl'), lambda p: p.parent.name): c = number(r, 7); yield lang, 'code', d['subject'].strip(), bare(fill(d['body'], code=c)), c

MOODLE = {'email:greeting': 'Hello {$a} &#128075;', 'email:message': "Here's your verification code for {$a->sitename} ({$a->siteurl}).", 'email:subject': "Here's your verification code", 'email:validity': 'The code can only be used once and is valid for {$a}.', 'email:loginlink': "Or, if you're on the same device, use this {$a}.", 'email:link': 'verification link', 'email:revokelink': "If this wasn't you, you can {$a}.", 'email:stoploginlink': 'stop this login attempt', 'email:ipinfo': 'Login request details:', 'email:originatingip': "This login request was made from '{$a}'", 'email:geoinfo': 'This request appears to have originated from approximately:', 'email:uadescription': 'Browser identity for this request:'}    # Moodle's packs hold no English.

def make(home, names, seed=241226):
    return {n: [m for m in globals()[n](Path(home)/n, random.Random(seed)) if m[3]] for n in names}
