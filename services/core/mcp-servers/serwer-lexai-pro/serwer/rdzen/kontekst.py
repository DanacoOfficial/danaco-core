# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
KontekstSerwera — cały stan procesu serwera Danaco Core LexAI Pro
=================================================================

Rodziny narzędzi (serwer/narzedzia/*) są bezstanowe: nawigator kolekcji źródeł
prawa, bufory śladu prowenancji per sprawa, blokady per sprawa i rejestr
narzędzi mieszkają wyłącznie tu. Sprawa jest jednostką izolacji — każdy stan
tymczasowy jest kluczowany katalogiem sprawy.

Kontekst udostępnia też trzy pytania środowiskowe wymagane przez rdzeń:
dostępność zależności środowiska (`dostepnosc_srodowiska`), tryb transportu
(`tryb_transportu`) oraz — przez odpowiedź — dostęp zapisu bieżącego żądania.
"""
from __future__ import annotations

import os
import threading
from pathlib import Path

from ..wspolne.log import pobierz_log
from .rejestr import RejestrNarzedzi

_log = pobierz_log(__name__)

# Korzeń repozytorium (…/serwer/rdzen/kontekst.py → parents[2] = korzeń wtyczki).
_KATALOG_GLOWNY = Path(__file__).resolve().parents[2]

OSTRZEZENIE_SLAD_NIEZAPISANY = "SLAD_NIEZAPISANY"


def _lex_db_domyslna() -> Path:
    """Domyślna ścieżka bazy kolekcji źródeł prawa.

    Baza DANACO LEX ma rozmiar rzędu dziesiątek GB i jest zasobem SERWEROWYM —
    nie jest pakowana ani instalowana z wtyczką. Ścieżkę wskazuje zmienna
    środowiskowa DANACO_LEX_DB (wolumen na serwerze, np. /danaco-server/danaco-projects/danaco-core/environments/production/databases/lex/lex.db).
    Gdy zmiennej nie ustawiono, zwracana jest ścieżka lokalna wyłącznie do
    diagnostyki — przy braku pliku wyszukiwanie LEX realizuje serwer, do którego
    łączy się klient."""
    env = os.environ.get("DANACO_LEX_DB", "").strip()
    if env:
        return Path(env).expanduser()
    return _KATALOG_GLOWNY / "serwer" / "narzedzia" / "lex" / "lex.db"


def zapewnij_lex_db(db: "Path | None" = None) -> bool:
    """Sprawdza dostępność bazy kolekcji źródeł prawa przy starcie serwera.

    Baza jest zasobem SERWEROWYM wskazywanym przez DANACO_LEX_DB (rozmiar rzędu
    dziesiątek GB — nie jest pakowana z wtyczką ani rozpakowywana lokalnie).
    Zwraca, czy baza jest dostępna: True = plik istnieje i nie jest pusty; False =
    tryb łagodnej degradacji (narzędzia lex_* niedostępne, a wyszukiwanie LEX
    należy skierować do serwera posiadającego bazę). Weryfikacja integralności
    (SHA-256 / quick_check, funkcja zweryfikuj_lex_db) jest osobną czynnością
    serwisową — nie uruchamia się przy każdym starcie, bo dla bazy tej wielkości
    byłaby kosztowna."""
    db = Path(db) if db else _lex_db_domyslna()
    return db.exists() and db.stat().st_size > 0


def zweryfikuj_lex_db(db: Path) -> str:
    """Weryfikacja świeżo rozpakowanej bazy: SHA-256 względem MANIFEST.json (gdy
    wpis istnieje) + PRAGMA quick_check. Zwraca opis problemu albo '' (OK)."""
    import hashlib
    import json
    import sqlite3
    try:
        manifest = db.parent / "MANIFEST.json"
        if manifest.exists():
            wpis = json.loads(manifest.read_text(encoding="utf-8")) \
                .get("pliki", {}).get(db.name, {})
            oczekiwany = wpis.get("sha256", "")
            if oczekiwany:
                h = hashlib.sha256()
                with open(db, "rb") as f:
                    for blok in iter(lambda: f.read(1 << 22), b""):
                        h.update(blok)
                if h.hexdigest() != oczekiwany:
                    return (f"SHA-256 niezgodny z MANIFEST.json "
                            f"({h.hexdigest()[:12]}... != {oczekiwany[:12]}...)")
        con = sqlite3.connect(str(db))
        try:
            wynik = con.execute("PRAGMA quick_check").fetchone()[0]
        finally:
            con.close()
        if wynik != "ok":
            return f"PRAGMA quick_check: {wynik}"
    except Exception as e:  # noqa: BLE001 — każdy problem weryfikacji = baza niezdatna
        return f"{type(e).__name__}: {e}"
    return ""


class KontekstSerwera:
    """Stan jednego procesu serwera. Sprawa jest jednostką izolacji: każdy stan
    tymczasowy (ślad prowenancji, blokady) jest kluczowany katalogiem sprawy."""

    def __init__(self, lex_db: "Path | str | None" = None):
        self.lex_db = Path(lex_db) if lex_db else _lex_db_domyslna()
        # nawigator kolekcji źródeł prawa: jeden na proces (baza read-only),
        # inicjalizacja pod blokadą (double-checked locking)
        self._nav = None
        self._nav_lock = threading.Lock()
        # ślad prowenancji per sprawa: katalog sprawy (resolved) → bufor śladu
        self._slady: dict = {}
        self._slady_lock = threading.Lock()
        # blokady per katalog sprawy — sekwencje odczyt-modyfikacja-zapis indeksu
        # wewnątrz procesu (ochrona międzyprocesowa: blokada plikowa w rodzinie akt)
        self._blokady_spraw: dict = {}
        self._blokady_lock = threading.Lock()
        # rejestr kontraktów narzędzi — odtwarzany przy każdej budowie serwera
        self.rejestr_narzedzi = RejestrNarzedzi()

    # ── tryb pracy ───────────────────────────────────────────────────────────
    @staticmethod
    def tryb_transportu() -> str:
        """Tryb transportu z konfiguracji środowiskowej: 'stdio' (domyślny,
        lokalny/offline) albo 'http' (streamable HTTP z tokenem Bearer, VPS)."""
        return os.environ.get("DANACO_MCP_TRANSPORT", "").strip().lower() or "stdio"

    # ── nawigator kolekcji źródeł prawa ──────────────────────────────────────
    def nav(self):
        if self._nav is None:
            with self._nav_lock:
                if self._nav is None:
                    # Backend API LEX v2 (PostgreSQL `lex` na danaco-server): gdy ustawiono
                    # DANACO_LEX_API_URL, nawigator pyta API zamiast otwierać plik lex.db.
                    if os.environ.get("DANACO_LEX_API_URL", "").strip():
                        from serwer.narzedzia.lex.nawigator_api import NawigatorApi
                        self._nav = NawigatorApi()
                        return self._nav
                    # Strażnik: sqlite3.connect TWORZY plik, gdy go nie ma — pierwsze
                    # wywołanie lex_* przy brakującej bazie zostawiałoby pusty lex.db,
                    # który fałszowałby diagnostykę dostępności bazy.
                    if not self.lex_db.exists() or self.lex_db.stat().st_size == 0:
                        from .odpowiedz import DanacoBlad
                        raise DanacoBlad(
                            "LEX_DB_NIEDOSTEPNA",
                            "Baza kolekcji źródeł prawa (lex.db) niedostępna. Baza jest "
                            "zasobem serwerowym (dziesiątki GB) — ustaw DANACO_LEX_DB na "
                            "ścieżkę bazy na serwerze albo połącz się z serwerem, który ją "
                            "posiada. Narzędzia lex_* działają w trybie łagodnej degradacji.",
                            {"sciezka": str(self.lex_db)})
                    from serwer.narzedzia.lex.nawigator import NawigatorLex
                    self._nav = NawigatorLex(str(self.lex_db))
        return self._nav

    @staticmethod
    def _klucz_sprawy(katalog_sprawy: str, id_sprawy: "str | None" = None) -> str:
        """Klucz izolacji sprawy. Gdy znane jest stałe `id_sprawy`, kluczujemy po
        NIM (zmiana nazwy folderu nie rozłącza blokad ani śladu prowenancji). Gdy
        id nieznane — klucz to zresolvowana ścieżka katalogu (zachowanie jak dotąd,
        pełna wsteczna zgodność)."""
        if id_sprawy:
            return f"id:{id_sprawy}"
        return str(Path(katalog_sprawy).resolve())

    # ── blokady per sprawa ───────────────────────────────────────────────────
    def blokada_sprawy(self, katalog_sprawy: str, id_sprawy: "str | None" = None) -> threading.Lock:
        """Blokada wewnątrzprocesowa sprawy (jedna na sprawę). Kluczowana po
        `id_sprawy`, gdy znane; inaczej po katalogu sprawy."""
        klucz = self._klucz_sprawy(katalog_sprawy, id_sprawy)
        with self._blokady_lock:
            blokada = self._blokady_spraw.get(klucz)
            if blokada is None:
                blokada = threading.Lock()
                self._blokady_spraw[klucz] = blokada
            return blokada

    # ── ślad prowenancji per sprawa ──────────────────────────────────────────
    def slad_sprawy(self, katalog_sprawy: str, id_sprawy: "str | None" = None):
        """Bufor śladu prowenancji dla sprawy (tworzony przy pierwszym wywołaniu
        lex_*). Kluczowany po `id_sprawy`, gdy znane; inaczej po katalogu sprawy."""
        from serwer.narzedzia.lex.nawigator import SladZapytan
        klucz = self._klucz_sprawy(katalog_sprawy, id_sprawy)
        with self._slady_lock:
            t = self._slady.get(klucz)
            if t is None:
                t = SladZapytan(klucz)
                self._slady[klucz] = t
            return t

    def wepnij_slad(self, katalog_sprawy, sygnatura, slad, id_sprawy: "str | None" = None) -> bool:
        """Utrwala do rejestru sprawy WYŁĄCZNIE NOWE wpisy śladu (od pozycji
        `zapisano_do`), oznakowane sygnaturą sprawy. Blokada kluczowana po
        `id_sprawy`, gdy znane (odporność na zmianę nazwy folderu)."""
        if not (katalog_sprawy and sygnatura):
            return False
        try:
            wpisy = slad.nowe()
            if not wpisy:
                return True            # nic do zapisania = brak utraty prowenancji
            for w in wpisy:
                w["sygnatura_sprawy"] = sygnatura
            from serwer.narzedzia.akta.rejestr_sprawy import Akta
            with self.blokada_sprawy(katalog_sprawy, id_sprawy):
                r = Akta(katalog_sprawy, sygnatura)
                if r.istnieje():
                    r.dopisz_prowenancje_lex(wpisy)
                    slad.oznacz_zapisane()
                    return True
            return False               # sprawa niezainicjowana — ślad niezapisany
        except Exception as e:  # noqa: BLE001
            _log.warning("Utrwalenie śladu prowenancji nieudane: %s", e)
            return False

    def lex_ze_sladem(self, katalog_sprawy: str, sygnatura: str, wywolanie,
                      id_sprawy: "str | None" = None):
        """Woła metodę nawigatora ze śladem WŁAŚCIWEJ sprawy podpiętym na czas
        wywołania i wpina nowe wpisy do rejestru tej sprawy.

        Bez katalog_sprawy+sygnatura dane wracają normalnie, ale ślad jest ulotny
        (niezapisany do żadnej sprawy) — zwrotka niesie jawne ostrzeżenie
        SLAD_NIEZAPISANY zamiast cichej utraty prowenancji (wejście kontroli
        Pochodzenia źródeł prawa / Wierności przywołań)."""
        from serwer.narzedzia.lex.nawigator import SladZapytan
        nav = self.nav()
        if katalog_sprawy and sygnatura:
            slad = self.slad_sprawy(katalog_sprawy, id_sprawy)
            with nav.slad(slad):
                wynik = wywolanie(nav)
            if self.wepnij_slad(katalog_sprawy, sygnatura, slad, id_sprawy):
                return wynik
            ostrz = ("SLAD_PROWENANCJI_NIEZAPISANY — prowenancja niezapisana do sprawy "
                     "(cytaty bez pokrycia w rejestrze sprawy)")
            if isinstance(wynik, dict):
                return {**wynik, "_ostrzezenie": ostrz}
            if isinstance(wynik, list):
                return [*wynik, {"_ostrzezenie": ostrz}]
            return wynik
        with nav.slad(SladZapytan()):
            wynik = wywolanie(nav)
        if isinstance(wynik, dict):
            return {**wynik, "_ostrzezenie": OSTRZEZENIE_SLAD_NIEZAPISANY}
        if isinstance(wynik, list):
            return [*wynik, {"_ostrzezenie": OSTRZEZENIE_SLAD_NIEZAPISANY}]
        return wynik

    # ── dostępność zależności środowiska ─────────────────────────────────────
    def dostepnosc_srodowiska(self) -> dict:
        """Dostępność zależności środowiska (docx / pdf / ocr / libreoffice / lex.db).

        Wykrywanie binariów (tesseract, LibreOffice) i backendów rasteryzacji ma
        jedno źródło prawdy w rodzinie narzędzi dokumentów; serwer nie duplikuje
        logiki PATH/znanych lokalizacji, korzysta z niej przez łagodny fallback."""
        import importlib.util
        import shutil

        def _ma(mod: str) -> bool:
            return importlib.util.find_spec(mod) is not None

        # Jedno źródło prawdy o binariach/backendach — rodzina narzędzi dokumentów
        # (rozpoznawanie treści + skład). OCR wymaga MODUŁU pytesseract ORAZ BINARKI
        # tesseract; backendy rasteryzacji PDF→obraz wg łańcucha degradacji; obecność
        # modelu języka polskiego (tesseract_pol) ustala lista modeli Tesseract.
        try:
            from serwer.narzedzia.dokumenty import (
                rozpoznawanie_tresci as _rozp,
                sklad_dokumentow as _sklad,
            )
            tess_bin = bool(_rozp.tesseract_bin())
            raster = _rozp.raster_backends()
            _langs = _rozp.jezyki_tesseract()
            libre = _sklad.soffice_bin() is not None
        except ImportError:
            # Realny brak modułów rodziny dokumentów — łagodna degradacja przez PATH.
            tess_bin = bool(shutil.which("tesseract"))
            raster = {"pypdfium2": _ma("pypdfium2"),
                      "pdf2image": _ma("pdf2image"),
                      "pdftoppm": bool(shutil.which("pdftoppm"))}
            _langs = []
            libre = bool(shutil.which("soffice") or shutil.which("libreoffice"))
        ma_pol = ("pol" in _langs) if _langs else None  # brak listy → None (nie degraduj)

        pytess = _ma("pytesseract") and tess_bin
        docx2pdf = _ma("docx2pdf")
        raster_ok = any(raster.values())

        return {
            "python_docx": _ma("docx"),
            "numpy": _ma("numpy"),
            "pdfplumber": _ma("pdfplumber"),
            "pytesseract": pytess,
            "tesseract_bin": tess_bin,
            "tesseract_pol": ma_pol,
            "pdf2image": raster["pdf2image"],
            "pypdfium2": raster["pypdfium2"],
            "pdftoppm": raster["pdftoppm"],
            "pillow": _ma("PIL"),
            "libreoffice": libre,
            "docx2pdf": docx2pdf,
            "mcp_sdk": _ma("mcp"),
            "lex_db": bool(os.environ.get("DANACO_LEX_API_URL", "").strip())
                      or bool(os.environ.get("DANACO_LEX_ZDALNY", "").strip())
                      or (self.lex_db.exists() and self.lex_db.stat().st_size > 0),
            "lex_api": bool(os.environ.get("DANACO_LEX_API_URL", "").strip()),
            "lex_zdalny": bool(os.environ.get("DANACO_LEX_ZDALNY", "").strip()),
            # zdolności efektywne (łańcuchy degradacji):
            "raster_pdf": raster_ok,
            "ocr_pdf": pytess and raster_ok and (ma_pol is not False),
            "docx_pdf": "libreoffice" if libre else ("docx2pdf" if docx2pdf else None),
        }
