#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Narzędzia serwera domeny terminów — opakowane w odpowiedź wyniku.

Każda funkcja zwraca odpowiedź {ok, dane, wersja, ostrzezenia} albo {ok, blad,
wersja}. Ostrzeżenie o weryfikacji aktualności niesione jest osobno (pole
``ostrzezenia`` odpowiedzi), a nie w danych.

Rejestracja jest transportowo neutralna: ``REJESTR_NARZEDZI`` opisuje narzędzia,
a ``zarejestruj(serwer)`` wpina je do dowolnego serwera MCP (stdio lub streamable
HTTP z nagłówkiem Bearer — o wyborze transportu decyduje warstwa rdzenia przez
zmienną środowiskową; ten moduł nie zna transportu).
"""
from __future__ import annotations

from typing import Optional

from . import konfiguracja as kfg
from . import rachunek_terminu as rt
from .dane_terminow import SPOSOBY_DORECZENIA, liczba_skonfigurowanych_terminow
from .odpowiedz import Wynik, narzedzie

WERSJA = "terminy/1.0"


@narzedzie(WERSJA)
def terminy_rachunek(
    rodzaj_pisma: str,
    rodzaj_postepowania: str,
    data_zdarzenia: Optional[str] = None,
    data_wniesienia: Optional[str] = None,
    dzien_odniesienia: Optional[str] = None,
) -> Wynik:
    """Rachunek terminu wniesienia pisma/podjęcia czynności."""
    dane = rt.rachunek_terminu(rodzaj_pisma, rodzaj_postepowania,
                               data_zdarzenia, data_wniesienia, dzien_odniesienia)
    dane["metadane_stanu_prawnego"] = kfg.metadane_stanu_prawnego()
    ostrzezenia = []
    if dane.get("znany"):
        ostrzezenia.append(kfg.ostrzezenie_o_aktualnosci(dane.get("podstawa_prawna")))
    return Wynik(dane, ostrzezenia)


@narzedzie(WERSJA)
def terminy_rachunek_rozszerzony(
    rodzaj_pisma: str,
    rodzaj_postepowania: str,
    data_zdarzenia: Optional[str] = None,
    data_wniesienia: Optional[str] = None,
    sposob_doreczenia: str = "nieustalony",
    dzien_odniesienia: Optional[str] = None,
    margines_dni: int = 2,
) -> Wynik:
    """Rachunek terminu z analizą sposobu doręczenia, stanem i zaleceniami."""
    dane = rt.rachunek_terminu_rozszerzony(
        rodzaj_pisma, rodzaj_postepowania, data_zdarzenia, data_wniesienia,
        sposob_doreczenia, dzien_odniesienia, margines_dni)
    dane["metadane_stanu_prawnego"] = kfg.metadane_stanu_prawnego()
    ostrzezenia = []
    if dane.get("znany"):
        ostrzezenia.append(kfg.ostrzezenie_o_aktualnosci(dane.get("podstawa_prawna")))
    return Wynik(dane, ostrzezenia)


@narzedzie(WERSJA)
def terminy_przedawnienie(
    data_poczatku: str,
    lata: int = 0,
    miesiace: int = 0,
    dzien_odniesienia: Optional[str] = None,
    opis: str = "",
    koniec_roku_kalendarzowego: Optional[bool] = None,
) -> Wynik:
    """Rachunek przedawnienia roszczenia (materialny)."""
    dane = rt.rachunek_przedawnienia(
        data_poczatku, lata, miesiace, dzien_odniesienia, opis,
        koniec_roku_kalendarzowego)
    dane["metadane_stanu_prawnego"] = kfg.metadane_stanu_prawnego()
    return Wynik(dane, [kfg.ostrzezenie_o_aktualnosci(dane.get("podstawa_prawna"))])


@narzedzie(WERSJA)
def terminy_sposoby_doreczenia() -> Wynik:
    """Katalog sposobów doręczenia i ich wpływu na pewność daty zdarzenia."""
    return Wynik({
        "sposoby_doreczenia": SPOSOBY_DORECZENIA,
        "liczba_skonfigurowanych_terminow": liczba_skonfigurowanych_terminow(),
        "metadane_stanu_prawnego": kfg.metadane_stanu_prawnego(),
    })


REJESTR_NARZEDZI = {
    "terminy_rachunek": {
        "funkcja": terminy_rachunek,
        "opis": "Rachunek terminu wniesienia pisma: data upływu, liczba dni "
                "pozostałych, reguła końca terminu na dzień wolny albo sobotę.",
    },
    "terminy_rachunek_rozszerzony": {
        "funkcja": terminy_rachunek_rozszerzony,
        "opis": "Rachunek terminu z analizą sposobu doręczenia, stanem "
                "(pewny/wymaga_weryfikacji/ryzykowny/uchybiony) i zaleceniami.",
    },
    "terminy_przedawnienie": {
        "funkcja": terminy_przedawnienie,
        "opis": "Rachunek przedawnienia roszczenia z regułą końca roku "
                "kalendarzowego (art. 118 zd. 2 KC).",
    },
    "terminy_sposoby_doreczenia": {
        "funkcja": terminy_sposoby_doreczenia,
        "opis": "Katalog sposobów doręczenia i pewności daty zdarzenia.",
    },
}


def zarejestruj(serwer, kontekst=None) -> list[str]:
    """Wpina narzędzia domeny w serwer MCP (transportowo neutralnie).

    ``serwer`` powinien udostępniać dekorator ``tool(name=..., description=...)``
    zgodny z FastMCP. Gdy przekazano ``kontekst`` rdzenia, każde narzędzie trafia
    także do katalogu kontraktów (rejestr_narzedzi) — poddaje jego nazwę
    mechanicznej kontroli zakazu żargonu. Tryb RO: kalkulatory nie modyfikują
    stanu sprawy. Zwraca listę nazw zarejestrowanych narzędzi.
    """
    zarejestrowane = []
    for nazwa, wpis in REJESTR_NARZEDZI.items():
        serwer.tool(name=nazwa, description=wpis["opis"],
                    structured_output=False)(wpis["funkcja"])
        if kontekst is not None:
            kontekst.rejestr_narzedzi.dodaj(
                nazwa=nazwa, wersja=WERSJA, tryb="RO", opis=wpis["opis"])
        zarejestrowane.append(nazwa)
    return zarejestrowane
