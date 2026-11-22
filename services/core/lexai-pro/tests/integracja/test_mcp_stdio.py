# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Test integracyjny — serwer jako ŻYWY serwer MCP (transport stdio).
==================================================================

Uruchamia `serwer/server.py` jako osobny proces i łączy się z nim realnym
klientem MCP (handshake `initialize`, `tools/list`, `tools/call`) — dokładnie tak,
jak zrobi to Claude Code przy ładowaniu wtyczki. Weryfikuje protokół, katalog
narzędzi oraz jednolity kontrakt wyniku: odpowiedz {ok, dane, wersja, ostrzezenia}
w kanale `content` (tekst JSON), bez częściowego `structuredContent`.

Nie wymaga bazy lex.db — narzędzia `lex_*` degradują łagodnie (ok=False), co test
akceptuje. Pozostałe narzędzia są deterministyczne (ok=True).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

KORZEN = Path(__file__).resolve().parents[2]

anyio = pytest.importorskip("anyio")
mcp_mod = pytest.importorskip("mcp")


async def _przebieg():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    params = StdioServerParameters(
        command=sys.executable, args=["serwer/server.py"],
        cwd=str(KORZEN), env=env)

    wyniki = {}
    with anyio.fail_after(120):
      async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as sesja:
            info = await sesja.initialize()
            wyniki["serwer"] = info.serverInfo.name

            lista = await sesja.list_tools()
            nazwy = {t.name for t in lista.tools}
            wyniki["liczba_narzedzi"] = len(nazwy)

            proby = {
                "srodowisko": {},
                "terminy_rachunek": {"rodzaj_pisma": "apelacja",
                                     "rodzaj_postepowania": "cywilny",
                                     "data_zdarzenia": "2026-04-15"},
                "koszty_oplata_cywilna": {"wartosc_pln": 100000},
                "kontrola_uruchom": {"idx": {}},
                "lex_szukaj": {"fraza": "oszustwo"},
            }
            wyniki["wywolania"] = {}
            for nazwa, arg in proby.items():
                if nazwa not in nazwy:
                    continue
                res = await sesja.call_tool(nazwa, arg)
                tekst = res.content[0].text if res.content else ""
                if res.isError:
                    # Błąd na poziomie protokołu (np. walidacja wejścia) — nie odpowiedz.
                    wyniki["wywolania"][nazwa] = {
                        "ok": None, "ma_wersje": False, "structured": False,
                        "isError": True, "tekst": tekst[:200]}
                    continue
                odpowiedz = json.loads(tekst)
                wyniki["wywolania"][nazwa] = {
                    "ok": odpowiedz.get("ok"),
                    "ma_wersje": "wersja" in odpowiedz,
                    "structured": res.structuredContent is not None,
                    "isError": False,
                }
    return wyniki


@pytest.fixture(scope="module")
def wyniki_serwera():
    if not (KORZEN / "serwer" / "server.py").exists():
        pytest.skip("brak serwer/server.py")
    try:
        return anyio.run(_przebieg)
    except TimeoutError:
        pytest.fail("serwer MCP nie odpowiedział w limicie czasu (120 s)")


def test_handshake_i_nazwa_serwera(wyniki_serwera):
    assert wyniki_serwera["serwer"] == "danaco-core-lexai-pro"


def test_katalog_narzedzi_kompletny(wyniki_serwera):
    # Rdzeń + sześć domen — co najmniej kilkadziesiąt narzędzi.
    assert wyniki_serwera["liczba_narzedzi"] >= 60


def test_narzedzia_deterministyczne_ok(wyniki_serwera):
    w = wyniki_serwera["wywolania"]
    for nazwa in ("srodowisko", "terminy_rachunek", "koszty_oplata_cywilna",
                  "kontrola_uruchom"):
        assert nazwa in w, f"brak wywołania {nazwa}"
        assert w[nazwa]["ok"] is True, f"{nazwa}: oczekiwano ok=True"
        assert w[nazwa]["ma_wersje"], f"{nazwa}: odpowiedz bez pola wersja"


def test_jednolity_kontrakt_bez_structured_content(wyniki_serwera):
    # Kontrakt wyniku: odpowiedz w `content` (tekst), structuredContent nieużywane
    # — jednolicie dla wszystkich narzędzi (przewidywalny odczyt po stronie klienta).
    for nazwa, w in wyniki_serwera["wywolania"].items():
        assert w["structured"] is False, f"{nazwa}: nieoczekiwany structuredContent"


def test_lex_degraduje_lagodnie_bez_bazy(wyniki_serwera):
    # Bez lex.db narzędzia lex_* zwracają poprawną odpowiedź błędu (nie wywrót);
    # z bazą — ok=True. Test akceptuje obie postaci, żąda tylko poprawnej odpowiedzi.
    w = wyniki_serwera["wywolania"].get("lex_szukaj")
    if w is None:
        pytest.skip("lex_szukaj poza katalogiem")
    assert w["ok"] in (True, False)
    assert w["ma_wersje"]
