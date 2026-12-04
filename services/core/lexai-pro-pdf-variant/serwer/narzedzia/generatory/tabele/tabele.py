# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
tabele.py — generator tabel dokumentu.

Sklada tabele w identyfikacji wizualnej Danaco Core:
  tabela_metryczna    — dwie kolumny klucz/wartosc (metryka, zestawienia),
  tabela_naglowkowa   — tabela z wierszem naglowkowym i wierszami danych,
  wykaz_dowodow       — tabela wykazu dowodow (pozycja, fakt, dowod, karta),
  os_czasu            — tabela osi czasu (data, zdarzenie, odwolanie do akt).

Dla sekcji kompletnosciowych pusty zbior danych NIE jest maskowany wierszem
udajacym wpis — po podaniu `komunikat_pusty` renderuje sie jawny komunikat braku.
"""
from __future__ import annotations

from docx.enum.text import WD_ALIGN_PARAGRAPH

try:
    from ..wspolne import podstawy_docx as pd
except ImportError:  # pragma: no cover — uruchomienie modulu poza pakietem
    from generatory.wspolne import podstawy_docx as pd


def tabela_metryczna(doc, styl, wiersze) -> None:
    """Renderuje tabele dwukolumnowa klucz/wartosc.

    `wiersze` — lista par (klucz, wartosc). Wartosc moze byc para (tekst, kolor)
    wymuszajaca kolor przebiegu (np. stan negatywny na czerwono).
    """
    if not wiersze:
        return
    szer_klucz = 2.15
    t = doc.add_table(rows=len(wiersze), cols=2)
    pd.ustal_szerokosci(t, [szer_klucz, pd.SZEROKOSC_KOLUMNY_CALE - szer_klucz])
    pd.marginesy_komorek(t)
    for i, (klucz, wartosc) in enumerate(wiersze):
        c0, c1 = t.rows[i].cells
        pd.cieniuj(c0, styl.pas if i % 2 else styl.tlo_naprzemienne)
        pd.cieniuj(c1, styl.pas if i % 2 else "FFFFFF")
        # Tabele bez linii — segmentacja wyłącznie cieniowaniem, bez siatki.
        pd.przebieg(c0.paragraphs[0], str(klucz), rozmiar=9.5, pogrubienie=True,
                    kolor=styl.akcent_pomocniczy, kroj=styl.kroj)
        kolor = styl.tekst
        if isinstance(wartosc, tuple):
            wartosc, kolor = wartosc[0], wartosc[1]
        pd.przebieg(c1.paragraphs[0], str(wartosc), rozmiar=10, kolor=kolor,
                    kroj=styl.kroj)


def tabela_naglowkowa(doc, styl, naglowki, dane, szerokosci,
                      komunikat_pusty: str | None = None) -> None:
    """Renderuje tabele z wierszem naglowkowym i wierszami danych.

    Gdy `dane` sa puste i podano `komunikat_pusty`, renderuje jawny komunikat
    braku zamiast pustej tabeli. Wartosc komorki moze byc para (tekst, kolor).
    """
    if not dane:
        if komunikat_pusty:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = pd.Pt(3)
            pd.przebieg(p, komunikat_pusty, rozmiar=10,
                        kolor=styl.akcent_pomocniczy, kroj=styl.kroj)
            return
        dane = [["—"] * len(naglowki)]
    t = doc.add_table(rows=1 + len(dane), cols=len(naglowki))
    pd.ustal_szerokosci(t, szerokosci)
    pd.marginesy_komorek(t)
    for j, h in enumerate(naglowki):
        c = t.rows[0].cells[j]
        pd.cieniuj(c, styl.wypelnienie_naglowka)
        pd.przebieg(c.paragraphs[0], str(h), rozmiar=9.5, pogrubienie=True,
                    kolor=styl.tekst_naglowka, kroj=styl.kroj)
    for i, wiersz in enumerate(dane):
        for j, wartosc in enumerate(wiersz):
            c = t.rows[1 + i].cells[j]
            pd.cieniuj(c, styl.pas if i % 2 else "FFFFFF")
            # Tabele bez linii — bez siatki; segmentacja cieniowaniem wierszy.
            kolor = styl.tekst
            if isinstance(wartosc, tuple):
                wartosc, kolor = wartosc[0], wartosc[1]
            akapit = c.paragraphs[0]
            if j == 0 and len(str(wartosc)) <= 3:
                akapit.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pd.przebieg(akapit, str(wartosc), rozmiar=10, kolor=kolor,
                        kroj=styl.kroj)


def wykaz_dowodow(doc, styl, pozycje,
                  komunikat_pusty: str = "[wykaz dowodow bez pozycji]") -> None:
    """Renderuje wykaz dowodow.

    `pozycje` — lista slownikow z kluczami: fakt, dowod, karta (albo pinpoint).
    Sklad odpowiada wylacznie za postac — tresc pozycji nie jest zmieniana.
    """
    naglowki = ["Fakt", "Dowod", "Karty akt"]
    dane = []
    for x in pozycje or []:
        if isinstance(x, dict):
            dane.append([
                str(x.get("fakt") or x.get("teza", "—")),
                str(x.get("dowod") or x.get("pinpoint")
                    or "; ".join(str(d) for d in (x.get("dowody") or []))
                    or "—"),
                str(x.get("karta") or x.get("karty", "—")),
            ])
        else:
            dane.append([str(x), "—", "—"])
    szer = [pd.SZEROKOSC_KOLUMNY_CALE - 4.0, 2.6, 1.4]
    tabela_naglowkowa(doc, styl, naglowki, dane, szer,
                      komunikat_pusty=komunikat_pusty)


def os_czasu(doc, styl, zdarzenia,
             komunikat_pusty: str = "[os czasu bez wpisow]") -> None:
    """Renderuje os czasu.

    `zdarzenia` — lista slownikow z kluczami: data, zdarzenie (albo opis),
    odwolanie do akt (pinpoint albo dokument).
    """
    naglowki = ["Data", "Zdarzenie", "Odwolanie do akt"]
    dane = []
    for x in zdarzenia or []:
        if isinstance(x, dict):
            dane.append([
                str(x.get("data", "—")),
                str(x.get("zdarzenie") or x.get("opis", "—")),
                str(x.get("pinpoint") or x.get("dokument")
                    or x.get("karta", "—")),
            ])
        else:
            dane.append(["—", str(x), "—"])
    szer = [1.3, pd.SZEROKOSC_KOLUMNY_CALE - 3.6, 2.3]
    tabela_naglowkowa(doc, styl, naglowki, dane, szer,
                      komunikat_pusty=komunikat_pusty)
