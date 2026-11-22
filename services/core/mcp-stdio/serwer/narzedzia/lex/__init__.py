# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rodzina lex (12 narzędzi) — pośrednik do DANACO LEX na danaco-data.

Kolekcja źródeł prawa dostępna wyłącznie z danaco-system przez łącze
prywatne (WireGuard). Adres API w zmiennej środowiskowej DANACO_LEX_API
(np. http://10.66.0.2:8761), uwierzytelnienie wspólnym sekretem
DANACO_LEX_TOKEN (nagłówek X-Danaco-Lex-Token).

Gdy DANACO_LEX_API jest ustawione (LEX włączony — etap 6), narzędzia
wykonują rzeczywiste zapytania do kolekcji. Gdy adres nie jest ustawiony
(np. przed włączeniem LEX albo przy niedostępnym łączu), narzędzia
zwracają stan „zapowiedz" ze wskazaniem przyczyny.

Objęte testem E2E (9 z 12): lex_stan, lex_szukaj, lex_orzecznictwo,
lex_artykul, lex_komentarz, lex_aktualnosc, lex_prowenancja_orzeczenia,
lex_wiernosc_cytatu, lex_manifest. Backend gotowy, poza testem E2E
(3 z 12): lex_pakiet, lex_synchronizacja_diff, lex_eksport.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from serwer.modul_glowny.kontrakt_odpowiedzi import (narzedzie, wykonane,
                                                     zapowiedz)

PRZYCZYNA_ZAPOWIEDZI = ("DANACO LEX w aktualizacji i wektoryzacji — "
                        "narzędzie zostanie włączone po zakończeniu procesu "
                        "(etap 6 planu budowy)")


def _adres_api() -> str:
    return os.environ.get("DANACO_LEX_API", "").rstrip("/")


def _zapytaj(sciezka: str, dane: dict | None = None, czas: int = 60):
    adres = _adres_api()
    if not adres:
        return None
    naglowki = {"Content-Type": "application/json"}
    token = os.environ.get("DANACO_LEX_TOKEN", "")
    if token:
        naglowki["X-Danaco-Lex-Token"] = token
    zadanie = urllib.request.Request(
        f"{adres}{sciezka}",
        data=json.dumps(dane or {}).encode() if dane is not None else None,
        headers=naglowki,
        method="POST" if dane is not None else "GET")
    with urllib.request.urlopen(zadanie, timeout=czas) as odpowiedz:
        return json.loads(odpowiedz.read().decode())


def _posrednik(nazwa: str, sciezka: str, dane: dict) -> dict:
    """Przekazanie zapytania do API LEX; bez adresu — stan zapowiedzi."""
    if not _adres_api():
        return zapowiedz(nazwa, PRZYCZYNA_ZAPOWIEDZI)
    try:
        return wykonane(nazwa, _zapytaj(sciezka, dane))
    except (urllib.error.URLError, TimeoutError) as blad:
        return zapowiedz(nazwa, f"API LEX nieosiągalne przez łącze prywatne: "
                                f"{blad}")


def zarejestruj(mcp) -> None:

    @narzedzie(mcp, rodzina="lex", tryb="odczyt",
               opis="Stan DANACO LEX: konfiguracja łącza prywatnego, "
                    "osiągalność API, stan kolekcji.")
    def lex_stan() -> dict:
        adres = _adres_api()
        if not adres:
            return zapowiedz("lex_stan", PRZYCZYNA_ZAPOWIEDZI, wynik={
                "adres_api": None,
                "lacze_prywatne": "wg0 — 10.66.0.1 ↔ 10.66.0.2",
                "wskazowka": "po włączeniu LEX ustawić DANACO_LEX_API "
                             "w pliku .env usługi"})
        try:
            stan = _zapytaj("/stan", czas=150)
            return wykonane("lex_stan", {"adres_api": adres, "stan": stan})
        except (urllib.error.URLError, TimeoutError) as blad:
            return zapowiedz("lex_stan",
                             f"API LEX nieosiągalne: {blad}",
                             wynik={"adres_api": adres})

    @narzedzie(mcp, rodzina="lex", tryb="odczyt",
               opis="Wyszukiwanie w kolekcji źródeł prawa: dokładne, "
                    "morfologiczne i znaczeniowe.")
    def lex_szukaj(zapytanie: str, zakres: str = "wszystko",
                   liczba: int = 10) -> dict:
        return _posrednik("lex_szukaj", "/szukaj",
                          {"zapytanie": zapytanie, "zakres": zakres,
                           "liczba": liczba})

    @narzedzie(mcp, rodzina="lex", tryb="odczyt",
               opis="Treść artykułu aktu prawnego (np. k.c. art. 118) "
                    "z metryką obowiązywania.")
    def lex_artykul(akt: str, jednostka: str) -> dict:
        return _posrednik("lex_artykul", "/artykul",
                          {"akt": akt, "jednostka": jednostka})

    @narzedzie(mcp, rodzina="lex", tryb="odczyt",
               opis="Orzecznictwo do zagadnienia albo przepisu: wykaz "
                    "orzeczeń z tezami i sygnaturami.")
    def lex_orzecznictwo(zapytanie: str, liczba: int = 10) -> dict:
        return _posrednik("lex_orzecznictwo", "/orzecznictwo",
                          {"zapytanie": zapytanie, "liczba": liczba})

    @narzedzie(mcp, rodzina="lex", tryb="odczyt",
               opis="Komentarz doktrynalny do przepisu.")
    def lex_komentarz(akt: str, jednostka: str) -> dict:
        return _posrednik("lex_komentarz", "/komentarz",
                          {"akt": akt, "jednostka": jednostka})

    @narzedzie(mcp, rodzina="lex", tryb="odczyt",
               opis="Aktualność przepisu: obowiązywanie w wskazanej dacie "
                    "(prawo właściwe czasowo).")
    def lex_aktualnosc(akt: str, jednostka: str, data: str) -> dict:
        return _posrednik("lex_aktualnosc", "/aktualnosc",
                          {"akt": akt, "jednostka": jednostka, "data": data})

    @narzedzie(mcp, rodzina="lex", tryb="odczyt",
               opis="Prowenancja orzeczenia: pochodzenie, publikator, "
                    "powiązane przepisy — ślad do kontroli Pochodzenia "
                    "źródeł prawa.")
    def lex_prowenancja_orzeczenia(sygnatura: str) -> dict:
        return _posrednik("lex_prowenancja_orzeczenia", "/prowenancja",
                          {"sygnatura": sygnatura})

    @narzedzie(mcp, rodzina="lex", tryb="odczyt",
               opis="Wierność cytatu: zgodność przywołanej tezy z treścią "
                    "orzeczenia w kolekcji (kontrola Wierność przywołań).")
    def lex_wiernosc_cytatu(sygnatura: str, teza: str) -> dict:
        return _posrednik("lex_wiernosc_cytatu", "/wiernosc",
                          {"sygnatura": sygnatura, "teza": teza})

    @narzedzie(mcp, rodzina="lex", tryb="odczyt",
               opis="Pakiet źródeł do zagadnienia: przepisy, orzeczenia "
                    "i komentarze w jednym zestawieniu.")
    def lex_pakiet(zagadnienie: str) -> dict:
        return _posrednik("lex_pakiet", "/pakiet",
                          {"zagadnienie": zagadnienie})

    @narzedzie(mcp, rodzina="lex", tryb="odczyt",
               opis="Manifest kolekcji: liczba aktów, orzeczeń, komentarzy, "
                    "data ostatniej aktualizacji.")
    def lex_manifest() -> dict:
        return _posrednik("lex_manifest", "/manifest", {})

    @narzedzie(mcp, rodzina="lex", tryb="odczyt",
               opis="Różnica synchronizacji: zmiany kolekcji od wskazanej "
                    "daty (nowe akty, zmienione jednostki).")
    def lex_synchronizacja_diff(od_daty: str) -> dict:
        return _posrednik("lex_synchronizacja_diff", "/synchronizacja",
                          {"od_daty": od_daty})

    @narzedzie(mcp, rodzina="lex", tryb="zapis",
               opis="Eksport materiału z kolekcji do teczki sprawy "
                    "(podfolder lex/).")
    def lex_eksport(sprawa: str, sygnatura_lub_akt: str) -> dict:
        return _posrednik("lex_eksport", "/eksport",
                          {"sprawa": sprawa,
                           "wskazanie": sygnatura_lub_akt})
