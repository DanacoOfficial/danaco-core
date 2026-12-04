# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Konfiguracja i dane syntetyczne dla testow regresyjnych kontroli obligatoryjnych.
================================================================================

Ustawia sys.path na katalog_glowny repozytorium (import `serwer.narzedzia.kontrole...`
tak jak w selfteście serwera) i dostarcza budowniki spraw syntetycznych:

  • sprawa_pusta()      — brak jakichkolwiek danych (model uczciwosci),
  • sprawa_poprawna()   — pelna, poprawna sprawa (opcja: srodek zaskarzenia),
  • sprawa_wadliwa()    — celowe uchybienia krytyczne/blokujace,
  • sprawa_wadliwa_lekka() — jedyne uchybienie niekrytyczne (kategoria srednia).

Dane sa w 100% syntetyczne — zero realnych akt/plikow klienta. Testy nie tykaja
kodu produkcyjnego (serwer/) — jedynie go czytaja i wolaja.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Korzen repozytorium (…/danaco-core-lexai-pro) na sys.path — tak samo jak
# server.py przed importem pakietu `serwer`.
_KORZEN = Path(__file__).resolve().parents[2]
if str(_KORZEN) not in sys.path:
    sys.path.insert(0, str(_KORZEN))
# Katalog 'serwer' takze na sciezce (zgodnie z instrukcja zestawu).
_SERWER = _KORZEN / "serwer"
if str(_SERWER) not in sys.path:
    sys.path.insert(0, str(_SERWER))


def sprawa_pusta() -> dict:
    """Sprawa bez jakichkolwiek danych — kazda kontrola musi zostac odstapiona."""
    return {}


def sprawa_niepelna() -> dict:
    """Czesciowa sprawa: jest metryka rodzaju postępowania, ale brak wiekszosci sekcji.
    Kontrole bez danych maja byc odstapione (nie falszywie pozytywne)."""
    return {"metryka": {"data_biezaca": "2026-07-07", "rodzaj_postepowania": "cywilny"}}


def sprawa_poprawna(srodek_zaskarzenia: bool = False) -> dict:
    """Pelna, poprawna sprawa syntetyczna. Wszystkie kontrole z danymi maja dac
    wynik POZYTYWNY. Gdy `srodek_zaskarzenia`, profil czyni pismo srodkiem
    zaskarzenia i kontrola Poprawnosci zarzutow staje sie wykonalna."""
    return {
        "metryka": {
            "data_biezaca": "2026-07-07",
            "rodzaj_postepowania": "cywilny",
            "profil": "apelacja" if srodek_zaskarzenia else "pozew",
        },
        "sekcje": {
            "dopuszczalnosc": {"dane": {
                "rodzaj_postepowania": "cywilny",
                "wlasciwosc_miejscowa": "Sad Rejonowy dla Warszawy-Srodmiescia",
                "wlasciwosc_rzeczowa": "sad rejonowy",
                "wartosc_przedmiotu": 15000,
                "przeszkody": {},
            }},
            "terminy": {"dane": {"lista": [{
                "przedmiot": "apelacja od wyroku",
                "data_zdarzenia": "2026-06-01",
                "sposob_doreczenia": "za posrednictwem awizo",
                "podstawa": "art. 369 par. 1 KPC",
                "sposob_liczenia": "termin dwutygodniowy",
                "regula_konca": "przesuniecie z dnia wolnego na kolejny roboczy",
                "data_uplywu": "2026-06-15",
                "data_wniesienia": "2026-06-10",
            }]}},
            "mapa_sprawy": {"dane": {
                "wezly": [
                    {"id": "t1", "typ": "teza", "opis": "pozwany nie zaplacil ceny"},
                    {"id": "d1", "typ": "dowod", "opis": "faktura VAT", "karta_akt": "k. 12"},
                ],
                "krawedzie": [{"od": "d1", "do": "t1"}],
            }},
            "prekluzja": {"dane": {
                "odroczone": [{"tresc": "swiadek Jan Kowalski",
                               "podstawa_dopuszczalnosci": "art. 205(12) par. 2 KPC"}],
            }},
            "subsumpcje": {"dane": {"lista": [{
                "przedmiot": "roszczenie o zaplate",
                "norma_prawna": "art. 535 KC",
                "fakty": "zawarcie umowy sprzedazy, wydanie rzeczy, dokument D-101",
                "zrodla_dokumenty": ["D-101"],
                "skutek": "obowiazek zaplaty ceny",
            }]}},
            "przywolania": {"dane": [{
                "numer_lex": "LEX-12345",
                "tresc_przywolania": "kupujacy obowiazany jest zaplacic cene",
                "teza_pisma": "kupujacy obowiazany jest zaplacic cene",
                "rodzaj": "doslowne",
                "tresc_zrodlowa": "kupujacy obowiazany jest zaplacic cene",
            }]},
            "slad_lex": {"dane": [{"numer_lex": "LEX-12345", "zrodla": ["LEX-12345"]}]},
            "konspekt": {"dane": {"elementy": ["petitum", "uzasadnienie faktyczne"]}},
            "pismo": {"dane": {
                "realizuje": ["petitum", "uzasadnienie faktyczne"],
                "tekst": ("Powod wnosi o zasadzenie kwoty 15000 zl. "
                          "Pozwany nie uregulowal naleznosci w terminie."),
            }},
            "korelacje": {"dane": {"rozbieznosci": [{
                "opis": "data zawarcia umowy",
                "rozstrzygnieta": True,
                "wersja_a": "2026-01-10 (umowa)",
                "wersja_b": "2026-01-10 (faktura)",
            }]}},
            "zarzuty": {"dane": [{
                "przepis": "art. 233 par. 1 KPC",
                "fragment_wyroku": "str. 5 uzasadnienia",
                "podstawa": "naruszenie zasady swobodnej oceny dowodow",
                "wplyw": ("Uchybienie mialo istotny wplyw na wynik sprawy, poniewaz "
                          "sad pominal kluczowy dowod z dokumentu przesadzajacy o "
                          "zasadnosci roszczenia dochodzonego pozwem."),
                "wniosek": "wnosze o zmiane wyroku i uwzglednienie powodztwa",
                "tresc": "zarzut naruszenia art. 233 KPC",
            }]},
        },
    }


def sprawa_wadliwa() -> dict:
    """Sprawa z celowymi uchybieniami w kontrolach obligatoryjnego przedlozenia
    (krytyczna: Terminy i koszty — termin przekroczony; blokujaca: Pochodzenie
    zrodel prawa — przywolanie bez potwierdzenia w sladzie DANACO LEX)."""
    return {
        "metryka": {"data_biezaca": "2026-07-07", "rodzaj_postepowania": "cywilny", "profil": "pozew"},
        "sekcje": {
            "terminy": {"dane": {"lista": [{
                "przedmiot": "apelacja od wyroku",
                "data_zdarzenia": "2026-05-01",
                "sposob_doreczenia": "awizo",
                "podstawa": "art. 369 KPC",
                "sposob_liczenia": "dwutygodniowy",
                "regula_konca": "dzien roboczy",
                "data_uplywu": "2026-05-15",
                "data_wniesienia": "2026-06-20",  # po uplywie — przekroczenie mechaniczne
            }]}},
            "przywolania": {"dane": [{
                "numer_lex": "LEX-99999",  # numer nieobecny w sladzie
                "tresc_przywolania": "teza rzekomo z bazy",
            }]},
            "slad_lex": {"dane": [{"numer_lex": "LEX-00001", "zrodla": ["LEX-00001"]}]},
        },
    }


def sprawa_wadliwa_lekka() -> dict:
    """Sprawa poprawna poza jednym uchybieniem niekrytycznym: Poprawnosc jezykowa
    (kategoria srednia) — nadmiar zwrotow niepewnosciowych. Oczekiwane
    rozstrzygniecie zbiorcze: zwrot (nie przedlozenie)."""
    idx = sprawa_poprawna(srodek_zaskarzenia=False)
    idx["sekcje"]["pismo"]["dane"]["tekst"] = (
        "Byc moze pozwany prawdopodobnie nie zaplacil, wydaje sie ze zapewne "
        "roszczenie chyba jest zasadne."
    )
    return idx


# ── Fixtures pytest ─────────────────────────────────────────────────────────
@pytest.fixture
def f_pusta():
    return sprawa_pusta()


@pytest.fixture
def f_niepelna():
    return sprawa_niepelna()


@pytest.fixture
def f_poprawna():
    return sprawa_poprawna(srodek_zaskarzenia=False)


@pytest.fixture
def f_poprawna_srodek():
    return sprawa_poprawna(srodek_zaskarzenia=True)


@pytest.fixture
def f_wadliwa():
    return sprawa_wadliwa()


@pytest.fixture
def f_wadliwa_lekka():
    return sprawa_wadliwa_lekka()
