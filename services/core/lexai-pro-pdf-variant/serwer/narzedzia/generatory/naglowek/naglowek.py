# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
naglowek.py — generator naglowka opisu na szablonie firmowym.

Sklada naglowek dokumentu w identyfikacji wizualnej Danaco Core:
  naglowek_firmowy — logo firmowe w naglowku sekcji z dolna ramka akcentu,
  blok_tytulowy    — tytul dokumentu wraz z wierszem oznaczenia (sygnatura,
                     tekst firmowy, data sporzadzenia).

Tresc firmowa (logo, tekst oznaczenia) pochodzi z wczytanych oznaczen firmowych
— nie jest zaszyta w kodzie.
"""
from __future__ import annotations

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

try:
    from ..wspolne import podstawy_docx as pd
except ImportError:  # pragma: no cover
    from generatory.wspolne import podstawy_docx as pd


def naglowek_firmowy(sekcja, styl, oznaczenia) -> None:
    """Sklada naglowek sekcji: logo firmowe i dolna ramka akcentu.

    Gdy zasob logo nie jest dostepny, naglowek sklada sie z samego oznaczenia
    tekstowego wydawcy — sklad pozostaje wykonalny.
    """
    hp = sekcja.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    hp.paragraph_format.space_after = Pt(2)
    if oznaczenia.logo_sciezka:
        hp.add_run().add_picture(oznaczenia.logo_sciezka, width=Inches(2.4))
    else:
        pd.przebieg(hp, oznaczenia.wydawca, rozmiar=13, pogrubienie=True,
                    kolor=styl.akcent, kroj=styl.kroj, rozstaw=12)
    pd.ramka_akapitu(hp, "bottom", styl.akcent, 10, 6)


def blok_tytulowy(doc, styl, oznaczenia, tytul: str, sygnatura: str,
                  data: str) -> None:
    """Sklada blok tytulowy dokumentu: tytul i wiersz oznaczenia.

    Wiersz oznaczenia lączy sygnature akt, tekst firmowy naglowka oraz date
    sporzadzenia. Tekst firmowy pochodzi z wczytanych oznaczen.
    """
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    pd.przebieg(p, str(tytul).upper(), rozmiar=20, pogrubienie=True,
                kolor=styl.akcent, kroj=styl.kroj, rozstaw=20)
    p2 = doc.add_paragraph()
    p2.paragraph_format.space_after = Pt(6)
    pd.przebieg(
        p2,
        f"Sygn. akt {sygnatura}   ·   {oznaczenia.naglowek_tekst}   ·   {data}",
        rozmiar=8.5, kursywa=True, kolor=styl.akcent_pomocniczy, kroj=styl.kroj)
    pd.ramka_akapitu(p2, "left", styl.akcent, 24, 8)
