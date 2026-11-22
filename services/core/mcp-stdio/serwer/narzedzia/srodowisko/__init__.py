# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rodzina srodowisko (1 narzędzie) — rozpoznanie stanu środowiska pracy."""
from __future__ import annotations

import os
import platform
from pathlib import Path

from serwer.modul_glowny.kontrakt_odpowiedzi import narzedzie, wykonane
from serwer.modul_glowny.otoczenie_sprawy import sciezka_repertorium, sciezka_spraw
from serwer.modul_glowny.rejestr_narzedzi import REJESTR


def zarejestruj(mcp) -> None:

    @narzedzie(mcp, rodzina="srodowisko", tryb="odczyt",
               opis="Rozpoznanie stanu środowiska pracy: wykaz narzędzi, "
                    "rodziny, repertorium, wersje składników.")
    def srodowisko() -> dict:
        repertorium = sciezka_repertorium()
        sprawy = sciezka_spraw()
        liczba_spraw = (sum(1 for t in sprawy.iterdir() if t.is_dir())
                        if sprawy.exists() else 0)
        return wykonane("srodowisko", {
            "serwer": "danaco-lexai-pro",
            "wydawca": "Danaco Core CRS",
            "narzedzia_lacznie": REJESTR.liczba(),
            "rodziny": REJESTR.rodziny(),
            "wykaz_narzedzi": REJESTR.wykaz(),
            "niepowodzenia_rejestracji": REJESTR.niepowodzenia_rejestracji,
            "repertorium": str(repertorium),
            "repertorium_istnieje": repertorium.exists(),
            "liczba_spraw": liczba_spraw,
            "python": platform.python_version(),
            "system": platform.platform(),
            "transport": os.environ.get("DANACO_MCP_TRANSPORT", "stdio"),
        })
