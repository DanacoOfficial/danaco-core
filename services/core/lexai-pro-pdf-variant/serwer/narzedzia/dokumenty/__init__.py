# -*- coding: utf-8 -*-
"""Domena przetwarzania dokumentów: analiza PDF, rozpoznanie treści skanów,
podział pliku wpływu według granic pism, skład DOCX→PDF, suma kontrolna i
różnica dokumentów."""
from __future__ import annotations

from .narzedzia_dokumentow import register

# Kontrakt rodziny widziany przez builder: `zarejestruj(mcp, kontekst)`.
zarejestruj = register

__all__ = ["register", "zarejestruj"]
