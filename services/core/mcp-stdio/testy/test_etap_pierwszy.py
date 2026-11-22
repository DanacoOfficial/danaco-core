# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Test przebiegu etapu pierwszego — czynności wstępne i kancelaryjne.

Odtwarza narzędziami serwera pełny przebieg bloków 1–6 na sprawie testowej:
wytworzenie pliku łączonego wpływu (3 pozycje z różnych spraw) → podział
na osobne pliki → rozpoznanie rodzaju → sumy kontrolne → założenie teczek
→ zapis pozycji do akt → dekretacja (Repertorium) → Dziennik Korespondencji
→ rachunek terminu i klauzula pilności → uzgodnienie toru (Karta Sprawy)
→ zarządzenie PDF na szablonie firmowym → wpisy biegu → kryteria ukończenia.

Okna decyzyjne Operatora są w tym teście rozstrzygane stałymi wyboru
(tor: linia I, tryb pełna kontrola, sąd próbny TAK) — warstwa styku
z Operatorem należy do wtyczki, nie do serwera.

Wykonanie: python testy/test_etap_pierwszy.py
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

katalog_testowy = tempfile.mkdtemp(prefix="danaco-etap1-")
os.environ["DANACO_REPERTORIUM"] = katalog_testowy

from serwer.modul_glowny.budowa_serwera import zbuduj_serwer  # noqa: E402


def wytworz_plik_laczony(katalog: Path) -> Path:
    """Wytworzenie testowego pliku łączonego wpływu (3 pozycje po 1 stronie)."""
    import pypdfium2

    tresci = [
        "WEZWANIE DO ZAPŁATY\nSąd Rejonowy w Warszawie\nSygn. akt I C 123/2026\n"
        "Wzywa się do zapłaty kwoty 48 000 zł.",
        "POSTANOWIENIE\nSąd Okręgowy w Krakowie\nSygn. akt II Ca 456/2026\n"
        "Sąd postanawia oddalić wniosek.",
        "POZEW O ZAPŁATĘ\nPowód: Spółka ABC\nPozwany: Jan Kowalski\n"
        "Wnoszę o zasądzenie 12 000 zł.",
    ]
    # Strony PDF z tekstem — przez python-docx nie da się złożyć PDF bez
    # składnika składu; wytwarzamy PDF bezpośrednio (pypdfium2 nie tworzy
    # treści tekstowej, więc treść osadzamy czcionką przez prosty zapis
    # strumienia PDF — wystarczający dla podziału i sum kontrolnych).
    czesci = []
    for tekst in tresci:
        linie = tekst.split("\n")
        zawartosc = "BT /F1 11 Tf 40 800 Td 14 TL " + "".join(
            f"({linia.encode('ascii', 'replace').decode()}) Tj T* "
            for linia in linie) + "ET"
        czesci.append(zawartosc)
    obiekty = ["<< /Type /Catalog /Pages 2 0 R >>",
               f"<< /Type /Pages /Kids [{' '.join(f'{3+i} 0 R' for i in range(3))}] /Count 3 >>"]
    for i, zawartosc in enumerate(czesci):
        obiekty.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                       f"/Contents {6+i} 0 R /Resources << /Font << /F1 9 0 R >> >> >>")
    for zawartosc in czesci:
        obiekty.append(f"<< /Length {len(zawartosc)} >>\nstream\n{zawartosc}\nendstream")
    obiekty.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    tresc = "%PDF-1.4\n"
    polozenia = []
    for numer, obiekt in enumerate(obiekty, start=1):
        polozenia.append(len(tresc.encode("latin-1")))
        tresc += f"{numer} 0 obj\n{obiekt}\nendobj\n"
    xref = len(tresc.encode("latin-1"))
    tresc += f"xref\n0 {len(obiekty)+1}\n0000000000 65535 f \n"
    for polozenie in polozenia:
        tresc += f"{polozenie:010d} 00000 n \n"
    tresc += (f"trailer\n<< /Size {len(obiekty)+1} /Root 1 0 R >>\n"
              f"startxref\n{xref}\n%%EOF")
    plik = katalog / "wplyw-laczony.pdf"
    plik.write_bytes(tresc.encode("latin-1"))
    # Walidacja zdatności pliku.
    dokument = pypdfium2.PdfDocument(str(plik))
    assert len(dokument) == 3, "plik łączony ma mieć 3 strony"
    dokument.close()
    return plik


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
              + ("" if dobry else f" | {str(odpowiedz)[:200]}"))
        if not dobry:
            bledy += 1
        return odpowiedz

    async def przebieg():
        podstawa = Path(katalog_testowy)

        # BLOK 1 — przyjęcie zgłoszenia (srodowisko) + wpływ.
        sprawdz("blok 1: srodowisko", await wywolaj("srodowisko"))
        wplyw = wytworz_plik_laczony(podstawa)
        print(f"      plik łączony wpływu: {wplyw.name} (3 pozycje)")

        # BLOK 2 — Sekretarz: podział wpływu (1 pozycja = 1 plik).
        podzial = sprawdz("blok 2a: dokument_podzial_wplywu", await wywolaj(
            "dokument_podzial_wplywu", sciezka=str(wplyw),
            pozycje=[{"od_strony": 1, "do_strony": 1, "nazwa": "pozycja-01"},
                     {"od_strony": 2, "do_strony": 2, "nazwa": "pozycja-02"},
                     {"od_strony": 3, "do_strony": 3, "nazwa": "pozycja-03"}],
            katalog_wynikowy=str(podstawa / "wplyw")))
        pozycje = podzial["wynik"]["pozycje"]
        sprawdz("blok 2a: 3 osobne pliki z sumami SHA-256", podzial,
                warunek=len(pozycje) == 3 and all(p["sha256"] for p in pozycje))

        # BLOK 2c — rozpoznanie rodzaju pozycji (warstwa tekstowa).
        rodzaj = await wywolaj("dokument_rozpoznaj_rodzaj",
                               sciezka=str(podstawa / "wplyw" / "pozycja-01.pdf"))
        sprawdz("blok 2c: dokument_rozpoznaj_rodzaj (pozycja-01)", rodzaj)

        # BLOK 2d — przydział: 2 sprawy nowe + 1 pozycja do sprawy pierwszej.
        pierwsza = sprawdz("blok 2d: akta_zaloz (sprawa 1)", await wywolaj(
            "akta_zaloz", sygnatura="I C 123/2026", strona="Kowalski Jan"))
        druga = sprawdz("blok 2d: akta_zaloz (sprawa 2)", await wywolaj(
            "akta_zaloz", sygnatura="II Ca 456/2026", strona="Nowak Anna"))
        sprawdz("blok 2d: sprawy_powiazane (Kowalski)", await wywolaj(
            "sprawy_powiazane", strona="Kowalski Jan"))

        # BLOK 2f — rejestracja: zapis pozycji w postaci niezmienionej do akt.
        import shutil
        for numer, (pozycja, teczka) in enumerate(
                [("pozycja-01", pierwsza), ("pozycja-03", pierwsza),
                 ("pozycja-02", druga)], start=1):
            zrodlo = podstawa / "wplyw" / f"{pozycja}.pdf"
            cel = (podstawa / "sprawy" / teczka["wynik"]["teczka"] / "akta"
                   / f"{pozycja}.pdf")
            shutil.copy2(zrodlo, cel)
        suma = await wywolaj("dokument_suma_kontrolna", sciezka=str(
            podstawa / "sprawy" / pierwsza["wynik"]["teczka"] / "akta"
            / "pozycja-01.pdf"))
        sprawdz("blok 2f: zapis w postaci niezmienionej + suma kontrolna",
                suma)
        inwentarz = await wywolaj("akta_inwentarz", sprawa="00001")
        sprawdz("blok 2f: inwentarz sprawy 1 (2 pozycje w aktach)",
                inwentarz,
                warunek=len(inwentarz["wynik"]["inwentarz"]["akta"]) == 2)

        # BLOK 4 — uzgodnienie toru (wybory Operatora jako stałe testu).
        sprawdz("blok 4: terminy_rachunek (klauzula pilności)", await wywolaj(
            "terminy_rachunek", data_poczatkowa="2026-07-10", liczba=14))
        sprawdz("blok 4: akta_tor (sprawa 1)", await wywolaj(
            "akta_tor", sprawa="00001", uzgodnienia={
                "tryb_interakcji": "pelna-kontrola", "linia_procesowa": "I",
                "sad_probny": True, "udzial_partnera": True,
                "zakres_weryfikacji": "pełna", "udzial_detektywa": False,
                "budowa_konspektu": True, "zakres_analizy": "pełne-akta",
                "termin_reakcji": "2026-07-27", "klauzula_pilnosci": False}))
        sprawdz("blok 4: akta_tor (sprawa 2)", await wywolaj(
            "akta_tor", sprawa="00002", uzgodnienia={
                "tryb_interakcji": "przyspieszony", "linia_procesowa": "II",
                "sad_probny": False, "udzial_partnera": True,
                "zakres_weryfikacji": "końcowa", "udzial_detektywa": False,
                "budowa_konspektu": False, "zakres_analizy": "pełne-akta",
                "termin_reakcji": "2026-07-20", "klauzula_pilnosci": True}))

        # BLOK 5 — dekretacja, Dziennik, plan realizacji, zarządzenia.
        for id_sprawy, sygnatura, strona in (
                ("00001", "I C 123/2026", "Kowalski Jan"),
                ("00002", "II Ca 456/2026", "Nowak Anna")):
            sprawdz(f"blok 5: repertorium_wpisz ({id_sprawy})", await wywolaj(
                "repertorium_wpisz", id_sprawy=id_sprawy, sygnatura=sygnatura,
                strona=strona, rodzaj_wpisu="dekretacja",
                tresc="Dekretacja nowej sygnatury — etap pierwszy"))
        sprawdz("blok 5: dziennik (wpływ poz. 1)", await wywolaj(
            "dziennik_korespondencji_wpisz", kierunek="wpływ",
            sygnatura="I C 123/2026", dokument="pozycja-01.pdf",
            nadawca_odbiorca="Sąd Rejonowy w Warszawie"))
        sprawdz("blok 5: dziennik (wpływ poz. 2)", await wywolaj(
            "dziennik_korespondencji_wpisz", kierunek="wpływ",
            sygnatura="II Ca 456/2026", dokument="pozycja-02.pdf",
            nadawca_odbiorca="Sąd Okręgowy w Krakowie"))
        zarzadzenie = sprawdz("blok 5: zloz_zarzadzenie (sprawa 1)",
                              await wywolaj(
            "zloz_zarzadzenie", sprawa="00001",
            zarzadzenie={
                "oznaczenie_sprawy": {"sygnatura": "I C 123/2026",
                                      "strony": "Kowalski Jan / Spółka ABC",
                                      "organ": "Sąd Rejonowy w Warszawie",
                                      "instancja": "pierwsza"},
                "wykaz_dokumentow": [
                    {"numer": "1", "rodzaj": "wezwanie do zapłaty",
                     "data_dokumentu": "2026-07-08",
                     "data_doreczenia": "2026-07-10"},
                    {"numer": "2", "rodzaj": "pozew o zapłatę",
                     "data_dokumentu": "2026-07-09",
                     "data_doreczenia": "2026-07-10"}],
                "analiza_wstepna": {"terminy": "termin reakcji 2026-07-27",
                                    "rodzaj_postepowania": "cywilne"},
                "kwalifikacja_biegu": {
                    "postepowanie": "Linia I — Postępowanie Główne",
                    "uzasadnienie": "pełna analiza sprawy od podstaw"},
                "termin_reakcji": {"termin": "2026-07-27",
                                   "klauzula": "bieg zwykły (powyżej 7 dni)"},
                "polecenia": ["analiza akt — trzy zakresy (I.1, I.3, I.4)",
                              "weryfikacja formalna strony przeciwnej (I.2)",
                              "analiza prawna (I.5)", "strategia (I.6)"]}))
        sciezka_zarzadzenia = (zarzadzenie.get("wynik") or {}).get("sciezka")
        sprawdz("blok 5: zarządzenie — rzeczywisty plik w opracowaniach",
                zarzadzenie,
                warunek=bool(sciezka_zarzadzenia)
                and Path(sciezka_zarzadzenia).is_file()
                and Path(sciezka_zarzadzenia).stat().st_size > 0)
        for id_sprawy, opis in (("00001", "pierwsza wg planu"),
                                ("00002", "druga wg planu")):
            sprawdz(f"blok 5/6: rejestr_sprawy_dopisz ({id_sprawy})",
                    await wywolaj(
                "rejestr_sprawy_dopisz", sprawa=id_sprawy,
                czynnosc="Zamknięcie etapu pierwszego — zarządzenie wydane",
                wykonawca="senior-partner",
                wynik=f"Plan realizacji: {opis}",
                narzedzia=["zloz_zarzadzenie", "repertorium_wpisz"]))

        # KRYTERIA UKOŃCZENIA ETAPU.
        stan_1 = await wywolaj("akta_mapa_stanu", sprawa="00001")
        karta_1 = stan_1["wynik"]["karta"]
        sprawdz("kryteria: tor zamknięty (sprawa 1)", stan_1,
                warunek=karta_1["linia_procesowa"] == "I"
                and karta_1["tryb_interakcji"] == "pelna-kontrola"
                and karta_1["termin_reakcji"] == "2026-07-27")
        weryfikacja = await wywolaj("rejestr_sprawy_weryfikuj", sprawa="00001")
        sprawdz("kryteria: Rejestr Sprawy prawidłowy", weryfikacja,
                warunek=weryfikacja["wynik"]["prawidlowy"])
        kontrola = await wywolaj("kontrola_uruchom", sprawa="00001",
                                 kontrola="Dopuszczalność postępowania")
        sprawdz("kryteria: kontrola Dopuszczalność — pozytywna", kontrola,
                warunek=kontrola["wynik"]["wynik"] == "pozytywny")
        print(f"\nRepertorium testowe: {katalog_testowy}")

    anyio.run(przebieg)
    if bledy:
        print(f"\nWYNIK TESTU ETAPU PIERWSZEGO: NIEPOWODZENIE ({bledy})")
        return 1
    print("\nWYNIK TESTU ETAPU PIERWSZEGO: WYKONANY W CAŁOŚCI")
    return 0


if __name__ == "__main__":
    sys.exit(glowna())
