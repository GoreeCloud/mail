"""Numbers that stand alone on a line below some kind of code, but don't sign anyone in. SPDX-License-Identifier: Apache-2.0"""
import random
from messages import mixed, number, plain

TRAPS = [
 ('Your parcel is waiting', 'Show this code at the locker:\n\n{n6}\n\nPick it up before Monday.'), ('Lieferung heute', 'Ihr Code für die Packstation:\n\n{n6}'), ('Votre colis est arrivé', 'Présentez ce code au point relais :\n\n{n6}'), ('Tu paquete ha llegado', 'Enseña este código en la tienda:\n\n{n6}'), ('Paczka czeka', 'Kod odbioru paczki:\n\n{n6}'), ('您的快递已到', '取件码：\n{n6}\n请在今天取件。'),
 ('Join our class', 'Students can join with this class code:\n\n{x7}'), ('Quiz night', 'Open the game and type the code\n\n{n6}\n\nto play along.'), ('Welcome to the cabin', 'The front door opens with this code:\n\n{n6}\n\nThe garage is on the left.'), ('Wi-Fi for guests', 'Network: Kiln Guests\nCode:\n{n8}'),
 ('20% off everything', 'Your code:\n\n{x8}\n\nEnds Sunday.'), ('Ein Geschenk für Sie', '10 Euro Rabatt. Ihr Code:\n\n{x8}'), ('Un regalo para ti', 'Descuento del 15 %. Tu código:\n\n{x8}'), ('Your gift is here', 'Sign in to your account and enter the voucher code:\n\n{x8}'), ('Your licence', 'Thank you. The licence key code is\n\n{x10}'),
 ('Your order', 'Order number:\n\n{n8}\n\nSign in to your account to follow it.'), ('Statement ready', 'Log in to see it. Customer number:\n\n{n8}'), ('Rechnung', 'Rechnungsnummer:\n\n{n8}\n\nMelden Sie sich in Ihrem Konto an.'), ('ご注文ありがとうございます', '注文番号\n{n8}\nログインしてご確認ください。'), ('주문 완료', '주문번호\n{n8}\n로그인하여 확인하세요.'),
 ('Your flight', 'Booking code:\n\n{l6}\n\nCheck in from tomorrow.'), ('Ihre Buchung', 'Buchungscode:\n\n{l6}\n\nBis bald im Hotel.'), ('Board meeting', 'Join the meeting. Meeting code:\n\n{n9}'), ('Case update', 'We replied to your question. Case number:\n\n{n8}\n\nLog in to answer.'),
 ('Build finished', 'Run\n{n10}\nfailed. Exit code 1.\nView it on the site.'), ('Error report', 'The page stopped with error code\n\n{n4}\n\nSign in and try again.'), ('Library', 'Your PIN has not changed. Card number:\n{n9}'), ('Security newsletter', 'This month we checked\n{n6}\npasswords. None of them was a code.'), ('Recipe of the week', 'Sourdough\n1000\ngrams of flour, and a zip code\n78701\nto find a mill near you.'),
 ('Ihre Bestellung ist bestätigt', 'Vielen Dank! Ihr Kundencode: {n6}'), ('Vahvistus tilauksesta', 'Kiitos tilauksesta. Noutokoodi: {n6}'), ('Bekræftelse af din ordre', 'Koden til pakkeboksen er: {n6}'), ('Potvrzení objednávky', 'Kód pro vyzvednutí: {n6}'), ('Booking confirmed', 'The code for the front door is: {n6}'), ('Rendelés megerősítése', 'A csomag átvételi kódja: {n6}'), ('Подтверждение заказа', 'Код для получения посылки: {n6}'),
 ('Project status', 'Sign in to see the plan. Project code {n6} moves to phase two.'), ('Exit code', 'Your login script ended with exit code {n4}.'), ('Pull request', 'Verify Kiln for Android\ncode review\n{n6}\ncommits behind'),
]
def make(seed=90125):
    r = random.Random(seed); out = []
    for s, t in TRAPS:
        for _ in range(6):
            u = t
            for k, x in {'n4': plain(r, 4), 'n6': number(r, 6), 'n8': number(r, 8), 'n9': number(r, 9), 'n10': number(r, 10), 'x7': mixed(r, 7), 'x8': mixed(r, 8), 'x10': mixed(r, 10), 'l6': ''.join(r.choice('BCDFGHJKLMNPQRSTVWXZ') for _ in range(6))}.items(): u = u.replace('{' + k + '}', x)
            out.append((f'nothing: {s}', s, u, None))
    return out
