#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Konfiguracja stawek, widełek i progów kwotowych domeny kosztów.

ZASADA NADRZĘDNA (kanon 3.0): wartości liczbowe — opłaty, progi, stawki
odsetek, wartość przedmiotu sporu albo zaskarżenia — ustala się narzędziem
rachunkowym; oszacowanie wykonawcy czynności nie stanowi wyniku.

Żadna stawka, opłata ani próg kwotowy NIE są zaszyte na sztywno w logice
kalkulatorów — wszystkie pochodzą stąd, wraz z datą stanu prawnego i statusem.
Każda wartość może zostać nadpisana zmienną środowiskową (bez adresów, hostów
ani tokenów w kodzie), co pozwala aktualizować stawki bez zmiany kodu.

Wynik każdego kalkulatora korzystającego z tych wartości jest oznaczany jako
podlegający weryfikacji aktualności stanu prawnego (ostrzeżenie odpowiedzi).
"""
from __future__ import annotations

import os
from typing import Optional

# Data stanu prawnego, na którą przygotowano poniższe wartości domyślne.
# Nadpisywalna zmienną DANACO_KOSZTY_STAN_PRAWNY_NA (format ISO YYYY-MM-DD).
STAN_PRAWNY_NA = os.environ.get("DANACO_KOSZTY_STAN_PRAWNY_NA", "2026-01-01")

# Status weryfikacji: dopóki nie potwierdzono aktualności, wynik niesie
# ostrzeżenie. Nadpisywalny DANACO_KOSZTY_STATUS_WERYFIKACJI.
STATUS_WERYFIKACJI = os.environ.get(
    "DANACO_KOSZTY_STATUS_WERYFIKACJI", "wymaga_weryfikacji_aktualnosci"
)


def _srodowiskowy_ulamek(nazwa: str, domyslny: float) -> float:
    surowy = os.environ.get(nazwa)
    if surowy is None or surowy.strip() == "":
        return domyslny
    try:
        return float(surowy.replace(",", "."))
    except ValueError:
        return domyslny


def _srodowiskowa_kwota(nazwa: str, domyslna: float) -> float:
    surowy = os.environ.get(nazwa)
    if surowy is None or surowy.strip() == "":
        return domyslna
    try:
        return float(surowy.replace(" ", "").replace(",", "."))
    except ValueError:
        return domyslna


# ── Opłata stosunkowa w sprawach cywilnych ──────────────────────────────────
# Podstawa: ustawa o kosztach sądowych w sprawach cywilnych (u.k.s.c.).
OPLATA_STOSUNKOWA_ULAMEK = _srodowiskowy_ulamek(
    "DANACO_KOSZTY_OPLATA_STOSUNKOWA_ULAMEK", 0.05)   # 5% WPS (art. 13 u.k.s.c.)
OPLATA_STOSUNKOWA_MIN_PLN = _srodowiskowa_kwota(
    "DANACO_KOSZTY_OPLATA_STOSUNKOWA_MIN_PLN", 30.0)
OPLATA_STOSUNKOWA_MAX_PLN = _srodowiskowa_kwota(
    "DANACO_KOSZTY_OPLATA_STOSUNKOWA_MAX_PLN", 100_000.0)  # pułap 5% (art. 13 ust. 2 u.k.s.c.)

# Tabela opłat stałych dla wartości przedmiotu sporu do 20 000 zł (art. 13 ust. 1
# u.k.s.c.). Stan prawny: Dz.U.2025.1228 (t.j.), na 2026-01-01; status:
# wymaga_weryfikacji_aktualnosci (jak metadane_stanu_prawnego). Powyżej ostatniego
# progu (20 000 zł) opłatę liczy się stosunkowo: 5% WPS, maks. OPLATA_STOSUNKOWA_MAX_PLN.
# Każda pozycja odpowiada punktowi ustawy: (górna granica przedziału WPS włącznie
# w zł, opłata stała w zł). Wybór progu: „do X" = WPS ≤ X; „ponad X do Y" = X < WPS ≤ Y.
OPLATA_STOSUNKOWA_TABELA_STALA: list[tuple[float, float]] = [
    (500.0, 30.0),        # pkt 1: do 500 zł
    (1_500.0, 100.0),     # pkt 2: ponad 500 do 1 500 zł
    (4_000.0, 200.0),     # pkt 3: ponad 1 500 do 4 000 zł
    (7_500.0, 400.0),     # pkt 4: ponad 4 000 do 7 500 zł
    (10_000.0, 500.0),    # pkt 5: ponad 7 500 do 10 000 zł
    (15_000.0, 750.0),    # pkt 6: ponad 10 000 do 15 000 zł
    (20_000.0, 1_000.0),  # pkt 7: ponad 15 000 do 20 000 zł
]

# Opłata od zażalenia: 1/5 wpisu od pisma zaskarżonego (art. 19 ust. 3 u.k.s.c.).
OPLATA_ZAZALENIE_ULAMEK = _srodowiskowy_ulamek(
    "DANACO_KOSZTY_OPLATA_ZAZALENIE_ULAMEK", 0.01)    # 1% WPS = 1/5 z 5%
OPLATA_ZAZALENIE_MAX_PLN = _srodowiskowa_kwota(
    "DANACO_KOSZTY_OPLATA_ZAZALENIE_MAX_PLN", 40_000.0)

# ── Grzywna karna — system stawek dziennych (art. 33 § 1–3 KK) ──────────────
KARNE_STAWKA_MIN_PLN = _srodowiskowa_kwota("DANACO_KOSZTY_KARNE_STAWKA_MIN_PLN", 10.0)
KARNE_STAWKA_MAX_PLN = _srodowiskowa_kwota("DANACO_KOSZTY_KARNE_STAWKA_MAX_PLN", 2000.0)
KARNE_LICZBA_STAWEK_MIN = int(_srodowiskowa_kwota(
    "DANACO_KOSZTY_KARNE_LICZBA_STAWEK_MIN", 10))
KARNE_LICZBA_STAWEK_MAX = int(_srodowiskowa_kwota(
    "DANACO_KOSZTY_KARNE_LICZBA_STAWEK_MAX", 540))

# ── Wpisy stałe w postępowaniu sądowoadministracyjnym (PPSA) ────────────────
# Rozporządzenie w sprawie wysokości wpisów w PPSA. Kwoty do weryfikacji.
WPISY_STALE_SADOWOADMINISTRACYJNE = {
    "skarga_do_wsa_na_decyzje": 200.0,
    "skarga_do_wsa_na_postanowienie": 100.0,
    "skarga_kasacyjna_do_nsa": 100.0,
    "zazalenie_sadowoadministracyjne": 100.0,
    "sprzeciw_od_decyzji_referendarza": 100.0,
    "wniosek_o_wykladnie": 100.0,
    "skarga_na_bezczynnosc": 100.0,
}

# ── Opłata egzekucyjna (komornicza) od świadczeń pieniężnych ────────────────
# Podstawa: ustawa z 28.02.2018 o kosztach komorniczych (u.k.k.).
OPLATA_EGZEKUCYJNA_ULAMEK = _srodowiskowy_ulamek(
    "DANACO_KOSZTY_OPLATA_EGZEKUCYJNA_ULAMEK", 0.10)   # 10% (art. 27 ust. 1 u.k.k.)
OPLATA_EGZEKUCYJNA_MIN_PLN = _srodowiskowa_kwota(
    "DANACO_KOSZTY_OPLATA_EGZEKUCYJNA_MIN_PLN", 200.0)
OPLATA_EGZEKUCYJNA_MAX_PLN = _srodowiskowa_kwota(
    "DANACO_KOSZTY_OPLATA_EGZEKUCYJNA_MAX_PLN", 50_000.0)

# ── Heurystyka wniosku o zwolnienie od kosztów sądowych ─────────────────────
ZWOLNIENIE_PROG_PROCENT_DOCHODU = _srodowiskowa_kwota(
    "DANACO_KOSZTY_ZWOLNIENIE_PROG_PROCENT_DOCHODU", 50.0)
MINIMUM_SOCJALNE_PLN_OSOBA = _srodowiskowa_kwota(
    "DANACO_KOSZTY_MINIMUM_SOCJALNE_PLN_OSOBA", 1500.0)

# ── Próg właściwości rzeczowej sąd rejonowy ↔ sąd okręgowy (art. 17 KPC) ─────
PROG_WLASCIWOSCI_REJONOWY_OKREGOWY_PLN = _srodowiskowa_kwota(
    "DANACO_KOSZTY_PROG_WLASCIWOSCI_SR_SO_PLN", 100_000.0)

# ── Stawki odsetek: harmonogram podokresów o zmiennej stawce rocznej ─────────
# Kalkulator odsetek liczy z podokresów podanych na wejściu; poniższy
# harmonogram jest OPCJONALNYM źródłem stawek, gdy prowadzący sprawę nie
# poda własnych podokresów. Wartości są przykładowe i PODLEGAJĄ WERYFIKACJI —
# stawki odsetek zmieniają się w czasie (obwieszczenia). Nadpisywalne przez
# podanie własnego harmonogramu na wejściu narzędzia.
#
# Każda pozycja: (data_od_wlacznie_iso, stawka_roczna_ulamek).
# Harmonogram jest listą progów obowiązujących „od dnia" — kalkulator sam
# tnie okres na podokresy według dat wejścia w życie.
HARMONOGRAMY_STAWEK_ODSETEK = {
    # Odsetki ustawowe za opóźnienie (art. 481 § 2 KC) — przykład, do weryfikacji.
    "ustawowe_za_opoznienie": [
        ("2023-09-07", 0.1150),
        ("2025-05-08", 0.1075),
        ("2025-07-03", 0.1050),
    ],
    # Odsetki ustawowe kapitałowe (art. 359 § 2 KC) — przykład, do weryfikacji.
    "ustawowe_kapitalowe": [
        ("2023-09-07", 0.0950),
        ("2025-05-08", 0.0875),
        ("2025-07-03", 0.0850),
    ],
}

# Domyślna baza dni w roku do przeliczenia odsetek (rok/365; rok przestępny 366
# obsługiwany dzień po dniu w kalkulatorze). Nadpisywalna na wejściu.
BAZA_DNI_ROKU = int(_srodowiskowa_kwota("DANACO_KOSZTY_BAZA_DNI_ROKU", 365))


def metadane_stanu_prawnego() -> dict:
    """Zwraca znacznik stanu prawnego dołączany do wyników kalkulatorów."""
    return {
        "stan_prawny_na": STAN_PRAWNY_NA,
        "status_weryfikacji": STATUS_WERYFIKACJI,
    }


def ostrzezenie_o_aktualnosci(podstawa: Optional[str] = None) -> str:
    """Standardowe ostrzeżenie: wynik podlega weryfikacji aktualności."""
    trzon = (
        f"Wynik oparty na stawkach/progach ze stanu prawnego na {STAN_PRAWNY_NA} "
        f"(status: {STATUS_WERYFIKACJI}) — podlega weryfikacji aktualności"
    )
    if podstawa:
        trzon += f" wobec: {podstawa}"
    return trzon + "."
