# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Konfiguracja testow zestawu GENERATORY + KALKULATORY.

Dodaje katalog_glowny repozytorium na sys.path (tak jak robi to selftest serwera —
serwer/server.py), by narzedzia importowaly sie jako pakiet
``serwer.narzedzia.<domena>...``. Dostarcza tez wspolne asercje kontraktu
odpowiedzi uzywane przez wszystkie moduly tego zestawu.

Testy sa czyste od zaslepek: wolaja realne funkcje narzedzi na danych
syntetycznych i sprawdzaja kontrakt odpowiedzi oraz wartosci rachunku.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Skład PDF wyłączony na czas testów (DOCX-only) — deterministycznie i szybko,
# bez oczekiwania na limit czasu programu LibreOffice/Word. setdefault pozwala
# nadpisać, gdy ktoś celowo testuje ścieżkę PDF.
os.environ.setdefault("DANACO_PDF_ENGINE", "off")

# tests/generatory/conftest.py -> parents[2] == katalog_glowny repozytorium
_KORZEN = Path(__file__).resolve().parents[2]
if str(_KORZEN) not in sys.path:
    sys.path.insert(0, str(_KORZEN))


def sprawdz_odpowiedz(wynik) -> dict:
    """Asercja wspolnego kontraktu odpowiedzi (sukces albo blad).

    Sukces: {ok:True, dane, wersja:str, ostrzezenia:list[str]}.
    Blad:   {ok:False, blad:{kod:str, opis:str, szczegoly}, wersja:str}.
    Zwraca odpowiedź do dalszych, szczegolowych asercji.
    """
    assert isinstance(wynik, dict), "odpowiedz musi byc slownikiem"
    assert "ok" in wynik, "odpowiedz musi miec pole 'ok'"
    assert isinstance(wynik["wersja"], str) and wynik["wersja"], "wersja: niepusty str"
    if wynik["ok"]:
        assert "dane" in wynik, "odpowiedz sukcesu niesie 'dane'"
        assert isinstance(wynik["ostrzezenia"], list), "ostrzezenia: lista"
        assert all(isinstance(o, str) for o in wynik["ostrzezenia"])
        assert "blad" not in wynik, "sukces nie niesie 'blad'"
    else:
        blad = wynik["blad"]
        assert isinstance(blad, dict), "blad: slownik"
        assert isinstance(blad["kod"], str) and blad["kod"], "kod bledu: niepusty str"
        assert isinstance(blad["opis"], str) and blad["opis"], "opis bledu: niepusty str"
        assert "szczegoly" in blad, "blad niesie klucz 'szczegoly'"
        assert "dane" not in wynik, "blad nie niesie 'dane'"
    return wynik
