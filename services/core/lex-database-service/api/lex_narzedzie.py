#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Narzędzie wyszukiwania z parametrami — warstwa dodana do API LEX (05.09.2026).

Moduł jest DODATKIEM: nie zmienia żadnej istniejącej trasy `api_lex.py`.
Obsługuje trzy nowe trasy, wołane z `_obsluz()`:

  POST /narzedzie_szukaj  — jeden punkt: `zbiory[]` + komplet filtrów + limit
                            na zbiór + `od`; zwraca `trafienia`,
                            `liczba_wszystkich` (osobno od liczby zwróconych),
                            `fasety`, `identyfikator_stabilny` w każdym rekordzie
                            i pełne treści bez ucinania.
  POST /akt_spis          — spis jednostek aktu w kolejności redakcyjnej
                            (`artykuly.pozycja`), z oknem ±promien wokół jednostki.
  POST /akt_nawigacja     — jednostka poprzednia i następna w obrębie aktu.

Dokument wiążący: /srv/danaco/konsolidacja-lex/plan/SPEC-WYSZUKIWARKA.md
Kontrakt:         /srv/danaco/konsolidacja-lex/wyszukiwarka-analityczna/kontrakt.json

Reguły, których moduł pilnuje:
  • kolejność jednostek aktu bierze się z `artykuly.pozycja` (kolejność
    redakcyjna, 100 % wypełnienia, indeks `ix_art_akt_poz`), a klucz jednostki
    z `COALESCE(numer_kanon, numer)` — nigdy z tekstu numeru;
  • serwer nie ucina treści: `tresc_pelna` niesie całość, a gdy budżet znaków
    nie pozwala, rekord dostaje `calosc: false` i liczbę znaków w bazie;
  • `zakres_liczby` i `zakres_faset` są obowiązkowe i uczciwe: `"baza"` znaczy
    policzone na całej bazie, `"okno"` — na oknie kandydatów.
"""
from __future__ import annotations

import re
import sqlite3
import time
import unicodedata

import lex_nazwy

# ── słowniki repozytoriów ────────────────────────────────────────────────
REPOZYTORIA = ("przepisy", "orzecznictwo", "komentarze", "linie")

# tabela bazowa + tabela FTS + kolumna klucza — jedno źródło dla liczenia,
# faset i dociągania treści
_TABELE = {
    "przepisy":    ("artykuly", "fts_artykuly"),
    "orzecznictwo": ("orzeczenia", "fts_orzeczenia"),
    "komentarze":  ("komentarze", "fts_komentarze"),
    "linie":       ("linie", "fts_linie"),
}

# pola filtrów dopuszczone w danym repozytorium (§ 5.3 kontraktu); filtr
# podany dla repozytorium, które go nie zna, jest błędem wejścia — nie ciszą
_FILTRY_REPO = {
    "przepisy":    ("akt", "dziedzina", "status"),
    "orzecznictwo": ("sad", "sad_typ", "rodzaj", "dziedzina", "status",
                     "data_od", "data_do"),
    "komentarze":  ("akt", "autor", "wydawnictwo", "rok"),
    "linie":       ("dziedzina", "status", "rok"),
}
_POLA_FILTROW = ("akt", "sad", "sad_typ", "rodzaj", "dziedzina", "status",
                 "autor", "wydawnictwo", "rok", "data_od", "data_do")

# fasety liczone dla repozytorium (§ 5.4 kontraktu)
_FASETY_REPO = {
    "przepisy":    ("akt", "dziedzina", "status"),
    "orzecznictwo": ("sad_typ", "rodzaj", "dziedzina", "rok"),
    "komentarze":  ("akt", "autor", "rok", "wydawnictwo"),
    "linie":       ("dziedzina", "status", "rok"),
}

# nazwy sekcji pakietu w silniku (lex_query.LexNavigator._TYPY_PAKIETU)
_TYP_SILNIKA = {"przepisy": "artykul", "orzecznictwo": "orzeczenie",
                "komentarze": "komentarz", "linie": "linia"}
_LIMIT_SILNIKA = {"przepisy": "przepisy", "orzecznictwo": "orzeczenia",
                  "komentarze": "komentarze", "linie": "linie"}

SORTOWANIA = ("trafnosc", "data_malejaco", "data_rosnaco", "kolejnosc_w_akcie")

# Budżety. Skan bazy pod liczbę i fasety jest przerywany po `BUDZET_SKANU_MS`
# — wtedy odpowiedź schodzi na zakres „okno" i mówi o tym wprost, zamiast
# kazać modelowi czekać 87 s (zmierzone: fraza „umowa" + sad_typ=SN).
PROG_SKANU = 12000          # ile trafień FTS wolno przeskanować pod fasety
BUDZET_SKANU_MS = 1200      # twardy limit czasu skanu (przerwanie zapytania)
MAKS_ZNAKOW_REKORD = 200000  # sufit treści na jeden rekord
BUDZET_ZNAKOW = 600000      # sufit treści na całą odpowiedź
MAKS_LIMIT = 50
MAKS_OD = 1000
NADMIAR_OKNA = 8            # ile kandydatów na jedną pozycję strony przy filtrze
MAKS_OKNA = 300          # zgodnie z DANACO_LEX_MAKS_KANDYDATOW w api_lex.py

_ETYKIETY_SADU = {
    "sn": "Sąd Najwyższy", "sa": "sąd apelacyjny", "so": "sąd okręgowy",
    "sr": "sąd rejonowy", "nsa": "Naczelny Sąd Administracyjny",
    "wsa": "wojewódzki sąd administracyjny", "tk": "Trybunał Konstytucyjny",
    "ts": "Trybunał Sprawiedliwości UE", "sd": "sąd dyscyplinarny",
    "ka": "Krajowa Administracja Skarbowa", "interpretacja":
    "interpretacja podatkowa", "powszechny": "sąd powszechny",
}

_RE_TOKEN = re.compile(r"[\wąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+", re.UNICODE)
_RE_INDEKS = re.compile(r"^(\d+)\^(\d+)$")
_GORNE = {"¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5",
          "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9", "⁰": "0"}


class BladNarzedzia(ValueError):
    """Błąd wejścia narzędzia — API odsyła go jako 400 z treścią po polsku."""


class _Cierpliwosc:
    """Na czas trasy narzędzia podnosi `busy_timeout` do 120 s i przywraca
    wartość silnika (5 s). Baza ma trzech pisarzy (wektoryzacja, odsiew,
    wersjonowanie) — przy 5 s odczyt bywa odrzucany jako „database is locked",
    a narzędzie ma czekać, nie kłamać brakiem trafień. Poza trasą zachowanie
    pozostałych tras jest dokładnie takie jak przed zmianą."""

    __slots__ = ("con",)

    def __init__(self, con):
        self.con = con

    def __enter__(self):
        self.con.execute("PRAGMA busy_timeout=120000")
        return self.con

    def __exit__(self, *wyjatek):
        try:
            self.con.set_progress_handler(None, 0)
            self.con.execute("PRAGMA busy_timeout=5000")
        except sqlite3.Error:
            pass
        return False


# ── pomocnicze: normalizacja ─────────────────────────────────────────────
def _bez_diakrytykow(tekst: str) -> str:
    return "".join(z for z in unicodedata.normalize("NFKD", tekst)
                   if not unicodedata.combining(z))


def _norm(wartosc) -> str:
    return str(wartosc or "").strip().casefold()


def _norm_dziedzina(wartosc) -> str:
    tekst = _bez_diakrytykow(str(wartosc or "")).strip().casefold()
    tekst = re.sub(r"[\s_]+", "-", tekst).strip("-")
    return tekst


def _norm_rodzaj(wartosc) -> str:
    czlon = str(wartosc or "").strip().casefold().split()
    if not czlon:
        return ""
    return _bez_diakrytykow(czlon[0])


def _norm_rok(wartosc) -> str:
    tekst = str(wartosc or "").strip()
    return tekst[:4] if len(tekst) >= 4 and tekst[:4].isdigit() else ""


def numer_norm(numer, numer_kanon) -> str:
    """Klucz jednostki: `numer_kanon` gdy jest, `numer` dopiero potem.
    To jedyny dopuszczalny klucz — `numer` sam w sobie myli art. 22¹
    (`numer='221'`, `numer_kanon='22^1'`) z art. 221 (`numer='221'`)."""
    kanon = str(numer_kanon or "").strip()
    return kanon if kanon else str(numer or "").strip()


def slug_jednostki(numer, numer_kanon) -> str:
    """`art-385-1` dla art. 385¹, `art-446a` dla art. 446a, `art-124`
    dla art. 124. Nigdy `art-3851` — to inny przepis."""
    klucz = numer_norm(numer, numer_kanon)
    if not klucz:
        return ""
    dopas = _RE_INDEKS.match(klucz)
    if dopas:
        return f"art-{dopas.group(1)}-{dopas.group(2)}"
    return "art-" + re.sub(r"[^0-9a-ząćęłńóśźż]+", "-",
                           klucz.casefold()).strip("-")


def norm_jednostka_wejscie(surowa: str) -> str:
    """Postać jednostki podana przez klienta → klucz kanoniczny.
    Przyjmuje: `385`, `art. 385`, `385^1`, `385(1)`, `385¹`, `art-385-1`."""
    tekst = str(surowa or "").strip()
    for znak, cyfra in _GORNE.items():
        tekst = tekst.replace(znak, "^" + cyfra)
    tekst = re.sub(r"^art\.?\s*", "", tekst, flags=re.IGNORECASE)
    tekst = re.sub(r"^art-", "", tekst, flags=re.IGNORECASE)
    tekst = tekst.replace("§", " ").strip()
    dopas = re.match(r"^(\d+)\s*[\^\-\(\s]\s*(\d+)\)?$", tekst)
    if dopas:
        return f"{dopas.group(1)}^{dopas.group(2)}"
    return tekst


def fraza_fts(fraza: str) -> str:
    """Ta sama normalizacja, co w warstwie dokładnej silnika: tokeny słowne
    w cudzysłowie, złączone AND. Zwracana w odpowiedzi jako
    `zapytanie_wykonane.fts`, żeby kontrola SQL użyła DOKŁADNIE tego łańcucha."""
    tokeny = _RE_TOKEN.findall(fraza.lower())
    if not tokeny:
        return '""'
    return " AND ".join(f'"{t}"' for t in tokeny)


# ── wejście: filtry ──────────────────────────────────────────────────────
def _lista(dane: dict, pole: str):
    wartosc = dane.get(pole)
    if wartosc is None:
        return None
    if isinstance(wartosc, (int, float)) and not isinstance(wartosc, bool):
        wartosc = [str(int(wartosc))]
    elif isinstance(wartosc, str):
        wartosc = wartosc.split(",")
    if not isinstance(wartosc, (list, tuple)):
        raise BladNarzedzia(f"filtr '{pole}': tekst albo lista tekstów")
    pozycje = []
    for c in wartosc:
        if isinstance(c, (int, float)) and not isinstance(c, bool):
            c = str(int(c))
        if not isinstance(c, str):
            raise BladNarzedzia(f"filtr '{pole}': wyłącznie teksty")
        c = c.strip()
        if not c:
            continue
        if len(c) > 60:
            raise BladNarzedzia(f"filtr '{pole}': pozycja dłuższa niż 60 znaków")
        pozycje.append(c)
    if not pozycje:
        return None
    if len(pozycje) > 20:
        raise BladNarzedzia(f"filtr '{pole}': najwyżej 20 pozycji")
    return tuple(pozycje)


def _data(dane: dict, pole: str):
    surowa = dane.get(pole)
    if surowa is None:
        return None
    tekst = str(surowa).strip()
    if re.fullmatch(r"\d{4}", tekst):
        return tekst + ("-01-01" if pole.endswith("_od") else "-12-31")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", tekst):
        raise BladNarzedzia(f"filtr '{pole}': wymagana postać RRRR-MM-DD "
                            "albo sam rok")
    return tekst


class Filtry:
    """Filtry wspólne dla czterech repozytoriów. Rekord bez wartości w polu,
    po którym filtrujemy, NIE przechodzi — brak w bazie nie może liczyć się
    jako trafienie (ta sama zasada, co w `Filtry` z `api_lex.py`)."""

    def __init__(self, dane: dict, aliasy_aktow: dict):
        if dane is None:
            dane = {}
        if not isinstance(dane, dict):
            raise BladNarzedzia("pole 'filtry' musi być obiektem")
        obce = set(dane) - set(_POLA_FILTROW)
        if obce:
            raise BladNarzedzia("nieznane filtry: " + ", ".join(sorted(obce))
                                + "; dozwolone: " + ", ".join(_POLA_FILTROW))
        surowy_akt = _lista(dane, "akt")
        self.akt = (tuple(sorted({aliasy_aktow.get(_norm(a), _norm(a))
                                  for a in surowy_akt})) if surowy_akt else None)
        self.sad = tuple(_norm(x) for x in _lista(dane, "sad")) \
            if _lista(dane, "sad") else None
        self.sad_typ = tuple(_norm(x) for x in _lista(dane, "sad_typ")) \
            if _lista(dane, "sad_typ") else None
        surowy_rodzaj = _lista(dane, "rodzaj")
        self.rodzaj = tuple({_norm_rodzaj(x) for x in surowy_rodzaj} - {""}) \
            if surowy_rodzaj else None
        surowa_dz = _lista(dane, "dziedzina")
        self.dziedzina = tuple({_norm_dziedzina(x) for x in surowa_dz} - {""}) \
            if surowa_dz else None
        self.status = tuple(_norm(x) for x in _lista(dane, "status")) \
            if _lista(dane, "status") else None
        self.autor = tuple(_norm(x) for x in _lista(dane, "autor")) \
            if _lista(dane, "autor") else None
        self.wydawnictwo = tuple(_norm(x) for x in _lista(dane, "wydawnictwo")) \
            if _lista(dane, "wydawnictwo") else None
        self.rok = tuple(_norm_rok(x) for x in _lista(dane, "rok")) \
            if _lista(dane, "rok") else None
        self.data_od = _data(dane, "data_od")
        self.data_do = _data(dane, "data_do")
        if self.data_od and self.data_do and self.data_od > self.data_do:
            raise BladNarzedzia("filtr 'data_od' jest późniejszy niż 'data_do'")
        self.podane = tuple(p for p in _POLA_FILTROW if dane.get(p) is not None)

    def aktywne(self, repo: str) -> bool:
        return any(p in _FILTRY_REPO[repo] for p in self.podane)

    def obce_dla(self, repo: str) -> tuple:
        return tuple(p for p in self.podane if p not in _FILTRY_REPO[repo])

    def przepuszcza(self, repo: str, r: dict) -> bool:
        """Rekord (już wzbogacony z bazy) wobec filtrów właściwych dla repo."""
        if repo == "przepisy":
            if self.akt and _norm(r.get("akt_skrot")) not in self.akt:
                return False
            if self.dziedzina and _norm_dziedzina(
                    r.get("akt_dziedzina")) not in self.dziedzina:
                return False
            if self.status and _norm(r.get("akt_status")) not in self.status:
                return False
            return True
        if repo == "orzecznictwo":
            if self.sad_typ and _norm(r.get("sad_typ")) not in self.sad_typ:
                return False
            if self.sad and not any(
                    s and s in _norm(r.get("sad")) for s in self.sad):
                return False
            if self.rodzaj and _norm_rodzaj(r.get("rodzaj")) not in self.rodzaj:
                return False
            if self.dziedzina and _norm_dziedzina(
                    r.get("dziedzina")) not in self.dziedzina:
                return False
            if self.status and _norm(r.get("status")) not in self.status:
                return False
            if self.data_od or self.data_do:
                data = str(r.get("data_wyroku") or "").strip()[:10]
                if len(data) < 10:
                    return False
                if self.data_od and data < self.data_od:
                    return False
                if self.data_do and data > self.data_do:
                    return False
            return True
        if repo == "komentarze":
            if self.akt and _norm(r.get("kodeks")) not in self.akt:
                return False
            if self.autor and not any(
                    a and a in _norm(r.get("autor")) for a in self.autor):
                return False
            if self.wydawnictwo and _norm(
                    r.get("wydawnictwo")) not in self.wydawnictwo:
                return False
            if self.rok and _norm_rok(r.get("rok_wydania")) not in self.rok:
                return False
            return True
        # linie
        if self.dziedzina and _norm_dziedzina(
                r.get("dziedzina")) not in self.dziedzina:
            return False
        if self.status and _norm(r.get("status")) not in self.status:
            return False
        if self.rok and _norm_rok(r.get("rok")) not in self.rok:
            return False
        return True

    def opis(self) -> dict:
        return {"akt": list(self.akt) if self.akt else None,
                "sad": list(self.sad) if self.sad else None,
                "sad_typ": list(self.sad_typ) if self.sad_typ else None,
                "rodzaj": list(self.rodzaj) if self.rodzaj else None,
                "dziedzina": list(self.dziedzina) if self.dziedzina else None,
                "status": list(self.status) if self.status else None,
                "autor": list(self.autor) if self.autor else None,
                "wydawnictwo": (list(self.wydawnictwo)
                                if self.wydawnictwo else None),
                "rok": list(self.rok) if self.rok else None,
                "data_od": self.data_od, "data_do": self.data_do}


# ── dociąganie rekordów z bazy ───────────────────────────────────────────
_SQL_DOCIAG = {
    "przepisy": (
        "SELECT a.id, a.akt_skrot, a.numer, a.numer_kanon, a.oznaczenie, "
        "a.tytul, a.pozycja, length(a.tekst) znakow, substr(a.tekst,1,?) tresc, "
        "k.nazwa akt_nazwa, k.status akt_status, k.dziedzina akt_dziedzina, "
        "k.publikator, k.wejscie_w_zycie, k.wersja_od "
        "FROM artykuly a LEFT JOIN akty k ON k.skrot = a.akt_skrot "
        "WHERE a.id IN ({W})"),
    "orzecznictwo": (
        "SELECT id, sygnatura, sad, sad_typ, dziedzina, rodzaj, data_wyroku, "
        "lex_nr, status, tytul, tekst_znakow, zrodlo, zrodlo_ref, "
        "length(teza) znakow, substr(teza,1,?) tresc "
        "FROM orzeczenia WHERE id IN ({W})"),
    "komentarze": (
        "SELECT id, kodeks, numer_artykulu, tytul_artykulu, autor, publikacja, "
        "rok_wydania, wydawnictwo, stan_prawny, kompletnosc, "
        "length(tresc) znakow, substr(tresc,1,?) tresc "
        "FROM komentarze WHERE id IN ({W})"),
    "linie": (
        "SELECT id, tytul, autor, publikator, rok, status, dziedzina, "
        "zagadnienie, liczba_pogladow, liczba_cytowanych, "
        "length(tresc) znakow, substr(tresc,1,?) tresc "
        "FROM linie WHERE id IN ({W})"),
}


def _dociagnij(con, repo: str, rekordy: list, maks_znakow: int) -> None:
    """Uzupełnia rekordy z silnika o pola z bazy: metrykę filtrów, fasety
    i PEŁNĄ treść. Jedno zapytanie na partię, po kluczu głównym."""
    ident = [r.get("id") for r in rekordy
             if isinstance(r, dict) and isinstance(r.get("id"), int)]
    if not ident:
        return
    sql = _SQL_DOCIAG[repo]
    wiersze = []
    for i in range(0, len(ident), 400):
        kawalek = ident[i:i + 400]
        znaki = ",".join("?" * len(kawalek))
        wiersze.extend(con.execute(sql.replace("{W}", znaki),
                                   [maks_znakow] + kawalek).fetchall())
    po_id = {w["id"]: dict(w) for w in wiersze}
    for r in rekordy:
        w = po_id.get(r.get("id"))
        if not w:
            continue
        znakow = w.pop("znakow", None) or 0
        tresc = w.pop("tresc", None)
        for k, v in w.items():
            if k != "id":
                r[k] = v
        r["tresc_pelna"] = tresc
        r["znakow_calosci"] = znakow
        r["znakow_przekazanych"] = len(tresc or "")
        # Pusta kolumna w bazie to NIE jest ucięcie treści: `calosc` mówi
        # „nic nie obcięto", a `brak_tresci_w_bazie` — „w bazie tego nie ma".
        # Zlanie tych dwóch stanów kazałoby modelowi zgłaszać niepełny
        # materiał przy każdym orzeczeniu bez tezy (91 % zbioru).
        r["calosc"] = bool(znakow == 0 or (tresc is not None
                                           and len(tresc) >= znakow))
        r["brak_tresci_w_bazie"] = bool(znakow == 0)


def _teza_zastepcza(con, rekordy: list) -> None:
    """Orzeczenie bez tezy własnej dostaje autotezę WYŁĄCZNIE ze statusem
    `zaakceptowana` (surowe autotezy nie są tezą — ustalenie kontraktu, § 8.4).
    Pole `teza_zrodlo` mówi wprost, skąd teza pochodzi."""
    for r in rekordy:
        r["teza_zrodlo"] = ("teza_wlasna"
                            if (r.get("tresc_pelna") or "").strip() else None)
    braki = [r for r in rekordy
             if not (r.get("tresc_pelna") or "").strip()]
    if not braki:
        return
    ident = [r["id"] for r in braki if isinstance(r.get("id"), int)]
    if not ident:
        return
    znaki = ",".join("?" * len(ident))
    wiersze = con.execute(
        "SELECT danaco_id, teza FROM autotezy_ai WHERE status='zaakceptowana' "
        f"AND danaco_id IN (SELECT danaco_id FROM orzeczenia WHERE id IN ({znaki}))",
        ident).fetchall()
    if not wiersze:
        for r in braki:
            r["teza_zrodlo"] = None
        return
    po_danaco = {w["danaco_id"]: w["teza"] for w in wiersze}
    mapa = {w["id"]: w["danaco_id"] for w in con.execute(
        f"SELECT id, danaco_id FROM orzeczenia WHERE id IN ({znaki})",
        ident).fetchall()}
    for r in braki:
        teza = po_danaco.get(mapa.get(r.get("id")))
        if teza:
            r["tresc_pelna"] = teza
            r["znakow_calosci"] = len(teza)
            r["znakow_przekazanych"] = len(teza)
            r["calosc"] = True
            r["teza_zrodlo"] = "autoteza_zaakceptowana"
        else:
            r["teza_zrodlo"] = None


def _fragmenty(con, repo: str, rekordy: list, maks: int) -> None:
    """Fragmenty dokumentu WYBRANE POD KĄTEM ZAPYTANIA — nie początek pliku.
    Silnik zwraca w rekordzie `chunk` = fragment, który dopasował się
    znaczeniowo; tu dokładamy jego treść z tabeli źródłowej po offsetach."""
    tabela = _TABELE[repo][0]
    kolumna = {"przepisy": "tekst", "orzecznictwo": "tekst",
               "komentarze": "tresc", "linie": "tresc"}[repo]
    for r in rekordy:
        chunk = r.get("chunk")
        if not isinstance(chunk, dict):
            continue
        od, do = chunk.get("od"), chunk.get("do")
        if not isinstance(od, int) or not isinstance(do, int) or do <= od:
            continue
        dlugosc = min(do - od, maks)
        try:
            wiersz = con.execute(
                f"SELECT substr({kolumna}, ?+1, ?) FROM {tabela} WHERE id=?",
                (od, dlugosc, r.get("id"))).fetchone()
        except sqlite3.Error:
            continue
        if wiersz and wiersz[0]:
            r["fragmenty"] = [{"nr": chunk.get("nr"), "od": od, "do": do,
                               "tekst": wiersz[0],
                               "dobrany": "podobienstwo_do_zapytania"}]


# ── struktura jednostki redakcyjnej ──────────────────────────────────────
_RE_PARAGRAF = re.compile(r"^\s*§\s*(\d+[a-ząćęłńóśźż]*)\.?\s*(.*)$")
_RE_USTEP = re.compile(r"^\s*(\d+[a-ząćęłńóśźż]*)\.\s+(.*)$")
_RE_PUNKT = re.compile(r"^\s*(\d+[a-ząćęłńóśźż]*)\)\s*(.*)$")
_RE_LITERA = re.compile(r"^\s*([a-ząćęłńóśźż]{1,2})\)\s*(.*)$")


def struktura_jednostki(tekst: str) -> list:
    """Rozbiór jednostki na elementy redakcyjne BEZ utraty znaku: złączenie
    pola `wiersz` wszystkich elementów przez '\\n' odtwarza tekst dokładnie.
    Dzięki temu klient pokazuje hierarchię (§, ustęp, punkt, litera), a nie
    jeden akapit — i nie ryzykuje przekłamania treści."""
    if not tekst:
        return []
    elementy = []
    for wiersz in tekst.split("\n"):
        goly = wiersz.strip()
        poziom, oznaczenie, tresc = "akapit", None, goly
        if not goly:
            poziom = "odstep"
        elif _RE_PARAGRAF.match(wiersz):
            d = _RE_PARAGRAF.match(wiersz)
            poziom, oznaczenie, tresc = "paragraf", f"§ {d.group(1)}", d.group(2)
        elif _RE_LITERA.match(wiersz):
            d = _RE_LITERA.match(wiersz)
            poziom, oznaczenie, tresc = "litera", f"{d.group(1)})", d.group(2)
        elif _RE_PUNKT.match(wiersz):
            d = _RE_PUNKT.match(wiersz)
            poziom, oznaczenie, tresc = "punkt", f"{d.group(1)})", d.group(2)
        elif _RE_USTEP.match(wiersz):
            d = _RE_USTEP.match(wiersz)
            poziom, oznaczenie, tresc = "ustep", f"{d.group(1)}.", d.group(2)
        elementy.append({"poziom": poziom, "oznaczenie": oznaczenie,
                         "tekst": tresc, "wiersz": wiersz})
    return elementy


# ── identyfikator stabilny ───────────────────────────────────────────────
def identyfikator(repo: str, r: dict) -> str | None:
    """Postać z § 4.1 kontraktu. Dla przepisu kluczem jest para
    (skrót aktu, numer kanoniczny) — `artykuly.id` nie jest stabilny,
    bo bieg wersjonowania dokłada wiersze."""
    if repo == "przepisy":
        akt = (r.get("akt_skrot") or "").strip()
        klucz = numer_norm(r.get("numer"), r.get("numer_kanon"))
        return f"przepis:{akt}:{klucz}" if akt and klucz else None
    ident = r.get("id")
    if not isinstance(ident, int):
        return None
    return {"orzecznictwo": "orzeczenie", "komentarze": "komentarz",
            "linie": "linia"}[repo] + f":{ident}"


# ── fasety ───────────────────────────────────────────────────────────────
def _wartosc_fasety(repo: str, pole: str, r: dict):
    if pole == "akt":
        return (r.get("akt_skrot") if repo == "przepisy"
                else r.get("kodeks")) or None
    if pole == "rok":
        if repo == "orzecznictwo":
            return _norm_rok(r.get("data_wyroku")) or None
        if repo == "komentarze":
            return _norm_rok(r.get("rok_wydania")) or None
        return _norm_rok(r.get("rok")) or None
    if pole == "status":
        return (r.get("akt_status") if repo == "przepisy"
                else r.get("status")) or None
    if pole == "dziedzina":
        return (r.get("akt_dziedzina") if repo == "przepisy"
                else r.get("dziedzina")) or None
    return r.get(pole) or None


def _etykieta(pole: str, wartosc: str, nazwy_aktow: dict) -> str:
    if pole == "akt":
        return nazwy_aktow.get(wartosc, wartosc)
    if pole == "sad_typ":
        return _ETYKIETY_SADU.get(_norm(wartosc), wartosc)
    return str(wartosc)


def fasety(repo: str, rekordy: list, nazwy_aktow: dict) -> dict:
    """Rozkład trafień po polach właściwych repozytorium. Pozycja
    `{wartosc: null, etykieta: 'bez wskazania'}` dokładana, gdy rekordów bez
    wartości jest więcej niż 10 % — inaczej model zawęża filtrem i traci
    większość materiału (`akty.dziedzina` wypełniona w 0,8 % wierszy)."""
    wynik = {}
    ile = len(rekordy)
    for pole in _FASETY_REPO[repo]:
        licznik, puste = {}, 0
        for r in rekordy:
            wartosc = _wartosc_fasety(repo, pole, r)
            if wartosc is None or str(wartosc).strip() == "":
                puste += 1
                continue
            klucz = str(wartosc).strip()
            licznik[klucz] = licznik.get(klucz, 0) + 1
        pozycje = [{"wartosc": w, "etykieta": _etykieta(pole, w, nazwy_aktow),
                    "liczba": n}
                   for w, n in sorted(licznik.items(),
                                      key=lambda x: (-x[1], x[0]))[:40]]
        if ile and puste > ile * 0.10:
            pozycje.append({"wartosc": None, "etykieta": "bez wskazania",
                            "liczba": puste})
        wynik[pole] = pozycje
    return wynik


# ── liczba w bazie i fasety z bazy ───────────────────────────────────────
_SQL_SKAN = {
    "przepisy": ("SELECT a.akt_skrot, k.dziedzina akt_dziedzina, "
                 "k.status akt_status FROM fts_artykuly f "
                 "JOIN artykuly a ON a.id=f.rowid "
                 "LEFT JOIN akty k ON k.skrot=a.akt_skrot "
                 "WHERE f.fts_artykuly MATCH ?"),
    "orzecznictwo": ("SELECT b.sad, b.sad_typ, b.rodzaj, b.dziedzina, b.status, "
                     "b.data_wyroku FROM fts_orzeczenia f "
                     "JOIN orzeczenia b ON b.id=f.rowid "
                     "WHERE f.fts_orzeczenia MATCH ?"),
    "komentarze": ("SELECT b.kodeks, b.autor, b.rok_wydania, b.wydawnictwo "
                   "FROM fts_komentarze f JOIN komentarze b ON b.id=f.rowid "
                   "WHERE f.fts_komentarze MATCH ?"),
    "linie": ("SELECT b.dziedzina, b.status, b.rok FROM fts_linie f "
              "JOIN linie b ON b.id=f.rowid WHERE f.fts_linie MATCH ?"),
}


def _z_budzetem(con, budzet_ms: int):
    """Przerwanie zapytania po budżecie czasu — bez tego skan szerokiej frazy
    z filtrem trwa 87 s (pomiar: „umowa" + sad_typ=SN, 415 629 trafień FTS)."""
    koniec = time.monotonic() + budzet_ms / 1000.0

    def straznik():
        return 1 if time.monotonic() > koniec else 0
    con.set_progress_handler(straznik, 20000)


def liczba_i_fasety_z_bazy(con, repo: str, fts: str, filtry: Filtry,
                           nazwy_aktow: dict, prog: int, budzet_ms: int):
    """(liczba, zakres, fasety, powod) — `zakres` = 'baza' albo 'okno'.
    Zwraca `None` w miejscu liczby/faset, gdy skan nie zmieścił się
    w progu albo w budżecie czasu; wołający schodzi wtedy na okno."""
    tabela_fts = _TABELE[repo][1]
    try:
        surowa = con.execute(
            f"SELECT count(*) FROM {tabela_fts} WHERE {tabela_fts} MATCH ?",
            (fts,)).fetchone()[0]
    except sqlite3.Error:
        return None, "okno", None, {"powod": "blad_fts"}
    if surowa > prog:
        return (surowa if not filtry.aktywne(repo) else None), \
            ("baza" if not filtry.aktywne(repo) else "okno"), None, \
            {"powod": f"trafien_fts_ponad_prog_{prog}",
             "trafien_zapytania_w_bazie": surowa}
    try:
        _z_budzetem(con, budzet_ms)
        wiersze = con.execute(_SQL_SKAN[repo], (fts,)).fetchall()
    except sqlite3.Error:
        return (surowa if not filtry.aktywne(repo) else None), \
            ("baza" if not filtry.aktywne(repo) else "okno"), None, \
            {"powod": f"budzet_czasu_{budzet_ms}ms",
             "trafien_zapytania_w_bazie": surowa}
    finally:
        con.set_progress_handler(None, 0)
    rekordy = [dict(w) for w in wiersze]
    przeszly = [r for r in rekordy if filtry.przepuszcza(repo, r)]
    return len(przeszly), "baza", fasety(repo, przeszly, nazwy_aktow), None


# ── nazwy i aliasy aktów ─────────────────────────────────────────────────
def _mapa_aktow(con, skroty) -> dict:
    skroty = [s for s in {str(s or "").strip() for s in skroty} if s]
    if not skroty:
        return {}
    znaki = ",".join("?" * len(skroty))
    return {w[0]: (w[1] or w[0]) for w in con.execute(
        f"SELECT skrot, nazwa FROM akty WHERE skrot IN ({znaki})", skroty)}


def _aliasy_aktow(con) -> dict:
    try:
        return {_norm(w[0]): w[1] for w in
                con.execute("SELECT alias, skrot FROM akty_aliasy")}
    except sqlite3.Error:
        return {}


# ── trasa /narzedzie_szukaj ──────────────────────────────────────────────
def narzedzie_szukaj(nawig, dane: dict) -> dict:
    start = time.monotonic()
    if not isinstance(dane, dict):
        raise BladNarzedzia("ciało żądania musi być obiektem JSON")
    zapytanie = str(dane.get("zapytanie") or "").strip()
    if not zapytanie:
        raise BladNarzedzia("wymagane pole: zapytanie")
    if len(zapytanie) > 2000:
        raise BladNarzedzia("pole 'zapytanie': najwyżej 2000 znaków")

    zbiory = dane.get("zbiory") or list(REPOZYTORIA)
    if isinstance(zbiory, str):
        zbiory = [zbiory]
    if not isinstance(zbiory, (list, tuple)) or not 1 <= len(zbiory) <= 4:
        raise BladNarzedzia("pole 'zbiory': lista 1..4 pozycji z: "
                            + ", ".join(REPOZYTORIA))
    zbiory = tuple(dict.fromkeys(str(z).strip().lower() for z in zbiory))
    obce = [z for z in zbiory if z not in REPOZYTORIA]
    if obce:
        raise BladNarzedzia("nieznane zbiory: " + ", ".join(obce)
                            + "; dozwolone: " + ", ".join(REPOZYTORIA))

    limit = int(dane.get("limit") or 12)
    if not 1 <= limit <= MAKS_LIMIT:
        raise BladNarzedzia(f"pole 'limit': liczba 1..{MAKS_LIMIT}")
    od = int(dane.get("od") or 0)
    if not 0 <= od <= MAKS_OD:
        raise BladNarzedzia(f"pole 'od': liczba 0..{MAKS_OD}")
    sortowanie = str(dane.get("sortowanie") or "trafnosc").strip().lower()
    if sortowanie not in SORTOWANIA:
        raise BladNarzedzia("pole 'sortowanie': jedno z "
                            + ", ".join(SORTOWANIA))
    if sortowanie == "kolejnosc_w_akcie" and set(zbiory) - {"przepisy"}:
        raise BladNarzedzia("sortowanie 'kolejnosc_w_akcie' dotyczy wyłącznie "
                            "zbioru 'przepisy'")
    pelna_tresc = dane.get("tresc_pelna", True) is not False
    prog = int(dane.get("prog_skanu") or PROG_SKANU)
    budzet_ms = int(dane.get("budzet_skanu_ms") or BUDZET_SKANU_MS)
    budzet_znakow = int(dane.get("budzet_znakow") or BUDZET_ZNAKOW)
    maks_rekord = min(int(dane.get("maks_znakow_rekord")
                          or MAKS_ZNAKOW_REKORD), MAKS_ZNAKOW_REKORD)

    con = nawig.con
    con.row_factory = sqlite3.Row
    with _Cierpliwosc(con):
        return _narzedzie_szukaj_rdzen(
            con, nawig, dane, start, zapytanie, zbiory, limit, od, sortowanie,
            pelna_tresc, prog, budzet_ms, budzet_znakow, maks_rekord)


def _narzedzie_szukaj_rdzen(con, nawig, dane, start, zapytanie, zbiory, limit,
                            od, sortowanie, pelna_tresc, prog, budzet_ms,
                            budzet_znakow, maks_rekord) -> dict:
    filtry = Filtry(dane.get("filtry"), _aliasy_aktow(con))
    fts = fraza_fts(zapytanie)

    # okno kandydatów: przy aktywnym filtrze bierzemy z nadmiarem, żeby po
    # odsianiu i przewinięciu strony zostało `limit` pozycji
    okno = {}
    for repo in zbiory:
        okno[repo] = min(MAKS_OKNA, (od + limit) *
                         (NADMIAR_OKNA if filtry.aktywne(repo) else 1))

    czasy = {}
    t = time.monotonic()
    limity = {"typy": tuple(_TYP_SILNIKA[r] for r in zbiory)}
    for repo in zbiory:
        limity["limit_" + _LIMIT_SILNIKA[repo]] = okno[repo]
    surowa = nawig.szukaj_pakiet(zapytanie, **limity)
    czasy["silnik_ms"] = int((time.monotonic() - t) * 1000)

    trafienia, stronicowanie, liczby, zakresy = {}, {}, {}, {}
    fasety_wy, zakres_faset, powody = {}, {}, {}
    pominieto, zuzyte_znaki, poszerzone = {}, 0, {}
    material_niepelny = False

    t = time.monotonic()
    for repo in zbiory:
        kandydaci = [r for r in (surowa.get(repo) or []) if isinstance(r, dict)]
        _dociagnij(con, repo, kandydaci, maks_rekord)
        if repo == "orzecznictwo":
            _teza_zastepcza(con, kandydaci)
        przeszly = [r for r in kandydaci if filtry.przepuszcza(repo, r)]

        # Poszerzenie okna, gdy filtr wyciął prawie wszystko. Bez tego przy
        # szerokiej frazie i wąskim filtrze („umowa" + sąd najwyższy) narzędzie
        # zwracało zero trafień, choć w bazie jest ich 22 665 — pierwsze
        # 40 kandydatów rankingu po prostu nie zawierało ani jednego SN.
        # Drugie wywołanie silnika wykonuje się TYLKO w tym wypadku.
        if (filtry.aktywne(repo) and len(przeszly) < od + limit
                and okno[repo] < MAKS_OKNA):
            okno[repo] = MAKS_OKNA
            poszerzone[repo] = MAKS_OKNA
            szersza = nawig.szukaj_pakiet(
                zapytanie, typy=(_TYP_SILNIKA[repo],),
                **{"limit_" + _LIMIT_SILNIKA[repo]: MAKS_OKNA})
            kandydaci = [r for r in (szersza.get(repo) or [])
                         if isinstance(r, dict)]
            _dociagnij(con, repo, kandydaci, maks_rekord)
            if repo == "orzecznictwo":
                _teza_zastepcza(con, kandydaci)
            przeszly = [r for r in kandydaci if filtry.przepuszcza(repo, r)]

        if sortowanie == "data_malejaco" or sortowanie == "data_rosnaco":
            pole = {"orzecznictwo": "data_wyroku", "komentarze": "rok_wydania",
                    "linie": "rok"}.get(repo)
            if pole:
                przeszly.sort(key=lambda r: str(r.get(pole) or ""),
                              reverse=(sortowanie == "data_malejaco"))
        elif sortowanie == "kolejnosc_w_akcie" and repo == "przepisy":
            przeszly.sort(key=lambda r: (str(r.get("akt_skrot") or ""),
                                         r.get("pozycja") if isinstance(
                                             r.get("pozycja"), int) else 10**9))
        strona = przeszly[od:od + limit]

        nazwy = _mapa_aktow(con, [r.get("akt_skrot") or r.get("kodeks")
                                  for r in przeszly])
        for r in strona:
            r["repozytorium"] = repo
            r["identyfikator_stabilny"] = identyfikator(repo, r)
            if repo == "przepisy":
                r["numer_norm"] = numer_norm(r.get("numer"), r.get("numer_kanon"))
                r["slug_jednostki"] = slug_jednostki(r.get("numer"),
                                                     r.get("numer_kanon"))
                r["kolejnosc_w_akcie"] = r.get("pozycja")
                r["struktura_jednostki"] = struktura_jednostki(
                    r.get("tresc_pelna") or "")
            if not r.get("calosc"):
                material_niepelny = True   # treść ucięta, nie brak w bazie
            zuzyte_znaki += r.get("znakow_przekazanych") or 0
            if zuzyte_znaki > budzet_znakow and r.get("tresc_pelna"):
                r["tresc_pelna"] = None
                r["znakow_przekazanych"] = 0
                r["calosc"] = False
                r["powod_braku_tresci"] = "budzet_znakow_odpowiedzi"
                material_niepelny = True
            if pelna_tresc and (not r.get("calosc")
                                or r.get("brak_tresci_w_bazie")):
                # dokument bez tezy albo z treścią ponad budżet: model
                # dostaje fragmenty dobrane pod zapytanie, nie początek pliku
                _fragmenty(con, repo, [r], 4000)

        trafienia[repo] = strona
        pominieto[repo] = max(0, len(przeszly) - len(strona))
        stronicowanie[repo] = {
            "od": od, "ile": limit, "zwrocono": len(strona),
            "dopasowanych_w_oknie": len(przeszly),
            "okno_kandydatow": len(kandydaci),
            "wiecej": len(przeszly) > od + limit}

        liczba, zakres, fas, powod = liczba_i_fasety_z_bazy(
            con, repo, fts, filtry, nazwy, prog, budzet_ms)
        if liczba is None:
            # Liczba z okna przy aktywnym filtrze jest DOLNĄ granicą i nic
            # więcej — bez tej informacji „0" czytałoby się jako „w bazie
            # tego nie ma". Dolna granica bez filtru (`trafien_zapytania_w_bazie`)
            # idzie do klienta razem z powodem zejścia na okno.
            liczba, zakres = len(przeszly), "okno"
        liczby[repo], zakresy[repo] = liczba, zakres
        if fas is None:
            fasety_wy[repo] = fasety(repo, przeszly, nazwy)
            zakres_faset[repo] = "okno"
        else:
            fasety_wy[repo] = fas
            zakres_faset[repo] = "baza"
        if powod:
            powody[repo] = powod
    czasy["dociaganie_i_liczenie_ms"] = int((time.monotonic() - t) * 1000)
    czasy["razem_ms"] = int((time.monotonic() - start) * 1000)

    return {
        "narzedzie": "szukaj",
        "zapytanie": zapytanie,
        "zbiory": list(zbiory),
        "trafienia": trafienia,
        "liczba_zwroconych": {r: len(trafienia[r]) for r in zbiory},
        "liczba_wszystkich": liczby,
        "zakres_liczby": zakresy,
        "fasety": fasety_wy,
        "zakres_faset": zakres_faset,
        "powod_zakresu": powody,
        "stronicowanie": stronicowanie,
        "pominieto": pominieto,
        "material_niepelny": material_niepelny,
        "filtry": filtry.opis(),
        "filtry_pominiete": {r: list(filtry.obce_dla(r)) for r in zbiory
                             if filtry.obce_dla(r)},
        "zapytanie_wykonane": {
            "fts": fts, "limit": limit, "od": od, "sortowanie": sortowanie,
            "okno_kandydatow": okno, "okno_poszerzone": poszerzone,
            "prog_skanu": prog,
            "budzet_skanu_ms": budzet_ms, "budzet_znakow": budzet_znakow,
            "znakow_przekazanych": zuzyte_znaki},
        "czasy": czasy,
        "zastrzezenie": (
            "Przy zakresie 'okno' i aktywnym filtrze `liczba_wszystkich` jest "
            "DOLNĄ granicą policzoną na oknie kandydatów — nie wolno jej "
            "czytać jako „tyle jest w bazie”; pole "
            "`powod_zakresu[zbior].trafien_zapytania_w_bazie` podaje, ile "
            "rekordów spełnia samo zapytanie tekstowe. "
            "`liczba_wszystkich` z zakresem 'baza' to liczba rekordów bazy "
            "spełniających zapytanie tekstowe (`zapytanie_wykonane.fts`) i "
            "podane filtry; ranking hybrydowy może dołożyć rekordy z warstwy "
            "znaczeniowej, więc jest to dolna granica. Zakres 'okno' oznacza "
            "liczbę policzoną wyłącznie na oknie kandydatów."),
    }


# ── trasy nawigacji po akcie ─────────────────────────────────────────────
def _skrot_aktu(con, akt: str) -> str:
    """Skrót aktu z tego, co podał klient: skrót, alias albo pełna nazwa."""
    surowy = str(akt or "").strip()
    if not surowy:
        raise BladNarzedzia("wymagane pole: akt")
    wiersz = con.execute("SELECT skrot FROM akty WHERE skrot = ? LIMIT 1",
                         (surowy,)).fetchone()
    if wiersz:
        return wiersz[0]
    try:
        wiersz = con.execute(
            "SELECT skrot FROM akty_aliasy WHERE lower(alias) = ? LIMIT 1",
            (surowy.casefold(),)).fetchone()
        if wiersz:
            return wiersz[0]
    except sqlite3.Error:
        pass
    wiersz = con.execute(
        "SELECT skrot FROM akty WHERE lower(nazwa) = ? LIMIT 1",
        (surowy.casefold(),)).fetchone()
    if wiersz:
        return wiersz[0]
    return surowy


_POLA_JEDNOSTKI = ("SELECT id, numer, numer_kanon, oznaczenie, tytul, pozycja, "
                   "length(tekst) znakow FROM artykuly")


def _po_kluczu(con, skrot: str, klucz: str):
    """Jednostka po kluczu kanonicznym — DWA zapytania po indeksach zamiast
    jednego z `COALESCE`. `COALESCE(numer_kanon, numer)` wyłącza indeks
    i przechodzi po wszystkich jednostkach aktu (pomiar KPC: 14 ms wobec
    1 ms); dla aktu o 2147 jednostkach to jeszcze mało, dla spisu z oknem
    liczonym przy każdym artykule — już nie."""
    wiersze = con.execute(
        _POLA_JEDNOSTKI + " WHERE akt_skrot = ? AND numer_kanon = ? "
        "ORDER BY pozycja", (skrot, klucz)).fetchall()
    if wiersze:
        return wiersze, "numer_kanon"
    wiersze = con.execute(
        _POLA_JEDNOSTKI + " WHERE akt_skrot = ? AND numer = ? "
        "AND numer_kanon IS NULL ORDER BY pozycja", (skrot, klucz)).fetchall()
    if wiersze:
        return wiersze, "numer"
    wiersze = con.execute(
        _POLA_JEDNOSTKI + " WHERE akt_skrot = ? AND numer = ? ORDER BY pozycja",
        (skrot, klucz)).fetchall()
    return wiersze, ("numer_bez_kanonu" if wiersze else "brak")


def _jednostka(w) -> dict:
    numer, kanon = w["numer"], w["numer_kanon"]
    return {"kolejnosc_w_akcie": w["pozycja"], "numer": numer,
            "numer_kanon": kanon, "numer_norm": numer_norm(numer, kanon),
            "oznaczenie": w["oznaczenie"], "tytul": w["tytul"],
            "slug_jednostki": slug_jednostki(numer, kanon),
            "znakow": w["znakow"],
            "uchylony": bool(w["tytul"] and "uchylon" in w["tytul"].lower())}


def akt_spis(nawig, dane: dict) -> dict:
    """Spis jednostek aktu w KOLEJNOŚCI REDAKCYJNEJ (`artykuly.pozycja`).
    Z `wokol` — okno ±`promien` jednostek wokół wskazanej (czytnik aktu,
    § 6.1 specyfikacji: Kodeks cywilny ma 1308 jednostek, nie ładuje się
    w całości)."""
    start = time.monotonic()
    con = nawig.con
    con.row_factory = sqlite3.Row
    with _Cierpliwosc(con):
        return _akt_spis_rdzen(con, dane, start)


def _akt_spis_rdzen(con, dane, start) -> dict:
    skrot = _skrot_aktu(con, dane.get("akt"))
    ile = int(dane.get("ile") or 100)
    if not 1 <= ile <= 2000:
        raise BladNarzedzia("pole 'ile': liczba 1..2000")
    promien = int(dane.get("promien") or 25)
    if not 0 <= promien <= 500:
        raise BladNarzedzia("pole 'promien': liczba 0..500")
    razem = con.execute("SELECT count(*) FROM artykuly WHERE akt_skrot = ?",
                        (skrot,)).fetchone()[0]
    nazwa = lex_nazwy.nazwa_aktu(con, skrot)
    wokol = dane.get("wokol")
    srodek = None
    if wokol:
        klucz = norm_jednostka_wejscie(wokol)
        kandydaci, _ = _po_kluczu(con, skrot, klucz)
        if kandydaci:
            srodek = kandydaci[0]["pozycja"]
    if srodek is not None:
        od_poz, ile_poz = max(0, srodek - promien), promien * 2 + 1
    else:
        od_poz, ile_poz = int(dane.get("od") or 0), ile
    wiersze = con.execute(
        _POLA_JEDNOSTKI + " WHERE akt_skrot = ? AND pozycja >= ? "
        "ORDER BY pozycja LIMIT ?", (skrot, od_poz, ile_poz)).fetchall()
    return {"znaleziono": razem > 0, "akt_skrot": skrot, "akt_nazwa": nazwa,
            "liczba_jednostek": razem,
            "porzadek": "artykuly.pozycja (kolejność redakcyjna aktu)",
            "okno": {"od_kolejnosci": od_poz, "ile": len(wiersze),
                     "wokol": wokol or None, "promien": promien
                     if srodek is not None else None},
            "jednostki": [_jednostka(w) for w in wiersze],
            "czas_ms": int((time.monotonic() - start) * 1000)}


def akt_nawigacja(nawig, dane: dict) -> dict:
    """Jednostka POPRZEDNIA i NASTĘPNA w obrębie aktu. Kolejność wyłącznie
    po `artykuly.pozycja` — po tekście numeru art. 385 wypadłby PO art. 385¹
    (`numer` = '3851'), a art. 39 po art. 385."""
    start = time.monotonic()
    con = nawig.con
    con.row_factory = sqlite3.Row
    with _Cierpliwosc(con):
        return _akt_nawigacja_rdzen(con, dane, start)


def _akt_nawigacja_rdzen(con, dane, start) -> dict:
    skrot = _skrot_aktu(con, dane.get("akt"))
    klucz = norm_jednostka_wejscie(dane.get("jednostka"))
    if not klucz:
        raise BladNarzedzia("wymagane pole: jednostka")
    kandydaci, droga = _po_kluczu(con, skrot, klucz)
    if not kandydaci:
        return {"znaleziono": False, "akt_skrot": skrot,
                "jednostka": klucz,
                "czas_ms": int((time.monotonic() - start) * 1000)}
    biezaca = _jednostka(kandydaci[0])
    poz = kandydaci[0]["pozycja"]
    poprzednia = con.execute(
        _POLA_JEDNOSTKI + " WHERE akt_skrot = ? AND pozycja < ? "
        "ORDER BY pozycja DESC LIMIT 1", (skrot, poz)).fetchone()
    nastepna = con.execute(
        _POLA_JEDNOSTKI + " WHERE akt_skrot = ? AND pozycja > ? "
        "ORDER BY pozycja LIMIT 1", (skrot, poz)).fetchone()
    razem = con.execute("SELECT count(*) FROM artykuly WHERE akt_skrot = ?",
                        (skrot,)).fetchone()[0]
    return {"znaleziono": True, "akt_skrot": skrot,
            "akt_nazwa": lex_nazwy.nazwa_aktu(con, skrot),
            "liczba_jednostek": razem,
            "porzadek": "artykuly.pozycja (kolejność redakcyjna aktu)",
            "dopasowanie_po": droga,
            "wieloznaczna": len(kandydaci) > 1,
            "warianty": ([_jednostka(w) for w in kandydaci]
                         if len(kandydaci) > 1 else None),
            "biezaca": biezaca,
            "identyfikator_stabilny": f"przepis:{skrot}:{biezaca['numer_norm']}",
            "poprzednia": _jednostka(poprzednia) if poprzednia else None,
            "nastepna": _jednostka(nastepna) if nastepna else None,
            "czas_ms": int((time.monotonic() - start) * 1000)}
