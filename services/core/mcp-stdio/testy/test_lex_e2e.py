# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Test E2E rodziny lex — przez usługę MCP (HTTP+token) do API LEX
na łączu prywatnym. Wykonanie na danaco-system, z katalogu
/opt/danaco/mcp-server: .venv/bin/python testy/test_lex_e2e.py
"""
from __future__ import annotations

import asyncio
import json
import sys

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


async def glowna() -> int:
    srodowisko = dict(l.split("=", 1) for l in open(".env").read().split()
                      if "=" in l)
    naglowki = {"Authorization": f"Bearer {srodowisko['DANACO_MCP_TOKEN']}"}
    bledy = 0

    async with streamablehttp_client("http://127.0.0.1:8760/mcp",
                                     headers=naglowki, timeout=180) as (r, w, _):
        async with ClientSession(r, w) as sesja:
            await sesja.initialize()

            async def wywolaj(nazwa: str, **argumenty):
                wynik = await sesja.call_tool(nazwa, argumenty)
                return json.loads(wynik.content[0].text)

            def sprawdz(opis: str, odpowiedz: dict, warunek: bool = True):
                nonlocal bledy
                dobry = odpowiedz.get("stan") == "wykonane" and warunek
                print(f"[{'OK ' if dobry else 'BLAD'}] {opis}"
                      + ("" if dobry else f" | {str(odpowiedz)[:200]}"))
                if not dobry:
                    bledy += 1
                return odpowiedz

            artykul = await wywolaj("lex_artykul", akt="k.c.",
                                    jednostka="118")
            tresc = (artykul.get("wynik") or {})
            sprawdz("lex_artykul k.c. 118 (normalizacja, rzeczywisty tekst)",
                    artykul, warunek=tresc.get("znaleziono") is True
                    and "przedawnienia" in str(tresc.get("tytul", "")).lower())

            szukanie = await wywolaj("lex_szukaj",
                                     zapytanie="przedawnienie roszczeń "
                                               "okresowych",
                                     zakres="orzeczenia", liczba=3)
            trafienia = (szukanie.get("wynik") or {}).get("tekstowo") or []
            sprawdz(f"lex_szukaj (orzeczenia): trafień={len(trafienia)}",
                    szukanie, warunek=len(trafienia) >= 1
                    and trafienia[0].get("sygnatura"))

            orzecznictwo = await wywolaj("lex_orzecznictwo",
                                         zapytanie="niewykonanie "
                                                   "zobowiązania", liczba=3)
            sprawdz("lex_orzecznictwo (wyszukiwanie orzeczeń)", orzecznictwo,
                    warunek=orzecznictwo.get("stan") in
                    ("wykonane", "zapowiedz"))

            komentarz = await wywolaj("lex_komentarz", akt="k.c.",
                                      jednostka="118")
            sprawdz("lex_komentarz k.c. 118", komentarz)

            sygnatura = (trafienia[0]["sygnatura"] if trafienia
                         else "III AUa 71/13")
            prowenancja = await wywolaj("lex_prowenancja_orzeczenia",
                                        sygnatura=sygnatura)
            sprawdz(f"lex_prowenancja_orzeczenia ({sygnatura})", prowenancja,
                    warunek=(prowenancja.get("wynik") or {}).get(
                        "znaleziono") is True)

            teza = str(trafienia[0].get("teza", ""))[:200] if trafienia else ""
            wiernosc = await wywolaj("lex_wiernosc_cytatu",
                                     sygnatura=sygnatura,
                                     teza=teza or "związanie sądu decyzją")
            sprawdz(f"lex_wiernosc_cytatu ({sygnatura})", wiernosc)

            manifest = await wywolaj("lex_manifest")
            sprawdz("lex_manifest", manifest)

            aktualnosc = await wywolaj("lex_aktualnosc", akt="k.c.",
                                       jednostka="118", data="2026-07-13")
            sprawdz("lex_aktualnosc k.c. 118", aktualnosc)

            stan = await wywolaj("lex_stan")
            baza = ((stan.get("wynik") or {}).get("stan") or {}).get(
                "stan_bazy") or {}
            sprawdz(f"lex_stan (orzeczenia w bazie: "
                    f"{baza.get('orzeczenia', '?')})", stan,
                    warunek=int(baza.get("orzeczenia") or 0) > 800000)

    print("\nWYNIK TESTU LEX E2E:",
          "WYKONANY W CAŁOŚCI" if not bledy else f"NIEPOWODZENIE ({bledy})")
    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(glowna()))
