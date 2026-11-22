# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Wyniki kontroli — słownik wartości i konstruktor wiersza kontroli.
==================================================================

Model uczciwości (kanon, rozdz. 5.2):
  • wynik POZYTYWNY  — kontrola przeprowadzona, brak uchybienia,
  • wynik NEGATYWNY  — kontrola przeprowadzona, uchybienie stwierdzone,
  • kontrola ODSTĄPIONA — kontroli nie przeprowadzono (brak danych albo
    zarządzone odstąpienie); odstąpienie NIE jest wynikiem pozytywnym i zawsze
    niesie adnotację przyczyny.

Zakaz odnotowania wyniku pozytywnego wbrew stanowi rzeczywistemu: brak danych
skutkuje wynikiem odstąpionym z adnotacją, nigdy fałszywym pozytywnym.
"""
from __future__ import annotations

import unicodedata as _ud

# ── Wynik kontroli (nigdy PASS/FAIL/POMINIĘTA) ──────────────────────────────
POZYTYWNY = "POZYTYWNY"
NEGATYWNY = "NEGATYWNY"
ODSTAPIONY = "ODSTAPIONY"

# ── Kategoria kontroli (wyznacza skutki wspólne) ────────────────────────────
KRYTYCZNA = "krytyczna"
BLOKUJACA = "blokująca"
WYSOKA = "wysoka"
SREDNIA = "średnia"
WARUNKOWA = "warunkowa"
BEZ_KATEGORII = "bez kategorii"


def wiersz(nazwa: str, przedmiot: str, kategoria: str, wynik: str, *,
           skutek: str = "", adnotacja: str | None = None,
           uwagi: list | None = None, metryki: dict | None = None) -> dict:
    """Buduje samoopisujący wiersz kontroli. `adnotacja` wymagana dla wyniku
    odstąpionego (przyczyna odstąpienia)."""
    return {
        "kontrola": nazwa,
        "przedmiot": przedmiot,
        "kategoria": kategoria,
        "wynik": wynik,
        "skutek_negatywnego": skutek,
        "adnotacja": adnotacja,
        "uwagi": list(uwagi or []),
        "metryki": dict(metryki or {}),
    }


# ── Normalizacja rodzaju postępowania (port aliasów z generacji 29.06) ───────
NIEROZPOZNANY = object()  # znacznik — rodzaju postępowania nie udało się rozpoznać

RODZAJE_POSTEPOWANIA_KANONICZNE = {
    "karny", "cywilny", "administracyjny", "podatkowy",
    "pracowniczy", "ubezpieczeniowy",
}

# Profile pism będących środkami zaskarżenia (warunek kontroli Poprawności zarzutów).
PROFILE_SRODKA_ZASKARZENIA = {
    "apelacja", "zazalenie", "kasacja", "skarga_kasacyjna",
    "skarga_wsa", "sprzeciw", "skarga",
}

_ALIASY_RODZAJOW_POSTEPOWANIA = {
    "cywilny": "cywilny", "cywilne": "cywilny", "cywilna": "cywilny", "civil": "cywilny",
    "karny": "karny", "karne": "karny", "karna": "karny", "criminal": "karny",
    "administracyjny": "administracyjny", "administracyjne": "administracyjny",
    "administracyjna": "administracyjny", "administracja": "administracyjny",
    "admin": "administracyjny", "administrative": "administracyjny",
    "podatkowy": "podatkowy", "podatkowe": "podatkowy", "podatkowa": "podatkowy",
    "podatek": "podatkowy", "tax": "podatkowy",
    "pracowniczy": "pracowniczy", "pracownicze": "pracowniczy",
    "pracownicza": "pracowniczy", "pracy": "pracowniczy",
    "praca": "pracowniczy", "labor": "pracowniczy",
    "ubezpieczeniowy": "ubezpieczeniowy", "ubezpieczeniowe": "ubezpieczeniowy",
    "ubezpieczeniowa": "ubezpieczeniowy", "ubezpieczen": "ubezpieczeniowy",
    "zus": "ubezpieczeniowy", "insurance": "ubezpieczeniowy",
    # aliasy kodeksów polskich (typowy wpis: 'KPC' zamiast 'cywilny')
    "kpc": "cywilny", "kc": "cywilny",
    "kpk": "karny", "kk": "karny",
    "kpa": "administracyjny", "ppsa": "administracyjny",
    "op": "podatkowy", "ord": "podatkowy",
    "kp": "pracowniczy", "sus": "ubezpieczeniowy",
}


def _bez_diakrytykow(s: str) -> str:
    nfkd = _ud.normalize("NFKD", s)
    return "".join(c for c in nfkd if not _ud.combining(c)).lower().strip()


def normalizuj_rodzaj_postepowania(wartosc: str):
    """Zwraca kanoniczną nazwę rodzaju postępowania albo znacznik NIEROZPOZNANY.
    Akceptuje liczbę mnogą/pojedynczą, polskie znaki, ASCII, synonimy angielskie,
    skróty kodeksów."""
    if not wartosc:
        return NIEROZPOZNANY
    klucz = _bez_diakrytykow(str(wartosc))
    if klucz in RODZAJE_POSTEPOWANIA_KANONICZNE:
        return klucz
    return _ALIASY_RODZAJOW_POSTEPOWANIA.get(klucz, NIEROZPOZNANY)
