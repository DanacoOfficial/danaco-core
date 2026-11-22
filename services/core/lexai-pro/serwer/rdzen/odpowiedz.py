# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Odpowiedz odpowiedzi i model błędu serwera Danaco Core LexAI Pro
==============================================================

Jednolity kontrakt zwrotki KAŻDEGO narzędzia, egzekwowany dekoratorem:

  wynik pozytywny:  {"ok": true,  "dane": <wynik>, "wersja": "1.0", "ostrzezenia": [...]?}
  wynik negatywny:  {"ok": false, "blad": {"kod", "opis", "szczegoly"}, "wersja": "1.0"}

Moduł narzędzia sygnalizuje błąd domenowy wyjątkiem DanacoBlad(kod, opis,
szczegoly); każdy inny wyjątek jest mapowany na kod BLAD_WEWNETRZNY z samym
typem — koniec z różnymi kształtami zwrotek i tracebackami w treści odpowiedzi.
Ostrzeżenia niesione w danych znacznikiem `_ostrzezenie` są przenoszone do
odpowiedzi jako lista `ostrzezenia` — dane pozostają czyste.
"""
from __future__ import annotations

import concurrent.futures
import contextvars
import functools
import inspect
import os

from ..wspolne.log import pobierz_log

_log = pobierz_log(__name__)

KOD_BLAD_WEWNETRZNY = "BLAD_WEWNETRZNY"
KOD_BRAK_UPRAWNIEN_ZAPISU = "BRAK_UPRAWNIEN_ZAPISU"
KOD_PRZEKROCZONO_CZAS = "PRZEKROCZONO_CZAS"

# Kontekst dostępu zapisu bieżącego wywołania. Domyślnie True (tryb stdio =
# lokalny Prowadzący sprawę oraz statyczny token Bearer = pełny dostęp). Transport
# HTTP zawęża go do False dla tokenów OAuth bez zakresu zapisu (sam odczyt),
# blokując narzędzia modyfikujące (RW). Wartość domyślna oznacza brak regresji:
# gdyby kontekst się nie propagował, zachowanie = pełny dostęp.
_DOSTEP_ZAPISU: "contextvars.ContextVar[bool]" = contextvars.ContextVar(
    "danaco_dostep_zapisu", default=True)


def ustaw_dostep_zapisu(zapis: bool):
    """Ustawia kontekst dostępu zapisu dla bieżącego żądania; zwraca token resetu."""
    return _DOSTEP_ZAPISU.set(bool(zapis))


def zresetuj_dostep_zapisu(token) -> None:
    """Przywraca poprzedni kontekst dostępu (po obsłudze żądania)."""
    try:
        _DOSTEP_ZAPISU.reset(token)
    except (ValueError, LookupError):
        pass


def dostep_zapisu() -> bool:
    """Zwraca stan kontekstu dostępu zapisu bieżącego wywołania (True = zapis
    dozwolony). Publiczny odczyt dla warstw egzekwujących rozdział RO/RW poza
    dekoratorem rdzenia (np. rejestracja generatorów)."""
    return _DOSTEP_ZAPISU.get()


class DanacoBlad(Exception):
    """Błąd domenowy narzędzia: kod (stały, testowalny), opis (dla człowieka),
    szczegoly (słownik kontekstu). Dekorator @narzedzie mapuje go na odpowiedź."""

    def __init__(self, kod: str, opis: str, szczegoly: dict | None = None):
        super().__init__(f"{kod}: {opis}")
        self.kod = kod
        self.opis = opis
        self.szczegoly = dict(szczegoly or {})


# Kanoniczna nazwa wyjątku domenowego to DanacoBlad. Rodziny narzędzi
# (prowadzenie akt, korelacje, przetwarzanie dokumentów) sygnalizują błąd pod
# nazwą BladNarzedzia — jest to ten sam wyjątek (alias), aby import kanoniczny
# `from serwer.rdzen.odpowiedz import narzedzie, BladNarzedzia` wiązał wprost do
# jednej odpowiedzi rdzenia, bez lokalnych wariantów zastępczych.
BladNarzedzia = DanacoBlad


def _wyjmij_ostrzezenia(dane) -> list:
    """Wyciąga znaczniki `_ostrzezenie` z danych (słownik: klucz; lista: ostatni
    element {'_ostrzezenie': ...}) — wracają w odpowiedzi jako `ostrzezenia`."""
    if isinstance(dane, dict) and "_ostrzezenie" in dane:
        return [dane.pop("_ostrzezenie")]
    if (isinstance(dane, list) and dane
            and isinstance(dane[-1], dict) and set(dane[-1]) == {"_ostrzezenie"}):
        return [dane.pop()["_ostrzezenie"]]
    return []


def narzedzie(mcp, kontekst, *, wersja: str = "1.0", tryb: str = "RO",
              limit_s: "float | None" = None):
    """Dekorator rejestrujący narzędzie w FastMCP i w rejestrze kontraktów.

    Zapewnia: odpowiedź odpowiedzi, przechwycenie wyjątków (DanacoBlad → kod
    własny; inne → BLAD_WEWNETRZNY), jawne adnotacje RO/RW oraz wpis
    {nazwa, wersja, tryb, rodzina, opis} do kontekst.rejestr_narzedzi.

    `tryb`   — "RO" (tylko odczyt) albo "RW" (modyfikuje stan sprawy). Narzędzie
               RW wymaga kontekstu dostępu zapisu; bez niego zwraca odpowiedź
               BRAK_UPRAWNIEN_ZAPISU (egzekucja rozdziału odczyt/zapis, np. dla
               tokenu OAuth tylko-do-odczytu na transporcie HTTP).
    `limit_s` — opcjonalny budżet czasu odpowiedzi w sekundach. DOMYŚLNIE None =
               brak zmiany zachowania (funkcja wołana wprost). Gdy ustawiony,
               funkcja wykonywana jest w osobnym wątku z twardym result(timeout);
               po przekroczeniu zwracana jest odpowiedz PRZEKROCZONO_CZAS (wątek
               roboczy może działać dalej w tle — limit jest kontraktem
               ODPOWIEDZI, nie ubiciem wątku; stosować świadomie).
    """
    adnotacje = {"readOnlyHint": tryb == "RO", "openWorldHint": False}

    def dekorator(fn):
        @functools.wraps(fn)
        def odpowiedz(*args, **kwargs):
            # Narzędzia modyfikujące (RW) wymagają kontekstu zapisu — token OAuth
            # tylko-do-odczytu ich nie autoryzuje.
            if tryb == "RW" and not _DOSTEP_ZAPISU.get():
                return {"ok": False, "wersja": wersja,
                        "blad": {"kod": KOD_BRAK_UPRAWNIEN_ZAPISU,
                                 "opis": ("Operacja modyfikująca (RW) wymaga uprawnienia "
                                          "zapisu; token tylko do odczytu nie ma prawa "
                                          "modyfikować stanu sprawy."),
                                 "szczegoly": {"tryb": "RW"}}}
            try:
                if limit_s is None:
                    dane = fn(*args, **kwargs)
                else:
                    # Wykonanie z twardym budżetem czasu. Kontekst (contextvars,
                    # m.in. _DOSTEP_ZAPISU) propaguje się do wątku przez copy_context,
                    # by egzekucja dostępu obowiązywała także tam.
                    ctx_kopia = contextvars.copy_context()
                    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as wykonawca:
                        zadanie = wykonawca.submit(ctx_kopia.run, fn, *args, **kwargs)
                        try:
                            dane = zadanie.result(timeout=limit_s)
                        except concurrent.futures.TimeoutError:
                            return {"ok": False, "wersja": wersja,
                                    "blad": {"kod": KOD_PRZEKROCZONO_CZAS,
                                             "opis": ("Przekroczono budżet czasu narzędzia — "
                                                      "operacja przerwana po stronie odpowiedzi."),
                                             "szczegoly": {"limit_s": limit_s}}}
            except DanacoBlad as e:
                return {"ok": False, "wersja": wersja,
                        "blad": {"kod": e.kod, "opis": e.opis, "szczegoly": e.szczegoly}}
            except Exception as e:  # noqa: BLE001 — kontrakt: zero surowych tracebacków w odpowiedzi
                # Traceback NIE trafia do odpowiedzi (kontrakt), ale nie ginie — pełny
                # ślad ląduje w logu serwera. Komunikat wyjątku również NIE wychodzi
                # do klienta (mógłby nieść ścieżki) — klient dostaje sam typ.
                _log.exception("BLAD_WEWNETRZNY w narzędziu %s", fn.__name__)
                return {"ok": False, "wersja": wersja,
                        "blad": {"kod": KOD_BLAD_WEWNETRZNY,
                                 "opis": "Błąd wewnętrzny narzędzia — szczegóły w logu serwera.",
                                 "szczegoly": {"typ": type(e).__name__}}}
            wynik = {"ok": True, "dane": dane, "wersja": wersja}
            ostrzezenia = _wyjmij_ostrzezenia(dane)
            if ostrzezenia:
                wynik["ostrzezenia"] = ostrzezenia
            return wynik

        # Odpowiedz zmienia typ zwrotki na słownik — sygnatura wejścia pozostaje 1:1
        # (FastMCP buduje z niej schemat wejścia), adnotacja wyjścia → dict.
        odpowiedz.__signature__ = inspect.signature(fn).replace(return_annotation=dict)
        odpowiedz.__annotations__ = {**getattr(fn, "__annotations__", {}), "return": dict}

        kontekst.rejestr_narzedzi.dodaj(
            nazwa=fn.__name__, wersja=wersja, tryb=tryb,
            opis=" ".join((fn.__doc__ or "").strip().split()))
        # structured_output=False — jednolity kontrakt wyniku: odpowiedz w kanale
        # `content` (tekst JSON), bez częściowego structuredContent. Wszystkie
        # rodziny narzędzi zachowują się tak samo (klient czyta jeden kanał).
        mcp.tool(annotations=adnotacje, structured_output=False)(odpowiedz)
        # Opcjonalny alias z przedrostkiem `danaco_` (np. danaco_lex_szukaj) obok
        # nazwy domenowej. DOMYŚLNIE WYŁĄCZONY — aktywacja przez zmienną środowiskową
        # DANACO_ALIASY_NAZW=1 po przemigrowaniu konsumentów na nazwy danaco_.
        # Alias jest TYLKO na poziomie ekspozycji FastMCP; rejestr kontraktów
        # pozostaje kanoniczny (jeden wpis per narzędzie).
        _nazwa = getattr(fn, "__name__", "")
        if (_nazwa and not _nazwa.startswith("danaco_")
                and os.environ.get("DANACO_ALIASY_NAZW", "0") == "1"):
            try:
                mcp.tool(name="danaco_" + _nazwa, annotations=adnotacje,
                         structured_output=False)(odpowiedz)
            except Exception as e:  # noqa: BLE001 — alias to dodatek, nie blokuje rejestracji
                _log.warning("Alias nazwy: nie zarejestrowano danaco_%s: %r", _nazwa, e)
        return odpowiedz

    return dekorator
