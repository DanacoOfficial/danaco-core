# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
DANACO LEX — nawigator oparty o API LEX v2 (PostgreSQL `lex`, danaco-server)
============================================================================

Zastępuje `NawigatorLex` (plik `lex.db`) tam, gdzie baza kolekcji źródeł prawa
stoi w PostgreSQL i jest udostępniana przez API LEX v2 (127.0.0.1:8761, dawniej
`api_lex_v2.py`). Klasa dziedziczy po `NawigatorLex` wyłącznie mechanizm śladu
zapytań (prowenancja: `slad`, `_dopisz_slad`, `slad_wpisy`, `slad_raport`), a
każdą metodę odczytu realizuje przez HTTP, zwracając ten sam kształt danych co
nawigator SQLite. Dzięki temu bez zmian działają narzędzia `lex_*`, kontrola
Pochodzenia źródeł (ślad wpinany w rejestr sprawy) i kontrola Wierności
przywołań.

Włączanie: zmienna DANACO_LEX_API_URL (np. http://127.0.0.1:8761) i token
DANACO_LEX_TOKEN (nagłówek X-Danaco-Lex-Token). Brak tokenu = odmowa startu
(fail-closed, jak klient API LEX).

Odwzorowania różnic kontraktu (świadome, opisane tu, nie w kodzie wywołującym):
  • orzecznictwo przepisu — z trasy /pakiet (orzeczenia powołujące jednostkę), nie
    z wyszukiwania frazą; zawężenie po § nie jest w API dostępne (pole
    `uwaga_paragraf` zamiast cichego zawężenia),
  • wyszukiwanie — API zwraca listę scaloną; elementy z warstwą wektorową/pojęciową
    trafiają do `znaczeniowo`, reszta do `tekstowo`,
  • wierność — statusy API (WIERNY/PARAFRAZA/SLABY/NACIAGANY) są tłumaczone na
    słownik kontroli (ZGODNE/WATPLIWE/NIEZGODNE); „naciągane" przywołanie ma
    podobieństwo przycięte poniżej progu kontroli, żeby zostało wychwycone.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

try:                                                    # import pakietowy (serwer)
    from serwer.rdzen.odpowiedz import DanacoBlad       # type: ignore
except Exception:                                       # noqa: BLE001
    try:
        from ._odpowiedz import DanacoBlad              # type: ignore
    except ImportError:
        from _odpowiedz import DanacoBlad               # type: ignore

from .nawigator import NawigatorLex, SladZapytan

ADRES_DOMYSLNY = "http://127.0.0.1:8761"
ZMIENNA_ADRES = "DANACO_LEX_API_URL"
ZMIENNA_TOKEN = "DANACO_LEX_TOKEN"

# Pas bezpieczeństwa progu kontroli wierności: wartość poniżej
# progi.WIERNOSC_PROG_PODOBIENSTWA (0,3) oznacza „zniekształcone".
_PODOBIENSTWO_NACIAGANE_MAX = 0.29

_TYP_ZAKRES = {"orzeczenie": "orzecznictwo", "artykul": "przepisy", "komentarz": "komentarze"}
_WARSTWY_ZNACZENIOWE = {"wektorowy", "wektor", "wektorowa", "pojeciowy", "pojeciowa",
                        "pojeciowo", "znaczeniowy", "znaczeniowa", "semantyczny"}


def wlaczony() -> bool:
    """Czy skonfigurowano backend API LEX v2."""
    return bool(os.environ.get(ZMIENNA_ADRES, "").strip())


def _ewidencja(rekord_id) -> str | None:
    return f"DanacoLex{rekord_id}" if rekord_id not in (None, "") else None


def _norm_skrot(s: str) -> str:
    return "".join(ch for ch in str(s).lower() if ch.isalnum())


class NawigatorApi(NawigatorLex):
    """Backend kolekcji DANACO LEX przez API LEX v2 (ślad zapytań jak w NawigatorLex)."""

    tryb_api = True

    def __init__(self, url: str | None = None, token: str | None = None) -> None:
        # Celowo bez NawigatorLex.__init__ (tamten otwiera plik SQLite): tu ustawiamy
        # tylko ślad domyślny, którego używa odziedziczony mechanizm prowenancji.
        self._slad_domyslny = SladZapytan()
        self.url = (url or os.environ.get(ZMIENNA_ADRES) or ADRES_DOMYSLNY).strip().rstrip("/")
        self.token = (token or os.environ.get(ZMIENNA_TOKEN) or "").strip()
        if not self.token:
            raise DanacoBlad(
                "LEX_API_BRAK_TOKENU",
                f"{ZMIENNA_TOKEN} nie jest ustawiony — klient API LEX odmawia pracy (fail-closed).",
                {"adres": self.url})
        self.limit_szukania = float(os.environ.get("DANACO_LEX_KLIENT_LIMIT_S", "60"))
        self.limit_odczytu = float(os.environ.get("DANACO_LEX_KLIENT_ODCZYT_S", "30"))
        self._ma_wymiar_znaczeniowy = True            # potwierdza stan_bazy() na żywo

    # ── transport ────────────────────────────────────────────────────────────
    def _zadanie(self, metoda: str, sciezka: str, dane: dict | None, limit_s: float) -> dict:
        naglowki = {"X-Danaco-Lex-Token": self.token,
                    "User-Agent": "danaco-lexai-pro/nawigator-api"}
        tresc = None
        if dane is not None:
            tresc = json.dumps(dane, ensure_ascii=False).encode("utf-8")
            naglowki["Content-Type"] = "application/json; charset=utf-8"
        ostatni: Exception | None = None
        for proba in (1, 2):                           # jedno ponowienie przy błędzie sieci
            zad = urllib.request.Request(self.url + sciezka, data=tresc,
                                         method=metoda, headers=naglowki)
            try:
                with urllib.request.urlopen(zad, timeout=limit_s) as odp:
                    surowe = odp.read()
                break
            except urllib.error.HTTPError as e:
                przyczyna = ""
                try:
                    przyczyna = json.loads(e.read().decode("utf-8")).get("przyczyna", "")
                except Exception:                      # noqa: BLE001
                    pass
                if e.code >= 500 and proba == 1:
                    ostatni = e
                    time.sleep(0.5)
                    continue
                raise DanacoBlad(
                    "LEX_API_ODRZUCONE",
                    f"API LEX odrzuciło żądanie {sciezka} (kod {e.code})"
                    + (f": {przyczyna}" if przyczyna else ""),
                    {"kod": e.code, "sciezka": sciezka})
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                ostatni = e
                if proba == 1:
                    time.sleep(0.5)
                    continue
                raise DanacoBlad(
                    "LEX_API_NIEDOSTEPNE",
                    f"API LEX niedostępne ({type(e).__name__}: {e}) — narzędzia lex_* "
                    "nie mają bazy; wstrzymaj czynności oparte na źródłach prawa.",
                    {"adres": self.url, "sciezka": sciezka})
        else:                                          # pętla wyczerpana bez break
            raise DanacoBlad("LEX_API_NIEDOSTEPNE",
                             f"API LEX niedostępne: {ostatni}", {"adres": self.url})
        try:
            wynik = json.loads(surowe.decode("utf-8"))
        except ValueError:
            raise DanacoBlad("LEX_API_ODPOWIEDZ", "API LEX zwróciło odpowiedź, która nie jest JSON",
                             {"sciezka": sciezka})
        if not isinstance(wynik, dict):
            raise DanacoBlad("LEX_API_ODPOWIEDZ",
                             "API LEX zwróciło odpowiedź o nieoczekiwanym kształcie",
                             {"sciezka": sciezka})
        if wynik.get("blad"):
            raise DanacoBlad("LEX_API_BLAD", f"API LEX: {wynik['blad']}", {"sciezka": sciezka})
        return wynik

    def _post(self, sciezka: str, dane: dict, limit_s: float | None = None) -> dict:
        return self._zadanie("POST", sciezka, dane, limit_s or self.limit_odczytu)

    def _get(self, sciezka: str, limit_s: float | None = None) -> dict:
        return self._zadanie("GET", sciezka, None, limit_s or self.limit_odczytu)

    # ── 1. odczyt po kluczu ──────────────────────────────────────────────────
    @staticmethod
    def _niezgodny_akt(zadany: str, wynik: dict) -> bool:
        """Czy API rozpoznało inny akt niż wskazany skrótem (rozpoznawanie nazw jest
        rozmyte — ostrzegamy zamiast po cichu podstawić obcy akt)."""
        skrot = wynik.get("akt_skrot")
        if not skrot or not zadany:
            return False
        z, s = _norm_skrot(zadany), _norm_skrot(skrot)
        if z == s:
            return False
        nazwa = _norm_skrot(wynik.get("akt") or "")
        return not (z in nazwa and len(z) > 4)         # pełna nazwa aktu jest dozwolona

    def pokaz_artykul(self, akt: str, numer: str) -> dict | None:
        t0 = time.time()
        r = self._post("/artykul", {"akt": akt, "jednostka": str(numer)})
        if not r.get("znaleziono"):
            self._dopisz_slad("pokaz_artykul", f"{akt}:{numer}", "dokladny", [], t0)
            return None
        wynik = {k: v for k, v in r.items() if k not in ("znaleziono", "_czas_ms")}
        wynik["tytul"] = r.get("tytul_aktu") or r.get("tytul")
        wynik["tekst"] = r.get("tekst") or r.get("tresc")
        if self._niezgodny_akt(akt, r):
            wynik["uwaga_dopasowania"] = (
                f"wskazano akt „{akt}”, API rozpoznało „{r.get('akt_skrot')}” "
                f"({r.get('akt')}) — zweryfikuj skrót aktu")
        self._dopisz_slad("pokaz_artykul", f"{akt}:{numer}", "dokladny",
                          [r.get("oznaczenie")] if r.get("oznaczenie") else [], t0)
        return wynik

    def pokaz_komentarz(self, akt: str, numer: str) -> list[dict]:
        t0 = time.time()
        r = self._post("/komentarz", {"akt": akt, "jednostka": str(numer)})
        out = [dict(k) for k in (r.get("komentarze") or [])]
        self._dopisz_slad("pokaz_komentarz", f"{akt}:{numer}", "dokladny",
                          [k.get("autor") for k in out], t0)
        return out

    # ── 2. powiązania (orzeczenia powołujące przepis) ────────────────────────
    @staticmethod
    def _wiersz_orzeczenia(o: dict) -> dict:
        d = {"id": o.get("id") or o.get("_id"),
             "sygnatura": o.get("sygnatura"), "sad": o.get("sad"),
             "sad_typ": o.get("sad_typ"), "data_wyroku": o.get("data_wyroku"),
             "rodzaj": o.get("rodzaj"), "dziedzina": o.get("dziedzina"),
             "paragraf": None, "teza": o.get("teza"),
             "identyfikator_stabilny": o.get("identyfikator_stabilny"),
             "przypis": o.get("przypis")}
        d["ewidencja"] = _ewidencja(d["id"])
        return d

    def _pakiet_api(self, akt: str, numer: str) -> dict:
        return self._post("/pakiet", {"zagadnienie": f"{akt} art. {numer}"}, self.limit_szukania)

    def orzecznictwo_powolujace(self, akt: str, numer: str, limit: int = 50,
                                paragraf: str | None = None) -> list[dict]:
        t0 = time.time()
        r = self._pakiet_api(akt, numer)
        if r.get("trasa") != "klucz-przepis":          # nie rozpoznano przepisu — brak powiązań
            self._dopisz_slad("orzecznictwo_powolujace", f"{akt}:{numer}", "powiazania", [], t0)
            return []
        out = [self._wiersz_orzeczenia(o) for o in (r.get("orzecznictwo") or [])][:max(0, int(limit))]
        if paragraf:
            for d in out:
                d["uwaga_paragraf"] = (f"API LEX nie zawęża po § ({paragraf}); "
                                       "lista obejmuje cały przepis")
        self._dopisz_slad("orzecznictwo_powolujace", f"{akt}:{numer}", "powiazania",
                          [d["sygnatura"] for d in out], t0)
        return out

    def znajdz_linie(self, fraza: str, limit: int = 10) -> list[dict]:
        t0 = time.time()
        r = self._post("/szukaj", {"zapytanie": fraza, "zakres": "linie", "liczba": int(limit)},
                       self.limit_szukania)
        out = [{"tytul": x.get("tytul"), "autor": x.get("autor"),
                "zagadnienie": x.get("zagadnienie"),
                "liczba_cytowanych": x.get("orzeczen"), "id": x.get("id")}
               for x in (r.get("scalone") or [])][:limit]
        self._dopisz_slad("znajdz_linie", fraza, "dokladny", [x["tytul"] for x in out], t0)
        return out

    # ── 3/4. wyszukiwanie ────────────────────────────────────────────────────
    @staticmethod
    def _wiersz_wyniku(typ: str, x: dict) -> dict:
        if typ == "orzeczenie":
            d = {"id": x.get("id") or x.get("_id"), "sygnatura": x.get("sygnatura"),
                 "sad": x.get("sad"), "sad_typ": x.get("sad_typ"),
                 "data_wyroku": x.get("data_wyroku"), "dziedzina": x.get("dziedzina"),
                 "tekst_znakow": x.get("tekst_znakow"),
                 "migawka": (x.get("_migawka") or x.get("teza") or "")[:500]}
            d["ewidencja"] = _ewidencja(d["id"])
        elif typ == "artykul":
            d = {"id": x.get("_id_wewnetrzny") or x.get("id"), "oznaczenie": x.get("oznaczenie"),
                 "akt_skrot": x.get("akt_skrot"), "tytul": x.get("tytul_aktu") or x.get("tytul"),
                 "migawka": (x.get("_migawka") or x.get("tekst") or "")[:500]}
        else:                                           # komentarz
            d = {"id": x.get("id") or x.get("_id"), "kodeks": x.get("kodeks"),
                 "numer_artykulu": x.get("numer_artykulu"), "autor": x.get("autor"),
                 "migawka": (x.get("_migawka") or x.get("tresc") or "")[:500]}
        return d

    def _szukaj_api(self, fraza: str, typ: str, limit: int) -> tuple[list[dict], list[dict], dict]:
        """Jedno wywołanie /szukaj; zwraca (tekstowo, znaczeniowo, odpowiedź surowa)."""
        zakres = _TYP_ZAKRES[typ]
        r = self._post("/szukaj", {"zapytanie": fraza, "zakres": zakres, "liczba": int(limit)},
                       self.limit_szukania)
        tekst, znacz, widziane = [], [], set()
        for grupa, domyslnie_znacz in (("tekstowo", False), ("pojeciowo", True),
                                       ("scalone", False)):
            for x in (r.get(grupa) or []):
                klucz = x.get("_id") or x.get("id") or x.get("oznaczenie")
                if klucz in widziane:
                    continue
                widziane.add(klucz)
                warstwy = {str(w).lower() for w in (x.get("_warstwy") or [])}
                d = self._wiersz_wyniku(typ, x)
                if domyslnie_znacz or (warstwy & _WARSTWY_ZNACZENIOWE):
                    d["_typ"], d["_id"] = typ, d.get("id")
                    d["_podobienstwo"] = round(float(x.get("_ranga") or 0.0), 3)
                    znacz.append(d)
                else:
                    tekst.append(d)
        return tekst[:limit], znacz[:limit], r

    def szukaj_tekst(self, fraza: str, typ: str = "orzeczenie", limit: int = 10) -> list[dict]:
        if typ not in _TYP_ZAKRES:
            raise ValueError(
                f"nieznany typ wyszukiwania: {typ!r}; dozwolone: orzeczenie/artykul/komentarz")
        t0 = time.time()
        tekst, _znacz, _r = self._szukaj_api(fraza, typ, limit)
        etyk = {"orzeczenie": "sygnatura", "artykul": "oznaczenie", "komentarz": "id"}[typ]
        self._dopisz_slad("szukaj_tekst", fraza, "dokladny",
                          [d.get(etyk, d.get("id")) for d in tekst], t0)
        return tekst

    def szukaj_znaczeniowo(self, fraza: str, typ: str | None = "orzeczenie",
                           limit: int = 10) -> list[dict]:
        typ = typ or "orzeczenie"
        if typ not in _TYP_ZAKRES:
            return []
        t0 = time.time()
        _tekst, znacz, _r = self._szukaj_api(fraza, typ, limit)
        self._dopisz_slad("szukaj_znaczeniowo", fraza, "znaczeniowy",
                          [d.get("sygnatura") or d.get("oznaczenie") or d.get("tytul") for d in znacz], t0)
        return znacz

    def szukaj(self, fraza: str, typ: str = "orzeczenie", limit: int = 10) -> dict:
        if typ not in _TYP_ZAKRES:
            return {"fraza": fraza, "typ": typ, "tekstowo": [], "znaczeniowo": [],
                    "_blad": f"nieznany typ: {typ}",
                    "dozwolone": ["orzeczenie", "artykul", "komentarz"]}
        t0 = time.time()
        tekst, znacz, r = self._szukaj_api(fraza, typ, limit)
        etyk = {"orzeczenie": "sygnatura", "artykul": "oznaczenie", "komentarz": "id"}[typ]
        self._dopisz_slad("szukaj_tekst", fraza, "dokladny",
                          [d.get(etyk, d.get("id")) for d in tekst], t0)
        if znacz:
            self._dopisz_slad("szukaj_znaczeniowo", fraza, "znaczeniowy",
                              [d.get("sygnatura") or d.get("oznaczenie") or d.get("tytul")
                               for d in znacz], t0)
        return {"fraza": fraza, "typ": typ, "tekstowo": tekst, "znaczeniowo": znacz,
                "trasa_api": r.get("trasa")}

    # ── 6. pakiet ────────────────────────────────────────────────────────────
    def pakiet(self, akt: str, numer: str) -> dict:
        t0 = time.time()
        r = self._pakiet_api(akt, numer)
        if r.get("trasa") != "klucz-przepis" or not r.get("przepis"):
            # API zeszło na wyszukiwanie opisowe — wyniki nie dotyczą wskazanego przepisu.
            pak = {"przepis": None, "orzecznictwo": [], "komentarze": [], "linie": [],
                   "_brak_przepisu": True}
            self._dopisz_slad("pokaz_artykul", f"{akt}:{numer}", "dokladny", [], t0)
            self._dopisz_slad("pakiet", f"{akt}:{numer}", "agregat", [f"{akt} {numer}"], t0)
            return pak
        p = r["przepis"]
        przepis = {k: v for k, v in p.items() if k not in ("znaleziono", "_czas_ms")}
        przepis["tytul"] = p.get("tytul_aktu") or p.get("tytul")
        przepis["tekst"] = p.get("tekst") or p.get("tresc")
        if self._niezgodny_akt(akt, p):
            przepis["uwaga_dopasowania"] = (
                f"wskazano akt „{akt}”, API rozpoznało „{p.get('akt_skrot')}” "
                f"({p.get('akt')}) — zweryfikuj skrót aktu")
        orz = [self._wiersz_orzeczenia(o) for o in (r.get("orzecznictwo") or [])]
        kom = [dict(k) for k in (r.get("komentarze") or [])]
        linie = [{"tytul": x.get("tytul"), "autor": x.get("autor"),
                  "zagadnienie": x.get("zagadnienie"),
                  "liczba_cytowanych": x.get("orzeczen"), "id": x.get("id")}
                 for x in (r.get("linie") or [])][:5]
        pak = {"przepis": przepis, "orzecznictwo": orz, "komentarze": kom, "linie": linie,
               "liczba_orzeczen": r.get("liczba_orzeczen")}
        ms = t0
        self._dopisz_slad("pokaz_artykul", f"{akt}:{numer}", "dokladny",
                          [p.get("oznaczenie")] if p.get("oznaczenie") else [], ms)
        self._dopisz_slad("orzecznictwo_powolujace", f"{akt}:{numer}", "powiazania",
                          [d["sygnatura"] for d in orz], ms)
        self._dopisz_slad("pokaz_komentarz", f"{akt}:{numer}", "dokladny",
                          [k.get("autor") for k in kom], ms)
        self._dopisz_slad("znajdz_linie", f'"{akt}" "{numer}"', "dokladny",
                          [x["tytul"] for x in linie], ms)
        self._dopisz_slad("pakiet", f"{akt}:{numer}", "agregat", [f"{akt} {numer}"], t0)
        return pak

    # ── 7. wierność przywołania ──────────────────────────────────────────────
    def wiernosc_cytatu(self, teza_pisma: str, sygnatura: str) -> dict:
        t0 = time.time()
        r = self._post("/wiernosc", {"teza": teza_pisma, "sygnatura": sygnatura}, self.limit_szukania)
        status_api = str(r.get("status") or "")
        pod = r.get("podobienstwo")
        if status_api == "NIE_ZNALEZIONO":
            self._dopisz_slad("wiernosc_cytatu", sygnatura, "znaczeniowy", [], t0)
            return {"sygnatura": sygnatura, "podobienstwo": None, "status": "NIE_ZNALEZIONO"}
        if status_api == "BRAK_TRESCI" or pod is None:
            self._dopisz_slad("wiernosc_cytatu", sygnatura, "znaczeniowy", [sygnatura], t0)
            return {"sygnatura": r.get("sygnatura") or sygnatura, "podobienstwo": None,
                    "status": "BRAK_WEKTORA", "status_api": status_api,
                    "uwaga": "orzeczenie bez treści źródłowej w bazie — wierność nieoceniona"}
        pod = float(pod)
        status = {"WIERNY": "ZGODNE", "PARAFRAZA": "ZGODNE", "SLABY": "WATPLIWE",
                  "NACIAGANY": "NIEZGODNE"}.get(status_api)
        if status is None:
            status = "ZGODNE" if pod >= 0.5 else ("WATPLIWE" if pod >= 0.3 else "NIEZGODNE")
        wynik = {"sygnatura": r.get("sygnatura") or sygnatura, "podobienstwo": round(pod, 3),
                 "status": status, "status_api": status_api, "warstwa": r.get("warstwa")}
        if status == "NIEZGODNE" and pod > _PODOBIENSTWO_NACIAGANE_MAX:
            wynik["podobienstwo_zrodlowe"] = round(pod, 3)
            wynik["podobienstwo"] = _PODOBIENSTWO_NACIAGANE_MAX
        self._dopisz_slad("wiernosc_cytatu", sygnatura, "znaczeniowy", [sygnatura], t0)
        return wynik

    # ── stan, aktualność, manifest ───────────────────────────────────────────
    def stan_bazy(self) -> dict:
        s = self._get("/stan", max(self.limit_szukania, 120))
        z = self._get("/zdrowie", 10)
        b = s.get("stan_bazy") or {}
        znacz = bool(z.get("usluga_zapytan"))
        self._ma_wymiar_znaczeniowy = znacz
        ok = bool(z.get("ok")) and bool(z.get("postgresql"))
        return {
            "akty": b.get("akty"), "artykuly": b.get("artykuly"),
            "orzeczenia": b.get("orzeczenia"), "orzeczenie_przepisy": b.get("powiazania"),
            "komentarze": b.get("komentarze"), "linie": b.get("linie"),
            "wektory_znaczeniowe": None, "ma_wymiar_znaczeniowy": znacz,
            "brzmienia": b.get("brzmienia"), "tezy": b.get("tezy"),
            "autotezy": b.get("autotezy"), "cytowania": b.get("cytowania"),
            "numery_danacolex": b.get("numery_danacolex"),
            "backend": "api-lex-v2", "baza": s.get("baza"),
            "wersja_kontraktu": s.get("wersja_kontraktu") or z.get("wersja_kontraktu"),
            "stan_z": s.get("stan_z"), "dostepna": ok,
        }

    def raport_aktualnosci(self, skroty: list[str] | None = None, dzis: str | None = None) -> dict:
        """Metryka wskazanych aktów z API (pełny wykaz aktów nie jest w API wystawiony)."""
        from datetime import date
        akty, statusy = [], {}
        for sk in (skroty or []):
            r = self._post("/aktualnosc", {"akt": sk})
            if not r.get("znaleziono"):
                st = "NIEUSTALONY"
                akty.append({"skrot": sk, "nazwa": None, "wersja_od": None, "wiek_dni": None,
                             "status_aktualnosci": st, "status_aktu": None,
                             "powod": r.get("powod")})
            else:
                m = r.get("metryka_aktu") or {}
                obow = m.get("w_mocy") if m.get("w_mocy") is not None else \
                    ("obow" in str(m.get("status") or "").lower())
                st = "AKTUALNY" if obow else "DO_PRZEGLADU"
                akty.append({"skrot": sk, "nazwa": m.get("nazwa"),
                             "wersja_od": m.get("wersja_od") or m.get("wejscie_w_zycie"),
                             "wiek_dni": None, "status_aktualnosci": st,
                             "status_aktu": m.get("status"), "w_mocy": m.get("w_mocy"),
                             "publikator": m.get("publikator"), "eli": m.get("eli")})
            statusy[st] = statusy.get(st, 0) + 1
        s = self.stan_bazy()
        return {
            "dzis": dzis or date.today().isoformat(),
            "liczba_aktow": s.get("akty"), "wg_statusu": statusy,
            "wymagaja_uwagi": [a for a in akty if a["status_aktualnosci"] != "AKTUALNY"],
            "akty": akty,
            "uwaga": ("Aktualność w trybie API LEX v2: status liczony z metryki aktu (w mocy / "
                      "nieobowiązujący) dla aktów wskazanych w parametrze `akt`; pełnego wykazu "
                      "aktów API nie wystawia. Nie zastępuje weryfikacji stanu prawnego przez "
                      "prowadzącego."),
        }

    def manifest(self, znacznik: str | None = None) -> dict:
        import hashlib
        s = self.stan_bazy()
        liczby = {k: s.get(k) for k in ("akty", "artykuly", "orzeczenia", "komentarze", "linie",
                                        "brzmienia", "tezy", "cytowania")}
        odcisk = hashlib.sha256(json.dumps(liczby, sort_keys=True).encode("utf-8")).hexdigest()
        return {"znacznik": znacznik, "odcisk": odcisk, "liczby": liczby, "akty": [],
                "uwaga": "manifest zbiorczy (liczby kolekcji); per-akt wersja_od niedostępna przez API"}

    def eksport(self, orzeczenie: str = "", akt: str = "", format: str = "pdf") -> dict:
        """Eksport pełnego tekstu źródła z API do pliku Markdown na serwerze.

        Papeteria PDF/DOCX (skrypt lex_eksport.py) pracuje na dawnym lex.db, więc w trybie
        API zapis jest w formacie Markdown; pole `uwaga` informuje o różnicy."""
        from pathlib import Path
        katalog = Path(os.environ.get(
            "DANACO_LEX_EKSPORT_KATALOG",
            "/danaco-server/danaco-projects/danaco-core/environments/production/data/service/lexai-pro/eksporty"))
        try:
            katalog.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise DanacoBlad("EKSPORT_NIEUDANY", f"brak zapisu w katalogu eksportów: {e}",
                             {"katalog": str(katalog)})
        if orzeczenie:
            ident = str(orzeczenie).strip().lower().replace("danacolex", "").strip()
            dane = {"id": int(ident)} if ident.isdigit() else {"sygnatura": orzeczenie}
            czesci, od, glowa = [], 0, None
            while True:
                r = self._post("/orzeczenie", {**dane, "od": od, "dlugosc": 20000}, self.limit_szukania)
                if not r.get("znaleziono"):
                    raise DanacoBlad("EKSPORT_NIEUDANY", f"nie znaleziono orzeczenia: {orzeczenie}")
                glowa = glowa or r
                czesci.append(r.get("fragment") or "")
                if r.get("czy_koniec", True) or not r.get("fragment"):
                    break
                od += 20000
            nazwa = "".join(ch if ch.isalnum() else "_" for ch in str(glowa.get("sygnatura") or orzeczenie))
            tresc = (f"# {glowa.get('przypis') or glowa.get('sygnatura')}\n\n"
                     f"Sygnatura: {glowa.get('sygnatura')}  \nSąd: {glowa.get('sad')}  \n"
                     f"Data: {glowa.get('data_wyroku')}  \nEwidencja: {_ewidencja(glowa.get('id'))}\n\n"
                     + (f"## Teza\n\n{glowa.get('teza')}\n\n" if glowa.get("teza") else "")
                     + "## Treść\n\n" + "".join(czesci) + "\n")
        else:
            r = self._post("/artykul", {"akt": akt, "jednostka": ""}, self.limit_szukania)
            if not r.get("znaleziono") or not r.get("tekst"):
                raise DanacoBlad("EKSPORT_NIEUDANY", f"nie znaleziono tekstu aktu: {akt}")
            nazwa = "".join(ch if ch.isalnum() else "_" for ch in str(r.get("akt_skrot") or akt))
            tresc = (f"# {r.get('akt') or akt}\n\n{r.get('publikator') or ''}  \n"
                     f"ELI: {r.get('eli') or ''}  \nStan na: {r.get('stan_na') or ''}\n\n{r['tekst']}\n")
        plik = katalog / f"{nazwa}_{int(time.time())}.md"
        plik.write_text(tresc, encoding="utf-8")
        return {"plik": str(plik), "format": "md",
                "uwaga": ("tryb API LEX v2: eksport w formacie Markdown; papeteria PDF/DOCX "
                          "dostępna tylko dla dawnej bazy lex.db") if format != "md" else ""}

    def close(self) -> None:                           # brak połączeń do domknięcia
        return None
