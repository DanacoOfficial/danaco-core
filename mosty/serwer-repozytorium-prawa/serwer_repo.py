#!/usr/bin/env python3
"""Odczyt repozytorium prawa danaco-lex.pl: cienka warstwa JSON nad lex.db
(tylko odczyt, mode=ro), nasluch na tunelu WireGuard, sekret w X-Lex-Sekret.
Bez logiki produktu — konta i bramka zyja na danaco-system.
"""

import hmac
import json
import os
import re
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

ADRES = os.environ.get("LEX_REPO_ADRES", "10.66.0.2")
PORT = int(os.environ.get("LEX_REPO_PORT", "8015"))
SEKRET = os.environ.get("LEX_REPO_SEKRET", "")
BAZA = os.environ.get("DANACO_LEX_DB", "/srv/danaco/baza-lex/dane/lex.db")
NA_STRONE = 50
LIMIT_FTS = 300

_lokalne = threading.local()
_bufor: dict = {}
_zamek_bufora = threading.Lock()


def polacz() -> sqlite3.Connection:
    c = getattr(_lokalne, "c", None)
    if c is None:
        c = sqlite3.connect(f"file:{BAZA}?mode=ro", uri=True, timeout=60, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA busy_timeout=60000")
        c.execute("PRAGMA query_only=1")
        _lokalne.c = c
    return c


def z_bufora(klucz: str, ttl_s: int, licz):
    t = time.time()
    with _zamek_bufora:
        w = _bufor.get(klucz)
        if w and w[0] > t:
            return w[1]
    wynik = licz()
    with _zamek_bufora:
        _bufor[klucz] = (t + ttl_s, wynik)
        if len(_bufor) > 5000:
            _bufor.clear()
    return wynik


class Blad(Exception):
    def __init__(self, status: int, kod: str):
        super().__init__(kod)
        self.status, self.kod = status, kod


# slowniki
SADY = [
    ("SN", "Sąd Najwyższy"), ("SA", "Sądy apelacyjne"), ("SO", "Sądy okręgowe"), ("SR", "Sądy rejonowe"),
    ("powszechny", "Sądy powszechne (inne)"), ("NSA", "Naczelny Sąd Administracyjny"),
    ("WSA", "Wojewódzkie sądy administracyjne"), ("TK", "Trybunał Konstytucyjny"),
    ("KIO", "Krajowa Izba Odwoławcza"), ("interpretacja", "Interpretacje podatkowe"), ("inny", "Inne organy"),
]
STATUS_GRUPY = {
    "obowiązujący": "obowiazujacy", "Akt obowiązujący": "obowiazujacy", "akt posiada tekst jednolity": "obowiazujacy",
    "uchylony": "uchylony", "Akt uchylony": "uchylony", "uznany za uchylony": "uchylony",
    "akt objęty tekstem jednolitym": "tekst_jednolity", "wygaśnięcie aktu": "wygasly", "akt jednorazowy": "jednorazowy",
    "bez statusu": "bez_statusu",
}
STATUS_NAZWY = {"obowiazujacy": "obowiązujący", "uchylony": "uchylony", "tekst_jednolity": "objęty tekstem jednolitym",
                "wygasly": "wygaśnięcie aktu", "jednorazowy": "akt jednorazowy", "bez_statusu": "bez statusu"}


def grupa_statusu(s: str | None) -> str:
    return STATUS_GRUPY.get((s or "").strip(), "bez_statusu")


def fts_zapytanie(q: str) -> str:
    slowa = [w for w in re.findall(r"[\w§]+", q, flags=re.UNICODE) if len(w) > 1][:12]
    if not slowa:
        raise Blad(400, "puste_zapytanie")
    return " AND ".join(f'"{w}"' for w in slowa)


def norm_sygnatury(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip()).upper()


def norm_aktu(c: sqlite3.Connection, s: str) -> str:
    s = unquote(s).strip()
    kand = s.replace(".", "").replace(" ", "").upper()
    w = c.execute("SELECT skrot FROM akty WHERE skrot=? OR upper(skrot)=?", (s, kand)).fetchone()
    if w:
        return w["skrot"]
    w = c.execute("SELECT skrot FROM akty_aliasy WHERE upper(alias)=? OR upper(alias)=?", (s.upper(), kand)).fetchone()
    if w:
        return w["skrot"]
    raise Blad(404, "brak_aktu")


def strona_z(p: dict) -> tuple[int, int]:
    try:
        strona = max(1, int(p.get("strona", ["1"])[0]))
    except ValueError:
        strona = 1
    return strona, (strona - 1) * NA_STRONE


def liczby_jednostek(c: sqlite3.Connection) -> dict:
    return z_bufora("jednostki_na_akt", 6 * 3600,
                    lambda: {w[0]: w[1] for w in c.execute("SELECT akt_skrot, COUNT(*) FROM artykuly GROUP BY akt_skrot")})


# akty
def op_akty(c, p):
    q = (p.get("q", [""])[0] or "").strip()[:200]
    status = p.get("status", [""])[0]
    strona, od = strona_z(p)
    war, arg = [], []
    if q:
        war.append("(nazwa LIKE ? OR skrot LIKE ? OR publikator LIKE ?)")
        arg += [f"%{q}%", f"%{q}%", f"%{q}%"]
    if status in STATUS_NAZWY:
        wart = [k for k, v in STATUS_GRUPY.items() if v == status]
        war.append("(" + " OR ".join(["status=?"] * len(wart)) + ")")
        arg += wart
    gdzie = ("WHERE " + " AND ".join(war)) if war else ""
    razem = c.execute(f"SELECT COUNT(*) FROM akty {gdzie}", arg).fetchone()[0]
    wiersze = c.execute(f"SELECT skrot, nazwa, publikator, data_aktu, wejscie_w_zycie, wersja_od, wersja_do, status, dziedzina FROM akty {gdzie} "
                        f"ORDER BY CASE WHEN length(skrot)<=6 THEN 0 ELSE 1 END, data_aktu DESC, nazwa LIMIT ? OFFSET ?", arg + [NA_STRONE, od]).fetchall()
    lj = liczby_jednostek(c)
    return {"razem": razem, "strona": strona, "na_strone": NA_STRONE,
            "akty": [{**dict(w), "status_grupa": grupa_statusu(w["status"]), "jednostek": lj.get(w["skrot"], 0)} for w in wiersze]}


def op_akt(c, skrot):
    skrot = norm_aktu(c, skrot)
    a = c.execute("SELECT * FROM akty WHERE skrot=?", (skrot,)).fetchone()
    jednostki = c.execute("SELECT numer, oznaczenie, tytul, pozycja, length(tekst) AS dl FROM artykuly WHERE akt_skrot=? ORDER BY pozycja", (skrot,)).fetchall()
    komentarze = c.execute("SELECT COUNT(*) FROM komentarze WHERE kodeks=?", (skrot,)).fetchone()[0]
    orzeczen = z_bufora(f"orz_akt:{skrot}", 24 * 3600,
                        lambda: c.execute("SELECT COUNT(*) FROM orzeczenie_przepisy WHERE akt_skrot=?", (skrot,)).fetchone()[0])
    return {"akt": {**dict(a), "status_grupa": grupa_statusu(a["status"]), "plik": None},
            "jednostki": [{"numer": j["numer"], "oznaczenie": j["oznaczenie"], "tytul": j["tytul"], "pozycja": j["pozycja"],
                           "uchylony": (j["tytul"] or "").strip().lower() == "uchylony" or (j["dl"] or 0) < 20} for j in jednostki],
            "komentarze": komentarze, "orzeczen": orzeczen}


def op_jednostka(c, skrot, numer):
    skrot = norm_aktu(c, skrot)
    numer = unquote(numer).strip()
    a = c.execute("SELECT * FROM akty WHERE skrot=?", (skrot,)).fetchone()
    j = c.execute("SELECT * FROM artykuly WHERE akt_skrot=? AND numer=? ORDER BY pozycja LIMIT 1", (skrot, numer)).fetchone()
    if not j:
        raise Blad(404, "brak_jednostki")
    poprz = c.execute("SELECT numer, oznaczenie, tytul FROM artykuly WHERE akt_skrot=? AND pozycja<? ORDER BY pozycja DESC LIMIT 1", (skrot, j["pozycja"])).fetchone()
    nast = c.execute("SELECT numer, oznaczenie, tytul FROM artykuly WHERE akt_skrot=? AND pozycja>? ORDER BY pozycja LIMIT 1", (skrot, j["pozycja"])).fetchone()
    def orzeczenia_do_jednostki():
        razem = c.execute("SELECT COUNT(*) FROM orzeczenie_przepisy WHERE akt_skrot=? AND numer=?", (skrot, numer)).fetchone()[0]
        lista = c.execute("SELECT DISTINCT o.id, o.sygnatura, o.sad, o.sad_typ, o.rodzaj, o.data_wyroku, substr(COALESCE(NULLIF(o.teza,''), NULLIF(o.tytul,''), o.tekst),1,240) AS teza, o.teza_pochodna "
                    "FROM orzeczenie_przepisy p JOIN orzeczenia o ON o.id=p.orzeczenie_id WHERE p.akt_skrot=? AND p.numer=? "
                    "ORDER BY o.data_wyroku DESC LIMIT 30", (skrot, numer)).fetchall()
        return {"razem": razem, "lista": [dict(o) for o in lista]}
    # Zlaczenie 13 tys. powiazan dla art. 118 KC trwa 3,5 s; wynik zmienia sie raz na dobe.
    orzeczenia = z_bufora(f"orz_jedn:{skrot}:{numer}", 24 * 3600, orzeczenia_do_jednostki)
    kom = c.execute("SELECT id, autor, publikacja, rok_wydania, wydawnictwo, stan_prawny, tytul_artykulu, liczba_znakow FROM komentarze WHERE kodeks=? AND numer_artykulu=? ORDER BY rok_wydania DESC", (skrot, numer)).fetchall()
    return {"akt": {"skrot": a["skrot"], "nazwa": a["nazwa"], "status": a["status"], "status_grupa": grupa_statusu(a["status"]),
                    "wersja_od": a["wersja_od"], "wersja_do": a["wersja_do"], "publikator": a["publikator"]},
            "jednostka": {"numer": j["numer"], "oznaczenie": j["oznaczenie"], "tytul": j["tytul"], "tekst": j["tekst"], "pozycja": j["pozycja"],
                          "uchylony": (j["tytul"] or "").strip().lower() == "uchylony"},
            "poprzednia": dict(poprz) if poprz else None, "nastepna": dict(nast) if nast else None,
            "orzeczenia": orzeczenia,
            "komentarze": [dict(k) for k in kom]}


# orzeczenia
def op_orzeczenia(c, p):
    q = (p.get("q", [""])[0] or "").strip()[:300]
    sad = p.get("sad", [""])[0]
    od_d, do_d = p.get("od", [""])[0][:10], p.get("do", [""])[0][:10]
    sygn = (p.get("sygnatura", [""])[0] or "").strip()[:60]
    strona, od = strona_z(p)
    if sygn:
        n = norm_sygnatury(sygn)
        # Dwa osobne zapytania po indeksach; OR z funkcja upper() gubi indeks i skanuje 3 mln wierszy.
        kol = "id, sygnatura, sad, sad_typ, rodzaj, data_wyroku, substr(COALESCE(NULLIF(teza,''), NULLIF(tytul,''), tekst),1,240) AS teza, teza_pochodna"
        w = c.execute(f"SELECT {kol} FROM orzeczenia WHERE sygnatura_norm=? ORDER BY data_wyroku DESC LIMIT 50", (n,)).fetchall()
        if not w:
            w = c.execute(f"SELECT {kol} FROM orzeczenia WHERE sygnatura=? ORDER BY data_wyroku DESC LIMIT 50", (sygn,)).fetchall()
        return {"razem": len(w), "strona": 1, "na_strone": NA_STRONE, "orzeczenia": [dict(x) for x in w], "tryb": "sygnatura"}
    war, arg = [], []
    if sad and sad in dict(SADY):
        war.append("o.sad_typ=?"); arg.append(sad)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", od_d):
        war.append("o.data_wyroku>=?"); arg.append(od_d)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", do_d):
        war.append("o.data_wyroku<=?"); arg.append(do_d)
    if q:
        zap = fts_zapytanie(q)
        gdzie = (" AND " + " AND ".join(war)) if war else ""
        w = c.execute("SELECT o.id, o.sygnatura, o.sad, o.sad_typ, o.rodzaj, o.data_wyroku, substr(COALESCE(NULLIF(o.teza,''), NULLIF(o.tytul,''), o.tekst),1,240) AS teza, o.teza_pochodna "
                      f"FROM fts_orzeczenia f JOIN orzeczenia o ON o.id=f.rowid WHERE fts_orzeczenia MATCH ? {gdzie} ORDER BY bm25(fts_orzeczenia) LIMIT ?",
                      [zap] + arg + [LIMIT_FTS]).fetchall()
        return {"razem": len(w), "przyblizone": len(w) >= LIMIT_FTS, "strona": strona, "na_strone": NA_STRONE,
                "orzeczenia": [dict(x) for x in w[od:od + NA_STRONE]], "tryb": "tekst"}
    gdzie = ("WHERE " + " AND ".join(war)) if war else "WHERE o.data_wyroku IS NOT NULL"
    klucz = "orz_count:" + json.dumps(arg)
    razem = z_bufora(klucz, 3600, lambda: c.execute(f"SELECT COUNT(*) FROM orzeczenia o {gdzie}", arg).fetchone()[0])
    w = c.execute("SELECT o.id, o.sygnatura, o.sad, o.sad_typ, o.rodzaj, o.data_wyroku, substr(COALESCE(NULLIF(o.teza,''), NULLIF(o.tytul,''), o.tekst),1,240) AS teza, o.teza_pochodna "
                  f"FROM orzeczenia o {gdzie} ORDER BY o.data_wyroku DESC, o.id DESC LIMIT ? OFFSET ?", arg + [NA_STRONE, min(od, 5000)]).fetchall()
    return {"razem": razem, "strona": strona, "na_strone": NA_STRONE, "orzeczenia": [dict(x) for x in w], "tryb": "filtry"}


def op_orzeczenie(c, ident):
    try:
        i = int(ident)
    except ValueError:
        raise Blad(400, "zly_identyfikator")
    o = c.execute("SELECT id, danaco_id, sygnatura, sad, sad_typ, sad_norm, dziedzina, rodzaj, data_wyroku, lex_nr, status, tytul, teza, teza_pochodna, tekst, tekst_znakow, zrodlo, hash FROM orzeczenia WHERE id=?", (i,)).fetchone()
    if not o:
        raise Blad(404, "brak_orzeczenia")
    sad_pelny = c.execute("SELECT sad_norm FROM orzeczenia_sad_norm WHERE orz_id=?", (i,)).fetchone()
    autotezy = c.execute("SELECT pozycja, norma, teza, zrodlo, status FROM autotezy_ai WHERE danaco_id=? AND status='zaakceptowana' ORDER BY pozycja", (o["danaco_id"],)).fetchall() if o["danaco_id"] else []
    przepisy = c.execute("SELECT DISTINCT p.akt_skrot, p.numer, p.paragraf, p.surowy, a.oznaczenie, a.tytul FROM orzeczenie_przepisy p "
                         "LEFT JOIN artykuly a ON a.akt_skrot=p.akt_skrot AND a.numer=p.numer WHERE p.orzeczenie_id=? ORDER BY p.akt_skrot, CAST(p.numer AS INTEGER) LIMIT 120", (i,)).fetchall()
    cytuje = c.execute("SELECT c.cel_id, c.sygnatura_cel, c.wystapien, o2.sad_typ, o2.data_wyroku FROM orzeczenie_cytuje c LEFT JOIN orzeczenia o2 ON o2.id=c.cel_id "
                       "WHERE c.zrodlo_id=? ORDER BY c.wystapien DESC LIMIT 40", (i,)).fetchall()
    cytowane_n = c.execute("SELECT COUNT(*) FROM orzeczenie_cytuje WHERE cel_id=?", (i,)).fetchone()[0]
    cytowane = c.execute("SELECT c.zrodlo_id, o2.sygnatura, o2.sad_typ, o2.data_wyroku, c.wystapien FROM orzeczenie_cytuje c JOIN orzeczenia o2 ON o2.id=c.zrodlo_id "
                         "WHERE c.cel_id=? ORDER BY o2.data_wyroku DESC LIMIT 30", (i,)).fetchall()
    ranking = c.execute("SELECT cytowan FROM ranking_cytowan WHERE orzeczenie_id=?", (i,)).fetchone()
    klauzule = c.execute("SELECT k.id, k.numer, substr(k.tresc,1,200) AS tresc, k.branza FROM klauzula_orzeczenia ko JOIN klauzule_niedozwolone k ON k.id=ko.klauzula_id WHERE ko.orzeczenie_id=? LIMIT 50", (i,)).fetchall()
    linie = c.execute("SELECT l.id, l.tytul, l.dziedzina FROM linia_orzeczenia lo JOIN linie l ON l.id=lo.linia_id WHERE lo.sygnatura=? LIMIT 20", (o["sygnatura"],)).fetchall()
    return {"orzeczenie": {**{k: o[k] for k in o.keys() if k != "tekst"}, "sad_pelny": sad_pelny["sad_norm"] if sad_pelny else o["sad"]},
            "tekst": o["tekst"], "autotezy": [dict(a) for a in autotezy], "przepisy": [dict(x) for x in przepisy],
            "cytuje": [dict(x) for x in cytuje], "cytowane_przez": {"razem": cytowane_n, "lista": [dict(x) for x in cytowane]},
            "ranking": ranking["cytowan"] if ranking else 0, "klauzule": [dict(x) for x in klauzule], "linie": [dict(x) for x in linie]}


# komentarze, linie, klauzule
def op_komentarze(c, p):
    kodeks = (p.get("kodeks", [""])[0] or "").strip()[:20]
    numer = (p.get("numer", [""])[0] or "").strip()[:20]
    q = (p.get("q", [""])[0] or "").strip()[:200]
    strona, od = strona_z(p)
    if q:
        w = c.execute("SELECT k.id, k.kodeks, k.numer_artykulu, k.tytul_artykulu, k.autor, k.publikacja, k.rok_wydania, k.wydawnictwo, k.liczba_znakow FROM fts_komentarze f JOIN komentarze k ON k.id=f.rowid "
                      "WHERE fts_komentarze MATCH ? ORDER BY bm25(fts_komentarze) LIMIT ?", (fts_zapytanie(q), LIMIT_FTS)).fetchall()
        return {"razem": len(w), "strona": strona, "na_strone": NA_STRONE, "komentarze": [dict(x) for x in w[od:od + NA_STRONE]]}
    war, arg = [], []
    if kodeks:
        war.append("kodeks=?"); arg.append(kodeks.upper())
    if numer:
        war.append("numer_artykulu=?"); arg.append(numer)
    gdzie = ("WHERE " + " AND ".join(war)) if war else ""
    razem = c.execute(f"SELECT COUNT(*) FROM komentarze {gdzie}", arg).fetchone()[0]
    w = c.execute(f"SELECT id, kodeks, numer_artykulu, tytul_artykulu, autor, publikacja, rok_wydania, wydawnictwo, liczba_znakow FROM komentarze {gdzie} ORDER BY kodeks, CAST(numer_artykulu AS INTEGER), numer_artykulu LIMIT ? OFFSET ?", arg + [NA_STRONE, od]).fetchall()
    kodeksy = z_bufora("komentarze_kodeksy", 6 * 3600, lambda: [dict(x) for x in c.execute("SELECT kodeks, COUNT(*) AS n FROM komentarze GROUP BY kodeks ORDER BY n DESC")])
    return {"razem": razem, "strona": strona, "na_strone": NA_STRONE, "komentarze": [dict(x) for x in w], "kodeksy": kodeksy}


def op_komentarz(c, ident):
    k = c.execute("SELECT id, kodeks, numer_artykulu, tytul_artykulu, autor, publikacja, rok_wydania, wydawnictwo, stan_prawny, kompletnosc, liczba_znakow, tresc FROM komentarze WHERE id=?", (int(ident),)).fetchone()
    if not k:
        raise Blad(404, "brak_komentarza")
    return {"komentarz": dict(k)}


def op_linie(c, p):
    q = (p.get("q", [""])[0] or "").strip()[:200]
    dz = (p.get("dziedzina", [""])[0] or "").strip()[:40]
    strona, od = strona_z(p)
    if q:
        w = c.execute("SELECT l.id, l.tytul, l.autor, l.publikator, l.rok, l.dziedzina, l.zagadnienie, l.liczba_pogladow, l.liczba_cytowanych FROM fts_linie f JOIN linie l ON l.id=f.rowid WHERE fts_linie MATCH ? ORDER BY bm25(fts_linie) LIMIT ?", (fts_zapytanie(q), LIMIT_FTS)).fetchall()
        return {"razem": len(w), "strona": strona, "na_strone": NA_STRONE, "linie": [dict(x) for x in w[od:od + NA_STRONE]]}
    war, arg = [], []
    if dz:
        war.append("dziedzina=?"); arg.append(dz)
    gdzie = ("WHERE " + " AND ".join(war)) if war else ""
    razem = c.execute(f"SELECT COUNT(*) FROM linie {gdzie}", arg).fetchone()[0]
    w = c.execute(f"SELECT id, tytul, autor, publikator, rok, dziedzina, zagadnienie, liczba_pogladow, liczba_cytowanych FROM linie {gdzie} ORDER BY liczba_cytowanych DESC, tytul LIMIT ? OFFSET ?", arg + [NA_STRONE, od]).fetchall()
    dziedziny = z_bufora("linie_dziedziny", 6 * 3600, lambda: [dict(x) for x in c.execute("SELECT dziedzina, COUNT(*) AS n FROM linie GROUP BY dziedzina ORDER BY n DESC")])
    return {"razem": razem, "strona": strona, "na_strone": NA_STRONE, "linie": [dict(x) for x in w], "dziedziny": dziedziny}


def op_linia(c, ident):
    l = c.execute("SELECT id, tytul, autor, publikator, rok, status, dziedzina, zagadnienie, liczba_pogladow, liczba_cytowanych, tresc FROM linie WHERE id=?", (int(ident),)).fetchone()
    if not l:
        raise Blad(404, "brak_linii")
    orz = c.execute("SELECT lo.sygnatura, o.id, o.sad_typ, o.data_wyroku, substr(COALESCE(NULLIF(o.teza,''), o.tytul),1,200) AS teza FROM linia_orzeczenia lo "
                    "LEFT JOIN orzeczenia o ON o.sygnatura=lo.sygnatura WHERE lo.linia_id=? GROUP BY lo.sygnatura ORDER BY o.data_wyroku DESC LIMIT 100", (int(ident),)).fetchall()
    return {"linia": dict(l), "orzeczenia": [dict(x) for x in orz]}


def op_klauzule(c, p):
    q = (p.get("q", [""])[0] or "").strip()[:200]
    branza = (p.get("branza", [""])[0] or "").strip()[:60]
    strona, od = strona_z(p)
    if q:
        w = c.execute("SELECT k.id, k.numer, substr(k.tresc,1,300) AS tresc, k.data_wpisu, k.sygn_sokik, k.data_wyroku, k.branza, k.status_rejestr FROM fts_klauzule f JOIN klauzule_niedozwolone k ON k.id=f.rowid WHERE fts_klauzule MATCH ? ORDER BY bm25(fts_klauzule) LIMIT ?", (fts_zapytanie(q), LIMIT_FTS)).fetchall()
        return {"razem": len(w), "strona": strona, "na_strone": NA_STRONE, "klauzule": [dict(x) for x in w[od:od + NA_STRONE]]}
    war, arg = [], []
    if branza:
        war.append("branza=?"); arg.append(branza.upper())
    gdzie = ("WHERE " + " AND ".join(war)) if war else ""
    razem = c.execute(f"SELECT COUNT(*) FROM klauzule_niedozwolone {gdzie}", arg).fetchone()[0]
    w = c.execute(f"SELECT id, numer, substr(tresc,1,300) AS tresc, data_wpisu, sygn_sokik, data_wyroku, branza, status_rejestr FROM klauzule_niedozwolone {gdzie} ORDER BY data_wpisu DESC, id DESC LIMIT ? OFFSET ?", arg + [NA_STRONE, od]).fetchall()
    branze = z_bufora("klauzule_branze", 6 * 3600, lambda: [dict(x) for x in c.execute("SELECT branza, COUNT(*) AS n FROM klauzule_niedozwolone GROUP BY branza ORDER BY n DESC")])
    return {"razem": razem, "strona": strona, "na_strone": NA_STRONE, "klauzule": [dict(x) for x in w], "branze": branze}


def op_klauzula(c, ident):
    k = c.execute("SELECT id, numer, tresc, data_wpisu, sygn_sokik, data_wyroku, branza, sad, status_rejestr, zrodlo FROM klauzule_niedozwolone WHERE id=?", (int(ident),)).fetchone()
    if not k:
        raise Blad(404, "brak_klauzuli")
    orz = c.execute("SELECT o.id, o.sygnatura, o.sad_typ, o.data_wyroku FROM klauzula_orzeczenia ko JOIN orzeczenia o ON o.id=ko.orzeczenie_id WHERE ko.klauzula_id=? LIMIT 20", (int(ident),)).fetchall()
    return {"klauzula": dict(k), "orzeczenia": [dict(x) for x in orz]}


def op_slowniki(c, p):
    def licz():
        sady = {w[0]: w[1] for w in c.execute("SELECT sad_typ, COUNT(*) FROM orzeczenia GROUP BY sad_typ")}
        return {"sady": [{"kod": k, "nazwa": n, "n": sady.get(k, 0)} for k, n in SADY],
                "statusy_aktow": [{"kod": k, "nazwa": v} for k, v in STATUS_NAZWY.items()],
                "branze_klauzul": [dict(x) for x in c.execute("SELECT branza, COUNT(*) AS n FROM klauzule_niedozwolone GROUP BY branza ORDER BY n DESC")],
                "dziedziny_linii": [dict(x) for x in c.execute("SELECT dziedzina, COUNT(*) AS n FROM linie GROUP BY dziedzina ORDER BY n DESC")],
                "kodeksy_komentarzy": [dict(x) for x in c.execute("SELECT kodeks, COUNT(*) AS n FROM komentarze GROUP BY kodeks ORDER BY n DESC")]}
    return z_bufora("slowniki", 6 * 3600, licz)


def op_stan(c, p):
    return {"ok": True, "usluga": "danaco-lex-repo", "baza": BAZA,
            "akty": c.execute("SELECT COUNT(*) FROM akty").fetchone()[0], "bufor": len(_bufor)}


TRASY = [
    (re.compile(r"^/stan$"), lambda c, m, p: op_stan(c, p)),
    (re.compile(r"^/slowniki$"), lambda c, m, p: op_slowniki(c, p)),
    (re.compile(r"^/akty$"), lambda c, m, p: op_akty(c, p)),
    (re.compile(r"^/akty/([^/]+)$"), lambda c, m, p: op_akt(c, m.group(1))),
    (re.compile(r"^/akty/([^/]+)/([^/]+)$"), lambda c, m, p: op_jednostka(c, m.group(1), m.group(2))),
    (re.compile(r"^/orzeczenia$"), lambda c, m, p: op_orzeczenia(c, p)),
    (re.compile(r"^/orzeczenia/(\d+)$"), lambda c, m, p: op_orzeczenie(c, m.group(1))),
    (re.compile(r"^/komentarze$"), lambda c, m, p: op_komentarze(c, p)),
    (re.compile(r"^/komentarze/(\d+)$"), lambda c, m, p: op_komentarz(c, m.group(1))),
    (re.compile(r"^/linie$"), lambda c, m, p: op_linie(c, p)),
    (re.compile(r"^/linie/(\d+)$"), lambda c, m, p: op_linia(c, m.group(1))),
    (re.compile(r"^/klauzule$"), lambda c, m, p: op_klauzule(c, p)),
    (re.compile(r"^/klauzule/(\d+)$"), lambda c, m, p: op_klauzula(c, m.group(1))),
]


class Uchwyt(BaseHTTPRequestHandler):
    server_version = "danaco-lex-repo/1.0"

    def log_message(self, fmt, *args):  # noqa: D102
        pass

    def _odpowiedz(self, status, dane):
        tresc = json.dumps(dane, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(tresc)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(tresc)

    def do_GET(self):  # noqa: N802
        u = urlsplit(self.path)
        if u.path != "/stan" and (not SEKRET or not hmac.compare_digest(self.headers.get("X-Lex-Sekret", ""), SEKRET)):
            self._odpowiedz(403, {"ok": False, "kod": "obce_zrodlo"})
            return
        p = parse_qs(u.query)
        for wzor, op in TRASY:
            m = wzor.match(u.path)
            if not m:
                continue
            t0 = time.time()
            try:
                wynik = op(polacz(), m, p)
                wynik["czas_ms"] = int((time.time() - t0) * 1000)
                self._odpowiedz(200, wynik)
            except Blad as b:
                self._odpowiedz(b.status, {"ok": False, "kod": b.kod})
            except sqlite3.OperationalError as b:
                print("sqlite:", u.path, repr(b)[:200], flush=True)
                self._odpowiedz(503, {"ok": False, "kod": "baza_zajeta"})
            except Exception as b:  # noqa: BLE001
                print("blad:", u.path, repr(b)[:200], flush=True)
                self._odpowiedz(500, {"ok": False, "kod": "blad_uslugi"})
            return
        self._odpowiedz(404, {"ok": False, "kod": "brak_trasy"})


def main():
    if not SEKRET:
        raise SystemExit("LEX_REPO_SEKRET nie jest ustawiony")
    serwer = ThreadingHTTPServer((ADRES, PORT), Uchwyt)
    print(f"danaco-lex-repo nasluchuje na {ADRES}:{PORT}, baza {BAZA} (tylko odczyt)", flush=True)
    threading.Thread(target=lambda: (liczby_jednostek(polacz()), op_slowniki(polacz(), {})), daemon=True, name="rozgrzewka").start()
    serwer.serve_forever()


if __name__ == "__main__":
    main()
