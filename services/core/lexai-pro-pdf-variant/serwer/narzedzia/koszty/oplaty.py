#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Kalkulatory opłat sądowych, wartości przedmiotu sporu/zaskarżenia,
opłaty egzekucyjnej oraz ocena wniosku o zwolnienie od kosztów.

Wszystkie stawki, widełki i progi pochodzą z ``konfiguracja.py`` (z datą stanu
prawnego i statusem); w tym module nie ma zaszytych kwot. Funkcje zwracają
czyste dane; walidacja wejścia zgłasza ``BladDomenowy`` z kodem maszynowym.
"""
from __future__ import annotations

from typing import Optional

from . import konfiguracja as kfg
from .odpowiedz import BladDomenowy


def _zaokr(x: float) -> float:
    return round(float(x), 2)


# ── Wartość przedmiotu sporu / zaskarżenia ──────────────────────────────────

def ustal_wartosc_przedmiotu(
    skladniki: list[dict],
    rodzaj: str = "spor",
    odsetki_wliczane: bool = False,
) -> dict:
    """Ustala wartość przedmiotu sporu albo zaskarżenia z sumy składników.

    Reguła ogólna (art. 19–26 KPC): do wartości przedmiotu sporu wlicza się
    dochodzone roszczenia; odsetek, pożytków i kosztów żądanych obok roszczenia
    głównego NIE wlicza się (art. 20 KPC), chyba że stanowią samodzielne
    roszczenie — wówczas prowadzący sprawę oznacza ``odsetki_wliczane=True``.

    Args:
        skladniki: lista pozycji ``{opis, kwota}`` (kwoty w PLN, dodatnie).
        rodzaj: 'spor' albo 'zaskarzenie' (wpływa na etykietę i podstawę).
        odsetki_wliczane: czy pozycje oznaczone jako odsetki wliczać do wartości.

    Returns:
        dict: {wartosc_pln, rodzaj, skladniki_wliczone, skladniki_niewliczone,
               podstawa_prawna}
    """
    if rodzaj not in ("spor", "zaskarzenie"):
        raise BladDomenowy(
            "rodzaj_wartosci_nieznany",
            "Rodzaj wartości musi być 'spor' albo 'zaskarzenie'.",
            {"otrzymano": rodzaj},
        )
    wliczone: list[dict] = []
    niewliczone: list[dict] = []
    suma = 0.0
    for i, poz in enumerate(skladniki or []):
        kwota = poz.get("kwota")
        if kwota is None:
            raise BladDomenowy(
                "skladnik_bez_kwoty",
                f"Składnik nr {i + 1} nie ma kwoty.",
                {"skladnik": poz},
            )
        try:
            kwota = float(kwota)
        except (TypeError, ValueError):
            raise BladDomenowy(
                "skladnik_kwota_nieliczbowa",
                f"Kwota składnika nr {i + 1} nie jest liczbą.",
                {"skladnik": poz},
            )
        if kwota < 0:
            raise BladDomenowy(
                "skladnik_kwota_ujemna",
                f"Kwota składnika nr {i + 1} jest ujemna.",
                {"skladnik": poz},
            )
        czy_odsetki = bool(poz.get("odsetki"))
        if czy_odsetki and not odsetki_wliczane:
            niewliczone.append({"opis": poz.get("opis", ""), "kwota": _zaokr(kwota),
                              "powod": "odsetki obok roszczenia głównego (art. 20 KPC)"})
            continue
        suma += kwota
        wliczone.append({"opis": poz.get("opis", ""), "kwota": _zaokr(kwota)})

    etykieta = ("wartość przedmiotu sporu" if rodzaj == "spor"
                else "wartość przedmiotu zaskarżenia")
    return {
        "wartosc_pln": _zaokr(suma),
        "rodzaj": rodzaj,
        "etykieta": etykieta,
        "skladniki_wliczone": wliczone,
        "skladniki_niewliczone": niewliczone,
        "podstawa_prawna": "art. 19–26 KPC (w tym art. 20 KPC co do odsetek)",
    }


# ── Opłata w sprawach cywilnych ─────────────────────────────────────────────

def oplata_cywilna(
    wartosc_pln: float,
    rodzaj_pisma: str = "pozew",
    oplata_stala_pisma_zaskarzonego: Optional[float] = None,
) -> dict:
    """Opłata stosunkowa w sprawach cywilnych.

    Reguła: dla wartości przedmiotu do 20 000 zł — opłata stała z tabeli
    (art. 13 ust. 1 u.k.s.c.); powyżej 20 000 zł — opłata stosunkowa 5%
    wartości, maks. pułap z konfiguracji (art. 13 ust. 2 u.k.s.c.). Apelacja
    i skarga kasacyjna — ta sama skala od wartości zaskarżenia (art. 18
    u.k.s.c.). Zażalenie — 1/5 opłaty od pisma zaskarżonego (art. 19 ust. 3
    u.k.s.c.). Sprzeciw od nakazu zapłaty wniesiony w terminie — bez opłaty
    (art. 19 ust. 4 u.k.s.c.).

    Args:
        wartosc_pln: wartość przedmiotu sporu albo zaskarżenia (PLN, ≥ 0).
        rodzaj_pisma: 'pozew' | 'apelacja' | 'skarga_kasacyjna' |
                      'zazalenie' | 'sprzeciw'.
        oplata_stala_pisma_zaskarzonego: gdy pismo zaskarżone miało opłatę STAŁĄ,
            zażalenie liczy się jako 1/5 tej opłaty (nie 1% wartości).
    """
    if wartosc_pln is not None and wartosc_pln < 0:
        raise BladDomenowy(
            "wartosc_ujemna",
            "Wartość przedmiotu sporu/zaskarżenia nie może być ujemna.",
            {"wartosc_pln": wartosc_pln},
        )

    if rodzaj_pisma == "sprzeciw":
        return {
            "oplata_pln": 0.0,
            "rodzaj_pisma": rodzaj_pisma,
            "podstawa_obliczenia": "zwolnienie ustawowe",
            "opis_obliczenia": "Sprzeciw od nakazu zapłaty wniesiony w terminie "
                               "nie podlega opłacie.",
            "podstawa_prawna": "art. 19 ust. 4 u.k.s.c.",
        }

    if rodzaj_pisma == "zazalenie":
        if oplata_stala_pisma_zaskarzonego is not None:
            oplata = max(kfg.OPLATA_STOSUNKOWA_MIN_PLN,
                         _zaokr(float(oplata_stala_pisma_zaskarzonego) / 5))
            return {
                "oplata_pln": oplata,
                "rodzaj_pisma": rodzaj_pisma,
                "podstawa_obliczenia": "1/5 opłaty stałej od pisma zaskarżonego",
                "opis_obliczenia": (
                    f"1/5 x {_zaokr(oplata_stala_pisma_zaskarzonego)} zł = {oplata} zł "
                    f"(nie mniej niż {kfg.OPLATA_STOSUNKOWA_MIN_PLN} zł)"),
                "podstawa_prawna": "art. 19 ust. 3 u.k.s.c.",
            }
        oplata = max(
            kfg.OPLATA_STOSUNKOWA_MIN_PLN,
            min(kfg.OPLATA_ZAZALENIE_MAX_PLN,
                _zaokr(wartosc_pln * kfg.OPLATA_ZAZALENIE_ULAMEK)))
        return {
            "oplata_pln": oplata,
            "rodzaj_pisma": rodzaj_pisma,
            "podstawa_obliczenia": "1/5 wpisu stosunkowego od pisma zaskarżonego",
            "opis_obliczenia": (
                f"{kfg.OPLATA_ZAZALENIE_ULAMEK * 100:.0f}% x {_zaokr(wartosc_pln)} zł; "
                f"widełki {kfg.OPLATA_STOSUNKOWA_MIN_PLN}–{kfg.OPLATA_ZAZALENIE_MAX_PLN} zł. "
                f"Jeśli pismo zaskarżone miało opłatę STAŁĄ — podaj "
                f"oplata_stala_pisma_zaskarzonego."),
            "podstawa_prawna": "art. 19 ust. 3 u.k.s.c.",
        }

    if rodzaj_pisma not in ("pozew", "apelacja", "skarga_kasacyjna", "kasacja"):
        raise BladDomenowy(
            "rodzaj_pisma_nieobslugiwany",
            f"Rodzaj pisma '{rodzaj_pisma}' nie jest obsługiwany przez kalkulator "
            f"opłaty cywilnej.",
            {"dozwolone": ["pozew", "apelacja", "skarga_kasacyjna",
                           "zazalenie", "sprzeciw"]},
        )

    if wartosc_pln is None:
        raise BladDomenowy(
            "brak_wartosci",
            f"Rodzaj pisma '{rodzaj_pisma}' wymaga wartości przedmiotu sporu/"
            f"zaskarżenia do obliczenia opłaty stosunkowej.",
            None,
        )

    # Opłata stała z tabeli dla wartości przedmiotu do 20 000 zł (art. 13 ust. 1
    # u.k.s.c.). Wybór progu: pierwszy przedział, którego górna granica ≥ WPS
    # („do X" = WPS ≤ X; „ponad X do Y" = X < WPS ≤ Y).
    for numer_pkt, (gorny_prog, oplata_stala) in enumerate(
            kfg.OPLATA_STOSUNKOWA_TABELA_STALA, start=1):
        if wartosc_pln <= gorny_prog:
            oplata = _zaokr(oplata_stala)
            return {
                "oplata_pln": oplata,
                "rodzaj_pisma": rodzaj_pisma,
                "podstawa_obliczenia": "opłata stała z tabeli (art. 13 ust. 1 u.k.s.c.)",
                "opis_obliczenia": (
                    f"opłata stała art. 13 ust. 1 pkt {numer_pkt} u.k.s.c. dla WPS "
                    f"{_zaokr(wartosc_pln)} zł (przedział do {_zaokr(gorny_prog)} zł) "
                    f"= {oplata} zł"),
                "podstawa_prawna": "art. 13 ust. 1 u.k.s.c. (pozew) / art. 18 u.k.s.c. "
                                   "(apelacja, kasacja)",
            }

    # Powyżej 20 000 zł — opłata stosunkowa 5% wartości z pułapem (art. 13 ust. 2 u.k.s.c.).
    brutto = _zaokr(wartosc_pln * kfg.OPLATA_STOSUNKOWA_ULAMEK)
    oplata = max(kfg.OPLATA_STOSUNKOWA_MIN_PLN,
                 min(kfg.OPLATA_STOSUNKOWA_MAX_PLN, brutto))
    opis = f"{kfg.OPLATA_STOSUNKOWA_ULAMEK * 100:.0f}% x {_zaokr(wartosc_pln)} zł = {brutto} zł"
    if brutto < kfg.OPLATA_STOSUNKOWA_MIN_PLN:
        opis += f" -> podniesiono do minimum {kfg.OPLATA_STOSUNKOWA_MIN_PLN} zł"
    if brutto > kfg.OPLATA_STOSUNKOWA_MAX_PLN:
        opis += f" -> ograniczono do maksimum {kfg.OPLATA_STOSUNKOWA_MAX_PLN} zł"
    return {
        "oplata_pln": oplata,
        "rodzaj_pisma": rodzaj_pisma,
        "podstawa_obliczenia": "opłata stosunkowa 5% od wartości przedmiotu sporu/zaskarżenia",
        "opis_obliczenia": opis,
        "podstawa_prawna": "art. 13 ust. 2 u.k.s.c. (pozew) / art. 18 u.k.s.c. (apelacja, kasacja)",
    }


# ── Grzywna karna — stawki dzienne ──────────────────────────────────────────

def grzywna_karna(liczba_stawek: int, kwota_stawki_pln: float) -> dict:
    """Grzywna w systemie stawek dziennych (art. 33 § 1–3 KK).

    Args:
        liczba_stawek: liczba stawek dziennych (w widełkach z konfiguracji).
        kwota_stawki_pln: wysokość jednej stawki dziennej (w widełkach).
    """
    if not (kfg.KARNE_LICZBA_STAWEK_MIN <= liczba_stawek <= kfg.KARNE_LICZBA_STAWEK_MAX):
        raise BladDomenowy(
            "liczba_stawek_poza_zakresem",
            f"Liczba stawek {liczba_stawek} poza zakresem ustawowym "
            f"{kfg.KARNE_LICZBA_STAWEK_MIN}–{kfg.KARNE_LICZBA_STAWEK_MAX}.",
            {"zakres": [kfg.KARNE_LICZBA_STAWEK_MIN, kfg.KARNE_LICZBA_STAWEK_MAX]},
        )
    if not (kfg.KARNE_STAWKA_MIN_PLN <= kwota_stawki_pln <= kfg.KARNE_STAWKA_MAX_PLN):
        raise BladDomenowy(
            "kwota_stawki_poza_zakresem",
            f"Kwota stawki {kwota_stawki_pln} zł poza zakresem ustawowym "
            f"{kfg.KARNE_STAWKA_MIN_PLN}–{kfg.KARNE_STAWKA_MAX_PLN} zł.",
            {"zakres": [kfg.KARNE_STAWKA_MIN_PLN, kfg.KARNE_STAWKA_MAX_PLN]},
        )
    grzywna = _zaokr(liczba_stawek * kwota_stawki_pln)
    return {
        "grzywna_pln": grzywna,
        "liczba_stawek": liczba_stawek,
        "kwota_stawki_pln": _zaokr(kwota_stawki_pln),
        "opis_obliczenia": f"{liczba_stawek} stawek x {_zaokr(kwota_stawki_pln)} zł "
                           f"= {grzywna} zł",
        "podstawa_prawna": "art. 33 § 1–3 KK",
    }


# ── Wpis stały w postępowaniu sądowoadministracyjnym ────────────────────────

def wpis_sadowoadministracyjny(rodzaj: str = "skarga_do_wsa_na_decyzje") -> dict:
    """Wpis stały w postępowaniu przed sądami administracyjnymi (PPSA)."""
    tabela = kfg.WPISY_STALE_SADOWOADMINISTRACYJNE
    if rodzaj not in tabela:
        raise BladDomenowy(
            "rodzaj_wpisu_nieznany",
            f"Nieznany rodzaj pisma '{rodzaj}'.",
            {"dostepne": sorted(tabela.keys())},
        )
    return {
        "oplata_pln": _zaokr(tabela[rodzaj]),
        "rodzaj_pisma": rodzaj,
        "podstawa_obliczenia": "wpis stały (niezależny od wartości przedmiotu sporu)",
        "podstawa_prawna": "rozporządzenie w sprawie wysokości wpisów w PPSA",
    }


# ── Opłata egzekucyjna (komornicza) ─────────────────────────────────────────

def oplata_egzekucyjna(
    kwota_egzekwowana_pln: float,
    stawka_ulamkowa: Optional[float] = None,
) -> dict:
    """Opłata egzekucyjna stosunkowa od egzekucji świadczeń pieniężnych.

    Domyślnie stawka podstawowa z konfiguracji (art. 27 ust. 1 u.k.k.):
    ułamek wartości, w widełkach min–max. Stawki obniżone (np. przy dobrowolnej
    zapłacie po wszczęciu egzekucji — art. 27a/29/30 u.k.k.) podaje się jawnie
    jako ``stawka_ulamkowa``; ich przesłanki ustala prowadzący sprawę.
    """
    if kwota_egzekwowana_pln < 0:
        raise BladDomenowy(
            "kwota_egzekwowana_ujemna",
            "Kwota egzekwowana nie może być ujemna.",
            {"kwota_egzekwowana_pln": kwota_egzekwowana_pln},
        )
    ulamek = (kfg.OPLATA_EGZEKUCYJNA_ULAMEK if stawka_ulamkowa is None
              else float(stawka_ulamkowa))
    if ulamek < 0:
        raise BladDomenowy(
            "stawka_ulamkowa_ujemna",
            "Stawka ułamkowa nie może być ujemna.",
            {"stawka_ulamkowa": ulamek},
        )
    oplata = max(kfg.OPLATA_EGZEKUCYJNA_MIN_PLN,
                 min(kfg.OPLATA_EGZEKUCYJNA_MAX_PLN, kwota_egzekwowana_pln * ulamek))
    return {
        "oplata_pln": _zaokr(oplata),
        "kwota_egzekwowana_pln": _zaokr(kwota_egzekwowana_pln),
        "stawka_ulamkowa": ulamek,
        "opis_obliczenia": (
            f"{ulamek * 100:.0f}% x {_zaokr(kwota_egzekwowana_pln)} zł; widełki "
            f"{kfg.OPLATA_EGZEKUCYJNA_MIN_PLN}–{kfg.OPLATA_EGZEKUCYJNA_MAX_PLN} zł"),
        "kto_ponosi": "Opłatę co do zasady ponosi dłużnik (art. 770 KPC); komornik "
                      "ściąga ją wraz z należnością. Na pokrycie wydatków może żądać "
                      "od wierzyciela zaliczki (art. 41 u.k.k.).",
        "podstawa_prawna": "art. 27 ust. 1 u.k.k.",
    }


# ── Ocena wniosku o zwolnienie od kosztów sądowych ──────────────────────────

def ocena_zwolnienia_od_kosztow(
    dochod_miesieczny_pln: float,
    osoby_w_gospodarstwie: int,
    koszty_sprawy_pln: float,
) -> dict:
    """Ocena zasadności wniosku o zwolnienie od kosztów sądowych.

    Dwie przesłanki oceniane mechanicznie (art. 102 u.k.s.c. / art. 246 PPSA):
      1. dochód na osobę poniżej progu minimum socjalnego z konfiguracji,
      2. koszty sprawy przekraczają ustalony procent dochodu miesięcznego.
    Wynik jest oceną wspomagającą, nie rozstrzygnięciem sądu.
    """
    if osoby_w_gospodarstwie < 1:
        osoby_w_gospodarstwie = 1
    if koszty_sprawy_pln < 0:
        raise BladDomenowy(
            "koszty_sprawy_ujemne",
            "Koszty sprawy nie mogą być ujemne.",
            {"koszty_sprawy_pln": koszty_sprawy_pln},
        )
    dochod_na_osobe = dochod_miesieczny_pln / osoby_w_gospodarstwie
    brak_dochodu = dochod_miesieczny_pln <= 0
    procent_dochodu = (None if brak_dochodu
                       else _zaokr(koszty_sprawy_pln / dochod_miesieczny_pln * 100))

    przeslanki: list[str] = []
    if dochod_na_osobe < kfg.MINIMUM_SOCJALNE_PLN_OSOBA:
        przeslanki.append(
            f"dochód na osobę {dochod_na_osobe:.0f} zł/m-c poniżej progu "
            f"{kfg.MINIMUM_SOCJALNE_PLN_OSOBA:.0f} zł")
    if brak_dochodu:
        przeslanki.append("brak dochodu miesięcznego — koszty sprawy nie do pokrycia")
    elif procent_dochodu is not None and procent_dochodu > kfg.ZWOLNIENIE_PROG_PROCENT_DOCHODU:
        przeslanki.append(
            f"koszty sprawy stanowią {procent_dochodu:.1f}% dochodu miesięcznego "
            f"(próg {kfg.ZWOLNIENIE_PROG_PROCENT_DOCHODU:.0f}%)")

    if len(przeslanki) >= 2:
        rekomendacja, ocena_szans = "złożyć wniosek", "wysoka"
    elif len(przeslanki) == 1:
        rekomendacja, ocena_szans = "rozważyć wniosek", "średnia"
    else:
        rekomendacja, ocena_szans = "brak podstaw do wniosku", "niska"

    return {
        "rekomendacja": rekomendacja,
        "ocena_szans": ocena_szans,
        "liczba_spelnionych_przeslanek": len(przeslanki),
        "przeslanki_spelnione": przeslanki,
        "dochod_na_osobe_pln": _zaokr(dochod_na_osobe),
        "procent_dochodu": procent_dochodu,
        "uzasadnienie": (
            f"Ocena szans: {ocena_szans}. Spełnione przesłanki: "
            f"{'; '.join(przeslanki) if przeslanki else 'brak'}."),
        "podstawa_prawna": "art. 102 u.k.s.c. (cywilne) / art. 246 PPSA (administracyjne)",
    }
