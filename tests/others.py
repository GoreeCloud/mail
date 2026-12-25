"""Messages written by other people: the sign-in emails of open-source projects, in every language they come in.
Their texts are not copied here. tests/fetch-others.sh downloads them at a fixed revision, and this file only reads them.
SPDX-License-Identifier: Apache-2.0"""
import html, json, random, re
from pathlib import Path
from messages import number

SEEN = ('keycloak', 'hanko', 'zitadel', 'appwrite', 'firefox', 'kratos', 'ghost', 'rocketchat', 'matrix', 'nextcloud')    # The rules may be improved with these.
UNSEEN = ()    # Only for measuring. Never look at a single miss here and then change a rule.
UPPER = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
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

def make(home, names, seed=241226):
    return {n: [m for m in globals()[n](Path(home)/n, random.Random(seed)) if m[3]] for n in names}
