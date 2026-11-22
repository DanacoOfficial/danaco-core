# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
oznaczenia_firmowe.py — wczytanie tresci firmowych z szablonow.

Tresci firmowe (oznaczenie wydawcy, tekst stopki, klasyfikator, akcent
kolorystyczny, logo) sa WSADEM czytanym z katalogu szablonow firmowych
(`szablony/firmowe/`), a nie zaszytym w kodzie. Kod nie zna z gory tresci
firmowej — wczytuje ja z pliku `oznaczenia.json` oraz zasobu logo.

Rozstrzyganie lokalizacji szablonow (kolejno):
  1) zmienna srodowiskowa DANACO_SZABLONY_FIRMOWE (sciezka katalogu),
  2) serwer/generatory/szablony/firmowe/ (wyznaczony wzgledem tego pliku).

Gdy plik oznaczen albo zasob logo jest niedostepny, wczytanie nie pada —
stosuje sie bezpieczne wartosci zastepcze i zwraca ostrzezenie, aby sklad
dokumentu pozostal wykonalny takze bez skonfigurowanych szablonow.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

# Bezpieczne wartosci zastepcze — stosowane wylacznie, gdy szablon firmowy nie
# jest skonfigurowany. Docelowo wszystkie te wartosci pochodza z oznaczenia.json.
_DOMYSLNE = {
    "wydawca": "Danaco Core CRS",
    "klasyfikator": "Danaco Holding Group Sp. z o.o.",
    "stopka_tekst": "Dokument sporządzony przez Danaco Core CRS",
    "naglowek_tekst": "sporządzono przez Danaco Core CRS",
    "akcent": "0F6E56",
    "akcent_pomocniczy": "5F5E5A",
    "krój": "Arial",
    "logo": "danaco_logo.png",
}


@dataclass
class OznaczeniaFirmowe:
    """Zestaw tresci firmowych do skladu dokumentu."""

    wydawca: str
    klasyfikator: str
    stopka_tekst: str
    naglowek_tekst: str
    akcent: str
    akcent_pomocniczy: str
    kroj: str
    logo_sciezka: str | None
    katalog_szablonow: str
    ostrzezenia: list[str] = field(default_factory=list)


def _katalog_firmowy() -> str:
    """Wyznacza katalog szablonow firmowych."""
    z_env = os.environ.get("DANACO_SZABLONY_FIRMOWE")
    if z_env:
        return z_env
    # ten plik: serwer/generatory/wspolne/oznaczenia_firmowe.py
    # katalog szablonow: serwer/generatory/szablony/firmowe (poziom wyzej)
    tu = os.path.dirname(os.path.abspath(__file__))
    katalog_generatorow = os.path.abspath(os.path.join(tu, ".."))
    return os.path.join(katalog_generatorow, "szablony", "firmowe")


def wczytaj(katalog: str | None = None) -> OznaczeniaFirmowe:
    """Wczytuje oznaczenia firmowe z katalogu szablonow.

    Zwraca zawsze kompletny zestaw — brakujace pola uzupelnia wartosciami
    zastepczymi, dopisujac ostrzezenie o niepelnej konfiguracji szablonu.
    """
    kat = katalog or _katalog_firmowy()
    ostrz: list[str] = []
    dane = dict(_DOMYSLNE)

    plik = os.path.join(kat, "oznaczenia.json")
    if os.path.isfile(plik):
        try:
            with open(plik, "r", encoding="utf-8") as f:
                wczytane = json.load(f)
            if isinstance(wczytane, dict):
                dane.update({k: v for k, v in wczytane.items() if v is not None})
        except (OSError, ValueError) as exc:
            ostrz.append(
                f"nie udalo sie odczytac oznaczen firmowych ({plik}): {exc}; "
                "uzyto wartosci zastepczych")
    else:
        ostrz.append(
            f"brak pliku oznaczen firmowych ({plik}) — uzyto wartosci "
            "zastepczych; skonfiguruj szablony/firmowe/oznaczenia.json")

    # Zasob logo — plik w podkatalogu assets/ katalogu firmowego.
    logo_nazwa = str(dane.get("logo") or "").strip()
    logo_sciezka: str | None = None
    if logo_nazwa:
        kandydaci = [
            os.path.join(kat, "assets", logo_nazwa),
            os.path.join(kat, logo_nazwa),
        ]
        for k in kandydaci:
            if os.path.isfile(k):
                logo_sciezka = k
                break
        if logo_sciezka is None:
            ostrz.append(
                "zasob logo firmowego nie zostal odnaleziony — naglowek "
                "zlozony bez logo")

    return OznaczeniaFirmowe(
        wydawca=str(dane["wydawca"]),
        klasyfikator=str(dane["klasyfikator"]),
        stopka_tekst=str(dane["stopka_tekst"]),
        naglowek_tekst=str(dane["naglowek_tekst"]),
        akcent=str(dane["akcent"]).lstrip("#").upper(),
        akcent_pomocniczy=str(dane["akcent_pomocniczy"]).lstrip("#").upper(),
        kroj=str(dane.get("krój") or dane.get("kroj") or _DOMYSLNE["krój"]),
        logo_sciezka=logo_sciezka,
        katalog_szablonow=kat,
        ostrzezenia=ostrz,
    )
