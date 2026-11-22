#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Tabela terminów ustawowych oraz sposobów doręczenia — dane rachunku terminu.

Klucz: (rodzaj_pisma, rodzaj_postepowania) -> {dni | miesiace, podstawa,
od_kiedy, uwagi}. Długości terminów są danymi ze stanu prawnego na dzień
z ``konfiguracja.STAN_PRAWNY_NA`` i podlegają weryfikacji aktualności.

Port z generacji 29.06 (danaco_audit/terminy.py). Nazewnictwo oczyszczone:
drugi element klucza to rodzaj postępowania (dawniej „reżim").
"""
from __future__ import annotations

# (rodzaj_pisma, rodzaj_postepowania) -> specyfikacja terminu
TERMINY_USTAWOWE: dict[tuple[str, str], dict] = {
    # ── KARNE (KPK) ──
    ("apelacja", "karny"): {
        "dni": 14, "podstawa": "art. 445 § 1 KPK",
        "od_kiedy": "doręczenie wyroku z uzasadnieniem",
        "uwagi": "Wniosek o uzasadnienie w terminie 7 dni od ogłoszenia (art. 422 § 1 KPK)."},
    ("zazalenie", "karny"): {
        "dni": 7, "podstawa": "art. 460 KPK",
        "od_kiedy": "ogłoszenie postanowienia (lub doręczenie)", "uwagi": ""},
    ("kasacja", "karny"): {
        "dni": 30, "podstawa": "art. 524 § 1 KPK",
        "od_kiedy": "doręczenie wyroku sądu odwoławczego z uzasadnieniem",
        "uwagi": "Tylko od orzeczeń sądu odwoławczego kończących postępowanie."},
    ("skarga_kasacyjna", "karny"): {
        "dni": 30, "podstawa": "art. 524 § 1 KPK",
        "od_kiedy": "doręczenie z uzasadnieniem", "uwagi": ""},
    ("sprzeciw", "karny"): {
        "dni": 7, "podstawa": "art. 506 § 1 KPK",
        "od_kiedy": "doręczenie wyroku nakazowego", "uwagi": ""},
    ("wniosek", "karny"): {
        "dni": 7, "podstawa": "art. 422 § 1 KPK",
        "od_kiedy": "ogłoszenie wyroku", "uwagi": "Termin na wniosek o uzasadnienie."},

    # ── CYWILNE (KPC) ──
    ("apelacja", "cywilny"): {
        "dni": 14, "podstawa": "art. 369 § 1 KPC",
        "od_kiedy": "doręczenie wyroku z uzasadnieniem",
        "uwagi": "Wniosek o uzasadnienie w terminie 7 dni od doręczenia/ogłoszenia (art. 328 § 1 KPC)."},
    ("zazalenie", "cywilny"): {
        "dni": 7, "podstawa": "art. 394 § 2 KPC",
        "od_kiedy": "doręczenie postanowienia z uzasadnieniem", "uwagi": ""},
    ("skarga_kasacyjna", "cywilny"): {
        # Poprawka: termin dwumiesięczny, nie 60 dni — art. 398(5) § 1 KPC („dwa miesiące").
        "dni": None, "miesiace": 2, "podstawa": "art. 398(5) § 1 KPC",
        "od_kiedy": "doręczenie wyroku sądu II instancji z uzasadnieniem",
        "uwagi": "Dopuszczalność zależy od wartości przedmiotu zaskarżenia i rodzaju "
                 "sprawy (art. 398(2) KPC) — zweryfikuj aktualny próg dla kategorii spraw."},
    ("sprzeciw", "cywilny"): {
        "dni": 14, "podstawa": "art. 480 § 2 KPC",
        "od_kiedy": "doręczenie nakazu zapłaty", "uwagi": ""},
    ("odpowiedz_na_pozew", "cywilny"): {
        "dni": 14, "podstawa": "art. 205(1) § 1 KPC",
        "od_kiedy": "doręczenie pozwu wraz z zarządzeniem przewodniczącego",
        "uwagi": "Termin wyznacza przewodniczący (nie krótszy niż dwa tygodnie); "
                 "14 dni to typowe minimum — zweryfikuj termin z zarządzenia sądu."},
    ("wniosek", "cywilny"): {
        "dni": 7, "podstawa": "art. 328 § 1 KPC",
        "od_kiedy": "ogłoszenie wyroku (lub doręczenie)",
        "uwagi": "Termin na wniosek o uzasadnienie."},

    # ── ADMINISTRACYJNE (PPSA + KPA) ──
    ("skarga_do_wsa", "administracyjny"): {
        "dni": 30, "podstawa": "art. 53 § 1 PPSA",
        "od_kiedy": "doręczenie ostatecznej decyzji organu II instancji",
        "uwagi": "W sprawach z odwołania — od doręczenia decyzji organu odwoławczego."},
    ("skarga_kasacyjna", "administracyjny"): {
        "dni": 30, "podstawa": "art. 177 § 1 PPSA",
        "od_kiedy": "doręczenie wyroku wojewódzkiego sądu administracyjnego z uzasadnieniem",
        "uwagi": "Skarga kasacyjna do Naczelnego Sądu Administracyjnego."},
    ("zazalenie", "administracyjny"): {
        "dni": 7, "podstawa": "art. 194 § 2 PPSA",
        "od_kiedy": "doręczenie postanowienia", "uwagi": ""},
    ("odwolanie", "administracyjny"): {
        "dni": 14, "podstawa": "art. 129 § 2 KPA",
        "od_kiedy": "doręczenie decyzji organu I instancji",
        "uwagi": "Postępowanie przed organem (przed sądem administracyjnym odpowiednikiem jest skarga)."},

    # ── PODATKOWE ──
    ("skarga_do_wsa", "podatkowy"): {
        "dni": 30, "podstawa": "art. 53 § 1 PPSA",
        "od_kiedy": "doręczenie ostatecznej decyzji organu II instancji",
        "uwagi": "Sprawy podatkowe — termin jak w administracyjnym."},
    ("odwolanie", "podatkowy"): {
        "dni": 14, "podstawa": "art. 220 Ordynacji podatkowej",
        "od_kiedy": "doręczenie decyzji organu I instancji", "uwagi": "Ordynacja podatkowa."},

    # ── PRACOWNICZE ──
    ("apelacja", "pracowniczy"): {
        "dni": 14, "podstawa": "art. 369 § 1 KPC",
        "od_kiedy": "doręczenie wyroku z uzasadnieniem",
        "uwagi": "Pracownicze sprawy procesowe — KPC."},

    # ── UBEZPIECZENIOWE ──
    ("apelacja", "ubezpieczeniowy"): {
        "dni": 14, "podstawa": "art. 369 § 1 KPC",
        "od_kiedy": "doręczenie wyroku z uzasadnieniem", "uwagi": ""},
    ("odwolanie", "ubezpieczeniowy"): {
        # Poprawka: termin miesięczny, nie 30 dni — art. 477(9) § 1 KPC („miesiąc").
        "dni": None, "miesiace": 1, "podstawa": "art. 477(9) § 1 KPC",
        "od_kiedy": "doręczenie decyzji organu rentowego",
        "uwagi": "Termin na odwołanie do sądu od decyzji organu rentowego."},

    # ── CYWILNE — konfiguracje dodatkowe ──
    ("apelacja_zaoczna", "cywilny"): {
        "dni": 14, "podstawa": "art. 367 § 2 KPC",
        "od_kiedy": "doręczenie wyroku zaocznego z uzasadnieniem",
        "uwagi": "Apelacja od wyroku zaocznego — strona pozwana ma najpierw sprzeciw."},
    ("sprzeciw_zaoczny", "cywilny"): {
        "dni": 14, "podstawa": "art. 344 § 2 KPC",
        "od_kiedy": "doręczenie wyroku zaocznego",
        "uwagi": "Sprzeciw od wyroku zaocznego — pozwany może wnieść zamiast apelacji."},
    ("skarga_o_wznowienie", "cywilny"): {
        "dni": None, "miesiace": 3, "podstawa": "art. 407 § 1 KPC",
        "od_kiedy": "dzień, w którym strona dowiedziała się o podstawie wznowienia",
        "uwagi": "3 miesiące od dnia dowiedzenia się o podstawie wznowienia. "
                 "Najwyżej 5 lat od uprawomocnienia wyroku (art. 408 KPC)."},
    ("zazalenie_koszty", "cywilny"): {
        "dni": 7, "podstawa": "art. 394 § 2 KPC",
        "od_kiedy": "doręczenie postanowienia o kosztach z uzasadnieniem",
        "uwagi": "Zażalenie na postanowienie o kosztach (art. 394 § 1 pkt 9 KPC)."},
    ("przywrocenie_terminu", "cywilny"): {
        "dni": 7, "podstawa": "art. 168 § 1 KPC",
        "od_kiedy": "ustanie przyczyny uchybienia terminu",
        "uwagi": "7 dni od ustania przyczyny. Najwyżej 1 rok od uchybienia (art. 169 § 4 KPC)."},
    ("zarzuty_egzekucyjne", "cywilny"): {
        "dni": 14, "podstawa": "art. 840 KPC",
        "od_kiedy": "doręczenie tytułu wykonawczego",
        "uwagi": "Powództwo o pozbawienie wykonalności tytułu wykonawczego."},
    ("zarzuty_nakaz", "cywilny"): {
        "dni": 14, "podstawa": "art. 491 § 1 KPC",
        "od_kiedy": "doręczenie nakazu zapłaty w postępowaniu nakazowym",
        "uwagi": "Zarzuty od nakazu zapłaty w postępowaniu nakazowym."},
    ("odpowiedz_apelacja", "cywilny"): {
        "dni": 14, "podstawa": "art. 372 KPC",
        "od_kiedy": "doręczenie odpisu apelacji strony przeciwnej", "uwagi": ""},

    # ── KARNE — konfiguracje dodatkowe ──
    ("przywrocenie_terminu", "karny"): {
        "dni": 7, "podstawa": "art. 126 § 1 KPK",
        "od_kiedy": "ustanie przeszkody do dotrzymania terminu", "uwagi": ""},
    ("subsydiarny_akt_oskarzenia", "karny"): {
        # Poprawka: termin miesięczny, nie 30 dni — art. 55 § 1 KPK („w terminie miesiąca").
        "dni": None, "miesiace": 1, "podstawa": "art. 55 § 1 KPK",
        "od_kiedy": "doręczenie zawiadomienia o powtórnym umorzeniu lub odmowie wszczęcia",
        "uwagi": "Subsydiarny akt oskarżenia po ponownym umorzeniu."},
    ("zazalenie_areszt", "karny"): {
        "dni": 7, "podstawa": "art. 252 § 1 KPK",
        "od_kiedy": "ogłoszenie postanowienia o tymczasowym aresztowaniu",
        "uwagi": "Zażalenie na postanowienie o tymczasowym aresztowaniu."},
    ("skarga_o_wznowienie", "karny"): {
        "dni": None, "podstawa": "art. 540 KPK", "od_kiedy": "—",
        "uwagi": "Wznowienie postępowania karnego — bez sztywnego terminu, ale wymaga "
                 "przesłanek z art. 540 KPK (np. nowe fakty/dowody)."},

    # ── ADMINISTRACYJNE — konfiguracje dodatkowe ──
    ("skarga_bezczynnosc", "administracyjny"): {
        "dni": None, "podstawa": "art. 53 § 2 PPSA",
        "od_kiedy": "po wniesieniu ponaglenia (art. 37 KPA)",
        "uwagi": "Skarga na bezczynność — wymaga wcześniejszego ponaglenia; brak "
                 "terminu ustawowego dla samej skargi po ponagleniu."},
    ("skarga_konstytucyjna", "administracyjny"): {
        "dni": None, "miesiace": 3, "podstawa": "art. 46 ust. 1 ustawy o TK",
        "od_kiedy": "doręczenie ostatecznego orzeczenia",
        "uwagi": "Skarga konstytucyjna — 3 miesiące od ostatecznego orzeczenia; "
                 "wymagana wcześniejsza próba zaskarżenia."},
    ("skarga_etpcz", "administracyjny"): {
        "dni": None, "miesiace": 4, "podstawa": "art. 35 ust. 1 EKPC (po Protokole 15)",
        "od_kiedy": "doręczenie ostatecznego orzeczenia krajowego",
        "uwagi": "Skarga do ETPC — 4 miesiące od ostatecznego orzeczenia krajowego; "
                 "wymaga wyczerpania środków krajowych."},
    ("odpowiedz_skarga_wsa", "administracyjny"): {
        "dni": 30, "podstawa": "art. 54 § 2 PPSA",
        "od_kiedy": "doręczenie skargi przez sąd",
        "uwagi": "Odpowiedź organu na skargę do wojewódzkiego sądu administracyjnego."},
    ("wniosek_uzasadnienie", "administracyjny"): {
        "dni": 7, "podstawa": "art. 141 § 1 PPSA",
        "od_kiedy": "ogłoszenie wyroku",
        "uwagi": "Wniosek o uzasadnienie wyroku — warunek wniesienia skargi kasacyjnej."},

    # ── PODATKOWE — konfiguracje dodatkowe ──
    ("skarga_kasacyjna", "podatkowy"): {
        "dni": 30, "podstawa": "art. 177 § 1 PPSA",
        "od_kiedy": "doręczenie wyroku wojewódzkiego sądu administracyjnego z uzasadnieniem",
        "uwagi": "Skarga kasacyjna do Naczelnego Sądu Administracyjnego w sprawach podatkowych."},
    ("zazalenie", "podatkowy"): {
        "dni": 7, "podstawa": "art. 236 § 2 Ordynacji podatkowej",
        "od_kiedy": "doręczenie postanowienia", "uwagi": "Zażalenie w postępowaniu podatkowym."},
    ("skarga_na_interpretacje", "podatkowy"): {
        "dni": 30, "podstawa": "art. 53 § 2a PPSA",
        "od_kiedy": "doręczenie indywidualnej interpretacji",
        "uwagi": "Skarga na indywidualną interpretację podatkową — bez wezwania do "
                 "usunięcia naruszenia prawa."},

    # ── PRACOWNICZE — konfiguracje dodatkowe ──
    ("zazalenie", "pracowniczy"): {
        "dni": 7, "podstawa": "art. 394 § 2 KPC",
        "od_kiedy": "doręczenie postanowienia z uzasadnieniem", "uwagi": ""},
    ("odpowiedz_na_pozew", "pracowniczy"): {
        "dni": 14, "podstawa": "art. 205(1) § 1 KPC",
        "od_kiedy": "doręczenie pozwu wraz z zarządzeniem przewodniczącego",
        "uwagi": "Termin wyznacza przewodniczący (nie krótszy niż dwa tygodnie)."},
    ("odwolanie_dyscyplinarne", "pracowniczy"): {
        "dni": 14, "podstawa": "art. 264 § 1 KP",
        "od_kiedy": "doręczenie zawiadomienia o ukaraniu",
        "uwagi": "Odwołanie od kary porządkowej do sądu pracy."},
    ("pozew_przywrocenie", "pracowniczy"): {
        "dni": 21, "podstawa": "art. 264 § 2 KP",
        "od_kiedy": "doręczenie pisma rozwiązującego stosunek pracy",
        "uwagi": "Pozew o przywrócenie do pracy — 21 dni od doręczenia wypowiedzenia/rozwiązania."},
    ("pozew_odszkodowanie", "pracowniczy"): {
        "dni": 21, "podstawa": "art. 264 § 1 KP",
        "od_kiedy": "doręczenie pisma rozwiązującego stosunek pracy",
        "uwagi": "Pozew o odszkodowanie z tytułu wypowiedzenia."},

    # ── UBEZPIECZENIOWE — konfiguracje dodatkowe ──
    ("zazalenie", "ubezpieczeniowy"): {
        "dni": 7, "podstawa": "art. 394 § 2 KPC",
        "od_kiedy": "doręczenie postanowienia", "uwagi": ""},
    ("skarga_kasacyjna", "ubezpieczeniowy"): {
        # Poprawka: termin dwumiesięczny, nie 60 dni — art. 398(5) § 1 KPC („dwa miesiące").
        "dni": None, "miesiace": 2, "podstawa": "art. 398(5) § 1 KPC",
        "od_kiedy": "doręczenie wyroku sądu II instancji z uzasadnieniem",
        "uwagi": "Skarga kasacyjna w sprawach ubezpieczeniowych — KPC."},
    ("sprzeciw_orzeczenie_lekarza", "ubezpieczeniowy"): {
        "dni": 14, "podstawa": "art. 14 ust. 2a ustawy o emeryturach i rentach z FUS",
        "od_kiedy": "doręczenie orzeczenia lekarza orzecznika",
        "uwagi": "Sprzeciw od orzeczenia lekarza orzecznika do komisji lekarskiej."},

    # ── Terminy nadzwyczajne wspólne dla postępowań sądowych ──
    ("skarga_konstytucyjna", "cywilny"): {
        "dni": None, "miesiace": 3, "podstawa": "art. 46 ust. 1 ustawy o TK",
        "od_kiedy": "doręczenie ostatecznego orzeczenia", "uwagi": ""},
    ("skarga_etpcz", "cywilny"): {
        "dni": None, "miesiace": 4, "podstawa": "art. 35 ust. 1 EKPC",
        "od_kiedy": "doręczenie ostatecznego orzeczenia krajowego", "uwagi": ""},
    ("skarga_etpcz", "karny"): {
        "dni": None, "miesiace": 4, "podstawa": "art. 35 ust. 1 EKPC",
        "od_kiedy": "doręczenie ostatecznego orzeczenia krajowego", "uwagi": ""},
}


# Sposób doręczenia -> wpływ na pewność daty zdarzenia otwierającego bieg.
# `margines_dni` to zalecany margines bezpieczeństwa (więcej dni = mniej pewne).
SPOSOBY_DORECZENIA: dict[str, dict] = {
    "osobiscie_za_potwierdzeniem": {
        "pewnosc_procent": 100, "margines_dni": 0,
        "opis": "Doręczenie osobiste za potwierdzeniem odbioru"},
    "awizo": {
        "pewnosc_procent": 90, "margines_dni": 1,
        "opis": "Doręczenie przez awizo (domniemanie doręczenia po podwójnym awizowaniu)"},
    "profil_zaufany": {
        "pewnosc_procent": 100, "margines_dni": 0,
        "opis": "Doręczenie elektroniczne przez profil zaufany"},
    "portal_informacyjny_sadu": {
        "pewnosc_procent": 100, "margines_dni": 0,
        "opis": "Doręczenie przez Portal Informacyjny Sądów"},
    "ogloszenie": {
        "pewnosc_procent": 95, "margines_dni": 0,
        "opis": "Ogłoszenie orzeczenia (data z protokołu)"},
    "e_doreczenia": {
        "pewnosc_procent": 100, "margines_dni": 0,
        "opis": "Doręczenie elektroniczne (e-Doręczenia / skrzynka doręczeń)"},
    "nieustalony": {
        "pewnosc_procent": 60, "margines_dni": 3,
        "opis": "Sposób doręczenia nieustalony"},
}


def liczba_skonfigurowanych_terminow() -> int:
    return len(TERMINY_USTAWOWE)
