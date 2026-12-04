# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rodzina korelacje (1 narzędzie) — hipotezy niewiarygodności strony
przeciwnej z korelacji i sprzeczności Mapy Sprawy.
"""
from __future__ import annotations

from serwer.modul_glowny.kontrakt_odpowiedzi import narzedzie, wykonane
from serwer.modul_glowny.otoczenie_sprawy import (odczytaj_json,
                                                  plik_rejestrowy,
                                                  teczka_sprawy, zapisz_json)


def zarejestruj(mcp) -> None:

    @narzedzie(mcp, rodzina="korelacje", tryb="zapis",
               opis="Hipotezy niewiarygodności: zestawienie sprzeczności "
                    "i korelacji Mapy Sprawy w hipotezy do użycia "
                    "procesowego; dopisanie do Mapy.")
    def korelacje_niewiarygodnosc(sprawa: str) -> dict:
        teczka = teczka_sprawy(sprawa)
        sciezka = plik_rejestrowy(teczka, "mapa.json")
        mapa = odczytaj_json(sciezka)
        hipotezy: list[dict] = []
        for wpis in mapa.get("sprzeczności", []):
            opis = wpis if isinstance(wpis, str) else wpis.get("opis", str(wpis))
            hipotezy.append({
                "zrodlo": "sprzeczność",
                "hipoteza": f"Sprzeczność w materiale strony przeciwnej: "
                            f"{opis}",
                "uzycie": "podważenie wiarygodności wersji przeciwnika "
                          "(swobodna ocena dowodów — art. 233 § 1 k.p.c.)"})
        for wpis in mapa.get("korelacje", []):
            opis = wpis if isinstance(wpis, str) else wpis.get("opis", str(wpis))
            hipotezy.append({
                "zrodlo": "korelacja",
                "hipoteza": f"Korelacja podważająca wersję przeciwnika: "
                            f"{opis}",
                "uzycie": "wniosek konieczny z okoliczności istniejących "
                          "(domniemanie faktyczne — art. 231 k.p.c.)"})
        znane = {h.get("hipoteza") for h in mapa.get("hipotezy_niewiaryg", [])
                 if isinstance(h, dict)}
        nowe = [h for h in hipotezy if h["hipoteza"] not in znane]
        if nowe:
            mapa.setdefault("hipotezy_niewiaryg", []).extend(nowe)
            mapa["wersja"] = int(mapa.get("wersja", 0)) + 1
            zapisz_json(sciezka, mapa)
        return wykonane("korelacje_niewiarygodnosc",
                        {"teczka": teczka.name, "nowe": len(nowe),
                         "hipotezy": mapa.get("hipotezy_niewiaryg", [])})
