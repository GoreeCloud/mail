"""A third set of made-up messages, written after the rules were corrected with the second. SPDX-License-Identifier: Apache-2.0"""
import random
from messages import looks, number, mixed, plain

CODES = {
 'English': [
  ('Welcome back, Maya', 'Hi Maya,\n\nWe need to make sure it is really you. Your authentication code:\n\n{c}\n\nValid for 15 minutes.\n\nNeed help? Reply to this email or call 0800 555 0142.'),
  ('Log in to Fern Bank', 'Fern Bank: {c} is your security code to log in. We will NEVER ask for this code by phone or text.'),
  ('Kiln account access', 'Here\'s your temporary password: {c}\n\nYou will choose a new one after signing in. Requested from IP 203.0.113.48 near Dallas, TX 75201.'),
  ('[Lantern] Please verify your device', 'Hey alexreed!\n\nA sign in attempt requires further verification because we did not recognize your device. To complete the sign in, enter the verification code on the unrecognized device.\n\nDevice: Firefox on Linux\nVerification code: {c}\n\nIf you did not attempt to sign in, change your password.'),
  ('Approve this payment', 'Amount: $129.99\nMerchant: Tallow and Pine\nCard ending in 4829\n\nTo approve it, enter this one-time code: {c}\nThe code works for 5 minutes.'),
  ('Join the Reed household', 'Maya invited you. Open the app, choose “Join”, then enter the code {c} to verify your email.'),
 ],
 'German': [('Passwort zurücksetzen', 'Hallo Maya,\n\ndu möchtest dein Passwort zurücksetzen. Dein Verifizierungscode: {c}\n\nEr gilt 1 Stunde. Telefon: 030 5550142')],
 'French': [('Votre code est arrivé', 'Bonjour Maya,\n\nSaisissez ce code pour vous connecter à votre compte :\n{c}\nCe code expire dans 1 heure.')],
 'Spanish': [('Restablece tu contraseña', 'Para cambiar tu contraseña, introduce {c} como código de verificación. Si no lo pediste, no hagas nada.')],
 'Portuguese': [('Código de acesso', 'Olá, Maya. {c} é o seu código de acesso. Válido por 10 minutos.')],
 'Italian': [('Verifica in due passaggi', 'Il codice di sicurezza per accedere è {c}\nNon condividerlo con nessuno.')],
 'Dutch': [('Bevestig je e-mailadres', 'Welkom Maya!\n\nVul deze code in om je account te bevestigen:\n\n{c}\n\nLukt het niet? Bel 020 555 0142.')],
 'Swedish': [('Bekräfta din e-post', 'Hej Maya,\n\nanvänd koden {c} för att logga in. Säkerhetskoden slutar gälla om 30 minuter.')],
 'Finnish': [('Kirjaudu sisään', 'Hei Maya,\n\nkirjautumiskoodi: {c}\nÄlä jaa koodia kenellekään.')],
 'Czech': [('Přihlášení', 'Dobrý den,\n\npro přihlášení zadejte jednorázový kód {c}. Platí 5 minut.')],
 'Hungarian': [('Bejelentkezés', 'Kedves Maya!\n\nAz ellenőrző kód: {c}\nA kód 10 percig érvényes.')],
 'Romanian': [('Autentificare', 'Bună, Maya!\n\nCodul de verificare este {c}. Expiră în 10 minute.')],
 'Polish': [('Zmiana hasła', 'Witaj Maya,\n\nkod bezpieczeństwa do zmiany hasła:\n{c}\nInfolinia: 22 555 01 42')],
 'Turkish': [('Güvenlik kodu', 'Merhaba Maya,\n\nGiriş yapmak için güvenlik kodunuzu girin:\n\n{c}\n\n5 dakika içinde kullanın.')],
 'Russian': [('Сброс пароля', 'Здравствуйте, Майя!\n\n{c} — ваш код безопасности. Он истекает через 15 минут.')],
 'Bulgarian': [('Вход в профила', 'Здравейте,\n\nВашият код за потвърждение е {c}.')],
 'Greek': [('Σύνδεση στον λογαριασμό σας', 'Γεια σου Μάγια,\n\nΚωδικός ασφαλείας: {c}\nΙσχύει για 5 λεπτά.')],
 'Japanese': [('本人確認のお願い', 'マヤ様\n\nセキュリティコード\n{c}\n\nこのコードは15分間有効です。')],
 'Chinese': [('账号安全提醒', '【灯塔】您正在登录，验证码为 {c} ，5分钟内有效。如非本人操作请致电 400-555-0142。')],
 'Korean': [('비밀번호 재설정', '마야님, 비밀번호를 재설정하려면 인증번호를 입력하세요.\n\n인증번호 [{c}]')],
 'Arabic': [('إعادة تعيين كلمة المرور', 'مرحبا مايا،\n\nرمز الأمان: {c}\n\nلا تشارك هذا الرمز مع أي شخص.')],
 'Thai': [('รหัสยืนยันของคุณ', 'สวัสดี มายา\n\nรหัสยืนยันของคุณคือ {c}')],
}

OTHERS = [
 ('Your weekly summary', 'You signed in 14 times this week. 4829 messages were read. Your storage is 48% full. Verify your recovery phone number.'),
 ('Password changed', 'Your password was changed.\n\nDate: December 24, 2026\nSession: {n8}\nWas it you? You do not need a code.'),
 ('Your subscription renews soon', 'Plan: Family\nMembership {n6}\nPrice: £48.29 on 24/12/2026\nLog in to your account to change it.'),
 ('Concert tickets', 'Order {n6}\nRow 12, seats 4829 and 4830\nDoors open at 19:00. Show the barcode at the entrance.'),
 ('Job alert: security engineer', 'Salary 120000 to 150000. Write secure code every day. Reference {n6}. Log in to apply.'),
 ('Tax form available', 'Form 1099 for 2026 is ready. Sign in to your account to download it. Document {n8}.'),
 ('Your prescription is ready', 'Prescription {n8} is ready at 4829 Oak Lane, Austin, TX 78701. Bring your ID.'),
 ('Beta invitation', 'You are in! Your invitation code is {x8}. Create your account today.'),
 ('Locker 12', 'Your parcel is in locker 12. Collection code: {n6}. Collect it within 3 days.'),
 ('Password-protected file', 'Alex shared “Budget 2026.xlsx” with you. The file is 4829 KB. You need to sign in to open it.'),
 ('Points update', 'You have {n6} points. Log in to your account to use them before 31 December 2026.'),
 ('Alarm code changed', 'Hi Alex, the door code for the cabin is now {n4}. Love, Maya'),
 ('Meter reading', 'Your meter reading was {n6} on 24 December. Your account number is {n10}. Sign in to check it.'),
 ('Konto gesperrt?', 'Vorgangsnummer {n8}. Wir fragen Sie nie nach Ihrem Sicherheitscode. Rufen Sie uns an: 0800 555 0142.'),
 ('Livraison demain', 'Commande {n6}, colis {x10}. Livraison entre 9:00 et 12:00 au 12 rue des Lilas, 75011 Paris.'),
 ('Reserva confirmada', 'Código de confirmación: {x6}\nHotel Faro, habitación 4829\nEntrada: 28/12/2026'),
 ('配送状況', '追跡番号：{n10}\nお届け予定：12月28日\nログインして確認できます。'),
 ('会议邀请', '会议号：812 345 678\n会议密码：{n6}\n时间：2026年12月28日 10:00'),
 ('택배 도착', '운송장 번호 {n10}\n공동현관 비밀번호 {n4}\n12월 28일 도착 예정'),
 ('Merge request !{n4}', 'Alex pushed 3 commits to verify-login. Commit {h8} passed all checks.'),
]

def make(seed=91384):
    r = random.Random(seed); out = []
    for language, list_ in CODES.items():
        for s, t in list_:
            for look, (shown, want) in looks(r).items(): out.append((f'{language}, {look}, {s[:22]}', s.replace('{c}', shown), t.replace('{c}', shown), want))
    for s, t in OTHERS:
        for _ in range(8):
            v = {'n4': plain(r, 4), 'n6': number(r, 6), 'n8': number(r, 8), 'n10': number(r, 10), 'x6': mixed(r, 6), 'x8': mixed(r, 8), 'x10': mixed(r, 10), 'h8': 'a' + str(r.randint(1000000, 9999999))}
            a, b = s, t
            for k, x in v.items(): a, b = a.replace('{' + k + '}', x), b.replace('{' + k + '}', x)
            out.append((f'nothing: {s}', a, b, None))
    return out
