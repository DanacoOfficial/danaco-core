# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rodzina dokument (11 narzędzi) — obsługa dokumentów wpływu.

Składniki zewnętrzne (łagodna degradacja przy braku):
    pdfplumber   — warstwa tekstowa i tabele PDF,
    pypdfium2    — rastrowanie stron PDF (dla rozpoznania tekstu ze skanów)
                   oraz podział pliku łączonego,
    pytesseract  — rozpoznanie tekstu (OCR) z obrazów,
    Pillow       — obsługa obrazów,
    LibreOffice (soffice) albo docx2pdf — skład DOCX→PDF.
Narzędzie `dokument_zdolnosci` zwraca stan składników.
"""
from __future__ import annotations

import difflib
import hashlib
import importlib
import shutil
import subprocess
from pathlib import Path

from serwer.modul_glowny.kontrakt_odpowiedzi import (BladNarzedzia, narzedzie,
                                                     wykonane)

RODZAJE_DOKUMENTOW = (
    ("wyrok", ("wyrok", "w imieniu rzeczypospolitej")),
    ("postanowienie", ("postanowienie",)),
    ("nakaz zapłaty", ("nakaz zapłaty", "nakaz zaplaty")),
    ("zarządzenie", ("zarządzenie", "zarzadzenie")),
    ("pozew", ("pozew",)),
    ("apelacja", ("apelacja",)),
    ("zażalenie", ("zażalenie", "zazalenie")),
    ("sprzeciw", ("sprzeciw",)),
    ("odpowiedź na pozew", ("odpowiedź na pozew", "odpowiedz na pozew")),
    ("wezwanie", ("wezwanie",)),
    ("zawiadomienie", ("zawiadomienie",)),
    ("opinia biegłego", ("opinia biegłego", "opinia bieglego")),
    ("protokół", ("protokół", "protokol")),
    ("umowa", ("umowa",)),
    ("faktura", ("faktura",)),
    ("pełnomocnictwo", ("pełnomocnictwo", "pelnomocnictwo")),
)


def _skladnik(nazwa: str):
    try:
        return importlib.import_module(nazwa)
    except ImportError:
        return None


def _wymagaj(nazwa: str):
    modul = _skladnik(nazwa)
    if modul is None:
        raise BladNarzedzia(
            f"Brak składnika „{nazwa}” — patrz dokument_zdolnosci; "
            f"instalacja: pip install {nazwa}")
    return modul


def _plik(sciezka: str) -> Path:
    plik = Path(sciezka)
    if not plik.is_file():
        raise BladNarzedzia(f"Brak pliku: {sciezka}")
    return plik


def _tekst_pdf(plik: Path, do_strony: int | None = None) -> str:
    pdfplumber = _wymagaj("pdfplumber")
    czesci: list[str] = []
    with pdfplumber.open(str(plik)) as pdf:
        for strona in pdf.pages[:do_strony]:
            czesci.append(strona.extract_text() or "")
    return "\n".join(czesci)


def _rozpoznaj_rodzaj_z_tekstu(tekst: str) -> dict:
    poczatek = tekst[:4000].lower()
    for rodzaj, znamiona in RODZAJE_DOKUMENTOW:
        for znamie in znamiona:
            if znamie in poczatek:
                return {"rodzaj": rodzaj, "znamie": znamie}
    return {"rodzaj": "pismo — rodzaj nieustalony", "znamie": None}


def zarejestruj(mcp) -> None:

    @narzedzie(mcp, rodzina="dokument", tryb="odczyt",
               opis="Stan składników obsługi dokumentów (rozpoznanie tekstu, "
                    "warstwa tekstowa, rastrowanie, skład DOCX→PDF).")
    def dokument_zdolnosci() -> dict:
        soffice = shutil.which("soffice") or shutil.which("soffice.exe")
        return wykonane("dokument_zdolnosci", {
            "pdfplumber": _skladnik("pdfplumber") is not None,
            "pypdfium2": _skladnik("pypdfium2") is not None,
            "pytesseract": _skladnik("pytesseract") is not None,
            "Pillow": _skladnik("PIL") is not None,
            "python-docx": _skladnik("docx") is not None,
            "soffice": soffice or False,
            "docx2pdf": _skladnik("docx2pdf") is not None,
        })

    @narzedzie(mcp, rodzina="dokument", tryb="odczyt",
               opis="Suma kontrolna SHA-256 pliku — zapis w postaci "
                    "niezmienionej i badanie integralności.")
    def dokument_suma_kontrolna(sciezka: str) -> dict:
        plik = _plik(sciezka)
        skrot = hashlib.sha256(plik.read_bytes()).hexdigest()
        return wykonane("dokument_suma_kontrolna",
                        {"plik": plik.name, "bajtow": plik.stat().st_size,
                         "sha256": skrot})

    @narzedzie(mcp, rodzina="dokument", tryb="odczyt",
               opis="Warstwa tekstowa dokumentu PDF (bez rozpoznawania "
                    "skanów) — pełny tekst albo wskazany zakres stron.")
    def dokument_tekst_pdf(sciezka: str, od_strony: int = 1,
                           do_strony: int = 0) -> dict:
        plik = _plik(sciezka)
        pdfplumber = _wymagaj("pdfplumber")
        with pdfplumber.open(str(plik)) as pdf:
            liczba_stron = len(pdf.pages)
            koniec = do_strony if do_strony else liczba_stron
            strony = [
                {"strona": nr, "tekst": (pdf.pages[nr - 1].extract_text() or "")}
                for nr in range(max(1, od_strony), min(koniec, liczba_stron) + 1)
            ]
        return wykonane("dokument_tekst_pdf",
                        {"plik": plik.name, "liczba_stron": liczba_stron,
                         "strony": strony})

    @narzedzie(mcp, rodzina="dokument", tryb="odczyt",
               opis="Pogłębiona analiza dokumentu PDF: strony, wielkość, "
                    "pokrycie warstwą tekstową, rozpoznany rodzaj.")
    def dokument_analiza_pdf(sciezka: str) -> dict:
        plik = _plik(sciezka)
        pdfplumber = _wymagaj("pdfplumber")
        with pdfplumber.open(str(plik)) as pdf:
            liczba_stron = len(pdf.pages)
            znaki = [len(s.extract_text() or "") for s in pdf.pages]
        strony_bez_tekstu = sum(1 for z in znaki if z < 30)
        tekst = _tekst_pdf(plik, do_strony=3)
        return wykonane("dokument_analiza_pdf", {
            "plik": plik.name, "bajtow": plik.stat().st_size,
            "liczba_stron": liczba_stron,
            "znakow_lacznie": sum(znaki),
            "strony_bez_warstwy_tekstowej": strony_bez_tekstu,
            "prawdopodobny_skan": strony_bez_tekstu > liczba_stron / 2,
            "rozpoznany_rodzaj": _rozpoznaj_rodzaj_z_tekstu(tekst),
            "sha256": hashlib.sha256(plik.read_bytes()).hexdigest()})

    @narzedzie(mcp, rodzina="dokument", tryb="odczyt",
               opis="Rozpoznanie rodzaju dokumentu (wyrok, pozew, wezwanie, "
                    "umowa…) na podstawie treści.")
    def dokument_rozpoznaj_rodzaj(sciezka: str) -> dict:
        plik = _plik(sciezka)
        if plik.suffix.lower() == ".pdf":
            tekst = _tekst_pdf(plik, do_strony=3)
        else:
            tekst = plik.read_text(encoding="utf-8", errors="replace")[:4000]
        wynik = _rozpoznaj_rodzaj_z_tekstu(tekst)
        return wykonane("dokument_rozpoznaj_rodzaj",
                        {"plik": plik.name, **wynik})

    @narzedzie(mcp, rodzina="dokument", tryb="odczyt",
               opis="Tabele z dokumentu PDF (warstwa tekstowa) — wykaz "
                    "tabel ze stron z treścią komórek.")
    def dokument_tabele_pdf(sciezka: str, od_strony: int = 1,
                            do_strony: int = 0) -> dict:
        plik = _plik(sciezka)
        pdfplumber = _wymagaj("pdfplumber")
        tabele: list[dict] = []
        with pdfplumber.open(str(plik)) as pdf:
            koniec = do_strony if do_strony else len(pdf.pages)
            for nr in range(max(1, od_strony), min(koniec, len(pdf.pages)) + 1):
                for tabela in pdf.pages[nr - 1].extract_tables() or []:
                    tabele.append({"strona": nr, "wiersze": tabela})
        return wykonane("dokument_tabele_pdf",
                        {"plik": plik.name, "liczba_tabel": len(tabele),
                         "tabele": tabele})

    @narzedzie(mcp, rodzina="dokument", tryb="odczyt",
               opis="Rozpoznanie tekstu (OCR) z obrazu (PNG, JPG, TIFF) — "
                    "język polski.")
    def dokument_rozpoznaj_obraz(sciezka: str, jezyk: str = "pol") -> dict:
        plik = _plik(sciezka)
        pytesseract = _wymagaj("pytesseract")
        PIL = _wymagaj("PIL")
        obraz = PIL.Image.open(str(plik))
        tekst = pytesseract.image_to_string(obraz, lang=jezyk)
        return wykonane("dokument_rozpoznaj_obraz",
                        {"plik": plik.name, "znakow": len(tekst),
                         "tekst": tekst})

    @narzedzie(mcp, rodzina="dokument", tryb="odczyt",
               opis="Rozpoznanie tekstu (OCR) dokumentu PDF ze skanów: "
                    "rastrowanie stron i rozpoznanie języka polskiego.")
    def dokument_rozpoznaj_pdf(sciezka: str, od_strony: int = 1,
                               do_strony: int = 0, jezyk: str = "pol") -> dict:
        plik = _plik(sciezka)
        pypdfium2 = _wymagaj("pypdfium2")
        pytesseract = _wymagaj("pytesseract")
        dokument = pypdfium2.PdfDocument(str(plik))
        try:
            koniec = do_strony if do_strony else len(dokument)
            strony = []
            for nr in range(max(1, od_strony), min(koniec, len(dokument)) + 1):
                obraz = dokument[nr - 1].render(scale=300 / 72).to_pil()
                tekst = pytesseract.image_to_string(obraz, lang=jezyk)
                strony.append({"strona": nr, "tekst": tekst})
        finally:
            dokument.close()
        return wykonane("dokument_rozpoznaj_pdf",
                        {"plik": plik.name, "strony": strony})

    @narzedzie(mcp, rodzina="dokument", tryb="zapis",
               opis="Podział pliku łączonego wpływu na osobne pliki — jedna "
                    "pozycja korespondencji = jeden plik (zakresy stron).")
    def dokument_podzial_wplywu(sciezka: str, pozycje: list[dict],
                                katalog_wynikowy: str = "") -> dict:
        plik = _plik(sciezka)
        pypdfium2 = _wymagaj("pypdfium2")
        wynikowy = Path(katalog_wynikowy) if katalog_wynikowy else plik.parent
        wynikowy.mkdir(parents=True, exist_ok=True)
        zrodlo = pypdfium2.PdfDocument(str(plik))
        wyniki: list[dict] = []
        try:
            for polozenie, pozycja in enumerate(pozycje, start=1):
                od = int(pozycja["od_strony"])
                do = int(pozycja["do_strony"])
                nazwa = pozycja.get("nazwa") or f"pozycja-{polozenie:02d}"
                if not (1 <= od <= do <= len(zrodlo)):
                    raise BladNarzedzia(
                        f"Pozycja {polozenie}: zakres stron {od}–{do} poza "
                        f"dokumentem (stron: {len(zrodlo)})")
                czesc = pypdfium2.PdfDocument.new()
                czesc.import_pages(zrodlo, list(range(od - 1, do)))
                cel = wynikowy / f"{nazwa}.pdf"
                czesc.save(str(cel))
                czesc.close()
                wyniki.append({"pozycja": polozenie, "plik": cel.name,
                               "strony": f"{od}–{do}",
                               "sha256": hashlib.sha256(
                                   cel.read_bytes()).hexdigest()})
        finally:
            zrodlo.close()
        return wykonane("dokument_podzial_wplywu",
                        {"zrodlo": plik.name, "katalog": str(wynikowy),
                         "pozycje": wyniki})

    @narzedzie(mcp, rodzina="dokument", tryb="odczyt",
               opis="Różnica między dwoma dokumentami tekstowymi albo PDF — "
                    "zestawienie zmian linia po linii.")
    def dokument_roznica(sciezka_pierwsza: str, sciezka_druga: str) -> dict:
        def tekst(plik: Path) -> list[str]:
            if plik.suffix.lower() == ".pdf":
                return _tekst_pdf(plik).splitlines()
            return plik.read_text(encoding="utf-8",
                                  errors="replace").splitlines()

        pierwszy, drugi = _plik(sciezka_pierwsza), _plik(sciezka_druga)
        roznica = list(difflib.unified_diff(
            tekst(pierwszy), tekst(drugi),
            fromfile=pierwszy.name, tofile=drugi.name, lineterm=""))
        return wykonane("dokument_roznica",
                        {"pierwszy": pierwszy.name, "drugi": drugi.name,
                         "linii_roznicy": len(roznica),
                         "zgodne": not roznica, "roznica": roznica[:400]})

    @narzedzie(mcp, rodzina="dokument", tryb="zapis",
               opis="Skład DOCX→PDF: LibreOffice (soffice) albo docx2pdf; "
                    "przy braku obu — łagodna degradacja do DOCX.")
    def dokument_docx_na_pdf(sciezka: str, katalog_wynikowy: str = "") -> dict:
        plik = _plik(sciezka)
        wynikowy = Path(katalog_wynikowy) if katalog_wynikowy else plik.parent
        wynikowy.mkdir(parents=True, exist_ok=True)
        soffice = shutil.which("soffice") or shutil.which("soffice.exe")
        if soffice:
            przebieg = subprocess.run(
                [soffice, "--headless", "--convert-to", "pdf",
                 "--outdir", str(wynikowy), str(plik)],
                capture_output=True, text=True, timeout=120)
            cel = wynikowy / (plik.stem + ".pdf")
            if przebieg.returncode == 0 and cel.exists():
                return wykonane("dokument_docx_na_pdf",
                                {"pdf": str(cel), "sklad": "soffice"})
            raise BladNarzedzia(f"soffice: {przebieg.stderr[:300]}")
        if _skladnik("docx2pdf"):
            import docx2pdf
            cel = wynikowy / (plik.stem + ".pdf")
            docx2pdf.convert(str(plik), str(cel))
            return wykonane("dokument_docx_na_pdf",
                            {"pdf": str(cel), "sklad": "docx2pdf"})
        raise BladNarzedzia("Brak składnika składu (soffice, docx2pdf) — "
                            "dokument pozostaje w DOCX")
