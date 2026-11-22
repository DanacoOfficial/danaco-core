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


def _blad_domenowy(kod: str, opis: str, szczegoly: "dict | None" = None):
    from serwer.rdzen.odpowiedz import DanacoBlad
    return DanacoBlad(kod, opis, szczegoly)


def _zdejmij_koperte(dane: Any) -> "tuple[Any, list]":
    """Zdalna strona oddaje juz gotowa koperte {"ok":..., "dane":..., "ostrzezenia":...},
    a dekorator lokalny opakuje wynik po raz drugi. Zdejmujemy jedna warstwe, zeby
    klient dostal dokladnie to samo, co przy dostepie lokalnym.

    Audyt 07.10.2026: blad zdalny wraca jako DanacoBlad z TYM SAMYM kodem i opisem
    (wczesniej konstruktor wywolany jednym argumentem rzucal TypeError, a ten byl
    polykany i klient dostawal ok:true z zagniezdzonym ok:false), a ostrzezenia
    zdalne nie gina przy zdejmowaniu koperty."""
    if isinstance(dane, dict) and "ok" in dane:
        if dane.get("ok") is True and "dane" in dane:
            return dane["dane"], list(dane.get("ostrzezenia") or [])
        if dane.get("ok") is False:
            blad = dane.get("blad")
            if isinstance(blad, dict):
                raise _blad_domenowy(str(blad.get("kod") or "LEX_ZDALNY_BLAD"),
                                     str(blad.get("opis") or "zdalna warstwa LEX zglosila blad"),
                                     blad.get("szczegoly") if isinstance(blad.get("szczegoly"), dict) else None)
            raise _blad_domenowy("LEX_ZDALNY_BLAD",
                                 str(dane.get("powod") or blad
                                     or "zdalna warstwa LEX zglosila blad"))
    return dane, []


def _rozpakuj(wynik) -> "tuple[Any, list]":
    """Zdejmuje kopertę MCP; zwraca (dane, ostrzezenia) tak, jak oddaje warstwa lokalna."""
    dane = getattr(wynik, "structuredContent", None)
    if isinstance(dane, dict):
        return _zdejmij_koperte(dane.get("result", dane))
    tresc = getattr(wynik, "content", None) or []
    if tresc and getattr(tresc[0], "text", None):
        import json
        try:
            koperta = json.loads(tresc[0].text)
        except ValueError:
            raise _blad_domenowy("LEX_ZDALNY_ODPOWIEDZ",
                                 "zdalny serwer LEX zwrocil odpowiedz spoza kontraktu",
                                 {"tresc": tresc[0].text[:400]})
        return _zdejmij_koperte(koperta)
    raise _blad_domenowy("LEX_ZDALNY_ODPOWIEDZ", "zdalny serwer LEX nie zwrocil tresci")


# ── slad prowenancji po stronie przekaznika ──────────────────────────────────
# Audyt 07.10.2026: w trybie przekaznika zdalny serwer (danaco-mcp-lex, konto
# danaco-system) nie ma prawa zapisu do teczek spraw w repozytorium akt, wiec
# ślad wysylany razem z katalog_sprawy przepadal, a ostrzezenie o tym bylo
# zdejmowane razem z koperta. Teraz zapytanie idzie do bazy BEZ parametrow
# sprawy, a slad (te same wpisy co w NawigatorLex._dopisz_slad) skladamy z wyniku
# i utrwalamy tutaj — w procesie, ktory prowadzi akta (jeden pisarz rejestru).
_POLA_SPRAWY = {
    "lex_artykul": ("katalog_sprawy", "sygnatura"),
    "lex_orzecznictwo": ("katalog_sprawy", "sygnatura"),
    "lex_komentarz": ("katalog_sprawy", "sygnatura"),
    "lex_szukaj": ("katalog_sprawy", "sygnatura"),
    "lex_pakiet": ("katalog_sprawy", "sygnatura"),
    "lex_wiernosc_cytatu": ("katalog_sprawy", "sygnatura_sprawy"),
}


def _wpis(metoda: str, argument: Any, wymiar: str, zrodla: list, ms: int) -> dict:
    zrodla = [z for z in zrodla if z not in (None, "")]
    return {"metoda": metoda, "argument": str(argument), "wymiar": wymiar,
            "liczba": len(zrodla), "zrodla": list(zrodla)[:50], "ms": ms}


def _lista(dane: Any) -> list:
    return [d for d in (dane or []) if isinstance(d, dict) and not any(
        str(k).startswith("_") for k in d)] if isinstance(dane, list) else []


def _slad_z_wyniku(nazwa: str, a: dict, dane: Any, ms: int) -> list:
    """Wpisy sladu odpowiadajace temu, co NawigatorLex zapisuje lokalnie."""
    akt_numer = f"{a.get('akt', '')}:{a.get('numer', '')}"
    if nazwa == "lex_artykul":
        ozn = dane.get("oznaczenie") if isinstance(dane, dict) and not dane.get("_brak") else None
        return [_wpis("pokaz_artykul", akt_numer, "dokladny", [ozn] if ozn else [], ms)]
    if nazwa == "lex_komentarz":
        return [_wpis("pokaz_komentarz", akt_numer, "dokladny",
                      [d.get("autor") for d in _lista(dane)], ms)]
    if nazwa == "lex_orzecznictwo":
        return [_wpis("orzecznictwo_powolujace", akt_numer, "powiazania",
                      [d.get("sygnatura") for d in _lista(dane)], ms)]
    if nazwa == "lex_szukaj":
        d = dane if isinstance(dane, dict) else {}
        fraza = a.get("fraza", "")
        tekst = [r.get("sygnatura") or r.get("oznaczenie") or r.get("ewidencja") or r.get("id")
                 for r in _lista(d.get("tekstowo"))]
        znacz = [r.get("sygnatura") or r.get("oznaczenie") or r.get("tytul")
                 for r in _lista(d.get("znaczeniowo"))]
        wpisy = [_wpis("szukaj_tekst", fraza, "dokladny", tekst, ms)]
        if znacz:
            wpisy.append(_wpis("szukaj_znaczeniowo", fraza, "znaczeniowy", znacz, ms))
        return wpisy
    if nazwa == "lex_pakiet":
        d = dane if isinstance(dane, dict) else {}
        przepis = d.get("przepis") if isinstance(d.get("przepis"), dict) else None
        return [
            _wpis("pokaz_artykul", akt_numer, "dokladny",
                  [przepis.get("oznaczenie")] if przepis else [], ms),
            _wpis("orzecznictwo_powolujace", akt_numer, "powiazania",
                  [r.get("sygnatura") for r in _lista(d.get("orzecznictwo"))], ms),
            _wpis("pokaz_komentarz", akt_numer, "dokladny",
                  [r.get("autor") for r in _lista(d.get("komentarze"))], ms),
            _wpis("pakiet", akt_numer, "agregat",
                  [f"{a.get('akt', '')} {a.get('numer', '')}"], ms),
        ]
    if nazwa == "lex_wiernosc_cytatu":
        syg = a.get("sygnatura_orzeczenia") or a.get("sygnatura") or ""
        status = dane.get("status") if isinstance(dane, dict) else None
        return [_wpis("wiernosc_cytatu", syg, "znaczeniowy",
                      [] if status == "NIE_ZNALEZIONO" else [syg], ms)]
    return []


def _dolacz_ostrzezenie(dane: Any, ostrzezenia: list) -> Any:
    """Ostrzezenia wracaja znacznikiem `_ostrzezenie` — dekorator przeniesie je
    do `ostrzezenia` w odpowiedzi (ten sam kontrakt co przy dostepie lokalnym)."""
    ostrzezenia = [o for o in ostrzezenia if o]
    if not ostrzezenia:
        return dane
    wartosc = ostrzezenia[0] if len(ostrzezenia) == 1 else "; ".join(map(str, ostrzezenia))
    if isinstance(dane, dict):
        return {**dane, "_ostrzezenie": wartosc}
    if isinstance(dane, list):
        return [*dane, {"_ostrzezenie": wartosc}]
    return dane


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

    def _wywolaj_zdalnie(nazwa: str, czyste: dict):
        from serwer.rdzen.odpowiedz import DanacoBlad
        try:
            return _lacze().wywolaj(nazwa, czyste)
        except DanacoBlad:                               # blad domenowy — nie lacza
            raise
        except Exception:                                # zerwane lacze — jedno wznowienie
            _odnow()
            return _lacze().wywolaj(nazwa, czyste)

    def zdalnie(nazwa: str, **argumenty):
        import time
        from serwer.rdzen.kontekst import OSTRZEZENIE_SLAD_NIEZAPISANY
        czyste = {k: v for k, v in argumenty.items() if v not in ("", None)}
        pola = _POLA_SPRAWY.get(nazwa)
        katalog = sygnatura_sprawy = ""
        if pola:                                         # parametry sprawy zostaja tutaj
            katalog = str(czyste.pop(pola[0], "") or "")
            sygnatura_sprawy = str(czyste.pop(pola[1], "") or "")
        t0 = time.time()
        dane, ostrzezenia = _wywolaj_zdalnie(nazwa, czyste)
        if not pola:
            return _dolacz_ostrzezenie(dane, ostrzezenia)
        # zdalna strona dostala zapytanie bez sprawy — jej SLAD_NIEZAPISANY nie dotyczy klienta
        ostrzezenia = [o for o in ostrzezenia if o != OSTRZEZENIE_SLAD_NIEZAPISANY]
        if katalog and sygnatura_sprawy:
            from serwer.narzedzia.lex.nawigator import WpisSladu
            slad = ctx.slad_sprawy(katalog)
            for w in _slad_z_wyniku(nazwa, czyste, dane, int((time.time() - t0) * 1000)):
                slad.dopisz(WpisSladu(**w))
            if not ctx.wepnij_slad(katalog, sygnatura_sprawy, slad):
                ostrzezenia.append("SLAD_PROWENANCJI_NIEZAPISANY — prowenancja niezapisana "
                                   "do sprawy (cytaty bez pokrycia w rejestrze sprawy)")
        else:
            ostrzezenia.append(OSTRZEZENIE_SLAD_NIEZAPISANY)
        return _dolacz_ostrzezenie(dane, ostrzezenia)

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
                       dzis: str = "", akt: str = "", limit: int = 50,
                       pomin_uchylone: bool = True) -> dict:
        """Znacznik aktualnosci kolekcji: liczby aktow wg statusu, najnowsza data snapshotu
        i do `limit` aktow wymagajacych uwagi; `akt` - pozycje wskazanych aktow."""
        return zdalnie("lex_aktualnosc", prog_przeglad_dni=prog_przeglad_dni,
                       prog_przestarzaly_dni=prog_przestarzaly_dni, dzis=dzis,
                       akt=akt, limit=limit, pomin_uchylone=pomin_uchylone)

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
