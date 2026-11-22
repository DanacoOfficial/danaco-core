# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Domena korelacji: hipoteza obalająca wiarygodność strony przeciwnej z
korelacji krzyżowej faktów oraz sprawy powiązane (zapytania do Repertorium)."""
from __future__ import annotations

from .narzedzia_korelacji import register

# Kontrakt rodziny widziany przez builder: `zarejestruj(mcp, kontekst)`.
zarejestruj = register

__all__ = ["register", "zarejestruj"]
