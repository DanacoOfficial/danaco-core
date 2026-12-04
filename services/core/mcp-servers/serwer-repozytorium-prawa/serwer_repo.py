#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
UWAGA (P-8/§7, 07.09.2026, wada W-30) — ZAKAZ UCINANIA TREŚCI.
Usługa nie skraca treści przepisów, tez ani klauzul. Do 07.09 listy niosły
`substr(…,1,240)` i `substr(…,1,200/300)`: teza urywała się w połowie zdania,
bez znacznika i bez możliwości rozwinięcia. Skrócenie jest dopuszczalne wyłącznie
po stronie widoku, na końcu zdania i z odnośnikiem „Pokaż więcej".
Odczyt repozytorium prawa danaco-lex.pl: cienka warstwa JSON nad lex.db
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


PLIK_POCHODNYCH = os.environ.get(
    "DANACO_LEX_PLIK_AUTORYTETU", "/srv/danaco/baza-lex/dane/lex_autorytet.db")


def licznik_przepisu(c, skrot: str, numer: str):
    """Liczba orzeczeń powołujących jednostkę — z tabeli pochodnej, gdy jest.
    Zwraca (liczba, źródło); źródło mówi wprost, czy liczba jest z gotowej
    tabeli, czy policzona na żywo, żeby wolna odpowiedź dała się rozpoznać."""
    try:
        w = c.execute("SELECT razem FROM aut.przepis_orzeczen "
                      "WHERE akt_skrot=? AND numer=?", (skrot, numer)).fetchone()
        if w is not None:
            return int(w[0]), "tabela-pochodna"
        # brak wiersza znaczy zero powiązań — tabela obejmuje wszystkie pary
        w2 = c.execute("SELECT wartosc FROM aut.przepis_orzeczen_stan "
                       "WHERE klucz='policzono'").fetchone()
        if w2:
            return 0, "tabela-pochodna"
    except sqlite3.Error:
        pass
    return c.execute("SELECT COUNT(*) FROM orzeczenie_przepisy "
                     "WHERE akt_skrot=? AND numer=?", (skrot, numer)).fetchone()[0], "na-zywo"


def polacz() -> sqlite3.Connection:
    c = getattr(_lokalne, "c", None)
    if c is None:
        c = sqlite3.connect(f"file:{BAZA}?mode=ro", uri=True, timeout=60, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA busy_timeout=60000")
        # Tabele pochodne (P-8, 07.09.2026, wada W-26): licznik orzeczeń przy
        # jednostce redakcyjnej liczony był na żywo po `orzeczenie_przepisy`
        # (16,2 mln wierszy) — karta art. 233 Kodeksu postępowania cywilnego
        # wracała na zimno po 23,6 s przy limicie usługi 20 s. Teraz jeden wiersz
        # z gotowej tabeli w pliku `lex_autorytet.db`; brak pliku nie jest błędem,
        # bo pozostaje liczenie na żywo.
        try:
            c.execute("ATTACH DATABASE ? AS aut", (f"file:{PLIK_POCHODNYCH}?mode=ro",))
        except sqlite3.Error:
            pass
        c.execute("PRAGMA query_only=1")
        _lokalne.c = c
    return c


def z_bufora(klucz: str, ttl_s: int, licz, znak=None):
    """Bufor wyniku z wygasaniem czasowym i opcjonalnym znakiem wodnym danych.

    `znak` to wartość, która zmienia się razem z danymi stojącymi za wynikiem.
    Wpis odczytany ze znakiem innym niż bieżący jest przeterminowany, choćby
    czas jeszcze nie minął. Bez znaku zachowanie jest jak przed zmianą.
    """
    t = time.time()
    with _zamek_bufora:
        w = _bufor.get(klucz)
        if w and w[0] > t and w[2] == znak:
            return w[1]
    wynik = licz()
    with _zamek_bufora:
        _bufor[klucz] = (t + ttl_s, wynik, znak)
        if len(_bufor) > 5000:
            _bufor.clear()
    return wynik


def znak_czola(c) -> str:
    """Znak wodny tabeli pochodnej `przepis_orzeczen_czolo` — czas przeliczenia.

    ZMIANA 08.09.2026 (W-52): wykaz orzeczeń do jednostki siedział w buforze
    24 h z samym wygasaniem czasowym. Bieg podnoszenia zapowiedzi zdejmuje
    pseudo-tezy z przerabianych orzeczeń (`lex_dedup.teza_po_wymianie`), więc
    czoło listy starzeje się w środku doby; po przeliczeniu tabeli usługa i tak
    oddawała wpis sprzed przeliczenia. Pomiar 08.09.2026: tabela przeliczona
    o 20:24:26 miała dla art. 286 Kodeksu karnego zero pozycji bez tezy, a karta
    z bufora dalej pokazywała jedną — bramka `test_w35_czolo_listy_orzeczen_ma_tezy`
    czerwieniła się mimo poprawnych danych.

    Odczyt jednego wiersza ze stanu tabeli pochodnej; brak tabeli oddaje pusty
    znak, czyli zachowanie sprzed zmiany."""
    try:
        w = c.execute("SELECT wartosc FROM aut.przepis_orzeczen_stan "
                      "WHERE klucz='policzono'").fetchone()
        return w[0] if w else ""
    except sqlite3.Error:
        return ""


def znak_orzeczen(c) -> int:
    """Znak wodny tabeli orzeczeń — największy identyfikator.

    Kosztuje milisekundy (odczyt z indeksu klucza głównego), rośnie przy każdym
    wciągnięciu orzeczenia i przez to unieważnia bufor korzenia drzewa zaraz po
    biegu zasilania. Usunięcia nie podnoszą tej wartości; łapie je wygasanie
    czasowe, które zostaje jako zabezpieczenie drugiego rzędu.
    """
    try:
        return c.execute("SELECT max(id) FROM orzeczenia").fetchone()[0] or 0
    except sqlite3.Error:
        return 0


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


# ZMIANA 07.09.2026 (§ 7.2 zlecenia): numer pozycji orzeczenia wychodzi z usługi
# w gotowej postaci `DanacoLex<numer>`. Klient dostawał samo `danaco_id` jako
# liczbę i każdy serwis składał etykietę po swojemu — a wymagana postać jest
# jedna. Surowe `danaco_id` zostaje obok, bo służy do adresowania.
# ZMIANA 07.09.2026 (§ 7, wada W-30): nagłówek jednostki bez skrótu aktu.
# `artykuly.oznaczenie` niesie skrót doklejony przy imporcie („§ 1 RPSW",
# „Art. 21 DU/1923/746") — 931 673 z 943 121 wierszy. § 7 zakazuje skrótów
# w wynikach i nagłówkach, ale POLA W BAZIE NIE RUSZAMY: wchodzi ono do indeksu
# pełnotekstowego `fts_artykuly` i do nagłówków fragmentów, więc jego zmiana
# oznaczałaby przebudowę indeksu i wektorów dla 931 tys. wierszy, a przy okazji
# osłabiłaby dopasowanie zapytań w rodzaju „art. 415 kc". Skrót zdejmujemy
# w PREZENTACJI, a pełną nazwę aktu klient ma obok, w polu `akt.nazwa`.
def oznaczenie_czyste(oznaczenie: str | None, skrot: str | None) -> str | None:
    """`§ 1 RPSW` → `§ 1`; `Art. 44¹` (bez skrótu) zostaje bez zmian."""
    ozn = (oznaczenie or "").strip()
    s = (skrot or "").strip()
    if s and ozn.endswith(" " + s):
        ozn = ozn[: -(len(s) + 1)].rstrip(" ,;")
    return ozn or None


# ZMIANA 07.09.2026 (W-46): sygnał, że tekst orzeczenia jest UŁOMKIEM, a nie
# całością. W korpusie `standardyprawa` 66 432 orzeczenia mają dokładnie 500
# znaków tekstu, a 41 % z nich urywa się w połowie zdania („…odrzucić apelację.
# ZARZ") — to ślad ucięcia przy imporcie, nie naturalna długość. § 7 zakazuje
# ucinania treści; skoro dane są ucięte, uczciwą odpowiedzią jest powiedzieć to
# wprost, a nie podać ułomek jako całość. Naprawa danych (dociągnięcie pełnych
# tekstów ze źródła) jest osobną pracą.
_RE_KONIEC_ZDANIA = re.compile(r"[.!?…\"»)]\s*$")


def tekst_niepelny(tekst: str | None, znakow) -> bool:
    """Prawda, gdy tekst nosi ślad ucięcia: równe 500 znaków i brak domknięcia
    zdania na końcu."""
    t = (tekst or "").strip()
    if not t or znakow != 500:
        return False
    return not _RE_KONIEC_ZDANIA.search(t)


def danaco_sygnatura(danaco_id) -> str | None:
    """`3247576` → `DanacoLex3247576`; brak numeru → brak etykiety."""
    if danaco_id in (None, "", 0):
        return None
    return f"DanacoLex{danaco_id}"


def z_danaco_sygnatura(rekord: dict) -> dict:
    """Dopisuje `danaco_sygnatura` obok `danaco_id`, jeżeli rekord go niesie."""
    if isinstance(rekord, dict) and "danaco_id" in rekord:
        rekord["danaco_sygnatura"] = danaco_sygnatura(rekord.get("danaco_id"))
    return rekord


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
    def licznik_aktu():
        try:
            w = c.execute("SELECT SUM(razem) FROM aut.przepis_orzeczen WHERE akt_skrot=?",
                          (skrot,)).fetchone()
            if w and w[0] is not None:
                return int(w[0])
        except sqlite3.Error:
            pass
        return c.execute("SELECT COUNT(*) FROM orzeczenie_przepisy WHERE akt_skrot=?",
                         (skrot,)).fetchone()[0]
    orzeczen = z_bufora(f"orz_akt:{skrot}", 24 * 3600, licznik_aktu)
    return {"akt": {**dict(a), "status_grupa": grupa_statusu(a["status"]), "plik": None},
            "jednostki": [{"numer": j["numer"], "oznaczenie": j["oznaczenie"], "tytul": j["tytul"], "pozycja": j["pozycja"],
                           "uchylony": (j["tytul"] or "").strip().lower() == "uchylony" or (j["dl"] or 0) < 20} for j in jednostki],
            "komentarze": komentarze, "orzeczen": orzeczen}


def op_jednostka(c, skrot, numer):
    skrot = norm_aktu(c, skrot)
    numer = unquote(numer).strip()
    a = c.execute("SELECT * FROM akty WHERE skrot=?", (skrot,)).fetchone()
    # ZMIANA 07.09.2026 (W-38): kolumna `numer` trzyma postać PŁASKĄ, w której
    # art. 44^1 i art. 441 zapisują się tak samo. W bazie jest 1 981 takich par
    # w 999 aktach — każda o innej treści. Zapytanie `ORDER BY pozycja LIMIT 1`
    # oddawało po cichu wcześniejszą z nich, więc art. 441 Kodeksu cywilnego
    # (odpowiedzialność solidarna za czyn niedozwolony) rozwiązywał się na
    # art. 44^1 (mienie państwowe). Tu żądanie rozstrzyga się jawnie: postać
    # kanoniczna i drukarska trafiają dokładnie, postać płaska wybiera artykuł
    # bez indeksu górnego, a pozostałe warianty wracają do klienta w polu
    # `warianty`, żeby dało się je pokazać zamiast zgadywać.
    warianty = c.execute(
        "SELECT * FROM artykuly WHERE akt_skrot=? AND (numer=? OR numer_kanon=? OR numer_druk=?) "
        "ORDER BY pozycja", (skrot, numer, numer, numer)).fetchall()
    if not warianty:
        raise Blad(404, "brak_jednostki")
    j = next((w for w in warianty
              if (w["numer_kanon"] or "") == numer or (w["numer_druk"] or "") == numer), None)
    if j is None:
        # postać płaska: artykuł bez indeksu górnego, a gdy takiego nie ma —
        # pierwszy w kolejności wystąpienia w akcie
        j = next((w for w in warianty
                  if not (w["numer_kanon"] or "").strip("0123456789")), warianty[0])
    poprz = c.execute("SELECT numer, oznaczenie, tytul FROM artykuly WHERE akt_skrot=? AND pozycja<? ORDER BY pozycja DESC LIMIT 1", (skrot, j["pozycja"])).fetchone()
    nast = c.execute("SELECT numer, oznaczenie, tytul FROM artykuly WHERE akt_skrot=? AND pozycja>? ORDER BY pozycja LIMIT 1", (skrot, j["pozycja"])).fetchone()
    def orzeczenia_do_jednostki():
        razem, zrodlo_licznika = licznik_przepisu(c, skrot, numer)
        # Pełna teza, bez ucinania (P-8/§7.2, wada W-30). Do 07.09 lista niosła
        # `substr(…,1,240)` — teza urywała się w połowie zdania i bez znacznika,
        # wbrew zakazowi ucinania treści. Pełny tekst uzasadnienia nadal wchodzi
        # osobnym wywołaniem (karta orzeczenia), tu idzie sama teza.
        # ZMIANA 07.09.2026 (P-8, wada W-18): czoło listy bierzemy z gotowej
        # tabeli pochodnej `aut.przepis_orzeczen_czolo` (trzydzieści najnowszych
        # orzeczeń na jednostkę, kolejność policzona poza kartą). Złączenie na
        # żywo 134 tys. powiązań z sortowaniem po dacie zajmowało dla art. 233
        # Kodeksu postępowania cywilnego 37,9 s. Gdy tabeli pochodnej nie ma
        # albo nie zna jednostki, wracamy do zapytania na żywo — karta nigdy
        # nie zostaje pusta z powodu braku warstwy pochodnej.
        kolumny = ("o.id, o.danaco_id, o.sygnatura, o.sad, o.sad_typ, o.rodzaj, "
                   "o.data_wyroku, COALESCE(NULLIF(o.teza,''), NULLIF(o.tytul,'')) AS teza, "
                   "o.teza_pochodna, o.tekst_znakow")
        lista = []
        try:
            lista = c.execute(
                f"SELECT {kolumny} FROM aut.przepis_orzeczen_czolo cz "
                "JOIN orzeczenia o ON o.id = cz.orzeczenie_id "
                "WHERE cz.akt_skrot=? AND cz.numer=? ORDER BY cz.pozycja",
                (skrot, numer)).fetchall()
            zrodlo_listy = "tabela-pochodna"
        except sqlite3.Error:
            lista = []
            zrodlo_listy = "na-zywo"
        if not lista:
            zrodlo_listy = "na-zywo"
            lista = c.execute(
                f"SELECT DISTINCT {kolumny} "
                "FROM orzeczenie_przepisy p JOIN orzeczenia o ON o.id=p.orzeczenie_id "
                "WHERE p.akt_skrot=? AND p.numer=? "
                "ORDER BY o.data_wyroku DESC LIMIT 30", (skrot, numer)).fetchall()
        return {"razem": razem, "licznik_zrodlo": zrodlo_licznika,
                "lista_zrodlo": zrodlo_listy,
                "lista": [z_danaco_sygnatura(dict(o)) for o in lista]}
    # Zlaczenie 13 tys. powiazan dla art. 118 KC trwa 3,5 s; wynik zmienia sie raz na dobe.
    orzeczenia = z_bufora(f"orz_jedn:{skrot}:{numer}", 24 * 3600,
                          orzeczenia_do_jednostki, znak_czola(c))
    kom = c.execute("SELECT id, autor, publikacja, rok_wydania, wydawnictwo, stan_prawny, tytul_artykulu, liczba_znakow FROM komentarze WHERE kodeks=? AND numer_artykulu=? ORDER BY rok_wydania DESC", (skrot, numer)).fetchall()
    return {"akt": {"skrot": a["skrot"], "nazwa": a["nazwa"], "status": a["status"], "status_grupa": grupa_statusu(a["status"]),
                    "wersja_od": a["wersja_od"], "wersja_do": a["wersja_do"], "publikator": a["publikator"]},
            "jednostka": {"numer": j["numer"], "numer_kanon": j["numer_kanon"],
                          "numer_druk": j["numer_druk"],
                          "oznaczenie": j["oznaczenie"],
                          "oznaczenie_czyste": oznaczenie_czyste(j["oznaczenie"], skrot),
                          "tytul": j["tytul"], "tekst": j["tekst"], "pozycja": j["pozycja"],
                          "uchylony": (j["tytul"] or "").strip().lower() == "uchylony"},
            "warianty": [{"numer": w["numer"], "numer_kanon": w["numer_kanon"],
                          "numer_druk": w["numer_druk"], "oznaczenie": w["oznaczenie"],
                          "oznaczenie_czyste": oznaczenie_czyste(w["oznaczenie"], skrot),
                          "tytul": w["tytul"], "pozycja": w["pozycja"],
                          "wybrany": w["id"] == j["id"]}
                         for w in warianty] if len(warianty) > 1 else [],
            "poprzednia": dict(poprz) if poprz else None, "nastepna": dict(nast) if nast else None,
            "orzeczenia": orzeczenia,
            "komentarze": [dict(k) for k in kom]}


# ── drzewo repozytorium (§ 6 zlecenia) ───────────────────────────────────
# Repozytorium ma być drzewem katalogowym obejmującym CAŁĄ zawartość bazy.
# Osią drzewa NIE może być `akty.dziedzina`: pole jest wypełnione dla ok. 6 tys.
# aktów, a puste dla 33 573 — drzewo po dziedzinie byłoby w 85 % gałęzią „brak”.
# Osią jest publikator i rocznik, bo te są znane dla każdego aktu z Dziennika
# Ustaw i Monitora Polskiego, a prawnik i tak szuka po adresie publikacyjnym.
# Dziedzina zostaje jako filtr poboczny, nie jako szkielet.
_RE_ELI_ROCZNIK = re.compile(r"^(DU|MP)/(\d{4})/(\d+)$")


def _rocznik_aktu(skrot: str, publikator: str | None) -> tuple[str, str] | None:
    """(publikator, rocznik) ze skrótu ELI albo z adresu publikacyjnego."""
    m = _RE_ELI_ROCZNIK.match(skrot or "")
    if m:
        return ("Dziennik Ustaw" if m.group(1) == "DU" else "Monitor Polski",
                m.group(2))
    m2 = re.search(r"(Dz\.\s?U\.|M\.\s?P\.)[^0-9]*(\d{4})", publikator or "")
    if m2:
        return ("Dziennik Ustaw" if m2.group(1).startswith("Dz") else "Monitor Polski",
                m2.group(2))
    return None


def op_drzewo(c, p):
    """Poziomy drzewa repozytorium. Bez parametrów — wykaz publikatorów;
    `publikator` — roczniki; `publikator` + `rocznik` — akty rocznika.

    Gałąź „Poza dziennikami urzędowymi" zbiera akty bez adresu publikacyjnego
    (kodeksy etyki, konwencje, regulaminy) — inaczej wypadłyby z drzewa, a § 6
    żąda pokrycia całej zawartości bazy."""
    publikator = (p.get("publikator", [""])[0] or "").strip()[:40]
    rocznik = (p.get("rocznik", [""])[0] or "").strip()[:4]
    status = (p.get("status", [""])[0] or "").strip()[:40]
    warunek = "WHERE 1=1" + (" AND status=?" if status else "")
    param = (status,) if status else ()

    if not publikator:
        wiersze = c.execute(
            f"SELECT skrot, publikator FROM akty {warunek}", param).fetchall()
        licznik: dict[str, int] = {}
        for w in wiersze:
            klucz = (_rocznik_aktu(w["skrot"], w["publikator"])
                     or ("Poza dziennikami urzędowymi", ""))[0]
            licznik[klucz] = licznik.get(klucz, 0) + 1
        return {"poziom": "publikator",
                "galezie": [{"nazwa": k, "aktow": v} for k, v in
                            sorted(licznik.items(), key=lambda x: -x[1])],
                "aktow_lacznie": len(wiersze)}

    if not rocznik:
        wiersze = c.execute(
            f"SELECT skrot, publikator FROM akty {warunek}", param).fetchall()
        licznik = {}
        for w in wiersze:
            para = _rocznik_aktu(w["skrot"], w["publikator"])
            nazwa, rok = para if para else ("Poza dziennikami urzędowymi", "—")
            if nazwa != publikator:
                continue
            licznik[rok] = licznik.get(rok, 0) + 1
        return {"poziom": "rocznik", "publikator": publikator,
                "galezie": [{"nazwa": k, "aktow": v} for k, v in
                            sorted(licznik.items(), reverse=True)]}

    strona, od = strona_z(p)
    wiersze = c.execute(
        f"SELECT skrot, nazwa, status, publikator, wejscie_w_zycie, "
        f"(SELECT count(*) FROM artykuly a WHERE a.akt_skrot=akty.skrot) AS jednostek "
        f"FROM akty {warunek} ORDER BY skrot", param).fetchall()
    wybrane = [dict(w) for w in wiersze
               if (_rocznik_aktu(w["skrot"], w["publikator"])
                   or ("Poza dziennikami urzędowymi", "—")) == (publikator, rocznik)]
    for w in wybrane:
        w["status_grupa"] = grupa_statusu(w["status"])
    return {"poziom": "akt", "publikator": publikator, "rocznik": rocznik,
            "razem": len(wybrane), "strona": strona, "na_strone": NA_STRONE,
            "akty": wybrane[od:od + NA_STRONE]}


def op_struktura(c, skrot):
    """Wewnętrzne drzewo aktu: księga → tytuł → dział → rozdział → artykuł.

    Jednostki nadrzędne siedzą w `jednostki_struktury` (dziś dla dwunastu
    kodeksów przebudowanych z tekstu urzędowego). Akt bez tej warstwy dostaje
    jeden węzeł „bez podziału” z pełną listą artykułów — drzewo ma pokrywać
    całą bazę, więc brak hierarchii nie może oznaczać braku gałęzi."""
    skrot = norm_aktu(c, skrot)
    a = c.execute("SELECT skrot, nazwa, status, publikator FROM akty WHERE skrot=?",
                  (skrot,)).fetchone()
    if not a:
        raise Blad(404, "brak_aktu")
    wezly = c.execute(
        "SELECT id, poziom, numer, tytul, pozycja, rodzic_id, sciezka_tekst "
        "FROM jednostki_struktury WHERE akt_skrot=? ORDER BY pozycja", (skrot,)
    ).fetchall()
    jednostki = [dict(w) for w in c.execute(
        "SELECT numer, numer_kanon, numer_druk, oznaczenie, tytul, pozycja, "
        "struktura_id, uchylony FROM artykuly WHERE akt_skrot=? ORDER BY pozycja",
        (skrot,)).fetchall()]
    for w in jednostki:
        w["oznaczenie_czyste"] = oznaczenie_czyste(w["oznaczenie"], skrot)
    pod_wezlem: dict[int, list] = {}
    luzem = []
    for j in jednostki:
        (pod_wezlem.setdefault(j["struktura_id"], [])
         if j["struktura_id"] is not None else luzem).append(j)
    drzewo = [{**dict(w), "jednostki": pod_wezlem.get(w["id"], [])} for w in wezly]
    return {"akt": {"skrot": a["skrot"], "nazwa": a["nazwa"],
                    "status": a["status"], "publikator": a["publikator"]},
            "ma_hierarchie": bool(wezly),
            "wezly": drzewo,
            "bez_podzialu": luzem,
            "jednostek": len(jednostki)}


BEZ_DZIEDZINY = "Bez przypisanej dziedziny"


def op_drzewo_orzecznictwa(c, p):
    """Orzecznictwo w podziale dziedzina → rodzaj sądu → sąd (§ 6 zlecenia).

    Kolumna `orzeczenia.dziedzina` jest wypełniona wybiórczo: 2 104 747 z
    3 171 614 orzeczeń jej nie ma. Gałąź „Bez przypisanej dziedziny" nie jest
    obejściem, tylko uczciwym pokazaniem stanu danych — bez niej dwie trzecie
    zbioru zniknęłoby z drzewa, a § 6 żąda pokrycia całości. Uzupełnienie
    dziedzin jest osobną pracą na danych, nie na widoku.

    Zliczanie idzie po `sad_typ`, który jest wypełniony dla całego zbioru.
    """
    dziedzina = (p.get("dziedzina", [""])[0] or "").strip()[:40]
    sad_typ = (p.get("sad_typ", [""])[0] or "").strip()[:20]

    if not dziedzina:
        # Korzeń przelicza całą tabelę (3,17 mln wierszy, 1,8 s), więc idzie
        # do bufora. Sam czas nie wystarcza: bieg dobowy dokłada orzeczenia
        # w środku doby, a wpis sprzed biegu oddawał liczbę sprzed niego.
        # Pomiar 08.09.2026 przed poprawką: drzewo 3 171 614, tabela 3 172 248
        # — 634 orzeczenia poza drzewem, wbrew § 6, który żąda pokrycia całości.
        # Znakiem wodnym jest największy identyfikator orzeczenia.
        def korzen():
            wiersze = c.execute(
                "SELECT COALESCE(NULLIF(TRIM(dziedzina),''),?) AS nazwa, "
                "count(*) AS ile FROM orzeczenia GROUP BY 1 ORDER BY 2 DESC",
                (BEZ_DZIEDZINY,)).fetchall()
            return {"poziom": "dziedzina",
                    "galezie": [{"nazwa": w["nazwa"], "orzeczen": w["ile"]}
                                for w in wiersze],
                    "orzeczen_lacznie": sum(w["ile"] for w in wiersze)}
        return z_bufora("drzewo_orz:korzen", 24 * 3600, korzen,
                        znak=znak_orzeczen(c))

    if not sad_typ:
        if dziedzina == BEZ_DZIEDZINY:
            war_dz, par_dz = "(dziedzina IS NULL OR TRIM(dziedzina) = '')", ()
        else:
            war_dz, par_dz = "dziedzina = ?", (dziedzina,)
        wiersze = c.execute(
            f"SELECT COALESCE(NULLIF(TRIM(sad_typ),''),'inny') AS nazwa, count(*) AS ile "
            f"FROM orzeczenia WHERE {war_dz} GROUP BY 1 ORDER BY 2 DESC",
            par_dz).fetchall()
        return {"poziom": "rodzaj_sadu", "dziedzina": dziedzina,
                "galezie": [{"nazwa": w["nazwa"], "orzeczen": w["ile"]} for w in wiersze]}

    # Warunek ułożony pod indeks `idx_orz_filtr(sad_typ, dziedzina, data_wyroku)`:
    # kolumna wiodąca `sad_typ` porównywana WPROST, bez funkcji, bo COALESCE na
    # kolumnie zdejmuje indeks z gry. Pierwsza wersja tego zapytania liczyła się
    # ponad 90 s (limit klienta), po ułożeniu — ułamki sekundy.
    if dziedzina == BEZ_DZIEDZINY:
        war_dz, par_dz = "(dziedzina IS NULL OR TRIM(dziedzina) = '')", ()
    else:
        war_dz, par_dz = "dziedzina = ?", (dziedzina,)
    war_st, par_st = (("(sad_typ IS NULL OR TRIM(sad_typ) = '')", ())
                      if sad_typ == "inny" else ("sad_typ = ?", (sad_typ,)))
    wiersze = c.execute(
        f"SELECT COALESCE(NULLIF(TRIM(sad),''),'(sąd nieznany)') AS nazwa, "
        f"count(*) AS ile FROM orzeczenia "
        f"WHERE {war_st} AND {war_dz} GROUP BY 1 ORDER BY 2 DESC LIMIT 500",
        par_st + par_dz).fetchall()
    return {"poziom": "sad", "dziedzina": dziedzina, "sad_typ": sad_typ,
            "galezie": [{"nazwa": w["nazwa"], "orzeczen": w["ile"]} for w in wiersze]}


# orzeczenia
def op_orzeczenia(c, p):
    q = (p.get("q", [""])[0] or "").strip()[:300]
    sad = p.get("sad", [""])[0]
    # ZMIANA 07.09.2026 (§ 6): filtr dziedziny i konkretnego sądu. Bez nich liść
    # drzewa orzecznictwa (dziedzina → rodzaj sądu → sąd) nie miał dokąd zejść:
    # trasa oddawała całe 3,17 mln orzeczeń niezależnie od gałęzi.
    dziedzina = (p.get("dziedzina", [""])[0] or "").strip()[:40]
    sad_nazwa = (p.get("sad_nazwa", [""])[0] or "").strip()[:120]
    od_d, do_d = p.get("od", [""])[0][:10], p.get("do", [""])[0][:10]
    sygn = (p.get("sygnatura", [""])[0] or "").strip()[:60]
    strona, od = strona_z(p)
    if sygn:
        n = norm_sygnatury(sygn)
        # Dwa osobne zapytania po indeksach; OR z funkcja upper() gubi indeks i skanuje 3 mln wierszy.
        kol = ("id, danaco_id, sygnatura, sad, sad_typ, rodzaj, data_wyroku, "
               "COALESCE(NULLIF(teza,''), NULLIF(tytul,'')) AS teza, teza_pochodna, tekst_znakow")
        w = c.execute(f"SELECT {kol} FROM orzeczenia WHERE sygnatura_norm=? ORDER BY data_wyroku DESC LIMIT 50", (n,)).fetchall()
        if not w:
            w = c.execute(f"SELECT {kol} FROM orzeczenia WHERE sygnatura=? ORDER BY data_wyroku DESC LIMIT 50", (sygn,)).fetchall()
        return {"razem": len(w), "strona": 1, "na_strone": NA_STRONE, "orzeczenia": [z_danaco_sygnatura(dict(x)) for x in w], "tryb": "sygnatura"}
    war, arg = [], []
    if sad and sad in dict(SADY):
        war.append("o.sad_typ=?"); arg.append(sad)
    if dziedzina:
        # Gałąź „Bez przypisanej dziedziny" drzewa oddaje wiersze z pustą
        # kolumną — 2,1 mln z 3,17 mln orzeczeń nie ma dziedziny wypełnionej.
        if dziedzina == BEZ_DZIEDZINY:
            war.append("(o.dziedzina IS NULL OR TRIM(o.dziedzina)='')")
        else:
            war.append("o.dziedzina=?"); arg.append(dziedzina)
    if sad_nazwa:
        war.append("o.sad=?"); arg.append(sad_nazwa)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", od_d):
        war.append("o.data_wyroku>=?"); arg.append(od_d)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", do_d):
        war.append("o.data_wyroku<=?"); arg.append(do_d)
    if q:
        zap = fts_zapytanie(q)
        gdzie = (" AND " + " AND ".join(war)) if war else ""
        w = c.execute("SELECT o.id, o.danaco_id, o.sygnatura, o.sad, o.sad_typ, o.rodzaj, o.data_wyroku, "
                      "COALESCE(NULLIF(o.teza,''), NULLIF(o.tytul,'')) AS teza, o.teza_pochodna, o.tekst_znakow "
                      f"FROM fts_orzeczenia f JOIN orzeczenia o ON o.id=f.rowid WHERE fts_orzeczenia MATCH ? {gdzie} ORDER BY bm25(fts_orzeczenia) LIMIT ?",
                      [zap] + arg + [LIMIT_FTS]).fetchall()
        return {"razem": len(w), "przyblizone": len(w) >= LIMIT_FTS, "strona": strona, "na_strone": NA_STRONE,
                "orzeczenia": [z_danaco_sygnatura(dict(x)) for x in w[od:od + NA_STRONE]],
                "tryb": "tekst"}
    gdzie = ("WHERE " + " AND ".join(war)) if war else "WHERE o.data_wyroku IS NOT NULL"
    # ZMIANA 07.09.2026 (W-35, ta sama zasada co w czole listy karty): pierwsze
    # idą pozycje Z TEZĄ, bo serwis pokazuje w wykazie samą tezę, a pokrycie
    # tezami załamuje się po 2021 r. — sama kolejność po dacie dawała wykaz
    # złożony z pustych pozycji. Sortowanie po wyrażeniu wymaga jednak
    # przejrzenia całego zbioru, więc stosujemy je WYŁĄCZNIE przy zawężeniu
    # filtrem. Wykaz bez filtru obejmuje 3,17 mln wierszy: tam sortowanie po
    # wyrażeniu trwało ponad 90 s (limit klienta), a § 6 i tak zabrania
    # pokazywania orzecznictwa jedną wielką tabelą — wejściem jest drzewo.
    kolejnosc = ("ORDER BY CASE WHEN COALESCE(NULLIF(TRIM(o.teza),''), "
                 "NULLIF(TRIM(o.tytul),'')) IS NULL THEN 1 ELSE 0 END, "
                 "o.data_wyroku DESC, o.id DESC") if war else \
                "ORDER BY o.data_wyroku DESC, o.id DESC"
    klucz = "orz_count:" + json.dumps(arg)
    razem = z_bufora(klucz, 3600, lambda: c.execute(f"SELECT COUNT(*) FROM orzeczenia o {gdzie}", arg).fetchone()[0])
    w = c.execute("SELECT o.id, o.danaco_id, o.sygnatura, o.sad, o.sad_typ, o.rodzaj, o.data_wyroku, "
                  "COALESCE(NULLIF(o.teza,''), NULLIF(o.tytul,'')) AS teza, o.teza_pochodna, o.tekst_znakow "
                  f"FROM orzeczenia o {gdzie} {kolejnosc} "
                  "LIMIT ? OFFSET ?", arg + [NA_STRONE, min(od, 5000)]).fetchall()
    return {"razem": razem, "strona": strona, "na_strone": NA_STRONE, "orzeczenia": [z_danaco_sygnatura(dict(x)) for x in w], "tryb": "filtry"}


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
    klauzule = c.execute("SELECT k.id, k.numer, k.tresc, k.branza FROM klauzula_orzeczenia ko JOIN klauzule_niedozwolone k ON k.id=ko.klauzula_id WHERE ko.orzeczenie_id=? LIMIT 50", (i,)).fetchall()
    linie = c.execute("SELECT l.id, l.tytul, l.dziedzina FROM linia_orzeczenia lo JOIN linie l ON l.id=lo.linia_id WHERE lo.sygnatura=? LIMIT 20", (o["sygnatura"],)).fetchall()
    # ZMIANA 07.09.2026: kolumna `orzeczenia.status` NIE wychodzi z karty.
    # Rozstrzygnięcie Operatora z 05.09.2026 (DECYZJA-ORZECZENIA-BEZ-
    # WERSJONOWANIA) mówi wprost: orzeczenia nigdy nie mają oznaczeń
    # „aktualne/nieaktualne". W kolumnie siedzą etykiety importu (189 362
    # „aktualna", 13 135 „nieaktualna", 81 552 „podglad-portalms"), które
    # klient mógłby wziąć za stan prawny orzeczenia. Samo oczyszczenie kolumny
    # należy do pozycji P-11; tu zamykamy drogę do użytkownika.
    return {"orzeczenie": z_danaco_sygnatura(
                {**{k: o[k] for k in o.keys() if k not in ("tekst", "status")},
                 "sad_pelny": sad_pelny["sad_norm"] if sad_pelny else o["sad"],
                 "tekst_niepelny": tekst_niepelny(o["tekst"], o["tekst_znakow"])}),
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
    orz = c.execute("SELECT lo.sygnatura, o.id, o.sad_typ, o.data_wyroku, COALESCE(NULLIF(o.teza,''), o.tytul) AS teza FROM linia_orzeczenia lo "
                    "LEFT JOIN orzeczenia o ON o.sygnatura=lo.sygnatura WHERE lo.linia_id=? GROUP BY lo.sygnatura ORDER BY o.data_wyroku DESC LIMIT 100", (int(ident),)).fetchall()
    return {"linia": dict(l), "orzeczenia": [dict(x) for x in orz]}


def op_klauzule(c, p):
    q = (p.get("q", [""])[0] or "").strip()[:200]
    branza = (p.get("branza", [""])[0] or "").strip()[:60]
    strona, od = strona_z(p)
    if q:
        w = c.execute("SELECT k.id, k.numer, k.tresc, k.data_wpisu, k.sygn_sokik, k.data_wyroku, k.branza, k.status_rejestr FROM fts_klauzule f JOIN klauzule_niedozwolone k ON k.id=f.rowid WHERE fts_klauzule MATCH ? ORDER BY bm25(fts_klauzule) LIMIT ?", (fts_zapytanie(q), LIMIT_FTS)).fetchall()
        return {"razem": len(w), "strona": strona, "na_strone": NA_STRONE, "klauzule": [dict(x) for x in w[od:od + NA_STRONE]]}
    war, arg = [], []
    if branza:
        war.append("branza=?"); arg.append(branza.upper())
    gdzie = ("WHERE " + " AND ".join(war)) if war else ""
    razem = c.execute(f"SELECT COUNT(*) FROM klauzule_niedozwolone {gdzie}", arg).fetchone()[0]
    w = c.execute(f"SELECT id, numer, tresc, data_wpisu, sygn_sokik, data_wyroku, branza, status_rejestr FROM klauzule_niedozwolone {gdzie} ORDER BY data_wpisu DESC, id DESC LIMIT ? OFFSET ?", arg + [NA_STRONE, od]).fetchall()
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
    (re.compile(r"^/drzewo$"), lambda c, m, p: op_drzewo(c, p)),
    (re.compile(r"^/drzewo-orzecznictwa$"), lambda c, m, p: op_drzewo_orzecznictwa(c, p)),
    (re.compile(r"^/struktura/(.+)$"), lambda c, m, p: op_struktura(c, m.group(1))),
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
