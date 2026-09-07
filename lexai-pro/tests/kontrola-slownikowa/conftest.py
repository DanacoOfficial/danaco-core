# -*- coding: utf-8 -*-
"""
Wspólna konfiguracja testów kontroli słownikowej (zakaz żargonu).

Ustawia sys.path tak, by pakiet `serwer` importował się jak w selfteście
(korzeń repozytorium na początku ścieżki), oraz udostępnia korzeń repo jako
fixture. Testy TYLKO czytają i budują serwer — nie dotykają kodu produkcyjnego.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

# tests/kontrola-slownikowa/conftest.py -> parents[2] = korzeń repozytorium.
KORZEN = Path(__file__).resolve().parents[2]

# Korzeń repo na sys.path (tak jak robi to serwer/server.py) — by `import serwer...`
# działał niezależnie od katalogu roboczego. Dodatkowo katalog `serwer` (płaskie
# importy modułów rdzenia, gdyby któryś tego wymagał).
for _p in (KORZEN, KORZEN / "serwer"):
    s = str(_p)
    if s not in sys.path:
        sys.path.insert(0, s)


@pytest.fixture(scope="session")
def korzen_repo() -> Path:
    return KORZEN
