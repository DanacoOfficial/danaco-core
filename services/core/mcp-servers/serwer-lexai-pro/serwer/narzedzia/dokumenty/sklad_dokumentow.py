# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Skład i narzędzia wykonawcze dokumentów
=======================================

Skład DOCX → PDF (łańcuch programów wg wierności i przenośności) oraz narzędzia
własne: suma kontrolna pliku (prowenancja źródeł) i różnica tekstowa dwóch
dokumentów. Rozpoznanie dostępności zależności środowiska zbiera
`zdolnosci_srodowiska`.
"""
from __future__ import annotations

import difflib
import hashlib
import subprocess
from pathlib import Path


class BladSkladu(Exception):
    """Błąd składu/narzędzia dokumentu."""


# Znane lokalizacje LibreOffice poza PATH (na Windows soffice domyślnie nie
# trafia do PATH). Nadpisanie: env SOFFICE_CMD / LIBREOFFICE_CMD.
_SOFFICE_KANDYDACI = (
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    "/usr/bin/soffice",
    "/usr/bin/libreoffice",
    "/usr/lib/libreoffice/program/soffice",
    "/snap/bin/libreoffice",
)


def soffice_bin() -> "str | None":
    """Ścieżka do binarki LibreOffice: env SOFFICE_CMD/LIBREOFFICE_CMD > PATH >
    znane lokalizacje (Windows/macOS/Linux)."""
    import os
    import shutil
    for zmienna in ("SOFFICE_CMD", "LIBREOFFICE_CMD"):
        env = os.environ.get(zmienna, "").strip()
        if env and Path(env).exists():
            return env
    w = shutil.which("soffice") or shutil.which("libreoffice")
    if w:
        return w
    for kandydat in _SOFFICE_KANDYDACI:
        if Path(kandydat).exists():
            return kandydat
    return None


def docx_na_pdf(sciezka_docx: str, katalog_wyj: "str | None" = None) -> str:
    """Składa DOCX → PDF. Łańcuch programów wg wierności i przenośności:
    LibreOffice headless (skład 1:1, preferowany) → docx2pdf (MS Word, gdy
    obecny) → jawny błąd degradacji. Zwraca ścieżkę PDF. Wejście musi być .docx
    (obrona w głębi wobec walidacji warstwy narzędzia)."""
    docx = Path(sciezka_docx)
    if not docx.exists():
        raise BladSkladu(f"Brak pliku DOCX: {docx}")
    if docx.suffix.lower() != ".docx":
        raise BladSkladu(f"Wejście nie jest plikiem .docx: {docx.name}")
    if katalog_wyj:
        if "\x00" in str(katalog_wyj):
            raise BladSkladu("Niedozwolony katalog wyjściowy (znak NUL).")
        out = Path(katalog_wyj)
        if out.exists() and not out.is_dir():
            raise BladSkladu(f"Katalog wyjściowy nie jest katalogiem: {out}")
    else:
        out = docx.parent
    out.mkdir(parents=True, exist_ok=True)
    pdf = out / (docx.stem + ".pdf")

    soffice = soffice_bin()
    if soffice:
        import tempfile
        with tempfile.TemporaryDirectory(prefix="danaco_lo_") as profil:
            subprocess.run(
                [soffice, f"-env:UserInstallation={Path(profil).as_uri()}", "--headless",
                 "--convert-to", "pdf", "--outdir", str(out), str(docx)],
                check=True, capture_output=True, timeout=180)
        if pdf.exists():
            return str(pdf)

    try:
        from docx2pdf import convert as _docx2pdf
    except ImportError:
        _docx2pdf = None
    if _docx2pdf is not None:
        try:
            _docx2pdf(str(docx), str(pdf))
            if pdf.exists():
                return str(pdf)
        except Exception:
            pass

    raise BladSkladu(
        "Skład DOCX→PDF niedostępny w tym środowisku. Zainstaluj jeden z: LibreOffice "
        "(zalecane — skład 1:1; ustaw SOFFICE_CMD gdy poza PATH) albo MS Word + docx2pdf "
        "(Windows/macOS). Kontrola: zdolnosci_srodowiska (klucz docx_pdf).")


def suma_kontrolna(sciezka: str) -> dict:
    """SHA-256 pliku (prowenancja źródeł)."""
    p = Path(sciezka)
    if not p.exists():
        raise BladSkladu(f"Brak pliku: {p}")
    return {"sciezka": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            "bajty": p.stat().st_size}


def _tekst_dokumentu(sciezka: str) -> str:
    p = Path(sciezka)
    if p.suffix.lower() == ".docx":
        from docx import Document
        return "\n".join(par.text for par in Document(str(p)).paragraphs)
    return p.read_text(encoding="utf-8", errors="replace")


def roznica_dokumentow(sciezka_a: str, sciezka_b: str) -> dict:
    """Różnica tekstowa dwóch dokumentów/pism (.txt/.md/.docx). Dla .docx
    ekstrahuje tekst akapitów."""
    ta = _tekst_dokumentu(sciezka_a)
    tb = _tekst_dokumentu(sciezka_b)
    diff = list(difflib.unified_diff(ta.splitlines(), tb.splitlines(),
                                     fromfile=Path(sciezka_a).name,
                                     tofile=Path(sciezka_b).name, lineterm=""))
    dodane = sum(1 for l in diff if l.startswith("+") and not l.startswith("+++"))
    usuniete = sum(1 for l in diff if l.startswith("-") and not l.startswith("---"))
    return {"dodane": dodane, "usuniete": usuniete, "roznica": "\n".join(diff[:400])}


def zdolnosci_srodowiska() -> dict:
    """Dostępność zależności środowiska (pdf/rozpoznanie treści/skład) — jedno
    źródło prawdy dla łańcuchów łagodnej degradacji."""
    import importlib.util as u
    from . import rozpoznawanie_tresci as _ocr
    try:
        tess = _ocr.tesseract_bin() is not None
        raster = _ocr.raster_backends()
    except Exception:
        tess = False
        raster = {"pypdfium2": u.find_spec("pypdfium2") is not None,
                  "pdf2image": u.find_spec("pdf2image") is not None, "pdftoppm": False}
    try:
        _langs = _ocr.jezyki_tesseract()
    except Exception:
        _langs = []
    ma_pol = ("pol" in _langs) if _langs else None
    pytess = (u.find_spec("pytesseract") is not None) and tess
    libre = soffice_bin() is not None
    docx2pdf = u.find_spec("docx2pdf") is not None
    raster_ok = any(raster.values())
    return {
        "pdfplumber": u.find_spec("pdfplumber") is not None,
        "pytesseract": pytess,
        "tesseract_bin": tess,
        "tesseract_pol": ma_pol,
        "pdf2image": raster["pdf2image"],
        "pypdfium2": raster["pypdfium2"],
        "pdftoppm": raster["pdftoppm"],
        "python_docx": u.find_spec("docx") is not None,
        "libreoffice": libre,
        "docx2pdf": docx2pdf,
        "pypdf": u.find_spec("pypdf") is not None,
        "raster_pdf": raster_ok,
        "rozpoznanie_pdf": pytess and raster_ok and (ma_pol is not False),
        "docx_pdf": "libreoffice" if libre else ("docx2pdf" if docx2pdf else None),
    }
