# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
serwer.wspolne — wspólne progi, enumy, typy i fasada logowania
==============================================================

Warstwa neutralna rdzenia serwera: jedno źródło prawdy dla wartości progowych,
normalizacji wartości słownikowych (enumy) oraz anotacji typów struktur
krążących między rodzinami narzędzi. Bez logiki domenowej — same stałe,
normalizatory i deklaracje typów.
"""
from __future__ import annotations
