# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Domena przetwarzania dokumentów: analiza PDF, rozpoznanie treści skanów,
podział pliku wpływu według granic pism, skład DOCX→PDF, suma kontrolna i
różnica dokumentów."""
from __future__ import annotations

from .narzedzia_dokumentow import register

# Kontrakt rodziny widziany przez builder: `zarejestruj(mcp, kontekst)`.
zarejestruj = register

__all__ = ["register", "zarejestruj"]
