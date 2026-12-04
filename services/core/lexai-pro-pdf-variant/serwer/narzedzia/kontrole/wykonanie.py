# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Moduł kontroli obligatoryjnych — uruchomienie zestawu kontroli i Oceny zbiorczej.
=================================================================================

Zestraja 11 kontroli kanonu (rozdz. 5.2) nad danymi sprawy (`idx`) i wieńczy je
Oceną zbiorczą. Wynik zwracany w odpowiedzi narzędzia.

Zakres kontroli można ograniczyć (`ktore`) — np. do zestawu właściwego dla pisma
w weryfikacji końcowej. Nieznana nazwa kontroli to błąd wywołania (nie cichy,
pusty przebieg), aby cząstkowy wynik nie podszywał się pod pełny.
"""
from __future__ import annotations

from .odpowiedz import BladKontroli, narzedzie
from . import kontrole as K

WERSJA = "1.0.0"

# Rejestr kontroli jednostkowych: klucz techniczny → (nazwa prozą, walidator).
# Kolejność odpowiada tabeli 5.2 kanonu; klucze to identyfikatory strefy kodu.
REJESTR_KONTROLI = {
    "dopuszczalnosc": ("Dopuszczalność postępowania", K.dopuszczalnosc_postepowania),
    "terminy-koszty": ("Terminy i koszty", K.terminy_i_koszty),
    "pokrycie-dowodowe": ("Pokrycie dowodowe", K.pokrycie_dowodowe),
    "kompletnosc-prekluzja": ("Kompletność i prekluzja", K.kompletnosc_i_prekluzja),
    "pochodzenie-zrodel": ("Pochodzenie źródeł prawa", K.pochodzenie_zrodel_prawa),
    "zgodnosc-konspekt": ("Zgodność z konspektem", K.zgodnosc_z_konspektem),
    "poprawnosc-zarzutow": ("Poprawność zarzutów", K.poprawnosc_zarzutow),
    "poprawnosc-jezykowa": ("Poprawność językowa", K.poprawnosc_jezykowa),
    "spojnosc-ustalen": ("Spójność ustaleń", K.spojnosc_ustalen),
    "wiernosc-przywolan": ("Wierność przywołań", K.wiernosc_przywolan),
}

# Zestaw kontroli właściwych dla pisma (redakcja / weryfikacja końcowa, kanon).
ZESTAW_PISMO = (
    "terminy-koszty", "pokrycie-dowodowe", "kompletnosc-prekluzja",
    "zgodnosc-konspekt", "poprawnosc-zarzutow", "poprawnosc-jezykowa",
    "pochodzenie-zrodel", "wiernosc-przywolan", "spojnosc-ustalen",
)


def _przeprowadz(idx: dict, ktore, wiernosc_fn) -> list:
    wyniki = []
    for klucz in ktore:
        _, walidator = REJESTR_KONTROLI[klucz]
        if klucz == "wiernosc-przywolan":
            wyniki.append(walidator(idx, wiernosc_fn=wiernosc_fn))
        else:
            wyniki.append(walidator(idx))
    return wyniki


@narzedzie(WERSJA)
def uruchom_kontrole(idx: dict, ktore=None, wiernosc_fn=None) -> tuple:
    """Uruchamia kontrole obligatoryjne nad danymi sprawy i wieńczy Oceną zbiorczą.

    Parametry:
      idx          — dane sprawy (Mapa Sprawy, sekcje, metryka),
      ktore        — lista kluczy kontroli (None = pełny zestaw); dozwolone klucze
                     w REJESTR_KONTROLI,
      wiernosc_fn  — opcjonalna warstwa semantyczna LEX dla Wierności przywołań.

    Zwraca dane: {kontrole: [...], ocena_zbiorcza: {...}, rozstrzygniecie, zakres,
    liczba_kontroli}. Ostrzeżenia niesione osobno w odpowiedzi.
    """
    if not isinstance(idx, dict):
        raise BladKontroli("ZLE_DANE", "oczekiwano słownika danych sprawy (idx)",
                           {"typ": type(idx).__name__})
    if ktore is None:
        ktore = list(REJESTR_KONTROLI.keys())
    else:
        nieznane = [k for k in ktore if k not in REJESTR_KONTROLI]
        if nieznane:
            raise BladKontroli("NIEZNANA_KONTROLA",
                               "nieznane klucze kontroli w zakresie",
                               {"nieznane": nieznane,
                                "dozwolone": sorted(REJESTR_KONTROLI)})

    wyniki = _przeprowadz(idx, ktore, wiernosc_fn)
    ocena = K.ocena_zbiorcza(wyniki)

    ostrzezenia = []
    odstapione = [w["kontrola"] for w in wyniki if w["wynik"] == K.ODSTAPIONY]
    if odstapione:
        ostrzezenia.append("kontrole odstąpione (brak danych): " + ", ".join(odstapione))

    dane = {
        "kontrole": wyniki,
        "ocena_zbiorcza": ocena,
        "rozstrzygniecie": ocena["metryki"]["rozstrzygniecie"],
        "zakres": "pełny" if len(ktore) == len(REJESTR_KONTROLI) else list(ktore),
        "liczba_kontroli": len(wyniki),
    }
    return dane, ostrzezenia


def zarejestruj(mcp, kontekst=None) -> list:
    """Wpina narzedzie kontroli obligatoryjnych w serwer MCP (kontrakt rodziny).

    Udostepnia `kontrola_uruchom(idx, ktore)` — bez parametru `wiernosc_fn`
    (warstwa semantyczna LEX jest callable, nie da sie jej przekazac przez
    protokol; wpina ja warstwa wyzsza). `uruchom_kontrole` jest juz opakowane w
    odpowiedź lokalnym dekoratorem, wiec zwrotka trafia wprost na FastMCP. Tryb RO:
    kontrole nie modyfikuja stanu sprawy."""
    def kontrola_uruchom(idx: dict, ktore: "list | None" = None) -> dict:
        """Uruchamia kontrole obligatoryjne (kanon 5.2) nad danymi sprawy i wieńczy
        Oceną zbiorczą (rozstrzygnięcie: skierowanie / zwrot / przedłożenie).
        Zakres można ograniczyć listą kluczy kontroli (None = pełny zestaw)."""
        return uruchom_kontrole(idx, ktore=ktore)

    opis = " ".join((kontrola_uruchom.__doc__ or "").split())
    mcp.tool(name="kontrola_uruchom", description=opis,
             structured_output=False)(kontrola_uruchom)
    if kontekst is not None:
        kontekst.rejestr_narzedzi.dodaj(
            nazwa="kontrola_uruchom", wersja=WERSJA, tryb="RO", opis=opis)
    return ["kontrola_uruchom"]
