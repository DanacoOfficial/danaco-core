# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Domena prowadzenia akt: Rejestr Sprawy, graf sprawy, Repertorium,
Dziennik Korespondencji. Nieusuwalność rejestrów, atomowy zapis, integralność
grafu."""
from __future__ import annotations

from .narzedzia_akt import register

# Builder serwera odkrywa rodzinę po funkcji `zarejestruj(mcp, kontekst)`. Ta
# domena rejestruje przez `register(serwer, ctx)` — identyczna sygnatura
# dwuargumentowa; udostępniamy ją pod nazwą kanoniczną kontraktu rodziny.
zarejestruj = register

__all__ = ["register", "zarejestruj"]
