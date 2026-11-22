# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Generatory dokumentów Danaco LexAI Pro — budowa postaci dokumentów.

Warstwa składu dokumentów na szablonie firmowym (opracowania, konspekt,
zarządzenie) oraz finalnego pisma procesowego na dedykowanym szablonie.
Podmoduły:
  wspolne  — oznaczenia firmowe, prymitywy DOCX, skład DOCX→PDF, budowa dokumentu,
  naglowek — nagłówek firmowy i blok tytułowy,
  stopka   — stopka z sygnaturą, datą i numeracją stron,
  metryka  — nagłówek ewidencyjny (tabela metryczna),
  tabele   — tabele dokumentu (metryczna, nagłówkowa, wykaz dowodów, oś czasu),
  sekcje   — elementy treści sekcji (nagłówki, akapity, listy, tezy, bloki),
  pismo    — finalne pismo procesowe (wypełnianie szablonu w miejscu).

Szablony (wsad, nie kod): serwer/generatory/szablony/firmowe/ oraz
serwer/generatory/szablony/pisma/. Narzędzia serwera korzystające z tej
warstwy: rodzina zloz (serwer/narzedzia/zloz/).
"""
from __future__ import annotations
