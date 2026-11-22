# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""API LEX — udostępnienie kolekcji źródeł prawa DANACO LEX w sieci prywatnej.

Nasłuch WYŁĄCZNIE na adresie łącza prywatnego (danaco-data, 10.66.0.2).
Warstwa cienka nad silnikiem /srv/danaco/baza-lex/dane (LexNavigator — połączenie
z bazą wyłącznie do odczytu; bezpieczne równolegle z importem w trybie WAL).

Od 05.09.2026 (konsolidacja) to JEDYNY proces na danaco-data trzymający indeks
wyszukiwania w pamięci (faiss + magazyn wektorów + ONNX, ~4,7 GB). Klienci:
  • serwer MCP Danaco LexAI Pro na danaco-system (token systemowy),
  • lex-web (witryna, 10.66.0.2:8770) — klient_lex_api.KlientLexApi,
  • mosty MCP most_lex.py: most-pp (8012), most-ekancelaria (8013), most-witryna (8014),
  • most_przepisy.py silnika e-kancelarii (klucz B2B `e-kancelaria-przepisy`),
  • klucze B2B z tabeli lex_api_klucze (limit dzienny).
Trasy dla cienkich klientów: POST /szukaj_pakiet (komplet limitów; `typy` =
tylko żądane sekcje, pozostałe puste — 2.3, 05.09.2026), POST /orzeczenie
(sygnatura|id, stronicowanie). Bramka współbieżności tras ciężkich:
DANACO_LEX_ROWNOLEGLE (domyślnie 4), 503 po DANACO_LEX_BRAMKA_CZEKAJ_S (30 s).
Połączenie SQLite wątku żądania jest zamykane w Obsluga.finish() (dawny wyciek fd).

Naprawy po audycie 05.09.2026 (etap 1): GET /zdrowie (tania kontrola procesu,
bez bazy), kody HTTP 400/404/413 rozdzielone (klasy BladWejscia/NieznanaSciezka),
sufit Content-Length 64 KB, limity długości pól, 503 + Retry-After w czasie
rozgrzewki dla tras ciężkich, BrokenPipe/ConnectionReset tylko w dzienniku.
Etap 2 (2.3): pole `typy` w /szukaj_pakiet. Etap 4: limit gniazda 60 s i
sufit wątków (503 powyżej DANACO_LEX_MAKS_WATKOW), słownik aliasów aktów
odświeżany co DANACO_LEX_ALIASY_TTL_S, jedna tabela zakresów z lex_wspolne
(/szukaj: nieznany zakres i `linie` → 400), drugi token tylko-odczyt
DANACO_LEX_TOKEN_ODCZYT (wszystko poza /subskrypcje) dla lex-web i mostów.
Krok 2 nazw aktów (05.09.2026): rekordy przepisów i komentarzy niosą pola
akt (pełna nazwa), jednostka, cytat, publikator i _id_wewnetrzny (skrót —
tylko do ponownego wywołania), obok dotychczasowych akt_skrot/oznaczenie/
kodeks (klient e-kancelarii); /aktualnosc: metryka_aktu.nazwa; słownik
aktów przyjmuje pełne nazwy dowolnej długości (lex_nazwy.slownik_rozpoznawania).
Trasy lekkie (/artykul, /komentarz, /aktualnosc, /eksport, /orzeczenie,
/prowenancja) NIE przechodzą przez bramkę ani rozgrzewkę — odpowiadają w ms
także przy nasyconej bramce (szybka ścieżka e-kancelarii, 4.1).

Zmienne środowiskowe:
    DANACO_LEX_DB     — ścieżka lex.db (domyślnie /srv/danaco/baza-lex/dane/lex.db)
    DANACO_LEX_ADRES  — adres nasłuchu (domyślnie 10.66.0.2)
    DANACO_LEX_PORT   — port nasłuchu (domyślnie 8761)
    DANACO_LEX_SILNIK — katalog silnika (domyślnie /srv/danaco/baza-lex/dane)
    DANACO_LEX_MAKS_CIALO_B — sufit ciała żądania w bajtach (domyślnie 65536)
    DANACO_LEX_TOKEN        — token pełny (wymagany); DANACO_LEX_TOKEN_ODCZYT —
                              token tylko-odczyt (opcjonalny, bez /subskrypcje)
    DANACO_LEX_MAKS_WATKOW  — sufit równoczesnych żądań (domyślnie 64 → 503)
    DANACO_LEX_GNIAZDO_S    — limit czasu gniazda na odczyt/zapis (domyślnie 60)
    DANACO_LEX_ALIASY_TTL_S — ważność słownika aliasów aktów (domyślnie 3600)

Etap 5 audytu bazy (1.7, 05.09.2026): filtry orzecznictwa `sad_typ`,
`rodzaj`, `rok_od`/`rok_do` (aliasy `data_od`/`data_do`) i stronicowanie `od`
w /szukaj, /orzecznictwo i /szukaj_pakiet — odsiew PO fuzji, w warstwie API
(silnik lex_query.py nietknięty); pole `przypis` (gotowa postać do cytowania)
przy orzeczeniach i przepisach; GET /openapi (także /openapi.json,
/dokumentacja) z opisem kontraktu; /aktualnosc z polem `data` niesie blok
`brzmienie_na_dzien` (lex_wersje). Wszystko DOPISANE — bez pól filtrów
odpowiedzi mają kształt sprzed zmiany.

Kontrakt 1.8 (07.09.2026, W-25 i W-21): `jednostka` w każdym zapisie
(„art. 415", „Art. 415", „52 § 1 pkt 1") z polami jednostka_zapytana /
jednostka_numer / czlony / fragment; /aktualnosc przed najstarszą znaną
wersją oddaje najstarsze brzmienie z zastrzezeniem zamiast „nie znaleziono";
`liczba_wszystkich` liczone w SQL z filtrami w zapytaniu; bufor wyników
w procesie (z_bufora, bufor_wiek_s, liczniki w /zdrowie); puste zapytanie
i zapytanie z samych wyrazów pospolitych odrzucane na wejściu (400).

Uruchomienie produkcyjne: usługa systemd danaco-lex-api.service.
"""
from __future__ import annotations

import contextlib
import hashlib
import hmac
import json
import os
import re
import sqlite3
import sys
import threading
import time
from collections import OrderedDict
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bezpieczna_odpowiedz import zamaskuj_blad  # noqa: E402

KATALOG_SILNIKA = os.environ.get("DANACO_LEX_SILNIK", "/srv/danaco/baza-lex/dane")
sys.path.insert(0, KATALOG_SILNIKA)

from lex_pisarz import Pisarz    # jeden pisarz do bazy (rygiel na sekcję)
from lex_query import LexNavigator  # noqa: E402
import lex_nazwy  # noqa: E402  (pełne nazwy aktów — krok 2, 05.09.2026)
import lex_aktualnosc  # noqa: E402
import lex_prog_trafnosci  # noqa: E402  (próg listy — zzzqqqxxx, 05.09.2026)
from lex_wspolne import (TYPY_PAKIETU, TYPY_SZUKAJ, NAZWY_ZAKRESOW,  # noqa: E402
                         typ_zakresu, bez_diakrytykow,
                         parsuj_odwolanie_kanon)

SCIEZKA_BAZY = os.environ.get("DANACO_LEX_DB",
                              str(Path(KATALOG_SILNIKA) / "lex.db"))

# ── nawigator: JEDEN NA PROCES (poprawka 1.1) ─────────────────────────────
# Było: `threading.local()`. `ThreadingHTTPServer` zakłada NOWY WĄTEK na każde
# żądanie HTTP, więc bufor wątkowy nie trafiał NIGDY — każde żądanie budowało
# nawigator od zera, a wraz z nim wczytywało indeks faiss IVF-PQ (1,6 GB pliku,
# ~3 GB w pamięci) i magazyn wektorów typów rzadkich. Zmierzone przed poprawką:
# 13,4–14,7 s na żądanie /szukaj, z czego ponad 96% to samo ładowanie indeksu.
# Jest: jedna instancja na proces. Nawigator jest do tego przystosowany —
# połączenia SQLite trzyma per wątek (`threading.local` wewnątrz LexNavigator),
# a zasoby ciężkie warstwy znaczeniowej leżą w buforach procesu (lex_hybryda).
_nawigator_rygiel = threading.Lock()
_nawigator: LexNavigator | None = None


def nawigator() -> LexNavigator:
    global _nawigator
    n = _nawigator
    if n is None:
        with _nawigator_rygiel:
            if _nawigator is None:
                _nawigator = LexNavigator(SCIEZKA_BAZY)
            n = _nawigator
    return n

# Nazwy zakresów/sekcji (orzeczenia/orzecznictwo/przepisy/artykuly/komentarze/
# linie) → typ silnika: jedna tabela lex_wspolne.ZAKRESY, wspólna z mostami
# MCP i lex-web (4.4, 05.09.2026) — tu wyłącznie `typ_zakresu()`.

# ── bramka współbieżności tras ciężkich (konsolidacja 05.09.2026) ─────────
# Po konsolidacji cały ruch wektorowy witryny, mostów MCP i e-kancelarii
# zbiega do TEGO procesu. Każde wyszukiwanie alokuje tymczasowe tablice;
# bramka ogranicza szczyt pamięci pod MemoryMax jednostki. Żądanie czeka
# najwyżej BRAMKA_CZEKAJ_S, potem 503 (klient ponawia lub degraduje).
_ROWNOLEGLE = max(1, int(os.environ.get("DANACO_LEX_ROWNOLEGLE", "4")))
_BRAMKA = threading.BoundedSemaphore(_ROWNOLEGLE)
BRAMKA_CZEKAJ_S = float(os.environ.get("DANACO_LEX_BRAMKA_CZEKAJ_S", "30"))
TRASY_CIEZKIE = frozenset({"/szukaj", "/szukaj_pakiet", "/orzecznictwo",
                           "/pakiet", "/wiernosc",
                           "/narzedzie_szukaj"})   # woła silnik → bramka
# Narzędzie z parametrami (05.09.2026). `/akt_spis` i `/akt_nawigacja` to
# odczyty po indeksie `ix_art_akt_poz` — szybka ścieżka, bez bramki.
TRASY_NARZEDZIA = frozenset({"/narzedzie_szukaj", "/akt_spis",
                             "/akt_nawigacja"})
# Pozostałe trasy POST (/artykul, /komentarz, /aktualnosc, /eksport, /orzeczenie,
# /prowenancja, /manifest, /synchronizacja) to szybka ścieżka: odczyt po kluczu
# bez bramki i bez czekania na rozgrzewkę (4.1 — most_przepisy e-kancelarii).

# ── sufit wątków obsługi (4.2, 05.09.2026) ─────────────────────────────────
# ThreadingHTTPServer zakłada wątek na połączenie bez górnego limitu; klienci
# mogą wystawić łącznie ≥148 równoległych żądań (audyt stabilności rozdz. 4).
# Powyżej DANACO_LEX_MAKS_WATKOW żądanie dostaje od razu 503 + Retry-After
# (bez czytania ciała); /zdrowie nie jest liczone, żeby monitoring widział stan.
_MAKS_WATKOW = max(1, int(os.environ.get("DANACO_LEX_MAKS_WATKOW", "64")))
_GNIAZDO_S = float(os.environ.get("DANACO_LEX_GNIAZDO_S", "60"))
_watki_rygiel = threading.Lock()
_watki_aktywne = 0


def _zajmij_watek() -> bool:
    global _watki_aktywne
    with _watki_rygiel:
        if _watki_aktywne >= _MAKS_WATKOW:
            return False
        _watki_aktywne += 1
        return True


def _zwolnij_watek() -> None:
    global _watki_aktywne
    with _watki_rygiel:
        _watki_aktywne -= 1


class Przeciazenie(Exception):
    """Bramka współbieżności pełna dłużej niż BRAMKA_CZEKAJ_S."""


class Rozgrzewka(Exception):
    """Trasa ciężka wywołana, zanim rozgrzewka zbudowała indeks (503 + Retry-After)."""


class NieznanaSciezka(Exception):
    """Ścieżka bez obsługi — jedyny powód odpowiedzi 404 w do_POST."""


class BladWejscia(ValueError):
    """Kontrolowany błąd danych wejściowych (400) — komunikat bez tekstu
    wyjątku Pythona; klient dostaje wyłącznie treść z tej klasy."""


class ZaDuzeCialo(Exception):
    """Content-Length ponad MAKS_CIALO_B (413) — ciało nie jest czytane."""

    def __init__(self, dlugosc: int):
        super().__init__(dlugosc)
        self.dlugosc = dlugosc


# ── stan procesu dla /zdrowie i rozgrzewki (naprawy 05.09.2026, etap 1) ───
# `_rozgrzany` ustawia wyłącznie rozgrzej() na końcu (także po nieudanej
# rozgrzewce — wtedy indeks zbuduje się przy pierwszym żądaniu, jak dawniej).
# Do tej chwili trasy ciężkie odpowiadają 503 + Retry-After zamiast wisieć na
# ryglu zasobów lex_hybryda do końca ładowania (klienci mają limit 60 s,
# rozgrzewka trwa 80–100 s — każde takie żądanie i tak przepadało).
_START_PROCESU = time.time()
_rozgrzany = False
_rozgrzewka_s: float | None = None                 # czas rozgrzewki po zakończeniu
_ROZGRZEWKA_RETRY_AFTER_S = 60
_liczniki_rygiel = threading.Lock()
_liczniki = {"503": 0, "503_ostatnie": None, "503_powod": None,
             "400": 0, "413": 0, "500": 0, "zerwane": 0}


def _zlicz(kod: str, powod: str | None = None) -> None:
    with _liczniki_rygiel:
        _liczniki[kod] = _liczniki.get(kod, 0) + 1
        if kod == "503":
            _liczniki["503_ostatnie"] = datetime.now(STREFA_PL).isoformat(
                timespec="seconds")
            _liczniki["503_powod"] = powod


def _liczba_fd() -> int | None:
    try:
        return len(os.listdir("/proc/self/fd"))
    except OSError:
        return None


def _stan_ekspansji() -> dict | None:
    """Obraz mostu ekspansji zapytań dla /zdrowie (wada W-45, naprawa
    08.09.2026). Bez tego licznika nie da się z zewnątrz odróżnić „ekspansja
    działa" od „bezpiecznik ją wyciszył i nikt tego nie widzi". Nie dotyka
    robotników i nie rzuca: przy wyłączonej ekspansji oddaje None."""
    try:
        import lex_ekspansja_most                        # noqa: PLC0415
        return lex_ekspansja_most.stan()
    except Exception:
        return None


def zdrowie() -> dict:
    """Tania kontrola procesu — BEZ dotykania bazy ani nawigatora, żeby
    odpowiadała w milisekundy także podczas rozgrzewki i pod obciążeniem."""
    wolne = getattr(_BRAMKA, "_value", None)
    with _liczniki_rygiel:
        liczniki = dict(_liczniki)
    b = _stan_bufor
    return {
        "ok": True,
        "wersja": Obsluga.server_version,
        "pid": os.getpid(),
        "czas_pracy_s": round(time.time() - _START_PROCESU, 1),
        "nawigator_gotowy": _nawigator is not None,
        "rozgrzewka_trwa": not _rozgrzany,
        "rozgrzewka_s": _rozgrzewka_s,
        "gotowy": _rozgrzany,
        "fd": _liczba_fd(),
        "watki": threading.active_count(),
        "watki_aktywne": _watki_aktywne,
        "watki_maks": _MAKS_WATKOW,
        "token_odczyt": bool(os.environ.get("DANACO_LEX_TOKEN_ODCZYT", "")),
        "slownik_wiek_s": (round(time.time() - _slownik_czas)
                           if _slownik_aktow is not None else None),
        "bramka_rownolegle": _ROWNOLEGLE,
        "bramka_wolne": wolne,
        "stan_bufor_wiek_s": (round(time.time() - b[0]) if b else None),
        # ZMIANA 07.09.2026 (W-25): bufor wyników wyszukiwania — bez licznika
        # nie da się dowieść, że działa (audyt żąda pomiaru, nie deklaracji).
        "bufor_wynikow": {"pozycji": len(_bufor_wynikow),
                          "ttl_s": BUFOR_TTL_S, **_bufor_liczniki},
        "ekspansja": _stan_ekspansji(),
        "liczniki": liczniki,
        "czas": datetime.now(STREFA_PL).isoformat(timespec="seconds"),
    }


# ── walidacja wejścia (naprawy 05.09.2026, etap 1: 400 zamiast 404/500) ───
MAKS_CIALO_B = int(os.environ.get("DANACO_LEX_MAKS_CIALO_B", str(64 * 1024)))
LIMITY_POL = {"zapytanie": 2000, "zagadnienie": 2000, "teza": 5000,
              "sygnatura": 200, "akt": 100, "jednostka": 50,
              "wskazanie": 300, "zakres": 30}


def _tekst(dane: dict, pole: str, wymagane: bool = True,
           domyslne: str | None = "", dozwol_none: bool = False):
    """Pole tekstowe z limitem długości. Brak pola wymaganego → KeyError
    (400 „brak wymaganego pola"), jawne null w polu wymaganym → BladWejscia,
    chyba że dozwol_none (e-kancelaria woła /aktualnosc z "jednostka": null
    po samą metrykę aktu — zachowanie sprzed naprawy); zły typ lub za
    długie → BladWejscia (400)."""
    if pole not in dane:
        if wymagane:
            raise KeyError(pole)
        return domyslne
    wartosc = dane[pole]
    if wartosc is None:
        if dozwol_none or not wymagane:
            return domyslne if not dozwol_none else None
        raise BladWejscia(f"pole '{pole}' nie może być puste")
    if not isinstance(wartosc, str):
        raise BladWejscia(f"pole '{pole}' musi być tekstem")
    maks = LIMITY_POL.get(pole, 2000)
    if len(wartosc) > maks:
        raise BladWejscia(f"pole '{pole}' jest za długie (najwyżej {maks} znaków)")
    return wartosc


# ZMIANA 07.09.2026 (W-21): pomiar 20:22 — puste zapytanie dawało 200 i listę
# przypadkowych trafień (0,35 s), same spacje 0,05 s, same wyrazy pospolite
# 2,24 s. Odrzucamy wejście z powodem, zanim pójdzie do silnika. Budowa
# zapytania z frazy przyjętej należy do lex_query.py — kopii tamtego tu nie ma.
_RE_TOKEN_FRAZY = re.compile(r"[0-9a-ząćęłńóśźż]+", re.IGNORECASE)
_SLOWA_POSPOLITE = frozenset("""
a albo ale ani az aż bo by byc być co czy dla do gdy gdyz gdyż i ich ile im
iz iż ja jak jako je jego jej jest jeszcze juz już kto ktora która ktore które
ktory który lub ma na nad nie niz niż o od oraz po pod ponad przed przez przy
raz sie się tak te tego tej ten to tu tylko tym w we z za ze ze ze zeby żeby
zas zaś ktorych których jednak lecz""".split())


def _fraza(dane: dict, pole: str = "zapytanie") -> str:
    """Fraza wyszukiwania z bramką wejścia: puste pole, same spacje i sama
    interpunkcja albo wyłącznie wyrazy pospolite → 400 z powodem."""
    surowa = _tekst(dane, pole)
    if not str(surowa).strip():
        raise BladWejscia(
            f"pole '{pole}' jest puste — podaj frazę do wyszukania "
            "(zagadnienie, nazwę instytucji prawnej, sygnaturę albo przepis)")
    tokeny = _RE_TOKEN_FRAZY.findall(surowa.lower())
    tresciwe = [t for t in tokeny
                if len(t) > 1 and bez_diakrytykow(t) not in _SLOWA_POSPOLITE]
    if not tresciwe:
        raise BladWejscia(
            f"pole '{pole}' nie niesie słowa wyszukiwania — same wyrazy "
            "pospolite albo znaki interpunkcyjne; podaj zagadnienie, nazwę "
            "instytucji prawnej, sygnaturę albo przepis")
    return surowa


def _typy(dane: dict) -> tuple[str, ...] | None:
    """Pole `typy` w /szukaj_pakiet (2.3, 05.09.2026): lista nazw sekcji
    (przepisy/orzecznictwo/komentarze/linie albo nazwy typów) lub tekst po
    przecinku. Brak, null lub pusta lista = wszystkie sekcje (kształt pakietu
    zawsze pełny; sekcje pominięte wracają jako puste listy)."""
    wartosc = dane.get("typy")
    if wartosc is None:
        return None
    if isinstance(wartosc, str):
        wartosc = [x for x in wartosc.split(",") if x.strip()]
    if not isinstance(wartosc, list):
        raise BladWejscia("pole 'typy' musi być listą nazw sekcji")
    if len(wartosc) > 8:
        raise BladWejscia("pole 'typy' może mieć najwyżej 8 pozycji")
    wynik: list[str] = []
    for x in wartosc:
        if not isinstance(x, str) or len(x) > LIMITY_POL["zakres"]:
            raise BladWejscia("pole 'typy' może zawierać tylko nazwy sekcji")
        typ = typ_zakresu(x)
        if typ not in TYPY_PAKIETU:
            raise BladWejscia(f"nieznana sekcja w 'typy': {x.strip()!r}; dozwolone: "
                              + NAZWY_ZAKRESOW)
        if typ not in wynik:
            wynik.append(typ)
    return tuple(wynik) or None


def _liczba(dane: dict, pole: str, domyslna: int | None,
            lo: int | None = None, hi: int | None = None) -> int | None:
    """Pole całkowite (int albo tekst cyfr; bool i ułamki odrzucane), z
    przycięciem do [lo, hi]. Brak pola → wartość domyślna."""
    wartosc = dane.get(pole)
    if wartosc is None:
        return domyslna
    if isinstance(wartosc, bool):
        raise BladWejscia(f"pole '{pole}' musi być liczbą całkowitą")
    if isinstance(wartosc, float):
        if not wartosc.is_integer():
            raise BladWejscia(f"pole '{pole}' musi być liczbą całkowitą")
        wartosc = int(wartosc)
    elif isinstance(wartosc, str):
        try:
            wartosc = int(wartosc.strip())
        except ValueError:
            raise BladWejscia(f"pole '{pole}' musi być liczbą całkowitą") from None
    elif not isinstance(wartosc, int):
        raise BladWejscia(f"pole '{pole}' musi być liczbą całkowitą")
    if lo is not None:
        wartosc = max(lo, wartosc)
    if hi is not None:
        wartosc = min(hi, wartosc)
    return wartosc


# ── filtry, stronicowanie i przypis (etap 5 audytu bazy, poz. 20) ──────────
# Zasada: DOPISYWANIE. Bez pól filtrów i bez `od` odpowiedź jest identyczna
# co do bajtu z odpowiedzią sprzed zmiany — dlatego zloty_test i kontrakt
# istniejących klientów (lex-web, mosty, most_przepisy e-kancelarii) nie
# widzą różnicy. Filtrowanie jest PO fuzji, w warstwie API: silnik
# (lex_query.py) pozostaje nietknięty; przy podanym filtrze bierzemy
# `_NADMIAR` × limit kandydatów i przycinamy — koszt to szersze okno fuzji,
# nie druga ścieżka wyszukiwania.
# Szturm 05.09.2026 (kat. 11): _NADMIAR 3 był za mały — przy `liczba: 3` i
# filtrze `sad_typ: "SN"` okno miało 9 kandydatów i wracało 0 dopasowań, choć
# baza ma orzeczenia SN pod nawiązkę. Pomiar kosztu okna na produkcji (/szukaj,
# zakres orzeczenie): limit 10 → 0,84 s, 30 → 0,19 s, 60 → 0,24 s, 100 → 0,18 s.
# Koszt jest PŁASKI (dominuje rozgrzanie ścieżki, nie liczba zwróconych
# rekordów), więc szersze okno kupujemy za darmo. Sufit chroni pamięć rekordów
# i rozmiar zapytania uzupełniającego (IN (...) po kluczu głównym).

# ZMIANA 07.09.2026 (W-25): okno 80 odsiewało za wcześnie. Pomiar 20:26
# („zasiedzenie służebności przesyłu", TK): 80 → 5 dopasowań, 296 → 7;
# SN 20 → 39. Koszt okna w silniku: 80 → 0,11 s, 300 → 0,18 s, 600 → 0,22 s.
_NADMIAR = int(os.environ.get("DANACO_LEX_NADMIAR", "30"))
_MAKS_KANDYDATOW = int(os.environ.get("DANACO_LEX_MAKS_KANDYDATOW", "600"))

# Dziedziny prawa przyjmowane w polu `dziedzina` (kolumna orzeczenia.dziedzina
# i akty.dziedzina). Wartości w bazie stoją bez ogonków i z myślnikiem
# ('ubezpieczen', 'pracy-i-ubezpieczen', 'kontrola-nadzwyczajna'), a pytający
# pisze naturalnie ('ubezpieczeń', 'prawo pracy') — dlatego porównanie idzie po
# postaci ujednoliconej: bez ogonków, bez wielkości liter, spacje i podkreślenia
# na myślnik. UWAGA: kolumna jest wypełniona wybiórczo (całe zakresy id mają
# NULL — pomiar 05.09), więc filtr po dziedzinie ODSIEWA rekordy bez dziedziny;
# to zwykła semantyka filtra, opisana w /openapi i /dokumentacja.
_DZIEDZINY_ALIASY = {
    "prawo-pracy": "pracy", "praca": "pracy",
    "ubezpieczenia": "ubezpieczen", "ubezpieczen-spolecznych": "ubezpieczen",
    "prawo-cywilne": "cywilne", "prawo-karne": "karne",
    "prawo-administracyjne": "administracyjne",
    "prawo-podatkowe": "podatkowe", "podatki": "podatkowe",
    "prawo-gospodarcze": "gospodarcze", "handlowe": "gospodarcze",
}

# Nazwy typów sądu przyjmowane w polu `sad_typ` — porównanie bez wielkości
# liter; wartości takie, jakie stoją w kolumnie orzeczenia.sad_typ.
# Kolumna `orzeczenia.rodzaj` niesie warianty ('uchwala' bez ogonka, 'wyrok sn'
# z doklejonym typem sądu), więc filtr i przypis porównują postać ujednoliconą:
# pierwszy człon bez ogonków. Dzięki temu `rodzaj: "wyrok"` łapie także 'wyrok sn'.
_RODZAJE_ZNANE = {"wyrok": "wyrok", "postanowienie": "postanowienie",
                  "uchwala": "uchwała", "uchwała": "uchwała",
                  "zarzadzenie": "zarządzenie", "zarządzenie": "zarządzenie",
                  "uzasadnienie": "uzasadnienie", "opinia": "opinia"}


def _rodzaj_norm(surowy: str | None) -> str | None:
    """'wyrok SN' → 'wyrok'; 'uchwala' → 'uchwała'; '' → None."""
    if not surowy:
        return None
    czlon = surowy.strip().casefold().split()
    if not czlon:
        return None
    return _RODZAJE_ZNANE.get(czlon[0], czlon[0])


def _dziedzina_norm(surowa: str | None) -> str | None:
    """'Ubezpieczeń społecznych' → 'ubezpieczen'; 'prawo pracy' → 'pracy';
    'pracy-i-ubezpieczen' → 'pracy-i-ubezpieczen'; '' → None. Postać
    ujednolicona po obu stronach porównania (żądanie i kolumna w bazie)."""
    if not surowa:
        return None
    tekst = bez_diakrytykow(str(surowa)).strip().casefold()
    tekst = re.sub(r"[\s_]+", "-", tekst).strip("-")
    if not tekst:
        return None
    return _DZIEDZINY_ALIASY.get(tekst, tekst)


def _lista_tekstow(dane: dict, pole: str) -> tuple[str, ...] | None:
    """Pole przyjmujące tekst albo listę tekstów (np. `sad_typ`: "SN" lub
    ["SN", "SA"]). Brak pola → None (filtr nieaktywny)."""
    wartosc = dane.get(pole)
    if wartosc is None:
        return None
    if isinstance(wartosc, str):
        wartosc = [c for c in wartosc.split(",")]
    if not isinstance(wartosc, (list, tuple)):
        raise BladWejscia(f"pole '{pole}' musi być tekstem albo listą tekstów")
    pozycje = []
    for c in wartosc:
        if not isinstance(c, str):
            raise BladWejscia(f"pole '{pole}' musi zawierać wyłącznie teksty")
        c = c.strip()
        if not c:
            continue
        if len(c) > 60:
            raise BladWejscia(f"pole '{pole}': pozycja dłuższa niż 60 znaków")
        pozycje.append(c.casefold())
    if not pozycje:
        return None
    if len(pozycje) > 20:
        raise BladWejscia(f"pole '{pole}': najwyżej 20 pozycji")
    return tuple(pozycje)


class Filtry:
    """Filtry orzecznictwa i stronicowanie odczytane z ciała żądania.

    Pola żądania: `sad_typ` (tekst/lista), `rodzaj` (tekst/lista),
    `rok_od`, `rok_do` (liczby; przyjmowane też jako `data_od`/`data_do`
    w postaci RRRR-MM-DD — brany jest rok), `od` (przesunięcie strony).
    `aktywne` = czy cokolwiek podano; gdy False, ścieżka jest dokładnie ta
    sama co przed zmianą."""

    __slots__ = ("sad_typ", "rodzaj", "dziedzina", "rok_od", "rok_do",
                 "od", "aktywne")

    def __init__(self, dane: dict) -> None:
        self.sad_typ = _lista_tekstow(dane, "sad_typ")
        surowe_rodzaje = _lista_tekstow(dane, "rodzaj")
        self.rodzaj = (tuple({_rodzaj_norm(r) for r in surowe_rodzaje}
                             - {None})
                       if surowe_rodzaje else None)
        # Dziedzina prawa (szturm 05.09.2026, kat. 11) — dopisana obok
        # istniejących filtrów; brak pola = zachowanie sprzed zmiany.
        surowe_dziedziny = _lista_tekstow(dane, "dziedzina")
        self.dziedzina = (tuple({_dziedzina_norm(d) for d in surowe_dziedziny}
                                - {None})
                          if surowe_dziedziny else None)
        self.rok_od = self._rok(dane, "rok_od", "data_od")
        self.rok_do = self._rok(dane, "rok_do", "data_do")
        if (self.rok_od is not None and self.rok_do is not None
                and self.rok_od > self.rok_do):
            raise BladWejscia("rok_od nie może być późniejszy niż rok_do")
        self.od = _liczba(dane, "od", 0, lo=0, hi=1000) or 0
        self.aktywne = bool(self.sad_typ or self.rodzaj or self.dziedzina
                            or self.rok_od is not None
                            or self.rok_do is not None or self.od)

    @staticmethod
    def _rok(dane: dict, pole: str, pole_daty: str) -> int | None:
        surowe = dane.get(pole)
        if surowe is None:
            surowe = dane.get(pole_daty)
            if isinstance(surowe, str) and len(surowe.strip()) >= 4:
                surowe = surowe.strip()[:4]
        if surowe is None:
            return None
        wartosc = _liczba({pole: surowe}, pole, None)
        if wartosc is None:
            return None
        if not 1900 <= wartosc <= 2100:
            raise BladWejscia(f"pole '{pole}' musi być rokiem z zakresu "
                              "1900–2100")
        return wartosc

    def przepuszcza(self, rekord: dict) -> bool:
        """Czy pojedynczy rekord orzeczenia przechodzi filtr."""
        if self.sad_typ is not None:
            wartosc = (rekord.get("sad_typ") or "").strip().casefold()
            if wartosc not in self.sad_typ:
                return False
        if self.rodzaj is not None:
            wartosc = _rodzaj_norm(rekord.get("rodzaj"))
            if wartosc is None or wartosc not in self.rodzaj:
                return False
        if self.dziedzina is not None:
            # Rekord bez dziedziny NIE przechodzi filtru po dziedzinie —
            # kolumna jest w bazie wypełniona wybiórczo (opis w /openapi).
            wartosc = _dziedzina_norm(rekord.get("dziedzina"))
            if wartosc is None or wartosc not in self.dziedzina:
                return False
        if self.rok_od is not None or self.rok_do is not None:
            data = (rekord.get("data_wyroku") or "").strip()
            if len(data) < 4 or not data[:4].isdigit():
                return False
            rok = int(data[:4])
            if self.rok_od is not None and rok < self.rok_od:
                return False
            if self.rok_do is not None and rok > self.rok_do:
                return False
        return True

    def okno(self, limit: int) -> int:
        """Ile kandydatów pobrać z silnika, żeby po odsianiu i przewinięciu
        strony zostało `limit` pozycji."""
        if not self.aktywne:
            return limit
        mnoznik = _NADMIAR if (self.sad_typ or self.rodzaj or self.dziedzina
                               or self.rok_od is not None
                               or self.rok_do is not None) else 1
        return min(_MAKS_KANDYDATOW, (self.od + limit) * mnoznik)

    def zastosuj(self, rekordy: list, limit: int) -> tuple[list, dict]:
        """Odsiewa i przycina listę rekordów. Zwraca (lista, opis stronicowania)."""
        przeszly = [r for r in rekordy
                    if isinstance(r, dict) and self.przepuszcza(r)]
        strona = przeszly[self.od:self.od + limit]
        opis = {"od": self.od, "ile": limit,
                "zwrocono": len(strona),
                "dopasowanych_w_oknie": len(przeszly),
                "okno_kandydatow": len(rekordy),
                "wiecej": len(przeszly) > self.od + limit}
        return strona, opis

    def opis(self) -> dict:
        """Filtry w postaci nadającej się do odesłania w odpowiedzi."""
        return {"sad_typ": list(self.sad_typ) if self.sad_typ else None,
                "rodzaj": list(self.rodzaj) if self.rodzaj else None,
                "dziedzina": list(self.dziedzina) if self.dziedzina else None,
                "rok_od": self.rok_od, "rok_do": self.rok_do}

    def sql_warunki(self, alias: str = "o") -> tuple[list[str], list]:
        """Te same filtry jako warunki SQL — do policzenia trafień W BAZIE,
        a nie w oknie. Kolumna `rodzaj` niesie warianty ('uchwala', 'wyrok sn'),
        więc porównanie idzie po pierwszym członie i po postaci bez ogonków."""
        warunki: list[str] = []
        param: list = []
        if self.sad_typ:
            warunki.append(f"LOWER({alias}.sad_typ) IN "
                           f"({','.join('?' * len(self.sad_typ))})")
            param.extend(self.sad_typ)
        if self.rodzaj:
            czlony = []
            for r in self.rodzaj:
                for wariant in dict.fromkeys((r, bez_diakrytykow(r))):
                    czlony.append(f"LOWER({alias}.rodzaj)=? OR "
                                  f"LOWER({alias}.rodzaj) LIKE ?")
                    param.extend((wariant, wariant + " %"))
            warunki.append("(" + " OR ".join(czlony) + ")")
        if self.dziedzina:
            warunki.append(f"LOWER({alias}.dziedzina) IN "
                           f"({','.join('?' * len(self.dziedzina))})")
            param.extend(self.dziedzina)
        if self.rok_od is not None:
            warunki.append(f"substr({alias}.data_wyroku,1,4) >= ?")
            param.append(str(self.rok_od))
        if self.rok_do is not None:
            warunki.append(f"substr({alias}.data_wyroku,1,4) <= ?")
            param.append(str(self.rok_do))
        return warunki, param


# ZMIANA 07.09.2026 (W-25): odpowiedzi nie niosły `liczba_wszystkich` — klient
# widział 5 orzeczeń TK i `wiecej: false`, choć frazę „zasiedzenie służebności
# przesyłu" trafiają 42 orzeczenia TK (pomiar 20:32). Liczbę daje osobne
# zapytanie z filtrem WSTAWIONYM DO SQL, nie odsiew okna.
_RE_TOKEN_LICZENIA = re.compile(r"[0-9a-ząćęłńóśźż]+", re.IGNORECASE)


def _fraza_pelnotekstowa(fraza: str) -> str | None:
    """Fraza jako bezpieczne zapytanie FTS5 do POLICZENIA trafień: tokeny od
    3 znaków, cytowane, złączone AND. To zapytanie liczące — o kształcie
    zapytania wyszukującego rozstrzyga silnik (lex_query.py)."""
    tokeny = [t for t in _RE_TOKEN_LICZENIA.findall((fraza or "").lower())
              if len(t) >= 3]
    if not tokeny:
        return None
    return " AND ".join(f'"{t}"' for t in dict.fromkeys(tokeny))


# ZMIANA 07.09.2026 (W-25): pomiar 20:57 („wypowiedzenie umowy o pracę") —
# licznik samej frazy 0,04 s przy 19 101 trafieniach, ten sam ze złączeniem
# `orzeczenia` 2,23 s (wiersz na trafienie) podnosił /szukaj_pakiet z 0,47 s
# do 2,91 s. Stąd sufit („co najmniej N") i próg złączenia: 2 000 = 0,39 s.
_LICZNIK_SUFIT = int(os.environ.get("DANACO_LEX_LICZNIK_SUFIT", "20000"))
_LICZNIK_ZLACZEN = int(os.environ.get("DANACO_LEX_LICZNIK_ZLACZEN", "4000"))


def _policz(con, sql: str, param: tuple, budzet_s: float):
    """COUNT pod zegarem. (liczba, None) albo (None, powód)."""
    try:
        with _budzet_czasu(con, budzet_s):
            return int(con.execute(sql, param).fetchone()[0]), None
    except sqlite3.OperationalError as blad:
        if "interrupted" in str(blad).lower():
            return None, f"licznik przerwany po {budzet_s} s"
        return None, "fraza nie jest przyjmowana przez indeks pełnotekstowy"


def liczba_trafien(con, fraza: str, filtry: "Filtry | None",
                   budzet_s: float = 1.0) -> dict:
    """Ile orzeczeń w bazie trafia frazę — z filtrem WSTAWIONYM DO ZAPYTANIA,
    nie odsiewem okna. Zwraca pola odpowiedzi: liczba_wszystkich,
    liczba_wszystkich_dokladna, liczba_wszystkich_podstawa i (gdy filtr jest,
    a policzyć go za drogo) liczba_wszystkich_bez_filtrow. Nigdy liczby
    zmyślonej: czego nie policzono, to jest null z powodem."""
    zapytanie = _fraza_pelnotekstowa(fraza)
    if zapytanie is None:
        return {"liczba_wszystkich": None, "liczba_wszystkich_dokladna": False,
                "liczba_wszystkich_podstawa": "fraza bez tokenu od 3 znaków — "
                                              "nie ma czego policzyć"}
    ogolem, powod = _policz(
        con, "SELECT COUNT(*) FROM (SELECT 1 FROM fts_orzeczenia "
             "WHERE fts_orzeczenia MATCH ? LIMIT ?)",
        (zapytanie, _LICZNIK_SUFIT), budzet_s)
    if ogolem is None:
        return {"liczba_wszystkich": None, "liczba_wszystkich_dokladna": False,
                "liczba_wszystkich_podstawa": powod}
    sufit = ogolem >= _LICZNIK_SUFIT
    ogon = ("; warstwa znaczeniowa nie ma przeliczalnej liczby wszystkich")
    warunki, param = filtry.sql_warunki("o") if filtry is not None else ([], [])
    if not warunki:
        podstawa = "warstwa pełnotekstowa (fts_orzeczenia)"
        if sufit:
            podstawa += (f"; licznik zatrzymany na sufitze {_LICZNIK_SUFIT} — "
                         "trafień jest co najmniej tyle")
        return {"liczba_wszystkich": ogolem,
                "liczba_wszystkich_dokladna": not sufit,
                "liczba_wszystkich_podstawa": podstawa + ogon}
    if ogolem >= _LICZNIK_ZLACZEN:
        return {"liczba_wszystkich": None,
                "liczba_wszystkich_dokladna": False,
                "liczba_wszystkich_bez_filtrow": ogolem,
                "liczba_wszystkich_podstawa":
                    f"fraza ma {ogolem}{'+' if sufit else ''} trafień — licznik "
                    f"z filtrem (próg {_LICZNIK_ZLACZEN}) kosztowałby sekundy, "
                    "więc go nie liczono; podano liczbę trafień samej frazy" + ogon}
    ile, powod = _policz(
        con, "SELECT COUNT(*) FROM (SELECT 1 FROM fts_orzeczenia f "
             "JOIN orzeczenia o ON o.id=f.rowid WHERE fts_orzeczenia MATCH ? "
             "AND " + " AND ".join(warunki) + " LIMIT ?)",
        (zapytanie, *param, _LICZNIK_SUFIT), budzet_s)
    if ile is None:
        return {"liczba_wszystkich": None, "liczba_wszystkich_dokladna": False,
                "liczba_wszystkich_bez_filtrow": ogolem,
                "liczba_wszystkich_podstawa": powod + ogon}
    return {"liczba_wszystkich": ile, "liczba_wszystkich_dokladna": True,
            "liczba_wszystkich_podstawa":
                "warstwa pełnotekstowa (fts_orzeczenia) z filtrami w zapytaniu "
                f"SQL; sama fraza trafia {ogolem}{'+' if sufit else ''} orzeczeń"
                + ogon}


_POLA_UZUPELNIENIA = ("sygnatura", "sad", "sad_typ", "rodzaj", "data_wyroku",
                      "tytul", "lex_nr", "dziedzina")


def _uzupelnij_orzeczenia(con: sqlite3.Connection, rekordy: list) -> None:
    """Dobiera brakujące pola metryki orzeczenia (sąd, rodzaj, tytuł) po
    kluczu głównym — sekcja `orzecznictwo` pakietu niesie sam `sad_typ`,
    a filtr po rodzaju i przypis potrzebują reszty. Jedno zapytanie na
    partię, po PRIMARY KEY, najwyżej `_MAKS_KANDYDATOW` identyfikatorów."""
    brakuje = []
    for r in rekordy:
        if not isinstance(r, dict):
            continue
        ident = r.get("id") if r.get("id") is not None else r.get("_id")
        if ident is None:
            continue
        if any(p not in r for p in ("rodzaj", "sad", "tytul", "dziedzina")):
            brakuje.append((int(ident), r))
    if not brakuje:
        return
    brakuje = brakuje[:_MAKS_KANDYDATOW]
    znaki = ",".join("?" * len(brakuje))
    wiersze = {}
    for w in con.execute(
            f"SELECT id, {', '.join(_POLA_UZUPELNIENIA)} FROM orzeczenia "
            f"WHERE id IN ({znaki})", [i for i, _ in brakuje]):
        wiersze[w["id"]] = dict(w)
    for ident, r in brakuje:
        w = wiersze.get(ident)
        if not w:
            continue
        for pole in _POLA_UZUPELNIENIA:
            if r.get(pole) in (None, "") and w.get(pole) not in (None, ""):
                r[pole] = w[pole]


_MIESIACE = ("stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
             "lipca", "sierpnia", "września", "października", "listopada",
             "grudnia")


def _data_slownie(data: str | None) -> str | None:
    """'2022-05-13' → '13 maja 2022 r.' (postać przyjęta w przypisach)."""
    if not data or len(data) < 10:
        return data or None
    try:
        rok, mies, dzien = int(data[:4]), int(data[5:7]), int(data[8:10])
        return f"{dzien} {_MIESIACE[mies - 1]} {rok} r."
    except (ValueError, IndexError):
        return data


# Dopełniacz nazwy sądu. `lex_nazwy.dopelniacz` odmienia tytuły aktów i dla
# nazw sądów zwraca None (sprawdzone: 7 na 7 nazw), więc przypis musi mieć
# własną odmianę. Odmieniamy człony do pierwszego przyimka albo do pierwszego
# członu już będącego w dopełniaczu ('Sprawiedliwości', 'Unii') — reszta nazwy
# zostaje nietknięta.
_PRZYIMKI = frozenset({"w", "we", "dla", "z", "ze", "przy", "na", "o", "-"})
_JUZ_DOPELNIACZ = ("ści", "ii", "ej", "ego", "ów", "acji")


def _dopelniacz_czlonu(slowo: str) -> str:
    male = slowo.casefold()
    if male.endswith(("ki", "gi")):
        return slowo[:-1] + "ego"
    if male.endswith(("y", "i")):
        return slowo[:-1] + "ego"
    if male.endswith(("a", "e", "o", "ą", "ę", "u")):
        return slowo
    return slowo + "u"


def dopelniacz_sadu(nazwa: str | None) -> str | None:
    """'Sąd Najwyższy' → 'Sądu Najwyższego'; 'Sąd Apelacyjny w Warszawie' →
    'Sądu Apelacyjnego w Warszawie'; 'Trybunał Sprawiedliwości Unii
    Europejskiej' → 'Trybunału Sprawiedliwości Unii Europejskiej'."""
    if not nazwa:
        return None
    # Wada danych źródłowych, nie odmiany: w kolumnie `sad` trafiają się nazwy
    # ze sklejonym przyimkiem („Sąd Apelacyjny wLublinie” — zmierzone na
    # I ACa 571/25). Przypis rozdziela je, bazy nie ruszamy (to zakres wątku
    # danych); bez tego cytat byłby nieczytelny.
    nazwa = re.sub(r"\b(w|we|dla|z|ze|przy)([A-ZĄĆĘŁŃÓŚŹŻ])", r"\1 \2", nazwa)
    czlony = nazwa.split()
    wynik, odmieniaj = [], True
    for czlon in czlony:
        male = czlon.casefold()
        if odmieniaj and (male in _PRZYIMKI or male.endswith(_JUZ_DOPELNIACZ)):
            odmieniaj = False
        if odmieniaj:
            wynik.append(_dopelniacz_czlonu(czlon))
        else:
            wynik.append(czlon)
    return " ".join(wynik)


def przypis_orzeczenia(rekord: dict) -> str | None:
    """Gotowy przypis do cytowania orzeczenia: rodzaj, sąd, data słownie,
    sygnatura, identyfikator publikacyjny (gdy jest w bazie).
    Przykład: 'Uchwała Sądu Najwyższego z 13 maja 2022 r., sygn. III CZP 46/22'."""
    sygnatura = (rekord.get("sygnatura") or "").strip()
    if not sygnatura:
        return None
    rodzaj = _rodzaj_norm(rekord.get("rodzaj"))
    czlony = [rodzaj.capitalize() if rodzaj else "Orzeczenie"]
    sad = (rekord.get("sad") or "").strip()
    if sad:
        czlony.append(dopelniacz_sadu(sad) or sad)
    data = _data_slownie(rekord.get("data_wyroku"))
    if data:
        czlony.append(f"z {data}")
    tekst = f"{' '.join(czlony)}, sygn. {sygnatura}"
    lex_nr = (rekord.get("lex_nr") or "").strip()
    if lex_nr:
        # W bazie `lex_nr` bywa samą liczbą — w przypisie musi być czytelne,
        # czym ta liczba jest, więc dokładamy oznaczenie zbioru.
        if lex_nr.isdigit():
            lex_nr = f"LEX nr {lex_nr}"
        tekst = f"{tekst}, {lex_nr}"
    return tekst


def przypis_przepisu(rekord: dict) -> str | None:
    """Gotowy przypis do cytowania przepisu: pełna nazwa aktu w dopełniaczu
    (lex_nazwy) + publikator. Przykład:
    'art. 118 Kodeksu cywilnego (Dz.U. 1964 nr 16 poz. 93)'."""
    cytat = (rekord.get("cytat") or rekord.get("oznaczenie") or "").strip()
    if not cytat:
        return None
    publikator = (rekord.get("publikator") or "").strip()
    return f"{cytat} ({publikator})" if publikator else cytat


def _dopisz_przypisy(con: sqlite3.Connection, odp: dict) -> dict:
    """Dokłada pole `przypis` do rekordów orzeczeń i przepisów w odpowiedzi.
    Wyłącznie DOPISUJE — żadne istniejące pole nie znika i nie zmienia typu."""
    for klucz in ("orzecznictwo", "tekstowo", "pojeciowo", "orzeczenia"):
        rekordy = odp.get(klucz)
        if isinstance(rekordy, list):
            _uzupelnij_orzeczenia(con, rekordy)
            for r in rekordy:
                if isinstance(r, dict) and "przypis" not in r:
                    r["przypis"] = przypis_orzeczenia(r)
    przepis = odp.get("przepis")
    if isinstance(przepis, dict) and "przypis" not in przepis:
        przepis["przypis"] = przypis_przepisu(przepis)
    for klucz in ("przepisy", "artykuly"):
        rekordy = odp.get(klucz)
        if isinstance(rekordy, list):
            for r in rekordy:
                if isinstance(r, dict) and "przypis" not in r:
                    r["przypis"] = przypis_przepisu(r)
    return odp


# ── bufor /stan (05.09.2026) ───────────────────────────────────────────────
# stan_bazy() liczy COUNT(*) po tabelach, z czego dwa zliczenia czytają całe
# wiersze (orzeczenia z tekstem — 66 GB; chunki_int8 — ~16 GB): przy zimnym
# buforze stron ~94 GB odczytu i 4–5 min (protokół 05.09 02:31 UTC). Liczniki
# zmieniają się tylko w biegu importu (raz na dobę), więc wynik jest trzymany
# na proces przez DANACO_LEX_STAN_TTL_S (domyślnie 3600 s). Odpowiedź dostaje
# dodatkowe pola `stan_z` (UTC, kiedy policzono) i `stan_ttl_s`; klucze
# `stan_bazy.*` bez zmian (kontrakt zloty_test, monitoring, lex-web).
_STAN_TTL_S = float(os.environ.get("DANACO_LEX_STAN_TTL_S", "3600"))
_stan_rygiel = threading.Lock()
_stan_bufor: tuple[float, dict] | None = None      # (czas_epoch, stan_bazy)


def _podglad_buforow(limit_s: float) -> dict | str:
    """Diagnostyka warstwy znaczeniowej pobrana z limitem czasu — nigdy nie
    zatrzymuje trasy /stan (rygiel zasobów bywa zajęty przez wyszukiwanie)."""
    wynik: dict = {}

    def _pobierz():
        try:
            import lex_hybryda
            wynik["dane"] = lex_hybryda.stan_buforow()
        except Exception as blad:
            wynik["dane"] = {"blad": str(blad)[:120]}

    w = threading.Thread(target=_pobierz, name="podglad-buforow", daemon=True)
    w.start()
    w.join(limit_s)
    return wynik.get("dane", "niedostępny (warstwa znaczeniowa zajęta)")


# Bufor /stan przeżywa restart usługi: zliczenia po 3,2 mln orzeczeń i 37,8 mln
# fragmentów trwają przy zimnym buforze stron minuty, a most e-kancelarii daje tej
# trasie 8 s. Bez pliku każdy restart kazał pierwszemu klientowi czekać (pomiar
# 09:19: 120 s i 102 s po restarcie) — mimo przeliczania w tle, bo pierwsze żądanie
# i tak wchodziło na ścieżkę synchroniczną.
PLIK_STANU = Path(os.environ.get(
    "DANACO_LEX_PLIK_STANU", "/srv/danaco/baza-lex/api/bufor-stanu.json"))


def _stan_z_pliku() -> tuple[float, dict] | None:
    try:
        d = json.loads(PLIK_STANU.read_text("utf-8"))
        if isinstance(d.get("stan_bazy"), dict) and d.get("policzono"):
            return float(d["policzono"]), d["stan_bazy"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def _stan_do_pliku(policzono: float, stan: dict) -> None:
    try:
        tmp = PLIK_STANU.with_suffix(".json.tmp")
        tmp.write_text(json.dumps({"policzono": policzono, "stan_bazy": stan},
                                  ensure_ascii=False, default=str), "utf-8")
        tmp.replace(PLIK_STANU)                     # podmiana atomowa
    except OSError as blad:
        print(f"API LEX: nie zapisano bufora /stan ({blad})", flush=True)


def _przelicz_stan(nawig: "LexNavigator") -> None:
    """Przelicza stan bazy, odkłada do bufora i na dysk. Jeden bieg naraz."""
    global _stan_bufor
    if not _stan_rygiel.acquire(blocking=False):
        return
    try:
        stan = nawig.stan_bazy()
        chwila = time.time()
        _stan_bufor = (chwila, stan)
        _stan_do_pliku(chwila, stan)
    except Exception as blad:              # odświeżanie nie może ubić usługi
        print(f"API LEX: odświeżanie /stan nieudane ({blad})", flush=True)
    finally:
        _stan_rygiel.release()


def _stan_z_buforem(nawig: "LexNavigator") -> tuple[dict, float]:
    """Zwraca (stan_bazy, czas_policzenia).
    ZMIANA 05.09.2026: po wygaśnięciu bufora klient NIE CZEKA na przeliczenie
    (zliczenia po 3,2 mln orzeczeń i 37,8 mln fragmentów to minuty przy zimnym
    buforze stron). Dostaje wynik po terminie, a przeliczenie idzie w tle.
    Most e-kancelarii daje tej trasie 8 s — wcześniej dostawał 504 i zrywał
    połączenie (309 wpisów błędu w godzinie, dziennik danaco-web 09:03)."""
    global _stan_bufor
    b = _stan_bufor
    if b is None:                          # po restarcie: podnieś z dysku
        b = _stan_z_pliku()
        if b is not None:
            _stan_bufor = b
    if b is not None and time.time() - b[0] < _STAN_TTL_S:
        return b[1], b[0]
    if b is not None:                      # po terminie: podaj i odśwież w tle
        threading.Thread(target=_przelicz_stan, args=(nawig,),
                         name="stan-odswiezanie", daemon=True).start()
        return b[1], b[0]
    with _stan_rygiel:                     # pierwszy raz w życiu bazy bufora
        b = _stan_bufor
        if b is not None:
            return b[1], b[0]
        stan = nawig.stan_bazy()
        chwila = time.time()
        _stan_bufor = (chwila, stan)
        _stan_do_pliku(chwila, stan)
        return stan, chwila


# ── słownik aliasów aktów (przeniesiony z most_lex_witryna.py, 05.09.2026) ─
# Klient (model językowy, użytkownik witryny) podaje „kodeks cywilny" albo
# „k.p.c." zamiast skrótu bazowego. Bez słownika dostawał ciche
# „nie znaleziono", nieodróżnialne od braku przepisu w bazie.
# Ważność DANACO_LEX_ALIASY_TTL_S (4.3, 05.09.2026): bieg dobowy dopisuje akty
# i aliasy do bazy, a proces pracuje tygodniami — po upływie TTL słownik jest
# budowany na nowo przy najbliższym użyciu (do tej chwili służy stary).
_SLOWNIK_TTL_S = float(os.environ.get("DANACO_LEX_ALIASY_TTL_S", "3600"))
_slownik_aktow: dict | None = None
_slownik_czas = 0.0
_zamek_slownika = threading.Lock()


def _klucz_nazwy(s: str) -> str:
    # od kroku 2 nazw (05.09.2026): klucz z lex_nazwy — małe litery, znaki
    # alfanumeryczne, bez diakrytyków (nadzbiór dawnego klucza)
    return lex_nazwy.klucz_nazwy(s)


def _zbuduj_slownik() -> dict:
    """Skróty, pełne nazwy i aliasy aktów → skrót bazowy; osobne krótkie
    połączenie tylko do odczytu. Błąd odczytu `akty` idzie w górę (500 zamiast
    cichego pustego słownika); `try` obejmuje wyłącznie `akty_aliasy` — brak
    tej tabeli oznacza słownik z samych skrótów i nazw."""
    sl: dict = {}
    c = sqlite3.connect(f"file:{SCIEZKA_BAZY}?mode=ro", uri=True, timeout=30)
    try:
        # Skróty literowe przyjmowane NA WEJŚCIU (klienci mogą je znać; w
        # odpowiedziach nie wracają poza _id_wewnetrzny). Pełne nazwy bez
        # limitu 60 znaków — lex_nazwy.slownik_rozpoznawania (nazwa właściwa,
        # bez daty, tytuł własny, nazwa surowa; krok 2, 05.09.2026).
        for (skrot,) in c.execute(
                "SELECT skrot FROM akty WHERE skrot NOT LIKE 'DU/%' "
                "AND skrot NOT LIKE 'MP/%'"):
            sl[_klucz_nazwy(skrot)] = skrot
        for klucz, skrot in lex_nazwy.slownik_rozpoznawania(c).items():
            sl.setdefault(klucz, skrot)
        try:
            for alias, skrot in c.execute("SELECT alias, skrot FROM akty_aliasy"):
                sl.setdefault(_klucz_nazwy(alias), skrot)
        except sqlite3.Error:
            pass                              # brak tabeli aliasów
    finally:
        c.close()
    return sl


def _slownik() -> dict:
    """Słownik aktów ważny _SLOWNIK_TTL_S; buduje jeden wątek, pozostałe w tym
    czasie dostają poprzedni (gdy jest). Nieudana odbudowa przy istniejącym
    słowniku zostawia stary i ponawia po TTL."""
    global _slownik_aktow, _slownik_czas
    sl = _slownik_aktow
    if sl is not None and time.time() - _slownik_czas < _SLOWNIK_TTL_S:
        return sl
    with _zamek_slownika:
        sl = _slownik_aktow
        if sl is not None and time.time() - _slownik_czas < _SLOWNIK_TTL_S:
            return sl
        try:
            nowy = _zbuduj_slownik()
        except sqlite3.Error as blad:
            if sl is None:
                raise
            print(f"API LEX: odbudowa słownika aktów nieudana ({blad}) — "
                  f"zostaje poprzedni", flush=True)
            nowy = sl
        _slownik_aktow = nowy
        _slownik_czas = time.time()
        return nowy

# ── API B2B v1 (zadanie 13) + subskrypcje (zadanie 12): warstwa zapisu ────
# Jedyne zapisy tej usługi: małe tabele własne (klucze API, licznik użycia,
# subskrypcje) — pojedyncze INSERT/UPDATE w krótkich transakcjach,
# busy_timeout=120000 (równolegle trwa import do lex.db, tryb WAL).
# Dotychczasowy token środowiskowy działa BEZ ZMIAN (pełny dostęp, bez
# limitów) — zgodność wsteczna z klientem Danaco LexAI Pro.
STREFA_PL = ZoneInfo("Europe/Warsaw")
RE_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
RODZAJE_SUBSKRYPCJI = ("przepis", "fraza", "sygnatura")

_DDL_ZAPISU = (
    """CREATE TABLE IF NOT EXISTS lex_api_klucze(
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        klucz_hash    TEXT NOT NULL UNIQUE,
        nazwa         TEXT NOT NULL,
        limit_dzienny INTEGER NOT NULL DEFAULT 1000,
        aktywny       INTEGER NOT NULL DEFAULT 1,
        utworzono     TEXT NOT NULL DEFAULT (datetime('now')))""",
    """CREATE TABLE IF NOT EXISTS lex_api_uzycie(
        klucz_id INTEGER NOT NULL REFERENCES lex_api_klucze(id),
        dzien    TEXT NOT NULL,
        licznik  INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (klucz_id, dzien))""",
    """CREATE TABLE IF NOT EXISTS lex_subskrypcje(
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        rodzaj    TEXT NOT NULL
                  CHECK (rodzaj IN ('przepis','fraza','sygnatura')),
        wartosc   TEXT NOT NULL,
        email     TEXT NOT NULL,
        utworzono TEXT NOT NULL DEFAULT (datetime('now')),
        aktywna   INTEGER NOT NULL DEFAULT 1)""",
    """CREATE TABLE IF NOT EXISTS lex_subskrypcje_punkt(
        subskrypcja_id        INTEGER PRIMARY KEY
                              REFERENCES lex_subskrypcje(id),
        ostatni_orzeczenie_id INTEGER NOT NULL DEFAULT 0)""",
)

# jedno połączenie zapisu współdzielone pod ryglem — zapisy są rzadkie
# i drobne, a liczba równoległych połączeń RW z bazą pozostaje minimalna
_zapis_rygiel = threading.Lock()
# Rygiel do KSIĘGOWANIA W TLE. Wątek księgowego może czekać spokojnie — nie
# stoi za nim żaden klient. Żądanie klienta NIGDY nie dotyka tego rygla
# (naprawa 404 strony przepisu, 05.09.2026 — patrz `rozlicz_klucz`).
_PISARZ_API = Pisarz("api", czekaj_s=30)
_zapis_con: sqlite3.Connection | None = None

# ── Księgowanie wywołań B2B w tle (naprawa 05.09.2026) ───────────────────
# BYŁO: licznik dopisywany w trakcie obsługi żądania, pod ryglem pisarza z
# czekaniem 3 s. Przy stale trwających biegach masowych (wektory, importery)
# rygiel BYŁ ZAJĘTY ZAWSZE, więc każde żądanie klienta B2B płaciło pełne
# ~4 s kary, po czym szło dalej „bez doliczenia”. Klient e-kancelaria.app ma
# budżet 4 s na odpowiedź — przerywał połączenie i strona przepisu wychodziła
# jako 404 (metadane, liczone bez bazy, były przy tym poprawne).
# JEST: żądanie tylko ODCZYTUJE stan licznika i wrzuca przyrost do kolejki;
# osobny wątek dopisuje przyrosty do bazy zbiorczo, gdy rygiel się zwolni.
_ksiegowanie_stan: dict[tuple[int, str], int] = {}
_ksiegowanie_rygiel = threading.Lock()
_ksiegowanie_budzik = threading.Event()
_KSIEGOWANIE_ODSTEP_S = 5.0


def _ksieguj_w_tle() -> None:
    """Wątek księgowego: zbiorczo dopisuje przyrosty licznika wywołań B2B."""
    while True:
        _ksiegowanie_budzik.wait(_KSIEGOWANIE_ODSTEP_S)
        _ksiegowanie_budzik.clear()
        with _ksiegowanie_rygiel:
            partia = dict(_ksiegowanie_stan)
            _ksiegowanie_stan.clear()
        if not partia:
            continue
        try:
            # KOLEJNOŚĆ RYGLI JEST ISTOTNA: najpierw długie czekanie na rygiel
            # pisarzy (flock, poza procesem), dopiero potem krótkie zajęcie
            # rygla połączenia zapisu. Odwrotnie księgowy blokowałby wątki
            # żądań na cały czas czekania (błąd wyłapany 05.09.2026 12:05).
            with _PISARZ_API.rygiel():
                with _zapis_rygiel:
                    con = polaczenie_zapisu()
                    with con:
                        for (klucz_id, dzien), ile in partia.items():
                            con.execute(
                                "INSERT INTO lex_api_uzycie(klucz_id, dzien, "
                                "licznik) VALUES(?,?,?) "
                                "ON CONFLICT(klucz_id, dzien) "
                                "DO UPDATE SET licznik = licznik + ?",
                                (klucz_id, dzien, ile, ile))
        except Exception as blad:      # rygiel zajęty lub baza zamknięta
            with _ksiegowanie_rygiel:  # przyrosty wracają do kolejki
                for pozycja, ile in partia.items():
                    _ksiegowanie_stan[pozycja] = (
                        _ksiegowanie_stan.get(pozycja, 0) + ile)
            print(f"API LEX: księgowanie wywołań B2B odłożone "
                  f"({type(blad).__name__}) — żądania obsłużone", flush=True)


def polaczenie_zapisu() -> sqlite3.Connection:
    """Połączenie zapisu (leniwie; wołać wyłącznie pod _zapis_rygiel).
    mode=rw — usługa nigdy nie tworzy pliku bazy."""
    global _zapis_con
    if _zapis_con is None:
        con = sqlite3.connect(f"file:{SCIEZKA_BAZY}?mode=rw", uri=True,
                              check_same_thread=False)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA busy_timeout=120000")
        with con:
            for ddl in _DDL_ZAPISU:
                con.execute(ddl)
        _zapis_con = con
    return _zapis_con


def rozlicz_klucz(jawny: str) -> tuple[str, dict]:
    """Weryfikacja klucza B2B (nagłówek X-Danaco-Klucz) i rozliczenie
    limitu dziennego. Zwraca ('ok'|'nieznany'|'limit', szczegóły)."""
    skrot = hashlib.sha256(jawny.encode("utf-8")).hexdigest()
    dzien = datetime.now(STREFA_PL).strftime("%Y-%m-%d")
    with _zapis_rygiel:
        con = polaczenie_zapisu()
        wiersz = con.execute(
            "SELECT id, nazwa, limit_dzienny, aktywny "
            "FROM lex_api_klucze WHERE klucz_hash = ?", (skrot,)).fetchone()
        if wiersz is None or not wiersz["aktywny"]:
            return "nieznany", {}
        zapisane = con.execute(
            "SELECT licznik FROM lex_api_uzycie "
            "WHERE klucz_id = ? AND dzien = ?",
            (wiersz["id"], dzien)).fetchone()
    # Odczyt (WAL) nie czeka na pisarzy; przyrost idzie do kolejki księgowego.
    zapisane = zapisane[0] if zapisane else 0
    with _ksiegowanie_rygiel:
        pozycja = (wiersz["id"], dzien)
        _ksiegowanie_stan[pozycja] = _ksiegowanie_stan.get(pozycja, 0) + 1
        oczekujace = _ksiegowanie_stan[pozycja]
    _ksiegowanie_budzik.set()
    licznik = zapisane + oczekujace
    if licznik > wiersz["limit_dzienny"]:
        return "limit", {"limit_dzienny": wiersz["limit_dzienny"],
                         "dzien": dzien}
    return "ok", {"klucz_id": wiersz["id"]}


def dodaj_subskrypcje(dane: dict) -> dict:
    """POST /subskrypcje — walidacja i wpis subskrypcji z punktem
    kontrolnym na bieżącym max(id) orzeczeń (bez zalewu historią)."""
    rodzaj = dane.get("rodzaj", "")
    wartosc = str(dane.get("wartosc", "")).strip()
    email = str(dane.get("email", "")).strip()
    if rodzaj not in RODZAJE_SUBSKRYPCJI:
        raise ValueError("pole 'rodzaj' musi być jednym z: "
                         + ", ".join(RODZAJE_SUBSKRYPCJI))
    if not wartosc or len(wartosc) > 500:
        raise ValueError("pole 'wartosc' jest wymagane (do 500 znaków)")
    if not RE_EMAIL.fullmatch(email):
        raise ValueError("pole 'email' nie jest poprawnym adresem")
    with _zapis_rygiel:
        con = polaczenie_zapisu()
        punkt = con.execute("SELECT COALESCE(MAX(id),0) FROM orzeczenia"
                            ).fetchone()[0]
        with con:
            kursor = con.execute(
                "INSERT INTO lex_subskrypcje(rodzaj, wartosc, email) "
                "VALUES(?,?,?)", (rodzaj, wartosc, email))
            con.execute(
                "INSERT INTO lex_subskrypcje_punkt"
                "(subskrypcja_id, ostatni_orzeczenie_id) VALUES(?,?)",
                (kursor.lastrowid, punkt))
    return {"utworzono": True, "id": kursor.lastrowid, "rodzaj": rodzaj,
            "wartosc": wartosc, "email": email, "punkt_kontrolny": punkt}


def znormalizuj_akt(akt: str) -> str:
    """Oznaczenie aktu do postaci kanonicznej bazy: „k.c." → „KC",
    „kodeks cywilny" → „KC" (słownik aktów i aliasów), „u.k.s.c." → „UKSC";
    postać kanoniczna bez zmian. Nadzbiór dawnego zdejmowania kropek."""
    # klucz słownika jest już bez kropek/spacji i małymi literami, więc drugi
    # `get` po postaci „prostej" dawał zawsze ten sam klucz (martwy, usunięty 4.3)
    trafienie = _slownik().get(_klucz_nazwy(akt))
    if trafienie:
        return trafienie
    return akt.replace(".", "").replace(" ", "").upper() if "." in akt else akt


# ZMIANA 07.09.2026 (W-25): pomiar 20:15 — /artykul z `jednostka` „art. 415",
# „Art. 415" (KC) i „52 § 1 pkt 1" (KP) wracał `znaleziono: false`; działał
# sam numer „415". Numer wyjmuje `lex_wspolne.parsuj_odwolanie_kanon` (ta sama
# funkcja co w silniku), człony niższe — osobny wzorzec.
_RE_CZLONY_JEDNOSTKI = re.compile(
    r"§\s*(?P<paragraf>\d+[a-z]?)"
    r"|\bust\.?\s*(?P<ustep>\d+[a-z]?)"
    r"|\bpkt\.?\s*(?P<punkt>\d+[a-z]?)"
    r"|\blit\.?\s*(?P<litera>[a-z])\)?"
    r"|\bzd\.?\s*(?P<zdanie>\d+)", re.IGNORECASE)
_RE_ARTYKUL_SLOWNIE = re.compile(r"^artyku[łl]\.?\s*", re.IGNORECASE)


def czlony_jednostki(surowa: str | None) -> dict:
    """Człony niższe niż artykuł: „52 § 1 pkt 1" → {'paragraf': '1',
    'punkt': '1'}. Pusty słownik, gdy podano sam artykuł."""
    wynik: dict[str, str] = {}
    for m in _RE_CZLONY_JEDNOSTKI.finditer(surowa or ""):
        for nazwa, wartosc in m.groupdict().items():
            if wartosc:
                wynik.setdefault(nazwa, wartosc.strip().lower())
    return wynik


def numer_jednostki(surowa: str | None) -> str | None:
    """Numer artykułu w kanonie bazy z dowolnej postaci zapisu: „art. 415",
    „Art. 415", „artykuł 415", „52 § 1 pkt 1", „385¹" → „415", „52", „385^1".
    None, gdy w tekście nie widać numeru."""
    tekst = (surowa or "").strip()
    if not tekst:
        return None
    tekst = _RE_ARTYKUL_SLOWNIE.sub("art. ", tekst)
    if not tekst.lower().startswith("art"):
        tekst = "art. " + tekst
    return parsuj_odwolanie_kanon(tekst)[1]


def artykul_z_normalizacja(akt: str, jednostka: str):
    """Jedna droga „akt użytkownika → przepis" dla /artykul, /aktualnosc,
    /eksport: najpierw postać kanoniczna, przy chybieniu — oznaczenie podane
    przez klienta (gdy różne), na końcu sam numer wyjęty z zapisu jednostki."""
    nawig = nawigator()
    kanon = znormalizuj_akt(akt)
    wynik = nawig.pokaz_artykul(kanon, jednostka)
    if wynik is None and kanon != akt:
        wynik = nawig.pokaz_artykul(akt, jednostka)
    # ZMIANA 07.09.2026 (W-25): trzecie podejście DOPISANE za dotychczasowymi —
    # tor trafiający dotąd (goły numer) idzie tą samą drogą co przed zmianą.
    if wynik is None:
        numer = numer_jednostki(jednostka)
        if numer and numer != str(jednostka or "").strip():
            wynik = nawig.pokaz_artykul(kanon, numer)
            if wynik is None and kanon != akt:
                wynik = nawig.pokaz_artykul(akt, numer)
    return wynik


_RE_PARAGRAF_LINIA = re.compile(r"^\s*§\s*(\d+[a-z]?)\s*\.", re.M)
_RE_USTEP_LINIA = re.compile(r"^\s*(\d+[a-z]?)\s*\.\s", re.M)
_RE_PUNKT_LINIA = re.compile(r"^\s*(\d+[a-z]?)\s*\)", re.M)
_RE_LITERA_LINIA = re.compile(r"^\s*([a-z])\s*\)", re.M)


def _wytnij_czlon(tekst: str, wzorzec: "re.Pattern", szukany: str) -> str | None:
    """Wycinek od członu `szukany` do następnego członu tego samego rzędu.
    None, gdy członu nie ma — nigdy „mniej więcej ten"."""
    trafienia = list(wzorzec.finditer(tekst))
    for i, m in enumerate(trafienia):
        if m.group(1).lower() == szukany:
            koniec = trafienia[i + 1].start() if i + 1 < len(trafienia) else len(tekst)
            return tekst[m.start():koniec].strip()
    return None


def fragment_jednostki(tekst: str | None, czlony: dict) -> str | None:
    """Tekst członu wskazanego w zapytaniu („52 § 1 pkt 1" → punkt 1 z § 1).
    None, gdy któregokolwiek członu nie ma w treści artykułu."""
    if not tekst or not czlony:
        return None
    biezacy = tekst
    for nazwa, wzorzec in (("paragraf", _RE_PARAGRAF_LINIA),
                           ("ustep", _RE_USTEP_LINIA),
                           ("punkt", _RE_PUNKT_LINIA),
                           ("litera", _RE_LITERA_LINIA)):
        szukany = czlony.get(nazwa)
        if not szukany:
            continue
        biezacy = _wytnij_czlon(biezacy, wzorzec, szukany)
        if biezacy is None:
            return None
    return biezacy if biezacy != tekst else None


def opis_jednostki(surowa: str | None, rekord: dict) -> dict:
    """Pola DOPISYWANE, gdy jednostkę podano inaczej niż samym numerem
    artykułu. Przy gołym numerze zwraca pusty słownik — odpowiedź zostaje
    dokładnie taka jak przed zmianą (kontrakt e-kancelarii)."""
    if not surowa or not isinstance(rekord, dict):
        return {}
    czlony = czlony_jednostki(surowa)
    if not czlony and str(surowa).strip() == str(rekord.get("numer") or ""):
        return {}
    opis = {"jednostka_zapytana": surowa,
            "jednostka_numer": rekord.get("numer")}
    if czlony:
        opis["czlony"] = czlony
        opis["fragment"] = fragment_jednostki(rekord.get("tekst"), czlony)
        opis["zastrzezenie_jednostki"] = (
            "baza przechowuje jednostki w rozdzielczości artykułu; `tekst` to "
            "cały artykuł, `fragment` to wskazany człon wycięty z jego treści "
            "(null, gdy członu nie ma w tekście)")
    return opis


def brzmienie_najstarsze(con, skrot: str, jednostka: str, dzien: str,
                         brzmienie: dict) -> dict:
    """ZMIANA 07.09.2026 (W-25): pytanie o dzień sprzed najstarszej znanej
    wersji dostawało `znaleziono: false` (pomiar: PrGeol/2010-01-01,
    USport/2005-01-01) — czyli „brak" tam, gdzie brak jest w bazie, a nie
    w prawie. Zamiast tego najstarsze znane brzmienie z jawnym zastrzeżeniem."""
    import lex_wersje                                   # noqa: PLC0415
    wersje = lex_wersje.wersje_aktu(con, skrot)
    if not wersje:
        return brzmienie
    najstarsza = min((w["wersja_od"] or "0000-00-00") for w in wersje)
    if not dzien or str(dzien)[:10] >= najstarsza:
        return brzmienie                                # data w zasięgu historii
    stare = lex_wersje.brzmienie_na_dzien(con, skrot, jednostka, najstarsza)
    if not stare.get("znaleziono"):
        return brzmienie
    stare["z_najstarszej_wersji"] = True
    stare["najstarsza_znana_wersja"] = najstarsza
    stare["data_zapytania"] = str(dzien)[:10]
    stare["zastrzezenie"] = (
        f"baza nie zna brzmienia aktu {skrot} na dzień {str(dzien)[:10]}; "
        f"podano najstarszą znaną wersję, obowiązującą od {najstarsza} — "
        "to nie jest potwierdzenie, że przepis brzmiał tak w dacie zapytania")
    return stare


# ── opis OpenAPI 3 (etap 5 audytu bazy, poz. 20) ───────────────────────────
# Specyfikacja jest budowana w kodzie, żeby nie rozjechała się z trasami:
# lista ścieżek pochodzi z tego samego pliku, w którym stoi ich obsługa.
WERSJA_KONTRAKTU = "1.8"

_FILTRY_OPENAPI = {
    "sad_typ": {"description": "typ sądu — tekst albo lista (np. \"SN\" lub "
                               "[\"SN\", \"SA\"]); porównanie bez wielkości liter",
                "oneOf": [{"type": "string"},
                          {"type": "array", "items": {"type": "string"}}]},
    "rodzaj": {"description": "rodzaj orzeczenia (wyrok, postanowienie, uchwała…) "
                              "— tekst albo lista",
               "oneOf": [{"type": "string"},
                         {"type": "array", "items": {"type": "string"}}]},
    "dziedzina": {"description": "dziedzina prawa — tekst albo lista "
                                 "(cywilne, karne, administracyjne, podatkowe, "
                                 "gospodarcze, pracy, ubezpieczen…); "
                                 "porównanie bez ogonków i wielkości liter, "
                                 "spacja i podkreślenie równoważne myślnikowi. "
                                 "UWAGA: kolumna `dziedzina` jest w bazie "
                                 "wypełniona wybiórczo — rekord bez dziedziny "
                                 "nie przechodzi tego filtru",
                  "oneOf": [{"type": "string"},
                            {"type": "array", "items": {"type": "string"}}]},
    "rok_od": {"type": "integer", "minimum": 1900, "maximum": 2100,
               "description": "najwcześniejszy rok orzeczenia (alias: data_od "
                              "w postaci RRRR-MM-DD)"},
    "rok_do": {"type": "integer", "minimum": 1900, "maximum": 2100,
               "description": "najpóźniejszy rok orzeczenia (alias: data_do)"},
    "od": {"type": "integer", "minimum": 0, "maximum": 1000, "default": 0,
           "description": "stronicowanie — ile dopasowań pominąć"},
}


_JEDNOSTKA_OPENAPI = {
    "type": "string",
    "description": "jednostka redakcyjna w dowolnym zapisie: \"415\", "
                   "\"art. 415\", \"Art. 415\", \"artykuł 415\", \"385¹\" "
                   "(także 385^1, 385(1), 385[1]) oraz zapis z członem "
                   "niższym: \"52 § 1 pkt 1\", \"12 ust. 2 lit. a\"",
}


def _cialo(wlasciwosci: dict, wymagane: list[str]) -> dict:
    return {"required": True, "content": {"application/json": {"schema": {
        "type": "object", "required": wymagane, "properties": wlasciwosci}}}}


def opis_openapi() -> dict:
    """Specyfikacja OpenAPI 3.1 API LEX — trasa GET /openapi."""
    z_filtrami = dict(_FILTRY_OPENAPI)
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Danaco LEX — API kolekcji źródeł prawa",
            "version": WERSJA_KONTRAKTU,
            "description":
                "Warstwa dostępowa nad kolekcją Danaco LEX (akty, artykuły, "
                "orzeczenia, komentarze, linie orzecznicze). Nasłuch wyłącznie "
                "na łączu prywatnym. Odpowiedzi są rozszerzane wyłącznie przez "
                "DOPISYWANIE pól — istniejące pola nie znikają i nie zmieniają "
                "typu.\n\n"
                "Rozszerzenia 1.7 (05.09.2026): filtry orzecznictwa "
                "(sad_typ, rodzaj, dziedzina, rok_od/rok_do) i stronicowanie (od) w "
                "/szukaj, /orzecznictwo i /szukaj_pakiet; pole `przypis` "
                "(gotowa postać do cytowania) przy orzeczeniach i przepisach; "
                "blok `brzmienie_na_dzien` w /aktualnosc przy podanej dacie.\n\n"
                "Rozszerzenia 1.8 (07.09.2026, W-25 i W-21):\n"
                "• pole `jednostka` przyjmuje każdą postać zapisu — „415”, "
                "„art. 415”, „Art. 415”, „artykuł 415”, „385¹” oraz zapis "
                "z członem niższym („52 § 1 pkt 1”); przy postaci innej niż "
                "goły numer odpowiedź niesie `jednostka_zapytana`, "
                "`jednostka_numer`, `czlony` i `fragment` (człon wycięty "
                "z treści artykułu; null, gdy członu w niej nie ma);\n"
                "• `/aktualnosc` przy dacie sprzed najstarszej znanej wersji "
                "aktu podaje NAJSTARSZE ZNANE brzmienie z polami "
                "`z_najstarszej_wersji`, `najstarsza_znana_wersja` "
                "i `zastrzezenie` zamiast `znaleziono: false`;\n"
                "• odpowiedzi wyszukiwania niosą `liczba_wszystkich` "
                "(w /szukaj_pakiet: `liczba_wszystkich_orzecznictwo`) — "
                "dokładną liczbę orzeczeń trafiających frazę w warstwie "
                "pełnotekstowej, z filtrami wstawionymi do zapytania SQL — "
                "oraz `liczba_wszystkich_dokladna` i "
                "`liczba_wszystkich_podstawa` mówiące, co policzono (przy "
                "frazie pospolitej licznik zatrzymuje się na sufitze i podaje "
                "„co najmniej”, a przy przekroczeniu budżetu — null);\n"
                "• bufor wyników w procesie: powtórzone zapytanie wraca "
                "z polami `z_bufora` i `bufor_wiek_s`, unieważniany zmianą "
                "bazy i TTL (liczniki w /zdrowie);\n"
                "• puste zapytanie, same spacje i sama interpunkcja albo "
                "wyłącznie wyrazy pospolite → 400 z powodem (dawniej 200 "
                "i lista przypadkowych trafień).",
        },
        "servers": [{"url": "http://10.66.0.2:8761",
                     "description": "danaco-data, łącze prywatne WireGuard"}],
        "components": {
            "securitySchemes": {
                "token": {"type": "apiKey", "in": "header",
                          "name": "X-Danaco-Lex-Token",
                          "description": "token pełny albo tylko-odczyt"},
                "kluczB2B": {"type": "apiKey", "in": "header",
                             "name": "X-Danaco-Klucz",
                             "description": "klucz klienta B2B (limit dzienny)"},
            },
            "schemas": {
                "Przypis": {"type": "string", "nullable": True,
                            "description": "gotowa postać do cytowania, np. "
                                           "„Uchwała Sądu Najwyższego z 13 maja "
                                           "2022 r., sygn. III CZP 46/22” albo "
                                           "„art. 118 Kodeksu cywilnego "
                                           "(Dz.U. 1964 nr 16 poz. 93)”"},
                "Stronicowanie": {"type": "object", "properties": {
                    "od": {"type": "integer"}, "ile": {"type": "integer"},
                    "zwrocono": {"type": "integer"},
                    "dopasowanych_w_oknie": {"type": "integer"},
                    "okno_kandydatow": {"type": "integer"},
                    "wiecej": {"type": "boolean"}}},
            },
        },
        "security": [{"token": []}, {"kluczB2B": []}],
        "paths": {
            "/zdrowie": {"get": {
                "summary": "Kontrola procesu bez dotykania bazy",
                "responses": {"200": {"description": "stan procesu"}}}},
            "/stan": {"get": {
                "summary": "Liczniki bazy (bufor procesu, TTL)",
                "responses": {"200": {"description": "stan_bazy, stan_z, "
                                                     "stan_ttl_s"}}}},
            "/manifest": {"get": {
                "summary": "Manifest bazy do synchronizacji",
                "responses": {"200": {"description": "manifest"}}}},
            "/openapi": {"get": {
                "summary": "Ta specyfikacja (także /openapi.json)",
                "responses": {"200": {"description": "OpenAPI 3.1"}}}},
            "/dokumentacja": {"get": {
                "summary": "Ta specyfikacja jako strona do czytania",
                "responses": {"200": {"description": "strona HTML"}}}},
            "/szukaj_pakiet": {"post": {
                "summary": "Pakiet czterech typów źródeł ze wspólnym rankingiem",
                "requestBody": _cialo({
                    "zapytanie": {"type": "string"},
                    "limit_przepisy": {"type": "integer", "minimum": 1,
                                       "maximum": 50},
                    "limit_orzeczenia": {"type": "integer", "minimum": 1,
                                         "maximum": 50},
                    "limit_komentarze": {"type": "integer", "minimum": 1,
                                         "maximum": 50},
                    "limit_linie": {"type": "integer", "minimum": 1,
                                    "maximum": 50},
                    "typy": {"type": "array", "items": {"type": "string",
                             "enum": ["artykul", "orzeczenie", "komentarz",
                                      "linia"]}},
                    **z_filtrami}, ["zapytanie"]),
                "responses": {"200": {"description":
                    "przepis, orzecznictwo, komentarze, linie, znaleziono, "
                    "fraza, trasa, liczba_wszystkich_orzecznictwo, "
                    "liczba_wszystkich_podstawa; przy podanych filtrach "
                    "dochodzą `filtry` i `stronicowanie`"},
                              "400": {"description": "zapytanie bez słowa "
                                      "wyszukiwania"}}}},
            "/szukaj": {"post": {
                "summary": "Lista jednego zakresu (albo pakiet dla „wszystko”)",
                "requestBody": _cialo({
                    "zapytanie": {"type": "string"},
                    "zakres": {"type": "string",
                               "description": "wszystko | przepisy | "
                                              "orzeczenia | komentarze | linie"},
                    "liczba": {"type": "integer"},
                    **z_filtrami}, ["zapytanie"]),
                "responses": {"200": {"description":
                    "tekstowo, pojeciowo, liczba_wszystkich, "
                    "liczba_wszystkich_dokladna, liczba_wszystkich_podstawa; "
                    "przy powtórzeniu z bufora "
                    "z_bufora i bufor_wiek_s"},
                              "400": {"description": "nieznany zakres albo "
                                      "zapytanie bez słowa wyszukiwania"}}}},
            "/orzecznictwo": {"post": {
                "summary": "Wyszukiwanie w orzecznictwie",
                "requestBody": _cialo({"zapytanie": {"type": "string"},
                                       "liczba": {"type": "integer"},
                                       **z_filtrami}, ["zapytanie"]),
                "responses": {"200": {"description":
                    "tekstowo, pojeciowo, liczba_wszystkich, "
                    "liczba_wszystkich_dokladna, liczba_wszystkich_podstawa"},
                              "400": {"description": "zapytanie bez słowa "
                                      "wyszukiwania"}}}},
            "/artykul": {"post": {
                "summary": "Jednostka redakcyjna aktu po kluczu",
                "requestBody": _cialo({"akt": {"type": "string"},
                                       "jednostka": _JEDNOSTKA_OPENAPI},
                                      ["akt"]),
                "responses": {"200": {"description":
                    "znaleziono, treść; przy zapisie innym niż goły numer — "
                    "jednostka_zapytana, jednostka_numer, czlony, fragment, "
                    "zastrzezenie_jednostki"}}}},
            "/aktualnosc": {"post": {
                "summary": "Metryka aktu; przy podanej dacie — brzmienie "
                           "jednostki na ten dzień",
                "requestBody": _cialo({
                    "akt": {"type": "string"},
                    "jednostka": _JEDNOSTKA_OPENAPI,
                    "data": {"type": "string", "format": "date",
                             "description": "RRRR-MM-DD; z jednostką włącza "
                                            "blok `brzmienie_na_dzien` "
                                            "(typy tekstu: U — ujednolicony, "
                                            "T — jednolity, O — ogłoszony, "
                                            "H — historyczny zastany)"}},
                    ["akt"]),
                "responses": {"200": {"description":
                    "znaleziono, artykul, metryka_aktu, data_zapytania, "
                    "zastrzezenie; opcjonalnie brzmienie_na_dzien — a przy "
                    "dacie sprzed najstarszej znanej wersji aktu także "
                    "z_najstarszej_wersji, najstarsza_znana_wersja "
                    "i zastrzezenie w tym bloku"}}}},
            "/orzeczenie": {"post": {
                "summary": "Orzeczenie po sygnaturze albo id, ze stronicowaniem "
                           "tekstu",
                "requestBody": _cialo({"sygnatura": {"type": "string"},
                                       "id": {"type": "integer"},
                                       "od": {"type": "integer"},
                                       "dlugosc": {"type": "integer"}}, []),
                "responses": {"200": {"description": "znaleziono, metryka, tekst"},
                              "400": {"description": "brak sygnatury i id"}}}},
            "/komentarz": {"post": {
                "summary": "Komentarze do jednostki redakcyjnej",
                "requestBody": _cialo({"akt": {"type": "string"},
                                       "jednostka": {"type": "string"}},
                                      ["akt"]),
                "responses": {"200": {"description": "komentarze"}}}},
            "/prowenancja": {"post": {
                "summary": "Kontrola prowenancji orzeczenia",
                "requestBody": _cialo({"sygnatura": {"type": "string"}},
                                      ["sygnatura"]),
                "responses": {"200": {"description": "prowenancja, orzeczenie"}}}},
            "/wiernosc": {"post": {
                "summary": "Wierność cytatu wobec tekstu orzeczenia",
                "requestBody": _cialo({"teza": {"type": "string"},
                                       "sygnatura": {"type": "string"}},
                                      ["teza", "sygnatura"]),
                "responses": {"200": {"description": "ocena wierności"}}}},
            "/pakiet": {"post": {
                "summary": "Pakiet dla zagadnienia albo wskazanego przepisu",
                "requestBody": _cialo({"zagadnienie": {"type": "string"}},
                                      ["zagadnienie"]),
                "responses": {"200": {"description": "pakiet"}}}},
            "/eksport": {"post": {
                "summary": "Wskazanie (przepis albo orzeczenie) do eksportu",
                "requestBody": _cialo({"wskazanie": {"type": "string"}}, []),
                "responses": {"200": {"description": "rodzaj, tresc"}}}},
            "/synchronizacja": {"post": {
                "summary": "Różnica wobec przekazanego manifestu",
                "requestBody": _cialo({"manifest_poprzedni": {"type": "object"}},
                                      []),
                "responses": {"200": {"description": "różnica albo manifest"}}}},
            "/subskrypcje": {"post": {
                "summary": "Zapis subskrypcji (wyłącznie token pełny)",
                "requestBody": _cialo({}, []),
                "responses": {"200": {"description": "potwierdzenie"},
                              "401": {"description": "brak uprawnienia"}}}},
        },
    }


def strona_dokumentacji() -> bytes:
    """Krótka strona HTML pod GET /dokumentacja (szturm 05.09.2026, kat. 11).

    Budowana Z opisu OpenAPI, a nie obok niego — dzięki temu nie może się z nim
    rozjechać: nowa trasa albo nowy filtr pojawia się na stronie sam. Bez
    zewnętrznych zasobów (proces nasłuchuje na łączu prywatnym i nie ma wyjścia
    w świat), bez bazy — odpowiada także w czasie rozgrzewki."""
    from html import escape as _e

    opis = opis_openapi()
    wiersze = []
    for sciezka, metody in sorted(opis["paths"].items()):
        for metoda, szczegoly in metody.items():
            pola = ((szczegoly.get("requestBody") or {}).get("content", {})
                    .get("application/json", {}).get("schema", {})
                    .get("properties", {}))
            wymagane = set(((szczegoly.get("requestBody") or {})
                            .get("content", {}).get("application/json", {})
                            .get("schema", {}).get("required", [])))
            nazwy = ", ".join(
                (f"<b>{_e(p)}</b>" if p in wymagane else _e(p))
                for p in pola) or "<i>bez ciała</i>"
            wiersze.append(
                f"<tr><td><code>{metoda.upper()} {_e(sciezka)}</code></td>"
                f"<td>{_e(szczegoly.get('summary', ''))}</td>"
                f"<td class='p'>{nazwy}</td></tr>")

    filtry = "".join(
        f"<tr><td><code>{_e(nazwa)}</code></td><td>{_e(cecha.get('description', ''))}"
        "</td></tr>"
        for nazwa, cecha in _FILTRY_OPENAPI.items())

    html = f"""<!doctype html><html lang="pl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Danaco LEX — API {_e(WERSJA_KONTRAKTU)}</title>
<style>
:root{{color-scheme:light dark;--t:#14181d;--m:#5d6672;--l:#d9dee5;--b:#fbfcfd}}
@media(prefers-color-scheme:dark){{:root{{--t:#e8ecf1;--m:#98a3b1;--l:#2b323b;--b:#12161b}}}}
body{{margin:0;background:var(--b);color:var(--t);font:15px/1.6 system-ui,
 -apple-system,"Segoe UI",Roboto,sans-serif}}
main{{max-width:60rem;margin:0 auto;padding:2.5rem 1.25rem 4rem}}
h1{{font-size:1.5rem;margin:0 0 .25rem}}h2{{font-size:1.05rem;margin:2.25rem 0 .6rem;
 letter-spacing:.02em;text-transform:uppercase;color:var(--m)}}
p.lead{{color:var(--m);margin:0 0 1.5rem}}
.tab{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:14px}}
th,td{{text-align:left;padding:.5rem .7rem;border-bottom:1px solid var(--l);
 vertical-align:top}}th{{color:var(--m);font-weight:600;font-size:12.5px;
 text-transform:uppercase;letter-spacing:.03em}}
code{{font:13px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace}}
td.p{{color:var(--m)}}td.p b{{color:var(--t)}}
pre{{background:color-mix(in srgb,var(--t) 6%,transparent);padding:.9rem 1rem;
 border-radius:6px;overflow-x:auto;font-size:13px}}
footer{{margin-top:3rem;padding-top:1rem;border-top:1px solid var(--l);
 color:var(--m);font-size:13px}}
</style><main>
<h1>Danaco LEX — API kolekcji źródeł prawa</h1>
<p class="lead">Wersja kontraktu <code>{_e(WERSJA_KONTRAKTU)}</code>. Nasłuch
wyłącznie na łączu prywatnym. Pełna specyfikacja maszynowa:
<a href="/openapi.json">/openapi.json</a>. Odpowiedzi rozszerzamy wyłącznie
przez <b>dopisywanie</b> pól — istniejące pole nigdy nie znika i nie zmienia typu.</p>

<h2>Uwierzytelnienie</h2>
<p>Nagłówek <code>X-Danaco-Lex-Token</code> (token pełny albo tylko-odczyt;
tylko-odczyt nie sięga <code>/subskrypcje</code>) albo
<code>X-Danaco-Klucz</code> — klucz klienta B2B z limitem dziennym
(po przekroczeniu: 429).</p>

<h2>Trasy</h2>
<div class="tab"><table><tr><th>Trasa</th><th>Do czego</th>
<th>Pola ciała (pogrubione = wymagane)</th></tr>{''.join(wiersze)}</table></div>

<h2>Filtry orzecznictwa i stronicowanie</h2>
<p>Pola opcjonalne w <code>/szukaj</code>, <code>/orzecznictwo</code> i
<code>/szukaj_pakiet</code>. Bez nich odpowiedź ma kształt sprzed ich
wprowadzenia. Odsiew działa <b>po</b> fuzji wyników: przy aktywnym filtrze
silnik dostaje szersze okno kandydatów (do {_MAKS_KANDYDATOW}), a odpowiedź
niesie dodatkowo <code>filtry</code> i <code>stronicowanie</code>
(<code>od</code>, <code>ile</code>, <code>zwrocono</code>,
<code>dopasowanych_w_oknie</code>, <code>okno_kandydatow</code>,
<code>wiecej</code>).</p>
<div class="tab"><table><tr><th>Pole</th><th>Znaczenie</th></tr>{filtry}</table></div>

<h2>Gotowy przypis</h2>
<p>Każdy rekord orzeczenia i przepisu niesie pole <code>przypis</code> —
postać nadającą się do wklejenia do pisma, złożoną z pełnej nazwy aktu
(<code>lex_nazwy</code>) albo z rodzaju, sądu w dopełniaczu, daty słownie
i sygnatury.</p>

<h2>Przykład</h2>
<pre>curl -s http://10.66.0.2:8761/szukaj \\
  -H 'X-Danaco-Lex-Token: &lt;token&gt;' -H 'Content-Type: application/json' \\
  -d '{{"zapytanie":"zadośćuczynienie","zakres":"orzeczenie","liczba":10,
       "sad_typ":["SN","SA"],"rodzaj":"wyrok","dziedzina":"cywilne",
       "rok_od":2015,"od":0}}'</pre>

<footer>Danaco Core CRS v1.0.0 / © Danaco Holding Group</footer>
</main></html>"""
    return html.encode("utf-8")


def _szukaj_po_filtrach(nawig, odp: dict, filtry: "Filtry",
                        limit: int, fraza: str | None = None) -> dict:
    """Odsiew i strona dla odpowiedzi /szukaj i /orzecznictwo (listy
    `tekstowo` i `pojeciowo`). Bez aktywnych filtrów zostaje sam licznik
    `liczba_wszystkich` (W-25) — kolejność i treść pozycji bez zmian."""
    if not isinstance(odp, dict):
        return odp
    if fraza:
        odp.update(liczba_trafien(nawig.con, fraza, filtry))
    if not filtry.aktywne:
        # ZMIANA 07.09.2026 (W-36): bez filtrów lista wracała w całości, jaką
        # oddał silnik — dla `art. 415 kc` 50 orzeczeń przy `liczba: 10`, bo
        # trasa klucza w silniku nie stosuje limitu. Pole `liczba` jest umową
        # z klientem, więc API przycina listę niezależnie od tego, ile pozycji
        # policzył silnik. Nadmiar zostaje policzony w `liczba_wszystkich`.
        for klucz in ("tekstowo", "pojeciowo"):
            rekordy = odp.get(klucz)
            if isinstance(rekordy, list) and len(rekordy) > limit:
                odp[klucz] = rekordy[:limit]
        return odp
    stronicowanie = {}
    for klucz in ("tekstowo", "pojeciowo"):
        rekordy = odp.get(klucz)
        if not isinstance(rekordy, list):
            continue
        _uzupelnij_orzeczenia(nawig.con, rekordy)
        odp[klucz], stronicowanie[klucz] = filtry.zastosuj(rekordy, limit)
    odp["filtry"] = filtry.opis()
    odp["stronicowanie"] = stronicowanie
    return odp


def _pakiet_po_filtrach(nawig, odp: dict, filtry: "Filtry",
                        limit: int, fraza: str | None = None) -> dict:
    """Odsiew i strona dla sekcji `orzecznictwo` pakietu. Pozostałe sekcje
    (przepis, komentarze, linie) nietknięte — filtry dotyczą orzecznictwa."""
    if not isinstance(odp, dict):
        return odp
    if fraza:
        licznik = liczba_trafien(nawig.con, fraza, filtry)
        licznik["liczba_wszystkich_orzecznictwo"] = licznik.pop(
            "liczba_wszystkich")            # w pakiecie licznik dotyczy sekcji
        odp.update(licznik)
    if filtry.aktywne:
        rekordy = odp.get("orzecznictwo")
        if isinstance(rekordy, list):
            _uzupelnij_orzeczenia(nawig.con, rekordy)
            odp["orzecznictwo"], opis = filtry.zastosuj(rekordy, limit)
            odp["filtry"] = filtry.opis()
            odp["stronicowanie"] = {"orzecznictwo": opis}
    else:
        # ZMIANA 07.09.2026 (W-36): patrz `_szukaj_po_filtrach` — limit sekcji
        # obowiązuje także wtedy, gdy nie podano żadnego filtru.
        rekordy = odp.get("orzecznictwo")
        if isinstance(rekordy, list) and len(rekordy) > limit:
            odp["orzecznictwo"] = rekordy[:limit]
    return _dopisz_przypisy(nawig.con, odp)


# ZMIANA 07.09.2026 (W-25): te same zapytania liczyły się od zera — pomiar
# 20:26 („zasiedzenie służebności przesyłu"): 0,60 s i 0,61 s pod rząd. Bufor
# w procesie: klucz trasa+ciało, unieważnia go znak wodny bazy (MAX(id), 0,00 s)
# i TTL. Trafienie omija bramkę i silnik.
BUFOR_TTL_S = float(os.environ.get("DANACO_LEX_BUFOR_TTL_S", "300"))
BUFOR_POZYCJI = int(os.environ.get("DANACO_LEX_BUFOR_POZYCJI", "128"))
BUFOR_MAKS_ZNAKOW = int(os.environ.get("DANACO_LEX_BUFOR_MAKS_ZNAKOW", "200000"))
TRASY_BUFOROWANE = frozenset({"/szukaj", "/szukaj_pakiet", "/orzecznictwo",
                              "/pakiet"})
_ZNAK_BAZY_TTL_S = 5.0
_bufor_rygiel = threading.Lock()
_bufor_wynikow: "OrderedDict[str, tuple]" = OrderedDict()
_bufor_liczniki = {"trafienia": 0, "chybienia": 0, "zapisy": 0,
                   "pominiete_rozmiarem": 0}
_znak_bazy_stan: tuple[float, str] | None = None


def _znak_bazy() -> str:
    """Znak wodny bazy — po jego zmianie bufor wyników jest nieważny.
    Odświeżany najwyżej co _ZNAK_BAZY_TTL_S, żeby nie pytać bazy co żądanie."""
    global _znak_bazy_stan
    b = _znak_bazy_stan
    if b is not None and time.time() - b[0] < _ZNAK_BAZY_TTL_S:
        return b[1]
    try:
        w = nawigator().con.execute(
            "SELECT (SELECT MAX(id) FROM orzeczenia), "
            "(SELECT MAX(id) FROM artykuly)").fetchone()
        znak = f"{w[0]}/{w[1]}"
    except sqlite3.Error:
        znak = ""
    _znak_bazy_stan = (time.time(), znak)
    return znak


def _klucz_bufora(sciezka: str, dane: dict) -> str | None:
    try:
        return sciezka + "|" + json.dumps(dane, sort_keys=True,
                                          ensure_ascii=False)
    except (TypeError, ValueError):
        return None


def _wynik_z_bufora(sciezka: str, dane: dict):
    if sciezka not in TRASY_BUFOROWANE or BUFOR_TTL_S <= 0:
        return None
    klucz = _klucz_bufora(sciezka, dane)
    if klucz is None:
        return None
    with _bufor_rygiel:
        wpis = _bufor_wynikow.get(klucz)
        if wpis is None:
            _bufor_liczniki["chybienia"] += 1
            return None
        policzono, znak, odp = wpis
        wiek = time.time() - policzono
        if wiek > BUFOR_TTL_S or znak != _znak_bazy():
            _bufor_wynikow.pop(klucz, None)
            _bufor_liczniki["chybienia"] += 1
            return None
        _bufor_wynikow.move_to_end(klucz)
        _bufor_liczniki["trafienia"] += 1
    kopia = dict(odp)
    kopia["z_bufora"] = True
    kopia["bufor_wiek_s"] = round(wiek, 1)
    return kopia


def _wynik_do_bufora(sciezka: str, dane: dict, odp) -> None:
    if (sciezka not in TRASY_BUFOROWANE or BUFOR_TTL_S <= 0
            or not isinstance(odp, dict)):
        return
    klucz = _klucz_bufora(sciezka, dane)
    if klucz is None:
        return
    try:
        if len(json.dumps(odp, ensure_ascii=False)) > BUFOR_MAKS_ZNAKOW:
            with _bufor_rygiel:
                _bufor_liczniki["pominiete_rozmiarem"] += 1
            return
    except (TypeError, ValueError):
        return
    with _bufor_rygiel:
        _bufor_wynikow[klucz] = (time.time(), _znak_bazy(), odp)
        _bufor_wynikow.move_to_end(klucz)
        _bufor_liczniki["zapisy"] += 1
        while len(_bufor_wynikow) > BUFOR_POZYCJI:
            _bufor_wynikow.popitem(last=False)


def obsluz(sciezka: str, dane: dict) -> dict:
    """Rozdział żądań na czynności silnika. Zwraca treść odpowiedzi.
    Trasy ciężkie przechodzą przez bramkę współbieżności; odpowiedź z bufora
    omija i bramkę, i silnik."""
    z_bufora = _wynik_z_bufora(sciezka, dane)
    if z_bufora is not None:
        return z_bufora
    if sciezka in TRASY_CIEZKIE:
        if not _rozgrzany:
            raise Rozgrzewka()
        if not _BRAMKA.acquire(timeout=BRAMKA_CZEKAJ_S):
            raise Przeciazenie()
        try:
            odp = _obsluz(sciezka, dane)
        finally:
            _BRAMKA.release()
    else:
        odp = _obsluz(sciezka, dane)
    _wynik_do_bufora(sciezka, dane, odp)
    return odp


class _CzasMinal(Exception):
    """Budzet czasu na liczenie linii wyczerpany — oddajemy, co mamy."""


@contextlib.contextmanager
def _budzet_czasu(con, sekundy):
    """Twardy limit zegarowy na zapytania SQLite w tym bloku.

    POWOD (pomiar 05.09.2026 16:2x): /linia_orzecznicza konczylo sie w 8,7 s dla
    "zasiedzenie sluzebnosci przesylu" i 10,3 s dla "dobra wiara posiadacza",
    ale dla "wypowiedzenie umowy o pracę" NIE KONCZYLO SIE w 120 s. Roznica nie
    jest w liczbie kandydatow (LIMIT 400 jest ten sam) tylko w liczbie wierszy,
    ktore bm25 musi ocenic ZANIM LIMIT cokolwiek utnie: fraza pospolita trafia
    w setki tysiecy orzeczen. Bez limitu trasa wisi, a sekcja linii jest juz na
    obu witrynach — wiszaca trasa to wada produkcyjna.

    Zamiast zgadywac, ile kandydatow "wystarczy", stawiamy zegar: gdy czas minie,
    SQLite przerywa zapytanie (`OperationalError: interrupted`), a trasa oddaje
    material zebrany do tej pory z jawnym `przerwano_czas`. Nigdy nie wisi
    i nigdy nie udaje, ze policzyla calosc.
    """
    koniec = time.monotonic() + sekundy
    def _kontrola():
        return 1 if time.monotonic() > koniec else 0
    con.set_progress_handler(_kontrola, 20000)
    try:
        yield
    finally:
        con.set_progress_handler(None, 0)


def _odsiej_pakiet(fraza, pakiet):
    """Zdejmuje z KAŻDEJ sekcji pakietu trafienia poniżej progu i przelicza
    `znaleziono`. Powód: `/pakiet` dla frazy bez znaczenia („zzzqqqxxx")
    oddawał 5 przepisow, 8 orzeczen, 3 komentarze i 2 linie — wszystko z ranga
    0,01639, czyli podloga scalania rankingow — przy `znaleziono: true`.
    Witryna odsiewala to u siebie, silnik czytal API wprost i pokazywal smiec.
    Filtr dotyczy LISTY, nie tresci: zaden wynik nie jest skracany."""
    if not isinstance(pakiet, dict):
        return pakiet
    zostalo = 0
    for klucz, wartosc in list(pakiet.items()):
        if not isinstance(wartosc, list):
            continue
        pakiet[klucz] = lex_prog_trafnosci.odsiej(fraza, wartosc)
        zostalo += len(pakiet[klucz])
    if "znaleziono" in pakiet:
        pakiet["znaleziono"] = zostalo > 0
    if zostalo == 0:
        pakiet["powod_pustki"] = ("zadne trafienie nie przeszlo progu trafnosci "
                                  "— fraza nie ma pokrycia w bazie")
    return pakiet



# ─────────────────────────────────────────────────────────────────────────────
# LINIA ORZECZNICZA — jeden skan frazy zamiast sześciu (P-8, 07.09.2026, W-26)
#
# Stan zastany: trasa `/linia_orzecznicza` wykonywała SZEŚĆ niezależnych skanów
# `fts_orzeczenia MATCH` na tę samą frazę — jeden na filary (LIMIT 400), jeden
# na skalę (LIMIT 5000) i po jednym na każdy z czterech filarów. Pomiar 07.09:
# „wypowiedzenie umowy o pracę" 28,15 s (limit 25 s, wynik ucięty),
# „odsetki za opóźnienie w transakcjach handlowych" 20,68 s. Strona `/szukaj`
# witryny czeka na tę trasę, więc jej koszt widział użytkownik: 19 s.
#
# Pomiar przyczyny (07.09, baza w spoczynku): pojedynczy skan tej samej frazy
# kosztuje 4,35 s przy zimnym buforze stron i 0,39 s przy ciepłym; liczba trafień
# to 19 101, nie setki tysięcy. Wąskim gardłem jest WEJŚCIE-WYJŚCIE indeksu, nie
# ocena bm25 — więc sześć skanów to sześciokrotnie zapłacony ten sam koszt.
#
# Rozwiązanie: JEDEN skan frazy (pula kandydatów), z którego biorą się i skala,
# i filary, i dopasowanie powołań; liczba powołań filaru z gotowej tabeli
# pochodnej `aut.orzeczenia_autorytet` zamiast `COUNT(*)` po `orzeczenie_cytuje`.
# Do tego bufor wyniku w osobnym pliku (`lex_linie_bufor.db`), unieważniany
# znakiem wodnym grafu powołań — powtórzenie frazy kosztuje milisekundy.
#
# Granica, którą trzeba nazwać wprost: procent dopasowania liczy się w PULI
# `LINIA_PULA` najlepiej dopasowanych orzeczeń. Powołanie spoza puli dostaje
# `dopasowanie_procent: null` i pole `poza_pula: true` — nie udajemy pomiaru,
# którego nie zrobiliśmy.
LINIA_PULA = int(os.environ.get("DANACO_LEX_LINIA_PULA", "20000"))
LINIA_BUFOR_PLIK = os.environ.get(
    "DANACO_LEX_LINIA_BUFOR", "/srv/danaco/baza-lex/dane/lex_linie_bufor.db")
LINIA_BUFOR_TTL_S = int(os.environ.get("DANACO_LEX_LINIA_BUFOR_TTL", "604800"))
_LINIA_BUFOR_LOCK = threading.Lock()
_LINIA_BUFOR_CON = None


def _linia_bufor_con():
    """Połączenie do bufora linii. Osobny plik, bo API otwiera lex.db i plik
    autorytetu tylko do odczytu, a bufor jest jedyną rzeczą, którą API zapisuje.
    Poza `lex.db`, więc nie dotyka rygla zapisu i nie konkuruje z zasilaniem."""
    global _LINIA_BUFOR_CON
    if _LINIA_BUFOR_CON is not None:
        return _LINIA_BUFOR_CON
    try:
        con = sqlite3.connect(LINIA_BUFOR_PLIK, check_same_thread=False, timeout=5)
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA busy_timeout=3000")
        con.execute("CREATE TABLE IF NOT EXISTS linia_bufor("
                    "klucz TEXT PRIMARY KEY, wynik TEXT NOT NULL, "
                    "policzono TEXT NOT NULL, znak_grafu TEXT)")
        _LINIA_BUFOR_CON = con
    except sqlite3.Error:
        _LINIA_BUFOR_CON = None
    return _LINIA_BUFOR_CON


def _znak_grafu(con) -> str:
    """Znak wodny grafu powołań — po jego zmianie bufor linii jest nieważny."""
    try:
        w = con.execute("SELECT wartosc FROM lex_konfig "
                        "WHERE klucz='graf_powolan.max_id'").fetchone()
        return str(w[0]) if w else ""
    except sqlite3.Error:
        return ""


def _linia_z_bufora(klucz: str, znak: str):
    con = _linia_bufor_con()
    if con is None:
        return None
    try:
        with _LINIA_BUFOR_LOCK:
            w = con.execute("SELECT wynik, policzono, znak_grafu FROM linia_bufor "
                            "WHERE klucz=?", (klucz,)).fetchone()
        if not w or (w[2] or "") != znak:
            return None
        wiek = time.time() - datetime.fromisoformat(w[1]).timestamp()
        if wiek > LINIA_BUFOR_TTL_S:
            return None
        odp = json.loads(w[0])
        odp["z_bufora"] = True
        return odp
    except (sqlite3.Error, ValueError, TypeError):
        return None


def _linia_do_bufora(klucz: str, znak: str, odp: dict) -> None:
    con = _linia_bufor_con()
    if con is None or not odp.get("znaleziono") or odp.get("przerwano_czas"):
        return
    try:
        with _LINIA_BUFOR_LOCK:
            con.execute(
                "INSERT INTO linia_bufor(klucz,wynik,policzono,znak_grafu) "
                "VALUES(?,?,?,?) ON CONFLICT(klucz) DO UPDATE SET "
                "wynik=excluded.wynik, policzono=excluded.policzono, "
                "znak_grafu=excluded.znak_grafu",
                (klucz, json.dumps(odp, ensure_ascii=False),
                 datetime.now(timezone.utc).isoformat(), znak))
            con.commit()
    except (sqlite3.Error, TypeError):
        pass


def _skan_frazy(con, zapytanie, bm25, pula=None):
    """JEDEN skan FTS dla frazy. Zwraca listę (rowid, waga) malejąco po wadze —
    pulę kandydatów, z której korzystają wszystkie części liczenia linii."""
    pula = LINIA_PULA if pula is None else pula
    return con.execute(
        f"SELECT f.rowid, -{bm25} AS w FROM fts_orzeczenia f "
        f"WHERE fts_orzeczenia MATCH ? ORDER BY w DESC LIMIT ?",
        (zapytanie, pula)).fetchall()


def _powolania_filarow(con, ident):
    """Liczba powołań dla kandydatów — z gotowej tabeli pochodnej, gdy jest.
    `aut.orzeczenia_autorytet` ma 534 221 wierszy z policzonymi powołaniami;
    `COUNT(*)` po `orzeczenie_cytuje` (6,4 mln krawędzi) liczyłby to od nowa."""
    if not ident:
        return {}
    znaki = ",".join("?" * len(ident))
    try:
        return dict(con.execute(
            f"SELECT id, powolan FROM aut.orzeczenia_autorytet "
            f"WHERE id IN ({znaki})", ident).fetchall())
    except sqlite3.Error:
        return dict(con.execute(
            f"SELECT cel_id, COUNT(*) FROM orzeczenie_cytuje "
            f"WHERE cel_id IN ({znaki}) GROUP BY cel_id", ident).fetchall())


def _filary_z_puli(con, pula_wierszy, ile=6, kandydatow=400):
    """FILARY linii z gotowej puli skanu — bez powtórnego skanu FTS.
    Reguła oceny bez zmian: dopasowanie do frazy × log10(1 + powołania),
    z progiem trzech powołań (bez powołań nie ma linii, jest pojedynczy wyrok)."""
    import math as _m
    if not pula_wierszy:
        return []
    czolo = pula_wierszy[:kandydatow]
    ident = [r[0] for r in czolo]
    dopas = {r[0]: float(r[1]) for r in czolo}
    powolania = _powolania_filarow(con, ident)
    najlepsze = max(dopas.values()) if dopas else 0.0
    ocenione = []
    for i in ident:
        ile_pow = int(powolania.get(i, 0) or 0)
        if ile_pow < 3:
            continue
        waga = (dopas[i] / najlepsze) if najlepsze else 0.0
        ocenione.append((waga * _m.log10(1 + ile_pow), i, ile_pow))
    ocenione.sort(reverse=True)
    wynik = []
    for _punkty, i, ile_pow in ocenione[:ile]:
        o = con.execute(
            "SELECT sygnatura, COALESCE(sad_norm, sad), sad_typ, rodzaj, "
            "data_wyroku, teza FROM orzeczenia WHERE id=?", (i,)).fetchone()
        if not o:
            continue
        wynik.append({"id": i, "sygnatura": o[0], "sad": o[1], "sad_typ": o[2],
                      "rodzaj": o[3], "data_wyroku": o[4], "teza": o[5],
                      "powolan": ile_pow})
    return wynik


def _powolania_z_puli(con, cel_id, mapa_wag, limit):
    """Powołania filaru uszeregowane dopasowaniem do frazy — bez skanu FTS.
    Zbiór cytujących bierzemy z indeksu `idx_oc_cel`, a wagę z puli skanu.
    Cytujące spoza puli idą na koniec z wagą `None` i znacznikiem `poza_pula`."""
    cytujace = [r[0] for r in con.execute(
        "SELECT DISTINCT zrodlo_id FROM orzeczenie_cytuje WHERE cel_id=?",
        (cel_id,)).fetchall()]
    if not cytujace:
        return []
    w_puli = [(mapa_wag[i], i) for i in cytujace if i in mapa_wag]
    w_puli.sort(reverse=True)
    wybrane = [(i, w) for w, i in w_puli[:limit]]
    if len(wybrane) < limit:
        brak = [i for i in cytujace if i not in mapa_wag][:limit - len(wybrane)]
        wybrane += [(i, None) for i in brak]
    if not wybrane:
        return []
    znaki = ",".join("?" * len(wybrane))
    idy = [i for i, _ in wybrane]
    dane = {r[0]: r for r in con.execute(
        f"SELECT id, sygnatura, COALESCE(sad_norm, sad), sad_typ, rodzaj, "
        f"data_wyroku FROM orzeczenia WHERE id IN ({znaki})", idy).fetchall()}
    return [tuple(dane[i]) + (w,) for i, w in wybrane if i in dane]


def _filary_linii(con, zapytanie, bm25, ile=6, kandydatow=400):
    """FILARY linii orzeczniczej dla zagadnienia: orzeczenia, ktore JEDNOCZESNIE
    trafiaja we fraze i sa najczesciej powolywane przez inne orzeczenia.

    Uwaga Operatora 05.09.2026 15:55: "tak sie wlasnie buduje linie orzecznicze".
    Dotad linie byly wylacznie redakcyjne — 1 115 opracowan, 997 z wykazem
    orzeczen, srednio 9,8 orzeczenia na linie, pisanych recznie i starzejacych sie
    od dnia wydania. Linia liczona z grafu cytowan jest aktualna zawsze, bo kazde
    nowe orzeczenie, ktore powola filar, samo do niej wchodzi.

    Filar = orzeczenie o wysokim dopasowaniu do frazy i wysokiej liczbie powolan.
    Mnozymy jedno przez drugie w skali logarytmicznej, bo liczba powolan ma rozpietosc
    trzech rzedow wielkosci (1..10 101) i bez logarytmu przygniotlaby dopasowanie.
    """
    import math as _m
    wiersze = con.execute(
        f"SELECT f.rowid, -{bm25} AS w FROM fts_orzeczenia f "
        f"WHERE fts_orzeczenia MATCH ? ORDER BY w DESC LIMIT ?",
        (zapytanie, kandydatow)).fetchall()
    if not wiersze:
        return []
    ident = [r[0] for r in wiersze]
    dopas = {r[0]: float(r[1]) for r in wiersze}
    znaki = ",".join("?" * len(ident))
    powolania = dict(con.execute(
        f"SELECT cel_id, COUNT(*) FROM orzeczenie_cytuje "
        f"WHERE cel_id IN ({znaki}) GROUP BY cel_id", ident).fetchall())
    najlepsze = max(dopas.values())
    ocenione = []
    for i in ident:
        ile_pow = int(powolania.get(i, 0))
        if ile_pow < 3:          # bez powolan nie ma linii, jest pojedynczy wyrok
            continue
        waga_dopas = dopas[i] / najlepsze if najlepsze else 0.0
        ocenione.append((waga_dopas * _m.log10(1 + ile_pow), i, ile_pow))
    ocenione.sort(reverse=True)
    wynik = []
    for punkty, i, ile_pow in ocenione[:ile]:
        o = con.execute(
            "SELECT sygnatura, COALESCE(sad_norm, sad), sad_typ, rodzaj, "
            "data_wyroku, teza FROM orzeczenia WHERE id=?", (i,)).fetchone()
        if not o:
            continue
        wynik.append({
            "id": i, "sygnatura": o[0], "sad": o[1], "sad_typ": o[2],
            "rodzaj": o[3], "data_wyroku": o[4],
            "teza": o[5],                      # PELNA, bez ucinania
            "powolan": ile_pow,
            "dopasowanie": round(dopas[i], 3),
        })
    return wynik


def _skala_frazy(con, zapytanie, bm25, prob=5000):
    """Skala, w ktorej procent dopasowania cokolwiek znaczy.

    bm25 sam w sobie nie jest procentem i jego wartosci bezwzgledne nic nie mowia
    (dla "zasiedzenie sluzebnosci przesylu" najlepsze trafienie w bazie to 32,8,
    dla "zabojstwo" 16,1 — ta sama jakosc, inne liczby). Dlatego procent liczymy
    W SKALI TEJ FRAZY: 100 % to najlepsze dopasowanie, jakie fraza w ogole
    osiaga w bazie, 0 % to najslabsze z rozpatrywanego zbioru trafien.
    Pomiar 05.09.2026 dla "zabojstwo": 1 643 trafienia, od 16,14 do 1,09 —
    skala rozroznia, wiec pasek niesie informacje, a nie ozdobe.
    """
    w = con.execute(
        f"WITH t AS (SELECT -{bm25} AS w FROM fts_orzeczenia "
        f"WHERE fts_orzeczenia MATCH ? ORDER BY w DESC LIMIT ?) "
        f"SELECT MAX(w), MIN(w) FROM t", (zapytanie, prob)).fetchone()
    if not w or w[0] is None:
        return None, None
    return float(w[0]), float(w[1])


def _procent_w_skali(wartosc, gora, dol):
    """bm25 -> procent 0-100 w skali frazy. Brak skali = brak procentu
    (zwracamy None zamiast liczby, ktora udawalaby pomiar)."""
    if wartosc is None or gora is None or dol is None:
        return None
    rozpietosc = gora - dol
    if rozpietosc <= 0:
        return 100
    return max(0, min(100, round(100.0 * (wartosc - dol) / rozpietosc)))


def _dopasowanie_powolan(con, cel_id, zapytanie, limit, bm25):
    """Powolania uszeregowane MIARA DOPASOWANIA DO FRAZY, ktorej szuka uzytkownik.

    Decyzja Operatora 05.09.2026 15:50: wyszukiwarka ma dac modelowi przelicznik
    liczbowy dopasowania cytujacych orzeczen do frazy, a model bierze kilka
    najwyzszych ocen. Wczesniejsza wersja liczyla wlasna "waznosc" z rangi sadu,
    rodzaju i swiezosci — to byla heurystyka udajaca donioslosc prawna
    i zostala usunieta.

    Liczymy tym samym bm25, ktorym silnik rankuje orzecznictwo, ale na zbiorze
    zawezonym do cytujacych — dzieki temu ocena jest w tej samej skali co reszta
    wynikow. Pomiar 05.09.2026: uchwala III CZP 49/07 (6371 powolan),
    fraza "zasiedzenie sluzebnosc" — 5,6 s dla calego zbioru.
    """
    sql = (f"WITH cyt AS (SELECT DISTINCT zrodlo_id AS id FROM orzeczenie_cytuje "
           f"WHERE cel_id=?) "
           f"SELECT o.id, o.sygnatura, COALESCE(o.sad_norm, o.sad), o.sad_typ, "
           f"o.rodzaj, o.data_wyroku, -{bm25} AS wynik "
           f"FROM fts_orzeczenia f JOIN cyt ON cyt.id=f.rowid "
           f"JOIN orzeczenia o ON o.id=f.rowid "
           f"WHERE fts_orzeczenia MATCH ? ORDER BY wynik DESC LIMIT ?")
    return con.execute(sql, (cel_id, zapytanie, limit)).fetchall()


def _powolania_bez_frazy(con, cel_id, limit):
    """Gdy pytania o fraze nie ma (np. wejscie wprost na karte orzeczenia),
    nie mamy czego dopasowywac — oddajemy powolania od najnowszych i mowimy
    o tym wprost polem `uszeregowane`. Zadnej wymyslonej miary waznosci."""
    return con.execute(
        "SELECT o.id, o.sygnatura, COALESCE(o.sad_norm, o.sad), o.sad_typ, "
        "o.rodzaj, o.data_wyroku, NULL "
        "FROM orzeczenie_cytuje c JOIN orzeczenia o ON o.id=c.zrodlo_id "
        "WHERE c.cel_id=? ORDER BY o.data_wyroku DESC, o.id DESC LIMIT ?",
        (cel_id, limit)).fetchall()


def _normalizuj_sygn(syg):
    """Normalizacja sygnatury na potrzeby trasy /cytowane_przez.
    Bierzemy funkcje z lex_wspolne, ktora uzywa reszta silnika — zeby ta sama
    sygnatura trafiala w ten sam wiersz co w /orzeczenie. Gdyby jej zabraklo,
    zostaje wariant zachowawczy zamiast cichego bledu."""
    try:
        from lex_wspolne import normalizuj_sygnature
        return normalizuj_sygnature(syg)
    except Exception:                                          # noqa: BLE001
        return " ".join((syg or "").split()).upper()


def _obsluz(sciezka: str, dane: dict) -> dict:
    nawig = nawigator()

    # ── NARZĘDZIE WYSZUKIWANIA Z PARAMETRAMI (05.09.2026) ─────────────────
    # Trzy trasy DODANE; żadna istniejąca nie zmienia zachowania. Cała logika
    # w module `lex_narzedzie.py`, żeby zmiana w pliku produkcyjnym była
    # dopisaniem rozgałęzienia, nie przebudową. Błąd wejścia narzędzia
    # (BladNarzedzia) dziedziczy po ValueError i wychodzi jako 400 z treścią.
    if sciezka in TRASY_NARZEDZIA:
        import lex_narzedzie                        # noqa: PLC0415
        try:
            if sciezka == "/narzedzie_szukaj":
                return lex_narzedzie.narzedzie_szukaj(nawig, dane)
            if sciezka == "/akt_spis":
                return lex_narzedzie.akt_spis(nawig, dane)
            return lex_narzedzie.akt_nawigacja(nawig, dane)
        except lex_narzedzie.BladNarzedzia as blad:
            raise BladWejscia(str(blad)) from None

    if sciezka == "/stan":
        stan, policzono = _stan_z_buforem(nawig)
        odp = {"stan_bazy": stan,
               "stan_z": datetime.fromtimestamp(policzono, STREFA_PL).isoformat(
                   timespec="seconds"),
               "stan_ttl_s": int(_STAN_TTL_S),
               "baza": SCIEZKA_BAZY, "nasluch": "łącze prywatne",
               "wersja_kontraktu": WERSJA_KONTRAKTU}
        # ZMIANA 05.09.2026: `stan_buforow()` bierze globalny rygiel zasobów
        # warstwy znaczeniowej (lex_hybryda._RYGIEL_ZASOBOW), który bywa zajęty
        # przez trwające wyszukiwanie albo wczytywanie magazynu — i wtedy CAŁA
        # trasa /stan stała, mimo gotowego bufora liczników (pomiar 09:17:
        # ponad 25 s przy pustej bramce). Podgląd diagnostyczny nie może
        # blokować odpowiedzi: bierzemy go najwyżej przez 2 s.
        # 05.09.2026 (etap 5): rygiel zasobów jest zajęty niemal stale, więc
        # 2 s budżetu było płacone przy każdym wywołaniu — 0,5 s wystarczy,
        # a podgląd i tak jest diagnostyczny (przy zajętym ryglu: komunikat).
        odp["bufor_procesu"] = _podglad_buforow(0.5)
        return odp

    if sciezka == "/szukaj":
        zapytanie = _fraza(dane)              # W-21: bramka wejścia
        zakres = _tekst(dane, "zakres", wymagane=False, domyslne="wszystko",
                        dozwol_none=True)
        liczba = _liczba(dane, "liczba", 10, 1, 50)
        filtry = Filtry(dane)                  # etap 5: filtry + stronicowanie
        if zakres is None or zakres.strip().lower() in ("wszystko", ""):
            odp = nawig.szukaj_pakiet(
                zapytanie, limit_orzeczenia=filtry.okno(liczba))
            return _pakiet_po_filtrach(nawig, odp, filtry, liczba, zapytanie)
        typ = typ_zakresu(zakres)
        if typ is None:                        # dawniej 200 z `_blad: nieznany typ`
            raise BladWejscia(f"nieznany zakres {zakres.strip()!r}; dozwolone: "
                              f"wszystko, {NAZWY_ZAKRESOW}")
        if typ not in TYPY_SZUKAJ:
            raise BladWejscia(f"zakres {zakres.strip()!r} nie ma listy w /szukaj — "
                              "użyj /szukaj_pakiet z polem typy: [\"linie\"]")
        # 1.6 (etap 3 audytu bazy): zakres `linie` ma listę (lex_wspolne.ZAKRESY
        # w_szukaj); odpowiedź niesie `znaleziono`, przy rozpoznanej sygnaturze /
        # przepisie — `trasa` klucza; nieistniejąca sygnatura → znaleziono=false.
        odp = nawig.szukaj(zapytanie, typ=typ,
                           limit=(filtry.okno(liczba) if typ == "orzeczenie"
                                  else liczba))
        if odp.get("_blad"):                   # silnik bez obsługi typu (flaga 0)
            raise BladWejscia(f"zakres {zakres.strip()!r} nie ma listy w /szukaj — "
                              "użyj /szukaj_pakiet z polem typy: [\"linie\"]")
        if typ == "orzeczenie":
            odp = _szukaj_po_filtrach(nawig, odp, filtry, liczba, zapytanie)
        return _dopisz_przypisy(nawig.con, odp)

    if sciezka == "/artykul":
        akt = _tekst(dane, "akt")
        jednostka = _tekst(dane, "jednostka", dozwol_none=True)
        wynik = artykul_z_normalizacja(akt, jednostka)
        if wynik is None:
            return {"znaleziono": False, "akt": akt, "jednostka": jednostka,
                    "powod": "nie odnaleziono jednostki w tym akcie"}
        return {"znaleziono": True, **wynik, **opis_jednostki(jednostka, wynik)}

    if sciezka == "/komentarz":
        return {"komentarze": nawig.pokaz_komentarz(
            znormalizuj_akt(_tekst(dane, "akt")),
            _tekst(dane, "jednostka", dozwol_none=True))}

    if sciezka == "/orzecznictwo":
        liczba = _liczba(dane, "liczba", 10, 1, 50)
        filtry = Filtry(dane)                  # etap 5: filtry + stronicowanie
        zapytanie = _fraza(dane)              # W-21: bramka wejścia
        odp = nawig.szukaj(zapytanie, typ="orzeczenie",
                           limit=filtry.okno(liczba))
        return _dopisz_przypisy(nawig.con,
                                _szukaj_po_filtrach(nawig, odp, filtry, liczba,
                                                    zapytanie))

    if sciezka == "/aktualnosc":
        akt = _tekst(dane, "akt")
        jednostka = _tekst(dane, "jednostka", dozwol_none=True)
        artykul = artykul_z_normalizacja(akt, jednostka)
        # Metryka aktu (status, wejście w życie, publikator) — zapytanie lekkie
        # po skrócie aktu, bez raportu aktualności całej bazy.
        akt_kanoniczny = znormalizuj_akt(akt)
        wiersz = nawig.con.execute(
            "SELECT status, wejscie_w_zycie, wersja_od, publikator "
            "FROM akty WHERE skrot = ? LIMIT 1",
            (akt_kanoniczny,)).fetchone()
        metryka = (dict(wiersz) if wiersz else None)
        if metryka is not None:
            metryka["nazwa"] = lex_nazwy.nazwa_aktu(nawig.con, akt_kanoniczny)
        odpowiedz = {"znaleziono": artykul is not None, "artykul": artykul,
                     "metryka_aktu": metryka, "data_zapytania": dane.get("data"),
                     "zastrzezenie": "obowiązywanie w dacie ustala się z metryki "
                                     "aktu (status, wejście w życie); pełny raport "
                                     "aktualności bazy — osobno"}
        # Brzmienie na dzień (Etap 5 zasilania, 05.09.2026 — łatka wątku
        # wersjonowania). Pole dokładane WYŁĄCZNIE wtedy, gdy pytający poda
        # datę i jednostkę; bez nich odpowiedź zostaje w kształcie sprzed
        # zmiany (kontrakt zloty_test bez zmian). Import leniwy: brak modułu
        # nie wywraca procesu i nie dokłada nic do rozgrzewki.
        dzien = dane.get("data")
        if dzien and jednostka:
            try:
                import lex_wersje                      # noqa: PLC0415
                brzmienie = lex_wersje.brzmienie_na_dzien(
                    nawig.con, akt_kanoniczny, jednostka, dzien)
                if not brzmienie["znaleziono"]:
                    brzmienie = brzmienie_najstarsze(
                        nawig.con, akt_kanoniczny, jednostka, dzien, brzmienie)
                odpowiedz["brzmienie_na_dzien"] = {
                    "znaleziono": brzmienie["znaleziono"],
                    "tekst": brzmienie["tekst"],
                    "tytul": brzmienie["tytul"],
                    "oznaczenie": brzmienie["oznaczenie"],
                    "wersja_od": brzmienie["wersja_od"],
                    "wersja_do": brzmienie["wersja_do"],
                    "typ_tekstu": brzmienie["typ_tekstu"],
                    "zrodlo": brzmienie["zrodlo_eli"],
                    "uwaga": brzmienie["uwaga"],
                }
                # ZMIANA 07.09.2026 (W-25): pola najstarszej znanej wersji
                # dopisywane tylko wtedy, gdy sięgnięto po nią zamiast „brak".
                for pole in ("z_najstarszej_wersji", "najstarsza_znana_wersja",
                             "zastrzezenie"):
                    if pole in brzmienie:
                        odpowiedz["brzmienie_na_dzien"][pole] = brzmienie[pole]
            except Exception as e:                     # noqa: BLE001
                odpowiedz["brzmienie_na_dzien"] = None
                odpowiedz["uwaga_wersjonowania"] = (
                    f"brzmienie na dzień niedostępne: {type(e).__name__}")
        return odpowiedz

    if sciezka == "/szukaj_pakiet":
        # Pełny pakiet z kompletem limitów — dla cienkich klientów (lex-web,
        # mosty MCP) zastępujących własny nawigator (konsolidacja 05.09.2026).
        zapytanie = _fraza(dane)              # W-21: bramka wejścia
        limity = {}
        for pole in ("limit_przepisy", "limit_orzeczenia",
                     "limit_komentarze", "limit_linie"):
            wartosc = _liczba(dane, pole, None, 1, 50)
            if wartosc is not None:
                limity[pole] = wartosc
        typy = _typy(dane)                     # 2.3: tylko żądane sekcje
        if typy:
            limity["typy"] = typy
        filtry = Filtry(dane)                  # etap 5: filtry + stronicowanie
        limit_orz = limity.get("limit_orzeczenia", 8)   # domyślna silnika
        if filtry.aktywne:
            limity["limit_orzeczenia"] = filtry.okno(limit_orz)
        odp = nawig.szukaj_pakiet(zapytanie, **limity)
        return _pakiet_po_filtrach(nawig, odp, filtry, limit_orz, zapytanie)

    if sciezka == "/orzeczenie":
        # Orzeczenie po sygnaturze albo id, ze stronicowaniem tekstu.
        sygnatura = _tekst(dane, "sygnatura", wymagane=False) or None
        ident = _liczba(dane, "id", None)
        if not sygnatura and ident is None:
            raise BladWejscia("wymagane pole: sygnatura albo id")
        orz = nawig.pokaz_orzeczenie(
            sygnatura=sygnatura, id=ident,
            od=_liczba(dane, "od", 0, lo=0),
            dlugosc=_liczba(dane, "dlugosc", 6000, lo=0, hi=20000))
        if not orz or orz.get("_brak"):
            return {"znaleziono": False, "sygnatura": sygnatura, "id": ident}
        return {"znaleziono": True, **orz}

    if sciezka == "/cytowane_przez":
        # GDZIE dane orzeczenie zostalo powolane w pozniejszych orzeczeniach.
        # Dwie decyzje Operatora z 05.09.2026, obie zapisane w kodzie, bo obie
        # zmieniaja ksztalt odpowiedzi:
        #  15:40 — nie pokazujemy wszystkich powolan (III CZP 49/07 ma ich 6371;
        #          taka lista to wysypisko, nie wynik), tylko kilka najwazniejszych;
        #  15:50 — o tym, ktore sa najwazniejsze, NIE rozstrzyga zadna nasza
        #          heurystyka: wyszukiwarka podaje PRZELICZNIK DOPASOWANIA do frazy
        #          uzytkownika, a model bierze kilka najwyzszych ocen i to on
        #          orzeka, na ile kluczowe jest odwolanie (pole `trafnosc`
        #          i jedno zdanie `dlaczego`), a interfejs rysuje z tego wykres.
        sygnatura = _tekst(dane, "sygnatura", wymagane=False) or None
        ident = _liczba(dane, "id", None)
        if not sygnatura and ident is None:
            raise BladWejscia("wymagane pole: sygnatura albo id")
        zapytanie = _tekst(dane, "zapytanie", wymagane=False) or None
        limit = _liczba(dane, "limit", 15, lo=1, hi=50)
        con = nawig.con
        if ident is None:
            w = con.execute(
                "SELECT id FROM orzeczenia WHERE sygnatura_norm=? LIMIT 1",
                (_normalizuj_sygn(sygnatura),)).fetchone()
            if not w:
                return {"znaleziono": False, "sygnatura": sygnatura}
            ident = w[0]
        ile = con.execute(
            "SELECT COUNT(*) FROM orzeczenie_cytuje WHERE cel_id=?",
            (ident,)).fetchone()[0]
        gora = dol = None
        if zapytanie:
            try:
                wiersze = _dopasowanie_powolan(
                    con, ident, zapytanie, limit, nawig._bm25_orz)
                gora, dol = _skala_frazy(con, zapytanie, nawig._bm25_orz)
                uszeregowane = "dopasowanie do frazy"
            except sqlite3.OperationalError:
                # fraza nie do przyjecia przez indeks (np. sam operator) —
                # mowimy o tym wprost zamiast po cichu podmieniac porzadek
                wiersze = _powolania_bez_frazy(con, ident, limit)
                uszeregowane = "od najnowszych (fraza nieprzyjeta przez indeks)"
        else:
            wiersze = _powolania_bez_frazy(con, ident, limit)
            uszeregowane = "od najnowszych (brak frazy)"
        pozycje = [{
            "id": r[0], "sygnatura": r[1], "sad": r[2], "sad_typ": r[3],
            "rodzaj": r[4], "data_wyroku": r[5],
            "dopasowanie": round(r[6], 3) if r[6] is not None else None,
            # procent dopasowania DO TEJ FRAZY — to on idzie na pasek/wykres
            "dopasowanie_procent": _procent_w_skali(r[6], gora, dol),
            "trafnosc": None,   # model moze nadpisac wlasna ocena z uzasadnieniem
            "dlaczego": None,   # jedno zdanie modelu: czym jest to powolanie
        } for r in wiersze]
        return {"znaleziono": True, "id": ident, "sygnatura": sygnatura,
                "liczba_wszystkich": ile, "pokazano": len(pozycje),
                "uszeregowane": uszeregowane, "zapytanie": zapytanie,
                "skala_frazy": ({"gora": round(gora, 3), "dol": round(dol, 3)}
                                if gora is not None else None),
                "pozycje": pozycje}

    if sciezka == "/linia_orzecznicza":
        # LINIA ORZECZNICZA LICZONA Z GRAFU CYTOWAN — dla zagadnienia, nie dla
        # pojedynczego orzeczenia. Uwaga Operatora 05.09.2026: to jest ten sam
        # mechanizm co /cytowane_przez, tylko puszczony od zagadnienia w dol.
        # Oddajemy MATERIAL: filary (orzeczenia najczesciej powolywane w tej
        # sprawie) i dla kazdego jego nurt (kto sie na nie powolal, uszeregowany
        # dopasowaniem do frazy) wraz z zakresem lat. NAZWANIE stanowiska
        # dominujacego i odmiennego oraz wskazanie rozbieznosci nalezy do MODELU —
        # baza podaje liczby i tresci, nie orzeka o poglądach.
        zapytanie = _fraza(dane)              # W-21: bramka wejścia
        filarow = _liczba(dane, "filary", 4, lo=1, hi=10)
        na_filar = _liczba(dane, "na_filar", 5, lo=1, hi=20)
        con = nawig.con
        # Bufor wyniku (P-8): ta sama fraza pytana drugi raz nie płaci za skan.
        _klucz_linii = f"{zapytanie.strip().lower()}|{filarow}|{na_filar}"
        _znak = _znak_grafu(con)
        _z_bufora = _linia_z_bufora(_klucz_linii, _znak)
        if _z_bufora is not None:
            return _z_bufora
        # Zegar na calosc liczenia: fraza pospolita ("wypowiedzenie umowy o
        # pracę") kazala bm25 ocenic setki tysiecy orzeczen i trasa nie konczyla
        # sie w 120 s. Po limicie oddajemy material zebrany do tej pory.
        limit_s = _liczba(dane, "limit_s", 25, lo=5, hi=120)
        koniec = time.monotonic() + limit_s
        przerwano = False
        filary = []
        pula = []
        # JEDEN skan frazy zamiast sześciu (P-8): pula kandydatów służy naraz
        # skali, filarom i dopasowaniu powołań.
        blad_skladni = None
        try:
            with _budzet_czasu(con, limit_s):
                pula = _skan_frazy(con, zapytanie, nawig._bm25_orz)
                filary = _filary_z_puli(con, pula, ile=filarow)
        except sqlite3.OperationalError as e:
            # Rozróżnienie wprowadzone w P-8: do 07.09 każdy OperationalError
            # trafiał do worka „przerwano czas", więc fraza z kropką („art. 415
            # kc"), którą FTS5 odrzuca składniowo, wracała jako „fraza zbyt
            # pospolita". Użytkownik dostawał nieprawdziwy powód.
            if "interrupted" in str(e).lower():
                przerwano = True
            else:
                blad_skladni = str(e)
        if not filary:
            if blad_skladni:
                powod = ("zapytanie nie jest fraza wyszukiwania pelnotekstowego "
                         "(znaki interpunkcyjne rozdzielaja wyrazenie) — linia "
                         "liczy sie dla zagadnienia opisanego slowami, nie dla "
                         "oznaczenia jednostki redakcyjnej")
            elif przerwano:
                powod = (f"fraza jest zbyt pospolita, zeby policzyc linie "
                         f"w {limit_s} s — zawez zapytanie")
            else:
                powod = ("brak orzeczen, ktore trafiaja we fraze i sa "
                         "powolywane przez inne — to za malo na linie")
            return {"znaleziono": False, "zapytanie": zapytanie,
                    "przerwano_czas": przerwano, "powod": powod}
        # Skala frazy z tej samej puli: górą jest najlepsze dopasowanie w bazie,
        # dołem najsłabsze w puli. Do 07.09 liczył ją osobny skan z LIMIT 5000.
        gora = float(pula[0][1]) if pula else None
        dol = float(pula[-1][1]) if pula else None
        mapa_wag = {r[0]: float(r[1]) for r in pula}
        nurty = []
        for f in filary:
            w = []
            try:
                with _budzet_czasu(con, max(1.0, koniec - time.monotonic())):
                    w = _powolania_z_puli(con, f["id"], mapa_wag, na_filar)
            except sqlite3.OperationalError:
                przerwano = True
            czlonkowie = [{
                "id": r[0], "sygnatura": r[1], "sad": r[2], "sad_typ": r[3],
                "rodzaj": r[4], "data_wyroku": r[5],
                "dopasowanie_procent": _procent_w_skali(r[6], gora, dol),
                "poza_pula": r[6] is None,
            } for r in w]
            lata = sorted(x["data_wyroku"][:4] for x in czlonkowie
                          if x["data_wyroku"])
            nurty.append({
                "filar": f,
                "powolan_wszystkich": f["powolan"],
                "pokazano": len(czlonkowie),
                "okres": ({"od": lata[0], "do": lata[-1]} if lata else None),
                "czlonkowie": czlonkowie,
            })
        _odp_linii = {"znaleziono": True, "zapytanie": zapytanie,
                      "przerwano_czas": przerwano,
                      "limit_s": limit_s,
                      "pula_kandydatow": len(pula),
                      "skala_frazy": ({"gora": round(gora, 3), "dol": round(dol, 3)}
                                      if gora is not None else None),
                      "nurtow": len(nurty), "nurty": nurty,
                      "z_bufora": False,
                      "uwaga": "material do linii; stanowisko dominujace, odmienne "
                               "i rozbieznosc nazywa model"}
        _linia_do_bufora(_klucz_linii, _znak, _odp_linii)
        return _odp_linii

    if sciezka == "/prowenancja":
        sygnatura = _tekst(dane, "sygnatura")
        orzeczenie = nawig.pokaz_orzeczenie(sygnatura=sygnatura)
        if not orzeczenie or orzeczenie.get("_brak"):
            return {"znaleziono": False, "sygnatura": sygnatura}
        return {"znaleziono": True,
                "prowenancja": lex_aktualnosc.waliduj_prowenancje_orzeczenia(
                    orzeczenie),
                "orzeczenie": orzeczenie}

    if sciezka == "/wiernosc":
        return nawig.wiernosc_cytatu(_tekst(dane, "teza"),
                                     _tekst(dane, "sygnatura"))

    if sciezka == "/pakiet":
        zagadnienie = _fraza(dane, "zagadnienie")   # W-21: bramka wejścia
        # Zagadnienie w postaci "akt art. numer" → pakiet przepisu;
        # w pozostałych wypadkach — pakiet wyszukiwania.
        czlony = zagadnienie.split()
        if len(czlony) >= 3 and czlony[-2].lower().startswith("art"):
            # trasa klucza — trafienie wprost, progowi nie podlega
            return nawig.pakiet(znormalizuj_akt(" ".join(czlony[:-2])), czlony[-1])
        return _odsiej_pakiet(zagadnienie, nawig.szukaj_pakiet(zagadnienie))

    if sciezka == "/manifest":
        return lex_aktualnosc.manifest_bazy(SCIEZKA_BAZY)

    if sciezka == "/synchronizacja":
        biezacy = lex_aktualnosc.manifest_bazy(SCIEZKA_BAZY)
        poprzedni = dane.get("manifest_poprzedni")
        if poprzedni:
            return lex_aktualnosc.diff_manifestow(poprzedni, biezacy)
        return {"manifest_biezacy": biezacy,
                "zastrzezenie": "różnicę wyznacza się wobec przekazanego "
                                "manifestu poprzedniego"}

    if sciezka == "/eksport":
        wskazanie = _tekst(dane, "wskazanie", wymagane=False)
        artykul = None
        czlony = wskazanie.split()
        if len(czlony) >= 2:
            artykul = artykul_z_normalizacja(" ".join(czlony[:-1]),
                                             czlony[-1])
        if artykul:
            return {"rodzaj": "artykul", "tresc": artykul}
        orzeczenie = nawig.pokaz_orzeczenie(sygnatura=wskazanie)
        if orzeczenie and not orzeczenie.get("_brak"):
            return {"rodzaj": "orzeczenie", "tresc": orzeczenie}
        return {"rodzaj": None, "wskazanie": wskazanie,
                "przyczyna": "nie odnaleziono artykułu ani orzeczenia"}

    raise NieznanaSciezka(sciezka)


class Obsluga(BaseHTTPRequestHandler):
    server_version = "DanacoLexAPI/1.8"
    # limit czasu gniazda (odczyt nagłówków/ciała, zapis odpowiedzi) — klient
    # trzymający połączenie bez nagłówków nie zajmuje wątku bez końca (4.2);
    # nie ogranicza czasu samej obsługi (bramka + wyszukiwanie)
    timeout = _GNIAZDO_S

    def finish(self):
        """Po odesłaniu odpowiedzi zamyka połączenie SQLite tego wątku —
        ThreadingHTTPServer kończy wątek po żądaniu, a bez tego rejestr
        nawigatora trzymał połączenie na zawsze (wyciek deskryptorów)."""
        try:
            super().finish()
        finally:
            n = _nawigator
            if n is not None:
                try:
                    n.zwolnij_watek()
                except Exception:
                    pass

    def _html(self, kod: int, dane: bytes) -> None:
        """Odpowiedź stroną HTML (trasa /dokumentacja). Bez zewnętrznych
        zasobów — nagłówek polityki treści zamyka stronę na sobie samej."""
        self.send_response(kod)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(dane)))
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'unsafe-inline'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(dane)

    def _odpowiedz(self, kod: int, tresc: dict,
                   naglowki: dict | None = None) -> None:
        dane = json.dumps(tresc, ensure_ascii=False,
                          default=str).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dane)))
        for nazwa, wartosc in (naglowki or {}).items():
            self.send_header(nazwa, str(wartosc))
        self.end_headers()
        self.wfile.write(dane)

    def _uwierzytelniony(self) -> bool:
        """Weryfikacja wspólnego sekretu (nagłówek X-Danaco-Lex-Token) —
        stałoczasowo. Token jest WYMAGANY: brak DANACO_LEX_TOKEN w środowisku
        odmawia obsługi każdego żądania (fail-closed) — łącze prywatne jest
        zabezpieczeniem dodatkowym, nie jedyną barierą. Usługa docelowo w
        ogóle nie wystartuje bez tokenu (patrz main()); ten warunek jest
        drugą, niezależną linią obrony."""
        return self._droga_tokenu() is not None

    def _droga_tokenu(self) -> str | None:
        """'token' (pełny, DANACO_LEX_TOKEN) | 'odczyt' (DANACO_LEX_TOKEN_ODCZYT
        — lex-web i mosty MCP, wszystko poza /subskrypcje; 4.5) | None.
        Oba porównania stałoczasowe; brak tokenu pełnego = odmowa."""
        pelny = os.environ.get("DANACO_LEX_TOKEN", "")
        if not pelny:
            return None
        podany = self.headers.get("X-Danaco-Lex-Token", "")
        if hmac.compare_digest(podany, pelny):
            return "token"
        odczyt = os.environ.get("DANACO_LEX_TOKEN_ODCZYT", "")
        if odczyt and hmac.compare_digest(podany, odczyt):
            return "odczyt"
        return None

    def _autoryzacja(self) -> str | None:
        """Trzy drogi uwierzytelnienia:
        1. token pełny (X-Danaco-Lex-Token = DANACO_LEX_TOKEN) — BEZ ZMIAN:
           pełny dostęp, bez limitów (klient produkcyjny Danaco LexAI Pro),
        2. token tylko-odczyt (X-Danaco-Lex-Token = DANACO_LEX_TOKEN_ODCZYT) —
           jak wyżej, ale bez /subskrypcje (lex-web, mosty MCP; 4.5),
        3. klucz B2B (X-Danaco-Klucz) — skrót SHA-256 w lex_api_klucze,
           limit dzienny rozliczany w lex_api_uzycie (doba Europe/Warsaw).
        Zwraca 'token' | 'odczyt' | 'klucz'; po ODESŁANIU odmowy — None."""
        droga = self._droga_tokenu()
        if droga is not None:
            return droga
        jawny = self.headers.get("X-Danaco-Klucz", "")
        if jawny:
            try:
                stan, szczegoly = rozlicz_klucz(jawny)
            except Exception:
                self._odpowiedz(500, zamaskuj_blad("/uwierzytelnienie"))
                return None
            if stan == "ok":
                return "klucz"
            if stan == "limit":
                self._odpowiedz(429, {
                    "przyczyna": "Przekroczony dzienny limit żądań "
                                 "tego klucza API.",
                    "limit_dzienny": szczegoly["limit_dzienny"],
                    "dzien": szczegoly["dzien"],
                    "wskazowka": "Limit odnawia się o północy czasu "
                                 "Europe/Warsaw."})
                return None
        self._odpowiedz(401, {"przyczyna": "Brak uprawnienia."})
        return None

    def _zerwane(self, blad: BaseException) -> None:
        """Klient zerwał połączenie (limit czasu po jego stronie) — tylko
        wpis w dzienniku, bez próby odesłania 500 na martwe gniazdo i bez
        podwójnego śladu stosu (audyt 05.09, rozdz. 9)."""
        _zlicz("zerwane")
        print(f"{self.address_string()} {self.command} {self.path} — klient "
              f"zerwał połączenie ({type(blad).__name__})", flush=True)

    def _z_licznikiem(self, praca) -> None:
        """Obsługa żądania pod sufitem wątków (4.2): powyżej _MAKS_WATKOW od
        razu 503 + Retry-After, bez uwierzytelniania i bez czytania ciała.
        /zdrowie nie jest liczone (monitoring ma widzieć przeciążenie)."""
        liczone = self.path != "/zdrowie"
        try:
            if liczone and not _zajmij_watek():
                _zlicz("503", "watki")
                self._odpowiedz(503, {"przyczyna": "Usługa przeciążona (sufit "
                                                  "równoczesnych żądań) — ponów "
                                                  "za chwilę.",
                                      "watki_maks": _MAKS_WATKOW,
                                      "retry_after_s": 5},
                                {"Retry-After": 5})
                return
            try:
                praca()
            finally:
                if liczone:
                    _zwolnij_watek()
        except (BrokenPipeError, ConnectionResetError) as blad:
            self._zerwane(blad)

    def do_GET(self):  # noqa: N802
        self._z_licznikiem(self._do_get)

    def _do_get(self) -> None:
        if self._autoryzacja() is None:
            return
        if self.path == "/zdrowie":
            # kontrola procesu bez bazy — działa także w czasie rozgrzewki
            try:
                self._odpowiedz(200, zdrowie())
            except Exception:
                self._odpowiedz(500, zamaskuj_blad(self.path))
            return
        if self.path in ("/openapi", "/openapi.json"):
            # Opis kontraktu pod trasą (etap 5, poz. 20) — bez dotykania bazy,
            # więc odpowiada także w czasie rozgrzewki.
            try:
                self._odpowiedz(200, opis_openapi())
            except Exception:
                _zlicz("500")
                self._odpowiedz(500, zamaskuj_blad(self.path))
            return
        if self.path == "/dokumentacja":
            # Ta sama treść dla człowieka (szturm 05.09.2026, kat. 11).
            # Do 05.09 trasa oddawała surowy JSON — czytelne dla maszyny,
            # bezużyteczne dla operatora otwierającego ją w przeglądarce.
            try:
                self._html(200, strona_dokumentacji())
            except (BrokenPipeError, ConnectionResetError):
                raise
            except Exception:
                _zlicz("500")
                self._odpowiedz(500, zamaskuj_blad(self.path))
            return
        if self.path in ("/stan", "/manifest"):
            try:
                self._odpowiedz(200, obsluz(self.path, {}))
            except (BrokenPipeError, ConnectionResetError):
                raise
            except Exception:
                _zlicz("500")
                self._odpowiedz(500, zamaskuj_blad(self.path))
            return
        self._odpowiedz(404, {"przyczyna": "nieznana ścieżka"})

    def _wczytaj_cialo(self) -> dict:
        """Ciało żądania jako słownik. Sufit MAKS_CIALO_B (413 — proces nie da
        się wypchnąć z MemoryMax dowolnie długim ciałem), nagłówek
        Content-Length musi być nieujemną liczbą, JSON musi być obiektem."""
        naglowek = self.headers.get("Content-Length", "0").strip()
        try:
            dlugosc = int(naglowek)
        except ValueError:
            raise BladWejscia("nagłówek Content-Length nie jest liczbą") from None
        if dlugosc < 0:
            raise BladWejscia("nagłówek Content-Length nie może być ujemny")
        if dlugosc > MAKS_CIALO_B:
            raise ZaDuzeCialo(dlugosc)
        surowe = self.rfile.read(dlugosc) if dlugosc else b""
        if not surowe.strip():
            return {}
        try:
            dane = json.loads(surowe)
        except ValueError:
            raise BladWejscia("ciało żądania nie jest poprawnym JSON") from None
        if not isinstance(dane, dict):
            raise BladWejscia("ciało żądania musi być obiektem JSON (słownikiem)")
        return dane

    def do_POST(self):  # noqa: N802
        self._z_licznikiem(self._do_post)

    def _do_post(self) -> None:
        droga = self._autoryzacja()
        if droga is None:
            return
        try:
            dane = self._wczytaj_cialo()
            if self.path == "/subskrypcje":
                # zapis subskrypcji wyłącznie z pełnym tokenem (zadanie 12)
                if droga != "token":
                    self._odpowiedz(403, {
                        "przyczyna": "Zapis subskrypcji wymaga pełnego tokenu "
                                     "(X-Danaco-Lex-Token); token tylko-odczyt "
                                     "i klucz B2B nie wystarczają."})
                    return
                try:
                    self._odpowiedz(200, dodaj_subskrypcje(dane))
                except ValueError as blad:
                    self._odpowiedz(400, {"przyczyna": str(blad)[:200]})
                return
            self._odpowiedz(200, obsluz(self.path, dane))
        except Rozgrzewka:
            _zlicz("503", "rozgrzewka")
            self._odpowiedz(503, {"przyczyna": "Usługa rozgrzewa indeks po "
                                              "starcie — ponów za chwilę.",
                                  "rozgrzewka": True,
                                  "retry_after_s": _ROZGRZEWKA_RETRY_AFTER_S},
                            {"Retry-After": _ROZGRZEWKA_RETRY_AFTER_S})
        except Przeciazenie:
            _zlicz("503", "bramka")
            self._odpowiedz(503, {"przyczyna": "Usługa przeciążona — ponów "
                                              "za chwilę.",
                                  "rownolegle": _ROWNOLEGLE,
                                  "retry_after_s": 10},
                            {"Retry-After": 10})
        except ZaDuzeCialo as blad:
            _zlicz("413")
            self._odpowiedz(413, {"przyczyna": "ciało żądania za duże",
                                  "maks_bajtow": MAKS_CIALO_B,
                                  "otrzymano_bajtow": blad.dlugosc})
        except NieznanaSciezka:
            self._odpowiedz(404, {"przyczyna": "nieznana ścieżka"})
        except KeyError as brak:
            _zlicz("400")
            pole = brak.args[0] if brak.args else "?"
            self._odpowiedz(400, {"przyczyna": f"brak wymaganego pola: {pole}"})
        except BladWejscia as blad:
            _zlicz("400")
            self._odpowiedz(400, {"przyczyna": str(blad)[:200]})
        except (ValueError, TypeError):
            # inny błąd danych wejściowych — bez tekstu wyjątku Pythona
            _zlicz("400")
            self._odpowiedz(400, {"przyczyna": "nieprawidłowe dane wejściowe"})
        except (BrokenPipeError, ConnectionResetError):
            raise                                  # obsługa w do_POST (tylko dziennik)
        except Exception:
            _zlicz("500")
            self._odpowiedz(500, zamaskuj_blad(self.path))

    def log_message(self, wzor, *argumenty):  # dziennik do stdout (journal)
        print(f"{self.address_string()} {wzor % argumenty}")


def rozgrzej() -> None:
    """Rozgrzewka bufora procesu w wątku pobocznym: buduje nawigator i wykonuje
    jedno zapytanie wektorowe, żeby indeks ANN i magazyn typów rzadkich były
    wczytane ZANIM przyjdzie pierwsze żądanie użytkownika. Nasłuch startuje
    natychmiast — rozgrzewka nie blokuje portu."""
    global _rozgrzany, _rozgrzewka_s
    t0 = time.time()
    try:
        nawigator().szukaj("rozgrzewka bufora indeksu", typ="orzeczenie", limit=1)
        print(f"API LEX: bufor procesu rozgrzany w {time.time()-t0:.1f}s",
              flush=True)
    except Exception as blad:                     # rozgrzewka nie może ubić usługi
        print(f"API LEX: rozgrzewka nieudana ({blad}) — bufor zbuduje się przy "
              f"pierwszym żądaniu", flush=True)
    finally:
        _rozgrzewka_s = round(time.time() - t0, 1)
        _rozgrzany = True                          # od teraz trasy ciężkie przyjmowane
        # ZMIANA 05.09.2026: policz też stan bazy, żeby PIERWSZE wywołanie /stan
        # po restarcie zastało gotowy bufor (most e-kancelarii daje tej trasie
        # 8 s, a zliczenia z zimnego bufora stron trwają minuty).
        try:
            _przelicz_stan(nawigator())
            print("API LEX: bufor /stan przygotowany", flush=True)
        except Exception as blad:
            print(f"API LEX: bufor /stan nieprzygotowany ({blad})", flush=True)
        n = _nawigator
        if n is not None:
            try:
                n.zwolnij_watek()
            except Exception:
                pass


def main() -> None:
    if not os.environ.get("DANACO_LEX_TOKEN", ""):
        sys.exit(
            "BŁĄD KONFIGURACJI: zmienna DANACO_LEX_TOKEN nie jest ustawiona. "
            "Token jest wymagany, nie opcjonalny — usługa API LEX odmawia "
            "startu, aby uniknąć obsługi żądań bez uwierzytelnienia. "
            "Ustaw DANACO_LEX_TOKEN (np. w pliku .env obok tej usługi, "
            "wzorzec: serwer-lex/lex-api.env.wzorzec) i uruchom usługę ponownie."
        )
    adres = os.environ.get("DANACO_LEX_ADRES", "10.66.0.2")
    port = int(os.environ.get("DANACO_LEX_PORT", "8761"))
    print(f"API LEX: nasłuch {adres}:{port} (wyłącznie łącze prywatne); "
          f"baza: {SCIEZKA_BAZY}; token odczytu: "
          f"{'tak' if os.environ.get('DANACO_LEX_TOKEN_ODCZYT') else 'NIE'}; "
          f"sufit wątków {_MAKS_WATKOW}, gniazdo {_GNIAZDO_S:.0f} s")
    threading.Thread(target=rozgrzej, name="rozgrzewka", daemon=True).start()
    threading.Thread(target=_ksieguj_w_tle, name="ksiegowy-b2b",
                     daemon=True).start()
    ThreadingHTTPServer((adres, port), Obsluga).serve_forever()


if __name__ == "__main__":
    main()
