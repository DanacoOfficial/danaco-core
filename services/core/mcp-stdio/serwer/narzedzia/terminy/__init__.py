# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rodzina terminy (4 narzędzia) — rachunek terminów, przedawnienie,
sposoby doręczenia.

Reguły rachunku: art. 111–115 k.c. (do terminów procesowych stosowane
odpowiednio przez art. 165 § 1 k.p.c.): dnia zdarzenia nie wlicza się;
termin w tygodniach kończy się z upływem dnia, który nazwą odpowiada
początkowemu; w miesiącach — z upływem dnia odpowiadającego dacie
początkowej (w braku — ostatni dzień miesiąca); koniec przypadający
na sobotę albo dzień ustawowo wolny przesuwa się na najbliższy dzień
roboczy. Numery jednostek redakcyjnych podlegają potwierdzeniu w DANACO
LEX przy użyciu w piśmie (kontrola Pochodzenia źródeł prawa).
"""
from __future__ import annotations

import calendar
import datetime as _dt

from serwer.modul_glowny.kontrakt_odpowiedzi import (BladNarzedzia, narzedzie,
                                                     wykonane)


def _wielkanoc(rok: int) -> _dt.date:
    """Niedziela wielkanocna (algorytm Meeusa)."""
    a = rok % 19
    b, c = divmod(rok, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    miesiac, dzien = divmod(h + l - 7 * m + 114, 31)
    return _dt.date(rok, miesiac, dzien + 1)


def dni_wolne(rok: int) -> set[_dt.date]:
    """Dni ustawowo wolne od pracy (ustawa z 18.01.1951 r., ze zm. —
    od 2025 r. także 24 grudnia)."""
    wielkanoc = _wielkanoc(rok)
    stale = [(1, 1), (1, 6), (5, 1), (5, 3), (8, 15), (11, 1), (11, 11),
             (12, 25), (12, 26)]
    if rok >= 2025:
        stale.append((12, 24))
    wolne = {_dt.date(rok, m, d) for m, d in stale}
    wolne |= {wielkanoc, wielkanoc + _dt.timedelta(days=1),
              wielkanoc + _dt.timedelta(days=49),   # Zielone Świątki
              wielkanoc + _dt.timedelta(days=60)}   # Boże Ciało
    return wolne


def _dzien_roboczy(data: _dt.date) -> bool:
    return data.weekday() < 5 and data not in dni_wolne(data.year)


def _przesun_na_roboczy(data: _dt.date) -> tuple[_dt.date, bool]:
    przesuniety = False
    while not _dzien_roboczy(data):
        data += _dt.timedelta(days=1)
        przesuniety = True
    return data, przesuniety


def _data(tekst: str) -> _dt.date:
    try:
        return _dt.date.fromisoformat(tekst)
    except ValueError as blad:
        raise BladNarzedzia(f"Data w formacie RRRR-MM-DD: {tekst}") from blad


def _koniec_terminu(poczatek: _dt.date, liczba: int, jednostka: str) -> _dt.date:
    if jednostka == "dni":
        return poczatek + _dt.timedelta(days=liczba)
    if jednostka == "tygodnie":
        return poczatek + _dt.timedelta(weeks=liczba)
    if jednostka in ("miesiące", "miesiace"):
        miesiac = poczatek.month - 1 + liczba
        rok = poczatek.year + miesiac // 12
        miesiac = miesiac % 12 + 1
        dzien = min(poczatek.day, calendar.monthrange(rok, miesiac)[1])
        return _dt.date(rok, miesiac, dzien)
    if jednostka == "lata":
        try:
            return poczatek.replace(year=poczatek.year + liczba)
        except ValueError:
            return _dt.date(poczatek.year + liczba, 2, 28)
    raise BladNarzedzia(f"Jednostka spoza słownika: {jednostka} "
                        "(dni · tygodnie · miesiące · lata)")


SPOSOBY_DORECZENIA = [
    {"sposob": "doręczenie właściwe", "opis": "do rąk adresata; termin biegnie "
     "od dnia doręczenia", "podstawa": "art. 133 k.p.c."},
    {"sposob": "doręczenie zastępcze", "opis": "dorosłemu domownikowi, "
     "administracji, sołtysowi", "podstawa": "art. 138 k.p.c."},
    {"sposob": "podwójne zawiadomienie (awizo)", "opis": "skutek doręczenia "
     "z upływem 14. dnia od pierwszego zawiadomienia przy dwukrotnym awizie "
     "(7+7)", "podstawa": "art. 139 § 1 k.p.c."},
    {"sposob": "doręczenie komornicze pozwu", "opis": "gdy pozwany nie "
     "odebrał pisma wywołującego potrzebę obrony praw — zlecenie komornikowi "
     "w terminie 2 miesięcy", "podstawa": "art. 139(1) k.p.c."},
    {"sposob": "portal informacyjny (pełnomocnik zawodowy)", "opis": "skutek "
     "doręczenia z chwilą zapoznania się, najpóźniej z upływem 14 dni od "
     "umieszczenia", "podstawa": "art. 131(1a) k.p.c."},
    {"sposob": "e-doręczenia (adres do doręczeń elektronicznych)",
     "opis": "skutek wg dowodu otrzymania; podmioty publiczne i zawodowe "
     "sukcesywnie objęte obowiązkiem", "podstawa": "ustawa z 18.11.2020 r. "
     "o doręczeniach elektronicznych"},
]


def zarejestruj(mcp) -> None:

    @narzedzie(mcp, rodzina="terminy", tryb="odczyt",
               opis="Rachunek terminu reakcji: data końcowa, liczba dni, "
                    "przesunięcie z soboty/dnia wolnego, klauzula pilności "
                    "(do 7 dni włącznie — bieg przyspieszony).")
    def terminy_rachunek(data_poczatkowa: str, liczba: int,
                         jednostka: str = "dni") -> dict:
        poczatek = _data(data_poczatkowa)
        koniec = _koniec_terminu(poczatek, liczba, jednostka)
        koniec_po_przesunieciu, przesuniety = _przesun_na_roboczy(koniec)
        dzis = _dt.date.today()
        pozostalo = (koniec_po_przesunieciu - dzis).days
        return wykonane("terminy_rachunek", {
            "data_poczatkowa": poczatek.isoformat(),
            "termin": f"{liczba} {jednostka}",
            "koniec_terminu": koniec_po_przesunieciu.isoformat(),
            "przesuniecie_z_dnia_wolnego": przesuniety,
            "dni_pozostalo": pozostalo,
            "klauzula_pilnosci": 0 <= pozostalo <= 7,
            "po_terminie": pozostalo < 0,
            "podstawa_rachunku": "art. 111–115 k.c. w zw. z art. 165 § 1 k.p.c."})

    @narzedzie(mcp, rodzina="terminy", tryb="odczyt",
               opis="Rachunek rozszerzony: łańcuch zdarzeń terminowych "
                    "(np. doręczenie → wniosek o uzasadnienie → apelacja) "
                    "z datami końcowymi każdego ogniwa.")
    def terminy_rachunek_rozszerzony(ogniwa: list[dict]) -> dict:
        wyniki: list[dict] = []
        for polozenie, ogniwo in enumerate(ogniwa, start=1):
            try:
                poczatek = _data(ogniwo["data_poczatkowa"])
                liczba = int(ogniwo["liczba"])
            except (KeyError, TypeError) as brak:
                raise BladNarzedzia(
                    f"Ogniwo {polozenie}: brak wymaganego pola "
                    f"({brak}); wymagane: data_poczatkowa, liczba "
                    "(opcjonalnie jednostka, czynnosc)") from brak
            jednostka = ogniwo.get("jednostka", "dni")
            koniec = _koniec_terminu(poczatek, liczba, jednostka)
            koniec, przesuniety = _przesun_na_roboczy(koniec)
            wyniki.append({
                "ogniwo": polozenie,
                "czynnosc": ogniwo.get("czynnosc", ""),
                "data_poczatkowa": poczatek.isoformat(),
                "termin": f"{liczba} {jednostka}",
                "koniec_terminu": koniec.isoformat(),
                "przesuniecie_z_dnia_wolnego": przesuniety})
        najblizszy = min(wyniki, key=lambda w: w["koniec_terminu"])
        return wykonane("terminy_rachunek_rozszerzony",
                        {"ogniwa": wyniki, "najblizszy_koniec": najblizszy})

    @narzedzie(mcp, rodzina="terminy", tryb="odczyt",
               opis="Przedawnienie roszczenia: termin, koniec roku "
                    "kalendarzowego, data przedawnienia (art. 118, 442(1) "
                    "k.c. i terminy szczególne).")
    def terminy_przedawnienie(data_wymagalnosci: str,
                              rodzaj_roszczenia: str = "ogólne") -> dict:
        wymagalnosc = _data(data_wymagalnosci)
        katalog = {
            "ogólne": (6, "lata", "art. 118 k.c.", True),
            "okresowe": (3, "lata", "art. 118 k.c.", True),
            "działalność gospodarcza": (3, "lata", "art. 118 k.c.", True),
            "deliktowe": (3, "lata", "art. 442(1) § 1 k.c. — od dowiedzenia "
                          "się o szkodzie i osobie zobowiązanej; nie później "
                          "niż 10 lat od zdarzenia", False),
            "sprzedaż w zakresie przedsiębiorstwa": (2, "lata",
                                                     "art. 554 k.c.", True),
            "umowa o dzieło": (2, "lata", "art. 646 k.c.", True),
            "najem — roszczenia z art. 677": (1, "lata", "art. 677 k.c.",
                                              False),
            "stwierdzone prawomocnym orzeczeniem": (6, "lata",
                                                    "art. 125 § 1 k.c.", True),
        }
        if rodzaj_roszczenia not in katalog:
            raise BladNarzedzia(
                f"Rodzaj spoza katalogu: {rodzaj_roszczenia}. Katalog: "
                f"{', '.join(katalog)}")
        liczba, jednostka, podstawa, koniec_roku = katalog[rodzaj_roszczenia]
        koniec = _koniec_terminu(wymagalnosc, liczba, jednostka)
        if koniec_roku and liczba >= 2:
            koniec = _dt.date(koniec.year, 12, 31)  # art. 118 zd. 2 k.c.
        return wykonane("terminy_przedawnienie", {
            "data_wymagalnosci": wymagalnosc.isoformat(),
            "rodzaj_roszczenia": rodzaj_roszczenia,
            "termin": f"{liczba} {jednostka}",
            "data_przedawnienia": koniec.isoformat(),
            "przedawnione_na_dzis": koniec < _dt.date.today(),
            "podstawa": podstawa,
            "zastrzezenie": "podstawę potwierdzić w DANACO LEX przy użyciu "
                            "w piśmie (kontrola Pochodzenia źródeł prawa)"})

    @narzedzie(mcp, rodzina="terminy", tryb="odczyt",
               opis="Katalog sposobów doręczenia z chwilą skutku doręczenia "
                    "i podstawą (doręczenie właściwe, zastępcze, awizo, "
                    "portal informacyjny, e-doręczenia, komornicze).")
    def terminy_sposoby_doreczenia() -> dict:
        return wykonane("terminy_sposoby_doreczenia",
                        {"sposoby": SPOSOBY_DORECZENIA,
                         "zastrzezenie": "podstawy potwierdzić w DANACO LEX "
                                         "przy użyciu w piśmie"})
