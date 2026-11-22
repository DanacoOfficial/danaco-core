# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Analiza PDF z aktami — ekstrakcja tekstu, tabel, metadanych, rozpoznanie skanu
==============================================================================

Obsługuje:
- ekstrakcję tekstu z PDF natywnych (pdfplumber),
- ekstrakcję metadanych (autor, data, liczba stron),
- rozpoznanie, czy PDF jest skanem (wymaga rozpoznawania treści) czy natywny,
- ekstrakcję tabel (np. wykaz rozliczeń, lista załączników),
- raport pokrycia — które strony mają tekst, które są skanem.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

# Limity obronne na niezaufanych PDF: rozmiar pliku i liczba stron — chronią
# pamięć i procesor przed plikiem-bombą lub dokumentem o absurdalnej objętości.
_MAKS_BAJTOW_PDF = 512 * 1024 * 1024     # 512 MB
_MAKS_STRON = 5000


class BladPdf(ValueError):
    """Błąd parsowania PDF."""


def _wczytaj_pdf(sciezka):
    try:
        import pdfplumber
    except ImportError:
        raise BladPdf("Wymagana biblioteka pdfplumber. Zainstaluj: pip install pdfplumber")
    sciezka = Path(sciezka)
    if not sciezka.exists():
        raise BladPdf(f"Plik PDF nie istnieje: {sciezka}")
    if sciezka.suffix.lower() != ".pdf":
        raise BladPdf(f"Plik nie jest PDF: {sciezka}")
    if sciezka.stat().st_size > _MAKS_BAJTOW_PDF:
        raise BladPdf(f"PDF {round(sciezka.stat().st_size / 1048576)} MB przekracza limit "
                      f"{_MAKS_BAJTOW_PDF // 1048576} MB (ochrona pamięci).")
    pdf = pdfplumber.open(sciezka)
    if len(pdf.pages) > _MAKS_STRON:
        n = len(pdf.pages)
        pdf.close()
        raise BladPdf(f"PDF ma {n} stron — przekracza limit {_MAKS_STRON}. "
                      f"Zawęź zakres (ekstraktuj_strony) lub podziel dokument.")
    return pdf, sciezka


def analizuj_pdf(sciezka, prog_pustej_strony: int = 50) -> dict:
    """Pełna analiza PDF — metadane + pokrycie tekstu. Zwraca m.in.
    {liczba_stron, tekst_natywny, rozpoznanie_tresci_potrzebne, strony_z_tekstem,
    strony_bez_tekstu, autor, data_utworzenia, liczba_tabel}."""
    pdf, p = _wczytaj_pdf(sciezka)
    try:
        n = len(pdf.pages)
        meta = pdf.metadata or {}
        strony_z_tekstem, strony_bez_tekstu, liczba_tabel = [], [], 0
        for i, strona in enumerate(pdf.pages, 1):
            try:
                tekst = strona.extract_text() or ""
                liczba_tabel += len(strona.extract_tables() or [])
                if len(tekst.strip()) >= prog_pustej_strony:
                    strony_z_tekstem.append(i)
                else:
                    strony_bez_tekstu.append(i)
            except Exception:
                strony_bez_tekstu.append(i)
        rozpoznanie_potrzebne = len(strony_bez_tekstu) > n * 0.5  # >50% bez tekstu = skan
        return {
            "sciezka": str(p),
            "rozmiar_kb": round(p.stat().st_size / 1024, 1),
            "liczba_stron": n,
            "strony_z_tekstem": strony_z_tekstem,
            "liczba_stron_z_tekstem": len(strony_z_tekstem),
            "strony_bez_tekstu": strony_bez_tekstu,
            "liczba_stron_bez_tekstu": len(strony_bez_tekstu),
            "tekst_natywny": len(strony_z_tekstem) > n * 0.5,
            "rozpoznanie_tresci_potrzebne": rozpoznanie_potrzebne,
            "liczba_tabel": liczba_tabel,
            "tytul": meta.get("Title", ""),
            "autor": meta.get("Author", ""),
            "producent": meta.get("Producer", ""),
            "tworca": meta.get("Creator", ""),
            "data_utworzenia": str(meta.get("CreationDate", ""))[:30],
            "data_modyfikacji": str(meta.get("ModDate", ""))[:30],
        }
    finally:
        pdf.close()


def ekstraktuj_tekst(sciezka, separator_stron: str = "\n\n--- STRONA {n} ---\n\n") -> str:
    """Wyciąga cały tekst z PDF z separatorami stron."""
    pdf, _ = _wczytaj_pdf(sciezka)
    try:
        czesci = []
        for i, strona in enumerate(pdf.pages, 1):
            tekst = strona.extract_text() or ""
            if tekst.strip():
                czesci.append(separator_stron.format(n=i) + tekst)
        return "".join(czesci)
    finally:
        pdf.close()


def ekstraktuj_strony(sciezka, ze_strony: int = 1, do_strony: Optional[int] = None) -> list[dict]:
    """Ekstrakcja per strona z metadanymi: [{numer, tekst, ma_tekst,
    dlugosc_tekstu, tabele, liczba_tabel}]."""
    pdf, _ = _wczytaj_pdf(sciezka)
    try:
        if ze_strony < 1:
            ze_strony = 1
        strony = pdf.pages[ze_strony - 1: do_strony]
        wynik = []
        for offset, strona in enumerate(strony):
            numer = ze_strony + offset
            tekst = strona.extract_text() or ""
            tabele = strona.extract_tables() or []
            wynik.append({"numer": numer, "tekst": tekst,
                          "dlugosc_tekstu": len(tekst.strip()),
                          "ma_tekst": len(tekst.strip()) >= 50,
                          "tabele": tabele, "liczba_tabel": len(tabele)})
        return wynik
    finally:
        pdf.close()


def ekstraktuj_tabele(sciezka) -> list[dict]:
    """Wyciąga wszystkie tabele z PDF: [{strona, indeks_tabeli, wiersze,
    liczba_wierszy, liczba_kolumn}]."""
    pdf, _ = _wczytaj_pdf(sciezka)
    try:
        wszystkie = []
        for i, strona in enumerate(pdf.pages, 1):
            for j, tabela in enumerate(strona.extract_tables() or [], 1):
                if not tabela:
                    continue
                wszystkie.append({"strona": i, "indeks_tabeli": j, "wiersze": tabela,
                                  "liczba_wierszy": len(tabela),
                                  "liczba_kolumn": len(tabela[0]) if tabela else 0})
        return wszystkie
    finally:
        pdf.close()
