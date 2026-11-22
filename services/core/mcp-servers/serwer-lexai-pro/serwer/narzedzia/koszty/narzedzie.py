#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Narzędzia serwera domeny kosztów — opakowane w odpowiedź wyniku.

Obejmuje: opłaty sądowe (cywilne, karne, sądowoadministracyjne), opłatę
egzekucyjną, wartość przedmiotu sporu/zaskarżenia, odsetki (ze zmienną stawką),
ocenę zwolnienia od kosztów oraz właściwość rzeczową, miejscową i dopuszczalność
środka. Ostrzeżenie o weryfikacji aktualności niesione jest osobno.

Rejestracja transportowo neutralna — patrz ``zarejestruj``.
"""
from __future__ import annotations

from typing import Optional

from . import konfiguracja as kfg
from . import odsetki as mod_odsetki
from . import oplaty as mod_oplaty
from . import wlasciwosc as mod_wlasciwosc
from .odpowiedz import Wynik, narzedzie

WERSJA = "koszty/1.0"


def _z_metadanymi(dane: dict, podstawa: Optional[str] = None) -> Wynik:
    dane = dict(dane)
    dane["metadane_stanu_prawnego"] = kfg.metadane_stanu_prawnego()
    return Wynik(dane, [kfg.ostrzezenie_o_aktualnosci(
        podstawa or dane.get("podstawa_prawna"))])


# ── Opłaty ──────────────────────────────────────────────────────────────────

@narzedzie(WERSJA)
def koszty_oplata_cywilna(
    wartosc_pln: Optional[float] = None,
    rodzaj_pisma: str = "pozew",
    oplata_stala_pisma_zaskarzonego: Optional[float] = None,
) -> Wynik:
    """Opłata stosunkowa w sprawach cywilnych (pozew/apelacja/kasacja/zażalenie/sprzeciw)."""
    return _z_metadanymi(mod_oplaty.oplata_cywilna(
        wartosc_pln, rodzaj_pisma, oplata_stala_pisma_zaskarzonego))


@narzedzie(WERSJA)
def koszty_grzywna_karna(liczba_stawek: int, kwota_stawki_pln: float) -> Wynik:
    """Grzywna karna w systemie stawek dziennych (art. 33 § 1–3 KK)."""
    return _z_metadanymi(mod_oplaty.grzywna_karna(liczba_stawek, kwota_stawki_pln))


@narzedzie(WERSJA)
def koszty_wpis_sadowoadministracyjny(rodzaj: str = "skarga_do_wsa_na_decyzje") -> Wynik:
    """Wpis stały w postępowaniu sądowoadministracyjnym (PPSA)."""
    return _z_metadanymi(mod_oplaty.wpis_sadowoadministracyjny(rodzaj))


@narzedzie(WERSJA)
def koszty_oplata_egzekucyjna(
    kwota_egzekwowana_pln: float,
    stawka_ulamkowa: Optional[float] = None,
) -> Wynik:
    """Opłata egzekucyjna stosunkowa od egzekucji świadczeń pieniężnych (u.k.k.)."""
    return _z_metadanymi(mod_oplaty.oplata_egzekucyjna(
        kwota_egzekwowana_pln, stawka_ulamkowa))


@narzedzie(WERSJA)
def koszty_wartosc_przedmiotu(
    skladniki: list[dict],
    rodzaj: str = "spor",
    odsetki_wliczane: bool = False,
) -> Wynik:
    """Wartość przedmiotu sporu albo zaskarżenia z sumy składników (art. 19–26 KPC)."""
    return _z_metadanymi(mod_oplaty.ustal_wartosc_przedmiotu(
        skladniki, rodzaj, odsetki_wliczane))


@narzedzie(WERSJA)
def koszty_zwolnienie(
    dochod_miesieczny_pln: float,
    osoby_w_gospodarstwie: int,
    koszty_sprawy_pln: float,
) -> Wynik:
    """Ocena zasadności wniosku o zwolnienie od kosztów sądowych."""
    return _z_metadanymi(mod_oplaty.ocena_zwolnienia_od_kosztow(
        dochod_miesieczny_pln, osoby_w_gospodarstwie, koszty_sprawy_pln))


# ── Odsetki ─────────────────────────────────────────────────────────────────

@narzedzie(WERSJA)
def koszty_odsetki(
    kwota_pln: float,
    data_poczatkowa: str,
    data_koncowa: str,
    stawka_roczna: Optional[float] = None,
    podokresy: Optional[list[dict]] = None,
    rodzaj_stawki: Optional[str] = None,
    baza_dni_roku: Optional[int] = None,
) -> Wynik:
    """Odsetki od kwoty za okres, z sumowaniem podokresów przy zmiennej stawce."""
    dane = mod_odsetki.oblicz_odsetki(
        kwota_pln, data_poczatkowa, data_koncowa, stawka_roczna,
        podokresy, rodzaj_stawki, baza_dni_roku)
    dane["metadane_stanu_prawnego"] = kfg.metadane_stanu_prawnego()
    ostrzezenia = []
    # Ostrzeżenie o aktualności dotyczy wyłącznie stawek z konfiguracji.
    if rodzaj_stawki is not None:
        ostrzezenia.append(kfg.ostrzezenie_o_aktualnosci(
            f"harmonogram stawek '{rodzaj_stawki}'"))
    return Wynik(dane, ostrzezenia)


# ── Właściwość i dopuszczalność ─────────────────────────────────────────────

@narzedzie(WERSJA)
def koszty_wlasciwosc_rzeczowa(
    rodzaj_postepowania: str,
    rodzaj_pisma: str,
    wartosc_przedmiotu_pln: Optional[float] = None,
    kwalifikacja_czynu: Optional[str] = None,
    rodzaj_sprawy: Optional[str] = None,
) -> Wynik:
    """Właściwość rzeczowa sądu (szczebel) dla pary postępowanie/pismo."""
    dane = mod_wlasciwosc.wlasciwosc_rzeczowa(
        rodzaj_postepowania, rodzaj_pisma, wartosc_przedmiotu_pln,
        kwalifikacja_czynu, rodzaj_sprawy)
    dane["metadane_stanu_prawnego"] = kfg.metadane_stanu_prawnego()
    return Wynik(dane, [kfg.ostrzezenie_o_aktualnosci(dane.get("podstawa_prawna"))])


@narzedzie(WERSJA)
def koszty_wlasciwosc_miejscowa(
    rodzaj_postepowania: str,
    rodzaj_pisma: str,
    miejsce_zamieszkania_pozwanego: Optional[str] = None,
    miejsce_zdarzenia: Optional[str] = None,
    miejsce_wykonania_umowy: Optional[str] = None,
    miejsce_polozenia_nieruchomosci: Optional[str] = None,
    siedziba_organu: Optional[str] = None,
    wlasciwosc_wylaczna: Optional[bool] = None,
    umowa_prorogacyjna: Optional[str] = None,
) -> Wynik:
    """Właściwość miejscowa sądu (miejscowość) wraz z kryterium i alternatywami."""
    dane = mod_wlasciwosc.wlasciwosc_miejscowa(
        rodzaj_postepowania, rodzaj_pisma, miejsce_zamieszkania_pozwanego,
        miejsce_zdarzenia, miejsce_wykonania_umowy, miejsce_polozenia_nieruchomosci,
        siedziba_organu, wlasciwosc_wylaczna, umowa_prorogacyjna)
    dane["metadane_stanu_prawnego"] = kfg.metadane_stanu_prawnego()
    return Wynik(dane, [kfg.ostrzezenie_o_aktualnosci(dane.get("podstawa_prawna"))])


@narzedzie(WERSJA)
def koszty_dopuszczalnosc_srodka(
    rodzaj_pisma: str,
    rodzaj_postepowania: str,
) -> Wynik:
    """Dopuszczalność rodzaju pisma w danym rodzaju postępowania."""
    return Wynik(mod_wlasciwosc.dopuszczalnosc_srodka(rodzaj_pisma, rodzaj_postepowania))


REJESTR_NARZEDZI = {
    "koszty_oplata_cywilna": {
        "funkcja": koszty_oplata_cywilna,
        "opis": "Opłata stosunkowa w sprawach cywilnych (5% wartości; widełki)."},
    "koszty_grzywna_karna": {
        "funkcja": koszty_grzywna_karna,
        "opis": "Grzywna karna w systemie stawek dziennych (art. 33 KK)."},
    "koszty_wpis_sadowoadministracyjny": {
        "funkcja": koszty_wpis_sadowoadministracyjny,
        "opis": "Wpis stały w postępowaniu sądowoadministracyjnym (PPSA)."},
    "koszty_oplata_egzekucyjna": {
        "funkcja": koszty_oplata_egzekucyjna,
        "opis": "Opłata egzekucyjna stosunkowa od świadczeń pieniężnych (u.k.k.)."},
    "koszty_wartosc_przedmiotu": {
        "funkcja": koszty_wartosc_przedmiotu,
        "opis": "Wartość przedmiotu sporu albo zaskarżenia z sumy składników."},
    "koszty_zwolnienie": {
        "funkcja": koszty_zwolnienie,
        "opis": "Ocena zasadności wniosku o zwolnienie od kosztów sądowych."},
    "koszty_odsetki": {
        "funkcja": koszty_odsetki,
        "opis": "Odsetki od kwoty za okres, z sumowaniem podokresów o zmiennej stawce."},
    "koszty_wlasciwosc_rzeczowa": {
        "funkcja": koszty_wlasciwosc_rzeczowa,
        "opis": "Właściwość rzeczowa sądu (szczebel) dla postępowania i pisma."},
    "koszty_wlasciwosc_miejscowa": {
        "funkcja": koszty_wlasciwosc_miejscowa,
        "opis": "Właściwość miejscowa sądu (miejscowość) z kryterium i alternatywami."},
    "koszty_dopuszczalnosc_srodka": {
        "funkcja": koszty_dopuszczalnosc_srodka,
        "opis": "Dopuszczalność rodzaju pisma w danym rodzaju postępowania."},
}


def zarejestruj(serwer, kontekst=None) -> list[str]:
    """Wpina narzędzia domeny kosztów w serwer MCP (transportowo neutralnie).

    Gdy przekazano ``kontekst`` rdzenia, narzędzia trafiają też do katalogu
    kontraktów (kontrola zakazu żargonu). Tryb RO: kalkulatory nie modyfikują
    stanu sprawy."""
    zarejestrowane = []
    for nazwa, wpis in REJESTR_NARZEDZI.items():
        serwer.tool(name=nazwa, description=wpis["opis"],
                    structured_output=False)(wpis["funkcja"])
        if kontekst is not None:
            kontekst.rejestr_narzedzi.dodaj(
                nazwa=nazwa, wersja=WERSJA, tryb="RO", opis=wpis["opis"])
        zarejestrowane.append(nazwa)
    return zarejestrowane
