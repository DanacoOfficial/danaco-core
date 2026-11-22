# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Generatory dokumentow — sklad PDF na szablonie firmowym Danaco Core.

Warstwa wytworcza systemu DANACO CORE LEXAI PRO. Sklada dokumenty w jednolitej
identyfikacji wizualnej Danaco Core (logo, akcent kolorystyczny, stopka z
sygnatura i data) z gotowych ustalen przekazanych przez Starszego Referenta.
Generator odpowiada wylacznie za POSTAC dokumentu — nie zmienia jego tresci.

Zakres poddrzewa:
  naglowek/  — generator naglowka opisu
  stopka/    — generator stopki (sygnatura, data, numeracja stron)
  metryka/   — generator metryki dokumentu
  tabele/    — generator tabel (wykaz dowodow, os czasu, tabela metryczna)
  sekcje/    — generator sekcji (naglowki, akapity, listy, tezy, bloki)
  pismo/     — generator finalnego pisma procesowego (dedykowany szablon)
  wspolne/   — wspolny sklad PDF: prymitywy docx, oznaczenia firmowe, odpowiedz,
               sklad DOCX->PDF oraz budowa opracowan sprawy i zarzadzenia
"""
from __future__ import annotations

from .narzedzia_generatorow import zarejestruj

WERSJA = "1.0.0"

__all__ = ["zarejestruj", "WERSJA"]
