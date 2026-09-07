# -*- coding: utf-8 -*-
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
from .narzedzia import zarejestruj
from .samosprawdzalnosc import (
    zapewnij_baze, zweryfikuj_baze, weryfikuj_integralnosc,
    aktualizuj_manifest, stan,
)

__all__ = [
    "NawigatorLex", "SladZapytan", "WpisSladu", "zarejestruj",
    "zapewnij_baze", "zweryfikuj_baze", "weryfikuj_integralnosc",
    "aktualizuj_manifest", "stan",
]
