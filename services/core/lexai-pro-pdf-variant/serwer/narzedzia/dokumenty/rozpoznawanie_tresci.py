# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Rozpoznawanie treści dokumentów skanowanych (OCR obrazów i skanów PDF)
======================================================================

Rozpoznawanie treści skanowanych akt modelem polskim (Tesseract + model `pol`):
- pojedyncze obrazy (JPG/PNG/TIFF),
- skanowane PDF (per strona).

Preprocessing (skala szarości, wyostrzenie, kontrast) poprawia rozpoznanie
typowych skanów polskich akt. Rasteryzacja PDF→obraz działa przez jeden z
backendów (łańcuch łagodnej degradacji): pypdfium2 → pdf2image → pdftoppm.
Wymagania sprzętowo-programowe zgłasza `dokument_zdolnosci` (capabilities).
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional


class BladRozpoznania(ValueError):
    """Błąd rozpoznawania treści (OCR)."""


# Znane lokalizacje binarki Tesseract poza PATH (typowa instalacja Windows).
_TESSERACT_KANDYDACI = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
)


def tesseract_bin() -> Optional[str]:
    """Ścieżka do binarki tesseract: env TESSERACT_CMD > PATH > znane lokalizacje."""
    import os
    import shutil
    env = os.environ.get("TESSERACT_CMD", "").strip()
    if env and Path(env).exists():
        return env
    w = shutil.which("tesseract")
    if w:
        return w
    for kandydat in _TESSERACT_KANDYDACI:
        if Path(kandydat).exists():
            return kandydat
    return None


def jezyki_tesseract() -> list:
    """Zainstalowane modele językowe Tesseract ([] gdy nie da się ustalić)."""
    bin_ = tesseract_bin()
    if not bin_:
        return []
    import subprocess
    try:
        out = subprocess.run([bin_, "--list-langs"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return []
    linie = (out.stdout or "").splitlines()
    return [l.strip() for l in linie[1:] if l.strip()]


def _wczytaj_pytesseract():
    try:
        import pytesseract
        from PIL import Image
    except ImportError as e:
        raise BladRozpoznania(
            f"Wymagane biblioteki: pytesseract + Pillow (oraz model tesseract-ocr-pol). Błąd: {e}")
    bin_ = tesseract_bin()
    if bin_:
        pytesseract.pytesseract.tesseract_cmd = bin_
    return pytesseract, Image


def _preprocessuj(obraz):
    """Skala szarości + wyostrzenie + kontrast — poprawa rozpoznania skanu."""
    from PIL import ImageEnhance, ImageFilter
    if obraz.mode != "L":
        obraz = obraz.convert("L")
    obraz = obraz.filter(ImageFilter.SHARPEN)
    return ImageEnhance.Contrast(obraz).enhance(1.5)


# Limity obronne na niezaufanych plikach: rozdzielczość i liczba stron.
_DPI_MIN, _DPI_MAKS = 72, 600
_MAKS_PIKSELI = 64_000_000
_MAKS_STRON_OCR = 2000


def _normalizuj_dpi(dpi) -> int:
    try:
        dpi = int(dpi)
    except (TypeError, ValueError):
        dpi = 300
    return max(_DPI_MIN, min(dpi, _DPI_MAKS))


def _waliduj_jezyk(jezyk: str) -> str:
    """Dozwolone wyłącznie kody Tesseract 'pol' / 'pol+eng' — blokuje przemyt
    opcji/ścieżek do argumentów programu."""
    import re
    j = (jezyk or "").strip()
    if not re.fullmatch(r"[a-z]{3}(\+[a-z]{3})*", j):
        raise BladRozpoznania(
            f"Niedozwolony kod języka: {jezyk!r}. Format: 'pol' albo 'pol+eng'.")
    return j


def _sprawdz_rozmiar_obrazu(obraz) -> None:
    w, h = getattr(obraz, "size", (0, 0))
    if w * h > _MAKS_PIKSELI:
        raise BladRozpoznania(
            f"Obraz {w}×{h} px przekracza limit {_MAKS_PIKSELI:,} px (ochrona pamięci).")


def raster_backends() -> dict:
    """Dostępne backendy rasteryzacji PDF→obraz (łańcuch łagodnej degradacji)."""
    import importlib.util
    import shutil
    return {
        "pypdfium2": importlib.util.find_spec("pypdfium2") is not None,
        "pdf2image": importlib.util.find_spec("pdf2image") is not None,
        "pdftoppm": shutil.which("pdftoppm") is not None,
    }


def _rasteryzuj_pdf(sciezka: Path, dpi: int, od_strony: int, do_strony: Optional[int]):
    """PDF → (lista obrazów, backend). Łańcuch przenośności: pypdfium2 (bez
    binariów) → pdf2image (poppler) → pdftoppm (CLI). Brak wszystkich → błąd
    z instrukcją instalacji (nigdy pusty wynik udający sukces)."""
    try:
        import pypdfium2 as pdfium
    except ImportError:
        pdfium = None
    if pdfium is not None:
        doc = pdfium.PdfDocument(str(sciezka))
        try:
            n = len(doc)
            pierwsza = max(1, int(od_strony))
            ostatnia = n if do_strony is None else min(int(do_strony), n)
            ostatnia = min(ostatnia, pierwsza - 1 + _MAKS_STRON_OCR)
            skala = dpi / 72.0
            obrazy = [doc[i].render(scale=skala).to_pil() for i in range(pierwsza - 1, ostatnia)]
            return obrazy, "pypdfium2"
        finally:
            doc.close()
    try:
        from pdf2image import convert_from_path
        return (convert_from_path(str(sciezka), dpi=dpi, first_page=od_strony, last_page=do_strony),
                "pdf2image")
    except ImportError:
        pass
    except Exception:
        pass
    import shutil
    if shutil.which("pdftoppm"):
        import subprocess
        import tempfile
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            cmd = ["pdftoppm", "-r", str(dpi), "-png", "-f", str(od_strony)]
            if do_strony:
                cmd += ["-l", str(do_strony)]
            cmd += [str(sciezka), f"{tmp}/strona"]
            try:
                subprocess.run(cmd, check=True, capture_output=True, timeout=600)
                pliki = sorted(Path(tmp).glob("strona-*.png"))
                return [Image.open(p).copy() for p in pliki], "pdftoppm"
            except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
                pass
    raise BladRozpoznania(
        "Brak backendu rasteryzacji PDF→obraz. Zainstaluj jeden z: pypdfium2 (zalecane), "
        "pdf2image + poppler, albo poppler-utils (pdftoppm w PATH).")


def rozpoznaj_obraz(sciezka, jezyk: str = "pol", preprocessuj: bool = True,
                    ocen_ufnosc: bool = False) -> dict:
    """Rozpoznanie treści jednego obrazu. Zwraca {tekst, dlugosc, jezyk, sciezka, ufnosc?}."""
    jezyk = _waliduj_jezyk(jezyk)
    pytesseract, Image = _wczytaj_pytesseract()
    sciezka = Path(sciezka)
    if not sciezka.exists():
        raise BladRozpoznania(f"Plik nie istnieje: {sciezka}")
    try:
        obraz = Image.open(sciezka)
        obraz.load()
    except Image.DecompressionBombError as e:
        raise BladRozpoznania(f"Obraz odrzucony — możliwa bomba dekompresji: {e}")
    _sprawdz_rozmiar_obrazu(obraz)
    if preprocessuj:
        obraz = _preprocessuj(obraz)
    tekst = pytesseract.image_to_string(obraz, lang=jezyk)
    wynik = {"sciezka": str(sciezka), "jezyk": jezyk, "tekst": tekst,
             "dlugosc": len(tekst.strip()), "preprocessing": preprocessuj}
    if ocen_ufnosc:
        try:
            dane = pytesseract.image_to_data(obraz, lang=jezyk, output_type=pytesseract.Output.DICT)
            ufnosci = [c for c in dane.get("conf", []) if isinstance(c, (int, float)) and c >= 0]
            if ufnosci:
                wynik["ufnosc"] = round(sum(ufnosci) / len(ufnosci), 1)
                wynik["liczba_slow"] = len(ufnosci)
        except Exception:
            pass
    return wynik


def rozpoznaj_pdf(sciezka, jezyk: str = "pol", dpi: int = 300,
                  od_strony: int = 1, do_strony: Optional[int] = None) -> dict:
    """Rozpoznanie treści skanowanego PDF (per strona): rasteryzacja →
    preprocessing → rozpoznanie każdej strony. Zwraca {liczba_stron, strony:
    [{numer, tekst, dlugosc}], lacznie_znakow, backend_raster}."""
    jezyk = _waliduj_jezyk(jezyk)
    sciezka = Path(sciezka)
    if not sciezka.exists():
        raise BladRozpoznania(f"PDF nie istnieje: {sciezka}")
    dpi = _normalizuj_dpi(dpi)
    obrazy, backend = _rasteryzuj_pdf(sciezka, dpi, od_strony, do_strony)
    if len(obrazy) > _MAKS_STRON_OCR:
        raise BladRozpoznania(
            f"PDF ma {len(obrazy)} stron do rozpoznania — przekracza limit {_MAKS_STRON_OCR}.")
    pytesseract, _ = _wczytaj_pytesseract()
    strony, lacznie = [], 0
    for i, obraz in enumerate(obrazy):
        numer = od_strony + i
        _sprawdz_rozmiar_obrazu(obraz)
        tekst = pytesseract.image_to_string(_preprocessuj(obraz), lang=jezyk)
        strony.append({"numer": numer, "tekst": tekst, "dlugosc": len(tekst.strip())})
        lacznie += len(tekst.strip())
    return {"sciezka": str(sciezka), "jezyk": jezyk, "dpi": dpi, "backend_raster": backend,
            "liczba_stron": len(strony), "strony": strony, "lacznie_znakow": lacznie,
            "srednio_znakow_na_stronie": round(lacznie / len(strony)) if strony else 0}
