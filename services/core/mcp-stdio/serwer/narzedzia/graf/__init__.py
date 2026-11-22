# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rodzina graf (6 narzędzi) — graf sprawy: powiązania norma–przesłanka–
fakt–dowód–skutek w Mapie Sprawy (sekcja graf_sprawy w mapa.json).

Węzeł: {"id", "rodzaj": norma|przesłanka|fakt|dowód|skutek, "opis",
        "sila": 0–100 (opcjonalnie)}
Krawędź: {"od", "do", "rodzaj": wspiera|wymaga|dowodzi|sprzeczność}
Linia procesowa w grafie: droga norma → … → skutek.
"""
from __future__ import annotations

from serwer.modul_glowny.kontrakt_odpowiedzi import (BladNarzedzia, narzedzie,
                                                     wykonane)
from serwer.modul_glowny.otoczenie_sprawy import (odczytaj_json,
                                                  plik_rejestrowy,
                                                  teczka_sprawy, zapisz_json)

RODZAJE_WEZLOW = ("norma", "przesłanka", "fakt", "dowód", "skutek")
RODZAJE_KRAWEDZI = ("wspiera", "wymaga", "dowodzi", "sprzeczność")


def _graf(mapa: dict) -> dict:
    return mapa.setdefault("graf_sprawy", {"wezly": [], "krawedzie": []})


def _mapa(sprawa: str):
    teczka = teczka_sprawy(sprawa)
    sciezka = plik_rejestrowy(teczka, "mapa.json")
    return teczka, sciezka, odczytaj_json(sciezka)


def _sasiedzi(graf: dict) -> dict[str, list[str]]:
    nastepniki: dict[str, list[str]] = {}
    for krawedz in graf["krawedzie"]:
        if krawedz["rodzaj"] != "sprzeczność":
            nastepniki.setdefault(krawedz["od"], []).append(krawedz["do"])
    return nastepniki


def _drogi_norma_skutek(graf: dict) -> list[list[str]]:
    wezly = {w["id"]: w for w in graf["wezly"]}
    nastepniki = _sasiedzi(graf)
    drogi: list[list[str]] = []

    def przejdz(biezacy: str, droga: list[str]):
        if wezly.get(biezacy, {}).get("rodzaj") == "skutek":
            drogi.append(droga)
            return
        for nastepny in nastepniki.get(biezacy, []):
            if nastepny not in droga:
                przejdz(nastepny, droga + [nastepny])

    for wezel in graf["wezly"]:
        if wezel["rodzaj"] == "norma":
            przejdz(wezel["id"], [wezel["id"]])
    return drogi


def _sila_drogi(graf: dict, droga: list[str]) -> float:
    """Siła drogi: udział faktów z powiązanym dowodem oraz siła węzłów."""
    wezly = {w["id"]: w for w in graf["wezly"]}
    dowodzone = {k["do"] for k in graf["krawedzie"] if k["rodzaj"] == "dowodzi"}
    fakty = [w for w in droga if wezly[w]["rodzaj"] == "fakt"]
    pokrycie = (sum(1 for f in fakty if f in dowodzone) / len(fakty)
                if fakty else 1.0)
    sily = [wezly[w].get("sila", 50) for w in droga]
    return round(pokrycie * (sum(sily) / len(sily)), 1)


def zarejestruj(mcp) -> None:

    @narzedzie(mcp, rodzina="graf", tryb="zapis",
               opis="Dodanie podgrafu do grafu sprawy: węzły (norma, "
                    "przesłanka, fakt, dowód, skutek) i krawędzie.")
    def graf_dodaj_podgraf(sprawa: str, wezly: list[dict],
                           krawedzie: list[dict]) -> dict:
        for wezel in wezly:
            if wezel.get("rodzaj") not in RODZAJE_WEZLOW:
                raise BladNarzedzia(f"Rodzaj węzła spoza słownika: "
                                    f"{wezel.get('rodzaj')}")
        for krawedz in krawedzie:
            if krawedz.get("rodzaj") not in RODZAJE_KRAWEDZI:
                raise BladNarzedzia(f"Rodzaj krawędzi spoza słownika: "
                                    f"{krawedz.get('rodzaj')}")
        teczka, sciezka, mapa = _mapa(sprawa)
        graf = _graf(mapa)
        istniejace = {w["id"] for w in graf["wezly"]}
        for wezel in wezly:
            if wezel["id"] in istniejace:
                raise BladNarzedzia(f"Węzeł istnieje: {wezel['id']}")
            graf["wezly"].append(wezel)
            istniejace.add(wezel["id"])
        graf["krawedzie"].extend(krawedzie)
        mapa["wersja"] = int(mapa.get("wersja", 0)) + 1
        zapisz_json(sciezka, mapa)
        return wykonane("graf_dodaj_podgraf",
                        {"teczka": teczka.name,
                         "wezlow": len(graf["wezly"]),
                         "krawedzi": len(graf["krawedzie"])})

    @narzedzie(mcp, rodzina="graf", tryb="odczyt",
               opis="Walidacja grafu sprawy: krawędzie do istniejących "
                    "węzłów, obecność dróg norma→skutek, fakty bez dowodu.")
    def graf_waliduj(sprawa: str) -> dict:
        teczka, _, mapa = _mapa(sprawa)
        graf = _graf(mapa)
        znane = {w["id"] for w in graf["wezly"]}
        zastrzezenia = [
            f"Krawędź {k['od']}→{k['do']}: nieznany węzeł"
            for k in graf["krawedzie"]
            if k["od"] not in znane or k["do"] not in znane]
        dowodzone = {k["do"] for k in graf["krawedzie"]
                     if k["rodzaj"] == "dowodzi"}
        fakty_bez_dowodu = [w["id"] for w in graf["wezly"]
                            if w["rodzaj"] == "fakt" and w["id"] not in dowodzone]
        drogi = _drogi_norma_skutek(graf)
        return wykonane("graf_waliduj", {
            "teczka": teczka.name, "wezlow": len(graf["wezly"]),
            "krawedzi": len(graf["krawedzie"]),
            "prawidlowy": not zastrzezenia, "zastrzezenia": zastrzezenia,
            "drogi_norma_skutek": len(drogi),
            "fakty_bez_dowodu": fakty_bez_dowodu,
            "uwaga_doktrynalna": "fakt bez dowodu nie jest gołosłowny — "
                                 "wskazanie służy dyscyplinie oferty "
                                 "dowodowej, nie wykluczeniu twierdzenia"})

    @narzedzie(mcp, rodzina="graf", tryb="odczyt",
               opis="Najsilniejsza linia w grafie sprawy: droga norma→skutek "
                    "o najwyższej sile (pokrycie dowodowe × siła węzłów).")
    def graf_najsilniejsza_linia(sprawa: str) -> dict:
        teczka, _, mapa = _mapa(sprawa)
        graf = _graf(mapa)
        drogi = _drogi_norma_skutek(graf)
        if not drogi:
            raise BladNarzedzia("Graf nie zawiera drogi norma→skutek")
        ocenione = sorted(
            ({"droga": d, "sila": _sila_drogi(graf, d)} for d in drogi),
            key=lambda w: -w["sila"])
        return wykonane("graf_najsilniejsza_linia",
                        {"teczka": teczka.name,
                         "najsilniejsza": ocenione[0],
                         "pozostale": ocenione[1:5]})

    @narzedzie(mcp, rodzina="graf", tryb="odczyt",
               opis="Najsłabszy składnik grafu: fakty bez dowodu, przesłanki "
                    "bez faktu, węzły o najniższej sile.")
    def graf_najslabszy_skladnik(sprawa: str) -> dict:
        teczka, _, mapa = _mapa(sprawa)
        graf = _graf(mapa)
        wezly = {w["id"]: w for w in graf["wezly"]}
        dowodzone = {k["do"] for k in graf["krawedzie"]
                     if k["rodzaj"] == "dowodzi"}
        wspierane = {k["do"] for k in graf["krawedzie"]
                     if k["rodzaj"] in ("wspiera", "dowodzi")}
        slabe = []
        for wezel in graf["wezly"]:
            powody = []
            if wezel["rodzaj"] == "fakt" and wezel["id"] not in dowodzone:
                powody.append("fakt bez powiązanego dowodu")
            if wezel["rodzaj"] == "przesłanka" and wezel["id"] not in wspierane:
                powody.append("przesłanka bez wspierającego faktu")
            if wezel.get("sila", 50) < 30:
                powody.append(f"niska siła ({wezel.get('sila')})")
            if powody:
                slabe.append({"id": wezel["id"], "rodzaj": wezel["rodzaj"],
                              "opis": wezel.get("opis", ""),
                              "powody": powody})
        return wykonane("graf_najslabszy_skladnik",
                        {"teczka": teczka.name, "liczba": len(slabe),
                         "skladniki": slabe})

    @narzedzie(mcp, rodzina="graf", tryb="odczyt",
               opis="Normy przecinające się: normy, których drogi dzielą "
                    "wspólne fakty (zbieg podstaw).")
    def graf_normy_przecinajace(sprawa: str) -> dict:
        teczka, _, mapa = _mapa(sprawa)
        graf = _graf(mapa)
        wezly = {w["id"]: w for w in graf["wezly"]}
        drogi = _drogi_norma_skutek(graf)
        fakty_normy: dict[str, set[str]] = {}
        for droga in drogi:
            norma = droga[0]
            fakty = {w for w in droga if wezly[w]["rodzaj"] == "fakt"}
            fakty_normy.setdefault(norma, set()).update(fakty)
        przeciecia = []
        normy = sorted(fakty_normy)
        for i, pierwsza in enumerate(normy):
            for druga in normy[i + 1:]:
                wspolne = fakty_normy[pierwsza] & fakty_normy[druga]
                if wspolne:
                    przeciecia.append({"normy": [pierwsza, druga],
                                       "wspolne_fakty": sorted(wspolne)})
        return wykonane("graf_normy_przecinajace",
                        {"teczka": teczka.name, "przeciecia": przeciecia})

    @narzedzie(mcp, rodzina="graf", tryb="odczyt",
               opis="Sprzeczności w grafie sprawy: krawędzie sprzeczności "
                    "wraz z węzłami i wpisami sekcji sprzeczności Mapy.")
    def graf_sprzecznosci(sprawa: str) -> dict:
        teczka, _, mapa = _mapa(sprawa)
        graf = _graf(mapa)
        wezly = {w["id"]: w for w in graf["wezly"]}
        pary = [{"od": {"id": k["od"], **wezly.get(k["od"], {})},
                 "do": {"id": k["do"], **wezly.get(k["do"], {})}}
                for k in graf["krawedzie"] if k["rodzaj"] == "sprzeczność"]
        return wykonane("graf_sprzecznosci",
                        {"teczka": teczka.name, "pary_w_grafie": pary,
                         "sprzecznosci_mapy": mapa.get("sprzeczności", [])})
