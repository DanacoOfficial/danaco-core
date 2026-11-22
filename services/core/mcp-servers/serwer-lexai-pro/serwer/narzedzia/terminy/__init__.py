# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Domena kalkulatorów procesowych: rachunek terminu.

Rachunek terminu procesowego i materialnego (data zdarzenia otwierającego bieg,
sposób doręczenia, podstawa, sposób liczenia, reguła końca terminu na dzień
wolny albo sobotę), przedawnienie oraz katalog sposobów doręczenia.
"""
from .narzedzie import REJESTR_NARZEDZI, WERSJA, zarejestruj

__all__ = ["REJESTR_NARZEDZI", "WERSJA", "zarejestruj"]
