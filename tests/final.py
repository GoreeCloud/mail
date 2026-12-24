"""The last set of made-up messages, written after the rules were finished. The rules were not changed for it. SPDX-License-Identifier: Apache-2.0"""
import random
from messages import looks, number, mixed, plain

CODES = {
 'English': [
  ('Quick check', 'Hi there,\n\nBefore we let you in, please confirm this sign-in with the six characters below.\n\n{c}\n\nNot you? Tell us at once.'),
  ('Harbor Credit Union alert', 'HARBOR: Use {c} to complete your login. Code expires in 5 min. Reply STOP to opt out.'),
  ('Your recovery email', 'You added this address as a recovery email for maya@reedfamily.example. Verification code: {c}\nAccount created 2019.'),
  ('Your magic link and code', 'Click https://kiln.example/in?t=88213 to log in, or type the code {c} by hand.\nBoth stop working at 14:30.'),
 ],
 'German': [('Neues Gerät', 'Neue Anmeldung aus Köln am 24.12.2026 um 13:52 Uhr. Mit dem Code {c} bestätigen Sie dieses Gerät.')],
 'French': [('Double authentification', 'Bonjour,\n\n{c} est votre code de vérification Phare.\nNe le communiquez jamais.')],
 'Spanish': [('Acceso a Faro', 'Hola, Maya. Introduce el código {c} en la aplicación para acceder a tu cuenta. Vence en 5 minutos.')],
 'Portuguese': [('Redefinir senha', 'Para redefinir sua senha, digite o código:\n\n{c}\n\nVálido por 1 hora.')],
 'Italian': [('Nuovo accesso', 'Per accedere al tuo account usa questo codice: {c}. Scade tra 5 minuti.')],
 'Dutch': [('Nieuwe aanmelding', 'Je beveiligingscode voor Waterkant: {c}\nDeel deze nooit.')],
 'Polish': [('Potwierdź adres', 'Aby potwierdzić adres e-mail, wpisz kod:\n\n{c}\n\nZespół Latarnia')],
 'Norwegian': [('Sikkerhetskode', 'Din sikkerhetskode er {c}. Den utløper om 10 minutter.')],
 'Russian': [('Подтвердите вход', 'Чтобы войти в аккаунт, введите код {c}. Если это не вы, смените пароль.')],
 'Japanese': [('ログインの確認', 'ログインを完了するには、以下のコードを入力してください。\n\n{c}\n\nこのコードの有効期限は10分です。')],
 'Chinese': [('验证您的邮箱', '您好！请在页面中输入以下验证码完成注册：\n{c}\n验证码30分钟内有效。')],
 'Korean': [('이메일 인증', '회원가입을 완료하려면 인증코드 {c}를 입력하세요.')],
}
OTHERS = [
 ('Your card payment', 'Paid £48.29 at Tallow and Pine. Approval code {n6}. Card ending 4829. Sign in to your account to see it.'),
 ('Members save more', 'Sign in and use code {x8} for 15% off. Ends Sunday.'),
 ('Your password manager report', '4829 passwords checked, 12 weak. Log in to fix them. Report {n8}.'),
 ('Parking confirmed', 'Bay 482, exit code {n4}, until 18:30 on 24 December 2026.'),
 ('Security patch released', 'Version 48.2913 fixes CVE-2026-48291. Update your account server today. Ticket {n6}.'),
 ('Gym membership', 'Member number {n8}. Your first class is at 07:15 on 28/12/2026. Log in to book.'),
 ('Ihr Paket', 'Abholcode {n6}. Packstation 482, 80331 München. Bis 28.12.2026.'),
 ('Tu factura', 'Factura {n8} de 48,29 €. Entra en tu cuenta para descargarla.'),
 ('Reçu', 'Reçu n° {n6}. Total 48,29 €. Merci de votre visite au 12 rue des Lilas, 75011 Paris.'),
 ('新着のお知らせ', 'お客様番号 {n8} の明細を公開しました。ログインしてご覧ください。'),
 ('Two of us forgot', 'Alex, was the alarm code {n4} or {m4}? Call me, 512-555-0142.'),
 ('Verify your meter', 'Please verify the reading {n6} from 24 December before Friday.'),
]
def make(seed=60517):
    r = random.Random(seed); out = []
    for language, list_ in CODES.items():
        for s, t in list_:
            for look, (shown, want) in looks(r).items(): out.append((f'{language}, {look}, {s[:22]}', s, t.replace('{c}', shown), want))
    for s, t in OTHERS:
        for _ in range(8):
            for k, x in {'n4': plain(r, 4), 'm4': plain(r, 4), 'n6': number(r, 6), 'n8': number(r, 8), 'x8': mixed(r, 8)}.items(): u = (u if k != 'n4' else t).replace('{' + k + '}', x)
            out.append((f'nothing: {s}', s, u, None))
    return out
