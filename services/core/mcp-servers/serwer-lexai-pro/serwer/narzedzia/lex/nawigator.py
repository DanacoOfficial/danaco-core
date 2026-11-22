# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
DANACO LEX — nawigator kolekcji źródeł prawa + ślad zapytań (prowenancja)
=========================================================================

Jednolity, cienki interfejs nad `lex.db`. Spina trzy wymiary wyszukiwania i
KAŻDE wywołanie odkłada wpis do śladu zapytań — to rdzeń kontroli Pochodzenia
źródeł prawa: przywołanie przepisu/orzeczenia musi być poprzedzone realnym
wywołaniem nawigatora i rozwiązywać się do źródła z kolekcji.

Wymiary wyszukiwania:
  - DOKŁADNY     — FTS5 unicode61, ranking BM25 (precyzja, frazy, odczyt po kluczu)
  - MORFOLOGICZNY — FTS5 trigram + stemmer (czułość fleksyjna: oszustwo↔oszustwa↔oszustwem)
  - ZNACZENIOWY  — LSA (wyszukiwanie_znaczeniowe): bliskość sensu mimo innych słów

Metody publiczne:
  pokaz_artykul · orzecznictwo_powolujace · pokaz_komentarz · znajdz_linie · szukaj · pakiet
  komplet_wiedzy · wiernosc_cytatu · stan_bazy
"""
from __future__ import annotations

import contextvars
import sqlite3
import sys
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field, asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
try:                                                     # import pakietowy (serwer)
    from . import wyszukiwanie_znaczeniowe as _znacz
    from .morfologia import stem_pl, _RE_TOKEN
except ImportError:                                      # uruchomienie jako skrypt
    import wyszukiwanie_znaczeniowe as _znacz            # type: ignore
    from morfologia import stem_pl, _RE_TOKEN            # type: ignore

# wagi kolumn BM25 — teza/treść waży najmocniej (sygnatura/tytuł pomocniczo)
_BM25_ORZ = "bm25(fts_orzeczenia, 1.0, 2.0, 6.0)"
_BM25_ART = "bm25(fts_artykuly, 3.0, 4.0, 2.0)"
_BM25_KOM = "bm25(fts_komentarze, 2.0, 1.0, 5.0)"


def _fraza_trigram(fraza: str) -> str:
    """Tnij słowa do rdzenia i złóż zapytanie trigramowe (AND), pomijając <3 znaki."""
    rdz = [stem_pl(t) for t in _RE_TOKEN.findall(fraza.lower())]
    termy = [f'"{r}"' for r in rdz if len(r) >= 3]
    return " AND ".join(termy)


def _bezpieczne_fts(fraza: str) -> str:
    """Normalizuje surową frazę do bezpiecznego zapytania FTS5.

    FTS5 traktuje kropkę, ukośnik, myślnik itp. jako składnię zapytania — naturalne
    frazy prawnicze («art. 286 § 1 k.k.», «IV CSK 402/09») wywalają MATCH błędem
    `fts5: syntax error`. Tokenizujemy do słów/cyfr i cytujemy każdy token (AND),
    co odpowiada intencji wyszukiwania wszystkich członów frazy."""
    tokeny = _RE_TOKEN.findall(fraza.lower())
    if not tokeny:
        return '""'
    return " AND ".join(f'"{t}"' for t in tokeny)


@dataclass
class WpisSladu:
    """Pojedynczy wpis śladu zapytań: metoda, argument, wymiar, liczba i źródła trafień."""
    metoda: str
    argument: str
    wymiar: str
    liczba: int
    zrodla: list = field(default_factory=list)
    ms: int = 0


class SladZapytan:
    """Bufor śladu zapytań JEDNEJ sprawy.

    Nawigator pozostaje współdzielony (baza read-only), ale nie nosi śladu —
    wpisy lądują w SladZapytan podpinanym na czas wywołania (`NawigatorLex.slad`).
    Serwer trzyma jeden SladZapytan na katalog sprawy, więc ślady spraw
    obsługiwanych przez ten sam proces się nie mieszają. `zapisano_do` to pozycja
    ostatniej persystencji do akt sprawy — do sprawy wpinamy wyłącznie NOWE wpisy
    (bez duplikacji)."""

    def __init__(self, katalog_sprawy: str = ""):
        self.katalog_sprawy = katalog_sprawy
        self.wpisy: list[WpisSladu] = []
        self.zapisano_do = 0

    def dopisz(self, wpis: WpisSladu) -> None:
        self.wpisy.append(wpis)

    def raport(self) -> list[dict]:
        return [asdict(w) for w in self.wpisy]

    def nowe(self) -> list[dict]:
        """Wpisy jeszcze niespersystowane do akt sprawy."""
        return [asdict(w) for w in self.wpisy[self.zapisano_do:]]

    def oznacz_zapisane(self) -> None:
        """Oznacza obecne wpisy jako spersystowane i ZWALNIA je z bufora: pełny
        ślad żyje już w aktach sprawy, więc bufor długo żyjącego procesu serwera
        nie rośnie bez końca. Wpis dopisany współbieżnie w trakcie zwalniania
        pozostaje w buforze jako nowy (`zapisano_do=0` — `nowe()` zwróci go przy
        następnej persystencji)."""
        zapisane = len(self.wpisy)
        del self.wpisy[:zapisane]
        self.zapisano_do = 0

    def __len__(self) -> int:
        return len(self.wpisy)


# Aktywny ślad zapytań bieżącego kontekstu wykonania: ślad jako pole instancji
# WSPÓŁDZIELONEGO nawigatora mieszał ślady spraw przy współbieżnych narzędziach
# lex_* (wątek B nadpisywał ślad podpięty przez wątek A). ContextVar izoluje
# aktywny ślad per wątek/zadanie; None = bufor domyślny.
_SLAD_AKTYWNY: "contextvars.ContextVar[SladZapytan | None]" = \
    contextvars.ContextVar("danaco_lex_slad", default=None)


class NawigatorLex:
    """Backend kolekcji DANACO LEX (współdzielony; ślad w SladZapytan per sprawa)."""

    def __init__(self, db_path: str | Path):
        # READ-ONLY przez URI: zwykły sqlite3.connect(sciezka) otwiera bazę RW i
        # TWORZY pusty plik, gdy bazy nie ma — dla kolekcji prawnej to maskowałoby
        # brak bazy i otwierało drogę do przypadkowych zapisów. Brak/0 bajtów =
        # jawny błąd, nie pusta baza.
        p = Path(db_path)
        if not p.exists() or p.stat().st_size == 0:
            raise FileNotFoundError(f"kolekcja DANACO LEX niedostepna lub pusta: {p}")
        from urllib.parse import quote
        self._db_sciezka = p
        self._db_uri = "file:" + quote(str(p.resolve()).replace("\\", "/"), safe="/:")
        # Współbieżność: jedno sqlite3.Connection współdzielone przez wątki narzędzi
        # lex_* nie jest bezpieczne wątkowo. Wariant PROSTSZY: połączenie per wątek
        # (threading.local) — baza jest read-only, więc równoległych połączeń może
        # być wiele bez konfliktu i bez blokady wokół każdego zapytania.
        self._lokalne = threading.local()
        self._polaczenia: list[sqlite3.Connection] = []
        self._polaczenia_lock = threading.Lock()
        # Ślad domyślny — wyłącznie dla bezpośredniego użycia nawigatora (testy,
        # CLI, samosprawdzalność). W trybie serwera ślad właściwej sprawy podpina
        # `slad(...)` na czas wywołania (ContextVar): nawigator nie nosi śladu
        # między sprawami ani między wątkami.
        self._slad_domyslny: SladZapytan = SladZapytan()
        self._ma_wymiar_znaczeniowy = bool(self.con.execute(
            "SELECT 1 FROM sqlite_master WHERE name='semantyka_wektory'").fetchone())

    def _polacz(self) -> sqlite3.Connection:
        """Nowe połączenie read-only z kolekcją LEX. `check_same_thread=False`
        wyłącznie po to, by `close()` mogło domknąć połączenia wszystkich wątków —
        każde połączenie i tak wykonuje zapytania tylko w wątku, który je utworzył
        (threading.local)."""
        try:
            con = sqlite3.connect(self._db_uri + "?mode=ro", uri=True,
                                  check_same_thread=False)
        except sqlite3.OperationalError:
            # zgodność wsteczna (środowiska bez wsparcia URI) — plik już istnieje,
            # więc połączenie zwykłe niczego nie utworzy
            con = sqlite3.connect(str(self._db_sciezka), check_same_thread=False)
        con.row_factory = sqlite3.Row
        # strojenie odczytu 23-GB bazy: mmap oddaje odczyty stron jadru
        # (page cache WSPOLNY dla wszystkich polaczen), cache SQLite ~200 MB
        try:
            con.execute("PRAGMA mmap_size=8589934592")
            con.execute("PRAGMA cache_size=-200000")
        except sqlite3.OperationalError:
            pass
        with self._polaczenia_lock:
            self._polaczenia.append(con)
        return con

    @property
    def con(self) -> sqlite3.Connection:
        """Połączenie sqlite BIEŻĄCEGO wątku (tworzone leniwie)."""
        con = getattr(self._lokalne, "con", None)
        if con is None:
            con = self._polacz()
            self._lokalne.con = con
        return con

    # ── ślad zapytań ──
    @property
    def _slad_aktywny(self) -> SladZapytan:
        """Aktywny ślad: ContextVar bieżącego kontekstu wykonania z fallbackiem na
        bufor domyślny nawigatora (bezpośrednie użycie: testy, CLI, samosprawdzalność)."""
        aktywny = _SLAD_AKTYWNY.get()
        return aktywny if aktywny is not None else self._slad_domyslny

    def _dopisz_slad(self, metoda, argument, wymiar, zrodla, t0):
        self._slad_aktywny.dopisz(WpisSladu(metoda, str(argument), wymiar,
                                            len(zrodla), list(zrodla)[:50],
                                            int((time.time() - t0) * 1000)))

    @property
    def slad_wpisy(self) -> list[WpisSladu]:
        """Wpisy AKTYWNEGO śladu."""
        return self._slad_aktywny.wpisy

    def slad(self, slad_sprawy: SladZapytan):
        """Menedżer kontekstu: podpina ślad sprawy na czas wywołań nawigatora.

        Ślad żyje w ContextVar (per wątek/zadanie) — współbieżne narzędzia lex_*
        dwóch spraw nie nadpisują sobie nawzajem aktywnego śladu na współdzielonym
        nawigatorze.

        Użycie (serwer):
            with nav.slad(slad_sprawy):
                pak = nav.pakiet("KK", "286")
        """
        @contextmanager
        def _ctx():
            token = _SLAD_AKTYWNY.set(slad_sprawy)
            try:
                yield slad_sprawy
            finally:
                _SLAD_AKTYWNY.reset(token)
        return _ctx()

    def slad_raport(self) -> list[dict]:
        return self._slad_aktywny.raport()

    # ── 1. ODCZYT PO KLUCZU ──
    def pokaz_artykul(self, akt: str, numer: str) -> dict | None:
        t0 = time.time()
        r = self.con.execute(
            "SELECT oznaczenie,tytul,tekst FROM artykuly WHERE akt_skrot=? AND numer=?",
            (akt, str(numer))).fetchone()
        self._dopisz_slad("pokaz_artykul", f"{akt}:{numer}", "dokladny",
                          [r["oznaczenie"]] if r else [], t0)
        return dict(r) if r else None

    def pokaz_komentarz(self, akt: str, numer: str) -> list[dict]:
        t0 = time.time()
        rows = self.con.execute(
            "SELECT autor,tytul_artykulu,publikacja,tresc,sciezka FROM komentarze "
            "WHERE kodeks=? AND numer_artykulu=?", (akt, str(numer))).fetchall()
        out = [dict(r) for r in rows]
        self._dopisz_slad("pokaz_komentarz", f"{akt}:{numer}", "dokladny",
                          [r["autor"] for r in rows], t0)
        return out

    # ── 2. POWIĄZANIA (powiązania orzecznicze) ──
    def orzecznictwo_powolujace(self, akt: str, numer: str, limit: int = 50,
                 paragraf: str | None = None) -> list[dict]:
        """Orzeczenia powołujące dany przepis (z opcjonalnym zawężeniem po §)."""
        t0 = time.time()
        sql = ("SELECT o.sygnatura,o.sad_typ,o.data_wyroku,op.paragraf,o.danaco_id "
               "FROM orzeczenie_przepisy op JOIN orzeczenia o ON o.id=op.orzeczenie_id "
               "WHERE op.akt_skrot=? AND op.numer=?")
        params: list = [akt, str(numer)]
        if paragraf:
            sql += " AND op.paragraf=?"
            params.append(str(paragraf))
        sql += " ORDER BY o.data_wyroku DESC LIMIT ?"
        params.append(limit)
        rows = self.con.execute(sql, tuple(params)).fetchall()
        out = [dict(r) for r in rows]
        for d in out:
            if d.get("danaco_id"):
                d["ewidencja"] = f"DanacoLex{d.pop('danaco_id')}"
        self._dopisz_slad("orzecznictwo_powolujace", f"{akt}:{numer}", "powiazania",
                          [r["sygnatura"] for r in rows], t0)
        return out

    def znajdz_linie(self, fraza: str, limit: int = 10) -> list[dict]:
        t0 = time.time()
        sql = ("SELECT l.tytul,l.autor,l.zagadnienie,l.liczba_cytowanych "
               "FROM fts_linie f JOIN linie l ON l.id=f.rowid "
               "WHERE fts_linie MATCH ? ORDER BY bm25(fts_linie) LIMIT ?")
        try:
            rows = self.con.execute(sql, (fraza, limit)).fetchall()
        except sqlite3.OperationalError:
            # fraza z kropką/ukośnikiem itp. = błąd składni FTS5 — powtórz bezpiecznie
            rows = self.con.execute(sql, (_bezpieczne_fts(fraza), limit)).fetchall()
        out = [dict(r) for r in rows]
        self._dopisz_slad("znajdz_linie", fraza, "dokladny", [r["tytul"] for r in rows], t0)
        return out

    # ── 3. WYSZUKIWANIE TEKSTOWE (dokładne + morfologiczne) ──
    def szukaj_tekst(self, fraza: str, typ: str = "orzeczenie", limit: int = 10) -> list[dict]:
        t0 = time.time()
        tab = {"orzeczenie": ("fts_orzeczenia", "orzeczenia", _BM25_ORZ, "sygnatura"),
               "artykul": ("fts_artykuly", "artykuly", _BM25_ART, "oznaczenie"),
               "komentarz": ("fts_komentarze", "komentarze", _BM25_KOM, "id")}.get(typ)
        if tab is None:
            raise ValueError(
                f"nieznany typ wyszukiwania: {typ!r}; dozwolone: orzeczenie/artykul/komentarz")
        fts, baza, bm25, etyk = tab
        # ujawnianie stopniowe: zwrotka niesie migawkę i ewidencję, nie pełne
        # teksty (te podaje lex_orzecznictwo/lex_eksport na wyraźne żądanie)
        kolumny = {
            "orzeczenia": "b.id, b.sygnatura, b.sad, b.sad_typ, b.data_wyroku, "
                          "b.dziedzina, b.danaco_id, b.tekst_znakow, "
                          "substr(COALESCE(b.teza, b.tekst),1,500) AS migawka",
            "artykuly": "b.id, b.oznaczenie, b.tytul, "
                        "substr(b.tekst,1,500) AS migawka",
            "komentarze": "b.id, b.kodeks, b.numer_artykulu, b.autor, "
                          "substr(b.tresc,1,500) AS migawka",
        }[baza]
        # wymiar dokładny (fraza z interpunkcją → bezpieczna wersja tokenizowana;
        # frazy typu «art. 286 § 1 k.k.» / «IV CSK 402/09» to błąd składni FTS5)
        sql = (f"SELECT {kolumny} FROM {fts} f JOIN {baza} b ON b.id=f.rowid "
               f"WHERE {fts} MATCH ? ORDER BY {bm25} LIMIT ?")
        try:
            rows = self.con.execute(sql, (fraza, limit)).fetchall()
        except sqlite3.OperationalError:
            rows = self.con.execute(sql, (_bezpieczne_fts(fraza), limit)).fetchall()
        wymiar = "dokladny"
        # gdy mało trafień — dołóż morfologiczny (trigram na rdzeniach)
        if len(rows) < limit:
            tq = _fraza_trigram(fraza)
            if tq:
                widziane = {r["id"] for r in rows}
                extra = self.con.execute(
                    f"SELECT {kolumny} FROM {fts}_tri f JOIN {baza} b ON b.id=f.rowid "
                    f"WHERE {fts}_tri MATCH ? LIMIT ?", (tq, limit * 3)).fetchall()
                for r in extra:
                    if r["id"] not in widziane:
                        rows.append(r); widziane.add(r["id"])
                        if len(rows) >= limit:
                            break
                if extra:
                    wymiar = "dokladny+morfologiczny"
        out = [dict(r) for r in rows[:limit]]
        for d in out:                       # cytowanie ewidencją własną
            if d.get("danaco_id"):
                d["ewidencja"] = f"DanacoLex{d.pop('danaco_id')}"
        self._dopisz_slad("szukaj_tekst", fraza, wymiar,
                          [r.get(etyk, r.get("id")) for r in out], t0)
        return out

    # ── 4. WYSZUKIWANIE ZNACZENIOWE (LSA) ──
    def szukaj_znaczeniowo(self, fraza: str, typ: str | None = "orzeczenie",
                           limit: int = 10) -> list[dict]:
        t0 = time.time()
        if not self._ma_wymiar_znaczeniowy:
            return []
        traf = _znacz.szukaj(self.con, fraza, limit, typ)
        out = []
        for tp, rid, sim in traf:
            # każde trafienie znaczeniowe niesie podstawę prowenancji
            # (sygnatura/ewidencja) — wynik zawsze rozwiązuje się do źródła.
            tab = {"orzeczenie": ("orzeczenia", "sygnatura,sad_typ,data_wyroku,danaco_id,substr(teza,1,200) teza"),
                   "komentarz": ("komentarze", "kodeks,numer_artykulu,autor"),
                   "linia": ("linie", "tytul,autor"),
                   "artykul": ("artykuly", "oznaczenie,tytul")}[tp]
            r = self.con.execute(f"SELECT {tab[1]} FROM {tab[0]} WHERE id=?", (rid,)).fetchone()
            d = dict(r) if r else {}
            if d.get("danaco_id"):
                d["ewidencja"] = f"DanacoLex{d.pop('danaco_id')}"
            d["_typ"] = tp; d["_id"] = rid; d["_podobienstwo"] = round(sim, 3)
            out.append(d)
        self._dopisz_slad("szukaj_znaczeniowo", fraza, "znaczeniowy",
                          [d.get("sygnatura") or d.get("oznaczenie") or d.get("tytul") for d in out], t0)
        return out

    # ── 5. SZUKAJ HYBRYDOWY (jedno wejście) ──
    def szukaj(self, fraza: str, typ: str = "orzeczenie", limit: int = 10) -> dict:
        """Łączy wymiar tekstowy i znaczeniowy; zwraca obie listy.
        Nieznany `typ` → strukturalny błąd (nie goły wyjątek wychodzący z narzędzia)."""
        if typ not in ("orzeczenie", "artykul", "komentarz"):
            return {"fraza": fraza, "typ": typ, "tekstowo": [], "znaczeniowo": [],
                    "_blad": f"nieznany typ: {typ}",
                    "dozwolone": ["orzeczenie", "artykul", "komentarz"]}
        tekst = self.szukaj_tekst(fraza, typ, limit)
        znacz = self.szukaj_znaczeniowo(fraza, typ, limit) if self._ma_wymiar_znaczeniowy else []
        return {"fraza": fraza, "typ": typ, "tekstowo": tekst, "znaczeniowo": znacz}

    # ── 6. PAKIET — komplet wiedzy o przepisie (wymusza pełną obudowę) ──
    def pakiet(self, akt: str, numer: str) -> dict:
        """Przepis + orzecznictwo (powiązania) + komentarze + linie — jedno wywołanie."""
        t0 = time.time()
        przepis = self.pokaz_artykul(akt, numer)
        orzecznictwo = self.orzecznictwo_powolujace(akt, numer)
        komentarze = self.pokaz_komentarz(akt, numer)
        try:                                  # MATCH z surowym akt/numer — cudzysłów
            linie = self.znajdz_linie(f'"{akt}" "{numer}"', 5)  # rozbiłby składnię FTS5
        except sqlite3.OperationalError:
            linie = []
        pak = {"przepis": przepis, "orzecznictwo": orzecznictwo,
               "komentarze": komentarze, "linie": linie}
        # Nieistniejący przepis: jawny marker braku (spójnie z pokaz_artykul), by
        # konsument nie traktował pustego pakietu jak potwierdzonego braku regulacji.
        if przepis is None:
            pak["_brak_przepisu"] = True
        self._dopisz_slad("pakiet", f"{akt}:{numer}", "agregat", [f"{akt} {numer}"], t0)
        return pak

    def komplet_wiedzy(self, akt: str, numer: str) -> dict:
        return self.pakiet(akt, numer)

    # ── 7. WIERNOŚĆ PRZYWOŁANIA (kontrola Wierności przywołań) ──
    def wiernosc_cytatu(self, teza_pisma: str, sygnatura: str) -> dict:
        """Wierność przywołania: cosine(teza_pisma, teza_orzeczenia) w przestrzeni LSA.

        Wejście dla kontroli Wierności przywołań — wykrywa cytat, którego treść nie
        wynika z tezy orzeczenia (sygnatura istnieje, ale teza pisma się z nią
        rozjeżdża). Nie zastępuje oceny merytorycznej prowadzącego. Zwraca:
        {sygnatura, podobienstwo, status}. Status:
        ZGODNE (>=0.5) / WATPLIWE (0.3-0.5) / NIEZGODNE (<0.3) /
        BRAK_WYMIARU_ZNACZENIOWEGO / NIE_ZNALEZIONO / BRAK_WEKTORA.

        Liczy MAX cosinus po WSZYSTKICH orzeczeniach danej sygnatury (duplikaty
        sygnatur o różnych tezach) — inaczej pierwszy wiersz dawałby fałszywe
        NIEZGODNE wobec innego orzeczenia i przepuszczał niezgodny cytat trafiający
        w inną tezę. Istnienie sygnatury sprawdzane PRZED wymiarem znaczeniowym —
        brak sygnatury = NIE_ZNALEZIONO niezależnie od LSA."""
        t0 = time.time()
        rows = self.con.execute(
            "SELECT id, data_wyroku, lex_nr FROM orzeczenia WHERE sygnatura=?",
            (sygnatura,)).fetchall()
        if not rows:
            self._dopisz_slad("wiernosc_cytatu", sygnatura, "znaczeniowy", [], t0)
            return {"sygnatura": sygnatura, "podobienstwo": None, "status": "NIE_ZNALEZIONO"}
        if not self._ma_wymiar_znaczeniowy:
            self._dopisz_slad("wiernosc_cytatu", sygnatura, "znaczeniowy", [sygnatura], t0)
            return {"sygnatura": sygnatura, "podobienstwo": None,
                    "status": "BRAK_WYMIARU_ZNACZENIOWEGO",
                    "orzeczen_dopasowanych": len(rows)}
        qv = _znacz.wektor_zapytania(self.con, teza_pisma)
        if qv is None:
            self._dopisz_slad("wiernosc_cytatu", sygnatura, "znaczeniowy", [sygnatura], t0)
            return {"sygnatura": sygnatura, "podobienstwo": None, "status": "BRAK_WEKTORA",
                    "orzeczen_dopasowanych": len(rows)}
        import numpy as _np
        najlepszy = None   # (sim, row)
        ocenionych = 0
        for r in rows:
            vrow = self.con.execute(
                "SELECT vec FROM semantyka_wektory WHERE typ='orzeczenie' AND ref_id=?",
                (r["id"],)).fetchone()
            if vrow is None:
                continue
            dv = _np.frombuffer(vrow["vec"], dtype=_np.float32)
            nrm = float(_np.linalg.norm(dv))
            sim = (float(dv @ qv) / nrm) if nrm > 0 else 0.0
            ocenionych += 1
            if najlepszy is None or sim > najlepszy[0]:
                najlepszy = (sim, r)
        if najlepszy is None:
            self._dopisz_slad("wiernosc_cytatu", sygnatura, "znaczeniowy", [sygnatura], t0)
            return {"sygnatura": sygnatura, "podobienstwo": None, "status": "BRAK_WEKTORA",
                    "orzeczen_dopasowanych": len(rows)}
        sim, r = najlepszy
        status = "ZGODNE" if sim >= 0.5 else ("WATPLIWE" if sim >= 0.3 else "NIEZGODNE")
        wynik = {"sygnatura": sygnatura, "podobienstwo": round(sim, 3), "status": status,
                 "data_wyroku": r["data_wyroku"], "lex_nr": r["lex_nr"],
                 "orzeczen_dopasowanych": len(rows), "orzeczen_ocenionych": ocenionych}
        if len(rows) > 1:
            # sygnatura niejednoznaczna — wynik to MAX po wszystkich tezach
            wynik["niejednoznacznosc"] = True
        self._dopisz_slad("wiernosc_cytatu", sygnatura, "znaczeniowy", [sygnatura], t0)
        return wynik

    def stan_bazy(self) -> dict:
        """Liczy na żywo zawartość kolekcji (jedno źródło prawdy dla statystyk)."""
        def _n(tab):
            try:
                return self.con.execute(f"SELECT COUNT(*) FROM {tab}").fetchone()[0]
            except sqlite3.Error:           # brak tabeli/uszkodzona baza — None
                return None
        return {
            "akty": _n("akty"), "artykuly": _n("artykuly"),
            "orzeczenia": _n("orzeczenia"), "orzeczenie_przepisy": _n("orzeczenie_przepisy"),
            "komentarze": _n("komentarze"), "linie": _n("linie"),
            "wektory_znaczeniowe": _n("semantyka_wektory"),
            "ma_wymiar_znaczeniowy": self._ma_wymiar_znaczeniowy,
        }

    def close(self):
        """Zamyka połączenia WSZYSTKICH wątków (możliwe dzięki
        check_same_thread=False — zob. _polacz)."""
        with self._polaczenia_lock:
            polaczenia, self._polaczenia = self._polaczenia, []
        for con in polaczenia:
            try:
                con.close()
            except sqlite3.Error:
                pass
        self._lokalne = threading.local()


# ── szybki self-test / demo ──
if __name__ == "__main__":
    import argparse, json
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    nav = NawigatorLex(a.db)
    if a.demo:
        print("# pokaz_artykul KK 286")
        art = nav.pokaz_artykul("KK", "286")
        if art:
            print("  ", art["oznaczenie"], "—", art["tytul"])
        print("# orzecznictwo_powolujace KK 286 (powiazania, top3)")
        for r in nav.orzecznictwo_powolujace("KK", "286", 3):
            print("  ", r["sygnatura"], r["sad_typ"], "§", r["paragraf"])
        print("# szukaj_tekst 'oszustwo' (dokladny+morfologiczny)")
        for r in nav.szukaj_tekst("oszustwo", "orzeczenie", 3):
            print("  ", r["sygnatura"])
        print("# szukaj_znaczeniowo 'oklamanie dla zysku' (LSA)")
        for r in nav.szukaj_znaczeniowo("oklamanie dla zysku majatkowego", "orzeczenie", 3):
            print("  ", r.get("sygnatura"), r.get("_podobienstwo"))
        print("# pakiet KK 286 — liczby")
        p = nav.pakiet("KK", "286")
        print("   przepis:", bool(p["przepis"]), "| orzeczen:", len(p["orzecznictwo"]),
              "| komentarzy:", len(p["komentarze"]), "| linii:", len(p["linie"]))
        print("\n# slad zapytan:")
        print(json.dumps(nav.slad_raport(), ensure_ascii=False, indent=1)[:900])
    nav.close()
