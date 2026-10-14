# -*- coding: utf-8 -*-
"""Konfiguracja zbioru testów integracyjnych (protokół MCP przez stdio).

Ten zbiór NIE korzysta z wzorca `import conftest` — unika kolizji nazw z innymi
katalogami testów. Ścieżkę repozytorium wyprowadza z położenia pliku."""
from pathlib import Path

KORZEN_REPO = Path(__file__).resolve().parents[2]
