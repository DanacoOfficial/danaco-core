# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Prowadzenie akt sprawy — jedyne źródło prawdy o stanie sprawy
=============================================================

Model plików sprawy. Konsoliduje stan w jednym pliku i prowadzi nieusuwalny
rejestr czynności w ramach JEDNEGO kontraktu folderów (uklad_teczki):

    <teczka sprawy>/
    ├── akta/                     ← dokumenty źródłowe (wsad)
    ├── pisma/                    ← pisma wychodzące Prowadzącego
    ├── opracowania/              ← gotowe dokumenty dla człowieka (PDF/DOCX)
    ├── lex/                      ← materiały LEX pobrane do sprawy
    └── rejestr/                  ← WIEDZA MASZYNOWA:
        ├── .danaco-stan          ← plik główny (JSON, sekcje ustaleń, graf) — 1/sprawę
        ├── .danaco-rejestr       ← Rejestr Sprawy (JSONL, tylko dopisywany)
        └── tory/<tor>/…          ← postępowania incydentalne (odrębny strumień)

Zasady prowadzenia akt:
- plik główny `.danaco-stan` jest żywym, skonsolidowanym stanem: dane
  ewidencyjne, sekcje ustaleń (wpisy odpowiadające Mapie Sprawy), graf sprawy,
  prowenancja źródeł prawa, obraz strony przeciwnej, oceny, wskaźniki odpisów;
- `.danaco-rejestr` (Rejestr Sprawy) jest nieusuwalną i niezmienialną historią
  czynności — nigdy nie nadpisywany, wyłącznie dopisywany, z łańcuchem skrótów;
- odpisy (PDF/DOCX) renderują się z sekcji i lądują w `opracowania/`; ich
  wersja i suma kontrolna zapisywane są w stanie;
- stan i Rejestr Sprawy żyją w podfolderze `rejestr/`; starszy układ (ukryty
  `.danaco-akta/`) jest jednorazowo, idempotentnie migrowany do `rejestr/`;
- każde wejście do sprawy: czytaj stan, licz przyrost (od znacznika Rejestru
  Sprawy), dopisuj ustalenia do stanu i czynności do Rejestru Sprawy — nigdy od
  zera, nigdy nie kasując historii.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any, Callable, Optional
from uuid import uuid4

from . import integralnosc_grafu as _graf_integralnosc
from ._infrastruktura import (BlokadaPliku, get_logger, teraz,
                              wczytaj_json, zapisz_json_atomowo)
from .repertorium import Repertorium, korzen_magazynu
from .uklad_teczki import (podfolder_opracowania, podfolder_rejestr,
                           sciezki_teczki)

_log = get_logger(__name__)

# ── schemat stanu i migracje (zgodność wstecz w jednym miejscu) ──
SCHEMAT_PREFIKS = "danaco-akta/"
SCHEMAT_WERSJA = 3
SCHEMAT_STAN = f"{SCHEMAT_PREFIKS}{SCHEMAT_WERSJA}"

# Starszy, ukryty katalog stanu — jednorazowo migrowany do podfolderu rejestr/.
# Zachowany jako stała (wsteczna zgodność: skan magazynu + import zewnętrzny).
KAT_AKTA = ".danaco-akta"
KAT_AKTA_LEGACY = ".danaco-akta"
PLIK_STAN = ".danaco-stan"
PLIK_STAN_KOPIA = ".danaco-stan.kopia"
PLIK_REJESTR = ".danaco-rejestr"
KAT_TORY = "tory"
# Zachowane dla zgodności; opracowania (render dla człowieka) trafiają teraz do
# podfolderu opracowania/ (kontrakt uklad_teczki).
KAT_ODPISY = "danaco-odpisy"


def migruj_lokalizacje_stanu(teczka: "str | Path") -> bool:
    """Jednorazowa, IDEMPOTENTNA migracja lokalizacji: przenosi zawartość
    starego ukrytego katalogu `.danaco-akta/` do podfolderu `rejestr/` (stan,
    Rejestr Sprawy z archiwami, kopie, tory). Nie zmienia treści wpisów —
    przenosi pliki, więc łańcuch skrótów Rejestru Sprawy pozostaje nienaruszony.

    Zwraca True, gdy faktycznie coś przeniesiono; False, gdy nie było czego
    migrować albo migracja już się wcześniej dokonała."""
    teczka = Path(teczka)
    legacy = teczka / KAT_AKTA_LEGACY
    if not legacy.is_dir():
        return False
    if not (legacy / PLIK_STAN).exists():
        return False  # legacy bez stanu głównego — nic wartościowego do migracji
    docel = teczka / podfolder_rejestr()
    if (docel / PLIK_STAN).exists():
        return False  # już zmigrowane (idempotencja)
    docel.mkdir(parents=True, exist_ok=True)
    przeniesiono = False
    for elem in sorted(legacy.iterdir()):
        cel = docel / elem.name
        if cel.exists():
            continue
        shutil.move(str(elem), str(cel))
        przeniesiono = True
    try:
        legacy.rmdir()  # usuń pusty stary katalog (gdy nic nie zostało)
    except OSError:
        pass
    if przeniesiono:
        _log.info("Zmigrowano lokalizację stanu sprawy %s: %s -> %s",
                  teczka, KAT_AKTA_LEGACY, podfolder_rejestr())
    return przeniesiono

# Próg rotacji Rejestru Sprawy: po przekroczeniu bieżący plik jest przemianowany
# na archiwum (żaden wpis nie ginie), a świeży rejestr otwiera wpis wiążący.
PROG_ARCHIWIZACJI_BAJTOW = 50 * 1024 * 1024


def _wersja_schematu(schemat) -> int:
    s = str(schemat or "")
    if s.startswith(SCHEMAT_PREFIKS):
        try:
            return int(s[len(SCHEMAT_PREFIKS):])
        except ValueError:
            pass
    return 1


def _migracja_v1_v2(stan: dict) -> dict:
    """v1 → v2: sekcja `koordynacja` (punkty kontrolne biegu) oraz
    `wersja_ustalen` (monotoniczny licznik per sekcja — tania detekcja
    utraconego zapisu). Idempotentna (setdefault)."""
    stan.setdefault("koordynacja", {})
    stan.setdefault("wersja_ustalen", {})
    return stan


def _migracja_v2_v3(stan: dict) -> dict:
    """v2 → v3: stały, dożywotni `id_sprawy` (uuid4.hex) w nagłówku stanu —
    tożsamość sprawy niezależna od nazwy folderu. Sprawa bez id dostaje nowe id
    przy pierwszym otwarciu. Idempotentna: id już obecne nie jest podmieniane."""
    if not stan.get("id_sprawy"):
        stan["id_sprawy"] = uuid4().hex
    return stan


_MIGRACJE = {1: _migracja_v1_v2, 2: _migracja_v2_v3}


def _migruj(stan: dict) -> tuple[dict, list[str]]:
    wersja = _wersja_schematu(stan.get("schemat"))
    if wersja > SCHEMAT_WERSJA:
        raise BladAkt(
            f"stan ze schematu nowszego niż obsługiwany: {stan.get('schemat')!r} "
            f"(obsługiwany: {SCHEMAT_STAN})")
    kroki: list[str] = []
    while wersja < SCHEMAT_WERSJA:
        krok = _MIGRACJE.get(wersja)
        if krok is None:
            raise BladAkt(f"brak migracji v{wersja}->v{wersja + 1}")
        stan = krok(stan)
        kroki.append(f"v{wersja}->v{wersja + 1}")
        wersja += 1
    stan["schemat"] = SCHEMAT_STAN
    return stan, kroki


def _bezpieczna_nazwa(s: str) -> str:
    """Sygnatura/nazwa toru → bezpieczny fragment ścieżki
    (np. 'II K 1329/24' → 'II_K_1329-24')."""
    s = (s or "").strip()
    s = s.replace("/", "-").replace("\\", "-")
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"[^\w\-.]", "", s, flags=re.UNICODE)
    return s or "sprawa"


class BladAkt(Exception):
    """Błąd warstwy prowadzenia akt. Opcjonalne `kod`/`szczegoly` pozwalają
    warstwie narzędzi odwzorować błąd na odpowiedź odpowiedzi."""

    def __init__(self, opis: str, *, kod: str | None = None, szczegoly: dict | None = None):
        super().__init__(opis)
        self.kod = kod
        self.opis = opis
        self.szczegoly = dict(szczegoly or {})


class Akta:
    """Prowadzi jeden plik stanu sprawy `.danaco-stan` oraz nieusuwalny Rejestr
    Sprawy `.danaco-rejestr` w podfolderze `rejestr/` teczki sprawy (kontrakt
    uklad_teczki). Obsługuje tory (postępowania incydentalne) z dziedziczeniem
    kontekstu sprawy głównej oraz jednorazową migrację ze starego układu."""

    def __init__(self, teczka_sprawy: str | Path, sygnatura: str, tor: Optional[str] = None):
        self.teczka_sprawy = Path(teczka_sprawy)
        self.sygnatura = sygnatura
        self.tor = tor
        self._stan: Optional[dict] = None
        self._stan_mtime: Optional[int] = None
        self._uklad_sprawdzony = False

    # ── kontrakt folderów: migracja ze starego układu (idempotentnie) ──
    def _zapewnij_uklad(self) -> None:
        """Uruchamia (raz na instancję) jednorazową migrację lokalizacji stanu
        `.danaco-akta/` → `rejestr/`. Odnotowuje migrację w Rejestrze Sprawy."""
        if self._uklad_sprawdzony:
            return
        self._uklad_sprawdzony = True
        if migruj_lokalizacje_stanu(self.teczka_sprawy):
            try:
                self.dopisz_rejestr(
                    "LOKALIZACJA_STANU_ZMIGROWANA", etap="ProwadzenieAkt",
                    szczegoly={"z": KAT_AKTA_LEGACY, "do": podfolder_rejestr()})
            except Exception:  # noqa: BLE001 — audyt migracji nie może wywrócić odczytu
                pass

    # ── ścieżki ──
    @property
    def kat_rejestr(self) -> Path:
        """Podfolder rejestr/ — wiedza maszynowa (stan + Rejestr Sprawy)."""
        return self.teczka_sprawy / podfolder_rejestr()

    # Zachowane pod dawną nazwą (wsteczna zgodność): baza stanu głównego strumienia.
    @property
    def kat_akta(self) -> Path:
        return self.kat_rejestr

    @property
    def _baza(self) -> Path:
        if self.tor:
            return self.kat_rejestr / KAT_TORY / _bezpieczna_nazwa(self.tor)
        return self.kat_rejestr

    @property
    def sciezka_stan(self) -> Path:
        return self._baza / PLIK_STAN

    @property
    def sciezka_kopia(self) -> Path:
        return self._baza / PLIK_STAN_KOPIA

    @property
    def sciezka_rejestr(self) -> Path:
        return self._baza / PLIK_REJESTR

    @property
    def kat_opracowania(self) -> Path:
        """Podfolder opracowania/ — gotowe dokumenty dla człowieka (render)."""
        return self.teczka_sprawy / podfolder_opracowania()

    # Zachowane pod dawną nazwą (wsteczna zgodność): render dla człowieka trafia
    # teraz do opracowania/ (kontrakt uklad_teczki).
    @property
    def kat_odpisy(self) -> Path:
        return self.kat_opracowania

    # ── inicjalizacja (założenie teczki sprawy) ──
    def zaloz(self, metryka: Optional[dict] = None) -> dict:
        """Zakłada teczkę z pełnym układem 5 podfolderów (akta, pisma,
        opracowania, lex, rejestr) i pusty stan, jeśli nie istnieje. Pierwszy
        wpis Rejestru Sprawy obejmuje założenie teczki."""
        self._zapewnij_uklad()
        sciezki_teczki(self.teczka_sprawy).utworz()  # pełny układ 5 podfolderów
        self._baza.mkdir(parents=True, exist_ok=True)  # baza toru (gdy tor)
        if not self.sciezka_stan.exists():
            stan = {
                "schemat": SCHEMAT_STAN,
                # Stały, dożywotni identyfikator sprawy: generowany RAZ przy
                # zakładaniu teczki i nigdy potem niezmieniany — tożsamość sprawy
                # niezależna od nazwy folderu (sygnatura jest atrybutem opisowym).
                "id_sprawy": uuid4().hex,
                "sygnatura": self.sygnatura,
                "tor": self.tor,
                "utworzono": teraz(),
                "zaktualizowano": teraz(),
                "metryka": metryka or {},
                "sekcje": {},
                "wersja_ustalen": {},
                "koordynacja": {},
                "graf": {"wezly": [], "krawedzie": []},
                "prowenancja_lex": [],
                "strona_przeciwna": {"macierz": [], "zaktualizowano": None},
                "oceny": {},
                "odpisy": [],
            }
            self._stan = stan
            self._zapisz_stan()
            self.dopisz_rejestr("TECZKA_ZALOZONA", etap="ProwadzenieAkt",
                                szczegoly={"tor": self.tor})
        else:
            self._wczytaj_stan()
        return self._stan  # type: ignore[return-value]

    def istnieje(self) -> bool:
        self._zapewnij_uklad()
        return self.sciezka_stan.exists()

    @property
    def id_sprawy(self) -> Optional[str]:
        """Stały identyfikator sprawy z nagłówka stanu (po założeniu/migracji).
        None, gdy stan jeszcze nie istnieje."""
        self._zapewnij_uklad()
        if not self.sciezka_stan.exists():
            return None
        return self._wczytaj_stan().get("id_sprawy")

    # ── I/O stanu (blokada + atomowy zapis + kopia bezpieczeństwa) ──
    def _blokada(self) -> BlokadaPliku:
        self._zapewnij_uklad()
        self._baza.mkdir(parents=True, exist_ok=True)
        return BlokadaPliku(self.sciezka_stan)

    def _czytaj_albo_odzyskaj(self) -> tuple[dict, bool]:
        try:
            return wczytaj_json(self.sciezka_stan), False
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            try:
                stan = wczytaj_json(self.sciezka_kopia)
            except Exception:
                raise BladAkt(
                    f"Uszkodzony stan sprawy {self.sygnatura} i brak użytecznej "
                    f"kopii bezpieczeństwa: {e}") from e
            _log.warning("uszkodzony %s — odzysk z kopii", self.sciezka_stan)
            self.dopisz_rejestr("STAN_ODZYSKANY", etap="ProwadzenieAkt",
                                szczegoly={"blad": str(e)[:200]}, bez_archiwizacji=True)
            return stan, True

    def _migruj_pod_blokada(self, stan: dict, *, odzyskany: bool = False) -> dict:
        stary = stan.get("schemat") or f"{SCHEMAT_PREFIKS}1"
        kopia = self._baza / f"{PLIK_STAN}.v{_wersja_schematu(stary)}.kopia"
        if odzyskany:
            kopia.write_text(json.dumps(stan, ensure_ascii=False, indent=2), encoding="utf-8")
        elif self.sciezka_stan.exists():
            shutil.copy2(self.sciezka_stan, kopia)
        stan, kroki = _migruj(stan)
        self._zapisz_na_dysk(stan, aktualizuj_kopie=not odzyskany)
        self.dopisz_rejestr("SCHEMAT_PODNIESIONY", etap="ProwadzenieAkt",
                            szczegoly={"z": stary, "do": SCHEMAT_STAN, "kroki": kroki},
                            bez_archiwizacji=True)
        return stan

    def _otworz_pod_blokada(self) -> dict:
        if not self.sciezka_stan.exists():
            raise BladAkt(f"Brak stanu sprawy {self.sygnatura}"
                          f"{' / tor ' + self.tor if self.tor else ''}. Wywołaj zaloz().")
        stan, odzyskany = self._czytaj_albo_odzyskaj()
        if stan.get("schemat") != SCHEMAT_STAN:
            stan = self._migruj_pod_blokada(stan, odzyskany=odzyskany)
        elif odzyskany:
            self._zapisz_na_dysk(stan, aktualizuj_kopie=False)
        return stan

    def _stat_mtime(self) -> Optional[int]:
        try:
            return self.sciezka_stan.stat().st_mtime_ns
        except OSError:
            return None

    def _wczytaj_stan(self) -> dict:
        self._zapewnij_uklad()
        if (self._stan is not None and self._stan_mtime is not None
                and self._stat_mtime() == self._stan_mtime):
            return self._stan
        self._stan = None
        if not self.sciezka_stan.exists():
            raise BladAkt(f"Brak stanu sprawy {self.sygnatura}"
                          f"{' / tor ' + self.tor if self.tor else ''}. Wywołaj zaloz().")
        try:
            stan = wczytaj_json(self.sciezka_stan)
        except (json.JSONDecodeError, UnicodeDecodeError):
            stan = None
        if isinstance(stan, dict) and stan.get("schemat") == SCHEMAT_STAN:
            self._stan = stan
            self._stan_mtime = self._stat_mtime()
            return self._stan
        with self._blokada():
            self._stan = self._otworz_pod_blokada()
            self._stan_mtime = self._stat_mtime()
        return self._stan

    def _zapisz_na_dysk(self, stan: dict, *, aktualizuj_kopie: bool = True) -> None:
        stan["zaktualizowano"] = teraz()
        zapisz_json_atomowo(self.sciezka_stan, stan,
                            sciezka_kopii=self.sciezka_kopia, aktualizuj_kopie=aktualizuj_kopie)
        self._stan_mtime = self._stat_mtime()

    def _zapisz_stan(self) -> None:
        assert self._stan is not None
        with self._blokada():
            self._zapisz_na_dysk(self._stan)

    def _zmodyfikuj(self, mutacja: Callable[[dict], Any], *,
                    rejestr_po: Optional[Callable[[Any], dict]] = None) -> Any:
        """Sekwencja integralności zapisu: blokada → świeży odczyt →
        modyfikacja → atomowy zapis → (opcjonalnie) wpis do Rejestru Sprawy pod
        TĄ SAMĄ blokadą. Świeży odczyt pod blokadą chroni przed nadpisaniem
        cudzej równoległej zmiany; wpis stanu i rejestru utrwalane razem."""
        with self._blokada():
            stan = self._otworz_pod_blokada()
            wynik = mutacja(stan)
            self._stan = stan
            self._zapisz_na_dysk(stan)
            if rejestr_po is not None:
                spec = rejestr_po(wynik)
                if spec:
                    self._dopisz_wpis(self._wpis_bazowy(**spec))
        return wynik

    # ── sekcje ustaleń (wpisy odpowiadające Mapie Sprawy) ──
    def zapisz_ustalenie(self, nazwa: str, dane: Any, *, etap: str = "?",
                         wersja_oczekiwana: int = -1) -> None:
        """Zapisuje/aktualizuje sekcję ustalenia. Gdy `wersja_oczekiwana >= 0`
        i różni się od bieżącej wersji (świeży odczyt pod blokadą), zapis jest
        odrzucany błądem KONFLIKT_WERSJI przed jakąkolwiek mutacją — wołający
        nadpisywał nieaktualny stan. `wersja_oczekiwana < 0` = bez kontroli."""
        def _mut(stan: dict) -> int:
            biezaca = int(stan["wersja_ustalen"].get(nazwa, 0))
            if wersja_oczekiwana >= 0 and wersja_oczekiwana != biezaca:
                raise BladAkt(
                    f"Konflikt wersji ustalenia '{nazwa}': oczekiwano "
                    f"{wersja_oczekiwana}, w aktach {biezaca} — odśwież stan i ponów.",
                    kod="KONFLIKT_WERSJI",
                    szczegoly={"sekcja": nazwa, "wersja_oczekiwana": wersja_oczekiwana,
                               "wersja_biezaca": biezaca})
            stan["sekcje"][nazwa] = {"dane": dane, "etap": etap, "zaktualizowano": teraz()}
            stan["wersja_ustalen"][nazwa] = biezaca + 1
            return stan["wersja_ustalen"][nazwa]
        self._zmodyfikuj(_mut, rejestr_po=lambda wersja: {
            "zdarzenie": "USTALENIE_ZAPISANE", "etap": etap,
            "szczegoly": {"sekcja": nazwa, "wersja": wersja}})

    def odczytaj_ustalenie(self, nazwa: str) -> Any:
        stan = self._wczytaj_stan()
        s = stan["sekcje"].get(nazwa)
        return s["dane"] if s else None

    def zmien_sygnature(self, nowa_sygnatura: str, *, etap: str = "ProwadzenieAkt") -> str:
        """Zmienia bieżącą sygnaturę sprawy (atrybut opisowy) — `id_sprawy`
        pozostaje stałe. Zwraca poprzednią sygnaturę."""
        nowa = str(nowa_sygnatura or "").strip()
        if not nowa:
            raise BladAkt("Nowa sygnatura nie może być pusta.", kod="SYGNATURA_PUSTA")

        def _mut(stan: dict) -> str:
            stara = stan.get("sygnatura", "")
            stan["sygnatura"] = nowa
            return stara

        stara = self._zmodyfikuj(_mut, rejestr_po=lambda stara: {
            "zdarzenie": "SYGNATURA_ZMIENIONA", "etap": etap,
            "szczegoly": {"z": stara, "do": nowa}})
        self.sygnatura = nowa
        return stara

    def aktualizuj_metryke(self, metryka: dict, *, etap: str = "ProwadzenieAkt") -> None:
        self._zmodyfikuj(
            lambda stan: stan["metryka"].update(metryka or {}),
            rejestr_po=lambda _w: {"zdarzenie": "METRYKA_AKTUALIZACJA", "etap": etap,
                                   "szczegoly": {"pola": sorted((metryka or {}).keys())}})

    # ── Rejestr Sprawy: budowa wpisu + łańcuch skrótów (nieusuwalność) ──
    @staticmethod
    def _wpis_bazowy(zdarzenie: str, etap: str = "?", szczegoly: Optional[dict] = None) -> dict:
        return {"ts": teraz(), "etap": etap, "zdarzenie": zdarzenie,
                "szczegoly": szczegoly or {}}

    @staticmethod
    def _skrot_wpisu(wpis: dict) -> str:
        """SHA-256 kanonicznej postaci wpisu bez pola 'skrot' (składnik łańcucha)."""
        bez = {k: v for k, v in wpis.items() if k != "skrot"}
        return hashlib.sha256(
            json.dumps(bez, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()

    def _ostatni_wpis(self) -> Optional[dict]:
        """Ostatni poprawny wpis Rejestru Sprawy (źródło seq/poprzedni skrót).
        Toleruje urwany ostatni wiersz po awarii."""
        try:
            tekst = self.sciezka_rejestr.read_text(encoding="utf-8")
        except OSError:
            return None
        for linia in reversed(tekst.splitlines()):
            linia = linia.strip()
            if not linia:
                continue
            try:
                return json.loads(linia)
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
        return None

    def _dopisz_wpis(self, wpis: dict, *, poprzedni: Optional[dict] = None) -> None:
        """Dopisuje wpis do Rejestru Sprawy z łańcuchem skrótów i trwałością:
        seq monotoniczny, skrót poprzednika, skrót wpisu; zapis w trybie
        dopisania + flush + fsync. Wołać pod blokadą stanu — odczyt ostatniego
        wpisu i dopisanie są wtedy zserializowane (spójny łańcuch)."""
        if poprzedni is None:
            poprzedni = self._ostatni_wpis()
        wpis = dict(wpis)
        wpis["seq"] = (int(poprzedni.get("seq", 0)) + 1) if poprzedni else 1
        wpis["poprzedni_skrot"] = poprzedni.get("skrot", "") if poprzedni else ""
        wpis["skrot"] = self._skrot_wpisu(wpis)
        dane = (json.dumps(wpis, ensure_ascii=False) + "\n").encode("utf-8")
        with self.sciezka_rejestr.open("ab") as f:
            f.write(dane)
            f.flush()
            os.fsync(f.fileno())

    def weryfikuj_lancuch_rejestru(self) -> dict:
        """Weryfikuje łańcuch skrótów Rejestru Sprawy (seq + poprzedni_skrot +
        skrot) przez archiwa i plik bieżący. Zwraca {ok, zweryfikowane,
        problemy}. Naruszenie łańcucha = dowód manipulacji przy nieusuwalnym
        rejestrze."""
        problemy: list[dict] = []
        zweryfikowane = 0
        poprzedni: Optional[dict] = None
        for w in self.odczytaj_rejestr():
            if "skrot" not in w:
                poprzedni = None
                continue
            if self._skrot_wpisu(w) != w.get("skrot"):
                problemy.append({"seq": w.get("seq"), "powod": "ZLY_SKROT"})
            elif poprzedni is not None and w.get("poprzedni_skrot") != poprzedni.get("skrot"):
                problemy.append({"seq": w.get("seq"), "powod": "ZERWANY_LANCUCH"})
            elif poprzedni is not None and w.get("seq") != int(poprzedni.get("seq", 0)) + 1:
                problemy.append({"seq": w.get("seq"), "powod": "LUKA_SEQ"})
            zweryfikowane += 1
            poprzedni = w
        return {"ok": not problemy, "zweryfikowane": zweryfikowane, "problemy": problemy}

    # ── Rejestr Sprawy: dopisywanie (nieusuwalny, z rotacją archiwizacyjną) ──
    def _archiwizuj_rejestr_jesli_trzeba(self) -> None:
        """Rotacja Rejestru Sprawy zgodna z nieusuwalnością: po przekroczeniu
        progu bieżący plik jest przemianowany na archiwum — żaden wpis nie jest
        usuwany — a świeży rejestr otwiera wpis wiążący z sumą archiwum."""
        try:
            rozmiar = self.sciezka_rejestr.stat().st_size
        except OSError:
            return
        if rozmiar <= PROG_ARCHIWIZACJI_BAJTOW:
            return
        with self._blokada():
            try:
                rozmiar = self.sciezka_rejestr.stat().st_size
            except OSError:
                return
            if rozmiar <= PROG_ARCHIWIZACJI_BAJTOW:
                return
            zajete = [int(a.name.rsplit("-", 1)[-1])
                      for a in self._baza.glob(f"{PLIK_REJESTR}.archiwum-*")]
            archiwum = self._baza / f"{PLIK_REJESTR}.archiwum-{max(zajete or [0]) + 1:03d}"
            os.replace(self.sciezka_rejestr, archiwum)
            suma = hashlib.sha256(archiwum.read_bytes()).hexdigest()
            poprzedni = None
            for linia in reversed(archiwum.read_text(encoding="utf-8").splitlines()):
                if not linia.strip():
                    continue
                try:
                    poprzedni = json.loads(linia)
                except (json.JSONDecodeError, UnicodeDecodeError):
                    poprzedni = None
                break
            wpis = self._wpis_bazowy("REJESTR_ZARCHIWIZOWANY", "ProwadzenieAkt",
                                     {"archiwum": archiwum.name, "sha256": suma})
            self._dopisz_wpis(wpis, poprzedni=poprzedni)

    def dopisz_rejestr(self, zdarzenie: str, *, etap: str = "?",
                       szczegoly: Optional[dict] = None, bez_archiwizacji: bool = False) -> None:
        """Dopisuje wpis do Rejestru Sprawy z łańcuchem skrótów i fsync.
        `bez_archiwizacji=True` dla wywołań JUŻ pod blokadą stanu (dopisanie jest
        wtedy zserializowane trzymaną blokadą). W przeciwnym razie: archiwizacja
        (z własną blokadą), potem dopisanie pod świeżo wziętą blokadą."""
        self._zapewnij_uklad()
        self._baza.mkdir(parents=True, exist_ok=True)
        wpis = self._wpis_bazowy(zdarzenie, etap, szczegoly)
        if bez_archiwizacji:
            self._dopisz_wpis(wpis)
            return
        self._archiwizuj_rejestr_jesli_trzeba()
        with self._blokada():
            self._dopisz_wpis(wpis)

    def _pliki_rejestru(self) -> list[Path]:
        return [*sorted(self._baza.glob(f"{PLIK_REJESTR}.archiwum-*")), self.sciezka_rejestr]

    def odczytaj_rejestr(self, *, od: Optional[str] = None) -> list[dict]:
        """Wpisy Rejestru Sprawy (archiwa rotacji + plik bieżący, w kolejności
        zapisu); opcjonalnie tylko od znacznika czasu `od`."""
        self._zapewnij_uklad()
        wpisy: list[dict] = []
        for plik in self._pliki_rejestru():
            if not plik.exists():
                continue
            wpisy += [json.loads(l) for l in
                      plik.read_text(encoding="utf-8").splitlines() if l.strip()]
        if od:
            wpisy = [w for w in wpisy if w.get("ts", "") > od]
        return wpisy

    # ── graf sprawy (sekcja stanu) — mutacje przez warstwę integralności ──
    def dodaj_wezel(self, wid: str, typ: str, **atrybuty) -> dict:
        return self._zmodyfikuj(
            lambda stan: _graf_integralnosc.dodaj_wezel(stan["graf"], wid, typ, **atrybuty))

    def aktualizuj_wezel(self, wid: str, typ: Optional[str] = None, **atrybuty) -> dict:
        return self._zmodyfikuj(
            lambda stan: _graf_integralnosc.aktualizuj_wezel(stan["graf"], wid, typ, **atrybuty))

    def dodaj_krawedz(self, od: str, do: str, relacja: str, **atrybuty) -> dict:
        return self._zmodyfikuj(
            lambda stan: _graf_integralnosc.dodaj_krawedz(stan["graf"], od, do, relacja, **atrybuty))

    def dodaj_podgraf(self, wezly: list, krawedzie: Optional[list] = None) -> dict:
        """Operacja ATOMOWA „teza + dowody + krawędzie": walidacja całości przed
        zapisem, zapis jedną mutacją — błąd w środku nie zostawia częściowego grafu."""
        return self._zmodyfikuj(
            lambda stan: _graf_integralnosc.dodaj_podgraf(stan["graf"], wezly or [], krawedzie or []),
            rejestr_po=lambda w: {"zdarzenie": "PODGRAF_DODANY", "etap": "ProwadzenieAkt",
                                  "szczegoly": w})

    def graf_waliduj(self) -> dict:
        stan = self._wczytaj_stan()
        return _graf_integralnosc.graf_waliduj(stan.get("graf", {}))

    # ── koordynacja (punkty kontrolne biegu) ──
    def zapisz_koordynacje(self, klucz: str, dane: Any) -> None:
        def _mut(stan: dict) -> None:
            stan.setdefault("koordynacja", {})[klucz] = dane
        self._zmodyfikuj(_mut)

    def odczytaj_koordynacje(self, klucz: Optional[str] = None) -> Any:
        self._stan = None
        stan = self._wczytaj_stan()
        k = stan.get("koordynacja", {}) or {}
        return k if klucz is None else k.get(klucz)

    # ── prowenancja źródeł prawa ──
    def dopisz_prowenancje_lex(self, wpisy: list[dict]) -> None:
        """Dopisuje wpisy prowenancji z deduplikacją (wpis identyczny poza polem
        czasu nie jest dopisywany powtórnie)."""
        def _klucz(w: Any) -> str:
            if isinstance(w, dict):
                return json.dumps({k: v for k, v in w.items() if k != "ms"},
                                  ensure_ascii=False, sort_keys=True)
            return json.dumps(w, ensure_ascii=False)

        def _mut(stan: dict) -> None:
            obecne = {_klucz(w) for w in stan["prowenancja_lex"]}
            for w in (wpisy or []):
                k = _klucz(w)
                if k not in obecne:
                    stan["prowenancja_lex"].append(w)
                    obecne.add(k)
        self._zmodyfikuj(_mut)

    # ── odpisy (danaco-odpisy) ──
    def _sciezka_odpisu_wzgledna(self, sciezka: Path) -> str:
        """Ścieżka odpisu WZGLĘDEM teczki sprawy (przetrwa zmianę nazwy/przeniesienie
        teczki). Gdy odpis leży poza teczką — zapis bezwzględny (bez błędu)."""
        try:
            return str(Path(sciezka).resolve().relative_to(self.teczka_sprawy.resolve()))
        except ValueError:
            return str(sciezka)

    def zarejestruj_odpis(self, dokument: str, sciezka: str | Path, *,
                          wersja: int, etap: str = "Redakcja") -> dict:
        """Zapisuje wskaźnik wersji + sumę kontrolną wydanego odpisu. Ścieżkę
        odpisu utrwala WZGLĘDEM teczki sprawy — przetrwa zmianę nazwy folderu."""
        sciezka = Path(sciezka)
        suma = ""
        if sciezka.exists():
            suma = hashlib.sha256(sciezka.read_bytes()).hexdigest()
        wpis = {"dokument": dokument, "wersja": wersja,
                "sciezka": self._sciezka_odpisu_wzgledna(sciezka),
                "sha256": suma, "data": teraz()}
        self._zmodyfikuj(
            lambda stan: stan["odpisy"].append(wpis),
            rejestr_po=lambda _w: {"zdarzenie": "ODPIS_ZAREJESTROWANY", "etap": etap,
                                   "szczegoly": {"dokument": dokument, "wersja": wersja}})
        return wpis

    def nastepna_wersja(self, dokument: str) -> int:
        stan = self._wczytaj_stan()
        wersje = [e["wersja"] for e in stan["odpisy"] if e["dokument"] == dokument]
        return (max(wersje) + 1) if wersje else 1

    # ── mapa stanu i przyrost ──
    def mapa_stanu(self) -> dict:
        """Skrót stanu sprawy (mapa stanu) — do referowania biegu."""
        stan = self._wczytaj_stan()
        return {
            "id_sprawy": stan.get("id_sprawy"),
            "sygnatura": stan["sygnatura"],
            "tor": stan.get("tor"),
            "metryka": stan["metryka"],
            "sekcje": sorted(stan["sekcje"].keys()),
            "graf": {"wezly": len(stan["graf"]["wezly"]),
                     "krawedzie": len(stan["graf"]["krawedzie"])},
            "prowenancja_lex": len(stan["prowenancja_lex"]),
            "odpisy": stan["odpisy"],
            "zaktualizowano": stan["zaktualizowano"],
        }

    def od_znacznika(self, od: str) -> dict:
        """Co się wydarzyło od znacznika `od` (przyrost dla biegu sprawy)."""
        nowe = self.odczytaj_rejestr(od=od)
        return {"od": od, "liczba_zdarzen": len(nowe), "zdarzenia": nowe}

    # ── tory (postępowania incydentalne, dziedziczenie kontekstu) ──
    def utworz_tor(self, tor: str) -> "Akta":
        """Zakłada postępowanie incydentalne (tor) dziedziczące dane ewidencyjne
        i graf sprawy głównej (kopia-migawka, tylko do odczytu), z własnym
        strumieniem stanu i Rejestru Sprawy. Izolacja od pliku głównego."""
        glowny = self._wczytaj_stan()
        pod = Akta(self.teczka_sprawy, self.sygnatura, tor=tor)
        if pod.istnieje():
            try:
                istn = wczytaj_json(pod.sciezka_stan)
            except (json.JSONDecodeError, UnicodeDecodeError, OSError):
                istn = {}
            if istn and (istn.get("tor") or "") != (tor or ""):
                raise BladAkt(
                    f"Kolizja nazwy toru: '{tor}' oraz '{istn.get('tor')}' mapują się "
                    f"na ten sam katalog '{_bezpieczna_nazwa(tor)}'. Użyj odróżnialnej nazwy.")
        pod.zaloz(metryka=dict(glowny.get("metryka", {})))

        def _mut(stan: dict) -> None:
            stan["dziedziczony_graf"] = json.loads(json.dumps(glowny.get("graf", {})))
            stan["sprawa_glowna"] = self.sygnatura
        pod._zmodyfikuj(_mut)
        pod.dopisz_rejestr("TOR_ZALOZONY", etap="ProwadzenieAkt",
                           szczegoly={"tor": tor, "sprawa_glowna": self.sygnatura})
        self.dopisz_rejestr("TOR_DODANY", etap="ProwadzenieAkt", szczegoly={"tor": tor})
        return pod


# ── odnajdywanie sprawy po stałym id_sprawy (odporność na zmianę nazwy folderu) ──
def _sciezka_stanu_glownego(teczka: Path) -> Path:
    """Ścieżka pliku stanu głównego strumienia sprawy (bez torów). Preferuje
    układ bieżący (`rejestr/`); gdy tam brak, a istnieje stary (`.danaco-akta/`),
    zwraca ścieżkę legacy (wsteczna zgodność sprzed migracji)."""
    teczka = Path(teczka)
    biezaca = teczka / podfolder_rejestr() / PLIK_STAN
    if biezaca.exists():
        return biezaca
    legacy = teczka / KAT_AKTA_LEGACY / PLIK_STAN
    if legacy.exists():
        return legacy
    return biezaca


def _naglowek_stanu(sciezka_stan: Path) -> Optional[dict]:
    """Surowy odczyt nagłówka stanu (JSON) bez migracji — do skanu po id_sprawy.
    None, gdy pliku brak lub jest nieczytelny."""
    try:
        dane = json.loads(Path(sciezka_stan).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None
    return dane if isinstance(dane, dict) else None


def _sciezka_teczki_wzgledna(teczka: Path, korzen: Optional[Path]) -> str:
    """Ścieżka teczki WZGLĘDEM korzenia magazynu (gdy teczka leży w magazynie);
    w przeciwnym razie bezwzględna. Ta sama wartość działa lokalnie i na serwerze."""
    teczka = Path(teczka).resolve()
    if korzen:
        try:
            return str(teczka.relative_to(Path(korzen).resolve()))
        except ValueError:
            pass
    return str(teczka)


def _rozwin_sciezke_teczki(sciezka_wzgledna: str, korzen: Optional[Path]) -> Optional[Path]:
    """Zamienia zapamiętaną (względną wobec korzenia) ścieżkę teczki na Path."""
    if not sciezka_wzgledna:
        return None
    p = Path(sciezka_wzgledna)
    if p.is_absolute():
        return p
    if korzen:
        return Path(korzen) / p
    return p


def rozwiaz_teczke(id_sprawy: str, *, repertorium: Optional[Repertorium] = None) -> Path:
    """Odnajduje teczkę sprawy po stałym `id_sprawy`, niezależnie od nazwy folderu.

    Dwustopniowy fallback:
      (a) indeks Repertorium (ostatni wpis lokalizacji) — jeśli wskazana teczka
          istnieje i jej nagłówek stanu niesie to samo `id_sprawy`, zwraca ją;
      (b) skan korzenia magazynu (`DANACO_SPRAWY_KATALOG`) po plikach stanu i
          dopasowanie po `id_sprawy` w nagłówku — z SAMONAPRAWĄ indeksu
          (dopisanie aktualnej ścieżki). To gwarantuje odnalezienie po ręcznej
          zmianie nazwy/przeniesieniu folderu w obrębie magazynu.

    Podnosi BladAkt(kod=TECZKA_NIEODNALEZIONA), gdy sprawy nie da się odnaleźć."""
    idp = str(id_sprawy or "").strip()
    if not idp:
        raise BladAkt("Puste id_sprawy — nie można rozwiązać teczki.",
                      kod="ID_SPRAWY_PUSTE")
    rep = repertorium or Repertorium()
    korzen = korzen_magazynu()

    # (a) indeks lokalizacji
    wpis = rep.lokalizacja(idp)
    if wpis:
        kand = _rozwin_sciezke_teczki(wpis.get("sciezka_wzgledna", ""), korzen)
        if kand is not None:
            naglowek = _naglowek_stanu(_sciezka_stanu_glownego(kand))
            if naglowek is not None and naglowek.get("id_sprawy") == idp:
                return kand

    # (b) skan magazynu + samonaprawa indeksu
    katalogi_stanu = {podfolder_rejestr(), KAT_AKTA_LEGACY}
    if korzen is not None and korzen.exists():
        for plik_stan in korzen.rglob(PLIK_STAN):
            # tylko strumień główny (plik w rejestr/ albo starym .danaco-akta/), bez torów
            if plik_stan.parent.name not in katalogi_stanu:
                continue
            naglowek = _naglowek_stanu(plik_stan)
            if naglowek is None or naglowek.get("id_sprawy") != idp:
                continue
            teczka = plik_stan.parent.parent
            try:
                rep.wpisz_lokalizacje(
                    idp, sciezka_wzgledna=_sciezka_teczki_wzgledna(teczka, korzen),
                    sygnatura_biezaca=naglowek.get("sygnatura", ""))
            except Exception as e:  # noqa: BLE001 — samonaprawa nie może wywrócić odczytu
                _log.warning("Samonaprawa indeksu lokalizacji nieudana: %s", e)
            return teczka

    raise BladAkt(
        f"Nie odnaleziono teczki dla id_sprawy={idp!r} "
        f"(indeks Repertorium i skan magazynu bez trafienia).",
        kod="TECZKA_NIEODNALEZIONA",
        szczegoly={"id_sprawy": idp, "korzen_magazynu": str(korzen) if korzen else None})


def zaindeksuj_lokalizacje_akt(akta: "Akta", *, repertorium: Optional[Repertorium] = None) -> Optional[dict]:
    """Dopisuje wpis lokalizacji dla danej teczki do Repertorium (id → ścieżka
    względna wobec korzenia magazynu + bieżąca sygnatura). Zwraca wpis albo None,
    gdy stan nie ma jeszcze id_sprawy."""
    idp = akta.id_sprawy
    if not idp:
        return None
    rep = repertorium or Repertorium()
    korzen = korzen_magazynu()
    return rep.wpisz_lokalizacje(
        idp, sciezka_wzgledna=_sciezka_teczki_wzgledna(akta.teczka_sprawy, korzen),
        sygnatura_biezaca=akta.sygnatura)


def zaindeksuj_magazyn(*, repertorium: Optional[Repertorium] = None) -> dict:
    """Migracja/indeksowanie istniejących spraw w korzeniu magazynu
    (`DANACO_SPRAWY_KATALOG`): każdą sprawę bez id_sprawy zaopatruje w id (przez
    otwarcie = migracja v2→v3) i dopisuje jej lokalizację do Repertorium.
    Idempotentne. Zwraca {korzen, przetworzone, zaindeksowane, niezindeksowane}."""
    korzen = korzen_magazynu()
    if korzen is None or not korzen.exists():
        return {"korzen": str(korzen) if korzen else None,
                "przetworzone": 0, "zaindeksowane": 0, "niezindeksowane": 0}
    rep = repertorium or Repertorium()
    katalogi_stanu = {podfolder_rejestr(), KAT_AKTA_LEGACY}
    widziane: set[str] = set()
    przetworzone = zaindeksowane = niezindeksowane = 0
    for plik_stan in korzen.rglob(PLIK_STAN):
        if plik_stan.parent.name not in katalogi_stanu:
            continue
        teczka = plik_stan.parent.parent
        # dedupe: migracja legacy→rejestr może w trakcie skanu ujawnić drugi plik
        klucz = str(teczka.resolve())
        if klucz in widziane:
            continue
        widziane.add(klucz)
        naglowek = _naglowek_stanu(plik_stan)
        if naglowek is None:
            niezindeksowane += 1
            continue
        przetworzone += 1
        try:
            a = Akta(teczka, naglowek.get("sygnatura", ""))
            a._wczytaj_stan()  # wymusza migrację v2→v3 (nadanie id_sprawy)
            if zaindeksuj_lokalizacje_akt(a, repertorium=rep) is not None:
                zaindeksowane += 1
        except Exception as e:  # noqa: BLE001 — jedna wadliwa sprawa nie wywraca indeksowania
            niezindeksowane += 1
            _log.warning("Indeksowanie sprawy %s nieudane: %s", teczka, e)
    return {"korzen": str(korzen), "przetworzone": przetworzone,
            "zaindeksowane": zaindeksowane, "niezindeksowane": niezindeksowane}


# ── szybki self-test ──
if __name__ == "__main__":
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="danaco_akta_"))
    try:
        a = Akta(tmp, "II K 1329/24")
        a.zaloz(metryka={"tryb_postepowania": "karny", "rola": "obrońca",
                         "organ": "SO Bielsko-Biała"})
        a.zapisz_ustalenie("fakty", [{"id": "F1", "tresc": "..."}], etap="AnalizaAkt")
        a.dodaj_wezel("F1", "fakt", pewnosc="wysoka")
        a.dodaj_wezel("N1", "norma", akt="KK", numer="286")
        a.dodaj_krawedz("F1", "N1", "wynika_z")
        a.dopisz_prowenancje_lex([{"metoda": "pakiet", "argument": "KK:286"}])
        a.kat_opracowania.mkdir(parents=True, exist_ok=True)
        odp = a.kat_opracowania / "analiza_prawna_v1.pdf"
        odp.write_bytes(b"PDF-DEMO")
        a.zarejestruj_odpis("analiza_prawna", odp, wersja=a.nastepna_wersja("analiza_prawna"))
        t = a.utworz_tor("zażalenie")
        t.zapisz_ustalenie("zarzuty", ["zarzut 1"], etap="Strategia")
        print("MAPA STANU:", json.dumps(a.mapa_stanu(), ensure_ascii=False))
        print("REJESTR:", len(a.odczytaj_rejestr()), "wpisów")
        print("ŁAŃCUCH:", json.dumps(a.weryfikuj_lancuch_rejestru(), ensure_ascii=False))
        print("GRAF:", json.dumps(a.graf_waliduj(), ensure_ascii=False))
        print("self-test OK")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
