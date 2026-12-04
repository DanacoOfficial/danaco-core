# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Test integracyjny — pełny cykl sprawy przez żywą usługę MCP (HTTP+token)
z żywą bazą LEX. Odbiór końcowy: transport, token, teczka, etap pierwszy,
etap drugi z prawem z DANACO LEX, kontrole na żywych danych, wydanie.

Wykonanie (na danaco-system, z /opt/danaco/mcp-server):
    .venv/bin/python testy/test_integracyjny.py
Wymaga: usługa danaco-mcp aktywna; DANACO_LEX_API i DANACO_LEX_TOKEN w .env.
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
    sygnatura = "INT E2E 9/2026"

    async with streamablehttp_client("http://127.0.0.1:8760/mcp",
                                     headers=naglowki, timeout=180) as (r, w, _):
        async with ClientSession(r, w) as sesja:
            await sesja.initialize()

            async def w_(nazwa, **arg):
                wynik = await sesja.call_tool(nazwa, arg)
                return json.loads(wynik.content[0].text)

            def spr(opis, o, stan="wykonane", warunek=True):
                nonlocal bledy
                dobry = o.get("stan") == stan and warunek
                print(f"[{'OK ' if dobry else 'BLAD'}] {opis}"
                      + ("" if dobry else f" | {str(o)[:200]}"))
                if not dobry:
                    bledy += 1
                return o

            # ── Transport i środowisko ──────────────────────────────────
            srod = await w_("srodowisko")
            spr("transport HTTP+token; 69 narzędzi", srod,
                warunek=srod["wynik"]["narzedzia_lacznie"] == 69)

            # ── Etap pierwszy: teczka i tor ─────────────────────────────
            zal = spr("etap I: akta_zaloz", await w_(
                "akta_zaloz", sygnatura=sygnatura, strona="Integracja Test"))
            nr = zal["wynik"]["id"]
            spr("etap I: akta_tor (linia I, sąd próbny, konspekt)", await w_(
                "akta_tor", sprawa=nr, uzgodnienia={
                    "tryb_interakcji": "pelna-kontrola", "linia_procesowa": "I",
                    "sad_probny": True, "udzial_partnera": True,
                    "zakres_weryfikacji": "pełna", "budowa_konspektu": True,
                    "zakres_analizy": "pełne-akta",
                    "termin_reakcji": "2026-08-15", "klauzula_pilnosci": False}))
            spr("etap I: repertorium_wpisz (dekretacja)", await w_(
                "repertorium_wpisz", id_sprawy=nr, sygnatura=sygnatura,
                strona="Integracja Test", rodzaj_wpisu="dekretacja",
                tresc="Dekretacja — test integracyjny"))
            zarz = await w_("zloz_zarzadzenie", sprawa=nr, zarzadzenie={
                "kwalifikacja_biegu": {"postepowanie": "Linia I"},
                "termin_reakcji": {"termin": "2026-08-15",
                                   "klauzula": "bieg zwykły"},
                "polecenia": ["analiza akt", "analiza prawna", "strategia"]})
            spr("etap I: zarządzenie PDF na brandingu", zarz,
                warunek=str(zarz["wynik"]["sciezka"]).endswith(".pdf"))

            # ── Prawo z DANACO LEX (żywa baza) ──────────────────────────
            art = await w_("lex_artykul", akt="k.c.", jednostka="471")
            spr("LEX: art. 471 k.c. z rzeczywistym tekstem", art,
                warunek=art["wynik"]["znaleziono"] is True
                and len(art["wynik"]["tekst"]) > 50)
            orz = await w_("lex_orzecznictwo",
                           zapytanie="niewykonanie zobowiązania", liczba=3)
            trafienia = (orz.get("wynik") or {}).get("tekstowo") or []
            spr(f"LEX: orzecznictwo (trafień {len(trafienia)})", orz,
                warunek=len(trafienia) >= 1)
            sygn_orz = trafienia[0]["sygnatura"] if trafienia else ""

            # ── Etap drugi: destylaty do Mapy (z podstawą z LEX) ────────
            spr("etap II: I.5 podstawy prawne → Mapa (prowenancja LEX)",
                await w_("akta_zapisz_ustalenie", sprawa=nr,
                         sekcja="podstawy_prawne", tresc=[{
                             "akt": "k.c.", "jednostka": "art. 471",
                             "teza": art["wynik"]["tytul"],
                             "zrodlo": "DANACO LEX"}]))
            if sygn_orz:
                spr("etap II: przywołanie orzecznicze → Mapa (do wierności)",
                    await w_("akta_zapisz_ustalenie", sprawa=nr,
                             sekcja="podstawy_prawne", tresc=[{
                                 "sygnatura": sygn_orz,
                                 "teza": str(trafienia[0].get("teza", ""))[:200],
                                 "zrodlo": "DANACO LEX"}]))
            spr("etap II: I.6 zasadnicza linia → Mapa", await w_(
                "akta_zapisz_ustalenie", sprawa=nr, sekcja="zasadnicza_linia",
                dopisz=False, tresc={
                    "opis": "odpowiedzialność kontraktowa (art. 471 k.c.)",
                    "postać_podstawowa": "norma→fakt→skutek",
                    "zasób_argumentów": ["wezwanie bezskuteczne"],
                    "prognoza_wyniku": "korzystna",
                    "granice_ustępstw": "nie niżej 40 000 zł"}))

            # ── Kontrole na żywych danych (w tym Wierność przywołań/LEX) ─
            poch = await w_("kontrola_uruchom", sprawa=nr,
                            kontrola="Pochodzenie źródeł prawa")
            spr("kontrola Pochodzenie źródeł — pozytywna", poch,
                warunek=poch["wynik"]["wynik"] == "pozytywny")
            wier = await w_("kontrola_uruchom", sprawa=nr,
                            kontrola="Wierność przywołań")
            spr("kontrola Wierność przywołań — pozytywna na żywym LEX "
                "(przywołanie dosłowne z DANACO LEX musi być WIERNY)", wier,
                warunek=wier["wynik"].get("wynik") == "pozytywny")

            # ── Wydanie: pismo finalne + opracowania ────────────────────
            pismo = await w_("zloz_pismo_procesowe_pdf", sprawa=nr,
                             rodzaj="pozew", pismo={
                                 "tytul": "Pozew o zapłatę",
                                 "odbiorca": {"sad": "Sąd Rejonowy",
                                              "wydzial": "I Wydział Cywilny"},
                                 "strona_przeciwna": {"rola": "Pozwany",
                                                      "imie_nazwisko": "Dłużnik"},
                                 "petitum": ["zasądzenie 48 000 zł z odsetkami"],
                                 "uzasadnienie": [{"tytul": "Stan faktyczny",
                                                   "tresc": "Brak zapłaty."}]})
            spr("wydanie: pismo finalne (DOCX/PDF)", pismo)
            oprac = await w_("zloz_opracowania_sprawy", sprawa=nr)
            spr("wydanie: komplet opracowań sprawy", oprac,
                warunek=len(oprac["wynik"]["opracowania"]) == 4)
            spr("wydanie: Dziennik Korespondencji (wysyłka)", await w_(
                "dziennik_korespondencji_wpisz", kierunek="wysyłka",
                sygnatura=sygnatura, dokument="pozew (finalne)",
                nadawca_odbiorca="Sąd Rejonowy"))
            spr("wydanie: wpis końcowy Rejestru", await w_(
                "rejestr_sprawy_dopisz", sprawa=nr,
                czynnosc="Wydanie — zakończenie cyklu integracyjnego",
                wykonawca="senior-partner", wynik="pakiet wydany",
                narzedzia=["zloz_pismo_procesowe_pdf"]))
            wer = await w_("rejestr_sprawy_weryfikuj", sprawa=nr)
            spr("odbiór: Rejestr Sprawy prawidłowy", wer,
                warunek=wer["wynik"]["prawidlowy"] is True)

    print("\nWYNIK TESTU INTEGRACYJNEGO:",
          "WYKONANY W CAŁOŚCI" if not bledy else f"NIEPOWODZENIE ({bledy})")
    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(glowna()))
