# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Testy regresyjne kalkulatorow kosztow (serwer/narzedzia/koszty).

Determinizm rachunku na konkretnych kwotach:
  * oplata cywilna 5% z progami min/max (art. 13 u.k.s.c.),
  * odsetki: stala stawka i zmienna stawka z podokresami (konkretna kwota),
  * wartosc przedmiotu sporu (WPS) — pominiecie odsetek obok roszczenia
    glownego (art. 20 KPC),
  * wlasciwosc rzeczowa: prog SR/SO (art. 16–17 KPC),
  * walidacja bledow (wartosc ujemna, brak stawki, wiele zrodel stawki),
  * nadpisanie stawki przez zmienna srodowiskowa,
  * ostrzezenie o aktualnosci stanu prawnego oraz kontrakt odpowiedzi.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from conftest import sprawdz_odpowiedz

from serwer.narzedzia.koszty import narzedzie as K

_KORZEN = Path(__file__).resolve().parents[2]


# ── Oplata cywilna: 5% z progami ────────────────────────────────────────────

def test_oplata_cywilna_piec_procent():
    kop = sprawdz_odpowiedz(K.koszty_oplata_cywilna(100_000.0, "pozew"))
    assert kop["dane"]["oplata_pln"] == 5000.0


def test_oplata_cywilna_minimum():
    """5% ze 100 zl = 5 zl -> podniesienie do minimum 30 zl."""
    kop = sprawdz_odpowiedz(K.koszty_oplata_cywilna(100.0, "pozew"))
    assert kop["dane"]["oplata_pln"] == 30.0


def test_oplata_cywilna_maksimum():
    """5% z 10 mln = 500 000 zl -> ograniczenie do maksimum 200 000 zl."""
    kop = sprawdz_odpowiedz(K.koszty_oplata_cywilna(10_000_000.0, "pozew"))
    assert kop["dane"]["oplata_pln"] == 200_000.0


def test_oplata_cywilna_sprzeciw_bez_oplaty():
    """Sprzeciw od nakazu zaplaty w terminie — bez oplaty (art. 19 ust. 4)."""
    kop = sprawdz_odpowiedz(K.koszty_oplata_cywilna(50_000.0, "sprzeciw"))
    assert kop["dane"]["oplata_pln"] == 0.0


def test_oplata_cywilna_wartosc_ujemna_daje_blad():
    kop = sprawdz_odpowiedz(K.koszty_oplata_cywilna(-5.0, "pozew"))
    assert kop["ok"] is False
    assert kop["blad"]["kod"] == "wartosc_ujemna"


def test_oplata_cywilna_ostrzezenie_o_aktualnosci():
    kop = sprawdz_odpowiedz(K.koszty_oplata_cywilna(100_000.0, "pozew"))
    assert any("podlega weryfikacji" in o for o in kop["ostrzezenia"])


# ── Odsetki: stala stawka ───────────────────────────────────────────────────

def test_odsetki_stala_stawka_konkretna_kwota():
    """10 000 zl x 10% za caly rok 2024 (366 dni, baza 365) = 1002,74 zl.

    Baza 365 przy 366 dniach kalendarzowych: 10000 * 0.10 * 366/365 = 1002,74.
    """
    kop = sprawdz_odpowiedz(K.koszty_odsetki(
        10_000.0, "2024-01-01", "2024-12-31", stawka_roczna=0.10))
    d = kop["dane"]
    assert d["odsetki_pln"] == 1002.74
    assert d["liczba_dni"] == 366
    assert d["baza_dni_roku"] == 365


# ── Odsetki: zmienna stawka (podokresy) ─────────────────────────────────────

def test_odsetki_zmienna_stawka_sumuje_podokresy():
    """Zmienna stawka: 10% do 30.06.2024, 5% od 01.07.2024. Suma podokresow.

    Podokres 1: 2024-01-01..2024-06-30 (182 dni) -> 10000*0.10*182/365 = 498,63.
    Podokres 2: 2024-07-01..2024-12-31 (184 dni) -> 10000*0.05*184/365 = 252,05.
    Razem 750,68 zl; laczna liczba dni 366.
    """
    kop = sprawdz_odpowiedz(K.koszty_odsetki(
        10_000.0, "2024-01-01", "2024-12-31", podokresy=[
            {"od": "2024-01-01", "do": "2024-06-30", "stawka_roczna": 0.10},
            {"od": "2024-07-01", "do": "2024-12-31", "stawka_roczna": 0.05},
        ]))
    d = kop["dane"]
    assert d["odsetki_pln"] == 750.68
    assert d["liczba_dni"] == 366
    assert len(d["podokresy"]) == 2
    assert d["podokresy"][0]["odsetki_pln"] == 498.63
    assert d["podokresy"][1]["odsetki_pln"] == 252.05
    # Suma podokresow rowna sie wartosci zbiorczej (spojnosc rachunku).
    assert round(sum(p["odsetki_pln"] for p in d["podokresy"]), 2) == d["odsetki_pln"]


def test_odsetki_harmonogram_nazwany_niesie_ostrzezenie():
    """Uzycie nazwanego harmonogramu stawek z konfiguracji -> ostrzezenie o
    aktualnosci (stawki odsetek zmieniaja sie w czasie)."""
    kop = sprawdz_odpowiedz(K.koszty_odsetki(
        10_000.0, "2025-01-01", "2025-12-31",
        rodzaj_stawki="ustawowe_za_opoznienie"))
    assert kop["ok"] is True
    assert kop["dane"]["odsetki_pln"] > 0
    assert any("podlega weryfikacji" in o for o in kop["ostrzezenia"])


def test_odsetki_brak_stawki_daje_blad():
    kop = sprawdz_odpowiedz(K.koszty_odsetki(1000.0, "2024-01-01", "2024-12-31"))
    assert kop["ok"] is False
    assert kop["blad"]["kod"] == "brak_stawki"


def test_odsetki_wiele_zrodel_stawki_daje_blad():
    kop = sprawdz_odpowiedz(K.koszty_odsetki(
        1000.0, "2024-01-01", "2024-12-31", stawka_roczna=0.10,
        rodzaj_stawki="ustawowe_za_opoznienie"))
    assert kop["ok"] is False
    assert kop["blad"]["kod"] == "wiele_zrodel_stawki"


def test_odsetki_kwota_ujemna_daje_blad():
    kop = sprawdz_odpowiedz(K.koszty_odsetki(
        -1.0, "2024-01-01", "2024-12-31", stawka_roczna=0.10))
    assert kop["ok"] is False
    assert kop["blad"]["kod"] == "kwota_ujemna"


# ── Wartosc przedmiotu sporu (art. 20 KPC) ──────────────────────────────────

def test_wps_pomija_odsetki_obok_roszczenia_glownego():
    """Odsetki dochodzone obok roszczenia glownego NIE wchodza do WPS
    (art. 20 KPC)."""
    kop = sprawdz_odpowiedz(K.koszty_wartosc_przedmiotu([
        {"opis": "naleznosc glowna", "kwota": 50_000},
        {"opis": "odsetki", "kwota": 5_000, "odsetki": True},
    ], "spor"))
    d = kop["dane"]
    assert d["wartosc_pln"] == 50_000.0
    assert len(d["skladniki_niewliczone"]) == 1
    assert d["skladniki_niewliczone"][0]["kwota"] == 5_000.0


def test_wps_odsetki_jako_samodzielne_roszczenie_wliczane():
    """Gdy odsetki stanowia samodzielne roszczenie (odsetki_wliczane=True) —
    wchodza do wartosci przedmiotu sporu."""
    kop = sprawdz_odpowiedz(K.koszty_wartosc_przedmiotu([
        {"opis": "naleznosc glowna", "kwota": 50_000},
        {"opis": "odsetki", "kwota": 5_000, "odsetki": True},
    ], "spor", odsetki_wliczane=True))
    assert kop["dane"]["wartosc_pln"] == 55_000.0


def test_wps_skladnik_kwota_ujemna_daje_blad():
    kop = sprawdz_odpowiedz(K.koszty_wartosc_przedmiotu(
        [{"opis": "x", "kwota": -1}], "spor"))
    assert kop["ok"] is False
    assert kop["blad"]["kod"] == "skladnik_kwota_ujemna"


# ── Wlasciwosc rzeczowa: prog SR/SO (art. 16–17 KPC) ────────────────────────

def test_wlasciwosc_powyzej_progu_sad_okregowy():
    kop = sprawdz_odpowiedz(K.koszty_wlasciwosc_rzeczowa(
        "cywilny", "pozew", wartosc_przedmiotu_pln=150_000.0))
    assert kop["dane"]["szczebel"] == "sąd okręgowy"


def test_wlasciwosc_ponizej_progu_sad_rejonowy():
    kop = sprawdz_odpowiedz(K.koszty_wlasciwosc_rzeczowa(
        "cywilny", "pozew", wartosc_przedmiotu_pln=80_000.0))
    assert kop["dane"]["szczebel"] == "sąd rejonowy"


def test_wlasciwosc_na_progu_sad_rejonowy():
    """Wartosc dokladnie na progu 100 000 zl — nie przekracza -> sad rejonowy
    (regula 'przekracza prog', art. 16 KPC)."""
    kop = sprawdz_odpowiedz(K.koszty_wlasciwosc_rzeczowa(
        "cywilny", "pozew", wartosc_przedmiotu_pln=100_000.0))
    assert kop["dane"]["szczebel"] == "sąd rejonowy"


def test_wlasciwosc_bez_wartosci_nieustalona():
    kop = sprawdz_odpowiedz(K.koszty_wlasciwosc_rzeczowa("cywilny", "pozew"))
    assert kop["dane"]["szczebel"] == "nieustalony"


# ── Nadpisanie stawki przez zmienna srodowiskowa ────────────────────────────

def _oplata_w_podprocesie(env_extra: dict) -> float:
    """Uruchamia kalkulator w swiezym interpreterze z nadpisanym srodowiskiem.

    Konfiguracja odczytuje zmienne srodowiskowe przy imporcie, wiec nadpisanie
    weryfikujemy w osobnym procesie (czysty stan importu, brak wplywu na inne
    testy).
    """
    import os
    kod = (
        "import sys, json;"
        f"sys.path.insert(0, r'{_KORZEN}');"
        "from serwer.narzedzia.koszty import narzedzie as K;"
        "r=K.koszty_oplata_cywilna(100000.0,'pozew');"
        "print(r['dane']['oplata_pln'])"
    )
    srod = dict(os.environ)
    srod["PYTHONUTF8"] = "1"
    srod.update(env_extra)
    wynik = subprocess.run([sys.executable, "-c", kod], capture_output=True,
                           text=True, env=srod)
    assert wynik.returncode == 0, wynik.stderr
    return float(wynik.stdout.strip().splitlines()[-1])


def test_nadpisanie_stawki_stosunkowej_zmienna_srodowiskowa():
    """Domyslnie 5% -> 5000 zl; po nadpisaniu ulamka na 4% -> 4000 zl."""
    domyslna = _oplata_w_podprocesie({})
    assert domyslna == 5000.0
    nadpisana = _oplata_w_podprocesie(
        {"DANACO_KOSZTY_OPLATA_STOSUNKOWA_ULAMEK": "0.04"})
    assert nadpisana == 4000.0


# ── Kontrakt odpowiedzi: pola obowiazkowe ──────────────────────────────────────

def test_odpowiedz_sukcesu_ma_wymagane_pola():
    kop = K.koszty_oplata_cywilna(100_000.0, "pozew")
    assert set(("ok", "dane", "wersja", "ostrzezenia")).issubset(kop.keys())
    assert kop["ok"] is True


def test_odpowiedz_bledu_ma_wymagane_pola():
    kop = K.koszty_oplata_cywilna(-1.0, "pozew")
    assert kop["ok"] is False
    assert set(("kod", "opis", "szczegoly")).issubset(kop["blad"].keys())
