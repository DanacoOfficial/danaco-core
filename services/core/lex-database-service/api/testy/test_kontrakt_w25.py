# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Testy kontraktu API LEX — W-25 (postać jednostki, najstarsze brzmienie,
liczba_wszystkich, bufor) i W-21 (bramka frazy na granicy API).

Uruchomienie (baza tylko do odczytu, bez dotykania usługi systemd):
    /srv/danaco/baza-lex/dane/.venv/bin/python -m pytest -q api/testy/
albo bez pytest:
    /srv/danaco/baza-lex/dane/.venv/bin/python api/testy/test_kontrakt_w25.py

Trasy wołane są w procesie (api_lex._obsluz / api_lex.obsluz), więc test nie
otwiera gniazda i nie konkuruje z produkcyjnym procesem o pamięć indeksu.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DANACO_LEX_TOKEN", "test-tylko-import")

import api_lex  # noqa: E402


# ── W-25: postać jednostki redakcyjnej ────────────────────────────────────
def test_numer_jednostki_z_kazdego_zapisu():
    assert api_lex.numer_jednostki("415") == "415"
    assert api_lex.numer_jednostki("art. 415") == "415"
    assert api_lex.numer_jednostki("Art. 415") == "415"
    assert api_lex.numer_jednostki("artykuł 415") == "415"
    assert api_lex.numer_jednostki("52 § 1 pkt 1") == "52"
    assert api_lex.numer_jednostki("385¹") == "385^1"
    assert api_lex.numer_jednostki("") is None


def test_czlony_jednostki():
    assert api_lex.czlony_jednostki("52 § 1 pkt 1") == {"paragraf": "1",
                                                        "punkt": "1"}
    assert api_lex.czlony_jednostki("12 ust. 2 lit. a") == {"ustep": "2",
                                                            "litera": "a"}
    assert api_lex.czlony_jednostki("415") == {}


def test_fragment_jednostki_wycina_punkt():
    tekst = ("§ 1. Pracodawca może rozwiązać umowę:\n"
             "1) ciężkiego naruszenia obowiązków;\n"
             "2) popełnienia przestępstwa;\n"
             "§ 2. Rozwiązanie nie może nastąpić po miesiącu.")
    frag = api_lex.fragment_jednostki(tekst, {"paragraf": "1", "punkt": "1"})
    assert frag == "1) ciężkiego naruszenia obowiązków;"
    assert api_lex.fragment_jednostki(tekst, {"paragraf": "9"}) is None


def test_artykul_przyjmuje_kazdy_zapis():
    for zapis in ("415", "art. 415", "Art. 415", "artykuł 415"):
        odp = api_lex._obsluz("/artykul", {"akt": "KC", "jednostka": zapis})
        assert odp["znaleziono"] is True, zapis
        assert odp["numer"] == "415", zapis
    goly = api_lex._obsluz("/artykul", {"akt": "KC", "jednostka": "415"})
    assert "jednostka_zapytana" not in goly       # zgodność wsteczna


def test_artykul_z_czlonem_nizszym():
    odp = api_lex._obsluz("/artykul", {"akt": "KP", "jednostka": "52 § 1 pkt 1"})
    assert odp["znaleziono"] is True
    assert odp["numer"] == "52"
    assert odp["czlony"] == {"paragraf": "1", "punkt": "1"}
    assert odp["fragment"] and "ciężkiego naruszenia" in odp["fragment"]


# ── W-25: najstarsze znane brzmienie zamiast „nie znaleziono" ─────────────
def test_aktualnosc_przed_najstarsza_wersja():
    odp = api_lex._obsluz("/aktualnosc",
                          {"akt": "USport", "jednostka": "1",
                           "data": "2005-01-01"})
    brzmienie = odp["brzmienie_na_dzien"]
    assert brzmienie["znaleziono"] is True
    assert brzmienie["z_najstarszej_wersji"] is True
    assert brzmienie["najstarsza_znana_wersja"]
    assert "nie zna brzmienia" in brzmienie["zastrzezenie"]


def test_aktualnosc_w_zasiegu_historii_bez_zastrzezenia():
    odp = api_lex._obsluz("/aktualnosc",
                          {"akt": "KC", "jednostka": "415",
                           "data": "2010-01-01"})
    brzmienie = odp["brzmienie_na_dzien"]
    assert brzmienie["znaleziono"] is True
    assert "z_najstarszej_wersji" not in brzmienie


# ── W-21: bramka frazy na granicy API ─────────────────────────────────────
def test_puste_zapytanie_odrzucone():
    for cialo in ({"zapytanie": ""}, {"zapytanie": "   "},
                  {"zapytanie": "i oraz w na"}, {"zapytanie": "... ---"}):
        try:
            api_lex._obsluz("/szukaj", dict(cialo, zakres="orzecznictwo"))
        except api_lex.BladWejscia as blad:
            assert "zapytanie" in str(blad)
        else:
            raise AssertionError(f"przeszło bez błędu: {cialo}")


def test_fraza_tresciwa_przechodzi_bramke():
    assert api_lex._fraza({"zapytanie": "zasiedzenie służebności przesyłu"})
    assert api_lex._fraza({"zapytanie": "art. 415 kc"})
    assert api_lex._fraza({"zapytanie": "IV CSK 402/09"})


# ── W-25: liczba wszystkich trafień z filtrem w zapytaniu ─────────────────
def test_liczba_trafien_z_filtrem_w_sql():
    con = api_lex.nawigator().con
    fraza = "zasiedzenie służebności przesyłu"
    bez = api_lex.liczba_trafien(con, fraza, None)
    assert bez["liczba_wszystkich"] > 0
    assert bez["liczba_wszystkich_dokladna"] is True
    assert "pełnotekstowa" in bez["liczba_wszystkich_podstawa"]
    tk = api_lex.liczba_trafien(con, fraza, api_lex.Filtry({"sad_typ": "TK"}))
    assert 0 < tk["liczba_wszystkich"] < bez["liczba_wszystkich"]
    krotka = api_lex.liczba_trafien(con, "aa", None)
    assert krotka["liczba_wszystkich"] is None
    assert "3 znaków" in krotka["liczba_wszystkich_podstawa"]


def test_licznik_nie_liczy_zlaczenia_dla_frazy_pospolitej():
    con = api_lex.nawigator().con
    wynik = api_lex.liczba_trafien(con, "wypowiedzenie umowy o pracę",
                                   api_lex.Filtry({"sad_typ": "SN"}))
    assert wynik["liczba_wszystkich"] is None
    assert wynik["liczba_wszystkich_bez_filtrow"] > 0
    assert "nie liczono" in wynik["liczba_wszystkich_podstawa"]


# ── W-25: bufor wyników ───────────────────────────────────────────────────
def test_bufor_oddaje_te_sama_odpowiedz():
    sciezka, dane = "/szukaj", {"zapytanie": "służebność przesyłu",
                                "zakres": "orzecznictwo", "liczba": 3}
    api_lex._wynik_do_bufora(sciezka, dane, {"tekstowo": [], "probny": True})
    z_bufora = api_lex._wynik_z_bufora(sciezka, dane)
    assert z_bufora["probny"] is True
    assert z_bufora["z_bufora"] is True
    assert z_bufora["bufor_wiek_s"] >= 0
    assert api_lex._wynik_z_bufora(sciezka, dict(dane, liczba=4)) is None


if __name__ == "__main__":
    bledy = 0
    for nazwa, fun in sorted(globals().items()):
        if nazwa.startswith("test_") and callable(fun):
            try:
                fun()
                print(f"  OK   {nazwa}")
            except Exception as blad:                        # noqa: BLE001
                bledy += 1
                print(f"  BŁĄD {nazwa}: {type(blad).__name__}: {blad}")
    print("niepowodzeń:", bledy)
    sys.exit(1 if bledy else 0)
