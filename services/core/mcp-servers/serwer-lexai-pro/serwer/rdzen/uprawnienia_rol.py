# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Wykaz narzędzi per rola — uprawnienia wątku głównego i wątku powołanego
=======================================================================

Dwie role systemu (por. architektura merytoryczna 3.0, rozdz. 4 i 5.1):

  Starszy Referent      — wątek główny. Pełny dostęp do wszystkich narzędzi.
                          Wyłączność: prowadzenie akt i rejestrów (zapis),
                          generowanie dokumentów, przeprowadzanie kontroli
                          obligatoryjnych.
  Referent Sprawozdawca — wątek powołany. Wykonuje jedną oznaczoną czynność na
                          materiale wskazanym w powołaniu. Wywołuje WYŁĄCZNIE
                          narzędzia odczytu (RO) spoza rodzin zastrzeżonych.
                          Nie prowadzi akt, nie generuje dokumentów, nie
                          przeprowadza kontroli.

Reguła jest wyprowadzana z katalogu kontraktów (tryb RO/RW + rodzina) — nie z
ręcznie utrzymywanej listy nazw — więc pozostaje zgodna z rzeczywistym zbiorem
narzędzi serwera. Egzekucja rozdziału odczyt/zapis (RW) działa niezależnie w
odpowiedzi (serwer/rdzen/odpowiedz.py); niniejszy moduł nakłada dodatkowe ograniczenie
rodzin zastrzeżonych na wątek powołany.
"""
from __future__ import annotations

ROLA_WATEK_GLOWNY = "starszy-referent"
ROLA_WATEK_POWOLANY = "referent-sprawozdawca"

# Rodziny narzędzi zastrzeżone dla wątku głównego (Starszy Referent). Wątek
# powołany nie sięga po nie nawet w trybie odczytu:
#   kontrola    — kontrole obligatoryjne przeprowadza Starszy Referent na Referacie;
#   rejestr     — Rejestr Sprawy prowadzi wyłącznie Starszy Referent;
#   repertorium — Repertorium (księga ogólnokancelaryjna) prowadzi Starszy Referent;
#   dziennik    — Dziennik Korespondencji prowadzi Starszy Referent;
#   zloz        — generowanie dokumentów należy do wątku głównego.
RODZINY_WYLACZNE_WATKU_GLOWNEGO = frozenset({
    "kontrola", "rejestr", "repertorium", "dziennik", "zloz",
})


def dostepne_watkowi_powolanemu(wpis: dict) -> bool:
    """Czy Referent Sprawozdawca może wywołać dane narzędzie.

    Warunek łączny: narzędzie jest wyłącznie odczytujące (tryb RO) ORAZ jego
    rodzina nie jest zastrzeżona dla wątku głównego. Bada materiał wskazany w
    powołaniu — nie zmienia stanu sprawy i nie wchodzi w rolę koordynacyjną."""
    return (wpis.get("tryb") == "RO"
            and wpis.get("rodzina") not in RODZINY_WYLACZNE_WATKU_GLOWNEGO)


def wykaz_per_rola(katalog: list[dict]) -> dict:
    """Buduje wykaz nazw narzędzi dostępnych każdej roli na podstawie katalogu
    kontraktów (rejestr_narzedzi.katalog()). Wątek główny ma pełny dostęp."""
    glowny = sorted(w["nazwa"] for w in katalog)
    powolany = sorted(w["nazwa"] for w in katalog
                      if dostepne_watkowi_powolanemu(w))
    return {ROLA_WATEK_GLOWNY: glowny, ROLA_WATEK_POWOLANY: powolany}


def narzedzia_zastrzezone(katalog: list[dict]) -> list[str]:
    """Nazwy narzędzi dostępnych wyłącznie wątkowi głównemu (różnica zbiorów)."""
    return sorted(w["nazwa"] for w in katalog
                  if not dostepne_watkowi_powolanemu(w))
