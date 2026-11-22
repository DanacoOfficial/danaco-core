# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Rejestr narzędzi serwera Danaco Core LexAI Pro
==============================================

Każda rejestracja przez dekorator @narzedzie zapisuje tu metadane kontraktu:
{nazwa, wersja, tryb (RO/RW), rodzina, opis}. Narzędzie diagnostyczne
`srodowisko` zwraca pełny katalog — rejestr jest JEDYNYM źródłem prawdy o
liczbie i rodzinach narzędzi.

ZAKAZ OZNACZEŃ ŻARGONOWYCH (egzekwowany mechanicznie). Nazwa narzędzia nie może
zawierać oznaczeń abstrakcyjnych, metaforycznych ani numerków-jako-uchwytów:
kontrole mają nazwy, nie numery; egzemplarze mają nazwy, nie numery kanału;
stany mają nazwy (prawidłowy / z przejęciem częściowym / przerwany), nie numery.
Nazwa łamiąca zakaz = błąd budowy serwera (nie da się jej zarejestrować).
"""
from __future__ import annotations

import re

# ── Kanon rodzin narzędzi (nazwy formalne, po polsku, bez żargonu) ───────────
# Rodzina wyprowadzana jest z przedrostka nazwy narzędzia (człon przed pierwszym
# podkreśleniem). Tuple poniżej to znane rodziny kanoniczne — spis referencyjny
# spójny z tabelą nazw technicznych i architekturą 3.0. Nowa rodzina to świadoma
# decyzja architektoniczna: dopisz ją tu oraz w dokumentacji produktowej.
RODZINY_KANONICZNE = (
    "lex",           # kolekcja źródeł prawa (DANACO LEX)
    "kontrola",      # kontrole obligatoryjne (kanon 5.2)
    "akta",          # prowadzenie akt: Karta / Mapa / Rejestr Sprawy
    "sprawa",        # graf i sekcje sprawy
    "dokument",      # narzędzia przetwarzania dokumentów
    "generator",     # generatory dokumentów (nagłówek, stopka, metryka, tabele, sekcje, pismo)
    "terminy",       # terminy i rachunek terminów
    "koszty",        # koszty, opłaty, wartość przedmiotu sporu
    "korelacje",     # sprawy powiązane (zapytania do Repertorium)
    "prowadzenie",   # Starszy Referent — sterowanie biegiem, powołania, delegacja
    "referent",      # Referent Sprawozdawca — wykonanie czynności
    "kontrakt",      # kontrakty czynności (deklaracje delegacji)
    "czynnosc",      # walidacja i przebieg czynności biegu
    "redakcja",      # konspekt i redakcja pisma
    "styl",          # poprawność językowa i spójność argumentacji
    "strategia",     # strategia procesowa / strategia zaskarżenia
    "kontrargument", # kontrargumentacja i analiza przeciwnika
    "argument",      # poszukiwanie argumentu rozstrzygającego
    "sad_probny",    # sąd próbny (podważenie i utrzymanie stanowiska)
    "prognoza",      # prognoza ilościowa i kalibracja
    "ugoda",         # analiza ugodowa i granice ustępstw
    "przyjecie",     # przyjęcie korespondencji (rozpoznanie i podział)
    "doreczenia",    # pakiet redakcyjny i doręczenia
    "egzekucja",     # czynności egzekucyjne i klauzulowe
    "profil",        # profil pisma / profil zaskarżeniowy
    "role",          # role stron postępowania
    "wynik",         # rozstrzygnięcia i zapis wyniku
    "proc",          # właściwość rzeczowa i miejscowa
    "srodowisko",    # diagnostyka dostępności środowiska (katalog narzędzi)
    # Rodziny wyprowadzone z przedrostków realnie zarejestrowanych narzędzi
    # (aktualizacja spisu referencyjnego do stanu faktycznego — bez nowych nazw):
    "graf",          # zapytania nad grafem sprawy (graf_*)
    "rejestr",       # Rejestr Sprawy: dopisanie / przyrost / weryfikacja (rejestr_*)
    "repertorium",   # wpis do Repertorium (repertorium_*)
    "dziennik",      # dziennik korespondencji (dziennik_*)
    "sprawy",        # sprawy powiązane (sprawy_*)
    "zloz",          # złożenie dokumentów i pism procesowych (zloz_*)
)

# ── Zakaz żargonu: oznaczenia wykluczone z nazw narzędzi ─────────────────────
# Dwie klasy zakazu, dopasowywane po członach nazwy (rozdzielonych podkreśleniem):
#   1) słowa ZAWSZE zakazane (żargon i metafory) — także z numerem na końcu
#      (`gate`, `gate3`, `brief`, `armata`, `most`, `sentinel`…);
#   2) rdzenie zakazane WYŁĄCZNIE jako numerki-uchwyty — bara postać słowa jest
#      dopuszczalna (np. `lex_stan` = stan/aktualność kolekcji), ale `stan1`,
#      `kanal2` (numer jako identyfikator) już nie. Kanon: stany i egzemplarze
#      mają nazwy (prawidłowy / z przejęciem częściowym / przerwany), nie numery.
ZARGON_ZAKAZANY = frozenset({
    "orchestrator", "agent", "gate", "bramka", "pass", "fail", "pominieta",
    "armata", "vault", "petla", "petl", "most", "brief", "takeover",
    "sentinel", "rezim", "rygor",
})
ROOTY_NUMEROWANE = frozenset({"stan", "kanal", "faza", "etap"})

_NUMER_NA_KONCU = re.compile(r"\d+$")


def _czlony(nazwa: str) -> list[str]:
    return [c for c in str(nazwa).lower().split("_") if c]


def sprawdz_zargon(nazwa: str) -> None:
    """Podnosi ValueError, gdy nazwa narzędzia narusza zakaz oznaczeń.

    Wychwytuje żargon (gate, brief, most…), jego warianty z numerem (gate3) oraz
    numerki-uchwyty na rdzeniach numerowanych (stan1, kanal2, faza3)."""
    for czlon in _czlony(nazwa):
        rdzen = _NUMER_NA_KONCU.sub("", czlon) or czlon
        mial_numer = rdzen != czlon
        powod = ""
        if czlon in ZARGON_ZAKAZANY or rdzen in ZARGON_ZAKAZANY:
            powod = "oznaczenie żargonowe/metaforyczne"
        elif mial_numer and rdzen in ROOTY_NUMEROWANE:
            powod = "numer jako identyfikator (stan/egzemplarz/faza ma nazwę, nie numer)"
        if powod:
            raise ValueError(
                f"narzędzie {nazwa!r} narusza zakaz oznaczeń (człon {czlon!r}: "
                f"{powod}) — przemianuj wg kanonu i tabeli nazw technicznych.")


def rodzina_narzedzia(nazwa: str) -> str:
    """Rodzina narzędzia wyprowadzona z przedrostka nazwy (człon przed pierwszym
    podkreśleniem). Najpierw egzekwuje zakaz żargonu. Rodziny spoza kanonu są
    dopuszczane (par  budowa wielorodzinna), ale sygnalizowane w spisie
    referencyjnym RODZINY_KANONICZNE."""
    sprawdz_zargon(nazwa)
    czlony = _czlony(nazwa)
    if not czlony:
        raise ValueError("pusta nazwa narzędzia")
    # rodziny dwuczłonowe kanoniczne (np. sad_probny) — dopasuj najdłuższy przedrostek
    dwuczlon = "_".join(czlony[:2])
    if dwuczlon in RODZINY_KANONICZNE:
        return dwuczlon
    return czlony[0]


class RejestrNarzedzi:
    """Katalog kontraktów narzędzi jednego zbudowanego serwera FastMCP."""

    def __init__(self) -> None:
        self._narzedzia: dict[str, dict] = {}

    def dodaj(self, nazwa: str, wersja: str, tryb: str, opis: str) -> dict:
        """Rejestruje kontrakt narzędzia; duplikat nazwy = błąd budowy serwera."""
        if nazwa in self._narzedzia:
            raise ValueError(f"duplikat narzędzia w rejestrze: {nazwa}")
        if tryb not in ("RO", "RW"):
            raise ValueError(f"narzędzie {nazwa}: tryb {tryb!r} poza {{RO, RW}}")
        wpis = {"nazwa": nazwa, "wersja": wersja, "tryb": tryb,
                "rodzina": rodzina_narzedzia(nazwa), "opis": opis}
        self._narzedzia[nazwa] = wpis
        return wpis

    def katalog(self) -> list[dict]:
        """Pełna lista kontraktów narzędzi (kopie — rejestr pozostaje nietykalny)."""
        return [dict(w) for w in self._narzedzia.values()]

    def rodziny(self) -> list[str]:
        """Posortowana lista rodzin obecnych w rejestrze."""
        return sorted({w["rodzina"] for w in self._narzedzia.values()})

    def wpis(self, nazwa: str) -> dict:
        return dict(self._narzedzia[nazwa])

    def __len__(self) -> int:
        return len(self._narzedzia)

    def __contains__(self, nazwa: str) -> bool:
        return nazwa in self._narzedzia
