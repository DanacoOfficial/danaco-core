#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Ustalenie właściwości rzeczowej i miejscowej sądu oraz dopuszczalności
środka procesowego.

Warstwa wstępna: może wstrzymać bieg sprawy, zanim rozpocznie się analiza
merytoryczna — bezcelowe jest analizowanie zarzutów, gdy pismo kieruje się do
niewłaściwego sądu. Wynik jest ustaleniem narzędzia, nie oszacowaniem.

Port z warstwy procedury generacji 29.06 (danaco_proc). Nazewnictwo oczyszczone:
identyfikator ``rezim`` -> ``rodzaj_postepowania``; ``profil`` -> ``rodzaj_pisma``.
Próg wartości rejonowy/okręgowy pochodzi z konfiguracji (nie zaszyty na sztywno).
"""
from __future__ import annotations

from typing import Optional

from . import konfiguracja as kfg
from .odpowiedz import BladDomenowy

# Szczeble sądów jako nazwane stałe (bez numerków-jako-uchwytów).
SAD_REJONOWY = "sąd rejonowy"
SAD_OKREGOWY = "sąd okręgowy"
SAD_APELACYJNY = "sąd apelacyjny"
SAD_NAJWYZSZY = "Sąd Najwyższy"
SAD_REJONOWY_ALBO_OKREGOWY = "sąd rejonowy albo okręgowy (zależnie od czynu)"
SAD_OKREGOWY_ALBO_APELACYJNY = "sąd okręgowy albo apelacyjny (zależnie od sądu I instancji)"
WSA = "wojewódzki sąd administracyjny"
NSA = "Naczelny Sąd Administracyjny"
ORGAN_ODWOLAWCZY = "organ odwoławczy (II instancji)"
NIEUSTALONY = "nieustalony"

PEWNOSC_WYSOKA = "wysoka"
PEWNOSC_SREDNIA = "średnia"
PEWNOSC_NISKA = "niska"


def wlasciwosc_rzeczowa(
    rodzaj_postepowania: str,
    rodzaj_pisma: str,
    wartosc_przedmiotu_pln: Optional[float] = None,
    kwalifikacja_czynu: Optional[str] = None,
    rodzaj_sprawy: Optional[str] = None,
) -> dict:
    """Ustala szczebel sądu właściwego rzeczowo.

    Args:
        rodzaj_postepowania: 'cywilny' | 'karny' | 'administracyjny' |
                             'pracowniczy' | 'ubezpieczeniowy' | 'podatkowy'.
        rodzaj_pisma: rodzaj pisma (pozew, apelacja, skarga_do_wsa, ...).
        wartosc_przedmiotu_pln: wartość przedmiotu sporu (istotna w cywilnym).
        kwalifikacja_czynu: kwalifikacja prawnokarna (rozstrzyga w karnym).
        rodzaj_sprawy: opis dla spraw szczególnych (rozwód, ubezwłasnowolnienie).
    """
    rp = (rodzaj_postepowania or "").lower().strip()
    pismo = (rodzaj_pisma or "").lower().strip()

    if rp == "administracyjny" or rp == "podatkowy":
        if pismo in ("skarga_do_wsa", "skarga_wsa", "skarga"):
            return {"szczebel": WSA, "podstawa_prawna": "art. 13 § 2 PPSA",
                    "uzasadnienie": "Skarga na decyzję organu kieruje się do "
                    "wojewódzkiego sądu administracyjnego właściwego dla siedziby "
                    "organu.", "pewnosc": PEWNOSC_WYSOKA}
        if pismo == "skarga_kasacyjna":
            return {"szczebel": NSA, "podstawa_prawna": "art. 173 PPSA",
                    "uzasadnienie": "Skarga kasacyjna od orzeczenia wojewódzkiego "
                    "sądu administracyjnego — Naczelny Sąd Administracyjny.",
                    "pewnosc": PEWNOSC_WYSOKA}
        if pismo == "odwolanie":
            return {"szczebel": ORGAN_ODWOLAWCZY, "podstawa_prawna": "art. 127 KPA",
                    "uzasadnienie": "Odwołanie składa się do organu odwoławczego za "
                    "pośrednictwem organu I instancji.", "pewnosc": PEWNOSC_WYSOKA}

    if rp == "karny":
        if pismo == "apelacja":
            return {"szczebel": SAD_OKREGOWY_ALBO_APELACYJNY,
                    "podstawa_prawna": "art. 437 § 1 KPK",
                    "uzasadnienie": "Apelacja w sprawie karnej: od wyroku sądu "
                    "rejonowego — do okręgowego; od wyroku okręgowego — do "
                    "apelacyjnego. Wymagane wskazanie sądu I instancji.",
                    "pewnosc": PEWNOSC_SREDNIA}
        if pismo == "skarga_kasacyjna":
            return {"szczebel": SAD_NAJWYZSZY, "podstawa_prawna": "art. 519 KPK",
                    "uzasadnienie": "Kasacja w sprawie karnej — Sąd Najwyższy.",
                    "pewnosc": PEWNOSC_WYSOKA}
        if kwalifikacja_czynu and any(
                a in kwalifikacja_czynu for a in
                ("art. 148", "art. 156", "art. 197 § 3", "art. 197 § 4")):
            return {"szczebel": SAD_OKREGOWY, "podstawa_prawna": "art. 25 § 1 pkt 2 KPK",
                    "uzasadnienie": f"Sąd okręgowy właściwy rzeczowo dla czynu: "
                    f"{kwalifikacja_czynu}.", "pewnosc": PEWNOSC_WYSOKA}
        return {"szczebel": SAD_REJONOWY, "podstawa_prawna": "art. 24 § 1 KPK",
                "uzasadnienie": "Sąd rejonowy orzeka w I instancji w sprawach o "
                "przestępstwa, z wyjątkiem zastrzeżonych ustawą do właściwości "
                "innego sądu.",
                "pewnosc": PEWNOSC_SREDNIA if not kwalifikacja_czynu else PEWNOSC_WYSOKA}

    if rp in ("cywilny", "pracowniczy", "ubezpieczeniowy"):
        if pismo == "apelacja":
            return {"szczebel": SAD_OKREGOWY_ALBO_APELACYJNY,
                    "podstawa_prawna": "art. 367 KPC",
                    "uzasadnienie": "Apelacja cywilna: od wyroku sądu rejonowego — "
                    "do okręgowego; od wyroku okręgowego — do apelacyjnego. "
                    "Wymagane wskazanie sądu I instancji.", "pewnosc": PEWNOSC_SREDNIA}
        if pismo == "skarga_kasacyjna":
            return {"szczebel": SAD_NAJWYZSZY, "podstawa_prawna": "art. 398(1) KPC",
                    "uzasadnienie": "Skarga kasacyjna cywilna — Sąd Najwyższy. "
                    "Sprawdź dopuszczalność (wartość zaskarżenia, charakter sprawy).",
                    "pewnosc": PEWNOSC_WYSOKA}
        if pismo in ("pozew", "odpowiedz_na_pozew", "sprzeciw"):
            if rodzaj_sprawy and any(s in rodzaj_sprawy.lower() for s in (
                    "rozwód", "separacja", "ubezwłasnowolnienie", "prawa autorskie",
                    "unieważnienie małżeństwa", "pochodzenie dziecka")):
                return {"szczebel": SAD_OKREGOWY,
                        "podstawa_prawna": "art. 17 pkt 1, 2, 4 KPC",
                        "uzasadnienie": f"Sąd okręgowy właściwy z mocy ustawy dla "
                        f"sprawy: {rodzaj_sprawy}.", "pewnosc": PEWNOSC_WYSOKA}
            prog = kfg.PROG_WLASCIWOSCI_REJONOWY_OKREGOWY_PLN
            if wartosc_przedmiotu_pln is not None:
                if wartosc_przedmiotu_pln > prog:
                    return {"szczebel": SAD_OKREGOWY,
                            "podstawa_prawna": "art. 17 pkt 4 KPC",
                            "uzasadnienie": f"Wartość przedmiotu sporu "
                            f"{wartosc_przedmiotu_pln:.2f} zł przekracza próg "
                            f"{prog:.0f} zł — właściwość sądu okręgowego.",
                            "pewnosc": PEWNOSC_WYSOKA}
                return {"szczebel": SAD_REJONOWY, "podstawa_prawna": "art. 16 KPC",
                        "uzasadnienie": f"Wartość przedmiotu sporu "
                        f"{wartosc_przedmiotu_pln:.2f} zł nie przekracza progu "
                        f"{prog:.0f} zł — właściwość sądu rejonowego.",
                        "pewnosc": PEWNOSC_WYSOKA}
            return {"szczebel": NIEUSTALONY, "podstawa_prawna": "art. 16–17 KPC",
                    "uzasadnienie": "Brak wartości przedmiotu sporu — nie można "
                    "ustalić właściwości rzeczowej. Wymagane uzupełnienie danych.",
                    "pewnosc": PEWNOSC_NISKA}

    return {"szczebel": NIEUSTALONY, "podstawa_prawna": "",
            "uzasadnienie": f"Rodzaj postępowania '{rp}' i rodzaj pisma '{pismo}' — "
            f"brak reguły w bazie. Ustalenie wymaga czynności prowadzącego sprawę.",
            "pewnosc": PEWNOSC_NISKA}


def wlasciwosc_miejscowa(
    rodzaj_postepowania: str,
    rodzaj_pisma: str,
    miejsce_zamieszkania_pozwanego: Optional[str] = None,
    miejsce_zdarzenia: Optional[str] = None,
    miejsce_wykonania_umowy: Optional[str] = None,
    miejsce_polozenia_nieruchomosci: Optional[str] = None,
    siedziba_organu: Optional[str] = None,
    wlasciwosc_wylaczna: Optional[bool] = None,
    umowa_prorogacyjna: Optional[str] = None,
) -> dict:
    """Ustala miejscowość siedziby sądu właściwego miejscowo.

    Kryteria nazwane (bez numerków-jako-uchwytów): umowna, wyłączna, ogólna,
    przemienna oraz siedziba organu.
    """
    rp = (rodzaj_postepowania or "").lower().strip()

    if umowa_prorogacyjna:
        return {"kryterium": "umowna", "miejscowosc": umowa_prorogacyjna,
                "podstawa_prawna": "art. 46 KPC",
                "uzasadnienie": f"Strony zawarły umowę o właściwość sądu w "
                f"{umowa_prorogacyjna}.", "pewnosc": PEWNOSC_WYSOKA}

    if wlasciwosc_wylaczna and miejsce_polozenia_nieruchomosci:
        return {"kryterium": "wyłączna", "miejscowosc": miejsce_polozenia_nieruchomosci,
                "podstawa_prawna": "art. 38 KPC",
                "uzasadnienie": "Powództwo o prawa do nieruchomości — sąd właściwy "
                "dla miejsca jej położenia (właściwość wyłączna, nie do obejścia "
                "umową).", "pewnosc": PEWNOSC_WYSOKA}

    if rp in ("administracyjny", "podatkowy"):
        if siedziba_organu:
            return {"kryterium": "siedziba organu", "miejscowosc": siedziba_organu,
                    "podstawa_prawna": "art. 13 § 2 PPSA",
                    "uzasadnienie": f"Wojewódzki sąd administracyjny właściwy dla "
                    f"siedziby organu wydającego decyzję ({siedziba_organu}).",
                    "pewnosc": PEWNOSC_WYSOKA}
        return {"kryterium": "siedziba organu", "miejscowosc": NIEUSTALONY,
                "podstawa_prawna": "art. 13 § 2 PPSA",
                "uzasadnienie": "Brak siedziby organu — wymagane uzupełnienie danych.",
                "pewnosc": PEWNOSC_NISKA}

    if rp == "karny":
        if miejsce_zdarzenia:
            return {"kryterium": "miejsce popełnienia czynu",
                    "miejscowosc": miejsce_zdarzenia, "podstawa_prawna": "art. 31 § 1 KPK",
                    "uzasadnienie": f"Sprawę karną rozpoznaje sąd, w którego okręgu "
                    f"popełniono przestępstwo ({miejsce_zdarzenia}).",
                    "pewnosc": PEWNOSC_WYSOKA}
        if miejsce_zamieszkania_pozwanego:
            return {"kryterium": "miejsce zamieszkania oskarżonego",
                    "miejscowosc": miejsce_zamieszkania_pozwanego,
                    "podstawa_prawna": "art. 31 § 2 KPK",
                    "uzasadnienie": "Gdy nie można ustalić miejsca popełnienia czynu "
                    "— sąd według miejsca zamieszkania oskarżonego.",
                    "pewnosc": PEWNOSC_SREDNIA}

    if rp in ("cywilny", "pracowniczy", "ubezpieczeniowy"):
        kandydaci: list[dict] = []
        if miejsce_zamieszkania_pozwanego:
            kandydaci.append({"kryterium": "ogólna (miejsce zamieszkania pozwanego)",
                              "miejscowosc": miejsce_zamieszkania_pozwanego,
                              "podstawa_prawna": "art. 27 § 1 KPC",
                              "uzasadnienie": "Powództwo wytacza się przed sąd, w "
                              "którego okręgu pozwany ma miejsce zamieszkania."})
        if miejsce_wykonania_umowy:
            kandydaci.append({"kryterium": "przemienna (miejsce wykonania umowy)",
                              "miejscowosc": miejsce_wykonania_umowy,
                              "podstawa_prawna": "art. 34 KPC",
                              "uzasadnienie": "Powództwo o zawarcie, ustalenie, "
                              "wykonanie, rozwiązanie lub unieważnienie umowy oraz o "
                              "odszkodowanie z tytułu jej niewykonania — przed sąd "
                              "miejsca jej wykonania."})
        if miejsce_zdarzenia:
            kandydaci.append({"kryterium": "przemienna (miejsce zdarzenia — czyn "
                              "niedozwolony)", "miejscowosc": miejsce_zdarzenia,
                              "podstawa_prawna": "art. 35 KPC",
                              "uzasadnienie": "Powództwo o roszczenie z czynu "
                              "niedozwolonego — przed sąd, w którego okręgu nastąpiło "
                              "zdarzenie wywołujące szkodę."})
        if not kandydaci:
            return {"kryterium": NIEUSTALONY, "miejscowosc": NIEUSTALONY,
                    "podstawa_prawna": "art. 27 KPC",
                    "uzasadnienie": "Brak miejsca zamieszkania pozwanego, zdarzenia "
                    "ani wykonania umowy — wymagane uzupełnienie danych.",
                    "pewnosc": PEWNOSC_NISKA}
        glowny = dict(kandydaci[0])
        glowny["pewnosc"] = PEWNOSC_WYSOKA
        if len(kandydaci) > 1:
            glowny["alternatywy"] = kandydaci[1:]
            glowny["uzasadnienie"] += (f" Powód ma wybór między właściwością ogólną "
                                       f"a przemienną ({len(kandydaci)} opcji).")
        return glowny

    return {"kryterium": NIEUSTALONY, "miejscowosc": NIEUSTALONY, "podstawa_prawna": "",
            "uzasadnienie": f"Rodzaj postępowania '{rp}' — brak reguły właściwości "
            f"miejscowej w bazie.", "pewnosc": PEWNOSC_NISKA}


# Rodzaj pisma -> rodzaje postępowania, w których jest dopuszczalny.
DOPUSZCZALNOSC_SRODKA = {
    "pozew": {"cywilny", "pracowniczy", "ubezpieczeniowy"},
    "apelacja": {"cywilny", "karny", "administracyjny", "pracowniczy",
                 "ubezpieczeniowy", "podatkowy"},
    "zazalenie": {"cywilny", "karny", "administracyjny", "pracowniczy"},
    "skarga_kasacyjna": {"cywilny", "karny", "administracyjny", "podatkowy"},
    "skarga_do_wsa": {"administracyjny", "podatkowy"},
    "odpowiedz_na_pozew": {"cywilny", "pracowniczy", "ubezpieczeniowy"},
    "sprzeciw": {"cywilny", "karny", "pracowniczy"},
    "wniosek": {"cywilny", "karny", "administracyjny", "podatkowy",
                "pracowniczy", "ubezpieczeniowy"},
    "odwolanie": {"administracyjny", "podatkowy", "ubezpieczeniowy"},
    "subsydiarny_akt_oskarzenia": {"karny"},
    "oswiadczenie": {"cywilny", "karny", "administracyjny", "podatkowy",
                     "pracowniczy", "ubezpieczeniowy"},
}


def dopuszczalnosc_srodka(rodzaj_pisma: str, rodzaj_postepowania: str) -> dict:
    """Sprawdza dopuszczalność rodzaju pisma w danym rodzaju postępowania.

    Returns:
        dict: {dopuszczalny: bool, przeszkody: [ {kod, opis} ]}.
        Pusta lista przeszkód oznacza dopuszczalność.
    """
    pismo = (rodzaj_pisma or "").lower().strip()
    rp = (rodzaj_postepowania or "").lower().strip()

    if pismo not in DOPUSZCZALNOSC_SRODKA:
        return {"dopuszczalny": False, "przeszkody": [{
            "kod": "pismo_nieznane",
            "opis": f"Rodzaj pisma '{pismo}' nie istnieje w katalogu.",
        }]}
    dozwolone = DOPUSZCZALNOSC_SRODKA[pismo]
    if rp not in dozwolone:
        return {"dopuszczalny": False, "przeszkody": [{
            "kod": "pismo_niedopuszczalne",
            "opis": f"Rodzaj pisma '{pismo}' nie jest dopuszczalny w postępowaniu "
                    f"'{rp}'. Dozwolone: {sorted(dozwolone)}.",
        }]}
    return {"dopuszczalny": True, "przeszkody": []}
