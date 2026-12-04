# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Układ teczki sprawy — jeden konfigurowalny kontrakt folderów
============================================================

Cały silnik trzyma się JEDNEGO układu teczki sprawy:

    <DANACO_SPRAWY_KATALOG>/<id>-<sygnatura>-<strona przeciwna>/
       akta/          — TYLKO dokumenty źródłowe (wsad); silnik TU zapisuje
                        przychodzące/podzielone dokumenty i STĄD czyta materiał
                        dowodowy,
       pisma/         — pisma wychodzące Prowadzącego (i wygenerowane pisma
                        finalne),
       opracowania/   — gotowe dokumenty dla człowieka (karta sprawy, mapa
                        sprawy, analizy, memoranda) — render PDF/DOCX,
       lex/           — materiały LEX pobrane do sprawy,
       rejestr/       — WIEDZA MASZYNOWA: stan sprawy (.danaco-stan, JSON) +
                        Rejestr Sprawy (.danaco-rejestr, nieusuwalny). Źródło
                        wiedzy Claude; człowiek tu nie zagląda.

Nazwy podfolderów są NAZWANYMI, KONFIGUROWALNYMI stałymi z możliwością
nadpisania zmiennymi środowiskowymi `DANACO_PODFOLDER_*`. Cały silnik używa
TYCH stałych (resolverów), nie zaszytych literałów — dzięki czemu przełożenie
układu jest jedną zmianą, a nie kaskadą łatek.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

# ── nazwane, KONFIGUROWALNE stałe folderów (domyślne wartości) ──
# Nadpisywalne zmiennymi środowiskowymi DANACO_PODFOLDER_* (resolvery niżej).
PODFOLDER_AKTA = "akta"
PODFOLDER_PISMA = "pisma"
PODFOLDER_OPRACOWANIA = "opracowania"
PODFOLDER_LEX = "lex"
PODFOLDER_REJESTR = "rejestr"

# Zmienne środowiskowe nadpisujące poszczególne podfoldery.
_ENV_AKTA = "DANACO_PODFOLDER_AKTA"
_ENV_PISMA = "DANACO_PODFOLDER_PISMA"
_ENV_OPRACOWANIA = "DANACO_PODFOLDER_OPRACOWANIA"
_ENV_LEX = "DANACO_PODFOLDER_LEX"
_ENV_REJESTR = "DANACO_PODFOLDER_REJESTR"


def _nazwa(env: str, domyslna: str) -> str:
    """Nazwa podfolderu ze zmiennej środowiskowej albo wartość domyślna."""
    surowa = os.environ.get(env, "").strip()
    return surowa or domyslna


def podfolder_akta() -> str:
    return _nazwa(_ENV_AKTA, PODFOLDER_AKTA)


def podfolder_pisma() -> str:
    return _nazwa(_ENV_PISMA, PODFOLDER_PISMA)


def podfolder_opracowania() -> str:
    return _nazwa(_ENV_OPRACOWANIA, PODFOLDER_OPRACOWANIA)


def podfolder_lex() -> str:
    return _nazwa(_ENV_LEX, PODFOLDER_LEX)


def podfolder_rejestr() -> str:
    return _nazwa(_ENV_REJESTR, PODFOLDER_REJESTR)


def nazwy_podfolderow() -> dict[str, str]:
    """Aktualne (po uwzględnieniu env) nazwy 5 podfolderów — mapa
    rola→nazwa_katalogu, w stałej kolejności kontraktu."""
    return {
        "akta": podfolder_akta(),
        "pisma": podfolder_pisma(),
        "opracowania": podfolder_opracowania(),
        "lex": podfolder_lex(),
        "rejestr": podfolder_rejestr(),
    }


@dataclass(frozen=True)
class SciezkiTeczki:
    """Ścieżki do wszystkich 5 podfolderów jednej teczki sprawy."""

    teczka: Path
    akta: Path
    pisma: Path
    opracowania: Path
    lex: Path
    rejestr: Path

    def jako_dict(self) -> dict[str, Path]:
        """Mapa rola→ścieżka (5 podfolderów), w stałej kolejności kontraktu."""
        return {
            "akta": self.akta,
            "pisma": self.pisma,
            "opracowania": self.opracowania,
            "lex": self.lex,
            "rejestr": self.rejestr,
        }

    def utworz(self) -> "SciezkiTeczki":
        """Tworzy wszystkie 5 podfolderów (mkdir -p), gdy brak. Idempotentne."""
        self.teczka.mkdir(parents=True, exist_ok=True)
        for p in self.jako_dict().values():
            p.mkdir(parents=True, exist_ok=True)
        return self


def _wyglada_na_id(x) -> bool:
    """Heurystyka: czy łańcuch wygląda na `id_sprawy` (uuid4.hex — 32 znaki
    szesnastkowe)."""
    if not isinstance(x, str):
        return False
    s = x.strip().lower()
    return len(s) == 32 and all(c in "0123456789abcdef" for c in s)


def teczka_z_argumentu(teczka_lub_id, *, dozwol_nowa: bool = False) -> Path:
    """Rozwiązuje argument (ścieżka teczki ALBO stałe `id_sprawy`) na Path teczki.

    Twarda robustność (żeby silnik nigdy cicho nie mówił „brak danych"):
      • gdy podano `id_sprawy`, a magazyn spraw nieustawiony i sprawy nie ma
        w indeksie → JASNY błąd MAGAZYN_SPRAW_NIEUSTAWIONY,
      • gdy sprawy po `id_sprawy` nie da się odnaleźć → SPRAWA_NIEODNALEZIONA,
      • pusty argument → SPRAWA_NIEODNALEZIONA.

    `dozwol_nowa=True` (zakładanie teczki): nieistniejąca ścieżka niebędąca id
    jest zwracana jako Path nowej teczki (do utworzenia). Bez tej flagi zwraca
    ścieżkę taką, jaka jest (odczyt sam zweryfikuje istnienie)."""
    # Import leniwy — rozrywa cykl importu (rejestr_sprawy importuje ten moduł).
    from .rejestr_sprawy import BladAkt, rozwiaz_teczke
    from .repertorium import korzen_magazynu

    if isinstance(teczka_lub_id, Path):
        return teczka_lub_id
    surowy = str(teczka_lub_id or "").strip()
    if not surowy:
        raise BladAkt("Nie wskazano teczki ani id_sprawy.",
                      kod="SPRAWA_NIEODNALEZIONA")
    p = Path(surowy)
    if p.exists():
        return p
    if _wyglada_na_id(surowy):
        if korzen_magazynu() is None:
            raise BladAkt(
                "Magazyn spraw nieustawiony (DANACO_SPRAWY_KATALOG) — nie można "
                "rozwiązać sprawy po id_sprawy. Ustaw katalog magazynu spraw.",
                kod="MAGAZYN_SPRAW_NIEUSTAWIONY",
                szczegoly={"id_sprawy": surowy})
        try:
            return rozwiaz_teczke(surowy)
        except BladAkt as e:
            if e.kod in ("TECZKA_NIEODNALEZIONA", "ID_SPRAWY_PUSTE"):
                raise BladAkt(e.opis, kod="SPRAWA_NIEODNALEZIONA", szczegoly=e.szczegoly)
            raise
    # Nieistniejąca ścieżka, nie-id: nowa teczka (dozwolone przy zakładaniu).
    if dozwol_nowa:
        return p
    raise BladAkt(
        f"Wskazana teczka nie istnieje: {p}",
        kod="SPRAWA_NIEODNALEZIONA", szczegoly={"sciezka": str(p)})


def sciezki_teczki(teczka_lub_id, *, utworz: bool = True,
                   dozwol_nowa: bool = True) -> SciezkiTeczki:
    """Zwraca ścieżki 5 podfolderów teczki (rozwiązuje ścieżkę albo `id_sprawy`).

    Gdy `utworz=True` (domyślnie), brakujące podfoldery są zakładane (mkdir -p).
    To jedyny punkt, w którym silnik ustala położenie podfolderów sprawy —
    narzędzia zapisujące używają go: dokumenty przychodzące→akta/, pisma
    Prowadzącego→pisma/, opracowania→opracowania/, materiały LEX→lex/,
    stan+rejestr→rejestr/."""
    teczka = teczka_z_argumentu(teczka_lub_id, dozwol_nowa=dozwol_nowa)
    s = SciezkiTeczki(
        teczka=teczka,
        akta=teczka / podfolder_akta(),
        pisma=teczka / podfolder_pisma(),
        opracowania=teczka / podfolder_opracowania(),
        lex=teczka / podfolder_lex(),
        rejestr=teczka / podfolder_rejestr(),
    )
    if utworz:
        s.utworz()
    return s


def _lista_plikow(katalog: Path) -> list[str]:
    """Lista plików w folderze (rekurencyjnie), ścieżki WZGLĘDEM tego folderu,
    posortowane. Operuje wyłącznie na STRUKTURZE/ścieżkach — nie czyta treści
    dokumentów."""
    if not katalog.exists() or not katalog.is_dir():
        return []
    pliki: list[str] = []
    for p in katalog.rglob("*"):
        if p.is_file():
            try:
                pliki.append(str(p.relative_to(katalog)).replace("\\", "/"))
            except ValueError:
                pliki.append(p.name)
    return sorted(pliki)


def inwentarz_teczki(teczka_lub_id) -> dict:
    """Inwentarz sprawy — listy plików w KAŻDYM z 5 podfolderów.

    Twarda zasada odczytu kontekstu do analizy: projekcja widzi WSZYSTKIE 5
    podfolderów (akta + pisma + opracowania + lex + rejestr), nie tylko akta —
    dzięki temu analiza „widzi" wsad, pisma Prowadzącego, wcześniejsze
    opracowania, materiały LEX i wiedzę maszynową z rejestru. Operuje na
    strukturze/ścieżkach; nie czyta treści dokumentów klientów.

    Gdy sprawy nie da się zlokalizować → JASNY błąd (SPRAWA_NIEODNALEZIONA /
    MAGAZYN_SPRAW_NIEUSTAWIONY), nigdy cichy pusty wynik."""
    from .rejestr_sprawy import BladAkt

    s = sciezki_teczki(teczka_lub_id, utworz=False, dozwol_nowa=False)
    if not s.teczka.exists() or not s.teczka.is_dir():
        raise BladAkt(
            f"Teczka sprawy nie istnieje: {s.teczka}",
            kod="SPRAWA_NIEODNALEZIONA", szczegoly={"teczka": str(s.teczka)})
    foldery: dict[str, dict] = {}
    for rola, sciezka in s.jako_dict().items():
        pliki = _lista_plikow(sciezka)
        foldery[rola] = {
            "katalog": sciezka.name,
            "istnieje": sciezka.exists(),
            "liczba_plikow": len(pliki),
            "pliki": pliki,
        }
    return {
        "teczka": str(s.teczka),
        "nazwy_podfolderow": nazwy_podfolderow(),
        "foldery": foldery,
    }


def _sanityzuj(fragment: str) -> str:
    """Fragment nazwy folderu bezpieczny w nazwach plików (znaki niedozwolone →
    '-', spacje → '_'). Pusty fragment znika."""
    import re
    s = (fragment or "").strip()
    s = s.replace("/", "-").replace("\\", "-")
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"[^\w\-.]", "", s, flags=re.UNICODE)
    return s.strip("-_.")


def sanityzuj_nazwe_folderu(nazwa: str) -> str:
    """Sanityzuje pojedynczą nazwę folderu teczki (znaki niedozwolone w nazwach
    plików → bezpieczne). Zachowuje myślniki konwencji `<id>-<syg>-<strona>`."""
    return _sanityzuj(nazwa) or "sprawa"


def nazwa_teczki(id_sprawy: str, sygnatura: str = "", strona_przeciwna: str = "") -> str:
    """Buduje sanityzowaną nazwę folderu teczki w konwencji
    `<id>-<sygnatura>-<strona przeciwna>`. Puste człony są pomijane; znaki
    niedozwolone w nazwach plików zamieniane."""
    czlony = [_sanityzuj(x) for x in (id_sprawy, sygnatura, strona_przeciwna)]
    czlony = [c for c in czlony if c]
    return "-".join(czlony) or "sprawa"
