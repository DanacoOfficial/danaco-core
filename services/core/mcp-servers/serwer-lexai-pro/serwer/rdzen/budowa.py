# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Złożenie serwera FastMCP z rejestracji rodzin narzędzi
======================================================

Serwer buduje się z: (1) rdzennego narzędzia diagnostycznego `srodowisko`
(katalog narzędzi + dostępność środowiska) oraz (2) rodzin narzędzi odkrywanych
w poddrzewie serwer/narzedzia/* — każda rodzina eksportuje `zarejestruj(mcp,
kontekst)`. Rejestracja jest defensywna: awaria jednej rodziny nie wywraca
serwera ani nie blokuje pozostałych; jej przyczyna trafia do listy awarii
kontekstu (do wglądu przez selftest / narzędzie `srodowisko`).
"""
from __future__ import annotations

import importlib
import inspect
import pkgutil
import sys

from .kontekst import KontekstSerwera
from .odpowiedz import narzedzie
from .rejestr import RejestrNarzedzi


def _zarejestruj_rdzen(mcp, kontekst: KontekstSerwera) -> None:
    """Rejestruje rdzenne narzędzie diagnostyczne `srodowisko`."""

    @narzedzie(mcp, kontekst, wersja="1.0", tryb="RO")
    def srodowisko() -> dict:
        """Katalog narzędzi serwera oraz dostępność zależności środowiska —
        jedyne źródło prawdy o liczbie i rodzinach narzędzi. Zwraca też listę
        ewentualnych awarii rejestracji rodzin (diagnostyka)."""
        return {
            "narzedzia": kontekst.rejestr_narzedzi.katalog(),
            "liczba_narzedzi": len(kontekst.rejestr_narzedzi),
            "rodziny": kontekst.rejestr_narzedzi.rodziny(),
            "srodowisko": kontekst.dostepnosc_srodowiska(),
            "tryb_transportu": kontekst.tryb_transportu(),
            "awarie_rejestracji": list(getattr(kontekst, "awarie_rejestracji", [])),
        }


def _moduly_rodzin():
    """Iteruje dostępne moduły rodzin narzędzi w poddrzewie serwer/narzedzia/*.

    Odkrywanie jest dynamiczne (pkgutil): rodzina, która jeszcze nie została
    zbudowana albo nie ma pliku pakietu, po prostu się nie pojawia — brak
    twardej zależności rdzenia od gotowości którejkolwiek rodziny."""
    try:
        pakiet = importlib.import_module("serwer.narzedzia")
    except ModuleNotFoundError:
        return []
    znalezione = []
    for info in pkgutil.iter_modules(pakiet.__path__, pakiet.__name__ + "."):
        # rodzina może być pojedynczym modułem albo podpakietem z `zarejestruj`
        try:
            modul = importlib.import_module(info.name)
        except Exception as e:  # noqa: BLE001 — problem importu = awaria rodziny, nie serwera
            znalezione.append((info.name, None, e))
            continue
        fn = getattr(modul, "zarejestruj", None)
        znalezione.append((info.name, fn, None))
    return znalezione


def _wywolaj_zarejestruj(fn, mcp, kontekst) -> None:
    """Wywołuje `zarejestruj` rodziny, dopasowując liczbę argumentów.

    Kontrakt KANONICZNY rodziny to `zarejestruj(mcp, kontekst)`. Dla odporności
    integracji builder dopuszcza też jednoargumentowe `zarejestruj(mcp)` (rodzina
    korzysta z własnego kontekstu). Gdy sygnatury nie da się odczytać, próbuje
    najpierw wariantu dwuargumentowego, potem jednoargumentowego."""
    try:
        liczba = len([p for p in inspect.signature(fn).parameters.values()
                      if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)])
    except (TypeError, ValueError):
        liczba = 2
    if liczba >= 2:
        fn(mcp, kontekst)
    else:
        fn(mcp)


def zbuduj_serwer(kontekst: KontekstSerwera):
    """Buduje serwer Danaco Core LexAI Pro: FastMCP + rdzeń + rodziny narzędzi.
    Rejestr kontraktów jest odtwarzany przy każdej budowie (jeden katalog na
    jeden zbudowany serwer — bez duplikatów przy wielokrotnej budowie)."""
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP("danaco-core-lexai-pro")
    kontekst.rejestr_narzedzi = RejestrNarzedzi()
    awarie: list[dict] = []

    _zarejestruj_rdzen(mcp, kontekst)

    for nazwa_mod, fn, blad_importu in _moduly_rodzin():
        krotka = nazwa_mod.rsplit(".", 1)[-1]
        if blad_importu is not None:
            awarie.append({"rodzina": krotka, "typ": type(blad_importu).__name__,
                           "opis": str(blad_importu)})
            print(f"Danaco Core LexAI Pro: BLAD importu rodziny '{krotka}' "
                  f"({type(blad_importu).__name__}): {blad_importu}", file=sys.stderr)
            continue
        if fn is None:
            continue  # moduł bez `zarejestruj` — nie jest rodziną narzędzi
        try:
            _wywolaj_zarejestruj(fn, mcp, kontekst)
        except Exception as e:  # noqa: BLE001 — rejestracja rodziny nie może ubić serwera
            awarie.append({"rodzina": krotka, "typ": type(e).__name__, "opis": str(e)})
            print(f"Danaco Core LexAI Pro: BLAD rejestracji rodziny '{krotka}' "
                  f"({type(e).__name__}): {e}. Pozostałe rodziny rejestrowane dalej.",
                  file=sys.stderr)

    setattr(kontekst, "awarie_rejestracji", awarie)
    return mcp


def serwer_albo_none(kontekst: KontekstSerwera):
    """Buduje serwer FastMCP. Brak SDK `mcp` w interpreterze = czytelna instrukcja
    naprawcza na stderr i None (nie surowy traceback przy pierwszym starcie w
    czystym środowisku). Inne braki modułów idą dalej."""
    try:
        return zbuduj_serwer(kontekst)
    except ModuleNotFoundError as e:
        if (getattr(e, "name", "") or "").split(".")[0] != "mcp":
            raise
        print("Danaco Core LexAI Pro: brak pakietu 'mcp' (SDK serwera MCP) w tym "
              "Pythonie. Uruchom przez bootstrap.py (tworzy środowisko i instaluje "
              "zależności) albo: python -m pip install -r requirements.txt",
              file=sys.stderr)
        return None


def selftest(mcp, kontekst: KontekstSerwera) -> int:
    """Tryb diagnostyczny bez MCP: raportuje dostępność składników i rejestrację
    narzędzi. Zwraca 0, gdy są zarejestrowane narzędzia; w przeciwnym razie 1."""
    import asyncio
    for strumien in (sys.stdout, sys.stderr):
        try:
            strumien.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass
    srod = kontekst.dostepnosc_srodowiska()
    if srod.get("mcp_sdk") and mcp is not None:
        narzedzia = asyncio.run(mcp.list_tools())
    else:
        narzedzia = []
    print("Danaco Core LexAI Pro — selftest serwera")
    print(f"  tryb transportu: {kontekst.tryb_transportu()}")
    print(f"  narzędzia zarejestrowane: {len(narzedzia)}")
    print(f"  rodziny: {', '.join(kontekst.rejestr_narzedzi.rodziny()) or '(brak)'}")
    print("  dostępność składników:")
    for k, v in srod.items():
        print(f"    {'OK ' if v else '-- '} {k}")
    awarie = getattr(kontekst, "awarie_rejestracji", [])
    if awarie:
        print(f"  awarie rejestracji rodzin: {len(awarie)}")
        for a in awarie:
            print(f"    BLAD {a.get('rodzina', '?')} ({a.get('typ', '?')}): {a.get('opis', '')}")
    else:
        print("  awarie rejestracji rodzin: brak")
    ok = bool(narzedzia)
    print("WYNIK:", "OK" if ok else "UWAGA (brak zarejestrowanych narzędzi)")
    return 0 if ok else 1
