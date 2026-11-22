#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Danaco LEX — publiczna platforma webowa
========================================
FastAPI + Jinja2 SSR. Od 05.09.2026 (konsolidacja) wyszukiwanie idzie przez
API LEX (danaco-lex-api, jedyny proces z indeksem w pamięci) cienkim klientem
`klient_lex_api.KlientLexApi`; ta usługa nie ładuje już indeksu (~4,7 GB na
worker). Odczyty po kluczu (akty, artykuły, orzeczenia, statystyki) zostają
lokalne — SQLite tylko do odczytu, bez kosztu pamięci.
Każde orzeczenie i artykuł ma własny URL (SEO).

Naprawy po audycie 05.09.2026 (etap 3 planu, PLAN-napraw-po-audycie.md):
  3.1 awaria API widoczna dla każdego zakresu (HTML „chwilowo niedostępna",
      /api/szukaj → 503), nie tylko dla „wszystko";
  3.2 /api/autouzupelnianie: sygnatury po indeksie idx_orz_sygn_norm
      (prefiks „zaczyna się od"), minimum 3 znaki — koniec pełnych skanów;
  3.3 /orzecznictwo: filtr tekstowy przez FTS (fts_orzeczenia, sygnatura/tytuł,
      sufit 2000 kandydatów), filtr sądu porządkowany po indeksie ix_orz_data
      (bez TEMP B-TREE), lista typów sądów w buforze 1 h, limit stron;
  3.4 /statystyki: bufor procesu (TTL 1 h) + plik bufora dzielony przez
      workery i restarty, podpis „stan na …";
  3.5 trasy SQLite jako zwykłe `def` (pula wątków Starlette — ciężkie zapytanie
      nie blokuje pętli zdarzeń), stronicowanie zakresów ograniczone do sufitu
      API (50 pozycji);
  2.3 (strona lex-web) zakres ≠ „wszystko" wysyła do /szukaj_pakiet pole
      `typy` z jedyną żądaną sekcją — API bez obsługi je pomija, API z obsługą
      liczy tylko tę sekcję.
Pełne nazwy aktów (krok 2, 05.09.2026, decyzja Operatora): skrót aktu jest
wyłącznie identyfikatorem w adresie (/akt/{skrot}); na ekranie — pełna nazwa
(`nazwa_wlasciwa` z lex_nazwy) i cytat przepisu („art. 556 Kodeksu cywilnego")
albo sama jednostka („art. 556") w obrębie strony aktu.
"""
from __future__ import annotations

import os
import sys
import json
import sqlite3
import math
import re
import time
import threading
import urllib.parse
from pathlib import Path
from datetime import date, datetime

from fastapi import FastAPI, Request, Query, HTTPException
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

KATALOG_SILNIKA = os.environ.get("DANACO_LEX_SILNIK", "/srv/danaco/baza-lex/dane")
sys.path.insert(0, KATALOG_SILNIKA)

import asyncio  # noqa: E402
from klient_lex_api import KlientLexApi  # noqa: E402
from lex_wspolne import ZAKRES_NA_SEKCJE, SEKCJA_NA_SZABLON, SEKCJA_NA_LIMIT  # noqa: E402
from lex_wspolne import numer_druk  # noqa: E402  (etap 3: indeks górny)
import lex_nazwy  # noqa: E402  (pełne nazwy aktów zamiast skrótów — krok 2, 05.09.2026)

DB_PATH = os.environ.get("DANACO_LEX_DB", str(Path(KATALOG_SILNIKA) / "lex.db"))
PLIK_AUTORYTETU = os.environ.get(
    "DANACO_LEX_PLIK_AUTORYTETU", "/srv/danaco/baza-lex/dane/lex_autorytet.db")
WEB_DIR = Path(__file__).parent
# Plik bufora statystyk (3.4): wspólny dla obu workerów uvicorna i trwały między
# restartami; orkiestrator importu może go nadpisać po biegu (łata opisana
# w naprawy/etap3.md — niewdrożona), wtedy jest ważny do następnego biegu.
KATALOG_BUFORA = Path(os.environ.get("DANACO_LEX_WEB_BUFOR", str(WEB_DIR / "bufor")))
PLIK_STATYSTYK = KATALOG_BUFORA / "statystyki.json"
# Plik bufora liczników strony głównej (szturm 05.09.2026): te same trzy COUNT(*)
# co dotąd, ale liczone w wątku pobocznym — odwiedzający nigdy za nie nie płaci.
PLIK_STANU = KATALOG_BUFORA / "stan.json"
TTL_STANU_S = 300                     # bufor procesu i pliku liczników
PLIK_MAPY_SADOW = KATALOG_BUFORA / "mapa-sadow.json"

TTL_BUFORA_S = 3600                   # bufor procesu i plik z obliczeń lex-web
TTL_PLIKU_IMPORTU_S = 26 * 3600       # plik zapisany przez orkiestrator po imporcie

app = FastAPI(title="Danaco LEX", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))

_lokalne = threading.local()      # WYŁĄCZNIE połączenia sqlite (nie są bezpieczne wątkowo)

# ── silnik wyszukiwania: cienki klient API LEX (konsolidacja 05.09.2026) ──
# Było: własny LexNavigator na proces (indeks faiss + magazyn wektorów + ONNX,
# ~4,7 GB na worker, 2 workery = 10,6 GB). Jest: jedno wywołanie HTTP do
# danaco-lex-api. Wywołania idą przez asyncio.to_thread, żeby nie blokować
# pętli zdarzeń (poprzednio szukaj_pakiet blokował ją na sekundy).
klient = KlientLexApi("lex-web")       # brak DANACO_LEX_TOKEN → wyjątek przy starcie

# Sufit limitów w /szukaj_pakiet (api_lex.py `_liczba(..., 1, 50)`): większego
# limitu API nie przyjmie, więc głębsze strony zakresu nie mają pokrycia (3.5).
SUFIT_API = 50


def _pakiet_surowy(q: str, typy: list[str] | None = None, **limity) -> dict:
    """POST /szukaj_pakiet z kompletem limitów i (opcjonalnie) polem `typy`
    (2.3). Klient `KlientLexApi.szukaj_pakiet` przepuszcza wyłącznie cztery
    limity, dlatego pakiet z `typy` idzie jego transportem `_post` wprost —
    ten sam token, ten sam limit czasu, ta sama zasada „błąd = {"blad"}"."""
    dane: dict = {"zapytanie": q}
    for k in ("limit_przepisy", "limit_orzeczenia", "limit_komentarze", "limit_linie"):
        if limity.get(k) is not None:
            dane[k] = max(1, min(SUFIT_API, int(limity[k])))
    if typy:
        dane["typy"] = list(typy)
    return klient._post("/szukaj_pakiet", dane, klient.limit_szukania)


async def szukaj_pakiet(q: str, typy: list[str] | None = None, **limity) -> dict:
    """Pakiet wyników z API LEX; przy błędzie API zwraca {"blad": ...}."""
    return await asyncio.to_thread(_pakiet_surowy, q, typy, **limity)


def _podlacz_autorytet(c: sqlite3.Connection) -> None:
    """Podłącza plik z autorytetem orzeczeń jako `aut`.

    Autorytet leży w osobnym pliku, bo rygiel zapisu do lex.db bywa zajęty
    biegami zasilania godzinami (06.09.2026: pełne 600 s oczekiwania bez zapisu).
    Podłączenie nieobowiązkowe — brak pliku znaczy brak sekcji, nigdy błąd.
    Wołane przy KAŻDYM połączeniu odczytowym, także tym otwieranym przez
    `_uzupelnij_tresc`: bez tego karta wyniku autorytetu nie widziała.
    """
    try:
        c.execute("ATTACH DATABASE ? AS aut",
                  (f"file:{PLIK_AUTORYTETU}?mode=ro",))
    except sqlite3.Error:
        pass


def db_ro() -> sqlite3.Connection:
    c = getattr(_lokalne, "db_ro", None)
    if c is None:
        c = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        # Bez tego połączenie nie czeka na zwolnienie blokady ani chwili i każdy
        # zapis do bazy kończy się dla użytkownika błędem 500 (awaria 21–23.07,
        # sprawa P-04 — poprawka istniała w torze testowym, nie była przeniesiona).
        c.execute("PRAGMA busy_timeout=30000")
        c.row_factory = sqlite3.Row
        _podlacz_autorytet(c)
        _lokalne.db_ro = c
    return c


# ── bufory procesu (3.3, 3.4): wartość + chwila policzenia, zamek PER KLUCZ ──
# Jeden wspólny zamek blokował wszystkie klucze na czas liczenia najcięższego
# (pomiar 04:12: /orzecznictwo czekał 174 s na /statystyki). Każdy klucz ma
# własny RLock: statystyki() liczy pod swoim i woła _typy_sadow() (inny klucz).
_BUFOR: dict[str, tuple[float, object]] = {}
_BUFOR_ZAMKI: dict[str, threading.RLock] = {}
_BUFOR_ZAMKI_ZAMEK = threading.Lock()      # tylko do założenia zamka klucza


def _zamek_klucza(klucz: str) -> threading.RLock:
    zamek = _BUFOR_ZAMKI.get(klucz)
    if zamek is None:
        with _BUFOR_ZAMKI_ZAMEK:
            zamek = _BUFOR_ZAMKI.setdefault(klucz, threading.RLock())
    return zamek


def _z_bufora(klucz: str, ttl_s: float, policz):
    """Zwraca wartość z bufora, jeśli młodsza niż ttl_s; inaczej liczy pod
    zamkiem klucza (dwa równoczesne żądania nie liczą tego samego dwa razy,
    a liczenie jednego klucza nie wstrzymuje pozostałych)."""
    teraz = time.time()
    wpis = _BUFOR.get(klucz)
    if wpis and teraz - wpis[0] < ttl_s:
        return wpis[1]
    with _zamek_klucza(klucz):
        wpis = _BUFOR.get(klucz)
        if wpis and time.time() - wpis[0] < ttl_s:
            return wpis[1]
        wartosc = policz()
        _BUFOR[klucz] = (time.time(), wartosc)
        return wartosc


# Ostatni udany odczyt liczników. Szablon formatuje je przez "{:,}".format(),
# więc None wywróciłby stronę tak samo jak wyjątek — przy niedostępnej bazie
# oddajemy ostatnią znaną wartość zamiast błędu 500.
_STAN_OSTATNI = {"akty": 1153, "orzeczenia": 2056262, "artykuly": 80432}


def _stan_z_bazy() -> dict:
    """Trzy COUNT(*) po indeksach. Przy równoległym zapisie do bazy (usługa
    wektorów, dograjki aktów) potrafią zająć sekundy — dlatego wołane wyłącznie
    z wątku pobocznego albo raz w życiu procesu, gdy nie ma pliku bufora."""
    global _STAN_OSTATNI
    try:
        c = db_ro()
        akty = c.execute("SELECT COUNT(*) FROM akty").fetchone()[0]
        orzeczenia = c.execute("SELECT COUNT(*) FROM orzeczenia").fetchone()[0]
        artykuly = c.execute("SELECT COUNT(*) FROM artykuly").fetchone()[0]
        _STAN_OSTATNI = {"akty": akty, "orzeczenia": orzeczenia, "artykuly": artykuly,
                         "policzono": datetime.now().isoformat(timespec="seconds")}
    except sqlite3.Error as e:
        print(f"[lex-web] stan_bazy niedostępny, oddaję ostatni znany odczyt: {e}",
              file=sys.stderr, flush=True)
        _lokalne.db_ro = None      # zepsute połączenie odtworzy się przy kolejnym żądaniu
    return _STAN_OSTATNI


def _stan_z_pliku(dopusc_stare: bool = False) -> dict | None:
    try:
        dane = json.loads(PLIK_STANU.read_text("utf-8"))
        if not all(isinstance(dane.get(k), int) for k in ("akty", "orzeczenia", "artykuly")):
            return None
        policzono = datetime.fromisoformat(dane["policzono"]).timestamp()
        if dopusc_stare or time.time() - policzono < TTL_STANU_S:
            return dane
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def _stan_do_pliku(dane: dict) -> None:
    try:
        KATALOG_BUFORA.mkdir(parents=True, exist_ok=True)
        tmp = PLIK_STANU.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(dane, ensure_ascii=False), "utf-8")
        tmp.replace(PLIK_STANU)                          # podmiana atomowa
    except OSError as e:
        print(f"[lex-web] nie zapisano bufora liczników: {e}", file=sys.stderr, flush=True)


# ── odświeżanie liczników w tle (szturm 05.09.2026) ──────────────────────────
# Było: bufor procesu ważny 5 min, więc co pięć minut PIERWSZY odwiedzający
# strony głównej płacił za trzy COUNT(*) po 3,2 mln orzeczeń (pomiar 10:35:
# 2,26 s przy zimnym buforze, 0,002 s przy ciepłym). Jest: ten sam wzorzec co
# przy /statystyki — plik bufora dzielony przez oba workery i wątek poboczny,
# który przelicza ZANIM bufor wygaśnie; odwiedzający dostaje gotowe liczby.
_stan_odswiezanie = threading.Lock()


def _odswiez_stan_w_tle() -> None:
    if not _stan_odswiezanie.acquire(blocking=False):
        return
    try:
        dane = _stan_z_bazy()
        if dane.get("policzono"):
            _stan_do_pliku(dane)
        _BUFOR["stan_bazy"] = (time.time(), dane)
    except Exception as blad:               # odświeżanie nie może ubić usługi
        print(f"[lex-web] odświeżanie liczników nieudane: {blad}",
              file=sys.stderr, flush=True)
    finally:
        _stan_odswiezanie.release()


def _petla_stanu() -> None:
    """Odświeża co 0,8 × TTL, więc bufor liczników nigdy nie zdąży wygasnąć."""
    while True:
        try:
            if _stan_z_pliku() is None:
                _odswiez_stan_w_tle()
        except Exception:
            pass
        time.sleep(max(TTL_STANU_S * 0.8, 60))


threading.Thread(target=_petla_stanu, name="petla-stanu", daemon=True).start()


def stan_bazy() -> dict:
    """Liczniki na stronę główną. Baza bywa chwilowo zablokowana przez pisarza —
    wtedy strona ma się wyświetlić z ostatnimi znanymi liczbami, a nie wywrócić.
    Odwiedzający nigdy nie liczy sam: bierze plik bufora (nawet po terminie)
    i zleca przeliczenie wątkowi pobocznemu."""

    def _policz():
        dane = _stan_z_pliku()
        if dane is not None:
            return dane
        stare = _stan_z_pliku(dopusc_stare=True)
        if stare is not None:               # podaj po terminie, przelicz w tle
            threading.Thread(target=_odswiez_stan_w_tle, name="stan-bazy",
                             daemon=True).start()
            return stare
        return _stan_z_bazy()               # pierwszy raz w życiu procesu

    return _z_bufora("stan_bazy", TTL_STANU_S, _policz)


def _format_liczba(n: int) -> str:
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.0f}K"
    return str(n)


def _liczba_pl(n) -> str:
    """C15: jeden zapis liczb w całym serwisie — spacja nierozdzielająca co 3 cyfry."""
    try:
        return f"{int(n):,}".replace(",", " ")
    except (TypeError, ValueError):
        return "—" if n in (None, "") else str(n)


def okno_stron(strona: int, max_stron: int, boki: int = 2) -> list:
    """C1: gotowe okno numerów stron (None = przerwa) liczone w Pythonie.
    Szablon nie robi już pętli po 105 644 stronach."""
    if max_stron <= 1:
        return []
    numery = {1, 2, max_stron - 1, max_stron}
    numery.update(range(strona - boki, strona + boki + 1))
    widoczne = sorted(p for p in numery if 1 <= p <= max_stron)
    okno: list = []
    poprzedni = 0
    for p in widoczne:
        if poprzedni and p - poprzedni > 1:
            okno.append(None)
        okno.append(p)
        poprzedni = p
    return okno


def _naglowek_jednostki(tytul) -> str:
    """C5: jeden wzór nagłówka jednostki redakcyjnej — bez nawiasów kwadratowych
    (typowy znak redakcji wydawniczej), z półpauzą zamiast dywizu i bez kropki
    na końcu. Nie skraca treści — zmienia wyłącznie interpunkcję nagłówka."""
    t = (tytul or "").strip()
    if not t:
        return ""
    if t.startswith("[") and t.endswith("]"):
        t = t[1:-1].strip()
    t = t.replace("[", "").replace("]", "")
    t = re.sub(r"\s+-\s+", " – ", t)
    return t.rstrip(". ").strip()


def _powtorzony_w(naglowek, tekst) -> bool:
    """C4: czy podtytuł powtarza się w pierwszej linii treści (test Jinja:
    `{% if not (art.tytul is powtorzony_w art.tekst) %}`)."""
    n = _naglowek_jednostki(naglowek).lower()
    if not n:
        return False
    return n in (tekst or "")[:400].lower()


templates.env.filters["naglowek"] = _naglowek_jednostki
def _nazwa_powtorzona(nazwa, naglowek) -> bool:
    """C4: „Kodeks postępowania cywilnego" w wierszu metryki powtarza nagłówek
    „art. 385 Kodeksu postępowania cywilnego" — różni je tylko przypadek
    pierwszego wyrazu, więc porównujemy resztę nazwy."""
    slowa = str(nazwa or "").strip().lower().split()
    if len(slowa) < 2:
        return bool(slowa) and slowa[0] in str(naglowek or "").lower()
    return " ".join(slowa[1:]) in str(naglowek or "").lower()


templates.env.tests["powtorzony_w"] = _powtorzony_w
templates.env.tests["nazwa_powtorzona"] = _nazwa_powtorzona
templates.env.filters["fmt_liczba"] = _format_liczba
templates.env.filters["liczba"] = _liczba_pl
templates.env.globals["rok"] = date.today().year
# C18: `rok` bywa przesłonięty zmienną trasy (filtr roku na /orzecznictwo) i stopka
# traciła rocznik. Stopka korzysta z osobnej nazwy, której żadna trasa nie używa.
templates.env.globals["rok_stopki"] = date.today().year


# ═══════════════════════════════════════════════════════════════════
# STRONY HTML (SSR)
# ═══════════════════════════════════════════════════════════════════

@app.get("/", response_class=HTMLResponse)
def strona_glowna(request: Request):
    stan = stan_bazy()
    return templates.TemplateResponse(request, "index.html", {
        "stan": stan, "aktywna": "home", "przyklad": przyklad_glowna(),
    })


# ── B1: STRONA GŁÓWNA BEZ ATRAP ORZECZEŃ (05.09.2026) ───────────────────────
# Było: makieta wyników i karta dokumentu na `/` miały WPISANE W SZABLON
# sygnatury „III CZP 62/22", „V ACa 214/21", „V CSK 380/17" wraz z tezą
# i „uzasadnieniem". Żaden z tych rekordów nie pochodził z bazy — czytelnik
# mógł przepisać sygnaturę do pisma procesowego. W bazie prawnej to
# niedopuszczalne.
# Jest: oba bloki zasila lex.db. Rekordy są wskazane identyfikatorem (strona
# główna nie odpala silnika wyszukiwania), a każde pole — sygnatura, sąd,
# rodzaj, data, teza, brzmienie przepisu — jest odczytane z bazy przy
# renderowaniu. Gdy zapytanie się nie uda, szablon nie pokazuje bloku wcale;
# atrapa nie wraca żadną ścieżką.
PRZYKLAD_ARTYKUL_ID = 110378     # art. 687 KC (akt „KC", status obowiązujący)
PRZYKLAD_ORZ_SHOT_ID = 1151882   # III CZP 93/17, uchwała SN z 2018-01-11
PRZYKLAD_ORZ_KARTA_ID = 1152958  # III CZP 69/17, uchwała SN z 2018-03-27


def _przyklad_z_bazy() -> dict:
    dane: dict = {}
    try:
        c = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=5)
    except sqlite3.Error:
        return dane
    try:
        w = c.execute(
            "SELECT id, oznaczenie, akt_skrot, tekst FROM artykuly WHERE id=?",
            (PRZYKLAD_ARTYKUL_ID,)).fetchone()
        if w and w[3]:
            tekst = str(w[3]).split("\n", 1)
            # Pełna nazwa aktu, nie skrót (decyzja Operatora 05.09.2026:
            # skrót jest wyłącznie kluczem wewnętrznym). Zmierzone 05.09 16:5x:
            # strona główna wypisywała „art. 991 KC" na pierwszym ekranie.
            try:
                cytat = lex_nazwy.cytat_przepisu(c, w[2], None, w[1])
            except Exception:                      # noqa: BLE001
                cytat = None
            dane["artykul"] = {
                "id": w[0], "oznaczenie": w[1], "akt_skrot": w[2],
                "cytat": cytat,
                "naglowek": tekst[0].strip(),
                "tresc": (tekst[1] if len(tekst) > 1 else "").strip(),
            }
        for klucz, ident in (("orzeczenie_shot", PRZYKLAD_ORZ_SHOT_ID),
                             ("orzeczenie_karta", PRZYKLAD_ORZ_KARTA_ID)):
            w = c.execute(
                "SELECT id, sygnatura, sad, sad_typ, rodzaj, data_wyroku, teza, "
                "teza_pochodna, tekst_znakow FROM orzeczenia WHERE id=?",
                (ident,)).fetchone()
            if w and w[1] and w[6]:
                dane[klucz] = {
                    "id": w[0], "sygnatura": w[1], "sad": w[2], "sad_typ": w[3],
                    "rodzaj": w[4], "data_wyroku": w[5], "teza": w[6],
                    "teza_pochodna": w[7], "tekst_znakow": w[8],
                }
    except sqlite3.Error:
        pass
    finally:
        c.close()
    return dane


def przyklad_glowna() -> dict:
    return _z_bufora("przyklad-glowna", 600.0, _przyklad_z_bazy)


# ── KONTRAKT ZWROTKI (historia: poprawka 1.2 z 23.07.2026) ──────────────────
# Było: dla zakresu innego niż „wszystko" strona wołała inne wejście silnika
# i czytała klucz `wyniki`, którego ono nie zwracało — każde zawężenie dawało
# „0 wyników". Jest: jedno wejście dla wszystkich zakresów — pakiet
# (/szukaj_pakiet), spłaszczony do jednej listy i odfiltrowany do żądanego
# zakresu. Pozycje pakietu mają już kształt, którego oczekuje szablon
# (id, migawka, ranga, warstwy) — bez tłumaczenia kluczy.
# Trzy słowniki zakresów (zakres URL → sekcja pakietu, sekcja → karta szablonu,
# sekcja → pole limitu) pochodzą z jednej tabeli silnika lex_wspolne.ZAKRESY,
# wspólnej z api_lex.py i mostami MCP (4.4, 05.09.2026); linie nadal renderują
# się kartą komentarza.
_ZAKRES_NA_KLUCZ = ZAKRES_NA_SEKCJE
_TYP_SZABLONU = SEKCJA_NA_SZABLON
_KLUCZ_NA_LIMIT = SEKCJA_NA_LIMIT

# ── TREŚĆ KARTY BEZ UCINANIA (polecenie Operatora 05.09.2026, 12:15 UTC) ────
# Było: karta wyniku pokazywała `migawka`/`teza`/`tekst`/`tresc` ucięte twardo na
# 300 znaku, a warstwa prezentacji domykała wyimek wielokropkiem. Operator
# odrzucił to jednoznacznie: „Komentarze mają być prezentowane w całości a nie
# ucięte do zdania czy nie zdania. W całości. Orzecznictwa też w całości + teza."
# Wielokropek jest ucięciem, więc jest zakazany.
# Jest: karta pokazuje element KOMPLETNY, dociągnięty z lex.db po identyfikatorze
# (pakiet z API niesie wyłącznie 300-znakowy urywek chunku, nienadający się do
# czytania). Gdy pełnej treści nie ma w bazie, karta nie udaje całości: pole
# zostaje puste, a `_niepelny` każe szablonowi powiedzieć to wprost. Długość
# obsługuje szablon sekcją zwijaną — nigdy obcięciem tekstu.
_ZAPYTANIA_PELNEJ_TRESCI = {
    "orzecznictwo": ("SELECT teza, tekst FROM orzeczenia WHERE id=?", ("teza", "tekst")),
    # C3 (05.09.2026): razem z brzmieniem bierzemy kanon numeru, bo pierwsza
    # linia treści niesie numer spłaszczony („Art. 39814.") i trzeba ją
    # doprowadzić do tej samej postaci, co nagłówek karty („art. 398¹⁴").
    "przepisy":     ("SELECT tekst, numer_kanon FROM artykuly WHERE id=?",
                     ("tekst", "numer_kanon")),
    "komentarze":   ("SELECT tresc FROM komentarze WHERE id=?", ("tresc",)),
    # B10 (05.09.2026): karta linii orzeczniczej brała tytuł z pól komentarza
    # (`cytat`, `numer_artykulu`), których pakiet dla linii nie niesie — stąd
    # nagłówek „art. — — Komentarz" na wszystkich kartach. Dociągamy więc
    # własny tytuł i zagadnienie linii razem z treścią.
    "linie":        ("SELECT tresc, tytul, zagadnienie FROM linie WHERE id=?",
                     ("tresc", "tytul", "zagadnienie")),
}

# ── C3: indeks górny także w PIERWSZEJ LINII brzmienia przepisu ────────────
# Nagłówek karty od etapu 3 audytu drukuje „art. 398¹⁴", ale pierwsza linia
# treści pochodzi wprost z tekstu jednolitego i niesie numer spłaszczony:
# „Art. 39814. Oddalenie skargi kasacyjnej" — czyta się to jak artykuł
# trzydzieści dziewięć tysięcy osiemset czternaście.
# Kolumna `numer` bywa kluczem wyszukiwania i pozostaje NIETKNIĘTA; źródłem
# postaci drukowanej jest wyłącznie `numer_kanon` („398^14"). Poprawka jest
# PREZENTACYJNA — treść w bazie zostaje taka, jaka przyszła z Dziennika Ustaw.
_INDEKS_NA_ASCII = {ord(z): str(c) for c, z in enumerate("⁰¹²³⁴⁵⁶⁷⁸⁹")}


def indeks_gorny_w_naglowku(tekst, numer_kanon):
    """`Art. 39814. …` → `Art. 398¹⁴. …`, gdy kanon mówi o indeksie górnym.

    Zmieniamy WYŁĄCZNIE numer w nagłówku jednostki na początku treści; dalsza
    część brzmienia (powołania na inne przepisy) zostaje bez zmian, bo bez
    kanonu tamtych jednostek nie wiadomo, gdzie kończy się numer, a zaczyna
    indeks. Nic nie jest skracane ani usuwane."""
    if not tekst or not numer_kanon or "^" not in str(numer_kanon):
        return tekst
    druk = numer_druk(numer_kanon)
    plaski = druk.translate(_INDEKS_NA_ASCII)
    if druk == plaski:
        return tekst
    wzor = re.compile(r"^(\s*(?:Art|§)\.\s*)" + re.escape(plaski) + r"(?![0-9])")
    return wzor.sub(lambda m: m.group(1) + druk, tekst, count=1)


# Ślady po imporcie, których czytelnik nie ma prawa zobaczyć w treści.
_ARTEFAKTY_IMPORTU = re.compile(
    r"^[ \t]*(?:#+[ \t]*Komentarz do art\..*"
    r"|\*\*(?:Publikacja|Stan prawny|Autor|Wydawnictwo|Kompletność|Źródło|Licencja)"
    r"[ \t]*:?\*\*.*"
    r"|documentId[ \t]*:.*"
    r"|pobrano[ \t]*:.*)$",
    re.MULTILINE)


def _oczysc_tresc(tekst: str) -> str:
    """Zdejmuje nagłówki techniczne importu. Treści merytorycznej nie tyka i
    niczego nie skraca."""
    t = _ARTEFAKTY_IMPORTU.sub("", str(tekst))
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


# ── AUTOTEZA NA KARCIE (06.09.2026) ────────────────────────────────────────
# 70,2% orzeczeń nie ma tezy własnej. `autotezy_ai` (87 156 tez, dopięcie po
# `danaco_id` do 39 263 orzeczeń — 100%) służyło dotąd wyłącznie za ukrytą
# podpowiedź, który PRZEPIS pokazać, a treść tezy była odrzucana.
_SQL_AUTOTEZA = (
    "SELECT a.teza FROM orzeczenia o "
    "JOIN autotezy_ai a ON a.danaco_id = o.danaco_id "
    "WHERE o.id = ? AND a.teza IS NOT NULL AND TRIM(a.teza) <> '' "
    "ORDER BY a.pozycja LIMIT 1")


def _autoteza(c, ident) -> str:
    """Teza opracowana maszynowo dla orzeczenia bez tezy własnej. Pusty ciąg,
    gdy jej nie ma — karta nie udaje wtedy, że coś ma. Klucz `danaco_id` jest
    przedrostkiem klucza głównego `autotezy_ai`, więc odczyt jest punktowy."""
    try:
        wiersz = c.execute(_SQL_AUTOTEZA, (ident,)).fetchone()
    except sqlite3.Error:
        return ""
    return _oczysc_tresc(wiersz[0]) if wiersz and wiersz[0] else ""


# ── PRÓG TRAFNOŚCI (wada A4, 05.09.2026) ───────────────────────────────────
# Było: wyszukiwarka NIGDY nie mówiła „nie znalazłem". Dla frazy `zzzqqqxxx`
# oddawała 30 trafień (pierwsze: § 2 rozporządzenia o Centralnym Porcie
# Komunikacyjnym), bo silnik zawsze zwraca komplet, a strona pokazywała go bez
# oceny. Ekran „Brak wyników" istniał, ale był nieosiągalny.
# Jest: dwie bramki, obie zmierzone na zestawie kontrolnym
# (/srv/danaco/baza-lex/dane/zestaw-kontrolny, 145 pozycji):
#   1) `ranga` — wynik scalania rankingów (RRF) z API. Zapytanie bez pokrycia
#      leksykalnego dostaje trafienia z JEDNEJ warstwy (wektor), więc jego
#      ranga nie przekracza 1/61 = 0,01639. PROG_RANGA = 0,02 leży nad tym
#      sufitem i pod najniższą rangą trafienia wielowarstwowego (0,1).
#   2) pokrycie leksykalne — udział słów zapytania obecnych w treści trafienia,
#      z tolerancją literówek (trigramy). Bramka nr 2 ratuje przypadek LI04
#      („zadośćuczynienei za krzwdę"): poprawne trafienie ma rangę 0,01538,
#      czyli PONIŻEJ progu rangi, ale pełne pokrycie słów zapytania.
# Trafienie zostaje, gdy przejdzie DOWOLNĄ bramkę. Trasy klucza (klucz-przepis,
# klucz-sygnatura) nie mają rangi i nie podlegają ocenie — to trafienie wprost.
# UWAGA: to filtr LISTY, nie treści. Żadnego wyniku nie skraca (zakaz ucinania,
# polecenie Operatora 12:15 UTC).
PROG_RANGA = 0.02
PROG_LEKSYKALNY = 0.5
_ZNAKI_SCORE = 20000        # ile znaków treści bierzemy DO OCENY (nie do wyświetlenia)

_STOP = {
    "aby", "albo", "ale", "bez", "być", "czy", "dla", "gdy", "iii", "ile", "jak",
    "jest", "kto", "lub", "mnie", "nie", "oraz", "pod", "przez", "przy", "sie",
    "się", "tego", "tym", "was", "według", "właśnie", "który", "która", "które",
    "moge", "mogę", "mozna", "można", "musze", "muszę", "cos", "coś", "ktos",
    "ktoś", "jego", "jej", "ich", "ten", "ta", "to", "co", "na", "do", "od", "za",
    "we", "ze", "po", "przed", "nad", "czym", "tylko", "juz", "już",
}
_ODMIANA = str.maketrans("ąćęłńóśźż", "acelnoszz")


def _norm_txt(s: str) -> str:
    return str(s or "").lower().translate(_ODMIANA)


def _tokeny_zapytania(q: str) -> list[str]:
    """Słowa znaczące zapytania: bez ogonków, bez słów pustych, ≥ 4 znaki."""
    return [t for t in re.findall(r"[0-9a-z]{4,}", _norm_txt(q)) if t not in _STOP]


def _trigramy(s: str) -> set:
    s = f"  {s} "
    return {s[i:i + 3] for i in range(len(s) - 2)}


def _pokrycie_leksykalne(tokeny: list[str], tekst: str) -> float:
    """Udział słów zapytania obecnych w treści trafienia. Literówkę uznaje za
    trafienie, gdy podobieństwo trigramowe do jakiegoś słowa treści ≥ 0,5."""
    if not tokeny:
        return 1.0
    t = _norm_txt(tekst)[:_ZNAKI_SCORE]
    slowa = set(re.findall(r"[0-9a-z]{4,}", t))
    trafione = 0
    for tok in tokeny:
        if tok in t:
            trafione += 1
            continue
        g = _trigramy(tok)
        for s in slowa:
            if abs(len(s) - len(tok)) > 4:
                continue
            h = _trigramy(s)
            if len(g & h) / len(g | h) >= 0.5:
                trafione += 1
                break
    return trafione / len(tokeny)


def _tekst_do_oceny(w: dict) -> str:
    """Materiał, na którym mierzymy pokrycie: opis trafienia + jego treść."""
    czesci = [w.get(p) for p in ("cytat", "oznaczenie", "tytul", "akt", "jednostka",
                                 "sygnatura", "sad", "autor", "zagadnienie",
                                 "teza", "tekst", "tresc", "migawka")]
    return " ".join(str(c) for c in czesci if c)


def _odsiej_nietrafne(q: str, wyniki: list[dict]) -> list[dict]:
    """Zdejmuje z listy trafienia poniżej progu trafności (A4). Nie zmienia
    treści żadnego wyniku — tylko decyduje, czy w ogóle ma się pokazać."""
    tokeny = _tokeny_zapytania(q)
    zostaje = []
    for w in wyniki:
        ranga = w.get("ranga")
        if ranga is None:                    # trasa klucza — trafienie wprost
            zostaje.append(w)
            continue
        if float(ranga) >= PROG_RANGA:
            zostaje.append(w)
            continue
        if _pokrycie_leksykalne(tokeny, _tekst_do_oceny(w)) >= PROG_LEKSYKALNY:
            zostaje.append(w)
    return zostaje


def _uzupelnij_tresc(wyniki: list) -> None:
    """Dociąga PEŁNĄ treść z lex.db dla całej listy wyników: jedno połączenie
    tylko-do-odczytu, zapytania po kluczu głównym. Nie skraca niczego."""
    if not wyniki:
        return
    try:
        c = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=5)
    except sqlite3.Error:
        for w in wyniki:
            w["_niepelny"] = True
        return
    # Bez `row_factory` wiersz wraca krotką i `dict(wiersz)` wywraca się na
    # „object is not iterable" — połączenie `_uzupelnij_tresc` otwiera sobie
    # osobno, więc ustawienia z `db_ro()` go nie dotyczą (wada wykryta 06.09.2026
    # w chwili, gdy karta zaczęła sięgać po autorytet).
    c.row_factory = sqlite3.Row
    _podlacz_autorytet(c)
    try:
        for w in wyniki:
            w.pop("migawka", None)      # urywek chunku — na kartę nie trafia nigdy
            zapytanie = _ZAPYTANIA_PELNEJ_TRESCI.get(w.get("_klucz", ""))
            ident = w.get("id")
            if not zapytanie or ident is None:
                w["_niepelny"] = True
                continue
            sql, pola = zapytanie
            try:
                wiersz = c.execute(sql, (ident,)).fetchone()
            except sqlite3.Error:
                wiersz = None
            if not wiersz:
                w["_niepelny"] = True
                continue
            for pole, wartosc in zip(pola, wiersz):
                w[pole] = _oczysc_tresc(wartosc) if wartosc else ""
            # Pierwsze pole każdego zapytania to POLE TREŚCI (teza/tekst/tresc);
            # pola dalsze są opisowe (tytuł, zagadnienie) i nie mogą przesądzać
            # o tym, że treść jest kompletna.
            w["_niepelny"] = not w.get(pola[0])
            if w.get("_klucz") == "przepisy":       # C3: indeks górny w treści
                w["tekst"] = indeks_gorny_w_naglowku(
                    w.get("tekst"), w.get("numer_kanon"))
            if w.get("_klucz") == "orzecznictwo":
                if not w.get("teza"):
                    # Pierwszeństwo: teza urzędowa przed maszynową.
                    w["teza_zbioru"] = _teza_zbioru(c, ident)
                    if not w["teza_zbioru"]:
                        w["autoteza"] = _autoteza(c, ident)
                # Liczba powołań na karcie wyniku: użytkownik ma widzieć, czy
                # patrzy na orzeczenie powoływane setki razy, czy na jednostkowe
                # rozstrzygnięcie. Odczyt punktowy po kluczu głównym.
                a = _autorytet(c, ident)
                if a and a.get("powolan"):
                    w["powolan"] = a["powolan"]
        _sygnal_przepisow(c, wyniki)
    finally:
        c.close()


def _sygnal_przepisow(c, wyniki: list) -> None:
    """Ile orzeczeń stosuje przepis — z gotowej `linia_wyliczona`, odczyt po
    kluczu głównym. Osobne przejście, bo trasa klucz-przepis oddaje rekord BEZ
    pola `id` i główna pętla pomija go przed dociągnięciem czegokolwiek."""
    for w in wyniki:
        if w.get("_klucz") != "przepisy" or not w.get("akt_skrot"):
            continue
        try:
            l = c.execute(
                "SELECT orzeczen FROM aut.linia_wyliczona "
                "WHERE akt_skrot=? AND numer=?",
                (w.get("akt_skrot"), w.get("numer"))).fetchone()
        except sqlite3.Error:
            return
        if l and l[0]:
            w["orzeczen_stosujacych"] = l[0]


def _splaszcz_pakiet(pakiet: dict) -> list[dict]:
    """Pakiet nawigatora → jedna płaska lista z polem `_typ`. Obsługuje trzy
    kształty zwrotki: pakiet zwykły (cztery listy), trasę klucz-przepis
    (pojedynczy przepis + wzmocnienia) i trasę klucz-sygnatura (jedno
    orzeczenie) — router `szukaj_pakiet` wybiera je po postaci frazy."""
    trasa = pakiet.get("trasa", "")
    wyniki: list[dict] = []

    def _dodaj(zrodlo, klucz: str) -> None:
        for w in zrodlo or []:
            if isinstance(w, dict):
                pozycja = dict(w)
                pozycja["_typ"] = _TYP_SZABLONU[klucz]
                pozycja["_klucz"] = klucz
                wyniki.append(pozycja)

    if trasa == "klucz-przepis":
        _dodaj([pakiet.get("przepis")] if pakiet.get("przepis") else [], "przepisy")
        _dodaj(pakiet.get("orzecznictwo"), "orzecznictwo")
        _dodaj(pakiet.get("komentarze"), "komentarze")
        _dodaj(pakiet.get("linie"), "linie")
    elif trasa == "klucz-sygnatura":
        _dodaj([pakiet.get("orzeczenie")] if pakiet.get("orzeczenie") else [],
               "orzecznictwo")
    else:
        _dodaj(pakiet.get("przepisy"), "przepisy")
        _dodaj(pakiet.get("orzecznictwo"), "orzecznictwo")
        _dodaj(pakiet.get("komentarze"), "komentarze")
        _dodaj(pakiet.get("linie"), "linie")
    _uzupelnij_tresc(wyniki)
    return wyniki


async def _szukaj_zakres(q: str, zakres: str, ile: int) -> tuple[list[dict], str | None]:
    """Wyszukanie z zawężeniem zakresu. Zawężenie realizuje się większym
    limitem dla żądanego typu, polem `typy` (2.3 — API z obsługą liczy tylko
    tę sekcję) i odfiltrowaniem pozostałych — nie zaś innym wejściem do silnika.
    Zwraca (lista, blad): przy awarii API lista jest pusta, a `blad` niesie
    komunikat klienta (3.1) — wywołujący odróżnia awarię od braku wyników."""
    klucz = _ZAKRES_NA_KLUCZ.get(zakres)
    if klucz is None:                       # zakres nieznany → pakiet pełny
        pakiet = await szukaj_pakiet(q, limit_orzeczenia=ile)
        if "blad" in pakiet:
            return [], str(pakiet["blad"])
        return _splaszcz_pakiet(pakiet), None
    limity = {"limit_przepisy": 5, "limit_orzeczenia": 8,
              "limit_komentarze": 3, "limit_linie": 2}
    limity[_KLUCZ_NA_LIMIT[klucz]] = ile
    pakiet = await szukaj_pakiet(q, typy=[klucz], **limity)
    if "blad" in pakiet:
        return [], str(pakiet["blad"])
    wszystkie = _splaszcz_pakiet(pakiet)
    return [w for w in wszystkie if w.get("_klucz") == klucz], None


# ── Linia orzecznicza (SPEC § 11) ───────────────────────────────────────────
# Źródłem jest wyłącznie trasa API `/linia_orzecznicza` (graf cytowań liczony
# na żywo dla frazy). Witryna niczego tu nie dolicza: kolejność członków nurtu
# ustala `dopasowanie_procent` z API, a nie ranga sądu, rodzaj czy świeżość
# (§ 11.3 — zakaz heurystyki „ważności powołania"). Nazwanie stanowiska
# dominującego i rozbieżności należy do modelu (§ 11.4), nie do tego kodu.

LINIA_FILARY = 4                      # ile filarów prosimy z API
LINIA_NA_FILAR = 6                    # ilu członków nurtu na filar
# Osobny, KRÓTSZY limit niż 60 s klienta. Pomiar 05.09.2026: „zasiedzenie
# służebności przesyłu" 10,3 s, „dobra wiara posiadacza" 12,4 s, ale
# „wypowiedzenie umowy o pracę" nie kończy się w 300 s (fraza o bardzo szerokim
# zbiorze cytujących). Strona wyników nie może czekać na to całym oddechem —
# po limicie sekcja mówi wprost, że linii nie policzono, a reszta strony stoi.
LINIA_LIMIT_S = 25.0


async def _linia_orzecznicza(q: str) -> dict:
    """POST /linia_orzecznicza. Zwraca surowy słownik z API albo {"blad": …}."""
    dane = {"zapytanie": q, "filary": LINIA_FILARY, "na_filar": LINIA_NA_FILAR}
    return await asyncio.to_thread(
        klient._post, "/linia_orzecznicza", dane, LINIA_LIMIT_S)


async def _cytowane_przez(sygnatura: str | None, orz_id: int | None,
                          q: str | None, limit: int = 12) -> dict:
    """POST /cytowane_przez — dla karty pojedynczego orzeczenia (§ 11.2 D)."""
    dane: dict = {"limit": int(limit)}
    if sygnatura:
        dane["sygnatura"] = sygnatura
    if orz_id:
        dane["id"] = int(orz_id)
    if q:
        dane["zapytanie"] = q
    return await asyncio.to_thread(
        klient._post, "/cytowane_przez", dane, klient.limit_szukania)


def _rok(data_tekst) -> int | None:
    tekst = str(data_tekst or "")[:4]
    return int(tekst) if tekst.isdigit() else None


def _diagram_linii(odp: dict) -> dict | None:
    """Geometria diagramu liczona po stronie serwera — SVG wychodzi gotowe,
    więc działa bez JavaScriptu i bez bibliotek zewnętrznych. Oś pozioma to
    czas; promień punktu filaru rośnie z liczbą powołań (pierwiastek, żeby
    1 142 powołań nie zasłoniło 330); nasycenie punktu nurtu to
    `dopasowanie_procent` prosto z API."""
    nurty = [n for n in (odp.get("nurty") or []) if isinstance(n, dict)]
    if not nurty:
        return None

    lata: list[int] = []
    for n in nurty:
        r = _rok((n.get("filar") or {}).get("data_wyroku"))
        if r:
            lata.append(r)
        for c in n.get("czlonkowie") or []:
            r = _rok(c.get("data_wyroku"))
            if r:
                lata.append(r)
    if not lata:
        return None
    rok_min, rok_max = min(lata), max(lata)
    if rok_max == rok_min:
        rok_max = rok_min + 1

    lewy, prawy = 118, 34             # margines na etykietę sygnatury / prawy luz
    szer = 940
    pas = 84                          # wysokość pasa jednego nurtu
    gora = 46                         # miejsce na oś lat
    wys = gora + pas * len(nurty) + 30
    szer_osi = szer - lewy - prawy

    def x_roku(rok: int) -> float:
        return lewy + szer_osi * (rok - rok_min) / (rok_max - rok_min)

    def promien(powolan: int) -> float:
        maks = max(1, max(int((n.get("filar") or {}).get("powolan") or 0)
                          for n in nurty))
        return 6.0 + 13.0 * math.sqrt(max(0, int(powolan or 0)) / maks)

    pasy = []
    lata_czlonkow: dict[int, set] = {}
    for i, n in enumerate(nurty):
        f = dict(n.get("filar") or {})
        y = gora + pas * i + pas / 2
        rok_f = _rok(f.get("data_wyroku"))
        czlonkowie = []
        for c in n.get("czlonkowie") or []:
            rok_c = _rok(c.get("data_wyroku"))
            if not rok_c:
                continue
            proc = c.get("dopasowanie_procent")
            # Procent null (zapytanie bez frazy) = brak podstawy do nasycenia;
            # punkt rysujemy neutralnie i mówimy o tym w wykazie (§ reguła 6).
            ma_proc = isinstance(proc, (int, float))
            czlonkowie.append({
                "id": c.get("id"), "sygnatura": c.get("sygnatura"),
                "sad": c.get("sad"), "rodzaj": c.get("rodzaj"),
                "data_wyroku": c.get("data_wyroku"),
                "procent": int(proc) if ma_proc else None,
                "x": round(x_roku(rok_c), 1),
                # Wysokość ponad linią pasa również niesie procent — czytelne
                # także przy monochromatycznym wydruku.
                "y": round(y - (18.0 * (int(proc) / 100.0) if ma_proc else 9.0), 1),
                "krycie": round(0.30 + 0.70 * (int(proc) / 100.0), 2) if ma_proc else 0.45,
                "r": 5.5 if ma_proc else 4.5,
            })
            lata_czlonkow.setdefault(rok_c, set()).add(i)
        pasy.append({
            "i": i,
            "y": round(y, 1),
            "filar": f,
            "okres": n.get("okres") or {},
            "powolan_wszystkich": n.get("powolan_wszystkich"),
            "pokazano": n.get("pokazano"),
            "x": round(x_roku(rok_f), 1) if rok_f else None,
            "r": round(promien(f.get("powolan")), 1) if rok_f else None,
            "czlonkowie": czlonkowie,
        })

    # Rozbieżność: rok, w którym orzeczenia z RÓŻNYCH nurtów (różne filary)
    # stoją obok siebie. Diagram ma to pokazać, a nie uśrednić (§ 11.2).
    # Kod tylko zaznacza miejsce — nazwanie rozbieżności należy do modelu.
    zbiegi = [{"rok": r, "x": round(x_roku(r), 1), "nurtow": len(s)}
              for r, s in sorted(lata_czlonkow.items()) if len(s) > 1]

    krok = max(1, round((rok_max - rok_min) / 8) or 1)
    znaczniki = list(range(rok_min, rok_max + 1, krok))
    if znaczniki[-1] != rok_max:
        znaczniki.append(rok_max)

    return {
        "szerokosc": szer, "wysokosc": wys, "gora": gora, "lewy": lewy,
        "prawy": szer - prawy, "pas": pas,
        "rok_min": rok_min, "rok_max": rok_max,
        "znaczniki": [{"rok": r, "x": round(x_roku(r), 1)} for r in znaczniki],
        "pasy": pasy, "zbiegi": zbiegi,
    }


def _sekcja_linii(odp: dict | None) -> dict:
    """Stan sekcji „Linia orzecznicza" dla szablonu: dane, diagram, powód pustki."""
    if odp is None:
        return {"stan": "brak_zapytania", "nurty": [], "diagram": None}
    if "blad" in odp:
        return {"stan": "blad", "komunikat": str(odp["blad"]), "nurty": [],
                "diagram": None}
    nurty = [n for n in (odp.get("nurty") or []) if isinstance(n, dict)]
    if not nurty:
        return {"stan": "brak", "nurty": [], "diagram": None}
    return {
        "stan": "jest",
        "nurty": nurty,
        "diagram": _diagram_linii(odp),
        "skala_frazy": odp.get("skala_frazy"),
        "uwaga": odp.get("uwaga"),
        "nurtow": odp.get("nurtow") or len(nurty),
    }


# Sekcje strony wyników (§ 11.1). Kolejność jest DANYMI, nie strukturą
# szablonu — docelowo ustala ją model (§ 4), dziś kolejność domyślna. Sekcja
# pusta zostaje widoczna z komunikatem „brak trafień": jej zniknięcie ukrywa brak.
_SEKCJE_DOMYSLNE = [
    {"klucz": "analiza",    "tytul": "Analiza",           "rodzaj": "analiza"},
    {"klucz": "linia",      "tytul": "Linia orzecznicza", "rodzaj": "linia"},
    {"klucz": "przepisy",   "tytul": "Przepisy",          "rodzaj": "karty"},
    {"klucz": "orzecznictwo", "tytul": "Orzecznictwo",    "rodzaj": "karty"},
    {"klucz": "komentarze", "tytul": "Komentarze",        "rodzaj": "karty"},
    {"klucz": "linie",      "tytul": "Linie redakcyjne",  "rodzaj": "karty"},
]
# Zakres zawężony → który klucz repozytorium jest w grze (do komunikatu
# „poza wybranym zakresem", żeby pusta sekcja nie udawała braku w bazie).
_ZAKRES_NA_SEKCJE = {"orzeczenia": "orzecznictwo", "artykuly": "przepisy",
                     "komentarze": "komentarze", "linie": "linie"}


def _sekcje_wynikow(wyniki_strony: list[dict], wyniki_wszystkie: list[dict],
                    zakres: str, linia: dict) -> list[dict]:
    """Rozdziela płaską listę na sekcje § 11.1 i dokłada liczniki
    „pokazano N z M". Nic nie usuwa i nic nie dolicza."""
    wybrany = _ZAKRES_NA_SEKCJE.get(zakres)
    sekcje = []
    for wzorzec in _SEKCJE_DOMYSLNE:
        s = dict(wzorzec)
        if s["rodzaj"] == "karty":
            s["karty"] = [w for w in wyniki_strony if w.get("_klucz") == s["klucz"]]
            s["wszystkich"] = len([w for w in wyniki_wszystkie
                                   if w.get("_klucz") == s["klucz"]])
            s["pokazano"] = len(s["karty"])
            s["poza_zakresem"] = bool(wybrany) and s["klucz"] != wybrany
        elif s["rodzaj"] == "linia":
            s["linia"] = linia
            s["pokazano"] = len(linia.get("nurty") or [])
            s["wszystkich"] = linia.get("nurtow") or s["pokazano"]
        sekcje.append(s)
    return sekcje


# Zakładki przełącznika nad wynikami — kolejność i etykiety (A3). Jednocześnie
# ZAMKNIĘTA lista dopuszczalnych wartości `zakres`: cokolwiek spoza niej = 404.
_ZAKRESY_STRONY = [
    ("wszystko", "Wszystko"),
    ("orzeczenia", "Orzeczenia"),
    ("artykuly", "Przepisy"),
    ("komentarze", "Komentarze"),
    ("linie", "Linie orzecznicze"),
]
_ZAKRESY_DOZWOLONE = {w for w, _ in _ZAKRESY_STRONY}


@app.get("/szukaj", response_class=HTMLResponse)
async def strona_szukaj(
    request: Request,
    q: str = Query("", alias="q"),
    zakres: str = Query("wszystko"),
    strona: int = Query(1, ge=1),
):
    # ── ZAKRES: zamknięta lista (wada A3, 05.09.2026) ───────────────────────
    # Było: nieznana wartość `zakres` cicho dawała pakiet pełny, więc każdy
    # literówka-zakres udawał poprawną stronę, a zakresy `komentarze` i `linie`
    # działały pod adresem, choć nie było ich w przełączniku (treść z obcą marką
    # indeksowalna przez Google, interfejs niekompletny).
    # Jest: treść jest już wyczyszczona z artefaktów importu, więc oba zakresy
    # mają swoje zakładki, a wartość spoza listy daje 404 (decyzja Operatora).
    zakres = zakres or "wszystko"        # pusty parametr = brak zawężenia
    if zakres not in _ZAKRESY_DOZWOLONE:
        raise HTTPException(404, "Nieznany zakres wyszukiwania")

    per_page = 20
    wyniki: list[dict] = []
    total = 0
    blad_silnika = False
    # Zakres zawężony: API oddaje najwyżej SUFIT_API pozycji jednej sekcji,
    # więc stron jest co najwyżej SUFIT_API // per_page (3.5); „wszystko" to
    # jeden pakiet mieszany — stronicowanie po jego długości jak dotąd.
    max_strona = SUFIT_API // per_page if zakres in _ZAKRES_NA_KLUCZ else None
    if max_strona is not None and strona > max_strona:
        strona = max_strona

    odp_linii = None
    if q.strip():
        # Linia orzecznicza (§ 11) idzie RÓWNOLEGLE z wyszukiwaniem — to osobna
        # trasa API o własnym koszcie (pomiar 05.09.2026: 10,3 s), więc szeregowo
        # doliczyłaby się do czasu strony w całości.
        if zakres in ("wszystko", "", None):
            zadanie_wynikow = szukaj_pakiet(q, limit_orzeczenia=per_page)
        else:
            zadanie_wynikow = _szukaj_zakres(q, zakres, per_page * strona)
        zwrot, odp_linii = await asyncio.gather(zadanie_wynikow,
                                                _linia_orzecznicza(q))
        if zakres in ("wszystko", "", None):
            blad_silnika = "blad" in zwrot
            wyniki_raw = [] if blad_silnika else _splaszcz_pakiet(zwrot)
        else:
            wyniki_raw, blad = zwrot
            blad_silnika = blad is not None
        # A4: próg trafności. Przy zerze trafień po odsianiu strona pokazuje
        # istniejący ekran „Brak wyników" — po raz pierwszy osiągalny.
        if not blad_silnika:
            wyniki_raw = _odsiej_nietrafne(q, wyniki_raw)
        total = len(wyniki_raw)
        # B12 (05.09.2026): `strona` była brana z adresu bez związku z liczbą
        # trafień, więc `?strona=99` dla zbioru dwustronicowego pokazywało
        # naraz „30 wyników" (nagłówek liczy `total`) i „Brak wyników" (lista
        # pusta po wycinku), a stronicowanie oferowało numery spoza zakresu.
        # Teraz numer strony jest przycięty do liczby stron wynikającej
        # z `total` — wycinek nigdy nie wypada poza listę.
        liczba_stron = max(1, -(-total // per_page))
        if strona > liczba_stron:
            strona = liczba_stron
        wyniki = wyniki_raw[per_page * (strona - 1):per_page * strona]
    else:
        liczba_stron = 1
        wyniki_raw = []

    linia = _sekcja_linii(odp_linii)
    return templates.TemplateResponse(request, "szukaj.html", {
        "q": q, "zakres": zakres, "klauzul": _klauzul_dla_frazy(q),
        "wyniki": wyniki, "total": total, "strona": strona,
        "per_page": per_page, "aktywna": "szukaj", "blad_silnika": blad_silnika,
        "max_strona": max_strona, "liczba_stron": liczba_stron,
        "zakresy": _ZAKRESY_STRONY,
        "linia": linia,
        "sekcje": _sekcje_wynikow(wyniki, wyniki_raw, zakres, linia),
    })


@app.get("/akty", response_class=HTMLResponse)
def lista_aktow(
    request: Request,
    strona: int = Query(1, ge=1),
    q: str = Query(""),
    obowiazujace: int = Query(1, ge=0, le=1),
):
    """C2: domyślnie akty obowiązujące, najnowsze na górze, kodeksy wyeksponowane.
    Wcześniej porządek po skrócie dawał na pierwszej stronie wyłącznie akty
    z lat 1918-1919, a do kodeksów trzeba było przejść 759 stron."""
    c = db_ro()
    per_page = 50
    offset = (strona - 1) * per_page

    warunki, params = [], []
    if q.strip():
        warunki.append("(nazwa LIKE ? OR skrot LIKE ?)")
        params.extend([f"%{q}%", f"%{q}%"])
    if obowiazujace:
        warunki.append("status IN ('obowiązujący', 'objęty tekstem jednolitym')")
    where = ("WHERE " + " AND ".join(warunki)) if warunki else ""
    # NULLIF: akty bez daty na koniec listy, nie na jej czoło.
    porzadek = ("ORDER BY COALESCE(NULLIF(data_aktu, ''), '0000-00-00') DESC, "
                "nazwa COLLATE NOCASE, skrot")
    rows = c.execute(f"SELECT * FROM akty {where} {porzadek} LIMIT ? OFFSET ?",
                     params + [per_page, offset]).fetchall()
    total = c.execute(f"SELECT COUNT(*) FROM akty {where}", params).fetchone()[0]

    akty = []
    for r in rows:
        a = dict(r)
        a["nazwa_wlasciwa"] = lex_nazwy.nazwa_wlasciwa(a.get("nazwa")) or a["skrot"]
        akty.append(a)

    kodeksy = []
    if strona == 1 and not q.strip():
        kodeksy = [dict(r) for r in c.execute(
            "SELECT skrot, nazwa, status FROM akty WHERE nazwa LIKE 'Kodeks%' "
            "AND skrot NOT LIKE '%-%' AND status='obowiązujący' "
            "AND nazwa NOT LIKE 'Kodeks etyki%' AND nazwa NOT LIKE 'Kodeks Etyki%' "
            "AND nazwa NOT LIKE 'Kodeks Dobrej%' "
            "GROUP BY nazwa ORDER BY nazwa COLLATE NOCASE")]
        for k in kodeksy:
            k["nazwa_wlasciwa"] = lex_nazwy.nazwa_wlasciwa(k.get("nazwa")) or k["skrot"]

    max_stron = math.ceil(total / per_page) if total else 1
    return templates.TemplateResponse(request, "akty.html", { "akty": akty,
        "total": total, "strona": strona, "per_page": per_page,
        "q": q, "aktywna": "akty", "obowiazujace": obowiazujace,
        "kodeksy": kodeksy,
        "max_stron": max_stron,
        "strony": okno_stron(strona, max_stron),
    })


# ── METRYKA AKTU (kontrakt E5 dla E6, 05.09.2026) ───────────────────────────
# Karta aktu drukowała surowe kolumny i pokazywała puste wiersze tam, gdzie
# baza nic nie ma. Metryka to gotowa lista par (etykieta, wartość) — WYŁĄCZNIE
# z wartościami niepustymi, więc szablon nie musi sam pilnować, czego nie
# pokazywać, i nigdy nie wydrukuje pustej pauzy. Nic nie jest dopisywane:
# brak daty wejścia w życie zostaje brakiem (6 260 aktów uzupełnia osobny bieg).
_POLA_METRYKI_AKTU = [
    ("publikator", "Publikator"),
    ("data_aktu", "Data aktu"),
    ("wejscie_w_zycie", "Wejście w życie"),
    ("wersja_od", "Brzmienie od"),
    ("wersja_do", "Brzmienie do"),
    ("status", "Status"),
    ("dziedzina", "Dziedzina"),
]


def _metryka_aktu(akt: dict) -> list[dict]:
    metryka = []
    for pole, etykieta in _POLA_METRYKI_AKTU:
        wartosc = (akt.get(pole) or "").strip() if isinstance(
            akt.get(pole), str) else akt.get(pole)
        if wartosc:
            metryka.append({"pole": pole, "etykieta": etykieta, "wartosc": wartosc})
    return metryka


# Skrót aktu jest dziś identyfikatorem ELI ze znakami „/" (DU/1918/17) — 36 159
# z 37 492 aktów. Przy zwykłym `{skrot}` Starlette nie dopuszcza ukośnika i KAŻDY
# odnośnik z listy aktów oddawał 404 (pomiar 10:44, szturm 05.09.2026); stąd
# konwerter `:path`. Trasa jest ostatnią pod /akt/, więc nie przesłania innych.
@app.get("/akt/{skrot:path}", response_class=HTMLResponse)
def szczegoly_aktu(request: Request, skrot: str):
    c = db_ro()
    akt = c.execute("SELECT * FROM akty WHERE skrot=?", (skrot,)).fetchone()
    if not akt:
        raise HTTPException(404, "Akt nie znaleziony")
    try:                                   # etap 3 audytu bazy: kanon indeksu górnego
        artykuly = c.execute(
            "SELECT id, numer, oznaczenie, tytul, substr(tekst,1,300) tekst, pozycja, "
            "numer_kanon FROM artykuly WHERE akt_skrot=? ORDER BY pozycja",
            (skrot,)).fetchall()
    except sqlite3.OperationalError:       # baza bez kolumny numer_kanon
        artykuly = c.execute(
            "SELECT id, numer, oznaczenie, tytul, substr(tekst,1,300) tekst, pozycja "
            "FROM artykuly WHERE akt_skrot=? ORDER BY pozycja",
            (skrot,)).fetchall()
    akt_d = dict(akt)
    akt_d["nazwa_wlasciwa"] = lex_nazwy.nazwa_aktu(c, skrot)
    akt_d["metryka"] = _metryka_aktu(akt_d)
    arty = []
    for a in artykuly:
        d = dict(a)
        nr_druk = numer_druk(d.get("numer_kanon") or d.get("numer"))
        typ_j, nr = lex_nazwy.jednostka_z_oznaczenia(d.get("oznaczenie"), nr_druk)
        d["jednostka"] = f"{typ_j} {nr}".strip()
        d["numer_druk"] = nr_druk
        arty.append(d)
    akt_d["teksty_jednolite"] = _teksty_jednolite(c, skrot)
    akt_d["macierzysty"] = _akt_macierzysty(c, skrot)
    return templates.TemplateResponse(request, "akt_szczegoly.html", { "akt": akt_d,
        "artykuly": arty,
        "aktywna": "akty",
    })


@app.get("/artykul/{art_id}", response_class=HTMLResponse)
def szczegoly_artykulu(request: Request, art_id: int):
    c = db_ro()
    art = c.execute("SELECT * FROM artykuly WHERE id=?", (art_id,)).fetchone()
    if not art:
        raise HTTPException(404, "Artykuł nie znaleziony")
    akt = c.execute("SELECT * FROM akty WHERE skrot=?",
                    (art["akt_skrot"],)).fetchone()
    art_d = dict(art)
    nr_druk = numer_druk(art_d.get("numer_kanon") or art_d.get("numer"))   # etap 3: „385¹"
    art_d["numer_druk"] = nr_druk
    art_d["tekst"] = indeks_gorny_w_naglowku(                # C3: także w treści
        art_d.get("tekst"), art_d.get("numer_kanon"))
    typ_j, nr = lex_nazwy.jednostka_z_oznaczenia(art_d.get("oznaczenie"), nr_druk)
    art_d["jednostka"] = f"{typ_j} {nr}".strip()
    art_d["cytat"] = lex_nazwy.cytat_przepisu(c, art_d["akt_skrot"], nr_druk,
                                              art_d.get("oznaczenie"))
    akt_d = dict(akt) if akt else {"skrot": art_d["akt_skrot"]}
    akt_d["nazwa_wlasciwa"] = lex_nazwy.nazwa_aktu(c, art_d["akt_skrot"])

    # C11: karta artykułu przestaje być ślepym zaułkiem — jednostka poprzednia
    # i następna w obrębie aktu oraz orzeczenia stosujące przepis.
    def _sasiad(kierunek: str):
        if art_d.get("pozycja") is None:
            return None
        znak, porzadek = ("<", "DESC") if kierunek == "poprz" else (">", "ASC")
        r = c.execute(
            "SELECT id, numer, oznaczenie, tytul, numer_kanon FROM artykuly "
            f"WHERE akt_skrot=? AND pozycja {znak} ? ORDER BY pozycja {porzadek} LIMIT 1",
            (art_d["akt_skrot"], art_d["pozycja"])).fetchone()
        if not r:
            return None
        d = dict(r)
        nd = numer_druk(d.get("numer_kanon") or d.get("numer"))
        typ_s, nr_s = lex_nazwy.jednostka_z_oznaczenia(d.get("oznaczenie"), nd)
        d["jednostka"] = f"{typ_s} {nr_s}".strip()
        return d

    art_d["poprzedni"] = _sasiad("poprz")
    art_d["nastepny"] = _sasiad("nast")
    art_d["orzeczenia"] = _orzeczenia_do_przepisu(
        c, art_d["akt_skrot"], art_d.get("numer"), nr_druk,
        akt_d.get("nazwa_wlasciwa"))
    art_d["komentarze"] = _komentarze_do_przepisu(
        c, art_d["akt_skrot"], art_d.get("numer"))
    art_d["brzmienia"] = _brzmienia_historyczne(
        c, art_d["akt_skrot"], art_d.get("numer"), art_d.get("tekst"))
    art_d["linia"] = _linia_wyliczona(c, art_d["akt_skrot"], art_d.get("numer"))
    art_d["szukaj_orzeczen"] = urllib.parse.quote(
        f"art. {nr_druk} {akt_d.get('nazwa_wlasciwa') or ''}".strip())
    return templates.TemplateResponse(request, "artykul_szczegoly.html", { "artykul": art_d,
        "akt": akt_d,
        "aktywna": "akty",
    })


# ── ORZECZENIA DO PRZEPISU: RELACJA ZAMIAST ZGADYWANIA (06.09.2026) ────────
# Było: szukanie ciągu „art <numer>" w indeksie pełnotekstowym — trafiało
# przypadkiem. Jest: policzona relacja `orzeczenie_przepisy` (16 186 335 par,
# 96,1% trafia w istniejący artykuł; pomiar 06.09.2026) po `idx_op_przepis`.
# FTS zostaje zapasem, gdy relacja nie ma dla przepisu ani jednej pary.
# Sortowanie idzie po samej relacji i wąskiej `orzeczenia_ranga` (id, ranga,
# data_wyroku); do wielkiej tabeli `orzeczenia` schodzimy dopiero po osiem
# zwycięskich identyfikatorów. Pomiar 06.09 na art. 415 Kodeksu cywilnego
# (18 174 pary): 5,17 s przy złączeniu przed sortem, 2,09 s w tej postaci —
# przy tych samych ośmiu wynikach co do wiersza.
_SQL_ORZ_DO_PRZEPISU = (
    "SELECT o.id, o.sygnatura, o.sad, o.sad_typ, o.data_wyroku, o.tytul "
    "FROM (SELECT p.orzeczenie_id AS oid "
    "      FROM orzeczenie_przepisy p "
    "      LEFT JOIN orzeczenia_ranga r ON r.id = p.orzeczenie_id "
    "      WHERE p.akt_skrot = ? AND p.numer = ? "
    "      ORDER BY COALESCE(r.ranga, 9), r.data_wyroku DESC "
    "      LIMIT ?) s "
    "JOIN orzeczenia o ON o.id = s.oid")


def _orzeczenia_z_relacji(c, akt_skrot: str, numer: str, ile: int) -> list[dict]:
    """Pary przepis→orzeczenie z policzonej relacji. Pusta lista, gdy relacja
    nic dla tego przepisu nie ma albo gdy odczyt się nie powiedzie.

    Ograniczenie znane i nieusuwalne po stronie odczytu: relacja przechowuje
    numer SPŁASZCZONY („3851" dla art. 385¹) i tak samo spłaszczone jest pole
    `surowy`, przepisane z uzasadnienia. Jednostka z indeksem górnym i jednostka
    o tych samych cyfrach bez indeksu dzielą więc klucz. Rozdzielenie wymaga
    poprawki po stronie ZASILANIA (zapis kanonu przy budowie par), nie tutaj —
    filtr na odczycie tylko by gubił wiersze, niczego nie rozstrzygając."""
    if not akt_skrot or not numer:
        return []
    try:
        wiersze = [dict(r) for r in c.execute(
            _SQL_ORZ_DO_PRZEPISU, (akt_skrot, numer, ile))]
    except sqlite3.Error:
        return []
    return wiersze


# ── TEKSTY JEDNOLITE AKTU (06.09.2026) ─────────────────────────────────────
# `akty_tj_powiazania` (10 249 wierszy z ELI Sejmu) wiąże ogłoszone teksty
# jednolite z aktem macierzystym. Dotąd nieczytane, choć 3 545 z nich stoi
# w rejestrze jako osobne pozycje i dubluje wyniki wyszukiwania.
def _akt_macierzysty(c, skrot: str) -> dict | None:
    """Akt, którego ten jest tekstem jednolitym. `None` dla aktu macierzystego.

    Bez tego strona tekstu jednolitego była ślepym zaułkiem: czytelnik widział
    „DU/2014/121" i nie miał jak wrócić do Kodeksu cywilnego, którego to jest
    ogłoszony tekst jednolity."""
    if not skrot:
        return None
    try:
        w = c.execute(
            "SELECT skrot_macierzysty, rola FROM akty_tj_powiazania "
            "WHERE skrot=? AND skrot_macierzysty IS NOT NULL "
            "  AND skrot_macierzysty <> skrot", (skrot,)).fetchone()
    except sqlite3.Error:
        return None
    if not w:
        return None
    d = dict(w)
    d["nazwa"] = lex_nazwy.nazwa_aktu(c, d["skrot_macierzysty"])
    return d


def _teksty_jednolite(c, skrot: str, ile: int = 40) -> list[dict]:
    """Ogłoszone teksty jednolite aktu, od najnowszego. Pusta lista dla aktu,
    który tekstów jednolitych nie ma."""
    if not skrot:
        return []
    try:
        return [dict(r) for r in c.execute(
            "SELECT skrot, rola, artykulow FROM akty_tj_powiazania "
            "WHERE skrot_macierzysty=? AND skrot <> ? "
            "ORDER BY skrot DESC LIMIT ?", (skrot, skrot, ile))]
    except sqlite3.Error:
        return []


# ── DIAGRAM LINII ORZECZNICZEJ PRZEPISU (06.09.2026) ───────────────────────
# Oś pozioma to data wyroku, wielkość punktu to liczba powołań (pierwiastek,
# żeby 2 997 nie zasłoniło 1 312), nasycenie to ranga sądu z `orzeczenia_ranga`
# (0 = Sąd Najwyższy … 9 = pozostałe). Jeden wiersz na jedną pozycję wykazu,
# więc podpis nigdy nie nachodzi na sąsiedni i sygnatura idzie w całości.
# Geometria powstaje na serwerze — SVG wychodzi gotowe, bez JavaScriptu.
# Pozycja bez daty wyroku nie ma miejsca na osi: nie zgadujemy jej, tylko
# wypisujemy pod diagramem jako brak.
_KRYCIE_RANGI = {0: 1.0, 1: 0.92, 2: 0.86, 3: 0.74, 4: 0.62, 5: 0.52}
_KRYCIE_RANGI_DOMYSLNE = 0.42


def _diagram_linii_przepisu(pozycje: list[dict], filar_id) -> dict | None:
    """Geometria diagramu dla sekcji „Linia orzecznicza tego przepisu”.
    Zwraca None, gdy żadna pozycja nie ma daty wyroku — wtedy nie ma osi."""
    na_osi = [p for p in pozycje if _rok(p.get("data_wyroku"))]
    if not na_osi:
        return None
    lata = [_rok(p["data_wyroku"]) for p in na_osi]
    rok_min, rok_max = min(lata), max(lata)
    if rok_max == rok_min:
        rok_max = rok_min + 1

    szer, lewy, prawy_luz = 940, 58, 44
    # Odstęp wierszy 40 px: największy punkt ma promień 19, więc dwa
    # sąsiednie wiersze o zbliżonej dacie nadal się nie nachodzą.
    gora, pas = 48, 40
    szer_osi = szer - lewy - prawy_luz
    srodek = lewy + szer_osi / 2

    def x_roku(rok: int) -> float:
        return lewy + szer_osi * (rok - rok_min) / (rok_max - rok_min)

    # Wielkość punktu bierze się z powołań W TYM TEMACIE, nie z powołań
    # w całej bazie: mediana udziału tematycznego to 0,219, więc liczba
    # globalna mówi o sławie orzeczenia, a nie o jego znaczeniu dla tego
    # przepisu. Filar jest wybierany po tej samej wielkości
    # (`filar_w_temacie.py`), więc diagram i wybór filaru mierzą to samo.
    def _wt(p):
        w = p.get("powolan_w_temacie")
        return int(w) if w is not None else None

    maks = max(1, max((_wt(p) or int(p.get("powolan") or 0)) for p in na_osi))
    punkty = []
    for i, p in enumerate(na_osi):
        rok = _rok(p["data_wyroku"])
        x = x_roku(rok)
        powolan = int(p.get("powolan") or 0)
        w_temacie = _wt(p)
        miara = w_temacie if w_temacie is not None else powolan
        ranga = p.get("ranga")
        krycie = _KRYCIE_RANGI.get(ranga, _KRYCIE_RANGI_DOMYSLNE) \
            if isinstance(ranga, int) else _KRYCIE_RANGI_DOMYSLNE
        punkty.append({
            "nr": i + 1,
            "id": p.get("orzeczenie_id"),
            "sygnatura": p.get("sygnatura"),
            "sad": p.get("sad"),
            "data_wyroku": p.get("data_wyroku"),
            "powolan": powolan if p.get("powolan") is not None else None,
            "w_temacie": w_temacie,
            "ranga": ranga,
            "filar": filar_id is not None and p.get("orzeczenie_id") == filar_id,
            "x": round(x, 1),
            "y": round(gora + pas * i + pas / 2, 1),
            "r": round(5.0 + 14.0 * math.sqrt(miara / maks), 1),
            "krycie": round(krycie, 2),
            # Podpis ucieka od krawędzi: w prawej połowie osi kotwiczy się
            # końcem, więc pełna sygnatura mieści się bez ucinania.
            "kotwica": "start" if x < srodek else "end",
            "dx": 1 if x < srodek else -1,
        })

    krok = max(1, round((rok_max - rok_min) / 8) or 1)
    znaczniki = list(range(rok_min, rok_max + 1, krok))
    if znaczniki[-1] != rok_max:
        znaczniki.append(rok_max)
    return {
        "szerokosc": szer, "wysokosc": gora + pas * len(punkty) + 26,
        "gora": gora, "lewy": lewy, "prawy": szer - prawy_luz,
        "rok_min": rok_min, "rok_max": rok_max,
        "znaczniki": [{"rok": r, "x": round(x_roku(r), 1)} for r in znaczniki],
        "punkty": punkty,
    }


# ── LINIA ORZECZNICZA WYLICZONA (06.09.2026) ───────────────────────────────
# Obok 1 115 linii zredagowanych (pozycje zakupione) — linia liczona z relacji
# przepis→orzeczenie, autorytetu i dat (`linia_wyliczona.py`, tabele w pliku
# `aut`). Podaje fakt: filar, liczbę orzeczeń, udział sądów wysokich, daty
# skrajne. Nazwanie stanowiska dominującego należy do omówienia, nie do bazy.
def _linia_wyliczona(c, akt_skrot: str, numer: str) -> dict | None:
    if not akt_skrot or not numer:
        return None
    try:
        l = c.execute(
            "SELECT orzeczen, wysokich, filar_id, filar_powolan, pierwsze, ostatnie "
            "FROM aut.linia_wyliczona WHERE akt_skrot=? AND numer=?",
            (akt_skrot, numer)).fetchone()
        if not l:
            return None
        pozycje = c.execute(
            # `powolan` liczy powołania w CAŁEJ bazie, `powolan_w_temacie` —
            # tylko te, których autorzy stosują ten sam przepis. Rozróżnienie
            # dodane 06.09.2026: mediana udziału tematycznego to 0,167, więc
            # sama liczba globalna wprowadzała w błąd co do doniosłości
            # orzeczenia DLA TEGO przepisu. Kolumna bywa jeszcze pusta —
            # przeliczenie idzie przepis po przepisie.
            "SELECT p.orzeczenie_id, p.powolan, p.powolan_w_temacie, p.ranga, "
            "       p.data_wyroku, o.sygnatura, o.sad, o.sad_typ "
            "FROM aut.linia_pozycje p JOIN orzeczenia o ON o.id = p.orzeczenie_id "
            "WHERE p.akt_skrot=? AND p.numer=? "
            # Porządek wykazu idzie za tą samą wielkością, którą mierzy
            # diagram i którą wybierany jest filar: powołania w tym temacie.
            # Kolumna `poz` została nadana przy budowie po powołaniach
            # globalnych i ustawiała wyżej orzeczenia głośne gdzie indziej.
            "ORDER BY COALESCE(p.powolan_w_temacie, p.powolan) DESC, p.poz",
            (akt_skrot, numer)).fetchall()
    except sqlite3.Error:
        return None
    d = dict(l)
    d["pozycje"] = [dict(r) for r in pozycje]
    d["diagram"] = _diagram_linii_przepisu(d["pozycje"], d.get("filar_id"))
    # Pozycje bez daty wyroku wypadają z osi czasu. Wykaz je pokazuje, diagram
    # nie może — więc mówimy o nich wprost, zamiast udawać, że ich nie ma.
    d["bez_daty"] = [p for p in d["pozycje"] if not _rok(p.get("data_wyroku"))]
    return d


# ── POPRZEDNIE BRZMIENIA JEDNOSTKI (06.09.2026) ────────────────────────────
# `artykuly_historyczne` (370 964) i `akty_wersje` (2 478) — dotąd nieczytane,
# więc „stan na dzień" wyglądał jak brak danych. Brzmienie identyczne
# z obowiązującym jest pomijane: wersja aktu zmienia się także wtedy, gdy ta
# jednostka się nie zmieniła.
_SQL_BRZMIENIA = (
    "SELECT h.tekst, h.tytul, w.wersja_od, w.wersja_do, w.typ_tekstu "
    "FROM artykuly_historyczne h "
    "JOIN akty_wersje w ON w.id = h.wersja_id "
    "WHERE h.akt_skrot = ? AND h.numer = ? "
    "ORDER BY COALESCE(w.wersja_od, '') DESC")


def _brzmienia_historyczne(c, akt_skrot: str, numer: str, tekst_dzis: str | None,
                           ile: int = 12) -> list[dict]:
    """Poprzednie brzmienia jednostki, od najnowszego. Pomija brzmienia równe
    obowiązującemu; pusta lista, gdy historii nie ma."""
    if not akt_skrot or not numer:
        return []
    biezacy = " ".join((tekst_dzis or "").split())
    out, widziane = [], set()
    try:
        wiersze = c.execute(_SQL_BRZMIENIA, (akt_skrot, numer)).fetchall()
    except sqlite3.Error:
        return []
    for w in wiersze:
        znormalizowany = " ".join((w["tekst"] or "").split())
        if not znormalizowany or znormalizowany == biezacy or znormalizowany in widziane:
            continue
        widziane.add(znormalizowany)
        out.append({"tekst": _oczysc_tresc(w["tekst"]), "tytul": w["tytul"],
                    "wersja_od": w["wersja_od"], "wersja_do": w["wersja_do"],
                    "typ_tekstu": w["typ_tekstu"]})
        if len(out) >= ile:
            break
    return out


# ── KOMENTARZE DO PRZEPISU (06.09.2026) ────────────────────────────────────
# 3 378 pozycji z autorem w 100%, dotąd bez trasy i bez szablonu. Klucz ten sam,
# co w rejestrze aktów (`kodeks` = `akty.skrot`), więc odczyt punktowy po
# `idx_kom_przepis`.
_SQL_KOMENTARZE_DO_PRZEPISU = (
    "SELECT id, autor, publikacja, rok_wydania, tytul_artykulu, stan_prawny, "
    "       liczba_znakow "
    "FROM komentarze WHERE kodeks = ? AND numer_artykulu = ? "
    "ORDER BY CASE WHEN rok_wydania IS NULL OR rok_wydania = '' THEN 1 ELSE 0 END, "
    "         rok_wydania DESC, autor "
    "LIMIT ?")


def _komentarze_do_przepisu(c, akt_skrot: str, numer: str,
                            ile: int = 12) -> list[dict]:
    """Opracowania komentarzowe do jednostki. Pusta lista, gdy ich nie ma —
    sekcja wtedy się nie rysuje, zamiast pokazywać nagłówek nad niczym."""
    if not akt_skrot or not numer:
        return []
    try:
        return [dict(r) for r in c.execute(
            _SQL_KOMENTARZE_DO_PRZEPISU, (akt_skrot, numer, ile))]
    except sqlite3.Error:
        return []


def _orzeczenia_po_tekscie(c, numer: str, nazwa_aktu: str | None,
                           ile: int) -> list[dict]:
    """Zapas: orzeczenia, w których tekście pada wprost „art. <numer>" wraz
    z nazwą aktu. Zapytanie po FTS (listy postingowe, pomiar 05.09: 0,35 s)."""
    cyfry = re.sub(r"[^0-9a-zA-Z]+", " ", str(numer or "")).strip()
    slowa = re.sub(r"[^0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+", " ",
                   (nazwa_aktu or "")).strip().lower()
    if not cyfry or len(slowa.split()) < 2:
        return []
    fraza = f'"art {cyfry}" AND "{slowa}"'
    try:
        idy = [r[0] for r in c.execute(
            "SELECT rowid FROM fts_orzeczenia WHERE fts_orzeczenia MATCH ? LIMIT ?",
            (fraza, ile)).fetchall()]
        if not idy:
            return []
        znaki = ",".join("?" * len(idy))
        return [dict(r) for r in c.execute(
            "SELECT id, sygnatura, sad, sad_typ, data_wyroku, tytul FROM orzeczenia "
            f"WHERE id IN ({znaki}) ORDER BY data_wyroku DESC", idy)]
    except sqlite3.Error:
        return []


def _praktyka_z_tabeli(c, akt_skrot: str, numer: str, ile: int) -> list[dict]:
    """Gotowa lista „dzisiejszej praktyki" z `linia_praktyka` — odczyt po kluczu
    głównym. Zastępuje sortowanie całej relacji przy każdym wejściu: dla
    art. 233 Kodeksu postępowania cywilnego było to 153 250 par i 5,8 s mediany
    na stronę. Pusta lista, gdy przepisu nie ma w policzonym zbiorze."""
    if not akt_skrot or not numer:
        return []
    try:
        return [dict(r) for r in c.execute(
            "SELECT o.id, o.sygnatura, o.sad, o.sad_typ, o.data_wyroku, o.tytul "
            "FROM aut.linia_praktyka p JOIN orzeczenia o ON o.id = p.orzeczenie_id "
            "WHERE p.akt_skrot=? AND p.numer=? ORDER BY p.poz LIMIT ?",
            (akt_skrot, numer, ile))]
    except sqlite3.Error:
        return []


def _orzeczenia_do_przepisu(c, akt_skrot: str, numer: str, nr_druk: str,
                            nazwa_aktu: str | None, ile: int = 8) -> list[dict]:
    """Orzeczenia stosujące przepis: gotowa lista praktyki, w drugiej kolejności
    relacja liczona na miejscu, w zapasie wyszukanie po treści. Źródło trafia na
    kartę w polu `_zrodlo`."""
    wyniki = _praktyka_z_tabeli(c, akt_skrot, numer, ile)
    zrodlo = "praktyka"
    if not wyniki:
        wyniki = _orzeczenia_z_relacji(c, akt_skrot, numer, ile)
        zrodlo = "relacja"
    if not wyniki:
        wyniki = _orzeczenia_po_tekscie(c, nr_druk, nazwa_aktu, ile)
        zrodlo = "tekst"
    for w in wyniki:
        w["_zrodlo"] = zrodlo
    return wyniki


# ── LINIA ORZECZNICZA — POZYCJA ZAKUPIONA (06.09.2026) ─────────────────────
# `linie` (1 115 opracowań) i `linia_orzeczenia` (9 723 powiązania) nie miały
# ani trasy, ani szablonu — karta wyszukiwania pokazywała treść i nie prowadziła
# donikąd. Powiązanie idzie po TEKSTOWEJ sygnaturze (kolumna `lex_nr` trafia
# w 29 wierszach na 9 723 i jest bezużyteczna): dopasowuje się 6 995 z 9 723,
# czyli 71,9%. Reszta jest wypisana wprost jako nieodnaleziona — zgadywanie po
# samej sygnaturze prowadziłoby do cudzych spraw, bo ta sama sygnatura wraca
# w dziesiątkach sądów.
@app.get("/linia/{linia_id}", response_class=HTMLResponse)
def szczegoly_linii(request: Request, linia_id: int):
    c = db_ro()
    linia = c.execute("SELECT * FROM linie WHERE id=?", (linia_id,)).fetchone()
    if not linia:
        raise HTTPException(404, "Linia orzecznicza nie znaleziona")
    dane = dict(linia)
    dane["tresc"] = _oczysc_tresc(dane.get("tresc") or "")
    odnalezione, nieodnalezione = [], []
    try:
        powiazania = c.execute(
            "SELECT sygnatura FROM linia_orzeczenia WHERE linia_id=?",
            (linia_id,)).fetchall()
    except sqlite3.Error:
        powiazania = []
    for w in powiazania:
        sygn = (w["sygnatura"] or "").strip()
        if not sygn:
            continue
        o = c.execute(
            "SELECT id, sygnatura, sad, sad_typ, data_wyroku FROM orzeczenia "
            "WHERE sygnatura=? ORDER BY data_wyroku DESC LIMIT 1", (sygn,)).fetchone()
        (odnalezione if o else nieodnalezione).append(dict(o) if o else sygn)
    dane["orzeczenia"] = odnalezione
    dane["orzeczenia_nieodnalezione"] = nieodnalezione
    return templates.TemplateResponse(request, "linia_szczegoly.html", {
        "linia": dane, "aktywna": "szukaj"})


def _klauzul_dla_frazy(q: str) -> int:
    """Ile wpisów rejestru klauzul niedozwolonych zawiera tę frazę. Zero, gdy
    fraza jest za krótka albo rejestru nie da się odczytać — strona wtedy nic
    o rejestrze nie mówi. Rejestr ma 7 463 wiersze, więc odczyt jest tani."""
    fraza = (q or "").strip()
    if len(fraza) < 4:
        return 0
    try:
        return db_ro().execute(
            "SELECT COUNT(*) FROM klauzule_niedozwolone WHERE tresc LIKE ?",
            (f"%{fraza}%",)).fetchone()[0]
    except sqlite3.Error:
        return 0


# ── REJESTR KLAUZUL NIEDOZWOLONYCH (06.09.2026) ────────────────────────────
# 7 463 wpisy i 2 318 powiązań z wyrokami — cały rejestr był niedostępny
# z ekranu, choć sięga się po niego przy każdej umowie konsumenckiej.
_KLAUZULE_NA_STRONE = 40


@app.get("/klauzule", response_class=HTMLResponse)
def strona_klauzul(request: Request, q: str = Query(""), branza: str = Query(""),
                   strona: int = Query(1, ge=1)):
    """Rejestr klauzul niedozwolonych: wyszukiwanie po treści i po branży."""
    c = db_ro()
    warunki, parametry = [], []
    fraza = (q or "").strip()
    if fraza:
        warunki.append("tresc LIKE ?")
        parametry.append(f"%{fraza}%")
    if branza:
        warunki.append("branza = ?")
        parametry.append(branza)
    where = ("WHERE " + " AND ".join(warunki)) if warunki else ""
    total = c.execute(
        f"SELECT COUNT(*) FROM klauzule_niedozwolone {where}", parametry).fetchone()[0]
    offset = (strona - 1) * _KLAUZULE_NA_STRONE
    wiersze = c.execute(
        "SELECT id, numer, tresc, branza, sygn_sokik, data_wyroku, sad, "
        "       status_rejestr "
        f"FROM klauzule_niedozwolone {where} ORDER BY id LIMIT ? OFFSET ?",
        parametry + [_KLAUZULE_NA_STRONE, offset]).fetchall()
    branze = [r[0] for r in c.execute(
        "SELECT branza FROM klauzule_niedozwolone WHERE branza IS NOT NULL "
        "AND branza <> '' GROUP BY branza ORDER BY COUNT(*) DESC")]
    max_stron = math.ceil(total / _KLAUZULE_NA_STRONE) if total else 1
    return templates.TemplateResponse(request, "klauzule.html", {
        "klauzule": [dict(r) for r in wiersze], "total": total, "q": fraza,
        "branza": branza, "branze": branze, "strona": strona,
        "max_stron": max_stron, "strony": okno_stron(strona, max_stron),
        "aktywna": "klauzule"})


@app.get("/klauzula/{klauzula_id}", response_class=HTMLResponse)
def szczegoly_klauzuli(request: Request, klauzula_id: int):
    c = db_ro()
    k = c.execute("SELECT * FROM klauzule_niedozwolone WHERE id=?",
                  (klauzula_id,)).fetchone()
    if not k:
        raise HTTPException(404, "Klauzula nie znaleziona")
    dane = dict(k)
    # Wyroki, które tę klauzulę wpisały do rejestru. Brak powiązania jest stanem
    # normalnym: powiązań jest 2 318 przy 7 463 wpisach.
    try:
        dane["orzeczenia"] = [dict(r) for r in c.execute(
            "SELECT o.id, o.sygnatura, o.sad, o.data_wyroku "
            "FROM klauzula_orzeczenia ko JOIN orzeczenia o ON o.id = ko.orzeczenie_id "
            "WHERE ko.klauzula_id=? ORDER BY o.data_wyroku DESC", (klauzula_id,))]
    except sqlite3.Error:
        dane["orzeczenia"] = []
    return templates.TemplateResponse(request, "klauzula_szczegoly.html", {
        "klauzula": dane, "aktywna": "klauzule"})


@app.get("/komentarz/{kom_id}", response_class=HTMLResponse)
def szczegoly_komentarza(request: Request, kom_id: int):
    """Pełne opracowanie komentarzowe. Treść idzie w całości — bez ucinania
    i bez wielokropka (decyzja Operatora 05.09.2026)."""
    c = db_ro()
    kom = c.execute("SELECT * FROM komentarze WHERE id=?", (kom_id,)).fetchone()
    if not kom:
        raise HTTPException(404, "Komentarz nie znaleziony")
    dane = dict(kom)
    dane["tresc"] = _oczysc_tresc(dane.get("tresc") or "")
    # Przepis, którego opracowanie dotyczy — żeby karta nie była ślepym zaułkiem.
    dane["przepis"] = None
    if dane.get("kodeks") and dane.get("numer_artykulu"):
        r = c.execute(
            "SELECT id, numer, numer_kanon, oznaczenie, tytul FROM artykuly "
            "WHERE akt_skrot=? AND numer=? LIMIT 1",
            (dane["kodeks"], dane["numer_artykulu"])).fetchone()
        if r:
            d = dict(r)
            d["numer_druk"] = numer_druk(d.get("numer_kanon") or d.get("numer"))
            d["nazwa_aktu"] = lex_nazwy.nazwa_aktu(c, dane["kodeks"])
            dane["przepis"] = d
    return templates.TemplateResponse(request, "komentarz_szczegoly.html", {
        "kom": dane, "aktywna": "szukaj"})


# ── /orzecznictwo (3.3) ──────────────────────────────────────────────────────
# Baza ma indeksy: ix_orz_data(data_wyroku), idx_orz_filtr(sad_typ, dziedzina,
# data_wyroku), idx_orz_sygn_norm(sygnatura_norm) oraz FTS5 fts_orzeczenia
# (sygnatura, tytul, teza, tekst). Bez nowego indeksu (tabela 66 GB — poza
# zakresem) porządek po dacie w obrębie sądu bierze się z idx_orz_filtr
# PARTYCJAMI po dziedzinie: dla każdej wartości `dziedzina` (11 wartości,
# lista w buforze 1 h) osobny SEARCH (sad_typ=?, dziedzina=?) po indeksie
# w porządku data_wyroku DESC z LIMIT offset+strona, złączony UNION ALL i
# posortowany (≤ 11 × (offset+30) wierszy). Pomiar 05.09 (bench_partycje.log):
# NSA strona 1000: 27 ms (skan ix_orz_data z `+sad_typ`: 21,9 s; idx_orz_filtr
# z TEMP B-TREE: 11–13 s). Filtr roku wchodzi w ten sam indeks (3. kolumna).
SUFIT_KANDYDATOW_FTS = 2000       # ile trafień FTS bierze udział w porządkowaniu po dacie
SUFIT_STRON_FILTRU = 1000         # stron listy z filtrem sądu (offset ≤ 29 970 → ≤ ~0,1 s)
# E5 (05.09.2026): było `substr(teza,1,200) teza` — lista orzecznictwa
# drukowała tezę uciętą na 200 znaku, bez żadnego znaku, że to urywek
# (`orzecznictwo.html:60` renderuje `orz.teza` wprost). Zakaz ucinania z 12:15
# UTC nie zna wyjątku dla list. Teza idzie w całości, a `teza_znakow` pozwala
# szablonowi zwinąć długą tezę stylami (zwijanie jest widokiem, nie ucięciem).
_KOLUMNY_LISTY = ("id, sygnatura, sad, sad_typ, rodzaj, data_wyroku, tytul, "
                  "teza, length(teza) teza_znakow, tekst_znakow, danaco_id")


def _fraza_fts(q: str) -> str | None:
    """Fraza dla fts_orzeczenia z pola tekstowego: tylko tokeny słowne, w
    cudzysłowach (bez operatorów FTS), jako fraza w kolumnach sygnatura/tytul."""
    tokeny = re.findall(r"\w+", q, re.UNICODE)
    if not tokeny:
        return None
    fraza = " ".join(t.replace('"', "") for t in tokeny)[:200]
    return f'sygnatura:"{fraza}" OR tytul:"{fraza}"'


def _mapa_sadow_z_bazy() -> dict:
    """Skan indeksu pokrywającego idx_orz_filtr (2–3 s). Wołany z wątku
    pobocznego albo raz w życiu instalacji, gdy nie ma jeszcze pliku bufora."""
    wiersze = db_ro().execute(
        "SELECT sad_typ, dziedzina, COUNT(*) c FROM orzeczenia "
        "GROUP BY sad_typ, dziedzina").fetchall()
    liczby: dict[str, int] = {}
    dziedziny: dict[str, list] = {}
    for w in wiersze:
        st = w["sad_typ"]
        liczby[st] = liczby.get(st, 0) + w["c"]
        dziedziny.setdefault(st, []).append(w["dziedzina"])
    typy = [{"sad_typ": st, "c": n} for st, n in liczby.items() if st]
    typy.sort(key=lambda t: -t["c"])
    return {"typy": typy, "dziedziny": dziedziny,
            "policzono": datetime.now().isoformat(timespec="seconds")}


def _mapa_sadow_z_pliku(dopusc_stare: bool = False) -> dict | None:
    try:
        dane = json.loads(PLIK_MAPY_SADOW.read_text("utf-8"))
        if not (dane.get("typy") and dane.get("dziedziny")):
            return None
        policzono = datetime.fromisoformat(dane["policzono"]).timestamp()
        if dopusc_stare or time.time() - policzono < TTL_BUFORA_S:
            return dane
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


_mapa_odswiezanie = threading.Lock()


def _odswiez_mape_sadow_w_tle() -> None:
    """Przelicza mapę sądów i zapisuje plik bufora. Jeden bieg naraz."""
    if not _mapa_odswiezanie.acquire(blocking=False):
        return
    try:
        dane = _mapa_sadow_z_bazy()
        try:
            KATALOG_BUFORA.mkdir(parents=True, exist_ok=True)
            tmp = PLIK_MAPY_SADOW.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(dane, ensure_ascii=False), "utf-8")
            tmp.replace(PLIK_MAPY_SADOW)                 # podmiana atomowa
        except OSError as e:
            print(f"[lex-web] nie zapisano bufora mapy sądów: {e}", file=sys.stderr, flush=True)
        _BUFOR["mapa_sadow"] = (time.time(), dane)
    except Exception as blad:               # odświeżanie nie może ubić usługi
        print(f"[lex-web] odświeżanie mapy sądów nieudane: {blad}", file=sys.stderr, flush=True)
    finally:
        _mapa_odswiezanie.release()


def _petla_mapy_sadow() -> None:
    while True:
        try:
            if _mapa_sadow_z_pliku() is None:
                _odswiez_mape_sadow_w_tle()
        except Exception:
            pass
        time.sleep(max(TTL_BUFORA_S * 0.8, 60))


threading.Thread(target=_petla_mapy_sadow, name="petla-mapy-sadow", daemon=True).start()


def _mapa_sadow() -> dict:
    """Liczności typów sądów (filtr na stronie) i lista dziedzin każdego typu
    (partycje zapytania z filtrem sądu) — z pliku bufora, przeliczane w tle,
    więc odwiedzający /orzecznictwo nigdy nie płaci za skan indeksu."""
    def _policz():
        dane = _mapa_sadow_z_pliku()
        if dane is not None:
            return dane
        stare = _mapa_sadow_z_pliku(dopusc_stare=True)
        if stare is not None:              # podaj po terminie, przelicz w tle
            threading.Thread(target=_odswiez_mape_sadow_w_tle, name="mapa-sadow",
                             daemon=True).start()
            return stare
        return _mapa_sadow_z_bazy()        # pierwszy raz w życiu instalacji
    return _z_bufora("mapa_sadow", TTL_BUFORA_S, _policz)


def _typy_sadow() -> list[dict]:
    return _mapa_sadow()["typy"]


def _partycje_sadu(sad_typ: str, rok: str, wybor: str, limit_partycji: int | None):
    """Fragment UNION ALL po dziedzinach dla filtru sądu (+ roku): każda
    partycja to SEARCH idx_orz_filtr (sad_typ=?, dziedzina=?[, data_wyroku])
    bez TEMP B-TREE. Zwraca (sql, params); brak dziedzin (nieznany sąd) → None."""
    dziedziny = _mapa_sadow()["dziedziny"].get(sad_typ)
    if not dziedziny:
        return None
    czesci, params = [], []
    for dz in dziedziny:
        war = "sad_typ=? AND " + ("dziedzina IS NULL" if dz is None else "dziedzina=?")
        p = [sad_typ] if dz is None else [sad_typ, dz]
        if rok:
            war += " AND data_wyroku >= ? AND data_wyroku < ?"
            p += [rok, str(int(rok) + 1)]
        if limit_partycji is None:
            czesci.append(f"SELECT {wybor} FROM orzeczenia WHERE {war}")
        else:
            czesci.append(f"SELECT {wybor} FROM (SELECT {wybor} FROM orzeczenia WHERE {war} "
                          f"ORDER BY data_wyroku DESC, id DESC LIMIT {int(limit_partycji)})")
        params += p
    return " UNION ALL ".join(czesci), params


@app.get("/orzecznictwo", response_class=HTMLResponse)
def lista_orzeczen(
    request: Request,
    strona: int = Query(1, ge=1),
    sad_typ: str = Query(""),
    rok: str = Query(""),
    q: str = Query(""),
):
    c = db_ro()
    per_page = 30
    total_ograniczony = False
    fraza = _fraza_fts(q) if q.strip() else None
    rok = rok.strip() if re.fullmatch(r"\d{4}", rok.strip()) else ""
    sad_typ = sad_typ.strip()[:20]
    if sad_typ and not fraza and strona > SUFIT_STRON_FILTRU:
        strona = SUFIT_STRON_FILTRU
    offset = (strona - 1) * per_page
    porzadek = "ORDER BY data_wyroku DESC, id DESC"

    if sad_typ and not fraza:
        # Filtr sądu (z rokiem lub bez): partycje po dziedzinie na idx_orz_filtr.
        part = _partycje_sadu(sad_typ, rok, "id, data_wyroku", offset + per_page)
        if part is None:
            total, rows = 0, []
        else:
            if rok:
                zl = _partycje_sadu(sad_typ, rok, "COUNT(*) c", None)
                total = c.execute(f"SELECT SUM(c) FROM ({zl[0]})", zl[1]).fetchone()[0] or 0
            else:
                total = next((t["c"] for t in _typy_sadow() if t["sad_typ"] == sad_typ), 0)
            rows = c.execute(
                f"SELECT {_KOLUMNY_LISTY} FROM orzeczenia WHERE id IN "
                f"(SELECT id FROM ({part[0]}) {porzadek} LIMIT ? OFFSET ?) {porzadek}",
                part[1] + [per_page, offset]).fetchall()
    else:
        warunki, params = [], []
        if fraza:
            # Kandydaci z FTS (bez ORDER BY — same listy postingowe, ms), potem
            # porządek po dacie tylko wśród ≤ SUFIT_KANDYDATOW_FTS identyfikatorów.
            warunki.append("id IN (SELECT rowid FROM fts_orzeczenia "
                           "WHERE fts_orzeczenia MATCH ? LIMIT ?)")
            params.extend([fraza, SUFIT_KANDYDATOW_FTS])
            if sad_typ:
                warunki.append("sad_typ=?")
                params.append(sad_typ)
        if rok:
            warunki.append("data_wyroku >= ? AND data_wyroku < ?")   # zakres po ix_orz_data
            params.extend([rok, str(int(rok) + 1)])
        where = ("WHERE " + " AND ".join(warunki)) if warunki else ""
        if not warunki:
            total = stan_bazy().get("orzeczenia")      # bufor 5 min, bez COUNT po 3,2 mln
        else:
            total = None
        if total is None:
            total = c.execute(f"SELECT COUNT(*) FROM orzeczenia {where}", params).fetchone()[0]
        if fraza and total >= SUFIT_KANDYDATOW_FTS:
            total_ograniczony = True
        rows = c.execute(
            f"SELECT {_KOLUMNY_LISTY} FROM orzeczenia {where} {porzadek} LIMIT ? OFFSET ?",
            params + [per_page, offset]).fetchall()

    max_stron = math.ceil(total / per_page) if total else 1
    if sad_typ and not fraza:
        max_stron = min(max_stron, SUFIT_STRON_FILTRU)

    # Lista orzecznictwa dostaje autotezę na tych samych zasadach, co karta
    # wyszukiwania: gdy tezy sądu nie ma, pozycja pokazuje tezę opracowaną
    # maszynowo, podpisaną jako opracowanie własne. Odczyt punktowy po kluczu,
    # tylko dla wierszy tej strony.
    pozycje = [dict(r) for r in rows]
    for poz in pozycje:
        if not (poz.get("teza") or "").strip():
            poz["autoteza"] = _autoteza(c, poz["id"])
        a = _autorytet(c, poz["id"])
        if a and a.get("powolan"):
            poz["powolan"] = a["powolan"]

    return templates.TemplateResponse(request, "orzecznictwo.html", { "orzeczenia": pozycje,
        "total": total, "strona": strona, "per_page": per_page,
        "sad_typ": sad_typ, "rok": rok, "q": q,
        "typy_sadow": _typy_sadow(),
        "max_stron": max_stron,
        "strony": okno_stron(strona, max_stron),
        "total_ograniczony": total_ograniczony,
        "aktywna": "orzecznictwo",
    })


# ── KONTRAKT DANYCH KARTY ORZECZENIA (E5 dla E6, 05.09.2026) ────────────────
# Szablon dostawał surowy wiersz tabeli i sam zgadywał, co pokazać — stąd wiersz
# „Sąd: Sąd powszechny" obok „Rodzaj sądu: Sąd powszechny" (wada B3). Pola
# poniżej liczy warstwa danych, szablon je tylko drukuje.
# GRANICA PRAWDY: kolumny `wydzial` w tabeli `orzeczenia` NIE MA. Wydział bywa
# częścią napisu `sad` („Sąd Okręgowy w Warszawie V Wydział Cywilny") i tylko
# wtedy jest odczytywany. Dla większości zbioru `sad` to sama nazwa albo nawet
# „Sąd powszechny" — wtedy `wydzial` jest None i karta ma NIE pokazywać wiersza.
# Wywodzenie wydziału z sygnatury („I ACa") byłoby zmyśleniem nazwy (reguła 2).
_WYDZIAL_W_NAZWIE = re.compile(
    r"\s*((?:[IVXLC]+\s+)?Wydział\b.*)$", re.IGNORECASE)

_RODZAJE_ORZECZEN = {
    "wyrok": "Wyrok", "postanowienie": "Postanowienie", "uchwała": "Uchwała",
    "uchwala": "Uchwała", "zarządzenie": "Zarządzenie", "nakaz": "Nakaz",
    "postanowienie sn": "Postanowienie", "wyrok sn": "Wyrok",
    "uchwała sn": "Uchwała", "interpretacja indywidualna": "Interpretacja indywidualna",
}


def _rozbior_sadu(sad: str | None) -> tuple[str, str | None]:
    """(nazwa sądu, wydział albo None). Rozdziela WYŁĄCZNIE wtedy, gdy słowo
    „Wydział" stoi w napisie z bazy — niczego nie dopisuje."""
    tekst = (sad or "").strip()
    m = _WYDZIAL_W_NAZWIE.search(tekst)
    if not m:
        return tekst, None
    return tekst[:m.start()].strip(" ,"), m.group(1).strip()


def _kontrakt_orzeczenia(d: dict) -> dict:
    """Pola prezentacyjne karty orzeczenia (kontrakt E5→E6)."""
    nazwa_sadu, wydzial = _rozbior_sadu(d.get("sad"))
    d["sad_nazwa"] = nazwa_sadu
    d["wydzial"] = wydzial
    surowy = (d.get("rodzaj") or "").strip()
    d["rodzaj_etykieta"] = _RODZAJE_ORZECZEN.get(surowy.lower(), surowy)
    # B3: „Rodzaj sądu" ma sens tylko wtedy, gdy mówi coś ponad wiersz „Sąd".
    d["sad_typ_rozny"] = bool(nazwa_sadu) and _norm_txt(nazwa_sadu) != _norm_txt(
        {"powszechny": "Sąd powszechny"}.get(d.get("sad_typ"), d.get("sad_typ") or ""))
    # Niepełność treści nazwana wprost (reguła 4): karta ma powiedzieć, czego
    # w bazie nie ma, zamiast pokazywać puste miejsce.
    d["teza_znakow"] = len(d.get("teza") or "")
    d["tekst_znakow_faktyczne"] = len(d.get("tekst") or "")
    d["brak_tezy"] = not (d.get("teza") or "").strip()
    d["brak_tekstu"] = not (d.get("tekst") or "").strip()
    return d


# ── Generator dokumentu orzeczenia (widok drugiego poziomu) ─────────────────
# Zlecenie Operatora: klik w wynik ma dać PEŁNE ORZECZENIE NA SZABLONIE MARKI,
# a nie surowy tekst. Zrzut z 05.09.2026 19:33 pokazywał kartę otwierającą się
# od „o zapłatę / orzeka: / 1. zasądza od pozwanego W. P. …" — czyli od
# rozstrzygnięcia procesowego, ścianą tekstu, bez tezy i bez podziału.
#
# Rozbiór jest DETERMINISTYCZNY i idzie po własnych znacznikach dokumentu
# sądowego: nic nie streszcza, nic nie dopisuje, nic nie ucina. Każdy znak
# tekstu źródłowego trafia do dokładnie jednej części — suma długości części
# równa się długości wejścia (pilnuje tego `_SUMA_ZGODNA`).
_ZNACZNIK_SENTENCJI = re.compile(
    r"^\s*(orzeka|postanawia|wyrokuje|uchwala|zarządza)\s*:?\s*$",
    re.IGNORECASE | re.MULTILINE)
_ZNACZNIK_UZASADNIENIA = re.compile(
    r"^\s*(UZASADNIENIE|Uzasadnienie)\s*$", re.MULTILINE)


# ── PUBLIKACJA W ZBIORZE URZĘDOWYM (06.09.2026) ────────────────────────────
# `orzeczenia_publikacje` (4 898 wierszy, 4 797 dopiętych, 1 363 z tezą
# urzędową) — dotąd nieczytane przez witrynę. Porządek pierwszeństwa tezy:
# teza sądu → teza ze zbioru urzędowego → autoteza Danaco.
def _publikacje(c, orz_id: int) -> list[dict]:
    try:
        return [dict(r) for r in c.execute(
            "SELECT zbior, rocznik, zeszyt, pozycja, izba, forma, teza_zbioru "
            "FROM orzeczenia_publikacje WHERE orzeczenie_id=? "
            "ORDER BY COALESCE(rocznik,0) DESC", (orz_id,))]
    except sqlite3.Error:
        return []


def _teza_zbioru(c, orz_id: int) -> str:
    """Teza z urzędowego zbioru orzecznictwa. Pusty ciąg, gdy jej nie ma."""
    try:
        w = c.execute(
            "SELECT teza_zbioru FROM orzeczenia_publikacje "
            "WHERE orzeczenie_id=? AND teza_zbioru IS NOT NULL "
            "  AND LENGTH(TRIM(teza_zbioru)) > 20 LIMIT 1", (orz_id,)).fetchone()
    except sqlite3.Error:
        return ""
    return _oczysc_tresc(w[0]) if w and w[0] else ""


# ── PRZEPISY STOSOWANE W ORZECZENIU (06.09.2026) ───────────────────────────
# Odwrotna strona relacji `orzeczenie_przepisy`: z przepisu do orzeczeń już
# prowadzi strona artykułu, z orzeczenia do przepisów nie prowadziło nic.
# Odczyt po `idx_op_orz(orzeczenie_id)`; pokazujemy tylko te powołania, które
# mają odpowiednik w rejestrze przepisów — reszta jest policzona i wypisana
# liczbą, nie zmyślonym odnośnikiem.
def _przepisy_orzeczenia(c, orz_id: int, ile: int = 20) -> dict:
    try:
        wiersze = c.execute(
            "SELECT p.akt_skrot, p.numer, p.paragraf, a.id AS art_id, "
            "       a.numer_kanon, k.nazwa AS nazwa_aktu "
            "FROM orzeczenie_przepisy p "
            "LEFT JOIN artykuly a ON a.akt_skrot = p.akt_skrot AND a.numer = p.numer "
            "LEFT JOIN akty k ON k.skrot = p.akt_skrot "
            "WHERE p.orzeczenie_id = ?", (orz_id,)).fetchall()
    except sqlite3.Error:
        return {}
    znane, nieznane, widziane = [], 0, set()
    for w in wiersze:
        klucz = (w["akt_skrot"], w["numer"])
        if not w["akt_skrot"] or not w["numer"] or klucz in widziane:
            continue
        widziane.add(klucz)
        if w["art_id"] is None:
            nieznane += 1
            continue
        znane.append({"id": w["art_id"], "akt": w["nazwa_aktu"] or w["akt_skrot"],
                      "numer_druk": numer_druk(w["numer_kanon"] or w["numer"])})
    znane.sort(key=lambda x: (x["akt"], x["numer_druk"]))
    return {"przepisy": znane[:ile], "wszystkich": len(znane),
            "nieodnalezione": nieznane}


# ── ORZECZENIA POWOŁYWANE RAZEM (06.09.2026) ───────────────────────────────
# Dwa orzeczenia powołane w tym samym uzasadnieniu należą zwykle do jednego
# zagadnienia. Liczy to `wspolcytowanie.py` z grafu powołań; sekcja daje wyjście
# z jednego trafienia w całe zagadnienie, czego baza dotąd nie miała.
def _wspolne(c, orz_id: int, ile: int = 8) -> list[dict]:
    try:
        return [dict(r) for r in c.execute(
            "SELECT o.id, o.sygnatura, o.sad, o.sad_typ, o.data_wyroku, w.razem "
            "FROM aut.orzeczenia_wspolne w JOIN orzeczenia o ON o.id = w.sasiad_id "
            "WHERE w.id = ? ORDER BY w.razem DESC LIMIT ?", (orz_id, ile))]
    except sqlite3.Error:
        return []


# ── AUTORYTET ORZECZENIA (06.09.2026) ──────────────────────────────────────
# Liczby z grafu powołań (`orzeczenia_autorytet`, budowane przez
# `autorytet_orzeczen.py`). Tabela może jeszcze nie istnieć — wtedy sekcja
# po prostu się nie rysuje, zamiast wywracać stronę.
def _autorytet(c, orz_id: int) -> dict | None:
    """Ile razy orzeczenie jest powoływane, jak mocno i kiedy ostatnio.
    `None`, gdy orzeczenia nikt nie powołał albo gdy tabeli jeszcze nie ma —
    brak powołań to stan normalny: cytowanych jest 482 028 z 3 169 293."""
    try:
        w = c.execute(
            "SELECT powolan, sila, powolan_wysokich, pierwsze_powolanie, "
            "       ostatnie_powolanie FROM aut.orzeczenia_autorytet WHERE id=?",
            (orz_id,)).fetchone()
    except sqlite3.Error:
        return None
    return dict(w) if w else None


# ── KIERUNEK ORZECZNICZY (06.09.2026) ──────────────────────────────────────
# `orzeczenia_autorytet` mówi ILE razy orzeczenie powołano, ale nie KIEDY.
# `kierunek_orzeczniczy.py` liczy rozkład powołań po latach z dat orzeczeń
# cytujących. Sekcja podaje wyłącznie liczby i daty — stosunek okien zostaje
# stosunkiem, nie zamienia się w wyrok „linia wygasa". Ocena należy do prawnika.
# Tabela może jeszcze nie istnieć — wtedy sekcja się nie rysuje.
def _kierunek(c, orz_id: int) -> dict | None:
    """Rozkład powołań w czasie. `None`, gdy orzeczenia nie liczono —
    liczony jest tylko próg od 50 powołań (15 728 orzeczeń z 482 028)."""
    try:
        w = c.execute(
            "SELECT powolan, rok_pierwszego, rok_ostatniego, rok_odniesienia, "
            "       okno_pozne_od, okno_pozne_do, okno_wczesne_od, okno_wczesne_do, "
            "       powolan_pozne, powolan_wczesne, stosunek, lat_z_powolaniem, "
            "       rok_szczytu, powolan_w_szczycie, ostatnie_wysokie "
            "FROM aut.kierunek_orzeczniczy WHERE id=?", (orz_id,)).fetchone()
        if not w:
            return None
        dane = dict(w)
        dane["lata"] = [dict(r) for r in c.execute(
            "SELECT rok, powolan, wysokich FROM aut.kierunek_lata "
            "WHERE id=? ORDER BY rok", (orz_id,))]
    except sqlite3.Error:
        return None
    return dane


def _rozbierz_orzeczenie(tekst: str) -> dict:
    """Dzieli tekst orzeczenia na trzy części po jego własnych znacznikach:
    komparycja (kto, kiedy, w jakiej sprawie), sentencja (rozstrzygnięcie),
    uzasadnienie. Brak znacznika = część pusta, reszta zostaje w całości."""
    t = tekst or ""
    if not t.strip():
        return {"komparycja": "", "sentencja": "", "uzasadnienie": "",
                "rozebrane": False}
    poz_u = _ZNACZNIK_UZASADNIENIA.search(t)
    granica_u = poz_u.start() if poz_u else len(t)
    glowa = t[:granica_u]
    uzasadnienie = t[granica_u:]
    poz_s = _ZNACZNIK_SENTENCJI.search(glowa)
    if poz_s:
        komparycja = glowa[:poz_s.start()]
        sentencja = glowa[poz_s.start():]
    else:
        komparycja, sentencja = "", glowa
    czesci = {"komparycja": komparycja, "sentencja": sentencja,
              "uzasadnienie": uzasadnienie}
    czesci["rozebrane"] = bool(poz_u or poz_s)
    # Dowód kompletności: żaden znak nie zginął po drodze.
    czesci["_suma_zgodna"] = (len(komparycja) + len(sentencja)
                              + len(uzasadnienie)) == len(t)
    return czesci


@app.get("/orzeczenie/{orz_id}", response_class=HTMLResponse)
def szczegoly_orzeczenia(request: Request, orz_id: int, q: str = Query("")):
    c = db_ro()
    orz = c.execute("SELECT * FROM orzeczenia WHERE id=?", (orz_id,)).fetchone()
    if not orz:
        raise HTTPException(404, "Orzeczenie nie znalezione")
    dane = _kontrakt_orzeczenia(dict(orz))
    # Teza opracowana maszynowo, gdy tezy sądu brak — ten sam odczyt, co na
    # karcie wyniku, żeby drugi poziom nie był uboższy od pierwszego.
    if not (dane.get("teza") or "").strip():
        dane["teza_zbioru"] = _teza_zbioru(c, orz_id)
        if not dane["teza_zbioru"]:
            dane["autoteza"] = _autoteza(c, orz_id)
    dane["publikacje"] = _publikacje(c, orz_id)
    dane["wspolne"] = _wspolne(c, orz_id)
    dane["stosuje"] = _przepisy_orzeczenia(c, orz_id)
    dane["autorytet"] = _autorytet(c, orz_id)
    dane["kierunek"] = _kierunek(c, orz_id)
    # „Gdzie to orzeczenie było powoływane" (§ 11.2 / zlecenie D). Trasa sync,
    # więc FastAPI trzyma ją w puli wątków — blokujące wywołanie API jest tu
    # bezpieczne. Fraza `q` (jeśli przyszła z wyników) daje procenty; bez niej
    # API szereguje chronologicznie i mówi o tym polem `uszeregowane`.
    ladunek: dict = {"id": int(orz_id), "limit": 12}
    fraza = (q or "").strip()
    if fraza:
        ladunek["zapytanie"] = fraza[:300]
    powolania = klient._post("/cytowane_przez", ladunek, klient.limit_szukania)
    return templates.TemplateResponse(request, "orzeczenie_szczegoly.html", {
        "orz": dane, "aktywna": "orzecznictwo",
        "powolania": powolania, "q": fraza,
        "dokument": _rozbierz_orzeczenie(dane.get("tekst") or ""),
    })


# ── /statystyki (3.4) ────────────────────────────────────────────────────────
def _statystyki_z_bazy() -> dict:
    """Trzy GROUP BY po 3,2 mln orzeczeń (rodzaj bez indeksu = pełny skan
    tabeli, 106–170 s). Wołane wyłącznie przez bufor."""
    c = db_ro()
    typy = _typy_sadow()
    lata = [dict(l) for l in c.execute(
        "SELECT substr(data_wyroku,1,4) rok, COUNT(*) c FROM orzeczenia "
        "WHERE data_wyroku >= '2000' AND data_wyroku < '2100' "
        "GROUP BY rok ORDER BY rok").fetchall()]
    rodzaje = [dict(r) for r in c.execute(
        "SELECT rodzaj, COUNT(*) c FROM orzeczenia WHERE rodzaj!='' "
        "GROUP BY rodzaj ORDER BY c DESC LIMIT 10").fetchall()]
    return {"typy": typy, "lata": lata, "rodzaje": rodzaje,
            "policzono": datetime.now().isoformat(timespec="seconds"),
            "zrodlo": "lex-web"}


def _statystyki_z_pliku(dopusc_stare: bool = False) -> dict | None:
    """Plik bufora: z lex-web ważny TTL_BUFORA_S, z orkiestratora importu
    (zrodlo: import) — TTL_PLIKU_IMPORTU_S, bo zmienia się raz na bieg.
    `dopusc_stare` zwraca też wynik po terminie — do podania odwiedzającemu,
    zamiast każąc mu czekać 113 s na przeliczenie (poprawka 05.09.2026)."""
    try:
        dane = json.loads(PLIK_STATYSTYK.read_text("utf-8"))
        policzono = datetime.fromisoformat(dane["policzono"]).timestamp()
        ttl = TTL_PLIKU_IMPORTU_S if dane.get("zrodlo") == "import" else TTL_BUFORA_S
        if not (dane.get("typy") and dane.get("lata")):
            return None
        if dopusc_stare or time.time() - policzono < ttl:
            return dane
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def _statystyki_do_pliku(dane: dict) -> None:
    try:
        KATALOG_BUFORA.mkdir(parents=True, exist_ok=True)
        tmp = PLIK_STATYSTYK.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(dane, ensure_ascii=False), "utf-8")
        tmp.replace(PLIK_STATYSTYK)                     # podmiana atomowa
    except OSError as e:
        print(f"[lex-web] nie zapisano bufora statystyk: {e}", file=sys.stderr, flush=True)


# ── odświeżanie statystyk w tle (poprawka 05.09.2026) ────────────────────────
# Było: bufor ważny godzinę, a po jego wygaśnięciu PIERWSZY odwiedzający płacił
# za trzy GROUP BY po 3,2 mln orzeczeń (pomiar 08:20: 112,7 s z zimnego bufora).
# Jest: wątek poboczny przelicza statystyki ZANIM bufor wygaśnie, a odwiedzający
# dostaje wynik po terminie od ręki (z datą „stan na"), nigdy nie czeka.
_stat_odswiezanie = threading.Lock()


def _odswiez_statystyki_w_tle() -> None:
    """Przelicza i zapisuje plik bufora. Jeden bieg naraz (bez kolejkowania)."""
    if not _stat_odswiezanie.acquire(blocking=False):
        return
    try:
        dane = _statystyki_z_bazy()
        _statystyki_do_pliku(dane)
        _BUFOR["statystyki"] = (time.time(), dane)
    except Exception as blad:               # odświeżanie nie może ubić usługi
        print(f"[lex-web] odświeżanie statystyk nieudane: {blad}",
              file=sys.stderr, flush=True)
    finally:
        _stat_odswiezanie.release()


def _petla_statystyk() -> None:
    """Odświeża co 0,8 × TTL, więc bufor nigdy nie zdąży wygasnąć."""
    while True:
        try:
            dane = _statystyki_z_pliku()
            if dane is None:                # brak albo po terminie
                _odswiez_statystyki_w_tle()
        except Exception:
            pass
        time.sleep(max(TTL_BUFORA_S * 0.8, 60))


threading.Thread(target=_petla_statystyk, name="petla-statystyk",
                 daemon=True).start()


def statystyki() -> dict:
    def _policz():
        dane = _statystyki_z_pliku()
        if dane is not None:
            return dane
        stare = _statystyki_z_pliku(dopusc_stare=True)
        if stare is not None:               # podaj po terminie, przelicz w tle
            threading.Thread(target=_odswiez_statystyki_w_tle,
                             name="statystyki", daemon=True).start()
            return stare
        dane = _statystyki_z_bazy()         # pierwszy raz w życiu procesu
        _statystyki_do_pliku(dane)
        return dane
    return _z_bufora("statystyki", TTL_BUFORA_S, _policz)


# C12: „interpretacja" i „inny" nie są typami sądu — interpretację indywidualną
# wydaje Krajowa Informacja Skarbowa. Zestawienie rozdzielone na dwie osie.
TYPY_POZASADOWE = {
    "interpretacja": "Interpretacje podatkowe Krajowej Informacji Skarbowej",
    "inny": "Pozostałe dokumenty (organ nierozpoznany w źródle)",
}
# C13: „wyrok SN" to wyrok — sąd jest osobną osią zestawienia.
_SCALENIA_RODZAJU = {"wyrok sn": "wyrok", "postanowienie sn": "postanowienie",
                     "uchwała sn": "uchwała", "zarządzenie sn": "zarządzenie"}


def _rozdziel_typy(typy: list[dict]) -> tuple[list[dict], list[dict]]:
    sady = [t for t in typy if t["sad_typ"] not in TYPY_POZASADOWE]
    organy = [{"sad_typ": t["sad_typ"], "c": t["c"],
               "nazwa": TYPY_POZASADOWE[t["sad_typ"]]}
              for t in typy if t["sad_typ"] in TYPY_POZASADOWE]
    return sady, sorted(organy, key=lambda t: -t["c"])


def _scal_rodzaje(rodzaje: list[dict]) -> list[dict]:
    razem: dict[str, int] = {}
    for r in rodzaje:
        klucz = _SCALENIA_RODZAJU.get((r["rodzaj"] or "").strip().lower(),
                                      (r["rodzaj"] or "").strip().lower())
        razem[klucz] = razem.get(klucz, 0) + r["c"]
    lista = [{"rodzaj": k[:1].upper() + k[1:], "c": v} for k, v in razem.items()]
    return sorted(lista, key=lambda r: -r["c"])


def _stan_grafu() -> dict:
    """Liczby warstwy wnioskowania: powołania, autorytet, wyliczone linie.
    Pusty słownik, gdy pliku z tabelami pochodnymi nie ma — strona wtedy o nich
    nie mówi, zamiast pokazywać zera."""
    out: dict = {}
    c = db_ro()
    for klucz, sql in (
            ("orzeczen_z_autorytetem", "SELECT COUNT(*) FROM aut.orzeczenia_autorytet"),
            ("powolan", "SELECT SUM(powolan) FROM aut.orzeczenia_autorytet"),
            ("filarow", "SELECT COUNT(*) FROM aut.orzeczenia_autorytet "
                        "WHERE powolan >= 100"),
            ("linii_wyliczonych", "SELECT COUNT(*) FROM aut.linia_wyliczona")):
        try:
            out[klucz] = c.execute(sql).fetchone()[0] or 0
        except sqlite3.Error:
            return {}
    return out


@app.get("/statystyki", response_class=HTMLResponse)
def strona_statystyk(request: Request):
    stan = stan_bazy()
    dane = statystyki()
    stan_na = datetime.fromisoformat(dane["policzono"]).strftime("%d.%m.%Y %H:%M")
    typy_sadow, typy_organow = _rozdziel_typy(dane["typy"])      # C12
    return templates.TemplateResponse(request, "statystyki.html", {
        "stan": stan, "graf": _stan_grafu(),
        "typy": typy_sadow,
        "typy_organow": typy_organow,
        "lata": dane["lata"],
        "rodzaje": _scal_rodzaje(dane["rodzaje"]),
        "stan_na": stan_na,
        "aktywna": "statystyki",
    })


@app.get("/o-bazie", response_class=HTMLResponse)
def o_bazie(request: Request):
    stan = stan_bazy()
    return templates.TemplateResponse(request, "o_bazie.html", { "stan": stan, "aktywna": "o-bazie",
    })


# ── KONTAKT (wada A6, 05.09.2026) ───────────────────────────────────────────
# Było: stopka miała kolumnę „Kontakt" bez odnośnika, a `/kontakt` zwracał 404
# (i to w postaci surowego JSON-a — wada A5). Serwis prawny bez danych
# rejestrowych operatora nie ma prawa się pokazywać.
# Jest: strona z danymi Danaco Holding Group sp. z o.o. przepisanymi z
# danaco-group.pl (stopka i strona /kontakt grupy, odczyt 05.09.2026 12:44 UTC).
# Niczego nie dopisano: grupa nie publikuje telefonu ani adresu e-mail, więc
# strona kieruje do formularza kontaktowego grupy i tego nie udaje.
@app.get("/kontakt", response_class=HTMLResponse)
def strona_kontaktu(request: Request):
    return templates.TemplateResponse(request, "kontakt.html", {"aktywna": "kontakt"})


# ── STRONY BŁĘDU (wada A5, 05.09.2026) ──────────────────────────────────────
# Było: `/nieistniejaca`, `/artykul/999999999`, `/orzeczenie/999999999` oddawały
# 22 bajty `{"detail":"Not Found"}` — biały ekran z angielskim kodem, bez
# nagłówka, stopki i wyszukiwarki.
# Jest: handler renderuje `base.html` po polsku z paskiem wyszukiwania i
# odnośnikami do działów. Kod HTTP zostaje bez zmian (404 to nadal 404) —
# zmienia się WYŁĄCZNIE postać odpowiedzi. Wywołania `/api/...` dostają JSON jak
# dotąd: klient maszynowy nie ma czytać HTML-a.
# E5 (05.09.2026, 13:47 UTC): ikony podawano jako encje HTML (`&#128269;`),
# a szablon drukuje `{{ ikona }}` z domyślnym escapowaniem Jinja — czytelnik
# widział na stronie 404 dosłowny napis `&#128269;` zamiast znaku. Encja w
# zmiennej szablonu jest błędem warstwy; wartością ma być znak, nie jego zapis.
_OPISY_BLEDOW = {
    404: ("Nie znaleziono strony", "Strony pod tym adresem nie ma w serwisie.",
          "\U0001F50E",
          "Adres mógł się zmienić, dokument mógł zostać usunięty z bazy albo "
          "w odnośniku jest literówka. Spróbuj wyszukać to, czego szukasz."),
    500: ("Błąd serwisu", "Coś poszło nie tak po naszej stronie.", "⚠",
          "Zapytanie nie zostało obsłużone. Spróbuj ponownie za chwilę — "
          "przeglądanie aktów i orzeczeń zwykle działa bez zmian."),
    503: ("Serwis chwilowo niedostępny", "Trwają prace nad bazą.", "⏳",
          "Spróbuj ponownie za chwilę."),
}


def _strona_bledu(request: Request, kod: int):
    tytul, opis, ikona, wskazowka = _OPISY_BLEDOW.get(kod, _OPISY_BLEDOW[500])
    return templates.TemplateResponse(request, "blad.html", {
        "kod": kod, "tytul": tytul, "naglowek": tytul, "opis": opis,
        "ikona": ikona, "wskazowka": wskazowka, "aktywna": "",
    }, status_code=kod)


@app.exception_handler(StarletteHTTPException)
async def blad_http(request: Request, exc: StarletteHTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    if exc.status_code in _OPISY_BLEDOW:
        return _strona_bledu(request, exc.status_code)
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)


@app.exception_handler(Exception)
async def blad_wewnetrzny(request: Request, exc: Exception):
    print(f"[lex-web] 500 na {request.url.path}: {exc!r}", file=sys.stderr, flush=True)
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": "Błąd serwisu"}, status_code=500)
    return _strona_bledu(request, 500)


# ═══════════════════════════════════════════════════════════════════
# API JSON (publiczne)
# ═══════════════════════════════════════════════════════════════════

@app.get("/api/szukaj")
async def api_szukaj(
    q: str = Query(..., min_length=2),
    zakres: str = Query("wszystko"),
    limit: int = Query(10, ge=1, le=50),
):
    # A3 (E5, 05.09.2026): strona HTML zamknęła listę zakresów, API nadal
    # przyjmowało dowolny ciąg i cicho oddawało pakiet pełny — czyli `zakres`
    # w odpowiedzi mówił co innego niż jej zawartość. Ta sama zamknięta lista
    # co w /szukaj; wartość spoza niej to 404 (dla /api/ w postaci JSON).
    zakres = zakres or "wszystko"
    if zakres not in _ZAKRESY_DOZWOLONE:
        raise HTTPException(404, "Nieznany zakres wyszukiwania")
    if zakres in ("wszystko", "", None):
        pakiet = await szukaj_pakiet(q, limit_orzeczenia=limit)
        if "blad" in pakiet:
            raise HTTPException(status_code=503, detail=pakiet["blad"])
        # A4 domknięcie (05.09.2026, odbiór 14:49): próg trafności stosowała
        # WYŁĄCZNIE strona HTML. Dla `zzzqqqxxx` strona mówiła „Brak wyników",
        # a ta sama trasa API oddawała 20 trafień i `znaleziono: true` — czyli
        # odpowiedź twierdziła co innego, niż zawierała. To ta sama klasa wady,
        # którą zamknięto dla zakresów; tu domykam ją dla pakietu pełnego.
        # Filtrujemy SEKCJAMI, bo pakiet jest słownikiem list, a nie listą.
        zostalo = 0
        for klucz, wartosc in list(pakiet.items()):
            if isinstance(wartosc, list) and wartosc and isinstance(wartosc[0], dict):
                pakiet[klucz] = _odsiej_nietrafne(q, wartosc)
                zostalo += len(pakiet[klucz])
        if "znaleziono" in pakiet:
            pakiet["znaleziono"] = zostalo > 0
        pakiet["liczba"] = zostalo
        return pakiet
    # ta sama droga co strona HTML — jeden kontrakt zwrotki dla obu (1.2);
    # awaria API → 503 także dla zakresu (3.1), nie „liczba: 0"
    wyniki, blad = await _szukaj_zakres(q, zakres, limit)
    if blad is not None:
        raise HTTPException(status_code=503, detail=blad)
    return {"fraza": q, "zakres": zakres, "liczba": len(wyniki),
            "wyniki": wyniki}


@app.get("/api/stan")
def api_stan():
    return stan_bazy()


@app.get("/api/orzeczenie/{orz_id}")
def api_orzeczenie(orz_id: int):
    c = db_ro()
    orz = c.execute("SELECT * FROM orzeczenia WHERE id=?", (orz_id,)).fetchone()
    if not orz:
        raise HTTPException(404)
    # E5 (05.09.2026): pole `tekst_skrot` było treścią uciętą na 500 znaku
    # i domkniętą dopisanym wielokropkiem — czyli ucięciem w rozumieniu zakazu
    # z 12:15 UTC. Nikt go nie czytał (grep po app.py, szablonach, static/ i
    # mostach: 0 odwołań poza samym przypisaniem), więc znika bez zamiennika.
    # `tekst` zostaje w całości; długość niesie kolumna `tekst_znakow`.
    return dict(orz)


@app.get("/api/artykul/{art_id}")
def api_artykul(art_id: int):
    c = db_ro()
    art = c.execute("SELECT * FROM artykuly WHERE id=?", (art_id,)).fetchone()
    if not art:
        raise HTTPException(404)
    return dict(art)


def _norm_sygnatury(q: str) -> str:
    """Jak lex_wspolne.normalizuj_sygnature (klucz kolumny sygnatura_norm):
    wielkie litery, pojedyncze spacje, bez kropek/przecinków na końcach."""
    return re.sub(r"\s+", " ", q).strip(" .;,").upper()


@app.get("/api/autouzupelnianie")
def api_autouzupelnianie(q: str = Query(..., min_length=3, max_length=100)):
    """Podpowiedzi: akty (tabela ~37 tys. wierszy, LIKE) i sygnatury
    orzeczeń — WYŁĄCZNIE „zaczyna się od" po indeksie idx_orz_sygn_norm
    (3.2). Było `LIKE '%q%'` po 3,2 mln wierszy: 96 s przy braku trafienia,
    po każdym wpisanym znaku."""
    c = db_ro()
    wyniki = []
    akty = c.execute(
        "SELECT skrot, nazwa FROM akty WHERE skrot LIKE ? OR nazwa LIKE ? LIMIT 5",
        (f"%{q}%", f"%{q}%")).fetchall()
    for a in akty:
        # etykieta = pełna nazwa (bez skrótu na ekranie); skrót tylko jako
        # wartość adresu /akt/{skrot} (krok 2 nazw, 05.09.2026)
        nazwa = lex_nazwy.nazwa_wlasciwa(a[1]) or a[0]
        # E5 (05.09.2026): `nazwa[:120]` ucinało nazwę aktu w połowie wyrazu —
        # podpowiedź „Ustawa o szczególnych rozwiązaniach związanych z zapo"
        # to nazwa nieistniejącego aktu. Nazwa idzie w całości; o mieszczeniu
        # się w wierszu listy rozstrzyga arkusz stylów, nie krojenie danych.
        bez_daty = lex_nazwy.bez_daty(nazwa) or ""
        wyniki.append({"typ": "akt", "label": nazwa, "skrot": a[0],
                       "opis": "" if bez_daty == nazwa else bez_daty})
    prefiks = _norm_sygnatury(q)
    if prefiks:
        orz = c.execute(
            "SELECT id, sygnatura, sad FROM orzeczenia "
            "WHERE sygnatura_norm >= ? AND sygnatura_norm < ? LIMIT 5",
            (prefiks, prefiks + "￿")).fetchall()
        for o in orz:
            wyniki.append({"typ": "orzeczenie", "label": o[1], "opis": o[2], "id": o[0],
                           "dopasowanie": "zaczyna się od"})
    # Tytuły orzeczeń (drobiazg z audytu, 05.09.2026): dotąd podpowiadały się
    # wyłącznie sygnatury, więc wpisanie tematu („zachowek") nie dawało nic.
    # Szukamy po indeksie pełnotekstowym w kolumnie `tytul`, ale POD ZEGAREM:
    # dla częstych tokenów („odszkodowanie za") to samo zapytanie liczy 29 s,
    # a trasa autouzupełniania biegnie po każdym znaku. Twardy budżet 400 ms
    # (progress handler) — po jego przekroczeniu podpowiedzi tytułowych po
    # prostu nie ma, reszta listy zostaje.
    juz = {w.get("id") for w in wyniki if w["typ"] == "orzeczenie"}
    for t in _tytuly_orzeczen(q, pomin=juz):
        wyniki.append(t)
    return wyniki


def _tytuly_orzeczen(q: str, pomin: set, budzet_ms: int = 400, ile: int = 5) -> list:
    """Podpowiedzi po tytule orzeczenia (FTS `fts_orzeczenia`, kolumna `tytul`).
    Własne połączenie: `set_progress_handler` przerywa zapytanie po `budzet_ms`,
    a przerwanie nie może zostawić zepsutego połączenia w puli wątku."""
    fraza = re.sub(r'["*]', " ", q).strip()
    if len(fraza) < 3:
        return []
    c = None
    try:
        c = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=5)
        c.execute("PRAGMA busy_timeout=5000")
        koniec = time.monotonic() + budzet_ms / 1000.0
        c.set_progress_handler(lambda: 1 if time.monotonic() > koniec else 0, 2000)
        wiersze = c.execute(
            "SELECT o.id, o.sygnatura, o.tytul FROM fts_orzeczenia f "
            "JOIN orzeczenia o ON o.id = f.rowid "
            "WHERE fts_orzeczenia MATCH ? LIMIT ?",
            (f'tytul: "{fraza}"*', ile + len(pomin))).fetchall()
    except Exception:
        return []
    finally:
        if c is not None:
            try:
                c.close()
            except Exception:
                pass
    wynik = []
    for w in wiersze:
        if w[0] in pomin or not w[2]:
            continue
        # E5: tytuł orzeczenia w całości — `[:120]` ucinało go w połowie wyrazu.
        wynik.append({"typ": "orzeczenie", "label": w[2], "opis": w[1],
                      "id": w[0], "dopasowanie": "tytuł zawiera"})
        if len(wynik) >= ile:
            break
    return wynik


# ── Repozytorium instytucji (05.09.2026): osobny moduł, dwie linie w app.py ──
from lex_web_instytucje import router as instytucje_router  # noqa: E402
app.include_router(instytucje_router)


if __name__ == "__main__":
    import uvicorn
    # Jeden worker: host ma ~0,8 GB wolnej pamięci przy obciążeniu 10 i biegnącej
    # wektoryzacji (pomiar 05.09.2026 13:39 UTC). Druga kopia procesu nie wnosi
    # przepustowości — wąskim gardłem jest API LEX, nie ta warstwa.
    uvicorn.run("app:app", host="127.0.0.1", port=8770, workers=1)
