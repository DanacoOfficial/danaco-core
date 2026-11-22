# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Test rzeczywisty pojednanego mostu Danaco Hub — jeden kanał, dwa formaty.

Sprawdza, że obserwator skrzynki zleceń (hub/integracja/obserwator_zlecen.py)
obsługuje w JEDNYM kanale oba formaty zlecenia:

  · format backendu serwer_hub (pole status): NOWE → GOTOWE, wynik status OK,
  · format warstwy integracji (pole stan):    NOWE → ZAKONCZONE, wynik status OK.

Katalogi skrzynek są wspólne: DANACO_MCP_INBOX = DANACO_HUB_ZLECENIA oraz
DANACO_MCP_OUTBOX = DANACO_HUB_WYNIKI wskazują te same katalogi tymczasowe.
Uruchomienie w trybie próbnym (--jeden-przebieg --proba) — bez Claude Code.

Przebieg:
1. Katalogi tymczasowe; wspólne zmienne skrzynek (jeden kanał).
2. Skrzynka zleceń: zlecenie w formacie serwer_hub (status NOWE), zlecenie
   w formacie własnym (stan NOWE) oraz zlecenie już domknięte (status GOTOWE).
3. Obserwator --jeden-przebieg --proba.
4. Kontrola: dla obu świeżych zleceń powstał plik wyniku (status OK,
   identyfikator zgodny z id), zlecenie serwer_hub oznaczone GOTOWE,
   zlecenie własne oznaczone ZAKONCZONE; zlecenie już domknięte nietknięte.

Wykonanie: python testy/test_hub_most_pojednany.py
Wynik: [OK]/[BLAD] przy każdym sprawdzeniu; kod wyjścia 0 = WYKONANY W CAŁOŚCI.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BAZA = Path(__file__).resolve().parent.parent
OBSERWATOR = BAZA / "hub" / "integracja" / "obserwator_zlecen.py"

licznik_ok = 0
licznik_bledow = 0


def sprawdz(opis: str, warunek: bool, szczegoly: str = "") -> None:
    global licznik_ok, licznik_bledow
    if warunek:
        licznik_ok += 1
        print(f"[OK]   {opis}")
    else:
        licznik_bledow += 1
        dopisek = f" — {szczegoly}" if szczegoly else ""
        print(f"[BLAD] {opis}{dopisek}")


def zapisz_json(sciezka: Path, tresc: dict) -> None:
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    sciezka.write_text(json.dumps(tresc, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")


def wczytaj_json(sciezka: Path) -> dict:
    return json.loads(sciezka.read_text(encoding="utf-8"))


def uruchom_obserwatora(srodowisko: dict,
                        *argumenty: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(OBSERWATOR), *argumenty],
        env=srodowisko, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120)


def main() -> int:
    katalog_testowy = Path(tempfile.mkdtemp(prefix="danaco-hub-most-"))
    try:
        zlecenia = katalog_testowy / "zlecenia"
        wyniki = katalog_testowy / "wyniki"
        zlecenia.mkdir(parents=True)
        wyniki.mkdir(parents=True)

        # Jeden kanał: backend serwer_hub (DANACO_MCP_*) i obserwator
        # (DANACO_HUB_*) wskazują te same katalogi.
        srodowisko = dict(os.environ)
        srodowisko.update({
            "DANACO_MCP_INBOX": str(zlecenia),
            "DANACO_HUB_ZLECENIA": str(zlecenia),
            "DANACO_MCP_OUTBOX": str(wyniki),
            "DANACO_HUB_WYNIKI": str(wyniki),
            "DANACO_HUB_INTERWAL": "1",
            "PYTHONIOENCODING": "utf-8",
        })

        # ── Zlecenie w formacie backendu serwer_hub (pole status) ─────────
        plik_serwer = zlecenia / "AUDYT-0001.json"
        zapisz_json(plik_serwer, {
            "id": "AUDYT-0001",
            "case_folder": "00001_TEST_Kowalski-Jan",
            "sygnatura": "I C 1/2026",
            "preset": "audyt",
            "parametry": {},
            "punkt_kontrolny": False,
            "utworzono": "2026-07-13T10:00:00",
            "status": "NOWE",
        })

        # ── Zlecenie w formacie warstwy integracji (pole stan) ────────────
        plik_wlasny = zlecenia / "OWN-0001.json"
        zapisz_json(plik_wlasny, {
            "id": "OWN-0001", "stan": "NOWE", "zakres": "analiza",
            "sprawa": "00001", "tresc": "Analiza akt sprawy testowej.",
        })

        # ── Zlecenie już domknięte (status GOTOWE) — musi być pominięte ───
        plik_domkniete = zlecenia / "AUDYT-9999.json"
        zapisz_json(plik_domkniete, {
            "id": "AUDYT-9999",
            "case_folder": "00001_TEST_Kowalski-Jan",
            "sygnatura": "I C 1/2026",
            "preset": "audyt", "parametry": {}, "punkt_kontrolny": False,
            "utworzono": "2026-07-12T08:00:00", "status": "GOTOWE",
        })

        # ── Uruchomienie obserwatora ──────────────────────────────────────
        przebieg = uruchom_obserwatora(
            srodowisko, "--jeden-przebieg", "--proba")
        sprawdz("obserwator --jeden-przebieg --proba zakończony kodem 0",
                przebieg.returncode == 0,
                (przebieg.stderr or "").strip()[:300])

        # ── Kontrola: zlecenie serwer_hub (status) ────────────────────────
        wynik_serwer_plik = wyniki / "AUDYT-0001.json"
        sprawdz("plik wyniku zlecenia serwer_hub w skrzynce wyników",
                wynik_serwer_plik.is_file())
        wynik_serwer = (wczytaj_json(wynik_serwer_plik)
                        if wynik_serwer_plik.is_file() else {})
        sprawdz("wynik serwer_hub ma status OK",
                wynik_serwer.get("status") == "OK",
                f"status={wynik_serwer.get('status')}")
        sprawdz("wynik serwer_hub — identyfikator zgodny z id zlecenia",
                wynik_serwer.get("id") == "AUDYT-0001"
                and wynik_serwer.get("job_id") == "AUDYT-0001",
                json.dumps({k: wynik_serwer.get(k) for k in ("id", "job_id")},
                           ensure_ascii=False))
        sprawdz("wynik serwer_hub niesie adnotację PRÓBA",
                wynik_serwer.get("wynik") == "PRÓBA",
                f"wynik={wynik_serwer.get('wynik')}")

        zlecenie_serwer_po = wczytaj_json(plik_serwer)
        sprawdz("zlecenie serwer_hub oznaczone GOTOWE",
                zlecenie_serwer_po.get("status") == "GOTOWE",
                f"status={zlecenie_serwer_po.get('status')}")
        sprawdz("zlecenie serwer_hub ma znaczniki podjęcia i zakończenia",
                bool(zlecenie_serwer_po.get("podjeto"))
                and bool(zlecenie_serwer_po.get("zakonczono")))

        # ── Kontrola: zlecenie w formacie własnym (stan) ──────────────────
        wynik_wlasny_plik = wyniki / "OWN-0001.json"
        sprawdz("plik wyniku zlecenia własnego w skrzynce wyników",
                wynik_wlasny_plik.is_file())
        wynik_wlasny = (wczytaj_json(wynik_wlasny_plik)
                        if wynik_wlasny_plik.is_file() else {})
        sprawdz("wynik własny ma status OK i identyfikator zgodny z id",
                wynik_wlasny.get("status") == "OK"
                and wynik_wlasny.get("id") == "OWN-0001",
                json.dumps({k: wynik_wlasny.get(k) for k in ("id", "status")},
                           ensure_ascii=False))

        zlecenie_wlasny_po = wczytaj_json(plik_wlasny)
        sprawdz("zlecenie własne oznaczone ZAKONCZONE",
                zlecenie_wlasny_po.get("stan") == "ZAKONCZONE",
                f"stan={zlecenie_wlasny_po.get('stan')}")

        # ── Kontrola: zlecenie już domknięte pozostało nietknięte ─────────
        domkniete_po = wczytaj_json(plik_domkniete)
        sprawdz("zlecenie już domknięte (GOTOWE) pominięte i nietknięte",
                domkniete_po.get("status") == "GOTOWE"
                and "podjeto" not in domkniete_po
                and not (wyniki / "AUDYT-9999.json").exists(),
                json.dumps({"status": domkniete_po.get("status"),
                            "podjeto": domkniete_po.get("podjeto"),
                            "wynik_istnieje": (wyniki / "AUDYT-9999.json").exists()},
                           ensure_ascii=False))

        # ── Wynik końcowy ─────────────────────────────────────────────────
        print(f"\nSprawdzenia: {licznik_ok} prawidłowe, "
              f"{licznik_bledow} z błędem.")
        if licznik_bledow == 0:
            print("WYNIK: WYKONANY W CAŁOŚCI")
            return 0
        print("WYNIK: NIEWYKONANY — sprawdzenia z błędem wymagają poprawy.")
        return 1
    finally:
        shutil.rmtree(katalog_testowy, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
