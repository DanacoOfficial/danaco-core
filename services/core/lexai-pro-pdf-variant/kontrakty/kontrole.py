# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Kanon kontroli obligatoryjnych (architektura merytoryczna 3.0, rozdz. 5.2)
==========================================================================

Jedenaście NAZWANYCH kontroli — bez numerków-jako-uchwytów. Każda ma:
  • nazwę kanoniczną (proza, tak jak w kanonie),
  • kod techniczny (ascii, snake — przedrostek nazwy narzędzia kontroli),
  • kategorię skutku (krytyczna / blokująca / wysoka / średnia / warunkowa / ocena),
  • warianty nazwy do rozpoznawania w tabelach czynności.

To jedyne źródło prawdy nazw kontroli używane przez generator delegacji do
rozpoznania kolumny „Kontrole po czynności".
"""
from __future__ import annotations

import unicodedata as _ud

# nazwa_kanoniczna, kod, kategoria
KONTROLE = (
    ("Dopuszczalność postępowania", "kontrola_dopuszczalnosc", "krytyczna"),
    ("Terminy i koszty", "kontrola_terminy_koszty", "krytyczna"),
    ("Pokrycie dowodowe", "kontrola_pokrycie_dowodowe", "krytyczna"),
    ("Kompletność i prekluzja", "kontrola_kompletnosc_prekluzja", "krytyczna"),
    ("Pochodzenie źródeł prawa", "kontrola_pochodzenie_zrodel", "blokująca"),
    ("Zgodność z konspektem", "kontrola_zgodnosc_konspekt", "wysoka"),
    ("Poprawność zarzutów", "kontrola_poprawnosc_zarzutow", "warunkowa"),
    ("Poprawność językowa", "kontrola_poprawnosc_jezykowa", "średnia"),
    ("Spójność ustaleń", "kontrola_spojnosc_ustalen", "wysoka"),
    ("Wierność przywołań", "kontrola_wiernosc_przywolan", "wysoka"),
    ("Ocena zbiorcza", "kontrola_ocena_zbiorcza", "ocena"),
)

# kontrole, których materiał wejściowy obejmuje dostęp do kolekcji źródeł prawa
KONTROLE_WYMAGAJACE_LEX = frozenset({
    "kontrola_pochodzenie_zrodel", "kontrola_wiernosc_przywolan",
})


def _norm(s: str) -> str:
    nfkd = _ud.normalize("NFKD", s)
    return "".join(c for c in nfkd if not _ud.combining(c)).lower().strip()


# indeks rozpoznawania: znormalizowana nazwa kanoniczna → kod
_INDEKS = {_norm(nazwa): kod for nazwa, kod, _ in KONTROLE}
_KATEGORIE = {kod: kat for _, kod, kat in KONTROLE}
_NAZWY = {kod: nazwa for nazwa, kod, _ in KONTROLE}


def rozpoznaj_kontrole(fragment: str) -> "tuple[list[str], list[str]]":
    """Z fragmentu kolumny „Kontrole po czynności" zwraca (kody_rozpoznane,
    fragmenty_nierozpoznane). Rozdziela po przecinkach; dopasowuje po zawieraniu
    znormalizowanej nazwy kanonicznej (odporne na końcówki fleksyjne w tabeli)."""
    rozpoznane: list[str] = []
    nierozpoznane: list[str] = []
    for czesc in fragment.split(","):
        surowy = czesc.strip()
        if not surowy or surowy == "—":
            continue
        n = _norm(surowy)
        trafienie = None
        for nazwa_norm, kod in _INDEKS.items():
            if nazwa_norm in n or n in nazwa_norm:
                trafienie = kod
                break
        if trafienie:
            if trafienie not in rozpoznane:
                rozpoznane.append(trafienie)
        else:
            nierozpoznane.append(surowy)
    return rozpoznane, nierozpoznane


def kategoria(kod: str) -> str:
    return _KATEGORIE.get(kod, "")


def nazwa_kanoniczna(kod: str) -> str:
    return _NAZWY.get(kod, "")


def kody() -> list[str]:
    return [kod for _, kod, _ in KONTROLE]
