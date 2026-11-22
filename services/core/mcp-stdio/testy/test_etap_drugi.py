# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Test przebiegu etapu drugiego — linia I, czynność zamykająca, materiał
sądu próbnego, procedura redakcyjna (według diagramu) i wydanie dokumentów.

Warstwa serwerowa: treść merytoryczną czynności (Referaty) odtwarzają
stałe testu — destylaty zapisywane do Mapy Sprawy; test bada narzędziową
ścieżkę czynności I.1–I.6, kontrole właściwe, wersjonowanie pisma
(v1 → poprawka v2 → pliki finalne) oraz wpisy zamykające.

Wykonanie: python testy/test_etap_drugi.py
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

katalog_testowy = tempfile.mkdtemp(prefix="danaco-etap2-")
os.environ["DANACO_REPERTORIUM"] = katalog_testowy

from serwer.modul_glowny.budowa_serwera import zbuduj_serwer  # noqa: E402


def glowna() -> int:
    import anyio

    mcp = zbuduj_serwer()
    bledy = 0

    async def wywolaj(nazwa: str, **argumenty):
        wynik = await mcp.call_tool(nazwa, argumenty)
        blok = (wynik[0] if isinstance(wynik, tuple) else wynik)[0]
        return json.loads(blok.text)

    def sprawdz(opis: str, odpowiedz: dict, stan: str = "wykonane",
                warunek: bool = True):
        nonlocal bledy
        dobry = odpowiedz.get("stan") == stan and warunek
        print(f"[{'OK ' if dobry else 'BLAD'}] {opis}"
              + ("" if dobry else f" | {str(odpowiedz)[:220]}"))
        if not dobry:
            bledy += 1
        return odpowiedz

    async def przebieg():
        # Przygotowanie: teczka z zamkniętym torem (wynik etapu pierwszego).
        await wywolaj("akta_zaloz", sygnatura="I C 123/2026",
                      strona="Kowalski Jan")
        await wywolaj("akta_tor", sprawa="00001", uzgodnienia={
            "tryb_interakcji": "pelna-kontrola", "linia_procesowa": "I",
            "sad_probny": True, "udzial_partnera": True,
            "zakres_weryfikacji": "pełna", "udzial_detektywa": False,
            "budowa_konspektu": True, "zakres_analizy": "pełne-akta",
            "termin_reakcji": "2026-07-27", "klauzula_pilnosci": False})

        # I.1 — analiza akt: inwentaryzacja i klasyfikacja (destylat → Mapa).
        sprawdz("I.1: wykaz dokumentów → Mapa (dokumenty)", await wywolaj(
            "akta_zapisz_ustalenie", sprawa="00001", sekcja="dokumenty",
            tresc=[{"numer": 1, "rodzaj": "pozew", "data": "2026-06-01",
                    "nadawca": "Spółka ABC", "plik": "pozycja-01.pdf",
                    "rdzenność": "rdzenny"},
                   {"numer": 2, "rodzaj": "umowa", "data": "2024-01-10",
                    "nadawca": "strony", "plik": "pozycja-03.pdf",
                    "rdzenność": "rdzenny"}]))
        sprawdz("I.1: chronologia → Mapa", await wywolaj(
            "akta_zapisz_ustalenie", sprawa="00001", sekcja="chronologia",
            tresc=[{"data": "2024-01-10", "zdarzenie": "zawarcie umowy"},
                   {"data": "2024-03-15", "zdarzenie": "wymagalność"},
                   {"data": "2026-06-01", "zdarzenie": "pozew"}]))

        # I.2 — weryfikacja formalna strony przeciwnej (→ szanse procesowe).
        sprawdz("I.2: uchybienia → Mapa (szanse_procesowe)", await wywolaj(
            "akta_zapisz_ustalenie", sprawa="00001",
            sekcja="szanse_procesowe",
            tresc=[{"opis": "brak umocowania pełnomocnika przy pozwie",
                    "zrodlo": "I.2", "uzycie": "zarzut formalny"}]))
        sprawdz("I.2: kontrola Dopuszczalność", await wywolaj(
            "kontrola_uruchom", sprawa="00001",
            kontrola="Dopuszczalność postępowania"))

        # I.3 — wydobycie danych o znaczeniu procesowym.
        sprawdz("I.3: twierdzenia z ofertą dowodową → Mapa", await wywolaj(
            "akta_zapisz_ustalenie", sprawa="00001", sekcja="twierdzenia",
            tresc=[{"tresc": "pozwany nie zapłacił mimo wezwania",
                    "umiejscowienie": "pozycja-01.pdf s. 1",
                    "oferta_dowodowa": "zgłoszona"},
                   {"tresc": "umowa przewidywała termin 14 dni",
                    "umiejscowienie": "pozycja-03.pdf s. 1",
                    "oferta_dowodowa": "zgłoszona"}]))
        sprawdz("I.3: powiązania twierdzenie–dowód–karta akt", await wywolaj(
            "akta_zapisz_ustalenie", sprawa="00001",
            sekcja="powiązania_dowodowe",
            tresc=[{"twierdzenie": "pozwany nie zapłacił mimo wezwania",
                    "dowod": "wyciąg z rachunku", "karta_akt": "k. 5"}]))
        kontrola_pokrycia = await wywolaj(
            "kontrola_uruchom", sprawa="00001", kontrola="Pokrycie dowodowe")
        sprawdz("I.3: kontrola Pokrycie dowodowe — pozytywna",
                kontrola_pokrycia,
                warunek=kontrola_pokrycia["wynik"]["wynik"] == "pozytywny")

        # I.4 — krzyżowa weryfikacja (sprzeczności → hipotezy).
        sprawdz("I.4: sprzeczność z rozstrzygnięciem → Mapa", await wywolaj(
            "akta_zapisz_ustalenie", sprawa="00001", sekcja="sprzeczności",
            tresc={"opis": "data wezwania w pozwie niezgodna z załącznikiem",
                   "rozstrzygniecie": "przyjęto datę z załącznika (dokument "
                                      "źródłowy); rozbieżność do użycia "
                                      "przeciwko wiarygodności pozwu"}))
        sprawdz("I.4: korelacje_niewiarygodnosc", await wywolaj(
            "korelacje_niewiarygodnosc", sprawa="00001"))
        kontrola_spojnosci = await wywolaj(
            "kontrola_uruchom", sprawa="00001", kontrola="Spójność ustaleń")
        sprawdz("I.4: kontrola Spójność ustaleń — pozytywna",
                kontrola_spojnosci,
                warunek=kontrola_spojnosci["wynik"]["wynik"] == "pozytywny")

        # I.5 — analiza prawna (podstawy z prowenancją DANACO LEX).
        sprawdz("I.5: podstawy prawne → Mapa", await wywolaj(
            "akta_zapisz_ustalenie", sprawa="00001", sekcja="podstawy_prawne",
            tresc=[{"akt": "k.c.", "jednostka": "art. 471",
                    "teza": "odpowiedzialność za niewykonanie zobowiązania",
                    "zrodlo": "DANACO LEX"},
                   {"akt": "k.c.", "jednostka": "art. 481 § 2",
                    "teza": "odsetki za opóźnienie", "zrodlo": "DANACO LEX"}]))
        kontrola_zrodel = await wywolaj(
            "kontrola_uruchom", sprawa="00001",
            kontrola="Pochodzenie źródeł prawa")
        sprawdz("I.5: kontrola Pochodzenie źródeł — pozytywna",
                kontrola_zrodel,
                warunek=kontrola_zrodel["wynik"]["wynik"] == "pozytywny")

        # I.6 — strategia: graf sprawy + zasadnicza linia.
        sprawdz("I.6: graf_dodaj_podgraf", await wywolaj(
            "graf_dodaj_podgraf", sprawa="00001",
            wezly=[{"id": "N1", "rodzaj": "norma", "opis": "art. 471 k.c.",
                    "sila": 80},
                   {"id": "P1", "rodzaj": "przesłanka",
                    "opis": "niewykonanie zobowiązania", "sila": 75},
                   {"id": "F1", "rodzaj": "fakt",
                    "opis": "brak zapłaty w terminie", "sila": 85},
                   {"id": "D1", "rodzaj": "dowód",
                    "opis": "wyciąg z rachunku (k. 5)", "sila": 90},
                   {"id": "S1", "rodzaj": "skutek",
                    "opis": "zasądzenie 48 000 zł z odsetkami", "sila": 80}],
            krawedzie=[{"od": "N1", "do": "P1", "rodzaj": "wymaga"},
                       {"od": "P1", "do": "F1", "rodzaj": "wymaga"},
                       {"od": "D1", "do": "F1", "rodzaj": "dowodzi"},
                       {"od": "F1", "do": "S1", "rodzaj": "wspiera"}]))
        linia = await wywolaj("graf_najsilniejsza_linia", sprawa="00001")
        sprawdz("I.6: graf_najsilniejsza_linia", linia,
                warunek=linia["wynik"]["najsilniejsza"]["sila"] > 50)
        sprawdz("I.6: zasadnicza linia → Mapa", await wywolaj(
            "akta_zapisz_ustalenie", sprawa="00001",
            sekcja="zasadnicza_linia", dopisz=False,
            tresc={"opis": "odpowiedzialność kontraktowa (art. 471 k.c.)",
                   "postać_podstawowa": "N1→P1→F1(D1)→S1",
                   "zasób_argumentów": ["wezwanie bezskuteczne",
                                        "termin umowny 14 dni"],
                   "prognoza_wyniku": "korzystna",
                   "granice_ustępstw": "ugoda nie niżej 40 000 zł"}))

        # Czynność zamykająca — weryfikacja i kontra (materiał Partnera).
        najslabszy = await wywolaj("graf_najslabszy_skladnik", sprawa="00001")
        sprawdz("zamykająca: graf_najslabszy_skladnik (punkt nośny kontry)",
                najslabszy)
        ocena = await wywolaj("kontrola_uruchom", sprawa="00001",
                              kontrola="Ocena zbiorcza")
        negatywne = ocena["wynik"]["kontrole_negatywne"]
        sprawdz("zamykająca: Ocena zbiorcza (dopuszczalne negatywne: "
                "Zgodność z konspektem — konspekt później; Wierność "
                "przywołań — LEX niedostępny w teście, teraz WIDOCZNA)",
                ocena,
                warunek=all(n in ("Zgodność z konspektem", "Terminy i koszty",
                                  "Wierność przywołań") for n in negatywne)
                and "Wierność przywołań" in negatywne)

        # Materiał sądu próbnego (werdykt należy do modelu — tu: komplet
        # materiału posiedzenia z odczytu stanu).
        stan = await wywolaj("akta_mapa_stanu", sprawa="00001")
        sprawdz("sąd próbny: komplet materiału posiedzenia", stan,
                warunek=stan["wynik"]["zasadnicza_linia"]["opis"] is not None)
        sprawdz("sąd próbny: czynnik ryzyka z posiedzenia → Mapa",
                await wywolaj(
            "akta_zapisz_ustalenie", sprawa="00001", sekcja="czynniki_ryzyka",
            tresc={"opis": "kontra: możliwy zarzut przedawnienia części "
                            "odsetek", "zrodlo": "posiedzenie sądu próbnego"}))

        # Procedura redakcyjna wg diagramu: konspekt → weryfikacja →
        # pismo v1 → poprawka v2 → pliki finalne.
        konspekt = sprawdz("redakcja: zloz_konspekt (wersja robocza)",
                           await wywolaj(
            "zloz_konspekt", sprawa="00001",
            konspekt={"rodzaj_pisma": "odpowiedź na pozew",
                      "zakres": ["zarzut formalny umocowania",
                                 "merytorycznie: wykonanie zobowiązania"],
                      "material_odroczony": ["zeznania świadka N.N. — "
                                             "odroczone do rozprawy"],
                      "uprzedzenie_zarzutow": ["przedawnienie części "
                                               "odsetek — kontrargument "
                                               "z przerwania biegu"]}))
        kontrola_konspektu = await wywolaj(
            "kontrola_uruchom", sprawa="00001", kontrola="Zgodność z konspektem")
        sprawdz("redakcja: kontrola Zgodność z konspektem — pozytywna",
                kontrola_konspektu,
                warunek=kontrola_konspektu["wynik"]["wynik"] == "pozytywny")
        tresc_pisma = {
            "tytul": "Odpowiedź na pozew",
            "odbiorca": {"sad": "Sąd Rejonowy dla Warszawy-Śródmieścia",
                         "wydzial": "I Wydział Cywilny"},
            "strona_przeciwna": {"rola": "Powód", "imie_nazwisko": "Spółka ABC"},
            "petitum": ["oddalenie powództwa w całości",
                        "zasądzenie kosztów według norm przepisanych"],
            "uzasadnienie": [
                {"tytul": "Zarzut formalny",
                 "tresc": "Pozew dotknięty brakiem umocowania pełnomocnika."},
                {"tytul": "Merytorycznie",
                 "tresc": "Zobowiązanie wykonano w terminie umownym; "
                          "twierdzenia pozwu pozostają w sprzeczności "
                          "z treścią załączników."}]}
        pismo_v1 = sprawdz("redakcja: pismo robocze v1", await wywolaj(
            "zloz_pismo_procesowe", sprawa="00001", rodzaj="odpowiedz-na-pozew",
            pismo=tresc_pisma))
        sprawdz("redakcja: kontrola Poprawność językowa (tekst bez zwrotów "
                "asekuracyjnych)", await wywolaj(
            "kontrola_uruchom", sprawa="00001",
            kontrola="Poprawność językowa",
            tekst_pisma="Zobowiązanie wykonano w terminie. Powództwo "
                        "podlega oddaleniu w całości."))
        tresc_pisma_v2 = dict(tresc_pisma)
        tresc_pisma_v2["uzasadnienie"] = tresc_pisma["uzasadnienie"] + [
            {"tytul": "Termin umowny",
             "tresc": "Zobowiązanie wykonano w terminie umownym czternastu dni."}]
        pismo_v2 = sprawdz("redakcja: poprawka — pismo v2", await wywolaj(
            "zloz_pismo_procesowe", sprawa="00001", rodzaj="odpowiedz-na-pozew",
            pismo=tresc_pisma_v2))
        w1 = (pismo_v1.get("wynik") or {}).get("wersja")
        w2 = (pismo_v2.get("wynik") or {}).get("wersja")
        sprawdz("redakcja: wersjonowanie v1→v2 (poprzednia zachowana)",
                pismo_v2, warunek=w1 == 1 and w2 == 2)
        finalne = sprawdz("wydanie: pliki finalne (zloz_pismo_procesowe_pdf)",
                          await wywolaj(
            "zloz_pismo_procesowe_pdf", sprawa="00001",
            rodzaj="odpowiedz-na-pozew", pismo=tresc_pisma_v2))
        sprawdz("wydanie: komplet opracowań sprawy", await wywolaj(
            "zloz_opracowania_sprawy", sprawa="00001"))
        sprawdz("wydanie: Dziennik Korespondencji (wysyłka)", await wywolaj(
            "dziennik_korespondencji_wpisz", kierunek="wysyłka",
            sygnatura="I C 123/2026", dokument="odpowiedz-na-pozew (finalne)",
            nadawca_odbiorca="Sąd Rejonowy w Warszawie"))
        sprawdz("wydanie: wpis końcowy etapu drugiego", await wywolaj(
            "rejestr_sprawy_dopisz", sprawa="00001",
            czynnosc="Wydanie dokumentów — zakończenie etapu drugiego",
            wykonawca="senior-partner",
            wynik="Pakiet dokumentów wydany po dopuszczeniu Operatora",
            narzedzia=["zloz_pismo_procesowe_pdf", "zloz_opracowania_sprawy"]))
        weryfikacja = await wywolaj("rejestr_sprawy_weryfikuj", sprawa="00001")
        sprawdz("wydanie: Rejestr Sprawy prawidłowy", weryfikacja,
                warunek=weryfikacja["wynik"]["prawidlowy"])
        print(f"\nRepertorium testowe: {katalog_testowy}")

    anyio.run(przebieg)
    if bledy:
        print(f"\nWYNIK TESTU ETAPU DRUGIEGO: NIEPOWODZENIE ({bledy})")
        return 1
    print("\nWYNIK TESTU ETAPU DRUGIEGO: WYKONANY W CAŁOŚCI")
    return 0


if __name__ == "__main__":
    sys.exit(glowna())
