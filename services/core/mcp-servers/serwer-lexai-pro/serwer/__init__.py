# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
serwer — pakiet serwera narzędziowego MCP Danaco Core LexAI Pro
===============================================================

  rdzen/     — odpowiedz odpowiedzi, rejestr narzędzi, kontekst serwera, budowa,
               przełącznik transportu (stdio ↔ streamable HTTP),
  wspolne/   — progi, enumy, typy, fasada logowania,
  narzedzia/ — rodziny narzędzi (każda eksportuje `zarejestruj(mcp, kontekst)`),
  server.py  — cienki punkt wejścia (zgodność z bootstrap.py i .mcp.json).
"""
from __future__ import annotations
