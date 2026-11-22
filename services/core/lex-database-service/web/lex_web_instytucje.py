# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Danaco LEX — sekcja „Repozytorium instytucji" witryny danaco-lex.pl (05.09.2026).

Osobny moduł, żeby app.py (edytowany równolegle przez inną orkiestrację) dostał
tylko dwie linie: import i `app.include_router(...)`. Sekcja jest cienkim klientem
API Repozytorium Instytucji (api_instytucje.py, 127.0.0.1:8772) — witryna nie
otwiera bazy instytucje.db, tak jak nie otwiera indeksu bazy prawa.

Trasy HTML:  /instytucje, /instytucje/wlasciwosc, /instytucje/jednostka/{id}
Trasy JSON:  /api/instytucje/wlasciwosc, /api/instytucje/szukaj

Token: DANACO_INSTYTUCJE_TOKEN ze środowiska albo z /etc/danaco/secrets/danaco-lex-instytucje/instytucje-api.env
(jednostka danaco-lex-web nie była zmieniana — plik jest czytelny dla użytkownika
ubuntu, pod którym działa witryna). Każdy błąd API wraca jako komunikat na stronie,
nigdy jako wyjątek — reguła KlientLexApi.
"""
from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

import instytucje_zapas

WEB_DIR = Path(__file__).parent
ADRES_API = os.environ.get("DANACO_INSTYTUCJE_API_URL", "http://127.0.0.1:8772").rstrip("/")
PLIK_ENV = Path(os.environ.get("DANACO_INSTYTUCJE_ENV", "/etc/danaco/secrets/danaco-lex-instytucje/instytucje-api.env"))
LIMIT_S = float(os.environ.get("DANACO_INSTYTUCJE_KLIENT_LIMIT_S", "8"))
TTL_STANU_S = 600

router = APIRouter()
templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))
templates.env.globals["rok"] = date.today().year
templates.env.globals["rok_stopki"] = date.today().year   # C18: stopka z rocznikiem


def _liczba_pl(n) -> str:
    """C15: ten sam zapis liczb co w pozostałych szablonach witryny."""
    try:
        return f"{int(n):,}".replace(",", " ")
    except (TypeError, ValueError):
        return "—" if n in (None, "") else str(n)


templates.env.filters["liczba"] = _liczba_pl


def _token() -> str:
    t = os.environ.get("DANACO_INSTYTUCJE_TOKEN", "")
    if t:
        return t
    try:
        for linia in PLIK_ENV.read_text(encoding="utf-8").splitlines():
            if linia.startswith("DANACO_INSTYTUCJE_TOKEN="):
                return linia.split("=", 1)[1].strip()
    except OSError:
        pass
    return ""


def _zapas(sciezka: str, parametry: dict) -> dict | None:
    """Odczyt wprost z instytucje.db (mode=ro), gdy API nie odpowiada. Zwraca
    None, gdy trasy nie da się obsłużyć z bazy albo baza też jest niedostępna —
    wtedy strona pokaże komunikat API (szturm 05.09.2026)."""
    try:
        if sciezka == "/stan":
            return instytucje_zapas.stan()
        if sciezka == "/szukaj":
            return instytucje_zapas.szukaj(str(parametry.get("q") or ""),
                                           str(parametry.get("rodzaj") or ""),
                                           int(parametry.get("limit") or 60))
        if sciezka == "/jednostka":
            return instytucje_zapas.jednostka(int(parametry["id"]))
        if sciezka == "/wlasciwosc":
            return instytucje_zapas.wlasciwosc(str(parametry.get("miejsce") or ""),
                                               komornicy=parametry.get("komornicy") != 0)
    except instytucje_zapas.BrakBazy as blad:
        print(f"[lex-web] zapas instytucji niedostępny: {blad}", file=sys.stderr, flush=True)
    except Exception as blad:                      # noqa: BLE001 — zapas nigdy nie wywraca strony
        print(f"[lex-web] zapas instytucji nieudany ({sciezka}): {blad!r}",
              file=sys.stderr, flush=True)
    return None


def api(sciezka: str, **parametry) -> dict:
    """GET do API instytucji; przy każdym niepowodzeniu — odczyt zapasowy wprost
    z bazy; dopiero gdy i on zawiedzie, błąd jako {"blad": "..."} (nigdy wyjątek)."""
    odp = _api_http(sciezka, **parametry)
    if "blad" in odp and odp.get("kod") != 404:
        z = _zapas(sciezka, parametry)
        if z is not None:
            return z
    return odp


def _api_http(sciezka: str, **parametry) -> dict:
    token = _token()
    if not token:
        return {"blad": "Repozytorium instytucji jest chwilowo niedostępne (brak konfiguracji dostępu)."}
    zapytanie = urllib.parse.urlencode({k: v for k, v in parametry.items() if v not in (None, "")})
    zad = urllib.request.Request(f"{ADRES_API}{sciezka}" + (f"?{zapytanie}" if zapytanie else ""),
                                 headers={"X-Danaco-Instytucje-Token": token,
                                          "User-Agent": "danaco-lex-web/instytucje"})
    try:
        with urllib.request.urlopen(zad, timeout=LIMIT_S) as odp:
            dane = json.loads(odp.read().decode("utf-8"))
    except urllib.error.HTTPError as blad:
        przyczyna = ""
        try:
            przyczyna = json.loads(blad.read().decode("utf-8")).get("przyczyna", "")
        except Exception:  # noqa: BLE001
            pass
        if blad.code == 404:
            return {"blad": "Nie znaleziono jednostki o podanym identyfikatorze.", "kod": 404}
        return {"blad": przyczyna or f"Repozytorium instytucji odrzuciło zapytanie (kod {blad.code}).",
                "kod": blad.code}
    except Exception as blad:  # noqa: BLE001
        return {"blad": f"Repozytorium instytucji nie odpowiada ({type(blad).__name__}). Spróbuj za chwilę."}
    if not isinstance(dane, dict):
        return {"blad": "Repozytorium instytucji zwróciło odpowiedź o nieoczekiwanym kształcie."}
    return dane


_stan_rygiel = threading.Lock()
_stan_bufor: tuple[float, dict] | None = None


def stan() -> dict:
    global _stan_bufor
    b = _stan_bufor
    if b and time.time() - b[0] < TTL_STANU_S:
        return b[1]
    with _stan_rygiel:
        b = _stan_bufor
        if b and time.time() - b[0] < TTL_STANU_S:
            return b[1]
        dane = api("/stan")
        if "blad" not in dane:
            _stan_bufor = (time.time(), dane)
        return dane


# ── C6/C7/C8: warstwa prezentacji dla danych z API instytucji ────────────────
# API oddaje klucze techniczne i nazwy bez polskich znaków. Użytkownik ma
# widzieć nazwy po polsku, nigdy nazw pól ani kluczy słownika.
NAZWY_RODZAJU_OBSZARU = {
    "miejscowosc": "miejscowość",
    "gmina": "gmina",
    "dzielnica": "dzielnica",
    "powiat": "powiat",
    "wojewodztwo": "województwo",
}

NAZWY_SPRAW = {
    "cywilny": "Cywilny",
    "gospodarczy": "Gospodarczy",
    "krs": "Gospodarczy — Krajowy Rejestr Sądowy",
    "inny": "Pozostałe sprawy",
    "karny": "Karny",
    "ksiag_wieczystych": "Ksiąg wieczystych",
    "odwolawczy_cywilny": "Cywilny odwoławczy",
    "odwolawczy_karny": "Karny odwoławczy",
    "penitencjarny": "Penitencjarny",
    "pracy": "Pracy",
    "pracy_ubezpieczen": "Pracy i ubezpieczeń społecznych",
    "rejestr_zastawow": "Rejestr zastawów",
    "rodzinny": "Rodzinny i nieletnich",
    "sluzba_pracownicza": "Administracyjny (oddział)",
    "ubezpieczen": "Ubezpieczeń społecznych",
    "upadlosciowy": "Upadłościowy i restrukturyzacyjny",
    "wizytacyjny": "Wizytacyjny",
    "wlasnosci_intelektualnej": "Własności intelektualnej",
    "wykonawczy": "Wykonawczy",
}

# C6: komunikaty z API wskazywały użytkownikowi nazwy pól odpowiedzi.
ZAMIANY_UWAG = (
    ("porównaj pola dopasowane_obszary i dzielnice",
     "porównaj listę obszarów i dzielnic poniżej"),
    ("patrz dopasowane_obszary i dzielnice",
     "porównaj listę obszarów i dzielnic poniżej"),
    ("dopasowane_obszary i dzielnice",
     "listę obszarów i dzielnic poniżej"),
)


def czysty_adres(adres) -> str:
    """C8: „…(dla wydziałów VIII, IX)., 00-517 Warszawa" — kropka tuż przed
    przecinkiem to ślad sklejania pól, nie interpunkcja adresu."""
    a = re.sub(r"\.\s*,", ",", str(adres or "")).strip()
    return re.sub(r"\s{2,}", " ", a).rstrip(" ,")


templates.env.filters["adres"] = czysty_adres


def _bez_ogonkow(t: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return "".join(z for z in t if not unicodedata.combining(z)).strip()


# Nazwy z API przychodzą bez polskich znaków („Pracy i ubezpieczen spolecznych"),
# a kod rodzaju spraw nie jest w odpowiedzi obecny — dopasowanie po nazwie.
_SPRAWY_WG_NAZWY = {_bez_ogonkow(v): v for v in NAZWY_SPRAW.values()}
_SPRAWY_WG_NAZWY.update({_bez_ogonkow(k): v for k, v in {
    "Ksiag wieczystych": "Ksiąg wieczystych",
    "Gospodarczy — Krajowy Rejestr Sadowy": "Gospodarczy — Krajowy Rejestr Sądowy",
    "Cywilny odwolawczy": "Cywilny odwoławczy",
    "Karny odwolawczy": "Karny odwoławczy",
    "Pracy i ubezpieczen spolecznych": "Pracy i ubezpieczeń społecznych",
    "Ubezpieczen spolecznych": "Ubezpieczeń społecznych",
    "Rejestr zastawow": "Rejestr zastawów",
    "Upadlosciowy i restrukturyzacyjny": "Upadłościowy i restrukturyzacyjny",
    "Wlasnosci intelektualnej": "Własności intelektualnej",
    "Administracyjny/oddzial": "Administracyjny (oddział)",
    "Inny": "Pozostałe sprawy",
    "inne / nierozpoznane": "Pozostałe sprawy",
    "pozostałe": "Pozostałe sprawy",
}.items()})


def _nazwa_rodzaju_spraw(nazwa: str) -> str:
    return _SPRAWY_WG_NAZWY.get(_bez_ogonkow(nazwa), str(nazwa or "Pozostałe sprawy"))


def _popraw_uwagi(odp: dict) -> None:
    uwagi = odp.get("uwagi")
    if isinstance(uwagi, list):
        odp["uwagi"] = [_bez_nazw_pol(u) for u in uwagi]
    if isinstance(odp.get("uwaga"), str):
        odp["uwaga"] = _bez_nazw_pol(odp["uwaga"])


def _bez_nazw_pol(tekst: str) -> str:
    t = str(tekst or "")
    for zle, dobre in ZAMIANY_UWAG:
        t = t.replace(zle, dobre)
    return t


def _popraw_jednostke(j: dict) -> None:
    """Nazwy po polsku zamiast kluczy słownika, kolumny puste do ukrycia."""
    for w in j.get("wydzialy") or []:
        if w.get("rodzaj_spraw_nazwa"):
            w["rodzaj_spraw_nazwa"] = _nazwa_rodzaju_spraw(w["rodzaj_spraw_nazwa"])
        elif w.get("rodzaj_spraw") in NAZWY_SPRAW:
            w["rodzaj_spraw_nazwa"] = NAZWY_SPRAW[w["rodzaj_spraw"]]
    for pole in ("wlasciwosc_miejscowa", "rewir"):
        for o in ((j.get(pole) or {}).get("obszary") or []):
            o["nazwa_rodzaju"] = NAZWY_RODZAJU_OBSZARU.get(
                (o.get("rodzaj_obszaru") or "").strip().lower(), "obszar właściwości")
    for o in j.get("dopasowane_obszary") or []:
        o["nazwa_rodzaju"] = NAZWY_RODZAJU_OBSZARU.get(
            (o.get("rodzaj_obszaru") or "").strip().lower(), "obszar właściwości")
    wg = j.get("wydzialy_wg_rodzaju_spraw")
    if isinstance(wg, dict):
        nowe: dict[str, list] = {}
        for nazwa, lista in wg.items():
            klucz = _nazwa_rodzaju_spraw(nazwa)
            nowe.setdefault(klucz, []).extend(lista)
        j["wydzialy_wg_rodzaju_spraw"] = nowe
        wszystkie = [w for lista in nowe.values() for w in lista]
        # C7: kolumna wypełniona samymi pauzami znika z tabeli.
        j["wydzialy_maja_telefon"] = any(w.get("telefon") for w in wszystkie)
        j["wydzialy_maja_email"] = any(w.get("email") for w in wszystkie)


def _czytelny_zakres(j: dict) -> None:
    """Zakres spraw z rozporządzenia zaczyna się od „oraz do rozpoznawania…" —
    to ogon zdania o obszarze; na stronie pokazujemy go od czasownika."""
    z = j.get("zakres_spraw")
    if isinstance(z, dict) and isinstance(z.get("zakres_spraw"), str):
        z["zakres_spraw"] = re.sub(r"^\s*oraz\s+", "", z["zakres_spraw"]).strip()


NA_STRONE = 25


@router.get("/instytucje", response_class=HTMLResponse)
def instytucje(request: Request, q: str = Query("", max_length=200),
               rodzaj: str = Query("", max_length=30),
               szczebel: str = Query("", max_length=30),
               wojewodztwo: str = Query("", max_length=60),
               wydzial: str = Query("", max_length=120),
               strona: int = Query(1, ge=1, le=400)):
    """Repozytorium do przeglądania ręcznego: bez frazy zwraca pierwszą stronę całości."""
    q = q.strip()
    wyniki, blad, razem, pokazano = [], None, 0, 0
    if q and len(q) < 2:
        blad = "Wpisz co najmniej dwa znaki."
    else:
        odp = api("/przegladaj", q=q or None, rodzaj=rodzaj or None,
                  szczebel=szczebel or None, wojewodztwo=wojewodztwo or None,
                  wydzial=wydzial or None, limit=NA_STRONE,
                  offset=(strona - 1) * NA_STRONE)
        if "blad" in odp:
            blad = odp["blad"]
        else:
            wyniki = odp.get("wyniki", [])
            razem, pokazano = odp.get("razem", 0), odp.get("pokazano", 0)
    sl = api("/slowniki")
    s = stan()
    pytanie = {k: v for k, v in (("q", q), ("rodzaj", rodzaj), ("szczebel", szczebel),
                                 ("wojewodztwo", wojewodztwo), ("wydzial", wydzial)) if v}
    return templates.TemplateResponse(request, "instytucje.html", {
        "aktywna": "instytucje", "q": q, "rodzaj": rodzaj, "szczebel": szczebel,
        "wojewodztwo": wojewodztwo, "wydzial": wydzial, "strona": strona,
        "na_strone": NA_STRONE, "razem": razem, "pokazano": pokazano,
        "od": (strona - 1) * NA_STRONE + (1 if pokazano else 0),
        "do": (strona - 1) * NA_STRONE + pokazano,
        "stron": max(1, -(-razem // NA_STRONE)),
        "pytanie": urllib.parse.urlencode(pytanie), "slowniki": sl if "blad" not in sl else {},
        "wyniki": wyniki, "wiecej": razem > (strona * NA_STRONE),
        "blad": blad, "stan": s if "blad" not in s else None, "miejsce": ""})


@router.get("/instytucje/wlasciwosc", response_class=HTMLResponse)
def instytucje_wlasciwosc(request: Request, miejsce: str = Query("", max_length=200)):
    miejsce = miejsce.strip()
    if len(miejsce) < 2:
        return templates.TemplateResponse(request, "instytucje.html", {
            "aktywna": "instytucje", "q": "", "rodzaj": "", "wyniki": [], "wiecej": False,
            "blad": None, "stan": (lambda s: s if "blad" not in s else None)(stan()), "miejsce": miejsce})
    odp = api("/wlasciwosc", miejsce=miejsce)
    blad = odp.get("blad")
    if not blad:
        _popraw_uwagi(odp)
        for grupa in ("sady", "prokuratury"):
            for lista in (odp.get(grupa) or {}).values():
                for j in lista:
                    _czytelny_zakres(j)
                    _popraw_jednostke(j)
    return templates.TemplateResponse(request, "instytucje_wlasciwosc.html", {
        "aktywna": "instytucje", "miejsce": miejsce, "w": odp, "blad": blad})


@router.get("/instytucje/jednostka/{jid}", response_class=HTMLResponse)
def instytucja_szczegoly(request: Request, jid: int):
    odp = api("/jednostka", id=jid)
    if "blad" in odp:
        kod = 404 if odp.get("kod") == 404 else 503
        return templates.TemplateResponse(request, "instytucje.html", {
            "aktywna": "instytucje", "q": "", "rodzaj": "", "wyniki": [], "wiecej": False,
            "blad": odp["blad"], "stan": None, "miejsce": ""}, status_code=kod)
    _czytelny_zakres(odp)
    _popraw_uwagi(odp)
    _popraw_jednostke(odp)
    return templates.TemplateResponse(request, "instytucja_szczegoly.html", {
        "aktywna": "instytucje", "j": odp})


@router.get("/api/instytucje/wlasciwosc")
def api_instytucje_wlasciwosc(miejsce: str = Query(..., min_length=2, max_length=200)):
    odp = api("/wlasciwosc", miejsce=miejsce, komornicy=0)
    return JSONResponse(odp, status_code=503 if "blad" in odp else 200)


@router.get("/api/instytucje/szukaj")
def api_instytucje_szukaj(q: str = Query(..., min_length=2, max_length=200),
                          rodzaj: str = Query("", max_length=30)):
    odp = api("/szukaj", q=q, rodzaj=rodzaj or None, limit=30)
    return JSONResponse(odp, status_code=503 if "blad" in odp else 200)
