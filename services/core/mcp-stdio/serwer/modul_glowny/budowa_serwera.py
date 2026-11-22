# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Budowa serwera MCP Danaco LexAI Pro.

Tworzy serwer FastMCP i rejestruje rodziny narzędzi. Rejestracja jest
odporna: niepowodzenie jednej rodziny nie przerywa uruchomienia — trafia
do wykazu niepowodzeń rejestracji, widocznego w narzędziu `srodowisko`.
"""
from __future__ import annotations

import importlib
import traceback

from mcp.server.fastmcp import FastMCP

from .rejestr_narzedzi import REJESTR

NAZWA_SERWERA = "danaco-lexai-pro"

# Rodziny narzędzi w kolejności rejestracji (14 rodzin — 69 narzędzi).
RODZINY = (
    "srodowisko",
    "dokument",
    "akta",
    "rejestr",
    "repertorium",
    "dziennik",
    "terminy",
    "koszty",
    "sprawy",
    "korelacje",
    "graf",
    "kontrola",
    "zloz",
    "lex",
)


def zbuduj_serwer() -> FastMCP:
    mcp = FastMCP(NAZWA_SERWERA)
    for rodzina in RODZINY:
        try:
            modul = importlib.import_module(f"serwer.narzedzia.{rodzina}")
            modul.zarejestruj(mcp)
        except Exception:
            REJESTR.niepowodzenia_rejestracji.append(
                f"{rodzina}: {traceback.format_exc(limit=2)}")
    return mcp
