# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Narzędzia korelacji: hipoteza niewiarygodności i sprawy powiązane
=================================================================

Rejestruje na serwerze narzędziowym rodzinę korelacji:
- `korelacje_niewiarygodnosc` — hipotezy obalające wiarygodność strony przeciwnej
  z korelacji krzyżowej jej własnych twierdzeń i dokumentów;
- `sprawy_powiazane` — powiązania podmiotowe i przedmiotowe z Repertorium.

Oba narzędzia są tylko do odczytu (czysta analiza; zapis realizuje warstwa
prowadzenia akt).
"""
from __future__ import annotations

from serwer.rdzen.odpowiedz import narzedzie, BladNarzedzia

from . import ocena_niewiarygodnosci as _ocena
from .sprawy_powiazane import sprawy_powiazane as _sprawy_powiazane


def register(serwer, ctx) -> None:
    def narz(**kw):
        return narzedzie(serwer, ctx, **kw)

    @narz(tryb="RO")
    def korelacje_niewiarygodnosc(twierdzenia: list | None = None,
                                  chronologia: list | None = None,
                                  wykaz_dowodow: list | None = None,
                                  oznaczenie_trybu: str = "standardowy") -> dict:
        """Moduł hipotezy obalającej wiarygodność strony przeciwnej z korelacji
        krzyżowej faktów (korelacja → wzorzec → hipoteza → dowodzenie).

        WEJŚCIE: `twierdzenia` = twierdzenia przeciwnika 1:1
        [{podmiot, twierdzenie, przedmiot?, wartosc?, data?, dokument, strona?, akapit?, status?}];
        `chronologia` = oś czasu [{data, zdarzenie, przedmiot?}]; `wykaz_dowodow`
        = dowody [{dowod_id?, przedmiot?, podmiot?, wartosc?, data?, wspiera?, dokument, strona?, akapit?}].

        WYJŚCIE: `hipotezy_niewiarygodnosci[]` (teza + warunek_obalenia + dowody
        z przywołaniem + ocena podstawowa|istotna|rozstrzygajaca) + `sprzecznosci[]` (trzy
        klasy) + `kontrole` (kontrola progu sprzeczności, kontrola
        falsyfikowalności). Domniemanie: brak sprzeczności, póki dane nie wykażą;
        brak twierdzeń → kontrola progu odstępuje od oceny."""
        if twierdzenia is not None and not isinstance(twierdzenia, list):
            raise BladNarzedzia("KORELACJE_WEJSCIE_NIEPOPRAWNE",
                                "`twierdzenia` musi być listą obiektów (twierdzeń przeciwnika 1:1).")
        try:
            return _ocena.ocena(twierdzenia=twierdzenia, chronologia=chronologia,
                                  wykaz_dowodow=wykaz_dowodow, oznaczenie_trybu=oznaczenie_trybu)
        except (TypeError, ValueError, KeyError) as e:
            raise BladNarzedzia("KORELACJE_OCENA_BLAD", f"{type(e).__name__}: {e}")

    @narz(tryb="RO")
    def sprawy_powiazane(sygnatura: str, strony: list | None = None,
                         przedmiot: str = "", prog_przedmiotu: float = 0.34,
                         id_sprawy: str = "") -> dict:
        """Ustala sprawy powiązane z Repertorium: powiązania podmiotowe (wspólne
        strony) i przedmiotowe (zbieżny przedmiot). Zbieżność obu przesłanek
        sygnalizuje możliwą przeszkodę procesową (powaga rzeczy osądzonej albo
        zawisłość sporu) do zbadania w kontroli dopuszczalności. Tożsamość
        „samej siebie" — po stałym `id_sprawy`, gdy podany; inaczej po sygnaturze."""
        if not str(sygnatura or "").strip():
            raise BladNarzedzia("KORELACJE_WEJSCIE_NIEPOPRAWNE",
                                "Zapytanie o sprawy powiązane wymaga niepustej sygnatury.")
        try:
            return _sprawy_powiazane(sygnatura, strony=strony, przedmiot=przedmiot,
                                     prog_przedmiotu=prog_przedmiotu, id_sprawy=id_sprawy)
        except (TypeError, ValueError) as e:
            raise BladNarzedzia("KORELACJE_POWIAZANE_BLAD", f"{type(e).__name__}: {e}")
