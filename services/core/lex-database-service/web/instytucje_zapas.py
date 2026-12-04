# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Zapas sekcji „Repozytorium instytucji": odczyt wprost z /danaco-server/danaco-projects/danaco-lex-instytucje/produkcja/biezaca/instytucje.db.

Sekcja witryny jest cienkim klientem API instytucji (:8772). Ten moduł jest jej
zapasem na wypadek, gdy API nie odpowiada: te same trasy odpowiadają wtedy
z bazy w trybie TYLKO-ODCZYT (mode=ro, busy_timeout), zamiast pokazywać
komunikat o niedostępności. Kształt zwrotek jest zgodny z API — szablony nie
wiedzą, skąd przyszły dane; różnica jest jedna: zwrotka niesie
`zrodlo_danych="baza"`, a strona nie wypisuje wtedy niczego ponad zwykłą treść.

Zapas jest ŚWIADOMIE prostszy niż API w jednym miejscu: właściwość miejscowa
dopasowuje wyłącznie po znormalizowanej nazwie obszaru (kolumna nazwa_norm,
indeks ix_wlasciwosc_obszar), bez heurystyk dzielnic i par miejskich, którymi
zajmuje się api_instytucje.py.

Szturm 05.09.2026, zakres „witryna danaco-lex.pl".
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import threading
import unicodedata
from pathlib import Path

SCIEZKA_BAZY = Path(os.environ.get("DANACO_INSTYTUCJE_DB",
                                   "/danaco-server/danaco-projects/danaco-lex-instytucje/produkcja/biezaca/instytucje.db"))
_lokalne = threading.local()

LIMIT_OBSZAROW = 400          # tyle samo, co na karcie jednostki w API
LIMIT_KOMORNIKOW = 40

ETYKIETY = {
    ("sad", "rejonowy"): "sąd rejonowy",
    ("sad", "okregowy"): "sąd okręgowy",
    ("sad", "apelacyjny"): "sąd apelacyjny",
    ("sad", "najwyzszy"): "Sąd Najwyższy",
    ("prokuratura", "rejonowy"): "prokuratura rejonowa",
    ("prokuratura", "okregowy"): "prokuratura okręgowa",
    ("prokuratura", "regionalny"): "prokuratura regionalna",
    ("prokuratura", "krajowy"): "Prokuratura Krajowa",
    ("kancelaria_komornicza", None): "kancelaria komornicza",
}


class BrakBazy(Exception):
    """Baza instytucji jest nieosiągalna — wołający pokazuje komunikat API."""


def polacz() -> sqlite3.Connection:
    c = getattr(_lokalne, "instytucje_ro", None)
    if c is None:
        try:
            c = sqlite3.connect(f"file:{SCIEZKA_BAZY}?mode=ro", uri=True)
        except sqlite3.Error as blad:
            raise BrakBazy(str(blad)) from blad
        c.execute("PRAGMA busy_timeout=30000")     # do bazy pisze usługa aktualizacji
        c.row_factory = sqlite3.Row
        _lokalne.instytucje_ro = c
    return c


def norm(tekst: str | None) -> str:
    """Ta sama normalizacja, co przy zapisie (instytucje_db.norm)."""
    if not tekst:
        return ""
    t = unicodedata.normalize("NFKD", str(tekst)).replace("ł", "l").replace("Ł", "L")
    t = "".join(z for z in t if not unicodedata.combining(z)).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", t)).strip()


def _etykieta(rodzaj: str, szczebel: str | None) -> str:
    return ETYKIETY.get((rodzaj, szczebel)) or ETYKIETY.get((rodzaj, None)) or rodzaj


def _adres(w: dict) -> str:
    ulica = " ".join(x for x in (w.get("ulica"), w.get("nr_domu")) if x)
    miasto = " ".join(x for x in (w.get("kod_pocztowy"), w.get("miejscowosc")) if x)
    return ", ".join(x for x in (ulica, miasto) if x)


def _jednostka_krotko(r: sqlite3.Row) -> dict:
    w = dict(r)
    w["etykieta"] = _etykieta(w["rodzaj"], w.get("szczebel"))
    w["adres"] = _adres(w)
    return w


# ── /stan ────────────────────────────────────────────────────────────────────
def stan() -> dict:
    c = polacz()
    liczby = [dict(r) for r in c.execute(
        "SELECT rodzaj, szczebel, COUNT(*) liczba FROM jednostki WHERE aktywna=1 "
        "GROUP BY rodzaj, szczebel ORDER BY rodzaj, szczebel")]
    pokrycie: dict[str, dict] = {}
    for poz in liczby:                       # sumowanie po szczeblach
        pokrycie.setdefault(poz["rodzaj"], {"jednostki": 0})
        pokrycie[poz["rodzaj"]]["jednostki"] += poz["liczba"]
    ostatnia = c.execute(
        "SELECT MAX(koniec) FROM biegi_aktualizacji WHERE blad IS NULL").fetchone()[0]
    return {
        "liczby": liczby,
        "pokrycie_procent": pokrycie,
        "wydzialy": c.execute("SELECT COUNT(*) FROM wydzialy WHERE aktywna=1").fetchone()[0],
        "osoby_funkcyjne": c.execute(
            "SELECT COUNT(*) FROM osoby_funkcyjne WHERE aktywna=1").fetchone()[0],
        "obszary_wlasciwosci": c.execute(
            "SELECT COUNT(*) FROM wlasciwosc_miejscowa WHERE aktywna=1").fetchone()[0],
        "ostatnia_udana_aktualizacja": ostatnia,
        "zrodlo_danych": "baza",
    }


# ── /szukaj ──────────────────────────────────────────────────────────────────
_KOLUMNY = ("id, rodzaj, szczebel, nazwa, ulica, nr_domu, kod_pocztowy, miejscowosc, "
            "wojewodztwo, telefon, email, www, jednostka_nadrzedna_id")


def szukaj(q: str, rodzaj: str = "", limit: int = 60) -> dict:
    c = polacz()
    wzor = f"%{q.strip()}%"
    warunki = ["aktywna=1", "(nazwa LIKE ? OR miejscowosc LIKE ?)"]
    par: list = [wzor, wzor]
    if rodzaj:
        warunki.append("rodzaj=?")
        par.append(rodzaj)
    wiersze = c.execute(
        f"SELECT {_KOLUMNY} FROM jednostki WHERE {' AND '.join(warunki)} "
        "ORDER BY CASE rodzaj WHEN 'sad' THEN 0 WHEN 'prokuratura' THEN 1 ELSE 2 END, "
        "nazwa LIMIT ?", par + [limit + 1]).fetchall()
    wiecej = len(wiersze) > limit
    wyniki = [_jednostka_krotko(r) for r in wiersze[:limit]]
    return {"q": q, "liczba": len(wyniki), "wiecej": wiecej, "wyniki": wyniki,
            "zrodlo_danych": "baza"}


# ── /jednostka ───────────────────────────────────────────────────────────────
def _obszary(c: sqlite3.Connection, jid: int) -> dict:
    wiersze = c.execute(
        "SELECT rodzaj_obszaru, nazwa_obszaru FROM wlasciwosc_miejscowa "
        "WHERE jednostka_id=? AND aktywna=1 ORDER BY rodzaj_obszaru, nazwa_obszaru "
        "LIMIT ?", (jid, LIMIT_OBSZAROW + 1)).fetchall()
    liczba = c.execute("SELECT COUNT(*) FROM wlasciwosc_miejscowa "
                       "WHERE jednostka_id=? AND aktywna=1", (jid,)).fetchone()[0]
    return {"liczba": liczba, "obszary": [dict(r) for r in wiersze[:LIMIT_OBSZAROW]],
            "ucieto": liczba > LIMIT_OBSZAROW}


def _zakres_spraw(c: sqlite3.Connection, jid: int) -> dict | None:
    r = c.execute("SELECT zakres_spraw, rodzaje_spraw, zrodlo_url, pobrano "
                  "FROM zakres_spraw_jednostki WHERE jednostka_id=?", (jid,)).fetchone()
    if not r:
        return None
    z = dict(r)
    try:
        z["rodzaje_spraw"] = json.loads(z["rodzaje_spraw"] or "[]")
    except (ValueError, TypeError):
        z["rodzaje_spraw"] = []
    return z


def _wydzialy(c: sqlite3.Connection, jid: int) -> list[dict]:
    return [dict(r) for r in c.execute(
        "SELECT w.numer, w.numer_arabski, w.nazwa, w.rodzaj_spraw, s.nazwa rodzaj_spraw_nazwa, "
        "w.telefon, w.email, w.ulica, w.nr_domu, w.kod_pocztowy, w.miejscowosc, w.przewodniczacy "
        "FROM wydzialy w LEFT JOIN slownik_wlasciwosci_rzeczowej s ON s.kod=w.rodzaj_spraw "
        "WHERE w.jednostka_id=? AND w.aktywna=1 "
        "ORDER BY IFNULL(w.numer_arabski, 9999), w.nazwa", (jid,))]


def jednostka(jid: int) -> dict:
    c = polacz()
    r = c.execute("SELECT * FROM jednostki WHERE id=?", (jid,)).fetchone()
    if not r:
        return {"blad": "Nie znaleziono jednostki o podanym identyfikatorze.", "kod": 404}
    j = _jednostka_krotko(r)

    lancuch, biezacy, ochrona = [], j.get("jednostka_nadrzedna_id"), 0
    while biezacy and ochrona < 6:
        n = c.execute("SELECT id, nazwa FROM jednostki WHERE id=?", (biezacy,)).fetchone()
        if not n:
            break
        lancuch.append(dict(n))
        biezacy = c.execute("SELECT jednostka_nadrzedna_id FROM jednostki WHERE id=?",
                            (n["id"],)).fetchone()[0]
        ochrona += 1
    j["lancuch_nadrzednych"] = lancuch
    j["jednostka_nadrzedna"] = lancuch[0] if lancuch else None
    j["podlegle"] = [dict(x) for x in c.execute(
        "SELECT id, nazwa, miejscowosc FROM jednostki WHERE jednostka_nadrzedna_id=? "
        "AND aktywna=1 ORDER BY nazwa", (jid,))]
    j["wydzialy"] = _wydzialy(c, jid)
    j["osoby_funkcyjne"] = [dict(x) for x in c.execute(
        "SELECT funkcja, imie, nazwisko, tytul, zrodlo_url FROM osoby_funkcyjne "
        "WHERE jednostka_id=? AND aktywna=1 ORDER BY funkcja, nazwisko", (jid,))]
    j["zakres_spraw"] = _zakres_spraw(c, jid)

    obszary = _obszary(c, jid)
    if j["rodzaj"] == "sad" and j.get("szczebel") == "rejonowy":
        j["rewir"] = obszary
    else:
        j["wlasciwosc_miejscowa"] = obszary

    if j["rodzaj"] == "kancelaria_komornicza":
        k = c.execute("SELECT * FROM komornicy_dodatkowe WHERE jednostka_id=?",
                      (jid,)).fetchone()
        if k:
            k = dict(k)
            k["wybor_wierzyciela"] = (None if k.get("wybor_wierzyciela") is None
                                      else bool(k["wybor_wierzyciela"]))
            k["czy_zastepca"] = bool(k.get("czy_zastepca"))
            j["komornik"] = k
            if k.get("sad_rejonowy_id"):
                sr = c.execute("SELECT id, nazwa FROM jednostki WHERE id=?",
                               (k["sad_rejonowy_id"],)).fetchone()
                j["sad_rejonowy"] = dict(sr) if sr else None
    j["zrodlo_danych"] = "baza"
    return j


# ── /wlasciwosc ──────────────────────────────────────────────────────────────
_SZCZEBLE = {"sad": ("rejonowy", "okregowy", "apelacyjny"),
             "prokuratura": ("rejonowy", "okregowy", "regionalny")}


def _pusta_wlasciwosc(miejsce: str) -> dict:
    return {"miejsce": miejsce, "znaleziono": False, "uwagi": [], "zrodla": [],
            "sady": {s: [] for s in _SZCZEBLE["sad"]},
            "prokuratury": {s: [] for s in _SZCZEBLE["prokuratura"]},
            "zrodlo_danych": "baza"}


def _komornicy_sadu(c: sqlite3.Connection, sad_id: int) -> dict:
    wiersze = c.execute(
        "SELECT k.jednostka_id, k.imie_nazwisko, k.numer_kancelarii, k.status_kancelarii, "
        "j.ulica, j.nr_domu, j.kod_pocztowy, j.miejscowosc, j.telefon "
        "FROM komornicy_dodatkowe k JOIN jednostki j ON j.id=k.jednostka_id "
        "WHERE k.sad_rejonowy_id=? AND j.aktywna=1 ORDER BY k.imie_nazwisko "
        "LIMIT ?", (sad_id, LIMIT_KOMORNIKOW + 1)).fetchall()
    liczba = c.execute("SELECT COUNT(*) FROM komornicy_dodatkowe WHERE sad_rejonowy_id=?",
                       (sad_id,)).fetchone()[0]
    return {"liczba": liczba, "ucieto": liczba > LIMIT_KOMORNIKOW,
            "kancelarie": [dict(r) for r in wiersze[:LIMIT_KOMORNIKOW]]}


def wlasciwosc(miejsce: str, komornicy: bool = True) -> dict:
    c = polacz()
    nn = norm(miejsce)
    odp = _pusta_wlasciwosc(miejsce)
    wiersze = c.execute(
        "SELECT jednostka_id, rodzaj_obszaru, nazwa_obszaru, zrodlo_url, pobrano "
        "FROM wlasciwosc_miejscowa WHERE nazwa_norm=? AND aktywna=1", (nn,)).fetchall()
    if not wiersze:
        propozycje = [dict(r) for r in c.execute(
            "SELECT DISTINCT nazwa_obszaru, rodzaj_obszaru FROM wlasciwosc_miejscowa "
            "WHERE nazwa_norm LIKE ? AND aktywna=1 ORDER BY nazwa_obszaru LIMIT 12",
            (f"%{nn}%",))] if nn else []
        odp["uwaga"] = ("Nie odnaleziono obszaru właściwości o tej nazwie. "
                        "Podaj nazwę miejscowości, gminy albo powiatu w pełnym brzmieniu.")
        odp["propozycje"] = propozycje
        return odp

    dopasowania: dict[int, list[dict]] = {}
    zrodla: list[str] = []
    for r in wiersze:
        dopasowania.setdefault(r["jednostka_id"], []).append(
            {"rodzaj_obszaru": r["rodzaj_obszaru"], "nazwa_obszaru": r["nazwa_obszaru"],
             "zrodlo_url": r["zrodlo_url"], "pobrano": r["pobrano"]})
        if r["zrodlo_url"] and r["zrodlo_url"] not in zrodla:
            zrodla.append(r["zrodlo_url"])

    odp["znaleziono"] = True
    odp["zrodla"] = zrodla
    znaki = ",".join("?" * len(dopasowania))
    for j in c.execute(f"SELECT * FROM jednostki WHERE id IN ({znaki}) AND aktywna=1",
                       list(dopasowania)):
        x = _jednostka_krotko(j)
        x["dopasowane_obszary"] = dopasowania[x["id"]]
        x["zakres_spraw"] = _zakres_spraw(c, x["id"])
        x["osoby_funkcyjne"] = [dict(o) for o in c.execute(
            "SELECT funkcja, imie, nazwisko FROM osoby_funkcyjne "
            "WHERE jednostka_id=? AND aktywna=1 ORDER BY funkcja LIMIT 6", (x["id"],))]
        wydzialy = _wydzialy(c, x["id"])
        if wydzialy:
            wg: dict[str, list[dict]] = {}
            for w in wydzialy:
                wg.setdefault(w.get("rodzaj_spraw_nazwa") or "pozostałe", []).append(w)
            x["wydzialy_wg_rodzaju_spraw"] = wg
        if komornicy and x["rodzaj"] == "sad" and x.get("szczebel") == "rejonowy":
            x["komornicy"] = _komornicy_sadu(c, x["id"])
        grupa = "sady" if x["rodzaj"] == "sad" else (
            "prokuratury" if x["rodzaj"] == "prokuratura" else None)
        if grupa and x.get("szczebel") in _SZCZEBLE[x["rodzaj"]]:
            odp[grupa][x["szczebel"]].append(x)

    # Sąd okręgowy i apelacyjny wynikają z podległości sądu rejonowego, jeżeli
    # rozporządzenie nie wymienia obszaru wprost przy wyższym szczeblu.
    for grupa, rodzaj in (("sady", "sad"), ("prokuratury", "prokuratura")):
        for nizej, wyzej in (("rejonowy", "okregowy"),
                             ("okregowy", "apelacyjny" if rodzaj == "sad" else "regionalny")):
            if odp[grupa][nizej] and not odp[grupa][wyzej]:
                for x in odp[grupa][nizej]:
                    nad = x.get("jednostka_nadrzedna_id")
                    if not nad:
                        continue
                    n = c.execute("SELECT * FROM jednostki WHERE id=? AND aktywna=1",
                                  (nad,)).fetchone()
                    if n and n["szczebel"] == wyzej and not any(
                            y["id"] == n["id"] for y in odp[grupa][wyzej]):
                        y = _jednostka_krotko(n)
                        y["zakres_spraw"] = _zakres_spraw(c, y["id"])
                        odp[grupa][wyzej].append(y)
    return odp
