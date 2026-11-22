# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Konfiguracja testów Złotego Testu Pełnego Toku.

Zapewnia:
  • korzeń repozytorium na sys.path (import `serwer.rdzen...`, `serwer.narzedzia...`),
  • izolację ksiąg ogólnokancelaryjnych (Repertorium / Dziennik) w katalogu
    tymczasowym per sesja — test NIGDY nie dotyka realnego ~/.danaco-kancelaria,
  • PYTHONUTF8 dla spójnego kodowania.

Nie modyfikuje kodu produkcyjnego — wyłącznie środowisko uruchomienia testu.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

# Korzeń repozytorium: .../tests/zloty-test/conftest.py -> parents[2]
_KORZEN = Path(__file__).resolve().parents[2]
if str(_KORZEN) not in sys.path:
    sys.path.insert(0, str(_KORZEN))

os.environ.setdefault("PYTHONUTF8", "1")

# Izolacja ksiąg ogólnokancelaryjnych: Repertorium i Dziennik Korespondencji
# zapisują się pod DANACO_KANCELARIA_KATALOG. Kierujemy je do katalogu
# tymczasowego, aby test nie zanieczyszczał realnej kancelarii użytkownika.
if not os.environ.get("DANACO_KANCELARIA_KATALOG"):
    _kanc = Path(tempfile.mkdtemp(prefix="danaco_kancelaria_zloty_"))
    os.environ["DANACO_KANCELARIA_KATALOG"] = str(_kanc)
