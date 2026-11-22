# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
stopka.py — generator stopki na szablonie firmowym.

Sklada stopke dokumentu w identyfikacji wizualnej Danaco Core: gorna ramka
akcentu, wiersz z sygnatura akt, tekstem firmowym i data sporzadzenia oraz
numeracja stron w postaci "Strona N z M" (pola dynamiczne PAGE / NUMPAGES).

Tresc firmowa (tekst stopki) pochodzi z wczytanych oznaczen firmowych — nie
jest zaszyta w kodzie.
"""
from __future__ import annotations

from docx.shared import Inches

try:
    from ..wspolne import podstawy_docx as pd
except ImportError:  # pragma: no cover
    from generatory.wspolne import podstawy_docx as pd


def stopka_firmowa(sekcja, styl, oznaczenia, sygnatura: str, data: str) -> None:
    """Sklada stopke sekcji: oznaczenie, tekst firmowy, data i numeracja stron."""
    fp = sekcja.footer.paragraphs[0]
    fp.paragraph_format.tab_stops.add_tab_stop(
        Inches(pd.SZEROKOSC_KOLUMNY_CALE), pd.WD_TAB_ALIGNMENT.RIGHT)
    pd.ramka_akapitu(fp, "top", styl.akcent, 4, 4)
    pd.przebieg(
        fp,
        f"{sygnatura}   ·   {oznaczenia.stopka_tekst}   ·   {data}",
        rozmiar=7.5, kolor=styl.akcent_pomocniczy, kroj=styl.kroj)
    pd.przebieg(fp, "\tStrona ", rozmiar=7.5, kolor=styl.akcent_pomocniczy,
                kroj=styl.kroj)
    pd.pole_dynamiczne(fp, "PAGE", rozmiar=7.5, kolor=styl.akcent_pomocniczy,
                       kroj=styl.kroj)
    pd.przebieg(fp, " z ", rozmiar=7.5, kolor=styl.akcent_pomocniczy,
                kroj=styl.kroj)
    pd.pole_dynamiczne(fp, "NUMPAGES", rozmiar=7.5,
                       kolor=styl.akcent_pomocniczy, kroj=styl.kroj)
