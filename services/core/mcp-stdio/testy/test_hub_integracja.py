# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Test rzeczywisty modułów integracyjnych Danaco Hub × Danaco LexAI Pro.

Przebieg:
1. W katalogach tymczasowych powstaje teczka testowa wprost strukturą plików
   (repertorium → sprawy/00001_TEST_Kowalski-Jan/… z kompletem plików
   rejestrowych o minimalnych prawidłowych treściach).
2. Odbicie stanu (hub/integracja/odbicie_stanu.py --raz) → kontrola magazynu
   spraw: pola Karty Sprawy, wersja Mapy, liczba dokumentów, ostatnie wpisy
   Rejestru, wykazy plików opracowania/ i pisma/.
3. Zlecenie NOWE w skrzynce zleceń → obserwator
   (hub/integracja/obserwator_zlecen.py --jeden-przebieg --proba) → kontrola:
   zlecenie ZAKONCZONE, wynik PRÓBA w skrzynce wyników; zlecenie już
   zakończone pozostaje nietknięte.

Wykonanie: python testy/test_hub_integracja.py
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
ODBICIE = BAZA / "hub" / "integracja" / "odbicie_stanu.py"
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


def utworz_teczke_testowa(repertorium: Path) -> Path:
    """Teczka testowa wprost strukturą plików (bez udziału serwera)."""
    teczka = repertorium / "sprawy" / "00001_TEST_Kowalski-Jan"
    for podfolder in ("akta", "pisma", "lex", "opracowania", "pliki-rej"):
        (teczka / podfolder).mkdir(parents=True)

    zapisz_json(teczka / "pliki-rej" / "karta.json", {
        "id": "00001", "sygnatura": "TEST", "strona": "Kowalski-Jan",
        "data_wpływu": "2026-07-01", "data_rejestracji": "2026-07-01",
        "tryb_interakcji": "pełna kontrola", "linia_procesowa": "linia I",
        "sad_probny": True, "klauzula_pilnosci": "pilna",
        "termin_reakcji": "2026-07-20", "tory_incydentalne": [],
        "status": "aktywna",
    })
    zapisz_json(teczka / "pliki-rej" / "mapa.json", {
        "id": "00001", "sygnatura": "TEST",
        "data_aktualizacji": "2026-07-10", "wersja": 3,
        "dokumenty": [{"nazwa": "pozew.pdf"},
                      {"nazwa": "odpowiedz-na-pozew.pdf"}],
        "twierdzenia": [], "chronologia": [],
    })
    zapisz_json(teczka / "pliki-rej" / "rejestr.json", {
        "id": "00001", "sygnatura": "TEST", "wpisy": [
            {"nr": 1, "data": "2026-07-01T10:00:00",
             "czynność": "założenie teczki", "wykonawca": "Sekretarz",
             "wynik": "teczka założona", "status": "zakończona"},
            {"nr": 2, "data": "2026-07-02T11:00:00",
             "czynność": "dekretacja wpływu", "wykonawca": "Sekretarz",
             "wynik": "wpis do Repertorium", "status": "zakończona"},
            {"nr": 3, "data": "2026-07-05T09:30:00",
             "czynność": "analiza akt", "wykonawca": "Senior Partner",
             "wynik": "mapa sprawy uzupełniona", "status": "zakończona"},
            {"nr": 4, "data": "2026-07-10T14:15:00",
             "czynność": "uzgodnienie toru", "wykonawca": "Senior Partner",
             "wynik": "tor sprawy oznaczony", "status": "zakończona"},
        ],
    })

    (teczka / "opracowania" / "analiza-prawna.md").write_text(
        "# Analiza prawna — sprawa testowa\n\nTreść testowa.\n",
        encoding="utf-8")
    (teczka / "pisma" / "pozew.pdf").write_bytes(b"%PDF-1.4\n% tresc testowa\n")
    return teczka


def uruchom_modul(skrypt: Path, srodowisko: dict,
                  *argumenty: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(skrypt), *argumenty],
        env=srodowisko, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120)


def main() -> int:
    katalog_testowy = Path(tempfile.mkdtemp(prefix="danaco-hub-integracja-"))
    try:
        repertorium = katalog_testowy / "repertorium"
        katalog_hub = katalog_testowy / "hub"
        zlecenia = katalog_hub / "zlecenia"
        wyniki = katalog_hub / "wyniki"
        magazyn_plik = katalog_hub / "magazyn-spraw.json"
        zlecenia.mkdir(parents=True)
        wyniki.mkdir(parents=True)

        srodowisko = dict(os.environ)
        srodowisko.update({
            "DANACO_REPERTORIUM": str(repertorium),
            "DANACO_HUB_MAGAZYN": str(magazyn_plik),
            "DANACO_HUB_ZLECENIA": str(zlecenia),
            "DANACO_HUB_WYNIKI": str(wyniki),
            "DANACO_HUB_INTERWAL": "1",
            "PYTHONIOENCODING": "utf-8",
        })

        # ── 1. Teczka testowa ────────────────────────────────────────────
        teczka = utworz_teczke_testowa(repertorium)
        sprawdz("teczka testowa utworzona strukturą plików",
                (teczka / "pliki-rej" / "karta.json").is_file())

        # ── 2. Odbicie stanu → magazyn spraw ─────────────────────────────
        przebieg_odbicia = uruchom_modul(ODBICIE, srodowisko, "--raz")
        sprawdz("odbicie_stanu --raz zakończone kodem 0",
                przebieg_odbicia.returncode == 0,
                (przebieg_odbicia.stderr or "").strip()[:300])
        sprawdz("magazyn spraw zapisany", magazyn_plik.is_file())

        magazyn = wczytaj_json(magazyn_plik) if magazyn_plik.is_file() else {}
        sprawdz("magazyn zawiera znacznik czasu odbicia",
                bool(magazyn.get("znacznik_odbicia")))
        sprawdz("magazyn wykazuje jedną sprawę",
                magazyn.get("liczba_spraw") == 1
                and len(magazyn.get("sprawy") or []) == 1,
                f"liczba_spraw={magazyn.get('liczba_spraw')}")

        sprawa = (magazyn.get("sprawy") or [{}])[0]
        sprawdz("pola Karty Sprawy w magazynie (id, sygnatura, strona, status)",
                sprawa.get("id") == "00001"
                and sprawa.get("sygnatura") == "TEST"
                and sprawa.get("strona") == "Kowalski-Jan"
                and sprawa.get("status") == "aktywna",
                json.dumps({k: sprawa.get(k) for k in
                            ("id", "sygnatura", "strona", "status")},
                           ensure_ascii=False))
        sprawdz("pola toru sprawy w magazynie (linia, tryb, termin, klauzula)",
                sprawa.get("linia_procesowa") == "linia I"
                and sprawa.get("tryb_interakcji") == "pełna kontrola"
                and sprawa.get("termin_reakcji") == "2026-07-20"
                and sprawa.get("klauzula_pilnosci") == "pilna")
        sprawdz("wersja Mapy Sprawy i liczba dokumentów",
                sprawa.get("wersja_mapy") == 3
                and sprawa.get("liczba_dokumentow") == 2,
                f"wersja_mapy={sprawa.get('wersja_mapy')}, "
                f"liczba_dokumentow={sprawa.get('liczba_dokumentow')}")
        ostatnie = sprawa.get("ostatnie_wpisy_rejestru") or []
        sprawdz("ostatnie trzy wpisy Rejestru Sprawy (nr 2, 3, 4)",
                [w.get("nr") for w in ostatnie] == [2, 3, 4],
                f"numery={[w.get('nr') for w in ostatnie]}")
        opracowania = sprawa.get("opracowania") or []
        pisma = sprawa.get("pisma") or []
        sprawdz("wykaz plików opracowania/ (nazwa i data)",
                len(opracowania) == 1
                and opracowania[0].get("plik") == "analiza-prawna.md"
                and bool(opracowania[0].get("zmieniono")))
        sprawdz("wykaz plików pisma/ (nazwa i data)",
                len(pisma) == 1 and pisma[0].get("plik") == "pozew.pdf"
                and bool(pisma[0].get("zmieniono")))

        # ── 3. Zlecenie NOWE → obserwator w trybie próbnym ───────────────
        plik_zlecenia = zlecenia / "Z-0001.json"
        zapisz_json(plik_zlecenia, {
            "id": "Z-0001", "stan": "NOWE", "zakres": "analiza",
            "sprawa": "00001", "tresc": "Analiza akt sprawy testowej.",
        })
        plik_zakonczonego = zlecenia / "Z-0000.json"
        zapisz_json(plik_zakonczonego, {
            "id": "Z-0000", "stan": "ZAKONCZONE", "zakres": "analiza",
            "sprawa": "00001", "tresc": "Zlecenie już obsłużone.",
        })

        przebieg_obserwatora = uruchom_modul(
            OBSERWATOR, srodowisko, "--jeden-przebieg", "--proba")
        sprawdz("obserwator_zlecen --jeden-przebieg --proba zakończony kodem 0",
                przebieg_obserwatora.returncode == 0,
                (przebieg_obserwatora.stderr or "").strip()[:300])

        zlecenie_po = wczytaj_json(plik_zlecenia)
        sprawdz("zlecenie NOWE oznaczone jako ZAKONCZONE",
                zlecenie_po.get("stan") == "ZAKONCZONE",
                f"stan={zlecenie_po.get('stan')}")
        sprawdz("zlecenie ma znaczniki podjęcia i zakończenia",
                bool(zlecenie_po.get("podjeto"))
                and bool(zlecenie_po.get("zakonczono")))

        plik_wyniku = wyniki / "Z-0001.json"
        sprawdz("plik wyniku w skrzynce wyników", plik_wyniku.is_file())
        wynik = wczytaj_json(plik_wyniku) if plik_wyniku.is_file() else {}
        sprawdz("wynik PRÓBA dla zlecenia Z-0001",
                wynik.get("wynik") == "PRÓBA" and wynik.get("id") == "Z-0001",
                json.dumps({k: wynik.get(k) for k in ("id", "wynik")},
                           ensure_ascii=False))

        zakonczone_po = wczytaj_json(plik_zakonczonego)
        sprawdz("zlecenie już zakończone pozostało nietknięte",
                zakonczone_po.get("stan") == "ZAKONCZONE"
                and "podjeto" not in zakonczone_po
                and not (wyniki / "Z-0000.json").exists())

        # ── Wynik końcowy ────────────────────────────────────────────────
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
