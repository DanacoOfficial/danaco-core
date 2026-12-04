# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Test strażniczy — każde odwołanie do sekcji Mapy Sprawy w modułach
umiejętności musi wskazywać sekcję rzeczywiście istniejącą w schemacie
Mapy (spec, sekcja 5). Chroni przed odwołaniami do nazw spoza schematu,
które narzędzie akta_zapisz_ustalenie/akta_odczytaj_ustalenie odrzuciłoby.

Wykonanie: python testy/test_sekcje_mapy.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Sekcje rzeczywiste — z budowniczego Mapy w narzędziu akta_zaloz.
import serwer.narzedzia.akta as akta  # noqa: E402

WZORZEC_MAPY = akta._mapa_poczatkowa("00000", "—")
SEKCJE_MAPY = set(WZORZEC_MAPY.keys()) | {"graf_sprawy"}
# Sekcje pomocnicze dozwolone w prozie (odczyt Karty, nie Mapy).
SEKCJE_KARTY = {"tory_incydentalne", "skutek_zdarzenia", "linia_procesowa"}
DOZWOLONE = SEKCJE_MAPY | SEKCJE_KARTY

# Odwołania „sekcja `X`" oraz „sekcje `X`, `Y`, …" — wyciągamy wszystkie
# nazwy w apostrofach ostrych występujące po słowie sekcja/sekcje.
WZ_BLOK = re.compile(r"sekcj[ae]([^.\n]*?)(?:\.|\n|$)")
WZ_TOKEN = re.compile(r"`([^`]+)`")


def glowna() -> int:
    bledy = 0
    for plik in sorted(Path("src/skills").rglob("SKILL.md")):
        tekst = plik.read_text(encoding="utf-8")
        for blok in WZ_BLOK.finditer(tekst):
            for token in WZ_TOKEN.findall(blok.group(1)):
                nazwa = token.split("(")[0].strip()
                # Pomiń nazwy narzędzi (zawierają podkreślenie z prefiksem
                # rodziny) i puste.
                if nazwa in ("akta_zapisz_ustalenie", "akta_odczytaj_ustalenie",
                             "kontrola_uruchom", ""):
                    continue
                if nazwa not in DOZWOLONE:
                    bledy += 1
                    print(f"[BLAD] {plik.parent.name}: sekcja spoza schematu "
                          f"„{nazwa}”")
    if bledy:
        print(f"\nWYNIK: {bledy} odwołań do sekcji spoza schematu Mapy")
        return 1
    print(f"Sekcje schematu Mapy: {len(SEKCJE_MAPY)}; sprawdzono wszystkie "
          "moduły umiejętności.")
    print("WYNIK: wszystkie odwołania do sekcji zgodne ze schematem Mapy.")
    return 0


if __name__ == "__main__":
    sys.exit(glowna())
