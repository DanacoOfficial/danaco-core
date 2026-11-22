# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Kontrola językowa — badanie plików na obecność terminów niedozwolonych.

Podstawa: dokumentacja/slownik-terminow.md (tabela zamiany, sekcja 3).
Sposób użycia:
    python testy/kontrola_jezykowa.py <ścieżka pliku albo katalogu> [...]
Wynik: wykaz wystąpień z numerami linii; kod wyjścia 0 = brak wystąpień,
kod wyjścia 1 = stwierdzono wystąpienia.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# Wyjście w UTF-8 niezależnie od strony kodowej konsoli.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Terminy niedozwolone (wzorce, bez rozróżniania wielkości liter).
# Wzorce dobrane tak, aby nie obejmowały terminów wiążących ze słownika
# (np. "materiał wejściowy", "punkt uruchomienia") ani oznaczeń technicznych.
TERMINY_NIEDOZWOLONE: dict[str, str] = {
    r"\bbramk\w*": "kontrola obligatoryjna / kontrola właściwa",
    r"\bgate\w*\b": "kontrola obligatoryjna",
    r"\bcheckpoint\w*\b": "kontrola obligatoryjna",
    r"\bCP-\d\b": "kontrola obligatoryjna (bez numeracji CP)",
    # „rdzeń/rdzenia…" zakazane; „rdzenny/rdzenność" (klasyfikacja
    # dokumentów) — terminy kanoniczne, dozwolone.
    r"\brdze[nń](?!n)\w*": "moduł główny serwera",
    r"\bcore\b(?![\s_-]*(crs|CRS))": "moduł główny (nazwa własna Danaco Core — dozwolona)",
    r"\bbootstrap\w*\b": "uruchomienie serwera",
    r"\bpipeline\w*\b": "przebieg",
    r"\borkiestrator\w*\b": "silnik sterujący",
    r"\barmat\w*": "(termin spoza systemu)",
    r"\btrigger\w*\b": "rozpoczęcie czynności",
    r"\bwyzwalacz\w*": "rozpoczęcie czynności",
    r"\bhook\w*\b": "procedura ochronna",
    r"\bregistry\b": "rejestr narzędzi",
    r"\benvelope\b": "kontrakt odpowiedzi narzędzia",
    r"\bvault\b": "magazyn spraw",
    r"\binbox\b": "skrzynka zleceń",
    r"\boutbox\b": "skrzynka wyników",
    r"\bwatcher\w*\b": "obserwator skrzynki zleceń",
    r"\bdraft\w*\b": "wersja robocza",
    r"\bstage[s]?\b": "etap / etapy",
    r"\bflow\b": "przebieg",
    r"\bdashboard\w*\b": "pulpit",
    r"\blegacy\b": "poprzednia wersja",
    r"\bfallback\w*\b": "postępowanie zastępcze",
    r"\bmock\w*\b": "tryb zapowiedzi / łagodna degradacja",
    r"\bstub\w*\b": "tryb zapowiedzi / łagodna degradacja",
    r"\bza[śs]lepk\w*": "tryb zapowiedzi / łagodna degradacja",
    r"\bsmoke\s*test\w*": "test uruchomieniowy",
}

# Pliki i katalogi wyłączone z kontroli.
WYLACZENIA = {".git", "__pycache__", "node_modules", ".venv", "dist",
              "kontrola_jezykowa.py", "slownik-terminow.md"}

# Ścieżki wyłączone w całości: zatwierdzona kopia środowiska Hub
# (przejęta za zgodą Operatora — kod poprzedniej edycji, poza polityką
# nazewniczą nowych plików) oraz opracowania wiążące (dokumenty źródłowe).
WYLACZONE_SCIEZKI = (("hub", "aplikacja"), ("dokumentacja", "opracowania"))

ROZSZERZENIA = {".py", ".md", ".json", ".js", ".mjs", ".txt", ".yaml", ".yml",
                ".html", ".css", ".toml", ".cfg", ".ini", ".service", ".sh",
                ".bat", ".ps1"}


def zbadaj_plik(sciezka: Path) -> list[tuple[int, str, str]]:
    """Zwraca wykaz wystąpień: (numer linii, termin, treść linii)."""
    wystapienia: list[tuple[int, str, str]] = []
    try:
        tekst = sciezka.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return wystapienia
    for nr, linia in enumerate(tekst.splitlines(), start=1):
        for wzorzec, zamiennik in TERMINY_NIEDOZWOLONE.items():
            for trafienie in re.finditer(wzorzec, linia, re.IGNORECASE):
                fragment = trafienie.group(0)
                # Wyjątki wiążące ze słownika:
                kontekst = linia.lower()
                if "dokument" in kontekst and fragment.lower().startswith("rdzen"):
                    continue  # „dokument rdzenny" — termin wiążący
                if fragment.lower() == "core" and ("danaco core" in kontekst
                                                   or "danaco-core" in kontekst):
                    continue  # nazwa własna albo domena danaco-core.pl
                wystapienia.append((nr, f"{fragment} → {zamiennik}", linia.strip()[:100]))
    return wystapienia


def zbadaj(sciezki: list[str]) -> int:
    laczna = 0
    for wskazanie in sciezki:
        podstawa = Path(wskazanie)
        pliki = ([podstawa] if podstawa.is_file()
                 else [p for p in podstawa.rglob("*")
                       if p.is_file() and p.suffix.lower() in ROZSZERZENIA])
        for plik in pliki:
            if any(czlon in WYLACZENIA for czlon in plik.parts) or plik.name in WYLACZENIA:
                continue
            if any(all(czlon in plik.parts for czlon in sciezka)
                   for sciezka in WYLACZONE_SCIEZKI):
                continue
            wynik = zbadaj_plik(plik)
            if wynik:
                laczna += len(wynik)
                print(f"\n{plik}")
                for nr, opis, linia in wynik:
                    print(f"  linia {nr}: {opis}")
                    print(f"    | {linia}")
    if laczna:
        print(f"\nWYNIK: {laczna} wystąpień terminów niedozwolonych — plik(i) do poprawy.")
        return 1
    print("WYNIK: brak wystąpień terminów niedozwolonych.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(zbadaj(sys.argv[1:]))
