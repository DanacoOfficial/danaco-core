# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
serwer.rdzen — rdzeń serwera narzędziowego MCP Danaco Core LexAI Pro
===================================================================

Warstwa kodu wspólna dla wszystkich rodzin narzędzi:

  odpowiedz.py   — odpowiedz odpowiedzi {ok, dane|blad, wersja, ostrzezenia} +
                 klasa błędu domenowego DanacoBlad + dekorator @narzedzie
                 (kontrakt zwrotki KAŻDEGO narzędzia),
  rejestr.py   — rejestr narzędzi (nazwa, wersja, tryb, rodzina, opis) oraz
                 kanon rodzin i mechaniczny zakaz oznaczeń żargonowych,
  kontekst.py  — KontekstSerwera: cały stan procesu (dostępność środowiska,
                 tryb pracy, dostęp zapisu, blokady per sprawa, ślad prowenancji),
  budowa.py    — złożenie serwera FastMCP z rejestracji rodzin narzędzi,
  transport.py — przełącznik transportu stdio ↔ streamable HTTP (Bearer).

Rodziny narzędzi (serwer/narzedzia/*) są bezstanowe: każdy moduł rodziny
eksportuje `zarejestruj(mcp, kontekst)`; cały stan mieszka w KontekstSerwera.
"""
from __future__ import annotations
