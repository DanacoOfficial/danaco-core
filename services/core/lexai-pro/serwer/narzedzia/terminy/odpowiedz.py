#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Lokalny, zgodny interfejs odpowiedzi wyniku narzędzia (shim do scalenia).

Ten plik dostarcza minimalną, zgodną implementację wspólnego kontraktu
odpowiedzi KAŻDEGO narzędzia serwera:

    powodzenie -> {ok: True,  dane: <...>, wersja: <str>, ostrzezenia: [<str>]}
    błąd       -> {ok: False, blad: {kod, opis, szczegoly}, wersja: <str>}

Docelowo implementacja odpowiedzi powstaje w ``serwer/rdzen/`` i to ona jest
jedynym źródłem prawdy. Dopóki rdzeń jej nie dostarcza, moduły domenowe
używają tej lokalnej kopii. PRZY SCALENIU: usunąć ten plik i podmienić import
na ``from serwer.rdzen.odpowiedz import ...`` (patrz uwagi w wyniku budowy).

Plik świadomie nie ma zależności zewnętrznych — działa w każdym transporcie
(stdio lokalnie/offline oraz streamable HTTP z nagłówkiem Bearer na VPS),
bo nie dotyka warstwy transportu.
"""
from __future__ import annotations

import functools
import inspect
from dataclasses import dataclass, field
from typing import Any, Callable

WERSJA_ODPOWIEDZI = "odpowiedz/1.0-lokalna"


class BladDomenowy(Exception):
    """Wyjątek warstwy domenowej mapowany przez dekorator na kod błędu odpowiedzi.

    Kod błędu jest maszynowym, stabilnym identyfikatorem (ascii, snake_case);
    opis jest zdaniem prozy dla prowadzącego sprawę; szczegóły niosą dane
    pomocnicze (np. dozwolony zakres wartości).
    """

    def __init__(self, kod: str, opis: str, szczegoly: Any = None) -> None:
        super().__init__(opis)
        self.kod = kod
        self.opis = opis
        self.szczegoly = szczegoly


@dataclass
class Wynik:
    """Nośnik czystych danych wraz z osobno niesioną listą ostrzeżeń.

    Ostrzeżenia niosą informacje porządkowe (np. „wynik podlega weryfikacji
    aktualności stanu prawnego") i NIE zanieczyszczają pola ``dane``.
    """

    dane: Any
    ostrzezenia: list[str] = field(default_factory=list)


def _lista_ostrzezen(surowe: Any) -> list[str]:
    if surowe is None:
        return []
    if isinstance(surowe, str):
        return [surowe]
    return [str(x) for x in surowe]


def narzedzie(wersja: str) -> Callable:
    """Dekorator narzędzia: opakowuje wynik w odpowiedź i mapuje wyjątki na kod.

    Funkcja opakowana może zwrócić:
      * ``Wynik(dane, ostrzezenia)`` — dane czyste + ostrzeżenia niesione osobno,
      * albo dowolną wartość — traktowaną jako ``dane`` bez ostrzeżeń.

    ``BladDomenowy`` mapuje się na odpowiedź błędu z jego kodem; każdy inny
    wyjątek na kod ``blad_wewnetrzny`` (bez wycieku śladu stosu do klienta).
    """

    def dekorator(funkcja: Callable) -> Callable:
        @functools.wraps(funkcja)
        def opakowana(*args: Any, **kwargs: Any) -> dict:
            try:
                surowy = funkcja(*args, **kwargs)
                if isinstance(surowy, Wynik):
                    dane, ostrzezenia = surowy.dane, list(surowy.ostrzezenia)
                elif (isinstance(surowy, tuple) and len(surowy) == 2
                      and isinstance(surowy[1], (list, tuple))):
                    dane, ostrzezenia = surowy[0], _lista_ostrzezen(surowy[1])
                else:
                    dane, ostrzezenia = surowy, []
                return {
                    "ok": True,
                    "dane": dane,
                    "wersja": wersja,
                    "ostrzezenia": ostrzezenia,
                }
            except BladDomenowy as e:
                return {
                    "ok": False,
                    "blad": {"kod": e.kod, "opis": e.opis, "szczegoly": e.szczegoly},
                    "wersja": wersja,
                }
            except Exception as e:  # noqa: BLE001 — celowe zamknięcie na kod błędu
                return {
                    "ok": False,
                    "blad": {
                        "kod": "blad_wewnetrzny",
                        "opis": f"Nieoczekiwany błąd narzędzia: {e}",
                        "szczegoly": {"typ": type(e).__name__},
                    },
                    "wersja": wersja,
                }

        opakowana.__wrapped__ = funkcja  # jawny dostęp do funkcji surowej
        opakowana.__sygnatura__ = inspect.signature(funkcja)
        return opakowana

    return dekorator
