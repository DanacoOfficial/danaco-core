# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rejestr narzędzi DANACO TOOLS.

Każde narzędzie jest zgłaszane do rejestru z oznaczeniem: nazwa techniczna,
rodzina, tryb (odczyt/zapis), wersja i opis. Rejestr jest jedynym źródłem
wykazu narzędzi serwera; narzędzie `srodowisko` zwraca jego zawartość.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class WpisNarzedzia:
    nazwa: str
    rodzina: str
    tryb: str          # "odczyt" | "zapis"
    wersja: str
    opis: str


@dataclass
class RejestrNarzedzi:
    wpisy: dict[str, WpisNarzedzia] = field(default_factory=dict)
    niepowodzenia_rejestracji: list[str] = field(default_factory=list)

    def zglos(self, wpis: WpisNarzedzia) -> None:
        if wpis.nazwa in self.wpisy:
            raise ValueError(f"Narzędzie zgłoszone dwukrotnie: {wpis.nazwa}")
        self.wpisy[wpis.nazwa] = wpis

    def wykaz(self) -> list[dict]:
        return [
            {"nazwa": w.nazwa, "rodzina": w.rodzina, "tryb": w.tryb,
             "wersja": w.wersja, "opis": w.opis}
            for w in sorted(self.wpisy.values(), key=lambda w: (w.rodzina, w.nazwa))
        ]

    def liczba(self) -> int:
        return len(self.wpisy)

    def rodziny(self) -> dict[str, int]:
        wynik: dict[str, int] = {}
        for w in self.wpisy.values():
            wynik[w.rodzina] = wynik.get(w.rodzina, 0) + 1
        return dict(sorted(wynik.items()))


REJESTR = RejestrNarzedzi()
