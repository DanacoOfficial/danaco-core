# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
sklad_pdf.py — sklad dokumentu DOCX do PDF z lagodna degradacja.

Sklada zbudowany dokument DOCX do PDF, zachowujac kompletnosc wtyczki takze
poza srodowiskiem z systemowym programem skladu:
  1) LibreOffice w trybie bezokiennym — sklad 1:1, poprawna numeracja stron
     (sposob preferowany);
  2) rezerwowo docx2pdf (MS Word — np. lokalnie na Windows);
  3) gdy brak OBU programow — zapisuje uzyteczny DOCX i zwraca jego sciezke.

Nigdy nie pada na braku programu skladu ani nie zwraca sciezki do
nieistniejacego pliku. Zwraca sciezke faktycznie zapisanego dokumentu
(.pdf przy udanym skladzie, .docx przy degradacji).

Wskazanie binarki LibreOffice poza PATH: zmienne srodowiskowe SOFFICE_CMD /
LIBREOFFICE_CMD.
"""
from __future__ import annotations

import os
import shutil


def wykryj_libreoffice() -> str | None:
    """Wykrywa binarke LibreOffice: zmienne srodowiskowe, PATH, znane lokalizacje.

    DO SCALENIA: gdy dostepna jest domena narzedzi przetwarzania dokumentow,
    warto uzyc jej wspolnej detekcji binarki (jedno zrodlo prawdy ze skladem
    DOCX->PDF). Tu utrzymujemy niezalezna detekcje, aby warstwa generatorow
    dzialala samodzielnie.
    """
    z_env = os.environ.get("SOFFICE_CMD") or os.environ.get("LIBREOFFICE_CMD")
    if z_env and (os.path.isfile(z_env) or shutil.which(z_env)):
        return z_env
    znaleziony = shutil.which("soffice") or shutil.which("libreoffice")
    if znaleziony:
        return znaleziony
    # Znane lokalizacje instalacji na Windows (poza PATH).
    for kandydat in (
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ):
        if os.path.isfile(kandydat):
            return kandydat
    return None


def zloz_do_pdf(dokument, sciezka_pdf: str) -> str:
    """Sklada dokument DOCX do PDF; przy braku programu zwraca sciezke DOCX."""
    import subprocess
    import tempfile

    baza = os.path.splitext(sciezka_pdf)[0]
    sciezka_pdf = baza + ".pdf"
    sciezka_docx = baza + ".docx"
    katalog = os.path.dirname(os.path.abspath(sciezka_pdf)) or "."
    os.makedirs(katalog, exist_ok=True)

    # Wylacznik skladu PDF. DANACO_PDF_ENGINE ustawione na off/none/docx/brak/0
    # pomija LibreOffice i Worda i zwraca DOCX (lagodna degradacja natychmiast,
    # bez oczekiwania na limit czasu programu). Uzyteczne w srodowiskach bez programu
    # PDF oraz w testach (deterministycznie, szybko).
    if os.environ.get("DANACO_PDF_ENGINE", "").strip().lower() in {
            "off", "none", "docx", "brak", "0", "wylaczony"}:
        dokument.save(sciezka_docx)
        return sciezka_docx

    # 1) LibreOffice w trybie bezokiennym (sklad 1:1 — preferowany).
    binarka = wykryj_libreoffice()
    if binarka:
        tmp = tempfile.mkdtemp()
        try:
            tmp_docx = os.path.join(tmp, "dokument.docx")
            dokument.save(tmp_docx)
            srodowisko = os.environ.copy()
            srodowisko["SAL_USE_VCLPLUGIN"] = "svp"
            srodowisko["HOME"] = tmp
            subprocess.run(
                [binarka, "--headless", "--convert-to", "pdf", "--outdir",
                 tmp, tmp_docx,
                 f"-env:UserInstallation=file://{os.path.join(tmp, 'profile')}"],
                env=srodowisko, check=True, capture_output=True, timeout=180)
            wytworzony = os.path.join(tmp, "dokument.pdf")
            if os.path.exists(wytworzony):
                shutil.move(wytworzony, sciezka_pdf)
                return sciezka_pdf
        except (subprocess.SubprocessError, OSError):
            pass
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    # 2) rezerwowo docx2pdf (MS Word) — WYŁĄCZNIE na wyraźne żądanie
    #    (DANACO_MCP_PDF przez DANACO_PDF_ENGINE=word/docx2pdf/msword). docx2pdf
    #    steruje MS Word przez COM i OTWIERA jego okna; domyślnie NIE jest używany,
    #    aby generatory nigdy nie uruchamiały Worda na maszynie użytkownika bez
    #    jednoznacznej zgody. Skład produkcyjny odbywa się przez LibreOffice
    #    (bezokienny, krok 1) na serwerze; lokalnie bez LibreOffice generatory
    #    degradują do DOCX (krok 3).
    dokument.save(sciezka_docx)
    if os.environ.get("DANACO_PDF_ENGINE", "").strip().lower() in {
            "word", "docx2pdf", "msword"}:
        try:
            from docx2pdf import convert as _docx2pdf
            _docx2pdf(sciezka_docx, sciezka_pdf)
            if os.path.exists(sciezka_pdf) and os.path.getsize(sciezka_pdf) > 0:
                try:
                    os.remove(sciezka_docx)
                except OSError:
                    pass
                return sciezka_pdf
        except Exception:  # noqa: BLE001 — rezerwowy program opcjonalny
            pass

    # 3) lagodna degradacja — uzyteczny DOCX (bez skladu PDF, uklad nie 1:1).
    return sciezka_docx
