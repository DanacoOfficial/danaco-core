# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
ZŁOTY TEST PEŁNEGO TOKU — integracyjny dowód end-to-end
=======================================================

Odwzorowuje bieg obsługi sprawy na danych SYNTETYCZNYCH przez REALNE narzędzia
scalonego serwera Danaco Core LexAI Pro (zbudowane realną ścieżką rejestracji z
serwer/rdzen/budowa.py), a następnie egzekwuje niezmienniki architektury:

  (a) przyjęcie/rozpoznanie dokumentu wejściowego (dokument_rozpoznaj_rodzaj —
      bez OCR/tesseract; suma kontrolna pliku syntetycznego),
  (b) założenie teczki sprawy (akta_zaloz) + wpis do Repertorium + Dziennika
      Korespondencji,
  (c) zapis ustaleń do akt (akta_zapisz_ustalenie) + podgraf sprawy
      (graf_dodaj_podgraf),
  (d) rachunek terminu i opłaty (terminy_rachunek / koszty_*),
  (e) kontrole obligatoryjne nad sprawą (kontrola_uruchom),
  (f) wygenerowanie opracowania (zloz_konspekt).

NIEZMIENNIKI (asercje twarde):
  • nieusuwalność Rejestru Sprawy: łańcuch skrótów weryfikuje się; PRÓBA
    MODYFIKACJI wcześniejszego wpisu jest wykrywana (weryfikacja odrzuca),
  • rozdział ról: narzędzie rodziny zastrzeżonej (kontrola / rejestr / zloz) oraz
    każde RW jest niedostępne wątkowi powołanemu wg
    serwer/rdzen/uprawnienia_rol.dostepne_watkowi_powolanemu,
  • egzekucja dostępu zapisu w odpowiedzi: RW bez dostępu => BRAK_UPRAWNIEN_ZAPISU,
  • spójność odpowiedzi na każdym kroku (sukces {ok,dane,wersja}; błąd {ok,blad,wersja}),
  • brak fałszywego wyniku pozytywnego kontroli (brak danych => zwrot, nie skierowanie).

Baza lex.db może być nieobecna => krok LEX pomijamy warunkowo z jawnym powodem
(nie failujemy). Szablony firmowe mogą być niepełne => generator degraduje
łagodnie (odpowiedz niesie ostrzeżenie), test to toleruje.

Uruchomienie:  python -m pytest tests/zloty-test/test_zloty_tok.py -v
albo samodzielnie:  python tests/zloty-test/test_zloty_tok.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

import pytest

# Korzeń repozytorium na sys.path (redundantnie do conftest — by plik działał też
# uruchomiony samodzielnie `python tests/zloty-test/test_zloty_tok.py`).
_KORZEN = Path(__file__).resolve().parents[2]
if str(_KORZEN) not in sys.path:
    sys.path.insert(0, str(_KORZEN))
os.environ.setdefault("PYTHONUTF8", "1")
if not os.environ.get("DANACO_KANCELARIA_KATALOG"):
    os.environ["DANACO_KANCELARIA_KATALOG"] = tempfile.mkdtemp(prefix="danaco_kancelaria_zloty_")


# ═══════════════════════════════════════════════════════════════════════════
# Budowa serwera realną ścieżką rejestracji (kolektor narzędzi zamiast FastMCP)
# ═══════════════════════════════════════════════════════════════════════════
class _Kolektor:
    """Zastępnik FastMCP przechwytujący zarejestrowane, OPAKOWANE W ODPOWIEDŹ
    narzędzia — dokładnie te callable, które trafiłyby na FastMCP. Odwzorowuje
    kontrakt `mcp.tool(...)(fn)` używany w rdzeniu i rodzinach."""

    def __init__(self) -> None:
        self.narzedzia: dict = {}

    def tool(self, *args, name=None, description=None, annotations=None, **kwargs):
        def dekorator(fn):
            nazwa = name or getattr(fn, "__name__", None)
            assert nazwa, "narzędzie bez nazwy — kontrakt rejestracji naruszony"
            self.narzedzia[nazwa] = fn
            return fn
        return dekorator


def _zbuduj():
    """Buduje kontekst + rejestr + katalog narzędzi realną ścieżką budowy
    (serwer/rdzen/budowa). Zwraca (kolektor, kontekst)."""
    from serwer.rdzen import budowa
    from serwer.rdzen.kontekst import KontekstSerwera
    from serwer.rdzen.rejestr import RejestrNarzedzi

    kontekst = KontekstSerwera()
    kontekst.rejestr_narzedzi = RejestrNarzedzi()
    kol = _Kolektor()

    # rdzeń (narzędzie diagnostyczne `srodowisko`)
    budowa._zarejestruj_rdzen(kol, kontekst)
    # rodziny narzędzi (lex, akta, kontrole, terminy, koszty, dokumenty, generatory, ...)
    awarie = []
    for nazwa_mod, fn, blad_importu in budowa._moduly_rodzin():
        krotka = nazwa_mod.rsplit(".", 1)[-1]
        if blad_importu is not None:
            awarie.append({"rodzina": krotka, "opis": str(blad_importu)})
            continue
        if fn is None:
            continue
        try:
            budowa._wywolaj_zarejestruj(fn, kol, kontekst)
        except Exception as e:  # noqa: BLE001
            awarie.append({"rodzina": krotka, "opis": f"{type(e).__name__}: {e}"})
    kontekst._awarie_budowy = awarie
    return kol, kontekst


@pytest.fixture(scope="module")
def serwer():
    kol, kontekst = _zbuduj()
    return kol, kontekst


@pytest.fixture(scope="module")
def narz(serwer):
    return serwer[0].narzedzia


@pytest.fixture(scope="module")
def kontekst(serwer):
    return serwer[1]


@pytest.fixture()
def teczka():
    d = Path(tempfile.mkdtemp(prefix="danaco_zloty_sprawa_"))
    yield d
    import shutil
    shutil.rmtree(d, ignore_errors=True)


SYGNATURA = "II C 500/25"


# ═══════════════════════════════════════════════════════════════════════════
# Pomocnicy kontraktu odpowiedzi
# ═══════════════════════════════════════════════════════════════════════════
def _assert_odpowiedz(odp: dict, *, gdzie: str):
    """Egzekwuje wspólny kontrakt odpowiedzi niezależnie od wyniku."""
    assert isinstance(odp, dict), f"{gdzie}: odpowiedz nie jest słownikiem: {type(odp)}"
    assert "ok" in odp, f"{gdzie}: brak pola 'ok' w odpowiedzi"
    assert "wersja" in odp and str(odp["wersja"]), f"{gdzie}: brak/pusta 'wersja'"
    if odp["ok"]:
        assert "dane" in odp, f"{gdzie}: odpowiedz sukcesu bez 'dane'"
        assert "blad" not in odp, f"{gdzie}: odpowiedz sukcesu nie może nieść 'blad'"
    else:
        assert "blad" in odp, f"{gdzie}: odpowiedz błędu bez 'blad'"
        b = odp["blad"]
        assert isinstance(b, dict) and {"kod", "opis"} <= set(b), \
            f"{gdzie}: błąd bez kod/opis: {b}"


def _sukces(odp: dict, gdzie: str) -> dict:
    _assert_odpowiedz(odp, gdzie=gdzie)
    assert odp["ok"] is True, f"{gdzie}: oczekiwano sukcesu, jest: {odp.get('blad')}"
    return odp["dane"]


# ═══════════════════════════════════════════════════════════════════════════
# Budowa serwera — sanity
# ═══════════════════════════════════════════════════════════════════════════
def test_serwer_zbudowany_bez_awarii_rodzin(narz, kontekst):
    awarie = getattr(kontekst, "_awarie_budowy", [])
    assert not awarie, f"awarie rejestracji rodzin: {awarie}"
    # kluczowe narzędzia toku obecne w katalogu przechwyconym
    wymagane = {
        "akta_zaloz", "akta_zapisz_ustalenie", "graf_dodaj_podgraf",
        "rejestr_sprawy_weryfikuj", "repertorium_wpisz",
        "dziennik_korespondencji_wpisz", "kontrola_uruchom",
        "terminy_rachunek", "koszty_oplata_cywilna", "zloz_konspekt",
        "dokument_rozpoznaj_rodzaj", "dokument_suma_kontrolna",
    }
    brak = wymagane - set(narz)
    assert not brak, f"brak narzędzi toku w katalogu: {sorted(brak)}"
    # rejestr kontraktów niepusty i spójny z katalogiem przechwyconym
    assert len(kontekst.rejestr_narzedzi) >= len(wymagane)


# ═══════════════════════════════════════════════════════════════════════════
# (a) Przyjęcie / rozpoznanie dokumentu wejściowego
# ═══════════════════════════════════════════════════════════════════════════
def test_a_przyjecie_dokumentu(narz, teczka):
    tekst = (
        "POZEW\n"
        "Sąd Okręgowy w Warszawie\n"
        "Powód: Jan Kowalski\n"
        "Pozwany: ACME sp. z o.o.\n"
        "Wnoszę o zasądzenie od pozwanego kwoty 40 000 zł wraz z odsetkami.\n"
        "Uzasadnienie: strony łączyła umowa o dzieło...\n"
    )
    dane = _sukces(narz["dokument_rozpoznaj_rodzaj"](tekst),
                   "dokument_rozpoznaj_rodzaj")
    assert "rodzaj" in dane, f"brak pola 'rodzaj': {dane}"
    # Rozpoznanie rodzaju pisma ma być samoopisujące (pewnosc/sygnaly obecne).
    assert "pewnosc" in dane

    # Suma kontrolna syntetycznego pliku wpływu (prowenancja źródeł).
    plik = teczka / "wplyw_pozew.txt"
    plik.write_text(tekst, encoding="utf-8")
    dane_sha = _sukces(narz["dokument_suma_kontrolna"](str(plik)),
                       "dokument_suma_kontrolna")
    sha = dane_sha.get("sha256") or dane_sha.get("suma") or dane_sha.get("sha")
    assert isinstance(sha, str) and len(sha) == 64, f"suma kontrolna nietypowa: {dane_sha}"


# ═══════════════════════════════════════════════════════════════════════════
# (b) Założenie teczki + Repertorium + Dziennik Korespondencji
# ═══════════════════════════════════════════════════════════════════════════
def test_b_zalozenie_teczki_i_ksiegi(narz, teczka):
    dane = _sukces(
        narz["akta_zaloz"](str(teczka), SYGNATURA,
                           {"rodzaj_postepowania": "cywilny", "organ": "SO Warszawa",
                            "rola": "pełnomocnik powoda"}),
        "akta_zaloz")
    assert dane["sygnatura"] == SYGNATURA
    # Kontrakt folderów: stan i Rejestr Sprawy żyją w podfolderze rejestr/.
    assert (teczka / "rejestr" / ".danaco-stan").exists()
    assert (teczka / "rejestr" / ".danaco-rejestr").exists()
    # Pełny układ 5 podfolderów założony.
    for pod in ("akta", "pisma", "opracowania", "lex", "rejestr"):
        assert (teczka / pod).is_dir(), f"brak podfolderu kontraktu: {pod}"

    # Idempotencja: ponowne założenie tylko otwiera istniejącą teczkę.
    _sukces(narz["akta_zaloz"](str(teczka), SYGNATURA), "akta_zaloz(idempotent)")

    rep = _sukces(
        narz["repertorium_wpisz"](SYGNATURA, ["Jan Kowalski", "ACME sp. z o.o."],
                                  "zapłata z umowy o dzieło", "SO Warszawa", "2025-03-01"),
        "repertorium_wpisz")
    assert rep.get("sygnatura") == SYGNATURA and rep.get("skrot")

    dz = _sukces(
        narz["dziennik_korespondencji_wpisz"]("przychodzaca", SYGNATURA,
                                              "Jan Kowalski", "2025-03-01",
                                              "L.dz. 1/2025", "dekretacja: nowa sprawa"),
        "dziennik_korespondencji_wpisz")
    assert dz.get("kierunek") == "przychodzaca" and dz.get("skrot")

    # Kierunek spoza słownika => odpowiedz błędu (kontrakt negatywny).
    odp = narz["dziennik_korespondencji_wpisz"]("bok", SYGNATURA)
    _assert_odpowiedz(odp, gdzie="dziennik(zły kierunek)")
    assert odp["ok"] is False and odp["blad"]["kod"] == "DZIENNIK_WEJSCIE_NIEPOPRAWNE"


# ═══════════════════════════════════════════════════════════════════════════
# (c) Zapis ustaleń + podgraf sprawy
# ═══════════════════════════════════════════════════════════════════════════
def _przygotuj_sprawe(narz, teczka):
    narz["akta_zaloz"](str(teczka), SYGNATURA, {"rodzaj_postepowania": "cywilny"})


def test_c_ustalenia_i_podgraf(narz, teczka):
    _przygotuj_sprawe(narz, teczka)

    dane = _sukces(
        narz["akta_zapisz_ustalenie"](str(teczka), SYGNATURA, "fakty",
                                      [{"id": "F1", "tresc": "zawarcie umowy o dzieło",
                                        "karta_akt": "k. 5"}],
                                      "AnalizaAkt"),
        "akta_zapisz_ustalenie")
    assert dane["sekcja"] == "fakty"

    wezly = [
        {"id": "T1", "typ": "teza", "pewnosc": 0.8},
        {"id": "F1", "typ": "fakt", "pewnosc": 0.9, "karta_akt": "k. 5"},
        {"id": "D1", "typ": "dowod", "pewnosc": 0.85, "karta_akt": "k. 7"},
        {"id": "N1", "typ": "norma", "akt": "KC", "numer": "627"},
    ]
    krawedzie = [
        {"od": "F1", "do": "T1", "relacja": "udowadnia"},
        {"od": "D1", "do": "T1", "relacja": "udowadnia"},
        {"od": "T1", "do": "N1", "relacja": "wynika_z"},
    ]
    _sukces(narz["graf_dodaj_podgraf"](str(teczka), SYGNATURA, wezly, krawedzie),
            "graf_dodaj_podgraf")

    # Integralność grafu po zapisie — bez błędów wagi 'blad'.
    walid = _sukces(narz["graf_waliduj"](str(teczka), SYGNATURA), "graf_waliduj")
    assert walid.get("ok") is True, f"graf niespójny: {walid}"

    # Podgraf z węzłem złego typu => atomowe odrzucenie (odpowiedz błędu), stan grafu
    # nienaruszony (walidacja dalej ok).
    odp = narz["graf_dodaj_podgraf"](str(teczka), SYGNATURA,
                                     [{"id": "X1", "typ": "wymyslony_typ"}], [])
    _assert_odpowiedz(odp, gdzie="graf_dodaj_podgraf(zły typ)")
    assert odp["ok"] is False
    walid2 = _sukces(narz["graf_waliduj"](str(teczka), SYGNATURA), "graf_waliduj(po odrzuceniu)")
    assert walid2.get("ok") is True


# ═══════════════════════════════════════════════════════════════════════════
# (d) Rachunek terminu i opłaty
# ═══════════════════════════════════════════════════════════════════════════
def test_d_terminy_i_koszty(narz):
    dane_t = _sukces(
        narz["terminy_rachunek"]("apelacja", "cywilny", "2025-03-10"),
        "terminy_rachunek")
    assert isinstance(dane_t, dict) and "metadane_stanu_prawnego" in dane_t

    dane_w = _sukces(
        narz["koszty_wartosc_przedmiotu"]([{"kwota": 40000}], "spor", False),
        "koszty_wartosc_przedmiotu")
    assert isinstance(dane_w, dict)

    dane_o = _sukces(
        narz["koszty_oplata_cywilna"](40000, "pozew"),
        "koszty_oplata_cywilna")
    # Opłata stosunkowa 5% => 2000 zł (widełki 30–200 000). Sprawdzamy obecność kwoty.
    kwota = (dane_o.get("oplata_pln") or dane_o.get("oplata")
             or dane_o.get("kwota_pln") or dane_o.get("kwota"))
    assert kwota is not None, f"brak kwoty opłaty w danych: {dane_o}"
    assert float(kwota) > 0


# ═══════════════════════════════════════════════════════════════════════════
# (e) Kontrole obligatoryjne — brak fałszywego pozytywu + wynik na danych
# ═══════════════════════════════════════════════════════════════════════════
def test_e_kontrole_brak_falszywego_pozytywu(narz):
    # Pusta sprawa: wszystkie kontrole ODSTĄPIONE => rozstrzygnięcie NIE może być
    # skierowaniem (brak danych nie jest dowodem jakości).
    odp = narz["kontrola_uruchom"]({})
    dane = _sukces(odp, "kontrola_uruchom(pusta)")
    ocena = dane["ocena_zbiorcza"]
    assert dane["rozstrzygniecie"] == ocena["metryki"]["rozstrzygniecie"]
    assert dane["rozstrzygniecie"].startswith("zwrot"), \
        f"pusta sprawa nie może dać skierowania: {dane['rozstrzygniecie']}"
    assert ocena["metryki"]["pozytywne"] == 0
    # Żadna kontrola jednostkowa nie może być POZYTYWNA bez danych.
    assert all(k["wynik"] != "POZYTYWNY" for k in dane["kontrole"]), \
        "fałszywy pozytyw kontroli na pustych danych"


def test_e_kontrole_wykrywaja_usterke(narz):
    # Termin jawnie przekroczony => kontrola Terminów i kosztów NEGATYWNA,
    # rozstrzygnięcie zbiorcze = przedłożenie (kategoria krytyczna).
    idx = {
        "metryka": {"rodzaj_postepowania": "cywilny", "data_biezaca": "2025-04-01"},
        "sekcje": {
            "terminy": {"dane": [{
                "przedmiot": "apelacja",
                "data_zdarzenia": "2025-03-01", "sposob_doreczenia": "poczta",
                "podstawa": "art. 369 KPC", "sposob_liczenia": "dni",
                "regula_konca": "dzień roboczy",
                "data_uplywu": "2025-03-15", "data_wniesienia": "2025-03-20",
            }]},
        },
    }
    dane = _sukces(narz["kontrola_uruchom"](idx, ["terminy-koszty"]),
                   "kontrola_uruchom(termin przekroczony)")
    wiersz = dane["kontrole"][0]
    assert wiersz["wynik"] == "NEGATYWNY", f"nie wykryto przekroczenia: {wiersz}"
    assert wiersz["metryki"].get("przekroczone", 0) >= 1
    assert dane["rozstrzygniecie"].startswith("przedłożenie")


def test_e_kontrola_nieznana_nazwa_blad(narz):
    odp = narz["kontrola_uruchom"]({}, ["nazwa-spoza-rejestru"])
    _assert_odpowiedz(odp, gdzie="kontrola_uruchom(nieznana)")
    assert odp["ok"] is False and odp["blad"]["kod"] == "NIEZNANA_KONTROLA"


# ═══════════════════════════════════════════════════════════════════════════
# (f) Wygenerowanie opracowania
# ═══════════════════════════════════════════════════════════════════════════
def test_f_generowanie_konspektu(narz, teczka):
    _przygotuj_sprawe(narz, teczka)
    ctx = {
        "sygnatura": SYGNATURA,
        "konspekt": {
            "cel_pisma": "pozew o zapłatę",
            "sekcje": {
                "zadanie": "zasądzenie 40 000 zł",
                "podstawa_prawna": "art. 627 KC",
                "fakty": ["zawarcie umowy o dzieło", "wykonanie dzieła", "brak zapłaty"],
            },
        },
    }
    sciezka = teczka / "danaco-odpisy" / "konspekt.pdf"
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    # Test double na docx2pdf: bez systemowego programu PDF (LibreOffice) skład
    # degraduje do DOCX. Rezerwowy docx2pdf uruchamiałby MS Word przez COM
    # (na maszynie bez Worda kończy się natywnym błędem, który kod produkcyjny
    # i tak wychwytuje i degraduje). Podstawiamy atrapę, aby degradacja była
    # deterministyczna i cicha — nie zmieniamy kodu produkcyjnego.
    import types
    _stub = types.ModuleType("docx2pdf")
    def _convert(*a, **k):
        raise RuntimeError("docx2pdf wyłączony w teście (atrapa)")
    _stub.convert = _convert
    _zachowany = sys.modules.get("docx2pdf")
    sys.modules["docx2pdf"] = _stub
    try:
        odp = narz["zloz_konspekt"](ctx, str(sciezka))
    finally:
        if _zachowany is not None:
            sys.modules["docx2pdf"] = _zachowany
        else:
            sys.modules.pop("docx2pdf", None)
    dane = _sukces(odp, "zloz_konspekt")
    assert "sciezka" in dane and "postac" in dane
    # Skład mógł degradować PDF->DOCX (brak programu PDF) — plik wynikowy MUSI istnieć.
    assert Path(dane["sciezka"]).exists(), f"brak pliku opracowania: {dane}"
    assert dane["postac"] in ("pdf", "docx")


# ═══════════════════════════════════════════════════════════════════════════
# NIEZMIENNIK: nieusuwalność Rejestru Sprawy (łańcuch skrótów + wykrycie manipulacji)
# ═══════════════════════════════════════════════════════════════════════════
def test_niezmiennik_rejestr_lancuch_i_manipulacja(narz, teczka):
    _przygotuj_sprawe(narz, teczka)
    # kilka czynności => kilka wpisów rejestru
    narz["akta_zapisz_ustalenie"](str(teczka), SYGNATURA, "fakty", [{"id": "F1"}], "AnalizaAkt")
    narz["rejestr_sprawy_dopisz"](str(teczka), SYGNATURA, "CZYNNOSC_KONTROLNA", "Kontrola")

    weryf = _sukces(narz["rejestr_sprawy_weryfikuj"](str(teczka), SYGNATURA),
                    "rejestr_sprawy_weryfikuj")
    assert weryf["ok"] is True and weryf["zweryfikowane"] >= 3, f"łańcuch nie weryfikuje: {weryf}"

    # PRÓBA MODYFIKACJI wcześniejszego wpisu: edytujemy treść pierwszego wpisu
    # bezpośrednio w pliku (obejście API — API jest tylko-dopisujące). Łańcuch
    # skrótów MUSI to wykryć.
    plik_rej = teczka / "rejestr" / ".danaco-rejestr"
    linie = plik_rej.read_text(encoding="utf-8").splitlines()
    pierwszy = json.loads(linie[0])
    pierwszy.setdefault("szczegoly", {})["wstrzyknieto"] = "manipulacja"
    linie[0] = json.dumps(pierwszy, ensure_ascii=False)
    plik_rej.write_text("\n".join(linie) + "\n", encoding="utf-8")

    weryf2 = _sukces(narz["rejestr_sprawy_weryfikuj"](str(teczka), SYGNATURA),
                     "rejestr_sprawy_weryfikuj(po manipulacji)")
    assert weryf2["ok"] is False, "manipulacja wcześniejszego wpisu nie została wykryta"
    assert weryf2["problemy"], "brak wskazania problemu mimo naruszenia łańcucha"
    powody = {p.get("powod") for p in weryf2["problemy"]}
    assert powody & {"ZLY_SKROT", "ZERWANY_LANCUCH"}, f"nietypowe powody: {powody}"


# ═══════════════════════════════════════════════════════════════════════════
# NIEZMIENNIK: egzekucja dostępu zapisu w odpowiedzi (RW bez dostępu)
# ═══════════════════════════════════════════════════════════════════════════
def test_niezmiennik_brak_uprawnien_zapisu(narz, teczka):
    from serwer.rdzen.odpowiedz import (KOD_BRAK_UPRAWNIEN_ZAPISU,
                                      ustaw_dostep_zapisu, zresetuj_dostep_zapisu)
    _przygotuj_sprawe(narz, teczka)

    token = ustaw_dostep_zapisu(False)
    try:
        # Narzędzie RW (rdzeniowa odpowiedz) bez kontekstu zapisu => BRAK_UPRAWNIEN_ZAPISU.
        odp = narz["akta_zapisz_ustalenie"](str(teczka), SYGNATURA, "fakty",
                                            [{"id": "F9"}], "AnalizaAkt")
        _assert_odpowiedz(odp, gdzie="akta_zapisz_ustalenie(RO token)")
        assert odp["ok"] is False
        assert odp["blad"]["kod"] == KOD_BRAK_UPRAWNIEN_ZAPISU

        # Narzędzie RO działa dalej mimo tokenu tylko-do-odczytu.
        odp_ro = narz["akta_mapa_stanu"](str(teczka), SYGNATURA)
        _assert_odpowiedz(odp_ro, gdzie="akta_mapa_stanu(RO token)")
        assert odp_ro["ok"] is True
    finally:
        zresetuj_dostep_zapisu(token)

    # Po zresetowaniu dostęp zapisu wraca — RW znów działa (brak trwałej regresji).
    odp2 = narz["akta_zapisz_ustalenie"](str(teczka), SYGNATURA, "fakty",
                                         [{"id": "F9"}], "AnalizaAkt")
    assert odp2["ok"] is True


# ═══════════════════════════════════════════════════════════════════════════
# NIEZMIENNIK: rozdział ról (wątek powołany vs zastrzeżone rodziny / RW)
# ═══════════════════════════════════════════════════════════════════════════
def test_niezmiennik_rozdzial_rol(kontekst):
    from serwer.rdzen.uprawnienia_rol import (dostepne_watkowi_powolanemu,
                                              narzedzia_zastrzezone, wykaz_per_rola)
    katalog = kontekst.rejestr_narzedzi.katalog()
    wg = {w["nazwa"]: w for w in katalog}
    wykaz = wykaz_per_rola(katalog)
    powolany = set(wykaz["referent-sprawozdawca"])
    glowny = set(wykaz["starszy-referent"])
    zastrzezone = set(narzedzia_zastrzezone(katalog))

    # Wątek główny ma pełny dostęp; powołany jest podzbiorem właściwym.
    assert glowny == {w["nazwa"] for w in katalog}
    assert powolany < glowny
    assert zastrzezone == glowny - powolany

    # Kontrola obligatoryjna (rodzina zastrzeżona) — niedostępna powołanemu MIMO RO.
    assert wg["kontrola_uruchom"]["tryb"] == "RO"
    assert not dostepne_watkowi_powolanemu(wg["kontrola_uruchom"])
    assert "kontrola_uruchom" in zastrzezone

    # Rejestr Sprawy — rodzina 'rejestr' zastrzeżona, choć weryfikacja jest RO.
    assert "rejestr_sprawy_weryfikuj" in zastrzezone
    # Generowanie — rodzina 'zloz' zastrzeżona.
    assert "zloz_konspekt" in zastrzezone
    # Każde RW jest niedostępne powołanemu (egzekucja rozdziału zapisu na poziomie roli).
    rw = [w["nazwa"] for w in katalog if w["tryb"] == "RW"]
    assert rw, "brak jakiegokolwiek narzędzia RW — katalog podejrzanie ubogi"
    assert all(n not in powolany for n in rw)

    # Narzędzie odczytu spoza rodzin zastrzeżonych JEST dostępne powołanemu.
    assert "terminy_rachunek" in powolany
    assert dostepne_watkowi_powolanemu(wg["terminy_rachunek"])


# ═══════════════════════════════════════════════════════════════════════════
# Krok LEX — warunkowy (baza lex.db może być nieobecna => pomijamy z powodem)
# ═══════════════════════════════════════════════════════════════════════════
def test_lex_warunkowo(narz, kontekst):
    if "lex_artykul" not in narz:
        pytest.skip("rodzina LEX niezarejestrowana w tym wariancie serwera")
    baza = kontekst.lex_db
    if not (baza.exists() and baza.stat().st_size > 0):
        pytest.skip(f"baza lex.db nieobecna ({baza}) — krok LEX pominięty (łagodna degradacja)")
    odp = narz["lex_artykul"]("KC", "627")
    _assert_odpowiedz(odp, gdzie="lex_artykul")
    # Nawet przy obecnej bazie brak konkretnego artykułu => odpowiedz błędu jest OK;
    # sprawdzamy wyłącznie spójność kontraktu, nie treść merytoryczną.


# ═══════════════════════════════════════════════════════════════════════════
# Samodzielne uruchomienie bez pytest CLI
# ═══════════════════════════════════════════════════════════════════════════
def main() -> int:
    return pytest.main([__file__, "-v"])


if __name__ == "__main__":
    raise SystemExit(main())
