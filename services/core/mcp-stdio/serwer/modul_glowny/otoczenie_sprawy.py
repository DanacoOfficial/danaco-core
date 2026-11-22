# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Otoczenie sprawy — ścieżki repertorium i teczek spraw.

Struktura według specyfikacji budowlanej (sekcja 2):
    /opt/danaco/repertorium/
        repertorium.json
        dziennik-korespondencji.json
        sprawy/{ID}_{SYGNATURA}_{STRONA}/
            akta/  pisma/  lex/  opracowania/  pliki-rej/
            (pliki-rej: karta.json · mapa.json · rejestr.json)

Ścieżka podstawy ustalana zmienną środowiskową DANACO_REPERTORIUM;
w jej braku: /opt/danaco/repertorium (na serwerze) albo katalog roboczy
./repertorium (w pracy lokalnej).
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import unicodedata
from pathlib import Path

from .kontrakt_odpowiedzi import BladNarzedzia

PODFOLDERY_TECZKI = ("akta", "pisma", "lex", "opracowania", "pliki-rej")
PLIKI_REJESTROWE = ("karta.json", "mapa.json", "rejestr.json")

# Postać nazwy teczki i numeru ewidencyjnego — dopuszczalne do bezpośredniej
# budowy ścieżki (bez znaków ścieżki).
_WZORZEC_TECZKI = re.compile(r"^\d{5}_[A-Za-z0-9-]+_[A-Za-z0-9-]+$")
_WZORZEC_NUMERU = re.compile(r"^\d{5}$")


def sciezka_repertorium() -> Path:
    wskazana = os.environ.get("DANACO_REPERTORIUM")
    if wskazana:
        return Path(wskazana)
    domyslna = Path("/opt/danaco/repertorium")
    return domyslna if domyslna.parent.exists() else Path.cwd() / "repertorium"


def sciezka_spraw() -> Path:
    return sciezka_repertorium() / "sprawy"


def _znormalizuj_czlon(tekst: str) -> str:
    """Normalizacja członu nazwy teczki: separatory wewnętrzne — myślnik."""
    tekst = unicodedata.normalize("NFKD", tekst)
    tekst = "".join(z for z in tekst if not unicodedata.combining(z))
    tekst = re.sub(r"[^A-Za-z0-9]+", "-", tekst).strip("-")
    return tekst


def nazwa_teczki(numer: str, sygnatura: str, strona: str) -> str:
    """Wzorzec nazwy: {ID}_{SYGNATURA}_{STRONA} (np. 00042_I-C-123-2024_Kowalski-Jan)."""
    if not re.fullmatch(r"\d{5}", numer):
        raise ValueError("Indywidualny numer ewidencyjny: 5 cyfr z wiodącymi zerami")
    return f"{numer}_{_znormalizuj_czlon(sygnatura)}_{_znormalizuj_czlon(strona)}"


def kolejny_numer_ewidencyjny() -> str:
    """Nadanie kolejnego indywidualnego numeru ewidencyjnego (00001, 00002…)."""
    sprawy = sciezka_spraw()
    najwyzszy = 0
    if sprawy.exists():
        for teczka in sprawy.iterdir():
            trafienie = re.match(r"^(\d{5})_", teczka.name)
            if trafienie:
                najwyzszy = max(najwyzszy, int(trafienie.group(1)))
    return f"{najwyzszy + 1:05d}"


def _w_katalogu(katalog: Path, kandydat: Path) -> bool:
    """Czy kandydat leży wewnątrz katalogu (po rozwinięciu ścieżki)."""
    try:
        kandydat.resolve().relative_to(katalog.resolve())
        return True
    except ValueError:
        return False


def teczka_sprawy(oznaczenie: str) -> Path:
    """Ustalenie teczki po numerze ewidencyjnym, sygnaturze albo pełnej nazwie.

    Oznaczenie pochodzi z wywołania narzędzia i jest danymi Operatora —
    podlega kontroli przed użyciem do budowy ścieżki: znaki wyjścia poza
    katalog spraw (`..`, separatory ścieżki, ścieżka bezwzględna, znak
    pusty) są odrzucane; ścieżkę bezpośrednią buduje się wyłącznie dla
    oznaczenia w postaci nazwy teczki albo pięciocyfrowego numeru, a jej
    położenie potwierdza się wewnątrz katalogu spraw. Sygnaturę (mogącą
    zawierać ukośnik) dopasowuje się wyłącznie do nazw istniejących teczek,
    bez budowy ścieżki z surowego oznaczenia.
    """
    if not isinstance(oznaczenie, str) or not oznaczenie.strip():
        raise BladNarzedzia("Oznaczenie sprawy jest wymagane")
    oznaczenie = oznaczenie.strip()
    if ("\x00" in oznaczenie or ".." in oznaczenie or "\\" in oznaczenie
            or oznaczenie.startswith(("/", "~"))):
        raise BladNarzedzia(
            "Oznaczenie sprawy zawiera niedozwolone znaki ścieżki")
    sprawy = sciezka_spraw()
    if not sprawy.exists():
        raise BladNarzedzia("Repertorium nie zawiera żadnych spraw")
    if _WZORZEC_TECZKI.match(oznaczenie) or _WZORZEC_NUMERU.match(oznaczenie):
        kandydatka = sprawy / oznaczenie
        if kandydatka.is_dir() and _w_katalogu(sprawy, kandydatka):
            return kandydatka
    szukane = _znormalizuj_czlon(oznaczenie).lower()
    for teczka in sorted(sprawy.iterdir()):
        czlony = teczka.name.split("_")
        if len(czlony) >= 2 and (czlony[0] == oznaczenie
                                 or czlony[1].lower() == szukane):
            return teczka
    raise BladNarzedzia(f"Brak teczki sprawy o oznaczeniu: {oznaczenie}")


def odczytaj_json(sciezka: Path) -> dict:
    return json.loads(sciezka.read_text(encoding="utf-8"))


def zapisz_json(sciezka: Path, tresc: dict) -> None:
    """Zapis pliku rejestrowego atomowo: plik tymczasowy w tym samym
    katalogu, opróżnienie i uzgodnienie z dyskiem (fsync), a następnie
    atomowa podmiana (os.replace). Awaria w trakcie zapisu nie uszkadza
    dotychczasowej treści pliku."""
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    dane = json.dumps(tresc, ensure_ascii=False, indent=2) + "\n"
    wzorzec_tymczasowego = "." + sciezka.name + ".tmp-"
    # Sprzątanie sierot z wcześniejszych twardych przerwań (sygnał
    # nieprzechwytywalny). Pliki danej sprawy zapisuje wyłącznie jeden wątek
    # serwera, więc nie ma współbieżnego zapisu tego pliku; nazwa tymczasowa
    # jest zarazem unikatowa, co chroni przy ewentualnym równoległym użyciu.
    for sierota in sciezka.parent.glob(wzorzec_tymczasowego + "*"):
        try:
            sierota.unlink()
        except OSError:
            pass
    uchwyt, tymczasowy = tempfile.mkstemp(dir=str(sciezka.parent),
                                          prefix=wzorzec_tymczasowego)
    try:
        with os.fdopen(uchwyt, "w", encoding="utf-8") as plik:
            plik.write(dane)
            plik.flush()
            os.fsync(plik.fileno())
        os.replace(tymczasowy, sciezka)
    except BaseException:
        try:
            os.unlink(tymczasowy)
        except OSError:
            pass
        raise


def plik_rejestrowy(teczka: Path, nazwa: str) -> Path:
    if nazwa not in PLIKI_REJESTROWE:
        raise ValueError(f"Nieznany plik rejestrowy: {nazwa}")
    return teczka / "pliki-rej" / nazwa
