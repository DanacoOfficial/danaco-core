# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Testy odporności — weryfikacja poprawek warsztatowych wobec kryteriów
odbioru: kontrola oznaczenia sprawy (path traversal), atomowość zapisu
plików rejestrowych oraz brak wycieku śladu błędu do klienta.

Wykonanie: python testy/test_odpornosc.py
Atomowość badana osobnym procesem przerywanym sygnałem (test_atomowosc_kill).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

bledy = 0


def sprawdz(opis: str, warunek: bool, szczegol: str = ""):
    global bledy
    print(f"[{'OK ' if warunek else 'BLAD'}] {opis}"
          + ("" if warunek else f" | {szczegol}"))
    if not warunek:
        bledy += 1


def test_path_traversal():
    """Kryterium 1: dowolne narzędzie z sprawa='../...' albo separatorem
    ścieżki zwraca BladNarzedzia (stan niepowodzenie), bez dostępu poza
    repertorium/sprawy/."""
    import anyio

    katalog = tempfile.mkdtemp(prefix="danaco-odpornosc-")
    os.environ["DANACO_REPERTORIUM"] = katalog
    # Plik-cel poza katalogiem spraw — próba wyjścia nie może go dosięgnąć.
    sekret = Path(katalog).parent / "sekret-poza-sprawami.txt"
    sekret.write_text("treść poza repertorium", encoding="utf-8")

    from serwer.modul_glowny.budowa_serwera import zbuduj_serwer
    mcp = zbuduj_serwer()

    async def wywolaj(nazwa, **arg):
        wynik = await mcp.call_tool(nazwa, arg)
        blok = (wynik[0] if isinstance(wynik, tuple) else wynik)[0]
        return json.loads(blok.text)

    async def przebieg():
        # Sprawa istnieje — żeby odróżnić „brak teczki" od odrzucenia wejścia.
        await wywolaj("akta_zaloz", sygnatura="I C 1/2026", strona="Kowalski")
        zlosliwe = [
            "../../../etc/passwd",
            "..\\..\\okno",
            "/etc/passwd",
            "~/.ssh/id_ed25519",
            "00001/../../../sekret-poza-sprawami",
            "\x00nul",
        ]
        for wejscie in zlosliwe:
            for narzedzie in ("akta_mapa_stanu", "akta_inwentarz",
                              "kontrola_uruchom"):
                arg = {"sprawa": wejscie}
                if narzedzie == "kontrola_uruchom":
                    arg["kontrola"] = "Dopuszczalność postępowania"
                o = await wywolaj(narzedzie, **arg)
                dobry = (o.get("stan") == "niepowodzenie"
                         and "niedozwolone znaki ścieżki" in
                         str(o.get("przyczyna", "")).lower()
                         or "brak teczki" in str(o.get("przyczyna", "")).lower())
                # Kryterium: NIE „wykonane" (czyli brak dostępu do pliku).
                sprawdz(f"traversal odrzucony: {narzedzie}({wejscie!r})",
                        o.get("stan") == "niepowodzenie", str(o)[:120])
        # Kontrola pozytywna: prawidłowe oznaczenia nadal działają.
        ok1 = await wywolaj("akta_mapa_stanu", sprawa="00001")
        sprawdz("prawidłowy numer 00001 działa",
                ok1.get("stan") == "wykonane")
        ok2 = await wywolaj("akta_mapa_stanu", sprawa="I C 1/2026")
        sprawdz("prawidłowa sygnatura z ukośnikiem działa (dopasowanie, "
                "nie budowa ścieżki)", ok2.get("stan") == "wykonane",
                str(ok2)[:120])

    anyio.run(przebieg)


def test_wyciek_sladu():
    """Kryterium 3: wymuszony błąd nieoczekiwany zwraca klientowi komunikat
    bez ścieżek systemowych i nazw klas Pythona."""
    from serwer.modul_glowny.kontrakt_odpowiedzi import narzedzie

    class AtrapaMcp:
        def tool(self, **_):
            return lambda f: f

    mcp = AtrapaMcp()

    @narzedzie(mcp, rodzina="proba", tryb="odczyt", opis="proba")
    def proba_bledu_nieoczekiwanego():
        return {"x": 1}["brak-klucza"]  # KeyError — błąd nieoczekiwany

    o = proba_bledu_nieoczekiwanego()
    przyczyna = str(o.get("przyczyna", ""))
    sprawdz("stan niepowodzenie", o.get("stan") == "niepowodzenie", str(o))
    sprawdz("komunikat bez śladu (brak 'Traceback')",
            "Traceback" not in przyczyna, przyczyna)
    sprawdz("komunikat bez ścieżek systemowych (brak '/' i ':\\\\')",
            "/" not in przyczyna and ":\\" not in przyczyna, przyczyna)
    sprawdz("komunikat bez nazw klas Pythona (brak 'KeyError', 'Error:')",
            "KeyError" not in przyczyna and "Error:" not in przyczyna,
            przyczyna)
    sprawdz("komunikat wskazuje dziennik serwera",
            "dzienniku serwera" in przyczyna, przyczyna)


def test_atomowosc_kill():
    """Kryterium 2: przerwanie procesu w trakcie zapisu nie uszkadza
    istniejącego pliku — po zabiciu procesu plik nadal zawiera prawidłowy,
    kompletny JSON sprzed zapisu (albo pełną nową treść)."""
    katalog = Path(tempfile.mkdtemp(prefix="danaco-atom-"))
    cel = katalog / "rejestr.json"
    pierwotny = {"wpisy": [{"nr": 1, "tresc": "stan pierwotny kompletny"}]}
    cel.write_text(json.dumps(pierwotny, ensure_ascii=False, indent=2),
                   encoding="utf-8")

    # Model produkcyjny: jeden wątek zapisuje plik danej sprawy. Podproces
    # w pętli nadpisuje plik dużą treścią przez zapisz_json; zabijamy go
    # sygnałem twardym w trakcie zapisu i sprawdzamy plik po każdym przerwaniu.
    import time
    skrypt = f'''
import sys, json
sys.path.insert(0, {str(Path(__file__).resolve().parent.parent)!r})
from serwer.modul_glowny.otoczenie_sprawy import zapisz_json
from pathlib import Path
cel = Path({str(cel)!r})
duze = {{"wpisy": [{{"nr": i, "tresc": "x"*2000}} for i in range(5000)]}}
print("gotow", flush=True)
while True:
    zapisz_json(cel, duze)
'''
    parsowalny = True
    for _ in range(8):
        proces = subprocess.Popen([sys.executable, "-c", skrypt],
                                  stdout=subprocess.PIPE)
        proces.stdout.readline()  # czekaj na „gotow"
        time.sleep(0.05)
        proces.kill()
        proces.wait()
        # Istniejący plik musi być ZAWSZE kompletny (podmiana atomowa).
        try:
            wczytany = json.loads(cel.read_text(encoding="utf-8"))
            parsowalny = isinstance(wczytany, dict) and "wpisy" in wczytany
        except Exception as blad:
            parsowalny = False
            print("   uszkodzenie:", blad)
        if not parsowalny:
            break
    sprawdz("plik rejestrowy zawsze kompletny po twardym przerwaniu zapisu",
            parsowalny)
    # Sierocone pliki tymczasowe z przerwań istnieją, ale następny prawidłowy
    # zapis je sprząta (samoczynne sprzątanie) i nie uszkadza pliku.
    from serwer.modul_glowny.otoczenie_sprawy import zapisz_json
    zapisz_json(cel, {"wpisy": [{"nr": 1, "tresc": "zapis domykający"}]})
    sieroty = list(katalog.glob(".rejestr.json.tmp-*"))
    odczyt = json.loads(cel.read_text(encoding="utf-8"))
    sprawdz("po prawidłowym zapisie: zero sierot tymczasowych i plik "
            "kompletny", len(sieroty) == 0 and odczyt["wpisy"][0]["nr"] == 1,
            str(sieroty))


if __name__ == "__main__":
    test_path_traversal()
    test_wyciek_sladu()
    test_atomowosc_kill()
    if bledy:
        print(f"\nWYNIK TESTU ODPORNOŚCI: NIEPOWODZENIE ({bledy})")
        sys.exit(1)
    print("\nWYNIK TESTU ODPORNOŚCI: WYKONANY W CAŁOŚCI")
