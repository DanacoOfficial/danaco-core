#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Konfiguracja domeny terminów: stan prawny, status i progi operacyjne.

Długości terminów ustawowych utrzymuje ``dane_terminow.py`` (tabela per rodzaj
pisma i rodzaj postępowania, z podstawą prawną i datą stanu prawnego). Tu tylko
znacznik stanu prawnego i luźny próg operacyjny, wszystko nadpisywalne przez
zmienne środowiskowe (bez zaszytych na sztywno wartości).
"""
from __future__ import annotations

import os

STAN_PRAWNY_NA = os.environ.get("DANACO_TERMINY_STAN_PRAWNY_NA", "2026-01-01")
STATUS_WERYFIKACJI = os.environ.get(
    "DANACO_TERMINY_STATUS_WERYFIKACJI", "wymaga_weryfikacji_aktualnosci")


def _srodowiskowa_liczba(nazwa: str, domyslna: int) -> int:
    surowy = os.environ.get(nazwa)
    if surowy is None or surowy.strip() == "":
        return domyslna
    try:
        return int(surowy)
    except ValueError:
        return domyslna


# Pozostało nie więcej niż N dni -> ostrzeżenie o bliskim upływie terminu.
PROG_OSTRZEZENIA_DNI = _srodowiskowa_liczba("DANACO_TERMINY_PROG_OSTRZEZENIA_DNI", 3)


def metadane_stanu_prawnego() -> dict:
    return {"stan_prawny_na": STAN_PRAWNY_NA, "status_weryfikacji": STATUS_WERYFIKACJI}


def ostrzezenie_o_aktualnosci(podstawa: str | None = None) -> str:
    trzon = (
        f"Termin ustalony na podstawie stanu prawnego na {STAN_PRAWNY_NA} "
        f"(status: {STATUS_WERYFIKACJI}) — podlega weryfikacji aktualności"
    )
    if podstawa:
        trzon += f" wobec: {podstawa}"
    return trzon + "."
