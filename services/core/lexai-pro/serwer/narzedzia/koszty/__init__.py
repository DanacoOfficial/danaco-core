# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Domena kalkulatorów procesowych: koszty, opłaty, wartość przedmiotu sporu,
odsetki oraz właściwość rzeczowa i miejscowa.

Wszystkie stawki, widełki i progi pochodzą z ``konfiguracja.py`` (z datą stanu
prawnego i statusem); wynik oznaczany jest jako podlegający weryfikacji
aktualności.
"""
from .narzedzie import REJESTR_NARZEDZI, WERSJA, zarejestruj

__all__ = ["REJESTR_NARZEDZI", "WERSJA", "zarejestruj"]
