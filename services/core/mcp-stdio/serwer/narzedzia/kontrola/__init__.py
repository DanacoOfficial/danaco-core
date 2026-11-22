# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rodzina kontrola (1 narzędzie) — kontrole obligatoryjne.

Katalog kontroli (mapa nazw kanonicznych, sekcja 2.4): Dopuszczalność
postępowania · Terminy i koszty · Pokrycie dowodowe · Kompletność
i prekluzja · Pochodzenie źródeł prawa · Zgodność z konspektem ·
Poprawność zarzutów · Poprawność językowa · Spójność ustaleń ·
Wierność przywołań · Ocena zbiorcza.

Zgodnie z doktryną ról: kontrola Pokrycia dowodowego bada dyscyplinę
oferty dowodowej — brak dowodu nie czyni twierdzenia gołosłownym;
ciężar dowodu rozkłada prawo materialne, nie stan akt.
"""
from __future__ import annotations

import datetime as _dt
import re

from serwer.modul_glowny.kontrakt_odpowiedzi import (BladNarzedzia, narzedzie,
                                                     wykonane, zapowiedz)
from serwer.modul_glowny.otoczenie_sprawy import (odczytaj_json,
                                                  plik_rejestrowy,
                                                  teczka_sprawy)

ZWROTY_ASEKURACYJNE = (
    "wydaje się", "prawdopodobnie należałoby", "można by rozważyć",
    "być może", "trudno ocenić", "nie sposób wykluczyć, że być może",
    "wymaga weryfikacji przez", "należałoby ustalić", "do rozważenia",
)


def _wynik(kontrola: str, ustalenia: list[str],
           zastrzezenia: list[str]) -> dict:
    return {"kontrola": kontrola,
            "wynik": "pozytywny" if not zastrzezenia else "negatywny",
            "ustalenia": ustalenia, "zastrzezenia": zastrzezenia}


def zarejestruj(mcp) -> None:

    @narzedzie(mcp, rodzina="kontrola", tryb="odczyt",
               opis="Przeprowadzenie kontroli obligatoryjnej sprawy: nazwa "
                    "kontroli z katalogu; Ocena zbiorcza wykonuje komplet.")
    def kontrola_uruchom(sprawa: str, kontrola: str,
                         tekst_pisma: str = "") -> dict:
        teczka = teczka_sprawy(sprawa)
        karta = odczytaj_json(plik_rejestrowy(teczka, "karta.json"))
        mapa = odczytaj_json(plik_rejestrowy(teczka, "mapa.json"))

        def dopuszczalnosc() -> dict:
            ustalenia, zastrzezenia = [], []
            if karta.get("status") != "aktywna":
                zastrzezenia.append(f"Sprawa w statusie {karta.get('status')}")
            if not karta.get("linia_procesowa"):
                zastrzezenia.append("Brak wskazania linii procesowej "
                                    "(zarządzenie etapu pierwszego)")
            else:
                ustalenia.append(f"Linia procesowa: {karta['linia_procesowa']}")
            if not karta.get("tryb_interakcji"):
                zastrzezenia.append("Brak uzgodnienia trybu interakcji")
            return _wynik("Dopuszczalność postępowania", ustalenia,
                          zastrzezenia)

        def terminy_koszty() -> dict:
            ustalenia, zastrzezenia = [], []
            termin = karta.get("termin_reakcji")
            if termin:
                pozostalo = (_dt.date.fromisoformat(termin)
                             - _dt.date.today()).days
                ustalenia.append(f"Termin reakcji {termin} "
                                 f"(pozostało dni: {pozostalo})")
                if pozostalo < 0:
                    zastrzezenia.append("Termin reakcji upłynął")
                elif pozostalo <= 7 and not karta.get("klauzula_pilnosci"):
                    zastrzezenia.append("Termin do 7 dni bez klauzuli "
                                        "pilności")
            else:
                zastrzezenia.append("Brak zatwierdzonego terminu reakcji")
            return _wynik("Terminy i koszty", ustalenia, zastrzezenia)

        def pokrycie_dowodowe() -> dict:
            ustalenia, zastrzezenia = [], []
            twierdzenia = mapa.get("twierdzenia", [])
            powiazania = mapa.get("powiązania_dowodowe", [])
            powiazane = {p.get("twierdzenie") for p in powiazania
                         if isinstance(p, dict)}
            bez_oznaczenia = []
            for twierdzenie in twierdzenia:
                if not isinstance(twierdzenie, dict):
                    continue
                oznaczenie = twierdzenie.get("oferta_dowodowa")
                if (twierdzenie.get("tresc") not in powiazane
                        and oznaczenie not in ("zgłoszona", "odroczona",
                                               "dowód niewymagany",
                                               "ciężar po stronie przeciwnej")):
                    bez_oznaczenia.append(twierdzenie.get("tresc", "")[:80])
            ustalenia.append(f"Twierdzeń: {len(twierdzenia)}, powiązań "
                             f"dowodowych: {len(powiazania)}")
            if bez_oznaczenia:
                zastrzezenia.append(
                    "Twierdzenia bez oznaczenia oferty dowodowej "
                    f"({len(bez_oznaczenia)}): " + "; ".join(bez_oznaczenia))
            ustalenia.append("Reguła doktrynalna: brak dowodu nie czyni "
                             "twierdzenia gołosłownym; kontrola bada "
                             "dyscyplinę oferty dowodowej")
            return _wynik("Pokrycie dowodowe", ustalenia, zastrzezenia)

        def kompletnosc_prekluzja() -> dict:
            ustalenia, zastrzezenia = [], []
            odroczone = [t for t in mapa.get("twierdzenia", [])
                         if isinstance(t, dict)
                         and t.get("oferta_dowodowa") == "odroczona"]
            if odroczone:
                ustalenia.append(f"Materiał świadomie odroczony: "
                                 f"{len(odroczone)} pozycji — wykaz podlega "
                                 "przedłożeniu Operatorowi")
            wnioski = mapa.get("wnioski_dowodowe", [])
            ustalenia.append(f"Wnioski dowodowe: {len(wnioski)}")
            return _wynik("Kompletność i prekluzja", ustalenia, zastrzezenia)

        def pochodzenie_zrodel() -> dict:
            ustalenia, zastrzezenia = [], []
            podstawy = mapa.get("podstawy_prawne", [])
            bez_prowenancji = [p for p in podstawy if isinstance(p, dict)
                               and p.get("zrodlo") != "DANACO LEX"]
            ustalenia.append(f"Podstaw prawnych: {len(podstawy)}")
            if bez_prowenancji:
                zastrzezenia.append(
                    f"Podstawy bez prowenancji DANACO LEX: "
                    f"{len(bez_prowenancji)} — do potwierdzenia przed "
                    "użyciem w piśmie")
            return _wynik("Pochodzenie źródeł prawa", ustalenia, zastrzezenia)

        def zgodnosc_z_konspektem() -> dict:
            ustalenia, zastrzezenia = [], []
            if not karta.get("budowa_konspektu"):
                ustalenia.append("Konspekt nieuzgodniony w torze — kontrola "
                                 "bezprzedmiotowa")
                return _wynik("Zgodność z konspektem", ustalenia, zastrzezenia)
            konspekty = list((teczka / "opracowania").glob("konspekt*"))
            if not konspekty:
                zastrzezenia.append("Uzgodniono konspekt, a w opracowaniach "
                                    "brak pliku konspektu")
            else:
                ustalenia.append(f"Konspekt: {konspekty[0].name}")
            return _wynik("Zgodność z konspektem", ustalenia, zastrzezenia)

        def poprawnosc_zarzutow() -> dict:
            ustalenia, zastrzezenia = [], []
            punkty = mapa.get("punkty_zaskarżenia", [])
            for punkt in punkty:
                if not isinstance(punkt, dict):
                    continue
                braki = [pole for pole in ("rozstrzygniecie", "podstawa",
                                           "wplyw")
                         if not punkt.get(pole)]
                if braki:
                    zastrzezenia.append(
                        f"Punkt zaskarżenia „{str(punkt)[:60]}”: brak pól "
                        f"{braki} (wymóg: zaskarżone rozstrzygnięcie, "
                        "naruszony przepis, wpływ uchybienia)")
            ustalenia.append(f"Punktów zaskarżenia: {len(punkty)}")
            return _wynik("Poprawność zarzutów", ustalenia, zastrzezenia)

        def poprawnosc_jezykowa() -> dict:
            ustalenia, zastrzezenia = [], []
            if not tekst_pisma:
                ustalenia.append("Brak tekstu pisma — kontrola wykonywana "
                                 "przy redakcji")
                return _wynik("Poprawność językowa", ustalenia, zastrzezenia)
            tekst = tekst_pisma.lower()
            for zwrot in ZWROTY_ASEKURACYJNE:
                for trafienie in re.finditer(re.escape(zwrot), tekst):
                    zastrzezenia.append(
                        f"Zwrot asekuracyjny: „{zwrot}” — rola twierdzi, "
                        "nie sugeruje")
                    break
            ustalenia.append(f"Zbadano {len(tekst_pisma)} znaków")
            return _wynik("Poprawność językowa", ustalenia, zastrzezenia)

        def spojnosc_ustalen() -> dict:
            ustalenia, zastrzezenia = [], []
            for wpis in mapa.get("sprzeczności", []):
                if isinstance(wpis, dict) and not wpis.get("rozstrzygniecie"):
                    zastrzezenia.append(
                        f"Sprzeczność bez rozstrzygnięcia: "
                        f"{wpis.get('opis', str(wpis))[:80]}")
            ustalenia.append(f"Sprzeczności odnotowanych: "
                             f"{len(mapa.get('sprzeczności', []))}")
            return _wynik("Spójność ustaleń", ustalenia, zastrzezenia)

        def wiernosc_przywolan() -> dict:
            import json as _json
            import os as _os
            import urllib.request as _url
            adres = _os.environ.get("DANACO_LEX_API", "").rstrip("/")
            if not adres:
                # Kształt spójny z pozostałymi kontrolami (pozytywny/negatywny),
                # aby niedostępność LEX była WIDOCZNA w Ocenie zbiorczej jako
                # zastrzeżenie, a nie znikała cicho przy filtrze „negatywny".
                return _wynik("Wierność przywołań", [], [
                    "Kontrola niewykonana — DANACO LEX niedostępny "
                    "(brak DANACO_LEX_API); wierności przywołań nie "
                    "potwierdzono. Wymaga włączenia LEX przed użyciem pisma."])
            ustalenia, zastrzezenia = [], []
            przywolania = [p for p in mapa.get("podstawy_prawne", [])
                           if isinstance(p, dict) and p.get("sygnatura")
                           and p.get("teza")]
            ustalenia.append(f"Przywołań orzeczniczych do zbadania: "
                             f"{len(przywolania)}")
            naglowki = {"Content-Type": "application/json"}
            znak = _os.environ.get("DANACO_LEX_TOKEN", "")
            if znak:                     # ten sam nagłówek co rodzina lex
                naglowki["X-Danaco-Lex-Token"] = znak
            for przywolanie in przywolania:
                zadanie = _url.Request(
                    f"{adres}/wiernosc",
                    data=_json.dumps({"sygnatura": przywolanie["sygnatura"],
                                      "teza": przywolanie["teza"]}).encode(),
                    headers=naglowki,
                    method="POST")
                try:
                    with _url.urlopen(zadanie, timeout=60) as odpowiedz:
                        wynik = _json.loads(odpowiedz.read().decode())
                except Exception as blad:
                    zastrzezenia.append(
                        f"{przywolanie['sygnatura']}: badanie nieukończone "
                        f"({blad})")
                    continue
                stan = str(wynik.get("status") or wynik.get("ocena")
                           or wynik.get("wynik") or "").upper()
                # Biała lista: ustaleniem jest wyłącznie WIERNY (dosłowne
                # potwierdzenie przytoczenia w źródle). Każdy inny status
                # (PARAFRAZA, SLABY, NACIAGANY, NIE_ZNALEZIONO, BRAK_*) —
                # zastrzeżenie; przywołanie wymaga poprawy albo usunięcia.
                if stan == "WIERNY":
                    ustalenia.append(
                        f"{przywolanie['sygnatura']}: WIERNY "
                        f"(przytoczenie potwierdzone dosłownie w źródle)")
                else:
                    zastrzezenia.append(
                        f"{przywolanie['sygnatura']}: {stan or wynik} — "
                        f"przytoczenie niepotwierdzone dosłownie w źródle")
            return _wynik("Wierność przywołań", ustalenia, zastrzezenia)

        katalog = {
            "Dopuszczalność postępowania": dopuszczalnosc,
            "Terminy i koszty": terminy_koszty,
            "Pokrycie dowodowe": pokrycie_dowodowe,
            "Kompletność i prekluzja": kompletnosc_prekluzja,
            "Pochodzenie źródeł prawa": pochodzenie_zrodel,
            "Zgodność z konspektem": zgodnosc_z_konspektem,
            "Poprawność zarzutów": poprawnosc_zarzutow,
            "Poprawność językowa": poprawnosc_jezykowa,
            "Spójność ustaleń": spojnosc_ustalen,
            "Wierność przywołań": wiernosc_przywolan,
        }
        if kontrola == "Ocena zbiorcza":
            wyniki = [wykonawca() for wykonawca in katalog.values()]
            negatywne = [w["kontrola"] for w in wyniki
                         if w["wynik"] == "negatywny"]
            return wykonane("kontrola_uruchom", {
                "teczka": teczka.name, "kontrola": "Ocena zbiorcza",
                "wynik": "pozytywny" if not negatywne else "negatywny",
                "kontrole_negatywne": negatywne, "wyniki": wyniki})
        if kontrola not in katalog:
            raise BladNarzedzia(f"Kontrola spoza katalogu: {kontrola}. "
                                f"Katalog: {', '.join(katalog)} · "
                                "Ocena zbiorcza")
        return wykonane("kontrola_uruchom",
                        {"teczka": teczka.name, **katalog[kontrola]()})
