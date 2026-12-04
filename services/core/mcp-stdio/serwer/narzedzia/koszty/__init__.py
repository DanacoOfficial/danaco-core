# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rodzina koszty (10 narzędzi) — opłaty, właściwość, wartość przedmiotu,
odsetki, zwolnienie od kosztów, dopuszczalność środka.

Dane liczbowe według stanu znanego na dzień budowy; każde użycie w piśmie
podlega potwierdzeniu w DANACO LEX (kontrola Pochodzenia źródeł prawa
i kontrola Terminy i koszty).
"""
from __future__ import annotations

import datetime as _dt

from serwer.modul_glowny.kontrakt_odpowiedzi import (BladNarzedzia, narzedzie,
                                                     wykonane)

ZASTRZEZENIE = ("wartości potwierdzić w DANACO LEX przy użyciu w piśmie "
                "(kontrola Pochodzenia źródeł prawa)")

# Opłaty stałe w sprawach o prawa majątkowe do 20 000 zł — art. 13 ust. 1
# ustawy o kosztach sądowych w sprawach cywilnych (u.k.s.c.).
PRZEDZIALY_OPLATY = (
    (500, 30), (1500, 100), (4000, 200), (7500, 400), (10000, 500),
    (15000, 750), (20000, 1000),
)

# Ułamki opłaty dla pism — u.k.s.c. (art. 18, 19, 19 ust. 2 pkt 2 i n.).
ULAMKI_PISM = {
    "pozew": 1.0,
    "apelacja": 1.0,
    "skarga kasacyjna": 1.0,
    "zażalenie": 0.2,
    "interwencja uboczna": 0.2,
    "sprzeciw od wyroku zaocznego": 0.5,
    "pozew w postępowaniu upominawczym elektronicznym": 0.25,
    "zarzuty od nakazu zapłaty w postępowaniu nakazowym": 0.75,
    "wniosek o zawezwanie do próby ugodowej": 0.2,
}

# Stopa referencyjna NBP — tabela okresów (do rachunku odsetek).
# Wartości podlegają potwierdzeniu; okres bez wpisu wymaga uzupełnienia.
STOPA_REFERENCYJNA = (
    ("2023-10-05", 5.75),
    ("2025-05-08", 5.25),
    ("2025-07-03", 5.00),
    ("2025-09-04", 4.75),
)


def _data(tekst: str) -> _dt.date:
    try:
        return _dt.date.fromisoformat(tekst)
    except ValueError as blad:
        raise BladNarzedzia(f"Data w formacie RRRR-MM-DD: {tekst}") from blad


def _oplata_od_wartosci(wartosc: float) -> dict:
    for prog, oplata in PRZEDZIALY_OPLATY:
        if wartosc <= prog:
            return {"oplata": float(oplata),
                    "podstawa": "art. 13 ust. 1 u.k.s.c. (opłata stała wg "
                                "przedziału wartości)"}
    stosunkowa = round(wartosc * 0.05, 2)
    return {"oplata": min(stosunkowa, 200000.0),
            "podstawa": "art. 13 ust. 2 u.k.s.c. (5%, nie mniej niż 30 zł, "
                        "nie więcej niż 200 000 zł)"}


def _stopa_w_dniu(dzien: _dt.date) -> float:
    stopa = None
    for od_kiedy, wartosc in STOPA_REFERENCYJNA:
        if _dt.date.fromisoformat(od_kiedy) <= dzien:
            stopa = wartosc
    if stopa is None:
        raise BladNarzedzia(
            f"Tabela stopy referencyjnej nie obejmuje dnia {dzien} — "
            "uzupełnić tabelę przed rachunkiem")
    return stopa


def zarejestruj(mcp) -> None:

    @narzedzie(mcp, rodzina="koszty", tryb="odczyt",
               opis="Opłata sądowa w sprawie cywilnej: od wartości przedmiotu "
                    "i rodzaju pisma (u.k.s.c.).")
    def koszty_oplata_cywilna(wartosc_przedmiotu: float,
                              rodzaj_pisma: str = "pozew") -> dict:
        if rodzaj_pisma not in ULAMKI_PISM:
            raise BladNarzedzia(f"Rodzaj pisma spoza katalogu: {rodzaj_pisma}."
                                f" Katalog: {', '.join(ULAMKI_PISM)}")
        podstawa = _oplata_od_wartosci(wartosc_przedmiotu)
        ulamek = ULAMKI_PISM[rodzaj_pisma]
        oplata = max(30.0, round(podstawa["oplata"] * ulamek, 2))
        return wykonane("koszty_oplata_cywilna", {
            "wartosc_przedmiotu": wartosc_przedmiotu,
            "rodzaj_pisma": rodzaj_pisma, "ulamek_oplaty": ulamek,
            "oplata": oplata, "podstawa": podstawa["podstawa"],
            "zastrzezenie": ZASTRZEZENIE})

    @narzedzie(mcp, rodzina="koszty", tryb="odczyt",
               opis="Wartość przedmiotu sporu/zaskarżenia: reguły art. 19–26 "
                    "k.p.c. (świadczenia powtarzające się, najem, zaokrąglenie).")
    def koszty_wartosc_przedmiotu(kwota_glowna: float = 0.0,
                                  swiadczenie_miesieczne: float = 0.0,
                                  rodzaj: str = "jednorazowe") -> dict:
        if rodzaj == "jednorazowe":
            wartosc = kwota_glowna
            podstawa = "art. 19 § 1 k.p.c. (dochodzona kwota)"
        elif rodzaj == "powtarzające się":
            wartosc = swiadczenie_miesieczne * 12
            podstawa = ("art. 22 k.p.c. (suma świadczeń za jeden rok przy "
                        "świadczeniach powtarzających się)")
        elif rodzaj == "najem — wydanie":
            wartosc = swiadczenie_miesieczne * 3
            podstawa = ("art. 23 k.p.c. (czynsz za trzy miesiące przy najmie "
                        "na czas nieoznaczony)")
        else:
            raise BladNarzedzia("Rodzaj: jednorazowe · powtarzające się · "
                                "najem — wydanie")
        wartosc = float(int(wartosc) + (1 if wartosc % 1 else 0))
        return wykonane("koszty_wartosc_przedmiotu", {
            "rodzaj": rodzaj, "wartosc_przedmiotu": wartosc,
            "podstawa": podstawa,
            "zaokraglenie": "w górę do pełnego złotego (art. 126(1) § 3 "
                            "k.p.c.)", "zastrzezenie": ZASTRZEZENIE})

    @narzedzie(mcp, rodzina="koszty", tryb="odczyt",
               opis="Właściwość rzeczowa: sąd rejonowy albo okręgowy "
                    "(art. 16–17 k.p.c.).")
    def koszty_wlasciwosc_rzeczowa(wartosc_przedmiotu: float = 0.0,
                                   rodzaj_sprawy: str = "majątkowa") -> dict:
        okregowy_niemajatkowe = ("prawa niemajątkowe", "ochrona dóbr "
                                 "osobistych", "prasowa", "własność "
                                 "intelektualna — poza rejonowymi",
                                 "ubezwłasnowolnienie")
        if rodzaj_sprawy != "majątkowa":
            sad = "sąd okręgowy"
            podstawa = ("art. 17 pkt 1 k.p.c. (prawa niemajątkowe i łącznie "
                        "z nimi dochodzone roszczenia majątkowe)")
        elif wartosc_przedmiotu > 100000:
            sad = "sąd okręgowy"
            podstawa = ("art. 17 pkt 4 k.p.c. (wartość przedmiotu sporu "
                        "ponad sto tysięcy złotych)")
        else:
            sad = "sąd rejonowy"
            podstawa = "art. 16 § 1 k.p.c. (właściwość zasadnicza)"
        return wykonane("koszty_wlasciwosc_rzeczowa", {
            "sad": sad, "podstawa": podstawa,
            "przyklady_okregowego_niemajatkowe": okregowy_niemajatkowe,
            "zastrzezenie": ZASTRZEZENIE})

    @narzedzie(mcp, rodzina="koszty", tryb="odczyt",
               opis="Właściwość miejscowa: ogólna i przemienna "
                    "(art. 27–37(1) k.p.c.).")
    def koszty_wlasciwosc_miejscowa(rodzaj_roszczenia: str = "ogólne") -> dict:
        katalog = {
            "ogólne": ("sąd miejsca zamieszkania/siedziby pozwanego",
                       "art. 27–30 k.p.c."),
            "umowa": ("przemiennie: sąd miejsca wykonania umowy",
                      "art. 34 k.p.c."),
            "delikt": ("przemiennie: sąd miejsca zdarzenia wywołującego "
                       "szkodę", "art. 35 k.p.c."),
            "alimenty": ("przemiennie: sąd miejsca zamieszkania osoby "
                         "uprawnionej", "art. 32 k.p.c."),
            "roszczenie z działalności zakładu": ("przemiennie: sąd miejsca "
                                                  "zakładu/oddziału",
                                                  "art. 33 k.p.c."),
            "nieruchomość": ("wyłącznie: sąd miejsca położenia nieruchomości",
                             "art. 38 k.p.c."),
        }
        if rodzaj_roszczenia not in katalog:
            raise BladNarzedzia(f"Rodzaj spoza katalogu: {rodzaj_roszczenia}."
                                f" Katalog: {', '.join(katalog)}")
        sad, podstawa = katalog[rodzaj_roszczenia]
        return wykonane("koszty_wlasciwosc_miejscowa",
                        {"rodzaj_roszczenia": rodzaj_roszczenia, "sad": sad,
                         "podstawa": podstawa, "zastrzezenie": ZASTRZEZENIE})

    @narzedzie(mcp, rodzina="koszty", tryb="odczyt",
               opis="Odsetki ustawowe za opóźnienie albo kapitałowe: rachunek "
                    "od kwoty za okres, według tabeli stopy referencyjnej NBP.")
    def koszty_odsetki(kwota: float, data_od: str, data_do: str,
                       rodzaj: str = "za opóźnienie") -> dict:
        marze = {"za opóźnienie": 5.5, "kapitałowe": 3.5,
                 "za opóźnienie w transakcjach handlowych": 10.0}
        if rodzaj not in marze:
            raise BladNarzedzia(f"Rodzaj spoza katalogu: {rodzaj}. Katalog: "
                                f"{', '.join(marze)}")
        poczatek, koniec = _data(data_od), _data(data_do)
        if koniec < poczatek:
            raise BladNarzedzia("Data końcowa wcześniejsza niż początkowa")
        suma, dzien = 0.0, poczatek
        okresy: list[dict] = []
        while dzien <= koniec:
            stopa_dnia = _stopa_w_dniu(dzien) + marze[rodzaj]
            koniec_okresu = koniec
            for od_kiedy, _ in STOPA_REFERENCYJNA:
                zmiana = _dt.date.fromisoformat(od_kiedy)
                if dzien < zmiana <= koniec:
                    koniec_okresu = min(koniec_okresu,
                                        zmiana - _dt.timedelta(days=1))
            dni = (koniec_okresu - dzien).days + 1
            czesc = round(kwota * (stopa_dnia / 100) * dni / 365, 2)
            okresy.append({"od": dzien.isoformat(),
                           "do": koniec_okresu.isoformat(),
                           "stopa_procent": stopa_dnia, "dni": dni,
                           "odsetki": czesc})
            suma += czesc
            dzien = koniec_okresu + _dt.timedelta(days=1)
        return wykonane("koszty_odsetki", {
            "kwota": kwota, "rodzaj": rodzaj, "okresy": okresy,
            "odsetki_lacznie": round(suma, 2),
            "podstawa": "art. 481 § 2, art. 359 § 2 k.c.; tabela stopy "
                        "referencyjnej NBP", "zastrzezenie": ZASTRZEZENIE})

    @narzedzie(mcp, rodzina="koszty", tryb="odczyt",
               opis="Opłata egzekucyjna komornika: opłata stosunkowa od "
                    "świadczenia pieniężnego (ustawa o kosztach komorniczych).")
    def koszty_oplata_egzekucyjna(wyegzekwowane: float,
                                  wplata_w_terminie_miesiaca: bool = False)\
            -> dict:
        if wplata_w_terminie_miesiaca:
            oplata = max(150.0, round(wyegzekwowane * 0.03, 2))
            podstawa = ("art. 27 ust. 2 ustawy o kosztach komorniczych "
                        "(3% przy wpłacie do komornika w terminie miesiąca)")
        else:
            oplata = max(150.0, round(wyegzekwowane * 0.10, 2))
            podstawa = ("art. 27 ust. 1 ustawy o kosztach komorniczych "
                        "(10% wyegzekwowanego świadczenia)")
        return wykonane("koszty_oplata_egzekucyjna",
                        {"wyegzekwowane": wyegzekwowane, "oplata": oplata,
                         "podstawa": podstawa, "zastrzezenie": ZASTRZEZENIE})

    @narzedzie(mcp, rodzina="koszty", tryb="odczyt",
               opis="Wpis w postępowaniu sądowoadministracyjnym: stosunkowy "
                    "od należności pieniężnej albo stały.")
    def koszty_wpis_sadowoadministracyjny(naleznosc: float = 0.0) -> dict:
        if naleznosc <= 0:
            return wykonane("koszty_wpis_sadowoadministracyjny", {
                "wpis": "stały 100–10 000 zł według rodzaju sprawy",
                "podstawa": "rozporządzenie RM z 16.12.2003 r. w sprawie "
                            "wysokości oraz szczegółowych zasad pobierania "
                            "wpisu", "zastrzezenie": ZASTRZEZENIE})
        if naleznosc <= 10000:
            wpis = max(100.0, round(naleznosc * 0.04, 2))
            stawka = "4% (do 10 000 zł, nie mniej niż 100 zł)"
        elif naleznosc <= 50000:
            wpis = round(naleznosc * 0.03, 2)
            stawka = "3% (10 000–50 000 zł)"
        elif naleznosc <= 100000:
            wpis = round(naleznosc * 0.02, 2)
            stawka = "2% (50 000–100 000 zł)"
        else:
            wpis = min(round(naleznosc * 0.01, 2), 100000.0)
            stawka = "1% (ponad 100 000 zł, nie więcej niż 100 000 zł)"
        return wykonane("koszty_wpis_sadowoadministracyjny",
                        {"naleznosc": naleznosc, "wpis": wpis,
                         "stawka": stawka,
                         "podstawa": "§ 1 rozporządzenia RM z 16.12.2003 r.",
                         "zastrzezenie": ZASTRZEZENIE})

    @narzedzie(mcp, rodzina="koszty", tryb="odczyt",
               opis="Grzywna w sprawie karnej: system stawek dziennych "
                    "(art. 33 k.k.) — zakres i rachunek.")
    def koszty_grzywna_karna(liczba_stawek: int = 0,
                             wysokosc_stawki: float = 0.0) -> dict:
        granice = {"liczba_stawek": "10–540", "wysokosc_stawki":
                   "10–2000 zł", "podstawa": "art. 33 § 1 i 3 k.k."}
        if liczba_stawek and wysokosc_stawki:
            if not (10 <= liczba_stawek <= 540):
                raise BladNarzedzia("Liczba stawek poza zakresem 10–540")
            if not (10 <= wysokosc_stawki <= 2000):
                raise BladNarzedzia("Wysokość stawki poza zakresem 10–2000 zł")
            return wykonane("koszty_grzywna_karna", {
                **granice, "liczba": liczba_stawek,
                "stawka": wysokosc_stawki,
                "grzywna": round(liczba_stawek * wysokosc_stawki, 2),
                "zastrzezenie": ZASTRZEZENIE})
        return wykonane("koszty_grzywna_karna",
                        {**granice, "zastrzezenie": ZASTRZEZENIE})

    @narzedzie(mcp, rodzina="koszty", tryb="odczyt",
               opis="Zwolnienie od kosztów sądowych: przesłanki i wymagane "
                    "oświadczenie (art. 102 u.k.s.c.).")
    def koszty_zwolnienie() -> dict:
        return wykonane("koszty_zwolnienie", {
            "przeslanka": "niemożność poniesienia kosztów bez uszczerbku "
                          "utrzymania koniecznego dla siebie i rodziny albo "
                          "narażenie na taki uszczerbek",
            "wymog": "oświadczenie o stanie rodzinnym, majątku, dochodach "
                     "i źródłach utrzymania (urzędowy wzorzec)",
            "podstawa": "art. 102 ust. 1 i 2 u.k.s.c.",
            "osoba_prawna": "wykazanie braku dostatecznych środków "
                            "(art. 103 u.k.s.c.)",
            "zastrzezenie": ZASTRZEZENIE})

    @narzedzie(mcp, rodzina="koszty", tryb="odczyt",
               opis="Dopuszczalność środka zaskarżenia: termin, wymogi, "
                    "opłata (apelacja, zażalenie, sprzeciwy, skarga "
                    "kasacyjna).")
    def koszty_dopuszczalnosc_srodka(srodek: str) -> dict:
        katalog = {
            "apelacja": {
                "termin": "2 tygodnie od doręczenia wyroku z uzasadnieniem",
                "wymog_poprzedzajacy": "wniosek o uzasadnienie w terminie "
                                       "tygodnia (opłata 100 zł)",
                "podstawa": "art. 369 § 1, art. 328 § 1 k.p.c."},
            "zażalenie": {
                "termin": "tydzień od doręczenia postanowienia "
                          "z uzasadnieniem",
                "podstawa": "art. 394 § 2 k.p.c."},
            "sprzeciw od nakazu zapłaty (upominawcze)": {
                "termin": "2 tygodnie od doręczenia nakazu",
                "oplata": "brak opłaty od sprzeciwu",
                "podstawa": "art. 480(2) § 1 k.p.c."},
            "zarzuty od nakazu zapłaty (nakazowe)": {
                "termin": "2 tygodnie od doręczenia nakazu",
                "oplata": "3/4 opłaty od pozwu",
                "podstawa": "art. 480(2) § 1 k.p.c., art. 19 ust. 2b u.k.s.c."},
            "skarga kasacyjna": {
                "termin": "2 miesiące od doręczenia orzeczenia "
                          "z uzasadnieniem",
                "prog": "wartość przedmiotu zaskarżenia co najmniej 50 000 zł "
                        "(cywilne), 10 000 zł (praca i ubezpieczenia)",
                "przymus": "przymus adwokacko-radcowski",
                "podstawa": "art. 398(4), 398(5) § 1, 398(2) k.p.c."},
            "sprzeciw od wyroku zaocznego": {
                "termin": "2 tygodnie od doręczenia wyroku",
                "oplata": "1/2 opłaty od pozwu",
                "podstawa": "art. 344 § 1 k.p.c., art. 19 ust. 1 u.k.s.c."},
        }
        if srodek not in katalog:
            raise BladNarzedzia(f"Środek spoza katalogu: {srodek}. Katalog: "
                                f"{', '.join(katalog)}")
        return wykonane("koszty_dopuszczalnosc_srodka",
                        {"srodek": srodek, **katalog[srodek],
                         "zastrzezenie": ZASTRZEZENIE})
