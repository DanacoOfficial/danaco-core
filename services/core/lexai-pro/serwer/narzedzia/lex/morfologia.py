# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
DANACO LEX — lekka morfologia polska (stemmer regułowy).

Bez zależności i sieci → offline, deterministyczny, bundlowalny. Używany
IDENTYCZNIE przy indeksowaniu kolekcji i przy zapytaniu (nawigator), co
gwarantuje, że 'oszustwo' i 'oszustwa' trafiają na ten sam rdzeń.

To NIE jest pełny lematyzator — to konserwatywny stemmer podnoszący czułość
wyszukiwania morfologicznego. Wymiar dokładny (unicode61 FTS) zostaje obok,
więc precyzja nie cierpi.
"""
from __future__ import annotations

import re

MIN_RDZEN = 4  # nie skracaj poniżej tylu znaków (ochrona przed nadmiernym stemmingiem)

# sufiksy fleksyjne — od najdłuższych; kolejność ma znaczenie
_SUFIKSY = [
    "iałości", "iałość", "ościami", "ościach", "ością", "ości", "ość",
    "aniami", "eniami", "aniach", "eniach", "aniem", "eniem", "ania", "enia",
    "anie", "enie", "owanie", "ywanie",
    "ajacy", "ającego", "ającym", "ające", "ający", "ająca",
    "ługa", "ługi",
    "ególności",
    "iego", "iemu", "imi", "ich", "ego", "emu", "ych", "ymi", "ami", "ach",
    "owi", "owie", "ów", "om", "ie", "ami",
    "ował", "ywał", "ować", "ywać",
    "ił", "ył", "ła", "ło", "li", "ły", "ać", "eć", "yć", "ąc",
    "ą", "ę", "ej", "y", "i", "a", "u", "o", "e", "em", "ym", "im",
]
_SUFIKSY.sort(key=len, reverse=True)

_RE_TOKEN = re.compile(r"[0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+", re.UNICODE)


def stem_pl(slowo: str) -> str:
    """Sprowadza polskie słowo do konserwatywnego rdzenia fleksyjnego."""
    w = slowo.lower()
    if len(w) <= MIN_RDZEN:
        return w
    for suf in _SUFIKSY:
        if w.endswith(suf) and len(w) - len(suf) >= MIN_RDZEN:
            return w[: -len(suf)]
    return w


def stemuj_tekst(tekst: str | None) -> str:
    """Zwraca tekst z każdym słowem sprowadzonym do rdzenia (spacje jako separator)."""
    if not tekst:
        return ""
    return " ".join(stem_pl(t) for t in _RE_TOKEN.findall(tekst))


if __name__ == "__main__":
    rodziny = [
        ["oszustwo", "oszustwa", "oszustwem", "oszustwie", "oszustw"],
        ["wprowadzenie", "wprowadzenia", "wprowadzeniem"],
        ["zabójstwo", "zabójstwa", "zabójstwem"],
        ["sąd", "sądu", "sądem", "sądzie", "sądy", "sądów"],
        ["wyrok", "wyroku", "wyrokiem", "wyroki"],
        ["odpowiedzialność", "odpowiedzialności", "odpowiedzialnością"],
        ["zamiar", "zamiaru", "zamiarem"],
        ["szkoda", "szkody", "szkodę", "szkodzie"],
    ]
    for r in rodziny:
        stemy = {stem_pl(x) for x in r}
        ok = "JEDEN rdzen" if len(stemy) == 1 else f"{len(stemy)} rdzenie"
        print(f"{ok:14s} {r}  ->  {stemy}")
