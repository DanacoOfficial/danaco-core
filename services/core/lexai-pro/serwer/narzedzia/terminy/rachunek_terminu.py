#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rachunek terminu procesowego i materialnego.

Realizuje kanoniczny rachunek terminu: data zdarzenia otwierającego bieg wraz
ze sposobem doręczenia, podstawa terminu, sposób liczenia oraz reguła końca
terminu przypadającego na dzień ustawowo wolny od pracy albo na sobotę ->
data upływu i liczba dni pozostałych. Wynik jest ustaleniem narzędzia.

Port z generacji 29.06 (danaco_audit/terminy.py). Nazewnictwo oczyszczone:
``profil`` -> ``rodzaj_pisma``; ``rezim`` -> ``rodzaj_postepowania``; usunięto
odniesienia do kontroli numerowanych i repozytorium akt. Reguła końca terminu
obejmuje dzień ustawowo wolny od pracy oraz sobotę (art. 115 KC; art. 165 § 1 KPC).
"""
from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta
from typing import Optional, Union

from . import konfiguracja as kfg
from .dane_terminow import SPOSOBY_DORECZENIA, TERMINY_USTAWOWE
from .odpowiedz import BladDomenowy

Data = Union[str, date, datetime]


def parsuj_date(d: Data) -> date:
    """Akceptuje ISO (RRRR-MM-DD), DD.MM.RRRR, date, datetime -> date."""
    if isinstance(d, datetime):
        return d.date()
    if isinstance(d, date):
        return d
    if isinstance(d, str):
        s = d.strip()
        for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(s, fmt).date()
            except ValueError:
                continue
        raise BladDomenowy(
            "data_nieznany_format",
            f"Nieznany format daty: '{d}'. Oczekiwane: RRRR-MM-DD albo DD.MM.RRRR.",
            {"otrzymano": d})
    raise BladDomenowy(
        "data_nieprawidlowy_typ", f"Nieprawidłowy typ daty: {type(d).__name__}.", None)


def dni_wolne_od_pracy(rok: int) -> set[date]:
    """Dni ustawowo wolne od pracy w danym roku (stałe + ruchome).

    Święta ruchome (Wielkanoc i pochodne) liczone algorytmem gregoriańskim
    Meeusa/Jonesa/Butchera — poprawnym dla całego kalendarza gregoriańskiego.
    """
    swieta = {
        date(rok, 1, 1), date(rok, 1, 6), date(rok, 5, 1), date(rok, 5, 3),
        date(rok, 8, 15), date(rok, 11, 1), date(rok, 11, 11),
        date(rok, 12, 25), date(rok, 12, 26),
    }
    a = rok % 19
    b = rok // 100
    c = rok % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    L = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * L) // 451
    miesiac = (h + L - 7 * m + 114) // 31
    dzien = ((h + L - 7 * m + 114) % 31) + 1
    wielkanoc = date(rok, miesiac, dzien)
    swieta.add(wielkanoc)
    swieta.add(wielkanoc + timedelta(days=1))    # Poniedziałek Wielkanocny
    swieta.add(wielkanoc + timedelta(days=49))   # Zielone Świątki
    swieta.add(wielkanoc + timedelta(days=60))   # Boże Ciało
    return swieta


def przesun_na_dzien_roboczy(d: date) -> tuple[date, bool]:
    """Regula konca terminu: gdy dzień wypada w sobotę, niedzielę albo dzień
    ustawowo wolny od pracy, koniec terminu przesuwa się na najbliższy dzień
    roboczy (art. 115 KC; art. 165 § 1 KPC).

    Returns:
        (data po przesunięciu, czy_przesunieto)
    """
    swieta = dni_wolne_od_pracy(d.year) | dni_wolne_od_pracy(d.year + 1)
    przesunieto = False
    while d.weekday() in (5, 6) or d in swieta:
        d += timedelta(days=1)
        przesunieto = True
    return d, przesunieto


def _dodaj_miesiace(d: date, lata: int = 0, miesiace: int = 0) -> date:
    """Dodaje lata/miesiące z poprawną obsługą końca miesiąca."""
    total = (d.year * 12 + (d.month - 1)) + lata * 12 + miesiace
    y, m = divmod(total, 12)
    m += 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return date(y, m, day)


# Inne zapisy rodzaju postępowania (przymiotnik w innym rodzaju, skrót kodeksu) -> klucz tabeli TERMINY_USTAWOWE.
_POSTEPOWANIA_ALIASY = {
    "karne": "karny", "karna": "karny", "kpk": "karny", "k.p.k.": "karny",
    "cywilne": "cywilny", "cywilna": "cywilny", "kpc": "cywilny", "k.p.c.": "cywilny",
    "administracyjne": "administracyjny", "administracyjna": "administracyjny", "kpa": "administracyjny",
    "k.p.a.": "administracyjny", "sadowoadministracyjny": "administracyjny", "sądowoadministracyjny": "administracyjny",
    "sadowoadministracyjne": "administracyjny", "sądowoadministracyjne": "administracyjny", "ppsa": "administracyjny",
    "p.p.s.a.": "administracyjny",
    "podatkowe": "podatkowy", "podatkowa": "podatkowy", "op": "podatkowy",
    "pracownicze": "pracowniczy", "pracownicza": "pracowniczy", "z zakresu prawa pracy": "pracowniczy",
    "ubezpieczeniowe": "ubezpieczeniowy", "ubezpieczeniowa": "ubezpieczeniowy",
}


def normalizuj_postepowanie(rodzaj_postepowania: str) -> str:
    """Rodzaj postępowania w postaci klucza tabeli: małe litery, bez spacji brzegowych, alias -> nazwa kanoniczna."""
    r = (rodzaj_postepowania or "").lower().strip()
    return _POSTEPOWANIA_ALIASY.get(r, r)


def specyfikacja_terminu(rodzaj_pisma: str, rodzaj_postepowania: str) -> Optional[dict]:
    """Zwraca specyfikację terminu dla pary (rodzaj pisma, rodzaj postępowania)."""
    klucz = ((rodzaj_pisma or "").lower().strip(),
             normalizuj_postepowanie(rodzaj_postepowania))
    return TERMINY_USTAWOWE.get(klucz)


def oblicz_dni_do_terminu(
    data_zdarzenia: Data,
    termin_dni: int,
    dzien_odniesienia: Optional[Data] = None,
    regula_konca: bool = True,
) -> int:
    """Liczba dni pozostałych do upływu terminu liczonego od zdarzenia.

    Bieg terminu rozpoczyna się dnia następnego po zdarzeniu (art. 165 § 1 KPC;
    art. 123 § 1 KPK). Gdy ``regula_konca`` — data upływu przesuwana jest na
    najbliższy dzień roboczy, zanim policzy się pozostałe dni.

    Returns:
        Liczba dni pozostałych (dodatnia w terminie, ≤ 0 po upływie).
    """
    if termin_dni <= 0:
        raise BladDomenowy(
            "termin_niedodatni", f"Termin musi być dodatni, otrzymano {termin_dni}.",
            {"termin_dni": termin_dni})
    d0 = parsuj_date(data_zdarzenia)
    d_ref = parsuj_date(dzien_odniesienia) if dzien_odniesienia else date.today()
    data_uplywu = d0 + timedelta(days=termin_dni)
    if regula_konca:
        data_uplywu, _ = przesun_na_dzien_roboczy(data_uplywu)
    return (data_uplywu - d_ref).days


def rachunek_terminu(
    rodzaj_pisma: str,
    rodzaj_postepowania: str,
    data_zdarzenia: Optional[Data] = None,
    data_wniesienia: Optional[Data] = None,
    dzien_odniesienia: Optional[Data] = None,
) -> dict:
    """Rachunek terminu wniesienia pisma/podjęcia czynności.

    Args:
        rodzaj_pisma: apelacja, zazalenie, skarga_do_wsa, sprzeciw, ...
        rodzaj_postepowania: cywilny, karny, administracyjny, podatkowy, ...
        data_zdarzenia: data zdarzenia otwierającego bieg (ogłoszenie/doręczenie).
        data_wniesienia: planowana albo faktyczna data wniesienia.
        dzien_odniesienia: dzień, na który liczy się pozostałe dni (domyślnie dziś).

    Returns:
        dict z rachunkiem: podstawa, sposób liczenia, data upływu (formalna i po
        regule końca), liczba dni pozostałych, ocena zachowania terminu.
    """
    rodzaj_postepowania = normalizuj_postepowanie(rodzaj_postepowania)
    spec = specyfikacja_terminu(rodzaj_pisma, rodzaj_postepowania)
    if spec is None:
        return {
            "znany": False, "zachowany": None,
            "rodzaj_pisma": rodzaj_pisma, "rodzaj_postepowania": rodzaj_postepowania,
            "uwaga": f"Termin nieustalony dla pisma '{rodzaj_pisma}' w postępowaniu "
                     f"'{rodzaj_postepowania}'. Wymagane samodzielne ustalenie terminu.",
        }

    wynik: dict = {
        "znany": True,
        "rodzaj_pisma": rodzaj_pisma,
        "rodzaj_postepowania": rodzaj_postepowania,
        "termin_dni": spec.get("dni"),
        "termin_miesiace": spec.get("miesiace"),
        "podstawa_prawna": spec["podstawa"],
        "poczatek_biegu": spec["od_kiedy"],
        "uwagi": spec.get("uwagi", ""),
    }

    if data_zdarzenia is None:
        wynik["uwaga"] = (f"Termin liczony od: {spec['od_kiedy']}. Brak daty "
                          f"zdarzenia — rachunek niemożliwy.")
        return wynik

    d0 = parsuj_date(data_zdarzenia)
    wynik["data_zdarzenia"] = d0.isoformat()
    miesiace = spec.get("miesiace")

    if spec.get("dni") is None and not miesiace:
        wynik["zachowany"] = None
        wynik["liczba_dni_pozostalych"] = None
        wynik["uwaga"] = (f"Termin nietypowy ({spec['od_kiedy']}) — bez stałej liczby "
                          f"dni; wymaga ustalenia. Podstawa: {spec['podstawa']}.")
        return wynik

    if miesiace:
        data_uplywu = _dodaj_miesiace(d0, miesiace=miesiace)
        wynik["sposob_liczenia"] = f"{miesiace} miesięcy kalendarzowo od zdarzenia"
    else:
        data_uplywu = d0 + timedelta(days=spec["dni"])
        wynik["sposob_liczenia"] = (f"{spec['dni']} dni od dnia następnego po "
                                    f"zdarzeniu (dzień zdarzenia nie wliczony)")
    wynik["data_uplywu_formalna"] = data_uplywu.isoformat()

    data_uplywu_rob, przesunieto = przesun_na_dzien_roboczy(data_uplywu)
    wynik["data_uplywu"] = data_uplywu_rob.isoformat()
    if przesunieto:
        wynik["przesuniecie_konca_dni"] = (data_uplywu_rob - data_uplywu).days
        wynik["regula_konca"] = (
            f"Koniec terminu przypadał na {data_uplywu.isoformat()} (dzień wolny od "
            f"pracy albo sobota); przesunięty na najbliższy dzień roboczy "
            f"{data_uplywu_rob.isoformat()} (art. 115 KC; art. 165 § 1 KPC).")

    if data_wniesienia is not None:
        d_wnies = parsuj_date(data_wniesienia)
        wynik["data_wniesienia"] = d_wnies.isoformat()
        zachowany = d_wnies <= data_uplywu_rob
        wynik["zachowany"] = zachowany
        if not zachowany:
            spoznienie = (d_wnies - data_uplywu_rob).days
            wynik["spoznienie_dni"] = spoznienie
            wynik["uwaga_uchybienie"] = (
                f"Termin uchybiony o {spoznienie} dni. Termin upływał "
                f"{data_uplywu_rob.isoformat()}, pismo wniesione {d_wnies.isoformat()}. "
                f"Rozważ wniosek o przywrócenie terminu (art. 168 KPC / art. 126 KPK).")
    else:
        d_ref = parsuj_date(dzien_odniesienia) if dzien_odniesienia else date.today()
        wynik["dzien_odniesienia"] = d_ref.isoformat()
        pozostalo = (data_uplywu_rob - d_ref).days
        wynik["liczba_dni_pozostalych"] = pozostalo
        wynik["zachowany"] = pozostalo >= 0
        if pozostalo < 0:
            wynik["spoznienie_dni"] = abs(pozostalo)
            wynik["uwaga_uchybienie"] = (
                f"Termin upłynął {abs(pozostalo)} dni temu "
                f"(upływ {data_uplywu_rob.isoformat()}).")
        elif pozostalo <= kfg.PROG_OSTRZEZENIA_DNI:
            wynik["uwaga_bliski_uplyw"] = (
                f"Pozostało {pozostalo} dni do upływu terminu.")

    return wynik


# Nazwane stany rachunku (bez numerków-jako-uchwytów).
STAN_PEWNY = "pewny"
STAN_WYMAGA_WERYFIKACJI = "wymaga_weryfikacji"
STAN_RYZYKOWNY = "ryzykowny"
STAN_UCHYBIONY = "uchybiony"


def rachunek_terminu_rozszerzony(
    rodzaj_pisma: str,
    rodzaj_postepowania: str,
    data_zdarzenia: Optional[Data] = None,
    data_wniesienia: Optional[Data] = None,
    sposob_doreczenia: str = "nieustalony",
    dzien_odniesienia: Optional[Data] = None,
    margines_dni: int = 2,
) -> dict:
    """Rachunek terminu wzbogacony o analizę sposobu doręczenia i pierwszy/ostatni
    dzień terminu (dies a quo / dies ad quem), stan oraz zalecenia.

    Dodaje względem ``rachunek_terminu``: nazwany stan rachunku, procent pewności
    daty zdarzenia zależny od sposobu doręczenia, pierwszy i ostatni dzień
    terminu oraz listy uwag i zaleceń.
    """
    rodzaj_postepowania = normalizuj_postepowanie(rodzaj_postepowania)
    podstawa = rachunek_terminu(rodzaj_pisma, rodzaj_postepowania,
                                data_zdarzenia, data_wniesienia, dzien_odniesienia)

    info_dor = SPOSOBY_DORECZENIA.get(
        (sposob_doreczenia or "").lower().strip(), SPOSOBY_DORECZENIA["nieustalony"])
    pewnosc = info_dor["pewnosc_procent"]
    margines_pewnosci = info_dor["margines_dni"]

    uwagi: list[str] = []
    zalecenia: list[str] = []

    if not podstawa.get("znany"):
        stan = STAN_WYMAGA_WERYFIKACJI
        pewnosc = 0
        uwagi.append("Termin nieustalony w bazie — wymaga weryfikacji ręcznej.")
        zalecenia.append("Ustal podstawę terminu w aktualnym KPC/KPK/KPA/PPSA.")
    elif podstawa.get("zachowany") is False:
        stan = STAN_UCHYBIONY
        pewnosc = 95
        uwagi.append(f"Termin uchybiony o {podstawa.get('spoznienie_dni', '?')} dni.")
        zalecenia.append(
            "Rozważ wniosek o przywrócenie terminu (art. 168 § 1 KPC / art. 126 § 1 "
            "KPK) — 7 dni od ustania przeszkody; wymagane uprawdopodobnienie przyczyny.")
    elif data_zdarzenia is None:
        stan = STAN_WYMAGA_WERYFIKACJI
        pewnosc = 50
        uwagi.append("Brak daty zdarzenia — rachunek niemożliwy.")
        zalecenia.append(
            f"Ustal datę: {podstawa.get('poczatek_biegu', 'zdarzenia otwierającego bieg')}.")
    else:
        pozostalo = podstawa.get("liczba_dni_pozostalych")
        if pozostalo is None:
            stan = STAN_WYMAGA_WERYFIKACJI
        else:
            pozostalo_skorygowane = pozostalo - margines_pewnosci
            if pozostalo_skorygowane <= margines_dni:
                stan = STAN_RYZYKOWNY
                uwagi.append(
                    f"Termin upływa za {pozostalo} dni — wąski margines "
                    f"(zalecane min. {margines_dni + margines_pewnosci} dni).")
                zalecenia.append(
                    "Wnieś pismo niezwłocznie, najpóźniej dzień przed upływem; "
                    "preferowana droga elektroniczna (potwierdzenie natychmiastowe).")
            elif (sposob_doreczenia or "").lower().strip() == "nieustalony":
                stan = STAN_WYMAGA_WERYFIKACJI
                uwagi.append("Sposób doręczenia nieustalony — pewność daty zdarzenia "
                             "obniżona.")
                zalecenia.append("Ustal sposób doręczenia — wpływa na pewność daty.")
            else:
                stan = STAN_PEWNY

    dies_a_quo = None
    dies_ad_quem = None
    if data_zdarzenia is not None:
        d0 = parsuj_date(data_zdarzenia)
        dies_a_quo = (d0 + timedelta(days=1)).isoformat()
        dies_ad_quem = podstawa.get("data_uplywu")

    if data_wniesienia:
        d_wnies = parsuj_date(data_wniesienia)
        if d_wnies.weekday() == 5:
            uwagi.append("Data wniesienia wypada w sobotę — rozważ drogę elektroniczną.")
        elif d_wnies.weekday() == 6:
            uwagi.append("Data wniesienia wypada w niedzielę — sąd nie pracuje; droga "
                         "elektroniczna albo dzień następny.")

    if rodzaj_pisma == "skarga_konstytucyjna":
        zalecenia.append("Skarga konstytucyjna wymaga adwokata/radcy prawnego oraz "
                         "uprzedniego wykorzystania środków krajowych.")
    elif rodzaj_pisma == "skarga_etpcz":
        zalecenia.append("Skarga do ETPC wymaga wyczerpania środków krajowych "
                         "(art. 35 ust. 1 EKPC).")
    elif rodzaj_pisma == "skarga_o_wznowienie" and rodzaj_postepowania == "cywilny":
        zalecenia.append("Sprawdź też 5-letni termin najdłuższy (art. 408 KPC).")

    podstawa.update({
        "stan": stan,
        "pewnosc_daty_procent": pewnosc,
        "dies_a_quo": dies_a_quo,
        "dies_ad_quem": dies_ad_quem,
        "sposob_doreczenia": (sposob_doreczenia or "").lower().strip(),
        "sposob_doreczenia_opis": info_dor["opis"],
        "uwagi_rachunku": uwagi,
        "zalecenia": zalecenia,
    })
    return podstawa


def rachunek_przedawnienia(
    data_poczatku: Data,
    lata: int = 0,
    miesiace: int = 0,
    dzien_odniesienia: Optional[Data] = None,
    opis: str = "",
    koniec_roku_kalendarzowego: Optional[bool] = None,
) -> dict:
    """Rachunek przedawnienia roszczenia (materialny).

    Uwzględnia regułę końca terminu na ostatni dzień roku kalendarzowego, gdy
    termin przedawnienia wynosi co najmniej 2 lata (art. 118 zd. 2 KC). Wynik
    jest stanowczym ustaleniem, czy przedawnienie nastąpiło na dzień odniesienia.
    """
    if lata == 0 and miesiace == 0:
        raise BladDomenowy(
            "termin_przedawnienia_zerowy",
            "Podaj długość terminu przedawnienia (lata i/lub miesiące).",
            {"lata": lata, "miesiace": miesiace})
    d0 = parsuj_date(data_poczatku)
    d_uplyw_rocznica = _dodaj_miesiace(d0, lata, miesiace)
    laczne_miesiace = lata * 12 + miesiace
    if koniec_roku_kalendarzowego is None:
        koniec_roku_kalendarzowego = laczne_miesiace >= 24
    if koniec_roku_kalendarzowego:
        d_uplyw = date(d_uplyw_rocznica.year, 12, 31)
    else:
        d_uplyw = d_uplyw_rocznica
    d_ref = parsuj_date(dzien_odniesienia) if dzien_odniesienia else date.today()
    dni = (d_uplyw - d_ref).days
    przedawnione = d_ref > d_uplyw
    etykieta = f" ({opis})" if opis else ""
    nota = ""
    if koniec_roku_kalendarzowego:
        nota = (f" Koniec terminu przesunięty na ostatni dzień roku kalendarzowego "
                f"(art. 118 zd. 2 KC; rocznica: {d_uplyw_rocznica.isoformat()}).")
    if przedawnione:
        ocena = (f"Przedawnienie nastąpiło{etykieta}: bieg od {d0.isoformat()}, upływ "
                 f"{d_uplyw.isoformat()}, przekroczono o {abs(dni)} dni (stan na "
                 f"{d_ref.isoformat()}).{nota} Zarzut przedawnienia zasadny.")
    else:
        ocena = (f"Przedawnienie nie nastąpiło{etykieta}: bieg od {d0.isoformat()}, "
                 f"upływ {d_uplyw.isoformat()}, pozostało {dni} dni (stan na "
                 f"{d_ref.isoformat()}).{nota} Zarzut przedawnienia bezzasadny.")
    return {
        "przedawnione": przedawnione,
        "data_poczatku": d0.isoformat(),
        "data_uplywu": d_uplyw.isoformat(),
        "data_uplywu_rocznica": d_uplyw_rocznica.isoformat(),
        "koniec_roku_kalendarzowego": koniec_roku_kalendarzowego,
        "liczba_dni": dni,
        "dzien_odniesienia": d_ref.isoformat(),
        "ocena": ocena,
        "podstawa_prawna": "art. 117–118 KC",
    }
