# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
DANACO LEX — moduł kolekcji źródeł prawa
=========================================

Zaplecze kontroli Pochodzenia źródeł prawa i Wierności przywołań. Trzy wymiary
wyszukiwania (dokładny/pełnotekstowy, morfologiczny, znaczeniowy) ze scaleniem
w jeden porządek trafności, ślad zapytań (prowenancja), pomiar wierności
przywołania, kontrola wejścia orzeczenia, znacznik aktualności i samosprawdzalność.
Baza jest zasobem serwerowym (dziesiątki GB) wskazywanym przez DANACO_LEX_DB —
nie jest pakowana z wtyczką; wyszukiwanie LEX realizuje serwer, który ją posiada.

Publiczne:
  NawigatorLex, SladZapytan, WpisSladu   — nawigator i ślad zapytań
  zarejestruj(mcp, kontekst)             — rejestracja narzędzi lex_* (kontrakt rodziny)
  zapewnij_baze, zweryfikuj_baze          — dostawa i weryfikacja bazy
"""
from __future__ import annotations

from .nawigator import NawigatorLex, SladZapytan, WpisSladu
from .narzedzia import zarejestruj as _zarejestruj_lokalnie
from . import przekaznik as _przekaznik
from . import nawigator_api as _nawigator_api


def zarejestruj(mcp, kontekst) -> None:
    """Kontrakt rodziny. Gdy ustawiono DANACO_LEX_API_URL — backend API LEX v2 (PostgreSQL);
    gdy DANACO_LEX_ZDALNY — narzedzia lex_*
    przekazuja wywolania laczem prywatnym do serwera trzymajacego baze;
    w przeciwnym razie dzialaja lokalnie na pliku bazy."""
    if _nawigator_api.wlaczony():
        # Backend API LEX v2: narzędzia lex_* działają na ctx.nav() (NawigatorApi),
        # więc ślad prowenancji i kontrole sprawy działają bez zmian.
        return _zarejestruj_lokalnie(mcp, kontekst)
    if _przekaznik.wlaczony():
        return _przekaznik.zarejestruj(mcp, kontekst)
    return _zarejestruj_lokalnie(mcp, kontekst)
from .samosprawdzalnosc import (
    zapewnij_baze, zweryfikuj_baze, weryfikuj_integralnosc,
    aktualizuj_manifest, stan,
)

__all__ = [
    "NawigatorLex", "SladZapytan", "WpisSladu", "zarejestruj",
    "zapewnij_baze", "zweryfikuj_baze", "weryfikuj_integralnosc",
    "aktualizuj_manifest", "stan",
]
