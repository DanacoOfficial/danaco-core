# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rodzina rejestr (3 narzędzia) — Rejestr Sprawy: chronologiczny dziennik
czynności (pliki-rej/rejestr.json). Wpisy komponuje wyłącznie Senior Partner.
"""
from __future__ import annotations

import datetime as _dt

from serwer.modul_glowny.kontrakt_odpowiedzi import (BladNarzedzia, narzedzie,
                                                     wykonane)
from serwer.modul_glowny.otoczenie_sprawy import (odczytaj_json,
                                                  plik_rejestrowy,
                                                  teczka_sprawy, zapisz_json)

STATUSY = ("zakończona", "w-toku", "oczekuje")


def zarejestruj(mcp) -> None:

    @narzedzie(mcp, rodzina="rejestr", tryb="zapis",
               opis="Dopisanie wpisu biegu sprawy do Rejestru Sprawy "
                    "(czynność, wykonawca, wynik, narzędzia, status).")
    def rejestr_sprawy_dopisz(sprawa: str, czynnosc: str, wykonawca: str,
                              wynik: str, narzedzia: list[str] | None = None,
                              status: str = "zakończona",
                              uwagi: str = "") -> dict:
        if status not in STATUSY:
            raise BladNarzedzia(f"Status spoza słownika: {status} "
                                f"(dozwolone: {', '.join(STATUSY)})")
        teczka = teczka_sprawy(sprawa)
        sciezka = plik_rejestrowy(teczka, "rejestr.json")
        rejestr = odczytaj_json(sciezka)
        wpis = {
            "nr": len(rejestr["wpisy"]) + 1,
            "data": _dt.datetime.now().isoformat(timespec="seconds"),
            "czynność": czynnosc, "wykonawca": wykonawca, "wynik": wynik,
            "narzędzia": narzedzia or [], "status": status, "uwagi": uwagi,
        }
        rejestr["wpisy"].append(wpis)
        zapisz_json(sciezka, rejestr)
        return wykonane("rejestr_sprawy_dopisz",
                        {"teczka": teczka.name, "wpis": wpis})

    @narzedzie(mcp, rodzina="rejestr", tryb="odczyt",
               opis="Przyrost Rejestru Sprawy: wpisy od wskazanego numeru "
                    "(odczyt zmian od ostatniego znanego stanu).")
    def rejestr_sprawy_przyrost(sprawa: str, od_numeru: int = 0) -> dict:
        teczka = teczka_sprawy(sprawa)
        rejestr = odczytaj_json(plik_rejestrowy(teczka, "rejestr.json"))
        nowe = [w for w in rejestr["wpisy"] if w["nr"] > od_numeru]
        return wykonane("rejestr_sprawy_przyrost",
                        {"teczka": teczka.name, "od_numeru": od_numeru,
                         "liczba": len(nowe), "wpisy": nowe})

    @narzedzie(mcp, rodzina="rejestr", tryb="odczyt",
               opis="Weryfikacja Rejestru Sprawy: ciągłość numeracji, "
                    "poprawność statusów, porządek chronologiczny.")
    def rejestr_sprawy_weryfikuj(sprawa: str) -> dict:
        teczka = teczka_sprawy(sprawa)
        rejestr = odczytaj_json(plik_rejestrowy(teczka, "rejestr.json"))
        wpisy = rejestr["wpisy"]
        zastrzezenia: list[str] = []
        for polozenie, wpis in enumerate(wpisy, start=1):
            if wpis.get("nr") != polozenie:
                zastrzezenia.append(
                    f"Numeracja: pozycja {polozenie} ma nr {wpis.get('nr')}")
            if wpis.get("status") not in STATUSY:
                zastrzezenia.append(
                    f"Wpis {wpis.get('nr')}: status spoza słownika "
                    f"({wpis.get('status')})")
        daty = [w.get("data", "") for w in wpisy]
        if daty != sorted(daty):
            zastrzezenia.append("Porządek chronologiczny naruszony")
        return wykonane("rejestr_sprawy_weryfikuj",
                        {"teczka": teczka.name, "liczba_wpisow": len(wpisy),
                         "prawidlowy": not zastrzezenia,
                         "zastrzezenia": zastrzezenia})
