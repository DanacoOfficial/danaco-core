# -*- coding: utf-8 -*-
"""Domena korelacji: hipoteza obalająca wiarygodność strony przeciwnej z
korelacji krzyżowej faktów oraz sprawy powiązane (zapytania do Repertorium)."""
from __future__ import annotations

from .narzedzia_korelacji import register

# Kontrakt rodziny widziany przez builder: `zarejestruj(mcp, kontekst)`.
zarejestruj = register

__all__ = ["register", "zarejestruj"]
