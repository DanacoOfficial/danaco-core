# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Konfiguracja zbioru testów integracyjnych (protokół MCP przez stdio).

Ten zbiór NIE korzysta z wzorca `import conftest` — unika kolizji nazw z innymi
katalogami testów. Ścieżkę repozytorium wyprowadza z położenia pliku."""
from pathlib import Path

KORZEN_REPO = Path(__file__).resolve().parents[2]
