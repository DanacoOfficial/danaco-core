# -*- coding: utf-8 -*-
"""
Konfiguracja testów rodziny akta (stałe id_sprawy, odporność na zmianę nazwy).

Ustawia sys.path tak, by pakiet `serwer` importował się jak w selfteście
(korzeń repozytorium na początku ścieżki).
"""
from __future__ import annotations

import sys
from pathlib import Path

# tests/akta/conftest.py -> parents[2] = korzeń repozytorium.
KORZEN = Path(__file__).resolve().parents[2]

for _p in (KORZEN, KORZEN / "serwer"):
    s = str(_p)
    if s not in sys.path:
        sys.path.insert(0, s)
