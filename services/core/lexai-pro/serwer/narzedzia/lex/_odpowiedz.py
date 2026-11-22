# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Lokalny, zgodny interfejs odpowiedzi odpowiedzi (fallback dla domeny LEX)
=====================================================================

UWAGA DO SCALENIA: kanoniczna implementacja odpowiedzi należy do rdzenia serwera
(`serwer/rdzen/`). Ten moduł jest LOKALNYM, zgodnym zastępnikiem na czas budowy —
`register()` w `narzedzia.py` najpierw próbuje zaimportować odpowiedź z rdzenia,
a dopiero gdy jej nie ma, sięga tutaj. Po dostarczeniu rdzenia ten plik można
usunąć bez zmiany w narzędziach LEX (kontrakt identyczny).

Kontrakt zwrotki KAŻDEGO narzędzia:
  sukces:  {"ok": true,  "dane": <wynik>, "wersja": "1.0", "ostrzezenia": [...]?}
  błąd:    {"ok": false, "blad": {"kod", "opis", "szczegoly"}, "wersja": "1.0"}
"""
from __future__ import annotations

import functools
import inspect
import logging

_log = logging.getLogger(__name__)

KOD_BLAD_WEWNETRZNY = "BLAD_WEWNETRZNY"


class DanacoBlad(Exception):
    """Błąd domenowy narzędzia: kod (stały, testowalny), opis (dla człowieka),
    szczegoly (dict kontekstu). Dekorator @narzedzie mapuje go na odpowiedź.
    Zgodny z kanoniczną klasą rdzenia (serwer.rdzen.odpowiedz.DanacoBlad)."""

    def __init__(self, kod: str, opis: str, szczegoly: dict | None = None):
        super().__init__(f"{kod}: {opis}")
        self.kod = kod
        self.opis = opis
        self.szczegoly = dict(szczegoly or {})


def _wyjmij_ostrzezenia(dane) -> list:
    """Wyciąga znaczniki `_ostrzezenie` z danych (dict: klucz; lista: ostatni
    element {'_ostrzezenie': ...}) — wracają w odpowiedzi jako `ostrzezenia`."""
    if isinstance(dane, dict) and "_ostrzezenie" in dane:
        return [dane.pop("_ostrzezenie")]
    if (isinstance(dane, list) and dane
            and isinstance(dane[-1], dict) and set(dane[-1]) == {"_ostrzezenie"}):
        return [dane.pop()["_ostrzezenie"]]
    return []


def narzedzie(mcp, ctx, *, wersja: str = "1.0", tryb: str = "RO",
              limit_s: "float | None" = None):
    """Dekorator rejestrujący narzędzie w FastMCP (jeśli `mcp` podano) i owijający
    je odpowiedzią odpowiedzi. Wariant lokalny — bez adnotacji RW/scope (te egzekwuje
    rdzeń); tutaj chodzi o zgodny kształt zwrotki i przechwycenie wyjątków."""
    adnotacje = {"readOnlyHint": tryb == "RO", "openWorldHint": False}

    def dekorator(fn):
        @functools.wraps(fn)
        def odpowiedz(*args, **kwargs):
            try:
                dane = fn(*args, **kwargs)
            except DanacoBlad as e:
                return {"ok": False, "wersja": wersja,
                        "blad": {"kod": e.kod, "opis": e.opis, "szczegoly": e.szczegoly}}
            except Exception as e:  # noqa: BLE001 — kontrakt: zero surowych tracebacków
                _log.exception("BLAD_WEWNETRZNY w narzedziu %s", fn.__name__)
                return {"ok": False, "wersja": wersja,
                        "blad": {"kod": KOD_BLAD_WEWNETRZNY,
                                 "opis": "Blad wewnetrzny narzedzia — szczegoly w logu serwera.",
                                 "szczegoly": {"typ": type(e).__name__}}}
            wynik = {"ok": True, "dane": dane, "wersja": wersja}
            ostrzezenia = _wyjmij_ostrzezenia(dane)
            if ostrzezenia:
                wynik["ostrzezenia"] = ostrzezenia
            return wynik

        odpowiedz.__signature__ = inspect.signature(fn).replace(return_annotation=dict)
        odpowiedz.__annotations__ = {**getattr(fn, "__annotations__", {}), "return": dict}
        rej = getattr(ctx, "rejestr_narzedzi", None)
        if rej is not None and hasattr(rej, "dodaj"):
            rej.dodaj(nazwa=fn.__name__, wersja=wersja, tryb=tryb,
                      opis=" ".join((fn.__doc__ or "").strip().split()))
        if mcp is not None:
            mcp.tool(annotations=adnotacje)(odpowiedz)
        return odpowiedz

    return dekorator
