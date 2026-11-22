# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
serwer.wspolne.enumy — normalizacja wartości słownikowych
=========================================================

Prowadzący sprawę może pisać naturalnie, system rozpoznaje warianty.

Zasady:
  - mapy aliasów są niewrażliwe na wielkość liter,
  - polskie znaki diakrytyczne (ąęłńóśźż) traktowane jako równe ich ascii,
  - liczba pojedyncza/mnoga rozpoznawane,
  - synonimy angielskie tylko dla intuicyjnych pojęć,
  - zwracana wartość to zawsze forma KANONICZNA (z polskimi znakami).

Funkcja `podpowiedz_dla_enuma` generuje czytelny komunikat błędu z propozycją
najbliższego dopasowania (algorytm difflib).
"""
from __future__ import annotations

import unicodedata as _ud

NIEDOZWOLONA_WARTOSC = object()  # wartownik — wartości nie udało się znormalizować


def _bez_diakrytykow(s: str) -> str:
    """Usuwa polskie znaki diakrytyczne dla porównania niewrażliwego na wielkość i akcent."""
    nfkd = _ud.normalize("NFKD", s)
    return "".join(c for c in nfkd if not _ud.combining(c)).lower().strip()


# ───────────────────────────────────────────────────────────────────────────
# Rodzaj postępowania (droga i tryb)
# ───────────────────────────────────────────────────────────────────────────

_ALIASY_RODZAJOW = {
    "cywilny": "cywilny", "cywilne": "cywilny", "cywilna": "cywilny", "civil": "cywilny",
    "karny": "karny", "karne": "karny", "karna": "karny", "criminal": "karny",
    "administracyjny": "administracyjny", "administracyjne": "administracyjny",
    "administracyjna": "administracyjny", "administracja": "administracyjny",
    "admin": "administracyjny", "administrative": "administracyjny",
    "podatkowy": "podatkowy", "podatkowe": "podatkowy", "podatkowa": "podatkowy",
    "podatek": "podatkowy", "tax": "podatkowy",
    "pracowniczy": "pracowniczy", "pracownicze": "pracowniczy",
    "pracownicza": "pracowniczy", "pracy": "pracowniczy", "praca": "pracowniczy", "labor": "pracowniczy",
    "ubezpieczeniowy": "ubezpieczeniowy", "ubezpieczeniowe": "ubezpieczeniowy",
    "ubezpieczeniowa": "ubezpieczeniowy", "ubezpieczen": "ubezpieczeniowy",
    "zus": "ubezpieczeniowy", "insurance": "ubezpieczeniowy",
    # aliasy kodeksów polskich (typowy wpis: 'KPC' zamiast 'cywilny'). Bez tego kontrola
    # Dopuszczalności postępowania zwraca NIEDOZWOLONA_WARTOSC i blokuje bieg.
    "kpc": "cywilny", "kc": "cywilny",
    "kpk": "karny", "kk": "karny",
    "kpa": "administracyjny", "ppsa": "administracyjny",
    "op": "podatkowy", "ord": "podatkowy",
    "kp": "pracowniczy",
    "sus": "ubezpieczeniowy",
}


def normalizuj_rodzaj_postepowania(wartosc: str) -> str:
    """Zwraca kanoniczną nazwę rodzaju postępowania lub NIEDOZWOLONA_WARTOSC."""
    if not isinstance(wartosc, str):
        return NIEDOZWOLONA_WARTOSC
    return _ALIASY_RODZAJOW.get(_bez_diakrytykow(wartosc), NIEDOZWOLONA_WARTOSC)


# ───────────────────────────────────────────────────────────────────────────
# Rola strony postępowania
# ───────────────────────────────────────────────────────────────────────────

_ALIASY_ROL_STRONY = {
    "powod": "powód", "powódka": "powód", "powodka": "powód",
    "pozwany": "pozwany", "pozwana": "pozwany",
    "wnioskodawca": "wnioskodawca", "wnioskodawczyni": "wnioskodawca",
    "uczestnik": "uczestnik", "uczestniczka": "uczestnik",
    "interwenient": "interwenient", "interwenientka": "interwenient",
    "oskarzony": "oskarżony", "oskarzona": "oskarżony",
    "obwiniony": "obwiniony", "obwiniona": "obwiniony",
    "pokrzywdzony": "pokrzywdzony", "pokrzywdzona": "pokrzywdzony",
    "oskarzyciel": "oskarżyciel_subsydiarny",
    "oskarzyciel_subsydiarny": "oskarżyciel_subsydiarny",
    "subsydiarny": "oskarżyciel_subsydiarny",
    "skarzacy": "skarżący", "skarzaca": "skarżący",
    "strona_postepowania": "strona_postępowania", "strona": "strona_postępowania",
    "odwolujacy_sie": "odwołujący_się", "odwolujacy": "odwołujący_się",
    "wierzyciel": "wierzyciel", "dluznik": "dłużnik",
    "pelnomocnik": "pełnomocnik", "obronca": "obrońca",
}


def normalizuj_role_strony(wartosc: str) -> str:
    if not isinstance(wartosc, str):
        return NIEDOZWOLONA_WARTOSC
    klucz = _bez_diakrytykow(wartosc).replace(" ", "_").replace("-", "_")
    return _ALIASY_ROL_STRONY.get(klucz, NIEDOZWOLONA_WARTOSC)


# ───────────────────────────────────────────────────────────────────────────
# Rola dokumentu w aktach (inwentaryzacja i klasyfikacja)
# ───────────────────────────────────────────────────────────────────────────

_ALIASY_ROL_DOK = {
    "rdzen": "RDZENNY", "rdzeń": "RDZENNY", "rdzenny": "RDZENNY",
    "core": "RDZENNY", "kluczowy": "RDZENNY", "kluczowe": "RDZENNY",
    "glowny": "RDZENNY", "główny": "RDZENNY",
    "tlo": "TŁO", "tło": "TŁO", "background": "TŁO",
    "kontekst": "TŁO", "kontekstowy": "TŁO",
    "pomocniczy": "TŁO",
    "pomocnicze": "POMOCNICZE", "auxiliary": "POMOCNICZE", "aux": "POMOCNICZE",
}


def normalizuj_role_dokumentu(wartosc: str) -> str:
    if not isinstance(wartosc, str):
        return NIEDOZWOLONA_WARTOSC
    return _ALIASY_ROL_DOK.get(_bez_diakrytykow(wartosc), NIEDOZWOLONA_WARTOSC)


# ───────────────────────────────────────────────────────────────────────────
# Znaczenie procesowe dokumentu
# ───────────────────────────────────────────────────────────────────────────

_ALIASY_ZNACZENIA = {
    "wysoki": "wysoki", "wysokie": "wysoki", "wysoka": "wysoki",
    "high": "wysoki", "kluczowy": "wysoki", "krytyczny": "wysoki",
    "sredni": "średni", "średni": "średni", "srednie": "średni", "średnie": "średni",
    "srednia": "średni", "średnia": "średni", "medium": "średni", "umiarkowany": "średni",
    "niski": "niski", "niskie": "niski", "niska": "niski",
    "low": "niski", "marginalny": "niski", "pomocniczy": "niski",
}


def normalizuj_znaczenie(wartosc: str) -> str:
    if not isinstance(wartosc, str):
        return NIEDOZWOLONA_WARTOSC
    return _ALIASY_ZNACZENIA.get(_bez_diakrytykow(wartosc), NIEDOZWOLONA_WARTOSC)


# ───────────────────────────────────────────────────────────────────────────
# Rodzaj postępowania biegu (Główne / Pionowe / Poziome / w Sprawie)
# ───────────────────────────────────────────────────────────────────────────

_ALIASY_POSTEPOWAN = {
    "glowne": "GŁÓWNE", "główne": "GŁÓWNE", "glowny": "GŁÓWNE",
    "nowa": "GŁÓWNE", "nowa_sprawa": "GŁÓWNE", "start": "GŁÓWNE",
    "regular": "GŁÓWNE", "standardowy": "GŁÓWNE", "standard": "GŁÓWNE",
    "pionowe": "PIONOWE", "pionowy": "PIONOWE", "zaskarzenie": "PIONOWE",
    "apelacja": "PIONOWE", "instancja": "PIONOWE",
    "poziome": "POZIOME", "poziomy": "POZIOME", "incydentalne": "POZIOME",
    "wpadkowe": "POZIOME", "wpadkowy": "POZIOME",
    "w_sprawie": "W_SPRAWIE", "sprawie": "W_SPRAWIE", "aktualizacja": "W_SPRAWIE",
    "kontynuacja": "W_SPRAWIE", "zdarzenie": "W_SPRAWIE", "update": "W_SPRAWIE",
}


def normalizuj_postepowanie(wartosc: str) -> str:
    if not isinstance(wartosc, str):
        return NIEDOZWOLONA_WARTOSC
    klucz = _bez_diakrytykow(wartosc).replace(" ", "_").replace("-", "_")
    return _ALIASY_POSTEPOWAN.get(klucz, NIEDOZWOLONA_WARTOSC)


# ───────────────────────────────────────────────────────────────────────────
# Generator komunikatów błędu z podpowiedzią
# ───────────────────────────────────────────────────────────────────────────

def podpowiedz_dla_enuma(wartosc: str, dozwolone, nazwa_pola: str = "wartość") -> str:
    """Czytelny komunikat błędu dla nieprawidłowej wartości słownikowej.

    Zawiera: co wpisano, listę wartości dozwolonych oraz sugestię najbliższego
    dopasowania (difflib), jeśli istnieje.
    """
    import difflib
    dozwolone_sorted = sorted(dozwolone)
    propozycje = difflib.get_close_matches(
        str(wartosc).lower(),
        [str(d).lower() for d in dozwolone_sorted],
        n=1, cutoff=0.6)
    msg = (f"Wartość '{wartosc}' nie jest dozwolona dla pola '{nazwa_pola}'. "
           f"Dozwolone: {', '.join(dozwolone_sorted)}.")
    if propozycje:
        propozycja = propozycje[0]
        oryg = next((d for d in dozwolone_sorted if str(d).lower() == propozycja), propozycja)
        msg += f" Czy chodziło o '{oryg}'?"
    return msg
