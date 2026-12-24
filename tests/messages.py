"""Made-up messages for the code engine. Every name, address and number is invented, and domains end in .example.

`{c}` is where the code goes. A message without a right answer must give no code at all.
SPDX-License-Identifier: Apache-2.0"""
import random

# Messages with a code, by language: (subject, text).
CODES = {
 'English': [
  ('Your sign-in code', 'Hi,\n\nUse this code to finish signing in:\n\n{c}\n\nIt works for 10 minutes. If you did not try to sign in, ignore this message.'),
  ('{c} is your verification code', 'Enter it on the page you have open.\nNever share this code with anyone.'),
  ('Confirm it is you', 'Your one-time passcode is {c}. It expires in 5 minutes. We will never call and ask you for it.'),
  ('Verify your email address', 'Welcome!\n\nPlease enter the verification code below to finish creating your account.\n\n    {c}\n\nThis code expires in 1 hour.\n\nNorthpass, 4821 Maple Street, Austin, TX 78701\n© 2026 Northpass. All rights reserved.'),
  ('New device sign-in', 'We noticed a sign-in from Firefox on Linux on December 24, 2026 at 13:52.\nSecurity code: {c}\nIf this was not you, call us at (512) 555-0142.'),
  ('Your login code for Lantern', 'Login code: {c}. Do not give this code to anyone, even if they say they are from Lantern!'),
 ],
 'German': [
  ('Ihr Bestätigungscode', 'Guten Tag,\n\nIhr Bestätigungscode lautet:\n\n{c}\n\nEr ist 10 Minuten gültig.'),
  ('Anmeldung bei Nordlicht', 'Ihr Einmalcode für die Anmeldung ist {c}. Geben Sie ihn an niemanden weiter.\n\nNordlicht GmbH, Hauptstraße 12, 10115 Berlin'),
  ('{c} ist dein Sicherheitscode', 'Dein Sicherheitscode läuft in 15 Minuten ab.'),
 ],
 'French': [
  ('Votre code de vérification', 'Bonjour,\n\nVoici votre code de vérification :\n\n{c}\n\nIl expire dans 10 minutes.'),
  ('Connexion à votre compte', 'Votre code de connexion est {c}. Ne le partagez avec personne.\n\n12 rue des Lilas, 75011 Paris'),
  ('Code à usage unique', 'Saisissez le code à usage unique {c} pour continuer.'),
 ],
 'Spanish': [
  ('Tu código de verificación', 'Hola:\n\nTu código de verificación es:\n\n{c}\n\nCaduca en 10 minutos.'),
  ('Inicio de sesión nuevo', 'Usa el código de seguridad {c} para iniciar sesión. No lo compartas.'),
  ('{c} es tu código de acceso', 'Introdúcelo en la página que tienes abierta.'),
 ],
 'Portuguese': [
  ('Seu código de verificação', 'Olá,\n\nSeu código de verificação é {c}.\n\nEle expira em 10 minutos.'),
  ('Entrar na sua conta', 'Use o código de segurança abaixo:\n\n{c}\n\nNão compartilhe este código.'),
 ],
 'Italian': [
  ('Il tuo codice di verifica', 'Ciao,\n\nil tuo codice di verifica è:\n\n{c}\n\nScade tra 10 minuti.'),
  ('Accesso al tuo account', 'Inserisci il codice monouso {c} per accedere.'),
 ],
 'Dutch': [
  ('Je verificatiecode', 'Hallo,\n\nJe verificatiecode is {c}. De code is 10 minuten geldig.'),
  ('Inloggen bij Waterkant', 'Gebruik deze eenmalige code om in te loggen:\n\n{c}'),
 ],
 'Polish': [
  ('Twój kod weryfikacyjny', 'Dzień dobry,\n\nTwój kod weryfikacyjny to: {c}\n\nKod jest ważny przez 10 minut.'),
  ('Logowanie do konta', 'Jednorazowy kod do logowania:\n\n{c}\n\nNikomu go nie podawaj.'),
 ],
 'Swedish': [
  ('Din verifieringskod', 'Hej!\n\nDin verifieringskod är {c}. Den gäller i 10 minuter.'),
  ('Logga in på Fyren', 'Ange engångskoden:\n\n{c}'),
 ],
 'Turkish': [
  ('Doğrulama kodunuz', 'Merhaba,\n\nDoğrulama kodunuz: {c}\n\nKod 10 dakika geçerlidir.'),
  ('Hesabınıza giriş', 'Tek kullanımlık şifreniz {c}. Kimseyle paylaşmayın.'),
 ],
 'Russian': [
  ('Код подтверждения', 'Здравствуйте!\n\nВаш код подтверждения: {c}\n\nОн действует 10 минут.'),
  ('Вход в аккаунт', 'Одноразовый код для входа:\n\n{c}\n\nНикому его не сообщайте.'),
 ],
 'Greek': [
  ('Κωδικός επαλήθευσης', 'Γεια σας,\n\nΟ κωδικός επαλήθευσης είναι {c}.\n\nΛήγει σε 10 λεπτά.'),
 ],
 'Japanese': [
  ('認証コードのお知らせ', 'ログインするには、次の認証コードを入力してください。\n\n{c}\n\n有効期限は10分です。'),
  ('ログイン確認', '確認コードは{c}です。誰にも教えないでください。'),
 ],
 'Chinese': [
  ('登录验证码', '您好，\n\n您的验证码是{c}，10分钟内有效。请勿告诉他人。'),
  ('安全验证', '您的验证码：\n\n{c}\n\n如非本人操作，请忽略。'),
 ],
 'Korean': [
  ('로그인 인증번호', '안녕하세요.\n\n인증번호는 {c}입니다. 10분 이내에 입력해 주세요.'),
  ('인증 코드 안내', '아래 인증 코드를 입력하세요.\n\n{c}'),
 ],
 'Arabic': [
  ('رمز التحقق', 'مرحبا،\n\nرمز التحقق الخاص بك هو:\n\n{c}\n\nصالح لمدة 10 دقائق.'),
 ],
}

# Messages without a sign-in code, although they hold numbers and often the word “code”.
OTHERS = [
 ('Your order has shipped', 'Order number: {n6}\nTracking number: {n10}\n\nIt should arrive on December 28, 2026.\nQuestions? Call us at (512) 555-0142.'),
 ('Your December invoice', 'Invoice {n6}\nAmount: $482.91\nCustomer number: {n8}\n\nSign in to your account to see the details.'),
 ('20% off everything', 'Use discount code SAVE20 at checkout.\nThe sale ends on December 26.\nWas $4829, now $3913.'),
 ('Members save more this week', 'Sign in and use the code SAVE20 at checkout. 15% off until December 26.'),
 ('Your receipt', 'Receipt {n8}\nPaid by card.\nAuthorization code: {n6}'),
 ('A gift for you', 'Your gift card code is below. Sign in to your account to use it.\n\nGift card code: {x8}'),
 ('Your flight is confirmed', 'Confirmation code: {x6}\nFlight OA 4829 leaves at 13:52 from gate 12.\nPassenger: Alex Reed'),
 ('Your stay at Harbor Hotel', 'Booking confirmation code: {n6}\nCheck-in on December 28, 2026 from 15:00.\nRoom 4829.'),
 ('Invitation: weekly call', 'Join the meeting\nMeeting ID: 812 3456 7890\nPasscode: {n6}'),
 ('Your password was changed', 'The password for your account was changed on December 24, 2026 at 13:52. If this was not you, visit https://northpass.example/reset/{n6} now.'),
 ('Security alert', 'A new device signed in to your account from Austin, TX 78701. Card ending in 4829 was not used. No code is needed.'),
 ('We never ask for your security code', 'Nobody from Harbor will ever ask for your security code, password or PIN.\n\nHarbor, 4821 Maple Street, Austin, TX 78701\n© 2026 Harbor'),
 ('Your case was updated', 'Case number {n8} has a new answer. Log in to read it.\nReference: {x8}'),
 ('Dinner on Friday', 'The gate code is {n4}. Park at 4829 Oak Lane. See you at 18:30!'),
 ('Your parcel is ready', 'Your pickup code: {n6}\nOpen until 20:00.'),
 ('Two-step verification is on', 'You turned on two-step verification on 24.12.2026. You will be asked for a verification code when you sign in from a new device.\n\nRequest ID {n8}'),
 ('Build finished', 'Build 48291 of version 2026.12 passed in 13 minutes. Error code: 482913 did not appear again.'),
 ('Statement ready', 'Your balance on 12/24/2026 was $1,482.91. Account number {n8}. Log in to see your statement.'),
 ('Two codes', 'Verification code for Alex: {n6}\nVerification code for Maya: {m6}'),
 ('Ihre Bestellung', 'Bestellnummer: {n6}\nIhr Gutscheincode: {x8}\nPostleitzahl 10115\nMelden Sie sich in Ihrem Konto an.'),
 ('Votre commande', 'Numéro de commande : {n6}\nCode promo : NOEL26\nConnectez-vous à votre compte pour la suivre.'),
 ('Tu pedido', 'Número de pedido: {n6}\nCódigo promocional: {x8}\nInicia sesión en tu cuenta para verlo.'),
 ('Seu pedido', 'Pedido {n6} enviado. Código de rastreio: {x10}'),
 ('Il tuo ordine', 'Numero ordine: {n6}\nCodice sconto: {x8}\nAccedi al tuo account.'),
 ('Je bestelling', 'Bestelnummer: {n6}\nKortingscode: {x8}'),
 ('Twoje zamówienie', 'Numer zamówienia: {n6}\nKod rabatowy: {x8}'),
 ('Din beställning', 'Ordernummer: {n6}\nRabattkod: {x8}'),
 ('Siparişiniz', 'Sipariş numarası: {n6}\nİndirim kodu: {x8}'),
 ('Ваш заказ', 'Номер заказа: {n6}\nПромокод: {x8}\nВойдите в аккаунт, чтобы следить за ним.'),
 ('ご注文の確認', 'ご注文番号：{n6}\nクーポンコード：{x8}\nログインして確認できます。'),
 ('订单已发货', '订单号：{n6}\n优惠码：{x8}\n登录查看详情。'),
 ('주문 확인', '주문번호: {n6}\n쿠폰 코드: {x8}'),
 ('طلبك', 'رقم الطلب: {n6}\nكود الخصم: {x8}'),
]

LETTERS = 'ABCDEFGHJKLMNPQRSTUVWXYZ'
def number(r, n): return str(r.randint(1, 9)) + ''.join(str(r.randint(0, 9)) for _ in range(n - 1))
def mixed(r, n):
    while True:
        s = ''.join(r.choice(LETTERS + '23456789') for _ in range(n))
        if any(x.isdigit() for x in s) and any(x.isalpha() for x in s): return s
def as_year(s): return len(s) == 4 and s[:2] in ('19', '20')
def plain(r, n):
    while True:
        s = number(r, n)
        if not as_year(s): return s

# How a code can look: (what the message shows, what has to be copied).
def looks(r):
    a = plain(r, 6); b = plain(r, 4); c = number(r, 8); m = mixed(r, 6)
    while True:
        h1, h2 = mixed(r, 3), mixed(r, 3)
        if all(any(x.isdigit() for x in h) for h in (h1, h2)): break
    return {'six': (a, a), 'four': (b, b), 'eight': (c, c), 'three and three': (f'{a[:3]} {a[3:]}', a), 'with a dash': (f'{a[:3]}-{a[3:]}', f'{a[:3]}-{a[3:]}'), 'letters': (m, m), 'letters in two parts': (f'{h1} {h2}', h1 + h2), 'behind G-': (f'G-{a}', a)}

def head(domain, results='dmarc=pass header.from={d}; dkim=pass header.d={d}', provider='mx.mailhost.example', name='Service'):
    return f'Authentication-Results: {provider}; {results.format(d=domain)}\r\nFrom: "{name}" <no-reply@{domain}>\r\nTo: alex@reedfamily.example\r\nSubject: x\r\n'

def make(seed=20261224):
    """Every message: (group, subject, text, right answer or None)."""
    r = random.Random(seed); out = []
    for language, list_ in CODES.items():
        for s, t in list_:
            for look, (shown, want) in looks(r).items(): out.append((f'{language}, {look}, {s[:22]}', s.replace('{c}', shown), t.replace('{c}', shown), want))
            # Separate boxes, each on a line of its own.
            if '\n\n{c}' in t: w = plain(r, 6); out.append((f'{language}, boxes', s, t.replace('{c}', '\n'.join(w)), w))
    for s, t in OTHERS:
        for _ in range(10):
            v = {'n4': plain(r, 4), 'n6': number(r, 6), 'm6': number(r, 6), 'n8': number(r, 8), 'n10': number(r, 10), 'x6': mixed(r, 6), 'x8': mixed(r, 8), 'x10': mixed(r, 10)}
            u = t
            for k, x in v.items(): u = u.replace('{' + k + '}', x)
            out.append((f'nothing: {s}', s, u, None))
    return out
