#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Danaco Core LexAI Pro — cienki punkt wejścia serwera MCP
========================================================

Implementacja mieszka w pakiecie serwer/: rdzen/ (odpowiedz, rejestr, kontekst,
budowa, transport) + narzedzia/ (rodziny narzędzi). Ten plik trzyma zgodność
z bootstrap.py i .mcp.json.

Uruchomienie (przez .mcp.json / bootstrap): python bootstrap.py  (transport stdio).
Tryb zdalny (VPS):  DANACO_MCP_TRANSPORT=http → streamable HTTP + token Bearer.
Tryb diagnostyczny: python serwer/server.py --selftest
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Korzeń repozytorium na sys.path — by `import serwer.rdzen...` działał niezależnie
# od katalogu roboczego, z którego uruchomiono serwer.
_KATALOG_GLOWNY = Path(__file__).resolve().parents[1]
if str(_KATALOG_GLOWNY) not in sys.path:
    sys.path.insert(0, str(_KATALOG_GLOWNY))

from serwer.rdzen.budowa import selftest, serwer_albo_none  # noqa: E402
from serwer.rdzen.kontekst import KontekstSerwera, zapewnij_lex_db  # noqa: E402

KONTEKST = KontekstSerwera()

# Baza kolekcji źródeł prawa jest zasobem serwerowym (dziesiątki GB) wskazywanym
# przez DANACO_LEX_DB — sprawdzenie dostępności przy starcie (bez pakowania z
# wtyczką). Brak bazy => narzędzia lex_* w trybie łagodnej degradacji.
zapewnij_lex_db(KONTEKST.lex_db)

mcp = serwer_albo_none(KONTEKST)


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest(mcp, KONTEKST)
    if mcp is None:
        return 3
    # Przełącznik transportu: brak/`stdio` = tryb domyślny; `http` = streamable HTTP.
    if KONTEKST.tryb_transportu() == "http":
        from serwer.rdzen.transport import uruchom_http
        return uruchom_http(serwer=mcp)
    mcp.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
