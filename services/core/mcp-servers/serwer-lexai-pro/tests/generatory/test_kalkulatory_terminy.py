# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Testy regresyjne kalkulatorow terminow (serwer/narzedzia/terminy).

Determinizm rachunku sprawdzany na konkretnych datach:
  * regula konca terminu na dzien wolny/sobote (art. 115 KC; art. 165 § 1 KPC),
  * przedawnienie z regula konca roku kalendarzowego (art. 118 zd. 2 KC),
  * kontrakt odpowiedzi i ostrzezenie o aktualnosci stanu prawnego,
  * walidacja bledow (zerowy termin przedawnienia).
"""
from __future__ import annotations

from datetime import date

import pytest

from conftest import sprawdz_odpowiedz

from serwer.narzedzia.terminy import narzedzie as T
from serwer.narzedzia.terminy import rachunek_terminu as rt


# ── Regula konca terminu (dzien wolny / sobota) ─────────────────────────────

def test_regula_konca_przesuwa_z_soboty_na_poniedzialek():
    """Apelacja cywilna (14 dni) od 2026-01-03: formalny koniec 2026-01-17
    (sobota) przesuwa sie na najblizszy dzien roboczy 2026-01-19 (poniedzialek).
    """
    kop = sprawdz_odpowiedz(
        T.terminy_rachunek("apelacja", "cywilny", data_zdarzenia="2026-01-03"))
    d = kop["dane"]
    assert d["znany"] is True
    assert d["termin_dni"] == 14
    assert d["data_uplywu_formalna"] == "2026-01-17"   # sobota
    assert d["data_uplywu"] == "2026-01-19"            # poniedzialek roboczy
    assert d["przesuniecie_konca_dni"] == 2
    assert "regula_konca" in d


def test_przesun_na_dzien_roboczy_dla_soboty():
    """2026-01-17 to sobota — przesuniecie na poniedzialek 2026-01-19."""
    wynik, przesunieto = rt.przesun_na_dzien_roboczy(date(2026, 1, 17))
    assert przesunieto is True
    assert wynik == date(2026, 1, 19)


def test_przesun_na_dzien_roboczy_dla_swieta_wielkanocy():
    """Poniedzialek Wielkanocny 2026 (2026-04-06) jest dniem wolnym —
    koniec terminu przesuwa sie na wtorek 2026-04-07 (dzien roboczy)."""
    swieta = rt.dni_wolne_od_pracy(2026)
    assert date(2026, 4, 6) in swieta          # Poniedzialek Wielkanocny
    wynik, przesunieto = rt.przesun_na_dzien_roboczy(date(2026, 4, 6))
    assert przesunieto is True
    assert wynik == date(2026, 4, 7)


def test_dzien_roboczy_nie_jest_przesuwany():
    """Zwykly dzien roboczy pozostaje bez zmian."""
    wynik, przesunieto = rt.przesun_na_dzien_roboczy(date(2026, 1, 19))
    assert przesunieto is False
    assert wynik == date(2026, 1, 19)


def test_termin_zachowany_i_uchybiony():
    """Ocena zachowania terminu wzgledem daty wniesienia."""
    kop = sprawdz_odpowiedz(T.terminy_rachunek(
        "apelacja", "cywilny", data_zdarzenia="2026-01-03",
        data_wniesienia="2026-01-19"))
    assert kop["dane"]["zachowany"] is True

    kop2 = sprawdz_odpowiedz(T.terminy_rachunek(
        "apelacja", "cywilny", data_zdarzenia="2026-01-03",
        data_wniesienia="2026-01-20"))
    assert kop2["dane"]["zachowany"] is False
    assert kop2["dane"]["spoznienie_dni"] == 1


# ── Przedawnienie (art. 118 zd. 2 KC) ───────────────────────────────────────

def test_przedawnienie_konczy_sie_na_koniec_roku():
    """Termin >= 2 lata: koniec biegnie do ostatniego dnia roku kalendarzowego.
    Bieg od 2020-06-15, 3 lata -> rocznica 2023-06-15, upływ 2023-12-31.
    Na dzien 2024-01-05 roszczenie jest przedawnione."""
    kop = sprawdz_odpowiedz(T.terminy_przedawnienie(
        "2020-06-15", lata=3, dzien_odniesienia="2024-01-05"))
    d = kop["dane"]
    assert d["koniec_roku_kalendarzowego"] is True
    assert d["data_uplywu_rocznica"] == "2023-06-15"
    assert d["data_uplywu"] == "2023-12-31"
    assert d["przedawnione"] is True
    assert d["liczba_dni"] == -5
    assert d["podstawa_prawna"] == "art. 117–118 KC"


def test_przedawnienie_dwa_lata_takze_koniec_roku():
    """Granica reguly: termin dokladnie 2 lata (24 m-ce) -> koniec roku."""
    kop = sprawdz_odpowiedz(T.terminy_przedawnienie(
        "2021-03-10", lata=2, dzien_odniesienia="2023-01-01"))
    d = kop["dane"]
    assert d["koniec_roku_kalendarzowego"] is True
    assert d["data_uplywu"] == "2023-12-31"
    assert d["przedawnione"] is False


def test_przedawnienie_krotkie_bez_reguly_konca_roku():
    """Termin krotszy niz 2 lata: upływ na rocznice, bez przesuniecia na koniec
    roku. Bieg od 2023-02-10, 1 rok -> upływ 2024-02-10."""
    kop = sprawdz_odpowiedz(T.terminy_przedawnienie(
        "2023-02-10", lata=1, dzien_odniesienia="2024-01-01"))
    d = kop["dane"]
    assert d["koniec_roku_kalendarzowego"] is False
    assert d["data_uplywu"] == "2024-02-10"
    assert d["przedawnione"] is False


def test_przedawnienie_ostrzezenie_o_aktualnosci():
    """Kalkulator przedawnienia niesie ostrzezenie o aktualnosci stanu prawnego."""
    kop = sprawdz_odpowiedz(T.terminy_przedawnienie("2020-01-01", lata=6))
    assert any("podlega weryfikacji" in o for o in kop["ostrzezenia"])
    assert kop["dane"]["metadane_stanu_prawnego"]["stan_prawny_na"]


def test_przedawnienie_zerowy_termin_daje_blad():
    """Brak podanej dlugosci terminu -> odpowiedz bledu (walidacja wejscia)."""
    kop = sprawdz_odpowiedz(T.terminy_przedawnienie("2020-01-01", lata=0, miesiace=0))
    assert kop["ok"] is False
    assert kop["blad"]["kod"] == "termin_przedawnienia_zerowy"


def test_termin_nieznany_nie_jest_bledem():
    """Nieznana para pismo/postepowanie: odpowiedz sukcesu ze znany=False,
    lagodna degradacja zamiast bledu."""
    kop = sprawdz_odpowiedz(T.terminy_rachunek("pismo_fikcyjne", "cywilny",
                                             data_zdarzenia="2026-01-03"))
    assert kop["ok"] is True
    assert kop["dane"]["znany"] is False


def test_terminy_rachunek_ostrzezenie_o_aktualnosci():
    kop = sprawdz_odpowiedz(T.terminy_rachunek(
        "apelacja", "cywilny", data_zdarzenia="2026-01-03"))
    assert any("podlega weryfikacji" in o for o in kop["ostrzezenia"])
