# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
metryka.py — generator metryki dokumentu.

Sklada metryke (naglowek ewidencyjny) dokumentu w postaci tabeli metrycznej:
para pol klucz/wartosc — sygnatura, oznaczenie stron, organ prowadzacy, daty,
wydawca. Metryke wykorzystuja opracowania sprawy oraz zarzadzenie.

Generator odpowiada wylacznie za postac — wartosci pol nie sa zmieniane.
"""
from __future__ import annotations

try:
    from ..tabele import tabele
except ImportError:  # pragma: no cover
    from generatory.tabele import tabele


# Kolejnosc i etykiety pol metryki dokumentu (naglowek ewidencyjny).
_POLA = [
    ("sygnatura", "Sygnatura akt"),
    ("strony", "Oznaczenie stron"),
    ("organ", "Organ prowadzący"),
    ("instancja", "Instancja"),
    ("etap", "Etap procesowy"),
    ("data_wszczecia", "Data wszczęcia postępowania"),
    ("terminy", "Terminy oznaczone"),
    ("data", "Data sporządzenia"),
    ("wydawca", "Wydawca"),
]


def metryka_dokumentu(doc, styl, pola: dict) -> None:
    """Renderuje metryke dokumentu z przekazanego slownika pol.

    Uwzglednia wylacznie pola obecne i niepuste, w ustalonej kolejnosci; pola
    spoza slownika `_POLA` dopisuje na koncu w kolejnosci przekazania.
    """
    wiersze = []
    uzyte = set()
    for klucz, etykieta in _POLA:
        wartosc = pola.get(klucz)
        if wartosc not in (None, "", "—"):
            wiersze.append((etykieta, str(wartosc)))
            uzyte.add(klucz)
    for klucz, wartosc in (pola or {}).items():
        if klucz not in uzyte and wartosc not in (None, "", "—"):
            etykieta = str(klucz).replace("_", " ").capitalize()
            wiersze.append((etykieta, str(wartosc)))
    tabele.tabela_metryczna(doc, styl, wiersze)


def zestawienie(doc, styl, wiersze) -> None:
    """Renderuje dowolne zestawienie metryczne (pary klucz/wartosc).

    Cienki nakładka na tabele metryczna dla sekcji zestawieniowych opracowan
    (rodzaj postepowania, terminy, koszty, sygnatura), z zachowaniem tej samej postaci.
    """
    tabele.tabela_metryczna(doc, styl, wiersze)
