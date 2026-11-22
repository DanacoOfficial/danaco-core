#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Kalkulator odsetek: kwota x stawka x okres, z sumowaniem podokresów przy
zmiennej stawce rocznej.

Zasada rachunku (art. 481 KC — odsetki za opóźnienie; art. 359 KC — odsetki
kapitałowe): odsetki nalicza się za każdy dzień opóźnienia. Gdy w okresie
naliczania obowiązywały różne stawki, okres tnie się na podokresy według dat
wejścia w życie kolejnych stawek, a odsetki sumuje się z podokresów.

Dla każdego podokresu:
    odsetki = kwota x stawka_roczna x (liczba_dni / baza_dni_roku)

Liczba dni podokresu liczona jest jako liczba dni kalendarzowych w przedziale
domkniętym obustronnie [data_od, data_do] (oba dni włącznie).

Stawki NIE są zaszyte na sztywno: albo podaje się je wprost jako podokresy,
albo wskazuje nazwany harmonogram z konfiguracji (z datą stanu prawnego,
podlegający weryfikacji aktualności).
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional, Union

from . import konfiguracja as kfg
from .odpowiedz import BladDomenowy


def _parsuj_date(d: Union[str, date, datetime]) -> date:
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
            {"otrzymano": d},
        )
    raise BladDomenowy(
        "data_nieprawidlowy_typ",
        f"Nieprawidłowy typ daty: {type(d).__name__}.",
        None,
    )


def _dni_domkniete(data_od: date, data_do: date) -> int:
    """Liczba dni kalendarzowych w przedziale [data_od, data_do] (oba włącznie)."""
    return (data_do - data_od).days + 1


def _podokresy_z_harmonogramu(
    harmonogram: list[tuple[str, float]],
    data_poczatkowa: date,
    data_koncowa: date,
) -> list[dict]:
    """Tnie [data_poczatkowa, data_koncowa] na podokresy według progów stawek.

    Harmonogram: lista (data_wejscia_w_zycie_iso, stawka_roczna) — każda stawka
    obowiązuje od swojej daty włącznie aż do dnia poprzedzającego następną.
    """
    progi = sorted(((_parsuj_date(d), float(s)) for d, s in harmonogram),
                   key=lambda x: x[0])
    if not progi:
        raise BladDomenowy(
            "harmonogram_pusty", "Harmonogram stawek jest pusty.", None)
    if data_poczatkowa < progi[0][0]:
        raise BladDomenowy(
            "harmonogram_nie_pokrywa_poczatku",
            f"Harmonogram stawek zaczyna się {progi[0][0].isoformat()}, a naliczanie "
            f"od {data_poczatkowa.isoformat()} — brak stawki dla początku okresu.",
            {"pierwsza_stawka_od": progi[0][0].isoformat(),
             "data_poczatkowa": data_poczatkowa.isoformat()},
        )
    podokresy: list[dict] = []
    for i, (poczatek_stawki, stawka) in enumerate(progi):
        nastepny = progi[i + 1][0] if i + 1 < len(progi) else None
        seg_od = max(poczatek_stawki, data_poczatkowa)
        seg_do = data_koncowa if nastepny is None else min(
            data_koncowa, nastepny - timedelta(days=1))
        if seg_od > seg_do:
            continue
        if seg_od > data_koncowa:
            break
        podokresy.append({"od": seg_od.isoformat(), "do": seg_do.isoformat(),
                          "stawka_roczna": stawka})
    return podokresy


def oblicz_odsetki(
    kwota_pln: float,
    data_poczatkowa: Union[str, date],
    data_koncowa: Union[str, date],
    stawka_roczna: Optional[float] = None,
    podokresy: Optional[list[dict]] = None,
    rodzaj_stawki: Optional[str] = None,
    baza_dni_roku: Optional[int] = None,
) -> dict:
    """Oblicza odsetki od kwoty za okres, sumując podokresy o zmiennej stawce.

    Źródło stawki (dokładnie jedno):
      * ``stawka_roczna`` — jedna stawka na cały okres, albo
      * ``podokresy`` — lista ``{od, do, stawka_roczna}`` podana wprost, albo
      * ``rodzaj_stawki`` — nazwa harmonogramu z konfiguracji, który sam
        potnie okres na podokresy według dat wejścia w życie stawek.

    Args:
        kwota_pln: kwota, od której liczone są odsetki (≥ 0).
        data_poczatkowa: pierwszy dzień naliczania (włącznie).
        data_koncowa: ostatni dzień naliczania (włącznie; np. dzień zapłaty).
        baza_dni_roku: dzielnik roczny (domyślnie z konfiguracji, zwykle 365).

    Returns:
        dict: {odsetki_pln, kwota_pln, data_poczatkowa, data_koncowa,
               liczba_dni, baza_dni_roku, podokresy: [...], podstawa_prawna}
    """
    if kwota_pln < 0:
        raise BladDomenowy(
            "kwota_ujemna", "Kwota odsetkowa nie może być ujemna.",
            {"kwota_pln": kwota_pln})
    d_od = _parsuj_date(data_poczatkowa)
    d_do = _parsuj_date(data_koncowa)
    if d_do < d_od:
        raise BladDomenowy(
            "data_koncowa_przed_poczatkowa",
            f"Data końcowa {d_do.isoformat()} jest wcześniejsza niż początkowa "
            f"{d_od.isoformat()}.",
            {"data_poczatkowa": d_od.isoformat(), "data_koncowa": d_do.isoformat()},
        )
    baza = int(baza_dni_roku) if baza_dni_roku else kfg.BAZA_DNI_ROKU
    if baza <= 0:
        raise BladDomenowy(
            "baza_dni_nieprawidlowa", "Baza dni roku musi być dodatnia.",
            {"baza_dni_roku": baza})

    # Ustal listę podokresów według dokładnie jednego źródła stawki.
    zrodla = [x for x in (stawka_roczna is not None,
                          podokresy is not None,
                          rodzaj_stawki is not None) if x]
    if len(zrodla) == 0:
        raise BladDomenowy(
            "brak_stawki",
            "Podaj dokładnie jedno źródło stawki: stawka_roczna, podokresy "
            "albo rodzaj_stawki.",
            None,
        )
    if len(zrodla) > 1:
        raise BladDomenowy(
            "wiele_zrodel_stawki",
            "Podano więcej niż jedno źródło stawki — wskaż tylko jedno "
            "(stawka_roczna / podokresy / rodzaj_stawki).",
            None,
        )

    if stawka_roczna is not None:
        lista = [{"od": d_od.isoformat(), "do": d_do.isoformat(),
                  "stawka_roczna": float(stawka_roczna)}]
        podstawa = "stawka podana wprost"
    elif podokresy is not None:
        lista = [{"od": _parsuj_date(p["od"]).isoformat(),
                  "do": _parsuj_date(p["do"]).isoformat(),
                  "stawka_roczna": float(p["stawka_roczna"])}
                 for p in podokresy]
        podstawa = "podokresy podane wprost"
    else:
        harmonogram = kfg.HARMONOGRAMY_STAWEK_ODSETEK.get(rodzaj_stawki)
        if harmonogram is None:
            raise BladDomenowy(
                "rodzaj_stawki_nieznany",
                f"Nieznany rodzaj stawki '{rodzaj_stawki}'.",
                {"dostepne": sorted(kfg.HARMONOGRAMY_STAWEK_ODSETEK.keys())},
            )
        lista = _podokresy_z_harmonogramu(harmonogram, d_od, d_do)
        podstawa = f"harmonogram '{rodzaj_stawki}' z konfiguracji"

    # Zsumuj odsetki z podokresów.
    rozbicie: list[dict] = []
    suma = 0.0
    laczne_dni = 0
    for p in lista:
        p_od = _parsuj_date(p["od"])
        p_do = _parsuj_date(p["do"])
        if p_do < p_od:
            raise BladDomenowy(
                "podokres_odwrocony",
                f"Podokres {p['od']}–{p['do']} ma datę końcową przed początkową.",
                {"podokres": p})
        stawka = float(p["stawka_roczna"])
        if stawka < 0:
            raise BladDomenowy(
                "podokres_stawka_ujemna",
                f"Stawka podokresu {p['od']}–{p['do']} jest ujemna.",
                {"podokres": p})
        dni = _dni_domkniete(p_od, p_do)
        kwota_odsetek = round(kwota_pln * stawka * dni / baza, 2)
        suma += kwota_odsetek
        laczne_dni += dni
        rozbicie.append({
            "od": p_od.isoformat(),
            "do": p_do.isoformat(),
            "liczba_dni": dni,
            "stawka_roczna": stawka,
            "stawka_roczna_procent": round(stawka * 100, 4),
            "odsetki_pln": kwota_odsetek,
        })

    return {
        "odsetki_pln": round(suma, 2),
        "kwota_pln": round(float(kwota_pln), 2),
        "data_poczatkowa": d_od.isoformat(),
        "data_koncowa": d_do.isoformat(),
        "liczba_dni": laczne_dni,
        "baza_dni_roku": baza,
        "zrodlo_stawki": podstawa,
        "podokresy": rozbicie,
        "podstawa_prawna": "art. 481 KC (odsetki za opóźnienie) / art. 359 KC "
                           "(odsetki kapitałowe)",
    }
