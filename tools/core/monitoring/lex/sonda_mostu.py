#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Sonda mostu MCP LEX (most-pp 8012, most-ekancelaria 8013, most-witryna 8014)
dla monitoringu — naprawy po audycie 05.09.2026, etap 1.

Wywołuje narzędzie lekkie `lex_artykul` (kodeks cywilny, art. 415) i sprawdza,
że most oddaje treść przepisu — czyli że działa łańcuch most → lex-api → baza,
a nie tylko proces mostu (dotąd alarm 4 sprawdzał jedynie `is-active`).
Z `--szukaj` dodatkowo `lex_szukaj` (trasa ciężka, do 120 s) — do sprawdz.sh,
nie do strażnika co 30 min.

Użycie: sonda_mostu.py http://10.66.0.2:8014/mcp [--szukaj]
Kod wyjścia 0 = OK, 1 = błąd (treść na stderr). Python z .venv silnika (fastmcp).
"""
import asyncio
import json
import sys


def _dane(r):
    if getattr(r, "data", None) is not None:
        return r.data
    return json.loads(r.content[0].text)


async def main(url: str, szukaj: bool) -> int:
    from fastmcp import Client
    async with Client(url) as c:
        r = await c.call_tool("lex_artykul", {"akt": "kodeks cywilny", "numer": "415"},
                              timeout=15)
        d = _dane(r)
        if not isinstance(d, dict) or d.get("blad") or not (d.get("tekst") or d.get("oznaczenie")):
            print(f"{url}: lex_artykul bez treści: {str(d)[:200]}", file=sys.stderr)
            return 1
        print(f"{url} artykul: {d.get('oznaczenie')}")
        if szukaj:
            r = await c.call_tool("lex_szukaj", {"fraza": "rękojmia", "typ": "orzeczenie",
                                                 "limit": 2}, timeout=120)
            d = _dane(r)
            if not isinstance(d, dict) or d.get("blad") or not d.get("scalone"):
                print(f"{url}: lex_szukaj bez wyników: {str(d)[:200]}", file=sys.stderr)
                return 1
            print(f"{url} szukaj: {[x.get('sygnatura') for x in d['scalone']][:2]}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("użycie: sonda_mostu.py <url mcp> [--szukaj]")
    try:
        sys.exit(asyncio.run(main(sys.argv[1], "--szukaj" in sys.argv[2:])))
    except Exception as blad:  # most nieosiągalny, limit czasu, zły kształt
        print(f"{sys.argv[1]}: {type(blad).__name__}: {str(blad)[:200]}", file=sys.stderr)
        sys.exit(1)
