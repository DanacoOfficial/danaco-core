# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Repertorium i Dziennik Korespondencji — księgi ogólnokancelaryjne
=================================================================

Rejestry prowadzone niezależnie od pojedynczych spraw:

- **Repertorium** — rejestr wszystkich spraw prowadzonych w systemie. Służy
  także ustalaniu spraw powiązanych: powiązań podmiotowych (te same strony) i
  przedmiotowych (ten sam przedmiot) z innymi sprawami. Wpisu dokonuje się przy
  dekretacji nowej sygnatury.
- **Dziennik Korespondencji** — rejestr korespondencji przychodzącej i
  wychodzącej, prowadzony niezależnie od rejestrów spraw.

Obie księgi są tylko dopisywane (nieusuwalne), z łańcuchem skrótów jak Rejestr
Sprawy. Ich położenie ustala zmienna środowiskowa `DANACO_KANCELARIA_KATALOG`
(domyślnie `~/.danaco-kancelaria`) — brak zaszytych na sztywno ścieżek.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Optional

from ._infrastruktura import BlokadaPliku, get_logger, teraz

_log = get_logger(__name__)

PLIK_REPERTORIUM = "repertorium.jsonl"
PLIK_DZIENNIK = "dziennik-korespondencji.jsonl"

KIERUNKI = ("przychodzaca", "wychodzaca")


def katalog_kancelarii() -> Path:
    """Katalog ksiąg ogólnokancelaryjnych — ze zmiennej środowiskowej
    `DANACO_KANCELARIA_KATALOG`, domyślnie `~/.danaco-kancelaria`."""
    surowy = os.environ.get("DANACO_KANCELARIA_KATALOG", "").strip()
    baza = Path(surowy) if surowy else (Path.home() / ".danaco-kancelaria")
    baza.mkdir(parents=True, exist_ok=True)
    return baza


def korzen_magazynu() -> Optional[Path]:
    """Korzeń magazynu teczek spraw — ze zmiennej środowiskowej
    `DANACO_SPRAWY_KATALOG` (analogicznie do `DANACO_KANCELARIA_KATALOG`).

    Gdy zmienna jest ustawiona, ścieżki teczek w indeksie lokalizacji zapisuje
    się WZGLĘDEM tego korzenia (ta sama wartość działa identycznie lokalnie i na
    serwerze), a odnajdywanie sprawy po `id_sprawy` może przeskanować to
    poddrzewo. Gdy nie ustawiona — zwraca None (zachowanie jak dotąd: ścieżki
    teczek bezwzględne, bez skanu magazynu)."""
    surowy = os.environ.get("DANACO_SPRAWY_KATALOG", "").strip()
    if not surowy:
        return None
    baza = Path(surowy).expanduser()
    baza.mkdir(parents=True, exist_ok=True)
    return baza


def _normalizuj(x) -> str:
    return " ".join(str(x or "").strip().lower().split())


class _KsiegaDopisywana:
    """Wspólna mechanika księgi tylko dopisywanej z łańcuchem skrótów."""

    def __init__(self, sciezka: Path):
        self.sciezka = sciezka

    def _ostatni(self) -> Optional[dict]:
        try:
            tekst = self.sciezka.read_text(encoding="utf-8")
        except OSError:
            return None
        for linia in reversed(tekst.splitlines()):
            if not linia.strip():
                continue
            try:
                return json.loads(linia)
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
        return None

    @staticmethod
    def _skrot(wpis: dict) -> str:
        bez = {k: v for k, v in wpis.items() if k != "skrot"}
        return hashlib.sha256(
            json.dumps(bez, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()

    def dopisz(self, wpis: dict) -> dict:
        """Dopisuje wpis pod blokadą (seq, poprzedni_skrot, skrot; flush+fsync)."""
        self.sciezka.parent.mkdir(parents=True, exist_ok=True)
        with BlokadaPliku(self.sciezka):
            poprzedni = self._ostatni()
            wpis = dict(wpis)
            wpis["ts"] = wpis.get("ts") or teraz()
            wpis["seq"] = (int(poprzedni.get("seq", 0)) + 1) if poprzedni else 1
            wpis["poprzedni_skrot"] = poprzedni.get("skrot", "") if poprzedni else ""
            wpis["skrot"] = self._skrot(wpis)
            dane = (json.dumps(wpis, ensure_ascii=False) + "\n").encode("utf-8")
            with self.sciezka.open("ab") as f:
                f.write(dane)
                f.flush()
                os.fsync(f.fileno())
        return wpis

    def wpisy(self) -> list[dict]:
        try:
            tekst = self.sciezka.read_text(encoding="utf-8")
        except OSError:
            return []
        return [json.loads(l) for l in tekst.splitlines() if l.strip()]

    def weryfikuj_lancuch(self) -> dict:
        problemy: list[dict] = []
        poprzedni: Optional[dict] = None
        n = 0
        for w in self.wpisy():
            if "skrot" not in w:
                poprzedni = None
                continue
            if self._skrot(w) != w.get("skrot"):
                problemy.append({"seq": w.get("seq"), "powod": "ZLY_SKROT"})
            elif poprzedni is not None and w.get("poprzedni_skrot") != poprzedni.get("skrot"):
                problemy.append({"seq": w.get("seq"), "powod": "ZERWANY_LANCUCH"})
            n += 1
            poprzedni = w
        return {"ok": not problemy, "zweryfikowane": n, "problemy": problemy}


class Repertorium:
    """Rejestr wszystkich spraw w systemie (tylko dopisywany)."""

    def __init__(self, katalog: Optional[Path] = None):
        self._ksiega = _KsiegaDopisywana((katalog or katalog_kancelarii()) / PLIK_REPERTORIUM)

    def wpisz_sprawe(self, sygnatura: str, *, strony: Optional[list] = None,
                     przedmiot: str = "", organ: str = "", data_wszczecia: str = "",
                     szczegoly: Optional[dict] = None, id_sprawy: str = "") -> dict:
        """Wpisuje sygnaturę do Repertorium (przy dekretacji nowej sprawy).
        `strony` — podmioty postępowania (do powiązań podmiotowych); `przedmiot`
        — przedmiot sprawy (do powiązań przedmiotowych). Opcjonalny `id_sprawy`
        wiąże wpis ze stałym identyfikatorem sprawy (tożsamość niezależna od
        sygnatury)."""
        if not str(sygnatura or "").strip():
            raise ValueError("Wpis do Repertorium wymaga niepustej sygnatury.")
        return self._ksiega.dopisz({
            "zdarzenie": "SPRAWA_WPISANA",
            "sygnatura": sygnatura,
            "id_sprawy": str(id_sprawy or ""),
            "strony": [str(s) for s in (strony or [])],
            "przedmiot": przedmiot,
            "organ": organ,
            "data_wszczecia": data_wszczecia,
            "szczegoly": szczegoly or {},
        })

    def sprawy(self) -> list[dict]:
        """Aktualny obraz spraw z Repertorium (ostatni wpis per sygnatura)."""
        wg_sygnatury: dict[str, dict] = {}
        for w in self._ksiega.wpisy():
            syg = w.get("sygnatura")
            if syg and w.get("zdarzenie") == "SPRAWA_WPISANA":
                wg_sygnatury[syg] = w
        return list(wg_sygnatury.values())

    # ── indeks lokalizacji spraw (id_sprawy → położenie teczki) ──────────────
    # Repertorium pełni rolę INDEKSU lokalizacji: stały `id_sprawy` mapowany na
    # bieżące położenie teczki (ścieżka względna wobec korzenia magazynu) oraz
    # bieżącą sygnaturę. Wpisy są tylko dopisywane (łańcuch skrótów zachowany) —
    # aktualne położenie to OSTATNI wpis `LOKALIZACJA_SPRAWY` dla danego id.
    def wpisz_lokalizacje(self, id_sprawy: str, *, sciezka_wzgledna: str,
                          sygnatura_biezaca: str = "") -> dict:
        """Dopisuje/aktualizuje wpis lokalizacji sprawy (mapowanie
        `id_sprawy` → {sciezka_wzgledna, sygnatura_biezaca}). Tylko-dopisywanie —
        aktualne położenie wyznacza ostatni wpis dla danego `id_sprawy`."""
        if not str(id_sprawy or "").strip():
            raise ValueError("Wpis lokalizacji wymaga niepustego id_sprawy.")
        return self._ksiega.dopisz({
            "zdarzenie": "LOKALIZACJA_SPRAWY",
            "id_sprawy": id_sprawy,
            "sciezka_wzgledna": str(sciezka_wzgledna),
            "sygnatura_biezaca": sygnatura_biezaca,
        })

    def lokalizacje(self) -> dict[str, dict]:
        """Aktualny obraz lokalizacji (ostatni wpis `LOKALIZACJA_SPRAWY` per
        `id_sprawy`)."""
        wg_id: dict[str, dict] = {}
        for w in self._ksiega.wpisy():
            if w.get("zdarzenie") == "LOKALIZACJA_SPRAWY" and w.get("id_sprawy"):
                wg_id[w["id_sprawy"]] = w
        return wg_id

    def lokalizacja(self, id_sprawy: str) -> Optional[dict]:
        """Ostatni znany wpis lokalizacji dla `id_sprawy` (albo None)."""
        return self.lokalizacje().get(id_sprawy)

    def weryfikuj_lancuch(self) -> dict:
        return self._ksiega.weryfikuj_lancuch()


class DziennikKorespondencji:
    """Rejestr korespondencji przychodzącej i wychodzącej (tylko dopisywany)."""

    def __init__(self, katalog: Optional[Path] = None):
        self._ksiega = _KsiegaDopisywana((katalog or katalog_kancelarii()) / PLIK_DZIENNIK)

    def wpisz(self, *, kierunek: str, sygnatura: str = "", nadawca_adresat: str = "",
              data_dokumentu: str = "", numer_rejestracyjny: str = "",
              wynik_dekretacji: str = "", szczegoly: Optional[dict] = None) -> dict:
        """Wpis zupełny do Dziennika Korespondencji: kierunek
        (przychodząca/wychodząca), oznaczenie sprawy i wynik dekretacji."""
        if kierunek not in KIERUNKI:
            raise ValueError(f"Kierunek '{kierunek}' spoza słownika {KIERUNKI}.")
        return self._ksiega.dopisz({
            "zdarzenie": "KORESPONDENCJA",
            "kierunek": kierunek,
            "sygnatura": sygnatura,
            "nadawca_adresat": nadawca_adresat,
            "data_dokumentu": data_dokumentu,
            "numer_rejestracyjny": numer_rejestracyjny,
            "wynik_dekretacji": wynik_dekretacji,
            "szczegoly": szczegoly or {},
        })

    def wpisy(self) -> list[dict]:
        return [w for w in self._ksiega.wpisy() if w.get("zdarzenie") == "KORESPONDENCJA"]

    def weryfikuj_lancuch(self) -> dict:
        return self._ksiega.weryfikuj_lancuch()
