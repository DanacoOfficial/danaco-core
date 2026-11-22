# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Narzędzia przetwarzania dokumentów
==================================

Rejestruje na serwerze narzędziowym rodzinę przetwarzania dokumentów: analiza
PDF, ekstrakcja tekstu/tabel, rozpoznanie treści skanów (OCR), rozpoznanie
rodzaju pisma, podział pliku wpływu według granic pism, skład DOCX→PDF, suma
kontrolna i różnica dokumentów, oraz raport zdolności środowiska.

Walidacja wejścia (istnienie pliku, rozszerzenie) sygnalizuje błąd odpowiedzią
zanim ciało narzędzia ruszy — zamiast surowego wyjątku z głębi bibliotek.
"""
from __future__ import annotations

from pathlib import Path

from serwer.rdzen.odpowiedz import narzedzie, BladNarzedzia

from . import analiza_pdf as _pdf
from . import podzial_wplywu as _podzial
from . import rozpoznawanie_tresci as _ocr
from . import sklad_dokumentow as _sklad


def _wymagaj_pliku(sciezka: str, rozszerzenia: tuple = ()) -> None:
    p = Path(sciezka or "")
    if not str(sciezka or "").strip():
        raise BladNarzedzia("BRAK_PLIKU", "Pusta ścieżka pliku.", {"sciezka": sciezka})
    if not p.exists():
        raise BladNarzedzia("BRAK_PLIKU", f"Brak pliku: {p}", {"sciezka": str(p)})
    if not p.is_file():
        raise BladNarzedzia("BRAK_PLIKU", f"Ścieżka nie jest plikiem: {p}", {"sciezka": str(p)})
    if rozszerzenia and p.suffix.lower() not in rozszerzenia:
        raise BladNarzedzia("ZLE_ROZSZERZENIE",
                            f"Nieobsługiwane rozszerzenie '{p.suffix}' pliku {p.name} "
                            f"(dozwolone: {', '.join(rozszerzenia)}).", {"sciezka": str(p)})


def register(serwer, ctx) -> None:
    def narz(**kw):
        return narzedzie(serwer, ctx, **kw)

    @narz(tryb="RO")
    def dokument_zdolnosci() -> dict:
        """Dostępność zależności środowiska (pdf/rozpoznanie treści/skład DOCX→PDF)
        oraz efektywne zdolności (łańcuchy łagodnej degradacji)."""
        return _sklad.zdolnosci_srodowiska()

    @narz(tryb="RO")
    def dokument_analiza_pdf(sciezka: str) -> dict:
        """Analiza PDF: liczba stron, czy natywny/skan, metadane, liczba tabel."""
        _wymagaj_pliku(sciezka, (".pdf",))
        try:
            return _pdf.analizuj_pdf(sciezka)
        except _pdf.BladPdf as e:
            raise BladNarzedzia("PDF_BLAD", str(e), {"sciezka": sciezka})

    @narz(tryb="RO")
    def dokument_tekst_pdf(sciezka: str) -> str:
        """Ekstrakcja tekstu z PDF natywnego (per strona)."""
        _wymagaj_pliku(sciezka, (".pdf",))
        try:
            return _pdf.ekstraktuj_tekst(sciezka)
        except _pdf.BladPdf as e:
            raise BladNarzedzia("PDF_BLAD", str(e), {"sciezka": sciezka})

    @narz(tryb="RO")
    def dokument_tabele_pdf(sciezka: str) -> list:
        """Ekstrakcja tabel z PDF (np. wykaz rozliczeń, lista załączników)."""
        _wymagaj_pliku(sciezka, (".pdf",))
        try:
            return _pdf.ekstraktuj_tabele(sciezka)
        except _pdf.BladPdf as e:
            raise BladNarzedzia("PDF_BLAD", str(e), {"sciezka": sciezka})

    @narz(tryb="RO")
    def dokument_rozpoznaj_pdf(sciezka: str, jezyk: str = "pol", dpi: int = 300) -> dict:
        """Rozpoznanie treści skanowanego PDF (per strona) modelem polskim."""
        _wymagaj_pliku(sciezka, (".pdf",))
        try:
            return _ocr.rozpoznaj_pdf(sciezka, jezyk=jezyk, dpi=dpi)
        except _ocr.BladRozpoznania as e:
            raise BladNarzedzia("ROZPOZNANIE_BLAD", str(e), {"sciezka": sciezka})

    @narz(tryb="RO")
    def dokument_rozpoznaj_obraz(sciezka: str, jezyk: str = "pol") -> dict:
        """Rozpoznanie treści pojedynczego obrazu (JPG/PNG/TIFF)."""
        _wymagaj_pliku(sciezka, (".jpg", ".jpeg", ".png", ".tif", ".tiff"))
        try:
            return _ocr.rozpoznaj_obraz(sciezka, jezyk=jezyk)
        except _ocr.BladRozpoznania as e:
            raise BladNarzedzia("ROZPOZNANIE_BLAD", str(e), {"sciezka": sciezka})

    @narz(tryb="RO")
    def dokument_rozpoznaj_rodzaj(tekst: str) -> dict:
        """Rozpoznaje rodzaj pisma z jego treści (pozew, wniosek, zażalenie,
        apelacja, postanowienie, wyrok, wezwanie, pełnomocnictwo…). Zwraca
        {rodzaj, pewnosc, sygnaly}."""
        return _podzial.rozpoznaj_rodzaj(tekst or "")

    @narz(tryb="RW")
    def dokument_podzial_wplywu(sciezka: str, jezyk: str = "pol", dpi: int = 300,
                                zapisz_skladowe: bool = False,
                                katalog_wyj: str = "", teczka_sprawy: str = "",
                                id_sprawy: str = "") -> dict:
        """Dzieli plik wpływu według granic pism i rozpoznaje rodzaj każdego
        pisma (propozycja podziału i dekretacji — nie wiąże). Gdy
        `zapisz_skladowe=True` i dostępny jest zapis PDF, zapisuje każde pismo
        jako odrębny plik (treść bez zmiany). Podzielone dokumenty przychodzące
        trafiają do podfolderu `akta/` sprawy, gdy wskazano `teczka_sprawy` albo
        `id_sprawy` (kontrakt folderów uklad_teczki) — chyba że jawnie podano
        `katalog_wyj`. Zwraca {liczba_pism, pisma, ...}."""
        _wymagaj_pliku(sciezka, (".pdf",))
        cel = katalog_wyj or None
        if not cel and (str(teczka_sprawy or "").strip() or str(id_sprawy or "").strip()):
            # dokumenty przychodzące/podzielone → akta/ (wsad sprawy)
            from serwer.narzedzia.akta.uklad_teczki import sciezki_teczki
            from serwer.narzedzia.akta.rejestr_sprawy import BladAkt
            klucz = id_sprawy.strip() if str(id_sprawy or "").strip() else teczka_sprawy
            try:
                cel = str(sciezki_teczki(klucz).akta)
            except BladAkt as e:
                raise BladNarzedzia(e.kod or "SPRAWA_NIEODNALEZIONA", e.opis, e.szczegoly)
        try:
            return _podzial.podzial_pliku_wplywu(
                sciezka, jezyk=jezyk, dpi=dpi, zapisz_skladowe=zapisz_skladowe,
                katalog_wyj=cel)
        except (FileNotFoundError, ValueError) as e:
            raise BladNarzedzia("PODZIAL_WEJSCIE_NIEPOPRAWNE", str(e), {"sciezka": sciezka})

    @narz(tryb="RW")
    def dokument_docx_na_pdf(sciezka_docx: str, katalog_wyj: str = "") -> dict:
        """Składa DOCX do PDF 1:1 (LibreOffice headless). Zwraca ścieżkę PDF."""
        _wymagaj_pliku(sciezka_docx, (".docx",))
        try:
            pdf = _sklad.docx_na_pdf(sciezka_docx, katalog_wyj or None)
        except _sklad.BladSkladu as e:
            raise BladNarzedzia("SKLAD_BLAD", str(e), {"sciezka": sciezka_docx})
        return {"pdf": pdf}

    @narz(tryb="RO")
    def dokument_suma_kontrolna(sciezka: str) -> dict:
        """SHA-256 pliku (prowenancja źródeł)."""
        _wymagaj_pliku(sciezka)
        try:
            return _sklad.suma_kontrolna(sciezka)
        except _sklad.BladSkladu as e:
            raise BladNarzedzia("SUMA_BLAD", str(e), {"sciezka": sciezka})

    @narz(tryb="RO")
    def dokument_roznica(sciezka_a: str, sciezka_b: str) -> dict:
        """Różnica tekstowa dwóch dokumentów/pism (.txt/.md/.docx)."""
        for sc in (sciezka_a, sciezka_b):
            _wymagaj_pliku(sc)
        try:
            return _sklad.roznica_dokumentow(sciezka_a, sciezka_b)
        except _sklad.BladSkladu as e:
            raise BladNarzedzia("ROZNICA_BLAD", str(e))
