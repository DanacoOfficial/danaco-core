# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Test rzeczywisty rodziny zloz: skład dokumentów do teczki sprawy.

Wykonanie: python testy/test_zloz.py
Buduje serwer, zakłada teczkę sprawy (akta_zaloz), zapisuje ustalenia do Mapy
Sprawy, po czym wywołuje każde z 10 narzędzi rodziny zloz i sprawdza, że w
teczce powstał rzeczywisty, niezerowy plik dokumentu (DOCX; PDF dopuszczalnie
w łagodnej degradacji do DOCX przy braku programu składu).
Repertorium testowe w katalogu tymczasowym (DANACO_REPERTORIUM).
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

katalog_testowy = tempfile.mkdtemp(prefix="danaco-repertorium-zloz-")
os.environ["DANACO_REPERTORIUM"] = katalog_testowy

from serwer.modul_glowny.budowa_serwera import zbuduj_serwer  # noqa: E402
from serwer.modul_glowny.rejestr_narzedzi import REJESTR  # noqa: E402

OCZEKIWANE_NARZEDZIA = (
    "zloz_analize_prawna", "zloz_konspekt", "zloz_memorandum_sprawy",
    "zloz_odpis_karty_sprawy", "zloz_odpis_mapy_sprawy",
    "zloz_opracowania_sprawy", "zloz_opracowanie", "zloz_pismo_procesowe",
    "zloz_pismo_procesowe_pdf", "zloz_zarzadzenie",
)


def glowna() -> int:
    mcp = zbuduj_serwer()
    print(f"Serwer: {mcp.name}")
    print(f"Narzędzia zarejestrowane: {REJESTR.liczba()}")
    print(f"Rodziny: {REJESTR.rodziny()}")
    if REJESTR.niepowodzenia_rejestracji:
        print("Niepowodzenia rejestracji rodzin:")
        for wpis in REJESTR.niepowodzenia_rejestracji:
            print("  -", wpis.splitlines()[0])

    zarejestrowane_zloz = sorted(
        n for n, w in REJESTR.wpisy.items() if w.rodzina == "zloz")
    if tuple(zarejestrowane_zloz) != OCZEKIWANE_NARZEDZIA:
        print(f"[BLAD] rodzina zloz: {zarejestrowane_zloz}")
        return 1
    print(f"Rodzina zloz: {len(zarejestrowane_zloz)} narzędzi — komplet.")

    import anyio

    async def wywolaj(nazwa: str, **argumenty):
        wynik = await mcp.call_tool(nazwa, argumenty)
        tresc = wynik[0] if isinstance(wynik, tuple) else wynik
        blok = tresc[0]
        return json.loads(blok.text)

    async def przebieg():
        bledy = 0

        def plik_niezerowy(sciezka) -> bool:
            return bool(sciezka) and Path(sciezka).is_file() \
                and Path(sciezka).stat().st_size > 0

        def sprawdz_sklad(nazwa: str, odpowiedz: dict,
                          sciezki=None) -> None:
            """Sprawdza stan=wykonane oraz rzeczywisty niezerowy plik."""
            nonlocal bledy
            if odpowiedz.get("stan") != "wykonane":
                bledy += 1
                print(f"[BLAD] {nazwa}: stan={odpowiedz.get('stan')} "
                      f"| {str(odpowiedz.get('przyczyna'))[:200]}")
                return
            wynik = odpowiedz.get("wynik") or {}
            do_sprawdzenia = sciezki if sciezki is not None \
                else [wynik.get("sciezka")]
            braki = [s for s in do_sprawdzenia if not plik_niezerowy(s)]
            if braki:
                bledy += 1
                print(f"[BLAD] {nazwa}: brak niezerowego pliku: {braki}")
                return
            postacie = ", ".join(
                Path(s).suffix.lstrip(".") for s in do_sprawdzenia)
            degradacja = wynik.get("przyczyna_degradacji")
            print(f"[OK ] {nazwa}: plik(i) {postacie}"
                  + (" (łagodna degradacja do DOCX)" if degradacja else "")
                  + f" | {do_sprawdzenia[0]}")

        # Założenie teczki i zasilenie plików rejestrowych.
        zalozenie = await wywolaj("akta_zaloz", sygnatura="I C 123/2026",
                                  strona="Kowalski Jan")
        if zalozenie.get("stan") != "wykonane":
            print(f"[BLAD] akta_zaloz: {zalozenie}")
            return 1
        teczka = zalozenie["wynik"]["sciezka"]
        print(f"Teczka: {teczka}")

        await wywolaj("akta_zapisz_ustalenie", sprawa="00001",
                      sekcja="dokumenty",
                      tresc={"data": "2026-07-01", "rodzaj": "pozew",
                             "strona": "strona przeciwna",
                             "doreczenie": "2026-07-03", "karty": "1-12"})
        await wywolaj("akta_zapisz_ustalenie", sprawa="00001",
                      sekcja="chronologia",
                      tresc={"data": "2026-06-15",
                             "zdarzenie": "zawarcie umowy",
                             "pinpoint": "k. 5"})
        await wywolaj("akta_zapisz_ustalenie", sprawa="00001",
                      sekcja="twierdzenia",
                      tresc={"fakt": "brak zapłaty za fakturę",
                             "status": "sporne",
                             "dowody": ["wyciąg z rachunku, k. 8"]})
        await wywolaj("akta_zapisz_ustalenie", sprawa="00001",
                      sekcja="podstawy_prawne",
                      tresc={"norma": "art. 471 k.c.",
                             "metryka_temporalna": "stan na 2026-06-15",
                             "teza": "odpowiedzialność za niewykonanie "
                                     "zobowiązania"})

        # 1. zloz_odpis_karty_sprawy
        sprawdz_sklad("zloz_odpis_karty_sprawy",
                      await wywolaj("zloz_odpis_karty_sprawy", sprawa="00001"))

        # 2. zloz_odpis_mapy_sprawy
        sprawdz_sklad("zloz_odpis_mapy_sprawy",
                      await wywolaj("zloz_odpis_mapy_sprawy", sprawa="00001"))

        # 3. zloz_analize_prawna
        sprawdz_sklad("zloz_analize_prawna", await wywolaj(
            "zloz_analize_prawna", sprawa="00001",
            tresc={"wnioski": ["roszczenie o zapłatę zasadne"]}))

        # 4. zloz_memorandum_sprawy
        sprawdz_sklad("zloz_memorandum_sprawy", await wywolaj(
            "zloz_memorandum_sprawy", sprawa="00001",
            tresc={"stan": "rozprawa wyznaczona na 2026-09-01",
                   "scenariusze": [{"punkt": "przesłuchanie świadka",
                                    "warianty": [{"gdy": "świadek potwierdzi",
                                                  "tok": "wniosek o zamknięcie"}]}],
                   "rekomendacje": ["podtrzymać żądanie pozwu"]}))

        # 5. zloz_opracowanie
        sprawdz_sklad("zloz_opracowanie", await wywolaj(
            "zloz_opracowanie", sprawa="00001",
            tytul="Ocena ryzyka procesowego",
            bloki=[{"typ": "naglowek", "tekst": "1. Przedmiot oceny"},
                   {"typ": "akapit",
                    "tekst": "Ocena obejmuje ryzyko oddalenia powództwa."},
                   {"typ": "lista", "punkty": ["ryzyko dowodowe",
                                               "ryzyko kosztowe"]}]))

        # 6. zloz_konspekt
        sprawdz_sklad("zloz_konspekt", await wywolaj(
            "zloz_konspekt", sprawa="00001",
            konspekt={"rodzaj_pisma": "Pozew",
                      "organ": "Sąd Rejonowy w Warszawie",
                      "petitum": ["zasądzenie 48 000 zł z odsetkami"],
                      "rozdzialy": [{"tytul": "Stan faktyczny",
                                     "skrot": "umowa i brak zapłaty"}]}))

        # 7. zloz_zarzadzenie
        sprawdz_sklad("zloz_zarzadzenie", await wywolaj(
            "zloz_zarzadzenie", sprawa="00001",
            zarzadzenie={"oznaczenie_sprawy": {"sygnatura": "I C 123/2026",
                                               "organ": "Sąd Rejonowy"},
                         "wykaz_dokumentow": [{"numer": "1", "rodzaj": "pozew",
                                               "data_dokumentu": "2026-07-01",
                                               "data_doreczenia": "2026-07-03"}],
                         "kwalifikacja_biegu": {"postepowanie":
                                                "postępowanie upominawcze"},
                         "termin_reakcji": {"termin": "2026-07-17",
                                            "klauzula": "ZWYKŁA"},
                         "polecenia": ["przygotować projekt odpowiedzi"]}))

        # 8. zloz_opracowania_sprawy (pakiet czterech opracowań)
        pakiet = await wywolaj("zloz_opracowania_sprawy", sprawa="00001")
        sciezki_pakietu = [o.get("sciezka") for o in
                           (pakiet.get("wynik") or {}).get("opracowania", [])]
        sprawdz_sklad("zloz_opracowania_sprawy", pakiet,
                      sciezki=sciezki_pakietu or [None])

        tresc_pisma = {
            "profil": "pozew",
            "tytul": "POZEW O ZAPŁATĘ",
            "podtytul": "w postępowaniu upominawczym",
            "rola": "Powód",
            "odbiorca": {"sad": "Sąd Rejonowy dla Warszawy-Śródmieścia",
                         "wydzial": "I Wydział Cywilny",
                         "adres": "ul. Marszałkowska 82",
                         "kod_miasto": "00-517 Warszawa"},
            "strona_przeciwna": {"rola": "Pozwany",
                                 "imie_nazwisko": "Jan Kowalski",
                                 "adres": "ul. Prosta 1",
                                 "kod_miasto": "00-001 Warszawa",
                                 "pesel": "80010112345"},
            "wprowadzenie": "Powód wnosi o zasądzenie należności głównej.",
            "petitum": ["zasądzenie od pozwanego 48 000 zł z odsetkami",
                        "zasądzenie kosztów procesu"],
            "uzasadnienie": [{"tytul": "Stan faktyczny",
                              "tresc": "Strony zawarły umowę sprzedaży."},
                             {"tytul": "Podstawa prawna",
                              "tresc": "Roszczenie opiera się na art. 471 k.c."}],
            "konkluzja": "Powództwo zasługuje na uwzględnienie w całości.",
            "zalaczniki": ["odpis pozwu", "faktura VAT"],
        }

        # 9. zloz_pismo_procesowe (DOCX; dwukrotnie — kontrola wersjonowania)
        pierwsze = await wywolaj("zloz_pismo_procesowe", sprawa="00001",
                                 pismo=tresc_pisma)
        sprawdz_sklad("zloz_pismo_procesowe", pierwsze)
        drugie = await wywolaj("zloz_pismo_procesowe", sprawa="00001",
                               pismo=tresc_pisma)
        sprawdz_sklad("zloz_pismo_procesowe (wersja 2)", drugie)
        w1 = (pierwsze.get("wynik") or {})
        w2 = (drugie.get("wynik") or {})
        if w1.get("wersja") == 1 and w2.get("wersja") == 2 \
                and plik_niezerowy(w1.get("sciezka")) \
                and w1.get("sciezka") != w2.get("sciezka"):
            print("[OK ] wersjonowanie pisma: v1 zachowana, v2 dopisana")
        else:
            bledy += 1
            print(f"[BLAD] wersjonowanie pisma: v{w1.get('wersja')} → "
                  f"v{w2.get('wersja')}")

        # 10. zloz_pismo_procesowe_pdf
        sprawdz_sklad("zloz_pismo_procesowe_pdf", await wywolaj(
            "zloz_pismo_procesowe_pdf", sprawa="00001", pismo=tresc_pisma))

        print(f"\nTeczka testowa: {teczka}")
        print(f"Repertorium testowe: {katalog_testowy}")
        return bledy

    bledy = anyio.run(przebieg)
    if bledy:
        print(f"\nWYNIK TESTU: NIEPOWODZENIE ({bledy} czynności)")
        return 1
    print("\nWYNIK TESTU: WYKONANY W CAŁOŚCI")
    return 0


if __name__ == "__main__":
    sys.exit(glowna())
