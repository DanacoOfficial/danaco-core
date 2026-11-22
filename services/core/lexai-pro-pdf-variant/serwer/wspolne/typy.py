# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
serwer.wspolne.typy — wspólne typy struktur konfiguracyjnych
============================================================

TypedDict dla struktur `progi`/`wynik` krążących między samooceną Starszego
Referenta a kontrolami obligatoryjnymi po czynności. Wyłącznie anotacje —
żadnej logiki; struktury w runtime pozostają zwykłymi słownikami.

Nazewnictwo stanów wyniku kontroli (kanon 5.2/5.3): kontrola daje wynik
POZYTYWNY albo NEGATYWNY; kontrola niewykonana z powodu niespełnienia warunku
to wynik ODSTĄPIONY (z adnotacją) — nie „pozytywny".
"""
from __future__ import annotations

from typing import TypedDict

# Kanoniczne wartości stanu wyniku kontroli (bez oznaczeń skrótowych).
WYNIK_POZYTYWNY = "POZYTYWNY"
WYNIK_NEGATYWNY = "NEGATYWNY"
WYNIK_ODSTAPIONY = "ODSTĄPIONY"

# Kanoniczne postaci zakończenia czynności (kanon 5.3).
ZAKONCZENIE_PRAWIDLOWE = "prawidłowe"
ZAKONCZENIE_Z_PRZEJECIEM_CZESCIOWYM = "z przejęciem częściowym"
ZAKONCZENIE_PRZERWANE = "przerwane"


class BrakProgu(TypedDict):
    """Pojedynczy niespełniony próg w samoocenie czynności."""
    maja: float   # wartość faktyczna z wyniku czynności
    prog: float   # wartość wymagana (minimum) z kontraktu czynności


class WynikSamooceny(TypedDict):
    """Wynik samooceny — kierowanie biegu po jakości."""
    spelnione: bool
    braki: dict[str, BrakProgu]
    decyzja: str  # 'DALEJ' | 'ZAWROC'


class BrakProguKontroli(TypedDict, total=False):
    """Niespełniony próg kontroli obligatoryjnej."""
    prog: str        # nazwa progu (np. 'min_faktow', 'lex.pokaz_artykul')
    wymagane: float
    faktyczne: float
    kierunek: str    # 'max' przy progach górnych (tylko gdy dotyczy)
    poziom_starannosci: str  # tylko przy progach zależnych od poziomu staranności


class RaportKontroli(TypedDict, total=False):
    """Raport kontroli po czynności — strukturalny wynik pozytywny/negatywny/odstąpiony."""
    czynnosc: str
    wynik: str                       # WYNIK_POZYTYWNY | WYNIK_NEGATYWNY | WYNIK_ODSTAPIONY
    braki: list[BrakProguKontroli]
    brak_sekcji: list[str]
    uwagi: list[str]
    wymagane_sekcje: list[str]
