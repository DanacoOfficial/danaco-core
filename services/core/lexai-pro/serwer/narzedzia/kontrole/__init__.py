# -*- coding: utf-8 -*-
"""
Moduł kontroli obligatoryjnych (KTR) — 11 kontroli kanonu, rozdz. 5.2.
=======================================================================

Mechaniczne walidatory kontroli obligatoryjnych. Każda kontrola wydaje wiersz z
wynikiem POZYTYWNY / NEGATYWNY / ODSTĄPIONY (nigdy PASS/FAIL/POMINIĘTA); brak
danych skutkuje wynikiem odstąpionym z adnotacją, nigdy fałszywym pozytywnym.

Punkt wejścia narzędzia: `uruchom_kontrole(idx, ktore=None, wiernosc_fn=None)`.
"""
from __future__ import annotations

from .wyniki import (
    BEZ_KATEGORII, BLOKUJACA, KRYTYCZNA, NEGATYWNY, ODSTAPIONY, POZYTYWNY,
    SREDNIA, WARUNKOWA, WYSOKA,
)
from .kontrole import (
    dopuszczalnosc_postepowania, kompletnosc_i_prekluzja, ocena_zbiorcza,
    pochodzenie_zrodel_prawa, pokrycie_dowodowe, poprawnosc_jezykowa,
    poprawnosc_zarzutow, spojnosc_ustalen, terminy_i_koszty,
    wiernosc_przywolan, zgodnosc_z_konspektem,
)
from .wykonanie import (
    REJESTR_KONTROLI, WERSJA, ZESTAW_PISMO, uruchom_kontrole, zarejestruj,
)

__all__ = [
    "zarejestruj",
    "uruchom_kontrole", "REJESTR_KONTROLI", "ZESTAW_PISMO", "WERSJA",
    "dopuszczalnosc_postepowania", "terminy_i_koszty", "pokrycie_dowodowe",
    "kompletnosc_i_prekluzja", "pochodzenie_zrodel_prawa", "zgodnosc_z_konspektem",
    "poprawnosc_zarzutow", "poprawnosc_jezykowa", "spojnosc_ustalen",
    "wiernosc_przywolan", "ocena_zbiorcza",
    "POZYTYWNY", "NEGATYWNY", "ODSTAPIONY",
    "KRYTYCZNA", "BLOKUJACA", "WYSOKA", "SREDNIA", "WARUNKOWA", "BEZ_KATEGORII",
]
