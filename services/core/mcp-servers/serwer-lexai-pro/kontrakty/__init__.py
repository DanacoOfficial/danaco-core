# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
kontrakty — generator deklaracji delegacji czynności
====================================================

Jedno źródło prawdy DELEGACJI, oddzielone od merytoryki umiejętności (skilli).
Z tabel czynności kanonu (architektura merytoryczna 3.0, rozdz. 6–10) wytwarza
deklarację delegacji per czynność: wykonawca, materiał wejściowy, kontrole
obligatoryjne, narzędzia oraz punkty decyzyjne. Deklaracje są danymi (JSON) —
konsumują je warstwa sterowania biegiem (rodzina `prowadzenie_`) oraz kontrole.

Moduły:
  kontrole.py  — kanon jedenastu nazwanych kontroli obligatoryjnych (5.2),
  generator.py — parser tabel kanonu → deklaracje delegacji (+ zapis JSON).
"""
from __future__ import annotations
