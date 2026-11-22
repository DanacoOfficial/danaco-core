# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Test uruchomieniowy serwera: budowa, rejestr narzędzi, przebieg teczki.

Wykonanie: python testy/test_uruchomieniowy_serwera.py
Buduje serwer, wypisuje stan rejestracji rodzin, po czym wykonuje rzeczywisty
przebieg: założenie teczki → wpis toru → ustalenie do Mapy → wpisy rejestrowe
→ weryfikacja Rejestru → Repertorium i Dziennik Korespondencji.
Repertorium testowe w katalogu tymczasowym (DANACO_REPERTORIUM).
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

katalog_testowy = tempfile.mkdtemp(prefix="danaco-repertorium-")
os.environ["DANACO_REPERTORIUM"] = katalog_testowy

from serwer.modul_glowny.budowa_serwera import zbuduj_serwer  # noqa: E402
from serwer.modul_glowny.rejestr_narzedzi import REJESTR  # noqa: E402


def glowna() -> int:
    mcp = zbuduj_serwer()
    print(f"Serwer: {mcp.name}")
    print(f"Narzędzia zarejestrowane: {REJESTR.liczba()}")
    print(f"Rodziny: {REJESTR.rodziny()}")
    if REJESTR.niepowodzenia_rejestracji:
        print("Niepowodzenia rejestracji rodzin:")
        for wpis in REJESTR.niepowodzenia_rejestracji:
            print("  -", wpis.splitlines()[0])

    # Rzeczywisty przebieg narzędzi rodziny akta/rejestr/repertorium/dziennik.
    from serwer.narzedzia import akta, dziennik, rejestr, repertorium  # noqa

    # Funkcje opakowane są zarejestrowane w FastMCP; dla testu wywołujemy
    # je przez rejestr narzędzi FastMCP (rzeczywista ścieżka wywołania).
    import anyio

    async def wywolaj(nazwa: str, **argumenty):
        wynik = await mcp.call_tool(nazwa, argumenty)
        tresc = wynik[0] if isinstance(wynik, tuple) else wynik
        # FastMCP zwraca listę bloków treści; treść JSON w pierwszym bloku.
        blok = tresc[0]
        return json.loads(blok.text)

    async def przebieg():
        bledy = 0

        def sprawdz(opis: str, odpowiedz: dict, stan: str = "wykonane",
                    warunek: bool = True):
            nonlocal bledy
            rzeczywisty = odpowiedz.get("stan")
            dobry = rzeczywisty == stan and warunek
            znak = "OK " if dobry else "BLAD"
            if not dobry:
                bledy += 1
            szczegol = ("" if dobry else
                        f" | stan={rzeczywisty} "
                        f"{str(odpowiedz.get('przyczyna') or odpowiedz.get('wynik'))[:180]}")
            print(f"[{znak}] {opis}{szczegol}")
            return odpowiedz

        o = await wywolaj("srodowisko")
        sprawdz("srodowisko (69 narzędzi, 14 rodzin)", o,
                warunek=o["wynik"]["narzedzia_lacznie"] == 69
                and len(o["wynik"]["rodziny"]) == 14)
        zalozenie = sprawdz("akta_zaloz (numer 00001, 5 podfolderów)",
                            await wywolaj(
            "akta_zaloz", sygnatura="I C 123/2026", strona="Kowalski Jan"))
        sprawdz("akta_zaloz — wartości",
                zalozenie,
                warunek=zalozenie["wynik"]["id"] == "00001"
                and len(zalozenie["wynik"]["podfoldery"]) == 5
                and zalozenie["wynik"]["teczka"]
                == "00001_I-C-123-2026_Kowalski-Jan")
        teczka = zalozenie["wynik"]["teczka"]
        tor = await wywolaj("akta_tor", sprawa="00001",
                uzgodnienia={"tryb_interakcji": "pelna-kontrola",
                             "linia_procesowa": "I", "sad_probny": True,
                             "udzial_partnera": True,
                             "zakres_weryfikacji": "pełna",
                             "budowa_konspektu": True,
                             "zakres_analizy": "pełne-akta"})
        sprawdz("akta_tor (Karta: linia I, sąd próbny)", tor,
                warunek=tor["wynik"]["karta"]["linia_procesowa"] == "I"
                and tor["wynik"]["karta"]["sad_probny"] is True)
        zapis = await wywolaj(
            "akta_zapisz_ustalenie", sprawa="00001", sekcja="dokumenty",
            tresc={"numer": 1, "rodzaj": "pozew", "data": "2026-07-01",
                   "nadawca": "strona przeciwna", "plik": "pozew.pdf",
                   "rdzenność": "rdzenny"})
        sprawdz("akta_zapisz_ustalenie (Mapa wersja 1→2)", zapis,
                warunek=zapis["wynik"]["wersja"] == 2)
        odczyt = await wywolaj("akta_odczytaj_ustalenie", sprawa="00001",
                               sekcja="dokumenty")
        sprawdz("akta_odczytaj_ustalenie (zwraca zapisany dokument)", odczyt,
                warunek=isinstance(odczyt["wynik"]["tresc"], list)
                and odczyt["wynik"]["tresc"][0]["plik"] == "pozew.pdf")
        inw = await wywolaj("akta_inwentarz", sprawa="00001")
        sprawdz("akta_inwentarz (5 podfolderów w wykazie)", inw,
                warunek=set(inw["wynik"]["inwentarz"].keys()) ==
                {"akta", "pisma", "lex", "opracowania", "pliki-rej"})
        mapa_stanu = await wywolaj("akta_mapa_stanu", sprawa="00001")
        sprawdz("akta_mapa_stanu (linia I, dokumentów 1)", mapa_stanu,
                warunek=mapa_stanu["wynik"]["karta"]["linia_procesowa"] == "I"
                and mapa_stanu["wynik"]["mapa_dokumentow"] == 1)
        dopis = await wywolaj(
            "rejestr_sprawy_dopisz", sprawa="00001",
            czynnosc="Założenie teczki sprawy", wykonawca="sekretarz",
            wynik="Teczka założona z kompletem plików sprawy",
            narzedzia=["akta_zaloz"])
        sprawdz("rejestr_sprawy_dopisz (wpis nr 1)", dopis,
                warunek=dopis["wynik"]["wpis"]["nr"] == 1)
        przyrost = await wywolaj("rejestr_sprawy_przyrost", sprawa="00001",
                                 od_numeru=0)
        sprawdz("rejestr_sprawy_przyrost (1 wpis od numeru 0)", przyrost,
                warunek=przyrost["wynik"]["liczba"] == 1)
        wer = await wywolaj("rejestr_sprawy_weryfikuj", sprawa="00001")
        sprawdz("rejestr_sprawy_weryfikuj (prawidłowy)", wer,
                warunek=wer["wynik"]["prawidlowy"] is True)
        rep = await wywolaj(
            "repertorium_wpisz", id_sprawy="00001", sygnatura="I C 123/2026",
            strona="Kowalski Jan", rodzaj_wpisu="dekretacja",
            tresc="Nowa sprawa — dekretacja sygnatury")
        sprawdz("repertorium_wpisz (wpis nr 1)", rep,
                warunek=rep["wynik"]["wpis"]["nr"] == 1)
        dz = await wywolaj(
            "dziennik_korespondencji_wpisz", kierunek="wpływ",
            sygnatura="I C 123/2026", dokument="pozew.pdf",
            nadawca_odbiorca="Sąd Rejonowy")
        sprawdz("dziennik_korespondencji_wpisz (kierunek wpływ)", dz,
                warunek=dz["wynik"]["wpis"]["kierunek"] == "wpływ")

        # Rodzina terminy — asercje na wyliczone daty.
        tr = await wywolaj("terminy_rachunek", data_poczatkowa="2026-07-10",
                           liczba=14, jednostka="dni")
        sprawdz("terminy_rachunek (2026-07-10 +14 dni = 2026-07-24)", tr,
                warunek=tr["wynik"]["koniec_terminu"] == "2026-07-24")
        trr = await wywolaj("terminy_rachunek_rozszerzony", ogniwa=[
            {"czynnosc": "wniosek o uzasadnienie",
             "data_poczatkowa": "2026-07-10", "liczba": 7},
            {"czynnosc": "apelacja", "data_poczatkowa": "2026-07-24",
             "liczba": 2, "jednostka": "tygodnie"}])
        sprawdz("terminy_rachunek_rozszerzony (najbliższy koniec 2026-07-17)",
                trr, warunek=trr["wynik"]["najblizszy_koniec"][
                    "koniec_terminu"] == "2026-07-17")
        prz = await wywolaj("terminy_przedawnienie",
                            data_wymagalnosci="2024-03-15",
                            rodzaj_roszczenia="działalność gospodarcza")
        sprawdz("terminy_przedawnienie (3 lata, koniec roku = 2027-12-31)",
                prz, warunek=prz["wynik"]["data_przedawnienia"] == "2027-12-31")
        sd = await wywolaj("terminy_sposoby_doreczenia")
        sprawdz("terminy_sposoby_doreczenia (≥5 sposobów)", sd,
                warunek=len(sd["wynik"]["sposoby"]) >= 5)

        # Rodzina koszty — asercje na wyliczone kwoty i klasyfikacje.
        oc = await wywolaj("koszty_oplata_cywilna", wartosc_przedmiotu=48000,
                           rodzaj_pisma="pozew")
        sprawdz("koszty_oplata_cywilna (48 000 → 5% = 2400 zł)", oc,
                warunek=oc["wynik"]["oplata"] == 2400.0)
        wp = await wywolaj("koszty_wartosc_przedmiotu",
                           swiadczenie_miesieczne=1200.50,
                           rodzaj="powtarzające się")
        sprawdz("koszty_wartosc_przedmiotu (1200,50 × 12 = 14406 zł)", wp,
                warunek=wp["wynik"]["wartosc_przedmiotu"] == 14406.0)
        wr = await wywolaj("koszty_wlasciwosc_rzeczowa",
                           wartosc_przedmiotu=150000)
        sprawdz("koszty_wlasciwosc_rzeczowa (>100 tys. → sąd okręgowy)", wr,
                warunek=wr["wynik"]["sad"] == "sąd okręgowy")
        wm = await wywolaj("koszty_wlasciwosc_miejscowa",
                           rodzaj_roszczenia="umowa")
        sprawdz("koszty_wlasciwosc_miejscowa (umowa → art. 34 k.p.c.)", wm,
                warunek="34" in wm["wynik"]["podstawa"])
        od = await wywolaj("koszty_odsetki", kwota=10000,
                           data_od="2025-04-01", data_do="2025-10-01")
        sprawdz("koszty_odsetki (4 okresy stopy, suma > 0)", od,
                warunek=len(od["wynik"]["okresy"]) == 4
                and od["wynik"]["odsetki_lacznie"] > 0)
        oe = await wywolaj("koszty_oplata_egzekucyjna", wyegzekwowane=25000)
        sprawdz("koszty_oplata_egzekucyjna (25 000 → 10% = 2500 zł)", oe,
                warunek=oe["wynik"]["oplata"] == 2500.0)
        ws = await wywolaj("koszty_wpis_sadowoadministracyjny",
                           naleznosc=30000)
        sprawdz("koszty_wpis_sadowoadministracyjny (30 000 → 3% = 900 zł)",
                ws, warunek=ws["wynik"]["wpis"] == 900.0)
        gk = await wywolaj("koszty_grzywna_karna", liczba_stawek=100,
                           wysokosc_stawki=50)
        sprawdz("koszty_grzywna_karna (100 × 50 = 5000 zł)", gk,
                warunek=gk["wynik"]["grzywna"] == 5000.0)
        zw = await wywolaj("koszty_zwolnienie")
        sprawdz("koszty_zwolnienie (podstawa art. 102 u.k.s.c.)", zw,
                warunek="102" in zw["wynik"]["podstawa"])
        ds = await wywolaj("koszty_dopuszczalnosc_srodka", srodek="apelacja")
        sprawdz("koszty_dopuszczalnosc_srodka (apelacja — termin 2 tygodnie)",
                ds, warunek="2 tygodnie" in ds["wynik"]["termin"])

        # Rodziny sprawy, korelacje, graf, kontrola, dokument, lex.
        sp = await wywolaj("sprawy_powiazane", strona="Kowalski Jan")
        sprawdz("sprawy_powiazane (znajduje sprawę 00001)", sp,
                warunek=sp["wynik"]["liczba"] >= 1
                and any("00001" in s["teczka"] for s in sp["wynik"]["sprawy"]))
        sprz = await wywolaj(
            "akta_zapisz_ustalenie", sprawa="00001", sekcja="sprzeczności",
            tresc={"opis": "Data umowy w pozwie (2024-01-10) sprzeczna "
                            "z datą na fakturze (2024-02-01)"})
        sprawdz("akta_zapisz_ustalenie (sprzeczności zapisane)", sprz,
                warunek=sprz["wynik"]["sekcja"] == "sprzeczności")
        kn = await wywolaj("korelacje_niewiarygodnosc", sprawa="00001")
        sprawdz("korelacje_niewiarygodnosc (hipoteza ze sprzeczności)", kn,
                warunek=kn["wynik"]["nowe"] >= 1)
        gd = await wywolaj(
            "graf_dodaj_podgraf", sprawa="00001",
            wezly=[
                {"id": "N1", "rodzaj": "norma", "opis": "art. 471 k.c."},
                {"id": "P1", "rodzaj": "przesłanka",
                 "opis": "niewykonanie zobowiązania"},
                {"id": "F1", "rodzaj": "fakt", "opis": "brak zapłaty"},
                {"id": "D1", "rodzaj": "dowód", "opis": "wyciąg z rachunku"},
                {"id": "S1", "rodzaj": "skutek",
                 "opis": "odpowiedzialność odszkodowawcza"}],
            krawedzie=[
                {"od": "N1", "do": "P1", "rodzaj": "wymaga"},
                {"od": "P1", "do": "F1", "rodzaj": "wymaga"},
                {"od": "D1", "do": "F1", "rodzaj": "dowodzi"},
                {"od": "F1", "do": "S1", "rodzaj": "wspiera"}])
        sprawdz("graf_dodaj_podgraf (5 węzłów, 4 krawędzie)", gd,
                warunek=gd["wynik"]["wezlow"] == 5
                and gd["wynik"]["krawedzi"] == 4)
        gw = await wywolaj("graf_waliduj", sprawa="00001")
        sprawdz("graf_waliduj (prawidłowy, 1 droga norma→skutek)", gw,
                warunek=gw["wynik"]["prawidlowy"] is True
                and gw["wynik"]["drogi_norma_skutek"] == 1)
        gl = await wywolaj("graf_najsilniejsza_linia", sprawa="00001")
        sprawdz("graf_najsilniejsza_linia (siła 50 z domyślnych węzłów, "
                "droga N1→S1)", gl,
                warunek=gl["wynik"]["najsilniejsza"]["sila"] == 50.0
                and gl["wynik"]["najsilniejsza"]["droga"][0] == "N1"
                and gl["wynik"]["najsilniejsza"]["droga"][-1] == "S1")
        gs = await wywolaj("graf_najslabszy_skladnik", sprawa="00001")
        sprawdz("graf_najslabszy_skladnik (wynik jest listą)", gs,
                warunek=isinstance(gs["wynik"]["skladniki"], list))
        gn = await wywolaj("graf_normy_przecinajace", sprawa="00001")
        sprawdz("graf_normy_przecinajace (brak przecięć przy jednej normie)",
                gn, warunek=gn["wynik"]["przeciecia"] == [])
        gsp = await wywolaj("graf_sprzecznosci", sprawa="00001")
        sprawdz("graf_sprzecznosci (odczyt sekcji sprzeczności Mapy)", gsp,
                warunek=len(gsp["wynik"]["sprzecznosci_mapy"]) == 1)
        kd = await wywolaj("kontrola_uruchom", sprawa="00001",
                           kontrola="Dopuszczalność postępowania")
        sprawdz("kontrola_uruchom Dopuszczalność (pozytywna)", kd,
                warunek=kd["wynik"]["wynik"] == "pozytywny")
        koz = await wywolaj("kontrola_uruchom", sprawa="00001",
                            kontrola="Ocena zbiorcza")
        sprawdz("kontrola_uruchom Ocena zbiorcza (komplet 10 kontroli)", koz,
                warunek=len(koz["wynik"]["wyniki"]) == 10)
        dzd = await wywolaj("dokument_zdolnosci")
        sprawdz("dokument_zdolnosci (klucze składników obecne)", dzd,
                warunek="pdfplumber" in dzd["wynik"]
                and "soffice" in dzd["wynik"])
        ls = await wywolaj("lex_stan")
        sprawdz("lex_stan (zapowiedź bez API albo wykonane z API)", ls,
                stan=ls.get("stan"),
                warunek=ls.get("stan") in ("zapowiedz", "wykonane"))
        lsz = await wywolaj("lex_szukaj", zapytanie="przedawnienie")
        sprawdz("lex_szukaj (zapowiedź bez API albo wykonane z API)", lsz,
                stan=lsz.get("stan"),
                warunek=lsz.get("stan") in ("zapowiedz", "wykonane"))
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
