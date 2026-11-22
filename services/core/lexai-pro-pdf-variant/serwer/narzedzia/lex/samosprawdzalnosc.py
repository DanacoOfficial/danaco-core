# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
DANACO LEX — samosprawdzalność i dostawa kolekcji
=================================================

Kolekcja prawna dostarczana jest gotowa i statyczna; ten moduł pilnuje jej
integralności oraz obsługuje dostawę:

  • zapewnij_baze     — dostawa bazy: gdy `lex.db` nie ma, a obok leży `lex.db.xz`
                        (LZMA), rozpakowuje ją jednorazowo przy pierwszym starcie
                        (zapis atomowy) i weryfikuje. Kolejne starty: baza już jest.
  • zweryfikuj_baze   — SHA-256 świeżo rozpakowanej bazy względem MANIFEST.json
                        (gdy wpis istnieje) + PRAGMA quick_check.
  • weryfikuj_integralnosc — porównuje sumy SHA-256 i rozmiary plików pakietu z manifestem.
  • aktualizuj_manifest    — przelicza i zapisuje MANIFEST.json.
  • stan              — liczby rekordów bazy (sanity, liczone wprost z SQLite).

Baza prawna o niepotwierdzonej integralności jest gorsza niż brak bazy —
weryfikacja jest twarda (niezgodność SHA-256 → baza odrzucona).

Tryby CLI:
    python samosprawdzalnosc.py --db PLIK               # weryfikacja integralności
    python samosprawdzalnosc.py --db PLIK --stan        # liczby rekordów bazy
    python samosprawdzalnosc.py --db PLIK --aktualizuj  # przelicza i zapisuje MANIFEST.json
    python samosprawdzalnosc.py --db PLIK --dostarcz    # rozpakuj lex.db.xz jeśli trzeba

Kod wyjścia: 0 = integralność OK / brak driftu; 1 = drift lub brak pliku.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import sqlite3
import sys
from datetime import date
from pathlib import Path

_log = logging.getLogger(__name__)

# Wymuszenie UTF-8 na wyjściu — raport zawiera znaki spoza cp1250 (→, §, znaki PL).
for _strumien in (sys.stdout, sys.stderr):
    try:
        _strumien.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass

# Pliki nieśledzone: manifest oraz SAM WERYFIKATOR (pułapka samo-odniesienia —
# każda edycja unieważniałaby jego własny wpis). lex.db.xz — skompresowany
# DUPLIKAT bazy (wariant paczki .plugin, generowany); integralność gwarantuje hash
# lex.db PO rozpakowaniu, więc archiwum nie wchodzi do manifestu.
_POMIN = {"MANIFEST.json", "samosprawdzalnosc.py", "lex.db.xz"}
_POMIN_WZORCE = ("__pycache__", ".pyc", ".tmp")

# Tabele bazy istotne dla sanity (nazwa → opis krótki).
_TABELE_STANU = [
    ("akty", "akty (kodeksy i ustawy)"),
    ("artykuly", "jednostki redakcyjne (art./§)"),
    ("orzeczenia", "orzeczenia"),
    ("orzeczenie_przepisy", "powiazania orzeczenie→przepis"),
    ("komentarze", "komentarze doktrynalne"),
    ("linie", "linie orzecznicze"),
    ("semantyka_wektory", "wektory znaczeniowe"),
]


# ── dostawa bazy (rozpakowanie lex.db.xz przy pierwszym starcie) ──────────────
def zapewnij_baze(db_path: str | Path) -> bool:
    """Gwarantuje obecność bazy LEX przy starcie serwera.

    Wariant dystrybucji jako paczka `.plugin`: baza dostarczana jest SKOMPRESOWANA
    (`lex.db.xz`, LZMA — limity rozmiaru paczek). Gdy `lex.db` nie istnieje, a obok
    leży `lex.db.xz`, rozpakowujemy ją automatycznie (jednorazowo; zapis atomowy
    tmp → os.replace) i weryfikujemy. Kolejne starty: baza już jest — no-op.
    Zwraca, czy baza jest dostępna (False = tryb łagodnej degradacji)."""
    db = Path(db_path)
    if db.exists():
        if db.stat().st_size > 0:
            return True
        # pusty plik-zalążek (artefakt sqlite3.connect przy braku bazy) — nie jest bazą
        db.unlink()
    archiwum = Path(str(db) + ".xz")
    if not archiwum.exists():
        return False
    import lzma
    import shutil
    import tempfile
    try:
        fd, tmp = tempfile.mkstemp(dir=str(db.parent), suffix=".tmp")
        try:
            with lzma.open(archiwum, "rb") as zrodlo, os.fdopen(fd, "wb") as cel:
                shutil.copyfileobj(zrodlo, cel, length=1 << 22)
            os.replace(tmp, db)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        problem = zweryfikuj_baze(db)
        if problem:
            # baza prawna o niepotwierdzonej integralności jest gorsza niż brak bazy
            db.unlink(missing_ok=True)
            _log.error("lex.db rozpakowana, ale weryfikacja integralnosci nieudana: %s "
                       "(plik usuniety)", problem)
            return False
        _log.warning("lex.db rozpakowana z %s (%.0f MB) — SHA-256 i quick_check OK",
                     archiwum.name, db.stat().st_size / 1e6)
        return True
    except Exception as e:  # noqa: BLE001
        _log.warning("rozpakowanie lex.db z %s nieudane: %s", archiwum.name, e)
        return False


def zweryfikuj_baze(db_path: str | Path) -> str:
    """Weryfikacja bazy: SHA-256 względem MANIFEST.json (gdy wpis istnieje) +
    PRAGMA quick_check. Zwraca opis problemu albo '' (OK)."""
    db = Path(db_path)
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


# ── integralność pakietu (SHA-256 vs manifest) ───────────────────────────────
def _sledzone(katalog: Path) -> list[Path]:
    """Wszystkie pliki pakietu poza manifestem i artefaktami roboczymi."""
    out = []
    for p in sorted(katalog.iterdir()):
        if not p.is_file():
            continue
        if p.name in _POMIN or any(w in p.name for w in _POMIN_WZORCE):
            continue
        out.append(p)
    return out


def _klasa(nazwa: str) -> str:
    """Klasa pliku pakietu: 'kod' (.py) · 'dane' (lex.db) · 'doki' (.md) · 'inne'."""
    if nazwa.endswith(".py"):
        return "kod"
    if nazwa == "lex.db":
        return "dane"
    if nazwa.endswith(".md"):
        return "doki"
    return "inne"


def _w_zakresie(nazwa: str, zakres: str) -> bool:
    """
    Zakres weryfikacji integralności:
      • kod_dane — pliki niezmienne produktu (kod + lex.db + inne); POMIJA dokumentację.
      • doki     — wyłącznie dokumentacja (.md) — raport pomocniczy.
      • wszystko — pełny pakiet (zakres wydaniowy/dystrybucyjny).
    """
    if zakres == "wszystko":
        return True
    if zakres == "doki":
        return _klasa(nazwa) == "doki"
    return _klasa(nazwa) != "doki"   # kod_dane


def _suma(p: Path) -> tuple[str, int]:
    b = p.read_bytes()
    return hashlib.sha256(b).hexdigest(), len(b)


def _wczytaj_manifest(katalog: Path) -> dict:
    manifest = katalog / "MANIFEST.json"
    if not manifest.exists():
        return {}
    return json.loads(manifest.read_text(encoding="utf-8"))


def weryfikuj_integralnosc(katalog: str | Path, zakres: str = "wszystko") -> dict:
    """Porównuje SHA-256 i rozmiary plików pakietu z MANIFEST.json.
    Zwraca {ok, zakres, potwierdzone, drift:[...]}."""
    katalog = Path(katalog)
    man = _wczytaj_manifest(katalog).get("pliki", {})
    if not man:
        return {"ok": False, "zakres": zakres, "potwierdzone": 0,
                "drift": ["MANIFEST.json: brak lub pusty — uruchom aktualizuj_manifest"]}
    drift, ok = [], 0
    obecne = {p.name for p in _sledzone(katalog) if _w_zakresie(p.name, zakres)}
    for nazwa, meta in man.items():
        if nazwa in _POMIN or not _w_zakresie(nazwa, zakres):
            continue
        p = katalog / nazwa
        if not p.exists():
            drift.append(f"BRAK    {nazwa}")
            continue
        h, b = _suma(p)
        if h == meta.get("sha256") and b == meta.get("bajty"):
            ok += 1
        else:
            drift.append(f"DRIFT   {nazwa} (bajty {b} / man {meta.get('bajty')})")
    nieujete = sorted(obecne - set(man))
    for nazwa in nieujete:
        drift.append(f"NIEUJETY {nazwa} — w pakiecie, poza manifestem")
    db = katalog / "lex.db"
    if _w_zakresie("lex.db", zakres) and not db.exists():
        drift.append("BRAK    lex.db — baza nie jest rozpakowana")
    return {"ok": not drift, "zakres": zakres, "potwierdzone": ok, "drift": drift}


def aktualizuj_manifest(katalog: str | Path) -> dict:
    """Przelicza SHA-256/rozmiary śledzonych plików i zapisuje MANIFEST.json."""
    katalog = Path(katalog)
    stary = _wczytaj_manifest(katalog)
    pliki = {}
    for p in _sledzone(katalog):
        h, b = _suma(p)
        pliki[p.name] = {"sha256": h, "bajty": b}
    man = {
        "pakiet": stary.get("pakiet", "DANACO LEX"),
        "data": date.today().isoformat(),
        "uwaga": stary.get("uwaga", "Hashe biezacej zbudowanej bazy. lex.db uzywac z lokalnego fs."),
        "pliki": pliki,
    }
    (katalog / "MANIFEST.json").write_text(
        json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"plikow": len(pliki), "data": man["data"]}


def stan(db_path: str | Path) -> dict:
    """Liczby rekordów bazy (sanity), liczone wprost z SQLite (bez wymiaru znaczeniowego)."""
    db = Path(db_path)
    if not db.exists():
        return {"ok": False, "opis": "lex.db nie istnieje — baza nierozpakowana"}
    con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        liczby = {}
        for tabela, _opis in _TABELE_STANU:
            try:
                liczby[tabela] = con.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]
            except sqlite3.Error:
                liczby[tabela] = None
    finally:
        con.close()
    return {"ok": True, "liczby": liczby}


def _domyslny_db() -> Path:
    env = os.environ.get("DANACO_LEX_DB", "").strip()
    return Path(env).expanduser() if env else Path(__file__).resolve().parent / "lex.db"


def main() -> int:
    ap = argparse.ArgumentParser(description="DANACO LEX — samosprawdzalnosc i dostawa kolekcji")
    ap.add_argument("--db", default=None, help="sciezka do lex.db (domyslnie env DANACO_LEX_DB)")
    ap.add_argument("--stan", action="store_true", help="wypisz liczby rekordow bazy")
    ap.add_argument("--aktualizuj", action="store_true", help="przelicz i zapisz MANIFEST.json")
    ap.add_argument("--dostarcz", action="store_true", help="rozpakuj lex.db.xz jesli trzeba")
    ap.add_argument("--zakres", choices=("kod_dane", "doki", "wszystko"), default="wszystko")
    a = ap.parse_args()
    db = Path(a.db).expanduser() if a.db else _domyslny_db()
    katalog = db.parent
    if a.dostarcz:
        logging.basicConfig(level=logging.WARNING)
        dostepna = zapewnij_baze(db)
        print(f"dostawa bazy: {'dostepna' if dostepna else 'NIEDOSTEPNA'} ({db})")
        return 0 if dostepna else 1
    if a.aktualizuj:
        info = aktualizuj_manifest(katalog)
        print(f"MANIFEST.json zaktualizowany: {info['plikow']} plikow · data {info['data']}")
        return 0
    if a.stan:
        s = stan(db)
        if not s["ok"]:
            print(s["opis"]); return 1
        print("DANACO LEX — stan bazy (liczby liczone z SQLite):")
        for tabela, opis in _TABELE_STANU:
            n = s["liczby"].get(tabela)
            print(f"  {(n if n is not None else '—'):>8}  {opis}")
        return 0
    w = weryfikuj_integralnosc(katalog, a.zakres)
    print(f"DANACO LEX — integralnosc [{w['zakres']}]: {w['potwierdzone']} OK · {len(w['drift'])} do uwagi")
    for d in w["drift"]:
        print("  " + d)
    return 0 if w["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
