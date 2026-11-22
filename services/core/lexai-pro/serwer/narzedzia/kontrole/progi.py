# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Progi kontroli obligatoryjnych — jedyne źródło prawdy dla wartości liczbowych.
=============================================================================

Progi merytoryczne egzekwowane przez walidatory kontroli zebrane w jednym
miejscu, aby nie dryfowały względem dokumentacji i innych warstw. Port
wartości z generacji 29.06 (`danaco_wspolne/progi.py`), przemianowany z
nazewnictwa bramkowego (GATE_) na nazwy kontroli.

Zmiana progu = zmiana w jednym pliku.
"""
from __future__ import annotations

# ── Kontrola: Poprawność zarzutów ───────────────────────────────────────────
# (dawniej GATE5_MIN_ZNAKOW_UZASADNIENIA_WPLYWU)
ZARZUTY_MIN_ZNAKOW_UZASADNIENIA_WPLYWU = 100  # uzasadnienie wpływu < N znaków = brak

# ── Kontrola: Poprawność językowa ───────────────────────────────────────────
# (dawniej GATE6_LIMIT_LISTOWANYCH_NARUSZEN_STYLU)
JEZYK_LIMIT_LISTOWANYCH_WAD = 20  # ile wad językowych trafia do uwag raportu
JEZYK_PROG_WAD_OSTRZEZENIA = 1    # ponad tyle miękkich wad → wynik negatywny

# ── Kontrola: Spójność ustaleń ──────────────────────────────────────────────
# (dawniej GATE7_PROG_PEWNOSCI_SKLADNIKA)
SPOJNOSC_PROG_PEWNOSCI_SKLADNIKA = 0.3  # najsłabszy składnik ustaleń poniżej progu = uwaga

# ── Kontrola: Wierność przywołań ────────────────────────────────────────────
# (dawniej GATE8_PROG_PODOBIENSTWA_CYTATU)
WIERNOSC_PROG_PODOBIENSTWA = 0.3  # podobieństwo przywołanie↔źródło poniżej = zniekształcone

# ── Kontrola: Kompletność i prekluzja — domknięcie podstawy i głębi ───────────
# (port SUBSUMPCJA_KLASYCZNA / RATIO_DIAGNOSTYKA — tylko progi kontroli)
KOMPLETNOSC_MIN_ELEMENTOW_PODSTAWY = 5       # norma + próg uznania + fakt + dowód + skutek
KOMPLETNOSC_MIN_NORM_OCZYWISTYCH_PER_TEZA = 5
KOMPLETNOSC_MIN_NORM_NIEOCZYWISTYCH_PER_TEZA = 3
