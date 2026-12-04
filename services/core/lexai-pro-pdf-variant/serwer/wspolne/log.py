# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
serwer.wspolne.log — fasada logowania serwera Danaco Core LexAI Pro
===================================================================

W produkcie prawniczym ślad decyzji (które kontrole, jakie progi, jakie
blokady) ma wartość audytową, nie tylko diagnostyczną. Ta fasada daje jeden
punkt konfiguracji poziomu logów dla całego serwera, bez rozsypywania print().

Kontrakt transportu stdio: logi NIGDY nie idą na stdout — serwer MCP rozmawia
z klientem po stdio, więc każdy bajt na stdout psułby protokół. Logujemy na
stderr.

Użycie:
    from serwer.wspolne.log import pobierz_log
    log = pobierz_log(__name__)
    log.info("Kontrola Pochodzenia źródeł prawa — wynik pozytywny (%d/%d)", a, b)

Poziom: zmienna środowiskowa DANACO_LOG_LEVEL (domyślnie WARNING).
"""
from __future__ import annotations

import logging
import os
import sys

_SKONFIGUROWANO = False


def _konfiguruj() -> None:
    global _SKONFIGUROWANO
    if _SKONFIGUROWANO:
        return
    poziom = os.environ.get("DANACO_LOG_LEVEL", "WARNING").upper()
    handler = logging.StreamHandler(sys.stderr)  # NIGDY stdout (kanał protokołu MCP)
    handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    ))
    log_glowny = logging.getLogger("danaco")
    log_glowny.setLevel(getattr(logging, poziom, logging.WARNING))
    if not log_glowny.handlers:
        log_glowny.addHandler(handler)
    log_glowny.propagate = False
    _SKONFIGUROWANO = True


def pobierz_log(nazwa: str) -> logging.Logger:
    """Zwraca logger w przestrzeni 'danaco.*' z jednolitą konfiguracją."""
    _konfiguruj()
    krotka = nazwa.split(".")[-1] if nazwa else "serwer"
    return logging.getLogger(f"danaco.{krotka}")
