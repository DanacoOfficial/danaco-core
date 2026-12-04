# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Kontrakt odpowiedzi narzędzia.

Każde narzędzie zwraca odpowiedź o jednolitym kształcie:
    {"stan": "wykonane" | "niepowodzenie" | "zapowiedz",
     "narzedzie": <nazwa>, "wynik": <treść> | None,
     "przyczyna": <opis niepowodzenia> | None}

Dekorator `narzedzie` zgłasza funkcję do rejestru, rejestruje ją w serwerze
FastMCP i opakowuje wykonanie w kontrakt odpowiedzi z obsługą niepowodzeń
(łagodna degradacja: niepowodzenie jednego narzędzia nie przerywa serwera).

Rozdział komunikatów o niepowodzeniu:
  · niepowodzenie merytoryczne (BladNarzedzia) — przyczyna czytelna dla
    Operatora przekazywana wprost do klienta;
  · niepowodzenie nieoczekiwane (inny wyjątek) — pełny ślad trafia
    WYŁĄCZNIE do dziennika serwera (logging → journal), a do klienta wraca
    krótki komunikat bez ścieżek systemowych i nazw wewnętrznych.
"""
from __future__ import annotations

import functools
import logging
from typing import Any, Callable

from .rejestr_narzedzi import REJESTR, WpisNarzedzia

_dziennik = logging.getLogger("danaco-lexai-pro")


class BladNarzedzia(Exception):
    """Niepowodzenie merytoryczne narzędzia — przyczyna przekazywana wprost."""


def wykonane(narzedzie: str, wynik: Any) -> dict:
    return {"stan": "wykonane", "narzedzie": narzedzie, "wynik": wynik,
            "przyczyna": None}


def niepowodzenie(narzedzie: str, przyczyna: str) -> dict:
    return {"stan": "niepowodzenie", "narzedzie": narzedzie, "wynik": None,
            "przyczyna": przyczyna}


def zapowiedz(narzedzie: str, przyczyna: str, wynik: Any = None) -> dict:
    """Stan „zapowiedz" — składnik jeszcze niedostępny (np. LEX w aktualizacji)."""
    return {"stan": "zapowiedz", "narzedzie": narzedzie, "wynik": wynik,
            "przyczyna": przyczyna}


def narzedzie(mcp, *, rodzina: str, tryb: str, wersja: str = "1.0.0",
              opis: str = "") -> Callable:
    """Dekorator: zgłoszenie do rejestru + rejestracja w FastMCP + kontrakt."""

    def dekorator(funkcja: Callable) -> Callable:
        nazwa = funkcja.__name__

        @functools.wraps(funkcja)
        def opakowanie(*argumenty, **nazwane) -> dict:
            try:
                wynik = funkcja(*argumenty, **nazwane)
                if isinstance(wynik, dict) and wynik.get("stan") in (
                        "wykonane", "niepowodzenie", "zapowiedz"):
                    return wynik
                return wykonane(nazwa, wynik)
            except BladNarzedzia as blad:
                return niepowodzenie(nazwa, str(blad))
            except Exception:
                # Pełny ślad wyłącznie do dziennika serwera; do klienta
                # krótki komunikat bez ścieżek i nazw wewnętrznych.
                _dziennik.exception("Niepowodzenie nieoczekiwane narzędzia %s",
                                    nazwa)
                return niepowodzenie(
                    nazwa, f"Niepowodzenie wykonania narzędzia „{nazwa}” — "
                           "szczegóły odnotowano w dzienniku serwera.")

        REJESTR.zglos(WpisNarzedzia(nazwa=nazwa, rodzina=rodzina, tryb=tryb,
                                    wersja=wersja, opis=opis or (funkcja.__doc__ or "").strip().splitlines()[0] if (opis or funkcja.__doc__) else ""))
        mcp.tool(name=nazwa, description=opis or (funkcja.__doc__ or nazwa))(opakowanie)
        return opakowanie

    return dekorator
