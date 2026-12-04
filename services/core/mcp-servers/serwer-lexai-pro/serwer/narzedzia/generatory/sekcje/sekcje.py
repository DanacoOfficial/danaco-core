# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
sekcje.py — generator sekcji dokumentu.

Sklada elementy tresci sekcji w identyfikacji wizualnej Danaco Core:
  naglowek_sekcji   — tytul sekcji z dolna ramka akcentu,
  podtytul          — wyroznienie srodsekcyjne,
  akapit            — akapit tekstu (justowany),
  punkt             — punkt listy wypunktowanej,
  lista_numerowana  — kolejne punkty numerowane,
  teza              — wyrozniony lead jednozdaniowy (lewa ramka akcentu),
  punkt_definicyjny — pogrubiony lead + tresc (postac skanowalna),
  blok              — separowany pasaz na dluzsza tresc.

Generator odpowiada wylacznie za postac — tresc przekazana nie jest zmieniana.
"""
from __future__ import annotations

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

try:
    from ..wspolne import podstawy_docx as pd
except ImportError:  # pragma: no cover
    from generatory.wspolne import podstawy_docx as pd


def naglowek_sekcji(doc, styl, tekst: str):
    """Tytul sekcji z dolna ramka akcentu."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(5)
    pd.przebieg(p, str(tekst), rozmiar=11, pogrubienie=True, kolor=styl.akcent,
                kroj=styl.kroj, rozstaw=8)
    pd.ramka_akapitu(p, "bottom", styl.akcent, 6, 3)
    return p


def podtytul(doc, styl, tekst: str):
    """Wyroznienie srodsekcyjne."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    pd.przebieg(p, str(tekst), rozmiar=10, pogrubienie=True,
                kolor=styl.akcent_pomocniczy, kroj=styl.kroj)
    return p


def akapit(doc, styl, tekst, justowanie: bool = True, kolor: str | None = None,
           pogrubienie: bool = False):
    """Akapit tekstu. Lista/krotka lączona jest znakami nowej linii."""
    if isinstance(tekst, (list, tuple)):
        tekst = "\n".join(str(x) for x in tekst) if tekst else "—"
    elif not isinstance(tekst, str):
        tekst = str(tekst) if tekst is not None else "—"
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    if justowanie:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pd.przebieg(p, tekst, rozmiar=10, kolor=kolor or styl.tekst,
                pogrubienie=pogrubienie, kroj=styl.kroj)
    return p


def punkt(doc, styl, tekst: str):
    """Punkt listy wypunktowanej."""
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.left_indent = Inches(0.18)
    pd.przebieg(p, "•  " + str(tekst), rozmiar=10, kolor=styl.tekst,
                kroj=styl.kroj)
    return p


def lista_numerowana(doc, styl, punkty) -> None:
    """Renderuje kolejne punkty numerowane."""
    for i, x in enumerate(punkty or [], 1):
        akapit(doc, styl, f"{i}. {x}")


def teza(doc, styl, tekst: str):
    """Wyrozniony lead jednozdaniowy — pogrubiony, lewa ramka akcentu."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.left_indent = Inches(0.08)
    pd.przebieg(p, str(tekst), rozmiar=10.5, pogrubienie=True, kolor=styl.akcent,
                kroj=styl.kroj)
    pd.ramka_akapitu(p, "left", styl.akcent, 20, 8)
    return p


def punkt_definicyjny(doc, styl, lead: str, tresc: str):
    """Pogrubiony lead + tresc — postac skanowalna zamiast ciaglej prozy."""
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Inches(0.18)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pd.przebieg(p, "▪  ", rozmiar=10, pogrubienie=True, kolor=styl.akcent,
                kroj=styl.kroj)
    pd.przebieg(p, str(lead), rozmiar=10, pogrubienie=True,
                kolor=styl.akcent_pomocniczy, kroj=styl.kroj)
    if tresc:
        pd.przebieg(p, " — " + str(tresc), rozmiar=10, kolor=styl.tekst,
                    kroj=styl.kroj)
    return p


def blok(doc, styl, lead, tekst: str):
    """Separowany pasaz na dluzsza tresc: lewa ramka akcentu + opcjonalny lead."""
    if lead:
        pl = doc.add_paragraph()
        pl.paragraph_format.space_before = Pt(6)
        pl.paragraph_format.space_after = Pt(1)
        pl.paragraph_format.left_indent = Inches(0.10)
        pd.przebieg(pl, str(lead), rozmiar=10, pogrubienie=True,
                    kolor=styl.akcent_pomocniczy, kroj=styl.kroj)
        pd.ramka_akapitu(pl, "left", styl.akcent, 18, 9)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.left_indent = Inches(0.10)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pd.przebieg(p, str(tekst), rozmiar=10, kolor=styl.tekst, kroj=styl.kroj)
    pd.ramka_akapitu(p, "left", styl.akcent, 18, 9)
    return p


def oznaczenie_robocze(doc, styl, tekst: str):
    """Oznaczenie robocze dokumentu (pas ostrzegawczy gora i dol).

    Sluzy do jawnego oznaczenia postaci roboczej — np. konspektu wymagajacego
    zatwierdzenia. Zastepuje dawny znak wodny; oznaczenie jest nazwane i formalne.
    """
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pd.przebieg(p, str(tekst), rozmiar=10, pogrubienie=True,
                kolor=styl.stan_ostrzegawczy, kroj=styl.kroj)
    pd.ramka_akapitu(p, "top", styl.stan_ostrzegawczy, 8, 4)
    pd.ramka_akapitu(p, "bottom", styl.stan_ostrzegawczy, 8, 4)
    return p
