# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
DANACO LEX — przekaznik zdalny (danaco-system → danaco-data)
============================================================

Rodzina `lex` w trybie rozdzielonym: silnik stoi na serwerze operacyjnym, a baza
LEX (dziesiatki GB) zostaje przy serwerze bazodanowym. Ten modul rejestruje te
same narzedzia `lex_*` co warstwa lokalna, ale zamiast otwierac SQLite przekazuje
wywolanie laczem prywatnym do serwera, ktory baze posiada.

Wlaczany zmienna DANACO_LEX_ZDALNY (adres MCP zdalnego, np. http://10.66.0.2:8765/mcp).
Token Bearer: DANACO_LEX_ZDALNY_TOKEN (gdy pusty — DANACO_MCP_TOKEN).
Brak zmiennej = zachowanie dotychczasowe (dostep lokalny do pliku bazy).
"""
from __future__ import annotations

import asyncio
import os
import threading
from typing import Any

try:                                                  # import pakietowy (serwer)
    from serwer.rdzen.odpowiedz import narzedzie        # type: ignore
except ImportError:                                     # uruchomienie plaskie
    try:
        from ._odpowiedz import narzedzie
    except ImportError:
        from _odpowiedz import narzedzie                # type: ignore

_ADRES = "DANACO_LEX_ZDALNY"
_TOKEN = "DANACO_LEX_ZDALNY_TOKEN"


def wlaczony() -> bool:
    return bool(os.environ.get(_ADRES, "").strip())


class _Lacze:
    """Trwale polaczenie MCP do serwera bazy.

    Caly cykl zycia sesji (otwarcie klienta, uzgodnienie, wywolania, zamkniecie)
    zyje w JEDNYM zadaniu na petli pobocznej — inaczej anyio zglasza naruszenie
    zakresu anulowania, bo kontekst wejscia i uzycia bylyby w roznych zadaniach.
    Wywolania trafiaja do tego zadania kolejka."""

    def __init__(self) -> None:
        self._petla = asyncio.new_event_loop()
        self._watek = threading.Thread(target=self._petla.run_forever, daemon=True,
                                       name="lex-lacze")
        self._watek.start()
        self._kolejka: "asyncio.Queue | None" = None
        self._gotowe = threading.Event()
        self._blad: "BaseException | None" = None
        asyncio.run_coroutine_threadsafe(self._pracuj(), self._petla)
        if not self._gotowe.wait(timeout=60):
            raise RuntimeError("zdalna warstwa LEX nie odpowiedziala w czasie uzgodnienia")
        if self._blad is not None:
            raise RuntimeError(f"zdalna warstwa LEX niedostepna: {self._blad}")

    async def _pracuj(self) -> None:
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client
        adres = os.environ[_ADRES].strip()
        token = (os.environ.get(_TOKEN) or os.environ.get("DANACO_MCP_TOKEN") or "").strip()
        naglowki = {"Authorization": f"Bearer {token}"} if token else {}
        self._kolejka = asyncio.Queue()
        try:
            async with streamablehttp_client(adres, headers=naglowki) as (czytaj, pisz, _):
                async with ClientSession(czytaj, pisz) as sesja:
                    await sesja.initialize()
                    self._gotowe.set()
                    while True:
                        nazwa, argumenty, przyszlosc = await self._kolejka.get()
                        if nazwa is None:
                            return
                        try:
                            przyszlosc.set_result(await sesja.call_tool(nazwa, argumenty))
                        except BaseException as e:       # noqa: BLE001
                            przyszlosc.set_exception(e)
        except BaseException as e:                       # noqa: BLE001
            self._blad = e
            self._gotowe.set()

    def wywolaj(self, nazwa: str, argumenty: dict) -> Any:
        async def zloz():
            przyszlosc = self._petla.create_future()
            await self._kolejka.put((nazwa, argumenty, przyszlosc))
            return await przyszlosc
        wynik = asyncio.run_coroutine_threadsafe(zloz(), self._petla).result(timeout=180)
        return _rozpakuj(wynik)


def _zdejmij_koperte(dane: Any) -> Any:
    """Zdalna strona oddaje juz gotowa koperte {"ok":..., "dane":...}, a dekorator
    lokalny opakuje wynik po raz drugi. Zdejmujemy jedna warstwe, zeby klient
    dostal dokladnie to samo, co przy dostepie lokalnym."""
    if isinstance(dane, dict) and "ok" in dane:
        if dane.get("ok") is True and "dane" in dane:
            return dane["dane"]
        if dane.get("ok") is False:
            from serwer.rdzen.odpowiedz import DanacoBlad
            raise DanacoBlad(str(dane.get("powod") or dane.get("blad")
                                 or "zdalna warstwa LEX zglosila blad"))
    return dane


def _rozpakuj(wynik) -> Any:
    """Zdejmuje kopertę MCP, zwracajac tresc taka, jaka oddaje warstwa lokalna."""
    dane = getattr(wynik, "structuredContent", None)
    if isinstance(dane, dict):
        return _zdejmij_koperte(dane.get("result", dane))
    tresc = getattr(wynik, "content", None) or []
    if tresc and getattr(tresc[0], "text", None):
        import json
        try:
            return _zdejmij_koperte(json.loads(tresc[0].text))
        except Exception:
            return {"ok": False, "powod": tresc[0].text}
    return {"ok": False, "powod": "zdalny serwer LEX nie zwrocil tresci"}


_LACZE: "_Lacze | None" = None


def _lacze() -> _Lacze:
    global _LACZE
    if _LACZE is None:
        _LACZE = _Lacze()
    return _LACZE


def _odnow() -> None:
    """Porzuca zerwane lacze — kolejne wywolanie zbuduje nowe."""
    global _LACZE
    _LACZE = None


def zarejestruj(mcp, ctx) -> None:
    """Rejestruje narzedzia lex_* jako przekazniki do serwera bazy."""
    def narz(**kw):
        return narzedzie(mcp, ctx, **kw)

    def zdalnie(nazwa: str, **argumenty):
        czyste = {k: v for k, v in argumenty.items() if v not in ("", None)}
        try:
            return _lacze().wywolaj(nazwa, czyste)
        except Exception:                                # zerwane lacze — jedno wznowienie
            _odnow()
            return _lacze().wywolaj(nazwa, czyste)

    @narz(tryb="RO")
    def lex_stan() -> dict:
        """Stan kolekcji LEX liczony na zywo — jedno zrodlo prawdy dla statystyk."""
        return zdalnie("lex_stan")

    @narz(tryb="RO")
    def lex_artykul(akt: str, numer: str,
                    katalog_sprawy: str = "", sygnatura: str = "") -> dict:
        """Brzmienie artykulu (np. akt='KK', numer='286'). Wymiar dokladny.
        Z katalog_sprawy+sygnatura wpina slad zapytan do sprawy (Pochodzenie zrodel)."""
        return zdalnie("lex_artykul", akt=akt, numer=numer,
                       katalog_sprawy=katalog_sprawy, sygnatura=sygnatura)

    @narz(tryb="RO")
    def lex_orzecznictwo(akt: str, numer: str, limit: int = 20,
                         katalog_sprawy: str = "", sygnatura: str = "",
                         paragraf: str = "") -> list:
        """Orzecznictwo do przepisu. Z paragraf zawezenie do jednostki redakcyjnej."""
        return zdalnie("lex_orzecznictwo", akt=akt, numer=numer, limit=limit,
                       katalog_sprawy=katalog_sprawy, sygnatura=sygnatura,
                       paragraf=paragraf)

    @narz(tryb="RO")
    def lex_komentarz(akt: str, numer: str,
                      katalog_sprawy: str = "", sygnatura: str = "") -> list:
        """Komentarz do przepisu."""
        return zdalnie("lex_komentarz", akt=akt, numer=numer,
                       katalog_sprawy=katalog_sprawy, sygnatura=sygnatura)

    @narz(tryb="RO")
    def lex_szukaj(fraza: str, typ: str = "orzeczenie", limit: int = 10,
                   katalog_sprawy: str = "", sygnatura: str = "") -> dict:
        """Wyszukiwanie w trzech wymiarach ze scaleniem w jeden porzadek trafnosci.
        typ: orzeczenie/artykul/komentarz."""
        return zdalnie("lex_szukaj", fraza=fraza, typ=typ, limit=limit,
                       katalog_sprawy=katalog_sprawy, sygnatura=sygnatura)

    @narz(tryb="RO")
    def lex_pakiet(akt: str, numer: str, katalog_sprawy: str = "",
                   sygnatura: str = "") -> dict:
        """Komplet do przepisu: brzmienie, orzecznictwo i komentarz w jednym wywolaniu."""
        return zdalnie("lex_pakiet", akt=akt, numer=numer,
                       katalog_sprawy=katalog_sprawy, sygnatura=sygnatura)

    @narz(tryb="RO")
    def lex_wiernosc_cytatu(teza_pisma: str, sygnatura: str = "",
                            katalog_sprawy: str = "", sygnatura_sprawy: str = "",
                            sygnatura_orzeczenia: str = "") -> dict:
        """Pomiar wiernosci przywolania wzgledem tresci zrodlowej."""
        return zdalnie("lex_wiernosc_cytatu", teza_pisma=teza_pisma, sygnatura=sygnatura,
                       katalog_sprawy=katalog_sprawy, sygnatura_sprawy=sygnatura_sprawy,
                       sygnatura_orzeczenia=sygnatura_orzeczenia)

    @narz(tryb="RO")
    def lex_aktualnosc(prog_przeglad_dni: int = 180, prog_przestarzaly_dni: int = 365,
                       dzis: str = "") -> dict:
        """Znacznik aktualnosci kolekcji wzgledem progow przegladu."""
        return zdalnie("lex_aktualnosc", prog_przeglad_dni=prog_przeglad_dni,
                       prog_przestarzaly_dni=prog_przestarzaly_dni, dzis=dzis)

    @narz(tryb="RO")
    def lex_manifest(znacznik: str = "") -> dict:
        """Manifest kolekcji — podstawa porownan miedzy wydaniami."""
        return zdalnie("lex_manifest", znacznik=znacznik)

    @narz(tryb="RO")
    def lex_synchronizacja_diff(manifest_poprzedni: dict) -> dict:
        """Roznica wzgledem wskazanego manifestu."""
        return zdalnie("lex_synchronizacja_diff", manifest_poprzedni=manifest_poprzedni)

    @narz(tryb="RO")
    def lex_eksport(orzeczenie: str = "", akt: str = "", format: str = "pdf") -> dict:
        """Eksport wskazanego zrodla."""
        return zdalnie("lex_eksport", orzeczenie=orzeczenie, akt=akt, format=format)

    @narz(tryb="RO")
    def lex_prowenancja_orzeczenia(orzeczenie: dict) -> dict:
        """Kontrola pochodzenia orzeczenia wchodzacego do obiegu."""
        return zdalnie("lex_prowenancja_orzeczenia", orzeczenie=orzeczenie)
