"""A second set of made-up messages, written after the rules, with other wording, layouts and languages.
Its first score says more than any later one. See docs/CODE-ENGINE.md. SPDX-License-Identifier: Apache-2.0"""
import random
from messages import looks, number, mixed, plain

CODES = {
 'English': [
  ('Finish logging in to Tallow and Pine', 'Hello Alex,\n\nSomeone (hopefully you) is trying to log in to your Tallow and Pine account. To continue, type this in:\n\n{c}\n\nCan\'t see the box? Ask for a new code. Codes last 20 minutes.\n\nTallow and Pine Ltd, Unit 7, 220 Dock Road, Bristol BS1 5TY\nCompany number 04829137'),
  ('Your Oar and Anchor code: {c}', 'You asked to log in at 9:41 AM on 24 December 2026. The code works once and expires after 30 minutes.'),
  ('Action needed', 'Dear customer,\nTo approve your new device, enter {c} as the one-time PIN when asked. Reference: a new laptop was used in Leeds.'),
  ('Reset your password', 'We got a request to reset the password for alex@reedfamily.example.\n\nYour password reset code is\n{c}\n\nTicket opened 12/24/2026.'),
  ('Email confirmation', 'Thanks for signing up. Confirmation code\n{c}\nPaste it into the app within 24 hours to verify your address.'),
  ('Two-factor authentication', '{c}\n\nis your two-factor code. Order updates and offers can be turned off in Settings.'),
 ],
 'German': [
  ('Login bei Waldpost', 'Hallo Alex,\n\num dich anzumelden, gib bitte diesen Code ein:\n\n{c}\n\nDer Code läuft in 5 Minuten ab.\nWaldpost AG, Am Markt 3, 80331 München'),
  ('Sicherheitsabfrage', 'Zur Bestätigung Ihrer Anmeldung verwenden Sie bitte den Sicherheitscode {c}.'),
 ],
 'French': [
  ('Vérifiez votre identité', 'Pour confirmer votre identité, entrez ce code de sécurité : {c}\nIl est valable 15 minutes. Service client : 01 23 45 67 89'),
 ],
 'Spanish': [
  ('Confirma tu correo', 'Gracias por registrarte. Escribe este código para verificar tu cuenta:\n\n{c}\n\nEl código vence en 1 hora.'),
 ],
 'Portuguese': [
  ('Confirme o seu e-mail', 'O seu código de confirmação é:\n{c}\nSe não foi você, ignore esta mensagem.'),
 ],
 'Italian': [
  ('Conferma il tuo indirizzo', 'Per completare la registrazione inserisci questo codice di verifica nell\'app: {c}. È valido per 30 minuti.'),
 ],
 'Danish': [
  ('Din engangskode', 'Hej Alex\n\nBrug koden {c} for at logge ind. Den udløber om 10 minutter.\n\nEngangskoden må ikke deles.'),
 ],
 'Norwegian': [
  ('Bekreft innloggingen', 'Hei!\n\nEngangskode: {c}\n\nKoden er gyldig i 5 minutter.'),
 ],
 'Finnish': [
  ('Vahvistuskoodi', 'Hei,\n\nvahvistuskoodisi on {c}. Se on voimassa 10 minuuttia.'),
 ],
 'Czech': [
  ('Ověřovací kód', 'Dobrý den,\n\nváš ověřovací kód je:\n\n{c}\n\nPlatí 10 minut.'),
 ],
 'Ukrainian': [
  ('Код підтвердження', 'Вітаємо!\n\nВаш код підтвердження: {c}\nВін діє 15 хвилин.'),
 ],
 'Vietnamese': [
  ('Mã xác minh của bạn', 'Xin chào,\n\nMã xác minh của bạn là {c}. Mã có hiệu lực trong 10 phút.'),
 ],
 'Indonesian': [
  ('Kode verifikasi Anda', 'Halo,\n\nKode verifikasi Anda adalah:\n\n{c}\n\nBerlaku selama 5 menit.'),
 ],
 'Hebrew': [
  ('קוד אימות', 'שלום,\n\nקוד האימות שלך הוא {c}.\nהקוד בתוקף ל-10 דקות.'),
 ],
 'Hindi': [
  ('आपका सत्यापन कोड', 'नमस्ते,\n\nआपका सत्यापन कोड है:\n\n{c}\n\nयह 10 मिनट तक मान्य है।'),
 ],
 'Japanese': [
  ('【灯台】ワンタイムパスワード', 'アレックス様\n\nワンタイムパスワード：{c}\n有効期限：2026年12月24日 13:52\n\nお問い合わせ：03-1234-5678'),
 ],
 'Chinese': [
  ('【灯塔】登入驗證', '親愛的用戶：\n\n驗證碼 {c}，請於 5 分鐘內輸入。客服電話 02-2345-6789。'),
 ],
 'Korean': [
  ('[등대] 보안 코드', '보안 코드: {c}\n\n이 코드는 5분 동안 유효합니다. 고객센터 1588-1234'),
 ],
 'Arabic': [
  ('تسجيل الدخول إلى حسابك', 'كلمة المرور لمرة واحدة هي {c}. لا تشاركها مع أحد.'),
 ],
}

OTHERS = [
 ('Your receipt from Tallow and Pine', 'Thanks for your purchase.\nReceipt {n8}\nVisa ending in 4829\nAuthorization code {n6}\nTotal £48.29'),
 ('Your library card', 'Your card number is {n8} and your account PIN is the last four digits of your phone number. Sign in at cedarlibrary.example.'),
 ('School newsletter', 'Dress code reminder: no jeans on Friday. Room 482913 is closed. Call 555-0142 with questions.'),
 ('Password expires soon', 'Your password expires in 14 days. Sign in to change it. Employee ID {n6}.'),
 ('Payment received', 'We received your payment of 482,913.00. Transaction ID {n10}. Log in to view it.'),
 ('Your ticket #{n6}', 'We are looking at your login problem. Please do not send us your verification code.\nTicket {n6}'),
 ('Survey', 'Tell us what you think. Survey code {x8}. It takes 5 minutes.'),
 ('Wi-Fi for guests', 'Network: Harbor Guest\nRoom: 4829\nCheck-out: 11:00'),
 ('Your boarding pass', 'Record locator {x6}\nSeat 12A\nBoarding 13:20\nAccess code for the lounge: {n4}'),
 ('Webinar tomorrow', 'Join the meeting at 10:00.\nWebinar ID: 812 345 678\nSecurity code: {n6}\nOr dial in: +1 512 555 0142'),
 ('API key created', 'A new key ending in {n4} was created in your account on 2026-12-24. If this was not you, sign in and remove it.'),
 ('Your code review', 'Alex asked for your review of change {n6}. The code is ready. Verify the build before merging.\n\n14 files, 4829 lines'),
 ('Rechnung', 'Rechnung {n8} vom 24.12.2026\nBetrag: 482,91 €\nMelden Sie sich in Ihrem Konto an, um sie anzusehen.\nTel. 030 1234567'),
 ('Facture disponible', 'Votre facture n° {n8} est disponible. Connectez-vous à votre compte.\nMontant : 48,29 €'),
 ('Paquete en camino', 'Número de seguimiento: {n10}\nCódigo postal 28013\nEntra en tu cuenta para verlo.'),
 ('予約確認', '予約番号：{n6}\n確認コード：{x6}\nチェックイン：2026年12月28日'),
 ('账单提醒', '您的账单金额为 4829 元，账号尾号 {n4}。请登录查看。'),
 ('Счёт на оплату', 'Счёт {n6} на сумму 4829 руб. Войдите в аккаунт, чтобы оплатить.'),
 ('Recovery codes', 'Your recovery codes changed. Keep them safe:\n\n{x8}\n{y8}\n{z8}\n\nYou can use each one once instead of a verification code.'),
 ('Happy birthday!', 'Alex turns 40 today. Cake at 18:30, 4829 Oak Lane, Austin, TX 78701. RSVP to 512-555-0142.'),
]

def make(seed=48291):
    r = random.Random(seed); out = []
    for language, list_ in CODES.items():
        for s, t in list_:
            for look, (shown, want) in looks(r).items(): out.append((f'{language}, {look}, {s[:22]}', s.replace('{c}', shown), t.replace('{c}', shown), want))
    for s, t in OTHERS:
        for _ in range(8):
            v = {'n4': plain(r, 4), 'n6': number(r, 6), 'n8': number(r, 8), 'n10': number(r, 10), 'x6': mixed(r, 6), 'x8': mixed(r, 8), 'y8': mixed(r, 8), 'z8': mixed(r, 8)}
            a, b = s, t
            for k, x in v.items(): a, b = a.replace('{' + k + '}', x), b.replace('{' + k + '}', x)
            out.append((f'nothing: {s}', a, b, None))
    return out
