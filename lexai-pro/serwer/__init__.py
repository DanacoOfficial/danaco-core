# -*- coding: utf-8 -*-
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
