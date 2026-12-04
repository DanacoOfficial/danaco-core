# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
podstawy_docx.py — niskopoziomowe prymitywy skladu docx.

Prymitywy warstwy postaci: cieniowanie komorek, ramki komorek i akapitow,
przebiegi tekstu, pola dynamiczne (numer strony), marginesy i szerokosci
tabel. Operuja bezposrednio na strukturze OXML dokumentu. Sa wspolne dla
generatorow naglowka, stopki, metryki, tabel i sekcji.

Paleta wizualna (StylWizualny) wyprowadzana jest z akcentu firmowego wczytanego
z szablonu — nie jest zaszyta na sztywno w tym module.
"""
from __future__ import annotations

from dataclasses import dataclass

from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT  # noqa: F401
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

# Szerokosc kolumny tekstu przy marginesach 25,4 mm na A4 (cale).
SZEROKOSC_KOLUMNY_CALE = 6.27

# Kolejnosc elementow OXML — wstawianie zgodne ze schematem WordprocessingML.
_PPR_PO_PBDR = ['w:shd', 'w:tabs', 'w:suppressAutoHyphens', 'w:kinsoku',
                'w:wordWrap', 'w:overflowPunct', 'w:topLinePunct',
                'w:autoSpaceDE', 'w:autoSpaceDN', 'w:bidi', 'w:adjustRightInd',
                'w:snapToGrid', 'w:spacing', 'w:ind', 'w:contextualSpacing',
                'w:mirrorIndents', 'w:suppressOverlap', 'w:jc',
                'w:textDirection', 'w:textAlignment', 'w:textboxTightWrap',
                'w:outlineLvl', 'w:divId', 'w:cnfStyle', 'w:rPr', 'w:sectPr',
                'w:pPrChange']
_TC_PO_RAMKACH = ['w:shd', 'w:noWrap', 'w:tcMar', 'w:textDirection', 'w:tcFit',
                  'w:vAlign', 'w:hideMark', 'w:cellIns', 'w:cellDel',
                  'w:cellMerge', 'w:tcPrChange']
_TC_PO_SHD = ['w:noWrap', 'w:tcMar', 'w:textDirection', 'w:tcFit', 'w:vAlign',
              'w:hideMark', 'w:cellIns', 'w:cellDel', 'w:cellMerge',
              'w:tcPrChange']
_TBL_PO_UKLADZIE = ['w:tblCellMar', 'w:tblLook', 'w:tblCaption',
                    'w:tblDescription']
_TBL_PO_CELLMAR = ['w:tblLook', 'w:tblCaption', 'w:tblDescription']
_RPR_PO_SPACING = ['w:w', 'w:kern', 'w:position', 'w:sz', 'w:szCs',
                   'w:highlight', 'w:u', 'w:effect', 'w:bdr', 'w:shd',
                   'w:fitText', 'w:vertAlign', 'w:rtl', 'w:cs', 'w:em',
                   'w:lang', 'w:eastAsianLayout', 'w:specVanish', 'w:oMath']


@dataclass
class StylWizualny:
    """Paleta i krój skladu — wyprowadzone z oznaczen firmowych."""

    akcent: str
    akcent_pomocniczy: str
    wypelnienie_naglowka: str
    tekst_naglowka: str
    pas: str
    tlo_naprzemienne: str
    siatka: str
    tekst: str
    stan_pozytywny: str
    stan_negatywny: str
    stan_ostrzegawczy: str
    kroj: str

    @classmethod
    def z_oznaczen(cls, oznaczenia) -> "StylWizualny":
        """Buduje palete z wczytanych oznaczen firmowych."""
        akcent = oznaczenia.akcent
        return cls(
            akcent=akcent,
            akcent_pomocniczy=oznaczenia.akcent_pomocniczy,
            wypelnienie_naglowka=akcent,
            tekst_naglowka="FFFFFF",
            pas="E1F0EB",
            tlo_naprzemienne="F7F8FA",
            siatka="D8DCE3",
            tekst="222222",
            stan_pozytywny=akcent,
            stan_negatywny="C0392B",
            stan_ostrzegawczy="B7791F",
            kroj=oznaczenia.kroj,
        )


def cieniuj(komorka, hex_koloru: str) -> None:
    """Ustawia cieniowanie tla komorki."""
    tcPr = komorka._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_koloru)
    tcPr.insert_element_before(shd, *_TC_PO_SHD)


def ramka_komorki(komorka, gora: bool = False, dol: bool = False,
                  kolor: str = "D8DCE3", grubosc: int = 4) -> None:
    """Ustawia ramki komorki (gorna i/lub dolna)."""
    tcPr = komorka._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for krawedz in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{krawedz}")
        if (krawedz == "top" and gora) or (krawedz == "bottom" and dol):
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(grubosc))
            el.set(qn("w:color"), kolor)
        else:
            el.set(qn("w:val"), "nil")
        b.append(el)
    tcPr.insert_element_before(b, *_TC_PO_RAMKACH)


def ramka_akapitu(akapit, strona: str, kolor: str, grubosc: int,
                  odstep: int = 4) -> None:
    """Dodaje ramke po wskazanej stronie akapitu (top/bottom/left/right)."""
    pPr = akapit._p.get_or_add_pPr()
    pbdr = pPr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        pPr.insert_element_before(pbdr, *_PPR_PO_PBDR)
    el = OxmlElement(f"w:{strona}")
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(grubosc))
    el.set(qn("w:space"), str(odstep))
    el.set(qn("w:color"), kolor)
    pbdr.append(el)


def przebieg(akapit, tekst: str, rozmiar: float = 10, pogrubienie: bool = False,
             kursywa: bool = False, kolor: str = "222222",
             kroj: str = "Arial", rozstaw: int | None = None):
    """Dodaje przebieg tekstu o zadanym kroju, rozmiarze i kolorze."""
    r = akapit.add_run(tekst)
    r.font.name = kroj
    r.font.size = Pt(rozmiar)
    r.font.bold = pogrubienie
    r.font.italic = kursywa
    r.font.color.rgb = RGBColor.from_string(kolor)
    if rozstaw:
        rPr = r._r.get_or_add_rPr()
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:val"), str(rozstaw))
        rPr.insert_element_before(sp, *_RPR_PO_SPACING)
    return r


def pole_dynamiczne(akapit, rodzaj: str, rozmiar: float = 7.5,
                    kolor: str = "5F5E5A", kroj: str = "Arial") -> None:
    """Wstawia pole dynamiczne (np. PAGE, NUMPAGES) do akapitu."""
    r = akapit.add_run()
    r.font.name = kroj
    r.font.size = Pt(rozmiar)
    r.font.color.rgb = RGBColor.from_string(kolor)
    beg = OxmlElement("w:fldChar")
    beg.set(qn("w:fldCharType"), "begin")
    ins = OxmlElement("w:instrText")
    ins.set(qn("xml:space"), "preserve")
    ins.text = f" {rodzaj} "
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    r._r.append(beg)
    r._r.append(ins)
    r._r.append(end)


def marginesy_komorek(tabela, gora: int = 40, dol: int = 40, lewo: int = 90,
                      prawo: int = 90) -> None:
    """Ustawia wewnetrzne marginesy komorek tabeli (w dxa)."""
    tblPr = tabela._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for krawedz, val in (("top", gora), ("left", lewo), ("bottom", dol),
                         ("right", prawo)):
        el = OxmlElement(f"w:{krawedz}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.insert_element_before(mar, *_TBL_PO_CELLMAR)


def ustal_szerokosci(tabela, szerokosci_cale: list[float]) -> None:
    """Wymusza staly uklad tabeli i szerokosci kolumn (w calach).

    Poza szerokosciami komorek aktualizuje siatke tabeli (``w:tblGrid``/
    ``w:gridCol``) — to jej uzywa mechanizm skladu przy ukladzie stalym; bez tego
    kolumny rozkladaja sie rowno niezaleznie od zadanych szerokosci.
    """
    tabela.autofit = False
    tabela.allow_autofit = False
    tbl = tabela._tbl
    tblPr = tbl.tblPr
    lay = tblPr.find(qn("w:tblLayout"))
    if lay is None:
        lay = OxmlElement("w:tblLayout")
        tblPr.insert_element_before(lay, *_TBL_PO_UKLADZIE)
    lay.set(qn("w:type"), "fixed")
    twipsy = [int(round(s * 1440)) for s in szerokosci_cale]
    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        for gc in list(grid.findall(qn("w:gridCol"))):
            grid.remove(gc)
        for w in twipsy:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(w))
            grid.append(gc)
    for wiersz in tabela.rows:
        for i, c in enumerate(wiersz.cells):
            c.width = Inches(szerokosci_cale[i])
