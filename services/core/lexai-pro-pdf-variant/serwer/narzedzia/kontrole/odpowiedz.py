# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Odpowiedz narzędzia — wspólny kontrakt wyniku (lokalny, do scalenia z rdzeniem).
==============================================================================

Każde narzędzie serwera zwraca odpowiedź:

    sukces:  {ok: True,  dane: <...>, wersja: <str>, ostrzezenia: [<str>]}
    porażka: {ok: False, blad: {kod, opis, szczegoly}, wersja: <str>}

Docelowo implementację odpowiedzi dostarcza `serwer/rdzen/`. Dopóki jej nie ma,
ten moduł definiuje zgodny interfejs lokalnie — po pojawieniu się rdzenia
wystarczy podmienić import (patrz UWAGA_DO_SCALENIA na końcu pliku).

Dekorator `narzedzie` mapuje wyjątki domenowe (`BladKontroli`) na kod błędu,
a niespodziewane wyjątki na kod ogólny. Ostrzeżenia niesione są osobno: funkcja
opakowana może zwrócić samo `dane` albo krotkę `(dane, ostrzezenia)`.
"""
from __future__ import annotations

import functools
from typing import Any, Callable


class BladKontroli(Exception):
    """Wyjątek domenowy warstwy kontroli. Niesie kod, opis i szczegóły —
    dekorator `narzedzie` odwzorowuje go na odpowiedź porażki."""

    def __init__(self, kod: str, opis: str, szczegoly: Any = None):
        super().__init__(opis)
        self.kod = kod
        self.opis = opis
        self.szczegoly = szczegoly


def sukces(dane: Any, wersja: str, ostrzezenia: list | None = None) -> dict:
    """Buduje odpowiedź powodzenia. Dane czyste; ostrzeżenia niesione osobno."""
    return {"ok": True, "dane": dane, "wersja": str(wersja),
            "ostrzezenia": list(ostrzezenia or [])}


def porazka(kod: str, opis: str, wersja: str, szczegoly: Any = None) -> dict:
    """Buduje odpowiedź porażki."""
    return {"ok": False,
            "blad": {"kod": str(kod), "opis": str(opis), "szczegoly": szczegoly},
            "wersja": str(wersja)}


def narzedzie(wersja: str) -> Callable:
    """Dekorator narzędzia. Opakowuje wynik funkcji w odpowiedź powodzenia,
    a wyjątki — w odpowiedź porażki.

    Funkcja opakowana zwraca:
      • `dane`                      → odpowiedz bez ostrzeżeń,
      • `(dane, [ostrzezenia...])`  → odpowiedz z ostrzeżeniami.

    Wyjątki:
      • `BladKontroli`  → kod z wyjątku,
      • pozostałe       → kod 'BLAD_WEWNETRZNY'.
    """
    def dekorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def opakowanie(*args, **kwargs):
            try:
                wynik = fn(*args, **kwargs)
            except BladKontroli as e:
                return porazka(e.kod, e.opis, wersja, e.szczegoly)
            except Exception as e:  # noqa: BLE001 — ostatnia linia obrony narzędzia
                return porazka("BLAD_WEWNETRZNY", f"{type(e).__name__}: {e}", wersja)
            if isinstance(wynik, tuple) and len(wynik) == 2 and isinstance(wynik[1], list):
                dane, ostrzezenia = wynik
                return sukces(dane, wersja, ostrzezenia)
            return sukces(wynik, wersja)
        return opakowanie
    return dekorator


# UWAGA_DO_SCALENIA: gdy rdzeń (serwer/rdzen/odpowiedz.py) dostarczy własny
# dekorator i helpery odpowiedzi, zastąp powyższe definicje importem z rdzenia,
# zachowując nazwy: `narzedzie`, `sukces`, `porazka`, `BladKontroli`.
