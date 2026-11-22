# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
odpowiedz.py — wspolny kontrakt wyjscia narzedzi generatorow.

KAZDE narzedzie generatora zwraca odpowiedź:
  sukces:  {ok: True,  dane: <...>, wersja: <str>, ostrzezenia: [<str>, ...]}
  blad:    {ok: False, blad: {kod, opis, szczegoly}, wersja: <str>}

Dane niesione czysto (bez ostrzezen), ostrzezenia osobno. Wyjatki domenowe
(BladGeneratora) mapuja sie na kod bledu; kazdy inny wyjatek pakuje sie jako
BLAD_WEWNETRZNY, bez wycieku sladu stosu do wywolujacego.

DO SCALENIA: docelowo rdzen serwera (serwer/rdzen/) dostarczy jednolita
implementacje odpowiedzi i dekoratora narzedzia. Do czasu jej udostepnienia
warstwa generatorow uzywa lokalnego, zgodnego interfejsu zdefiniowanego tutaj.
Gdy rdzen udostepni `serwer.rdzen.odpowiedz`, wystarczy podmienic import ponizej.
"""
from __future__ import annotations

import functools
from typing import Any, Callable

WERSJA = "1.0.0"


class BladGeneratora(Exception):
    """Wyjatek domenowy warstwy generatorow.

    Niesie ustrukturyzowany kod bledu, ktory dekorator narzedzia przekazuje
    do odpowiedzi bez utraty informacji. Kody sa nazwane, formalne, po polsku
    (bez numerkow jako uchwytow).
    """

    def __init__(self, kod: str, opis: str, szczegoly: Any = None):
        self.kod = kod
        self.opis = opis
        self.szczegoly = szczegoly
        super().__init__(f"{kod}: {opis}")


# Nazwane kody bledow domeny generatorow.
BLAD_BRAK_DANYCH = "BRAK_DANYCH_DOKUMENTU"
BLAD_BRAK_PROGRAMU_SKLADU = "BRAK_PROGRAMU_SKLADU_PDF"
BLAD_SZABLON_NIEDOSTEPNY = "SZABLON_NIEDOSTEPNY"
BLAD_ZAPIS_NIEUDANY = "ZAPIS_DOKUMENTU_NIEUDANY"
BLAD_WEWNETRZNY = "BLAD_WEWNETRZNY"


def sukces(dane: Any, ostrzezenia: list[str] | None = None,
           wersja: str = WERSJA) -> dict:
    """Buduje odpowiedź sukcesu. Dane czyste; ostrzezenia niesione osobno."""
    return {
        "ok": True,
        "dane": dane,
        "wersja": wersja,
        "ostrzezenia": list(ostrzezenia or []),
    }


def blad(kod: str, opis: str, szczegoly: Any = None,
         wersja: str = WERSJA) -> dict:
    """Buduje odpowiedź bledu."""
    return {
        "ok": False,
        "blad": {"kod": kod, "opis": opis, "szczegoly": szczegoly},
        "wersja": wersja,
    }


def narzedzie(wersja: str = WERSJA) -> Callable:
    """Dekorator narzedzia — mapuje wynik/wyjatki funkcji na odpowiedź.

    Funkcja narzedzia zwraca albo same `dane`, albo pare `(dane, ostrzezenia)`.
    Wyjatek BladGeneratora mapuje sie na jego kod; kazdy inny wyjatek pakuje sie
    jako BLAD_WEWNETRZNY. Gdy funkcja zwrocila juz gotowa odpowiedź (klucz 'ok'),
    przekazuje sie ja bez zmian (wsteczna zgodnosc).
    """
    def dekorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def opakowana(*args, **kwargs) -> dict:
            try:
                wynik = fn(*args, **kwargs)
            except BladGeneratora as exc:
                return blad(exc.kod, exc.opis, exc.szczegoly, wersja)
            except Exception as exc:  # noqa: BLE001 — mapujemy na kod, bez wycieku sladu
                return blad(BLAD_WEWNETRZNY, str(exc), None, wersja)
            if isinstance(wynik, dict) and "ok" in wynik:
                return wynik
            if isinstance(wynik, tuple) and len(wynik) == 2 \
                    and isinstance(wynik[1], (list, tuple)):
                dane, ostrz = wynik
                return sukces(dane, list(ostrz), wersja)
            return sukces(wynik, [], wersja)
        return opakowana
    return dekorator
