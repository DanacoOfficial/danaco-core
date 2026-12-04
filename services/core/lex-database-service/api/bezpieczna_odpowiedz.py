# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Bezpieczna odpowiedź na niepowodzenie serwera HTTP.

Rozdział komunikatów: pełny ślad błędu trafia WYŁĄCZNIE do dziennika serwera
(logging → journal), a do klienta wraca krótki komunikat bez ścieżek
systemowych i nazw klas. Ten sam wzorzec stosuje serwer główny
(serwer/modul_glowny/kontrakt_odpowiedzi.py) — każdy serwer HTTP w systemie
ma używać tej reguły, aby wyciek śladu nie wracał.
"""
from __future__ import annotations

import logging

_dziennik = logging.getLogger("danaco-lex-api")


def zamaskuj_blad(kontekst: str) -> dict:
    """Wywoływane w bloku obsługi wyjątku: loguje pełny ślad i zwraca krótki,
    bezpieczny komunikat do klienta."""
    _dziennik.exception("Niepowodzenie: %s", kontekst)
    return {"przyczyna": f"Niepowodzenie wykonania zapytania ({kontekst}) — "
                         "szczegóły odnotowano w dzienniku serwera."}
