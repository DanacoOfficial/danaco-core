# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rodzina sprawy (1 narzędzie) — sprawy powiązane w Repertorium."""
from __future__ import annotations

from serwer.modul_glowny.kontrakt_odpowiedzi import narzedzie, wykonane
from serwer.modul_glowny.otoczenie_sprawy import (_WZORZEC_TECZKI, odczytaj_json,
                                                  plik_rejestrowy,
                                                  sciezka_spraw)


def zarejestruj(mcp) -> None:

    @narzedzie(mcp, rodzina="sprawy", tryb="odczyt",
               opis="Sprawy powiązane: wyszukanie w Repertorium spraw tej "
                    "samej strony albo o zbliżonej sygnaturze.")
    def sprawy_powiazane(strona: str = "", sygnatura: str = "") -> dict:
        sprawy = sciezka_spraw()
        trafienia: list[dict] = []
        if sprawy.exists():
            szukana_strona = strona.lower().replace(" ", "-")
            szukana_sygnatura = sygnatura.lower().replace(" ", "-")
            for teczka in sorted(sprawy.iterdir()):
                if not teczka.is_dir():
                    continue
                # Rozbicie pozycyjne wyłącznie dla nazw zgodnych ze wzorcem
                # teczki {ID}_{SYGNATURA}_{STRONA}; nazwy niezgodne pomija się.
                if not _WZORZEC_TECZKI.match(teczka.name):
                    continue
                czlony = teczka.name.split("_")
                if len(czlony) < 3:
                    continue
                zgodnosc = []
                if szukana_strona and szukana_strona in czlony[2].lower():
                    zgodnosc.append("strona")
                if szukana_sygnatura and szukana_sygnatura in czlony[1].lower():
                    zgodnosc.append("sygnatura")
                if zgodnosc:
                    karta = odczytaj_json(plik_rejestrowy(teczka, "karta.json"))
                    trafienia.append({"teczka": teczka.name,
                                      "zgodnosc": zgodnosc,
                                      "status": karta.get("status"),
                                      "linia": karta.get("linia_procesowa")})
        return wykonane("sprawy_powiazane",
                        {"strona": strona, "sygnatura": sygnatura,
                         "liczba": len(trafienia), "sprawy": trafienia})
