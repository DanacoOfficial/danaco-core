# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Testy regresyjne — Kontrole obligatoryjne (kanon 5.2).
======================================================

Pokrywaja:
  • kontrakt odpowiedzi (sukces / porazka),
  • model UCZCIWOSCI: sprawa pusta/niepelna => wszystkie odstapione, zwrot do
    uzupelnienia, ZERO falszywego wyniku pozytywnego,
  • sprawa poprawna => wyniki pozytywne, skierowanie,
  • sprawa z celowymi uchybieniami => negatywny na wlasciwych kontrolach +
    Ocena zbiorcza przedlozenie/zwrot,
  • slownik wynikow (POZYTYWNY/NEGATYWNY/ODSTAPIONY — nigdy PASS/FAIL/POMINIETA),
  • mechanicznosc (rachunek dat, slowo-w-slowo, teza->dowod+karta, numer LEX vs slad),
  • Poprawnosc zarzutow odstapiona gdy pismo nie jest srodkiem zaskarzenia,
  • zakres ZESTAW_PISMO, obsluga bledow (NIEZNANA_KONTROLA, ZLE_DANE),
  • rejestracja narzedzia kontrola_uruchom (tryb RO).

Uruchomienie:
  python -m pytest tests/kontrole -q
"""
from __future__ import annotations

import conftest as D  # budowniki spraw syntetycznych (sys.path ustawia conftest)
import pytest

from serwer.narzedzia.kontrole.wykonanie import (
    REJESTR_KONTROLI, WERSJA, ZESTAW_PISMO, uruchom_kontrole, zarejestruj,
)
from serwer.narzedzia.kontrole.wyniki import (
    BLOKUJACA, KRYTYCZNA, NEGATYWNY, ODSTAPIONY, POZYTYWNY, SREDNIA, WARUNKOWA,
    WYSOKA,
)
from serwer.narzedzia.kontrole import kontrole as K

# Slownictwo zakazane (kanon zabrania PASS/FAIL/POMINIETA jako wynikow kontroli).
_ZAKAZANE_WYNIKI = {"PASS", "FAIL", "POMINIETA", "POMINIĘTA", "OK", "ERROR"}
_DOZWOLONE_WYNIKI = {POZYTYWNY, NEGATYWNY, ODSTAPIONY}

# Rozstrzygniecia Oceny zbiorczej.
SKIEROWANIE = K.SKIEROWANIE
ZWROT = K.ZWROT
PRZEDLOZENIE = K.PRZEDLOZENIE


# ── Pomocnicze ──────────────────────────────────────────────────────────────
def _dane(odpowiedz: dict) -> dict:
    """Wyluskuje `dane` z odpowiedzi sukcesu, z jawna asercja kontraktu."""
    assert odpowiedz["ok"] is True, f"oczekiwano sukcesu, jest: {odpowiedz}"
    return odpowiedz["dane"]


def _wg_kontroli(dane: dict) -> dict:
    """Mapa nazwa kontroli -> wiersz (bez Oceny zbiorczej)."""
    return {w["kontrola"]: w for w in dane["kontrole"]}


# ═══════════════════════════════════════════════════════════════════════════
# Kontrakt odpowiedzi
# ═══════════════════════════════════════════════════════════════════════════
def test_odpowiedz_sukces_ma_wymagane_pola(f_poprawna):
    kop = uruchom_kontrole(f_poprawna)
    assert set(kop) >= {"ok", "dane", "wersja", "ostrzezenia"}
    assert kop["ok"] is True
    assert kop["wersja"] == WERSJA
    assert isinstance(kop["ostrzezenia"], list)
    assert isinstance(kop["dane"], dict)


def test_odpowiedz_porazka_ma_wymagane_pola():
    # idx nie jest slownikiem => ZLE_DANE => odpowiedz porazki.
    kop = uruchom_kontrole(["to", "nie", "slownik"])
    assert kop["ok"] is False
    assert set(kop) >= {"ok", "blad", "wersja"}
    assert set(kop["blad"]) >= {"kod", "opis", "szczegoly"}
    assert kop["wersja"] == WERSJA
    assert "dane" not in kop


# ═══════════════════════════════════════════════════════════════════════════
# Model uczciwosci — sprawa pusta / niepelna
# ═══════════════════════════════════════════════════════════════════════════
def test_sprawa_pusta_wszystkie_odstapione(f_pusta):
    dane = _dane(uruchom_kontrole(f_pusta))
    wyniki = dane["kontrole"]
    assert len(wyniki) == len(REJESTR_KONTROLI)  # 10 kontroli jednostkowych
    assert all(w["wynik"] == ODSTAPIONY for w in wyniki), \
        [(w["kontrola"], w["wynik"]) for w in wyniki]


def test_sprawa_pusta_zero_falszywego_pozytywnego(f_pusta):
    dane = _dane(uruchom_kontrole(f_pusta))
    assert not any(w["wynik"] == POZYTYWNY for w in dane["kontrole"])


def test_sprawa_pusta_kazde_odstapienie_ma_adnotacje(f_pusta):
    dane = _dane(uruchom_kontrole(f_pusta))
    for w in dane["kontrole"]:
        assert w["wynik"] == ODSTAPIONY
        assert w["adnotacja"], f"odstapienie bez adnotacji przyczyny: {w['kontrola']}"


def test_sprawa_pusta_rozstrzygniecie_zwrot(f_pusta):
    dane = _dane(uruchom_kontrole(f_pusta))
    assert dane["rozstrzygniecie"] == ZWROT
    # Uzasadnienie: brak danych nie jest dowodem jakosci.
    ocena = dane["ocena_zbiorcza"]
    assert ocena["metryki"]["kontrole_ocenialne"] == 0


def test_sprawa_pusta_niesie_ostrzezenie_o_odstapieniu(f_pusta):
    kop = uruchom_kontrole(f_pusta)
    assert any("odstąpione" in o.lower() for o in kop["ostrzezenia"])


def test_sprawa_niepelna_bez_falszywego_pozytywnego(f_niepelna):
    dane = _dane(uruchom_kontrole(f_niepelna))
    wg = _wg_kontroli(dane)
    # Jest rodzaj postępowania w metryce, ale zadnej sekcji merytorycznej => brak pozytywnych.
    assert not any(w["wynik"] == POZYTYWNY for w in dane["kontrole"])
    # Dopuszczalnosc: sam rodzaj postępowania bez ewidencji => odstapiona (niepelna ewidencja).
    assert wg["Dopuszczalność postępowania"]["wynik"] == ODSTAPIONY
    assert dane["rozstrzygniecie"] == ZWROT


# ═══════════════════════════════════════════════════════════════════════════
# Sprawa poprawna
# ═══════════════════════════════════════════════════════════════════════════
def test_sprawa_poprawna_wyniki_pozytywne(f_poprawna):
    dane = _dane(uruchom_kontrole(f_poprawna))
    wg = _wg_kontroli(dane)
    # Wszystkie kontrole z danymi => POZYTYWNY; jedynie Poprawnosc zarzutow
    # odstapiona (pismo nie jest srodkiem zaskarzenia).
    for nazwa, w in wg.items():
        if nazwa == "Poprawność zarzutów":
            assert w["wynik"] == ODSTAPIONY
        else:
            assert w["wynik"] == POZYTYWNY, f"{nazwa}: {w['wynik']} {w.get('uwagi')}"


def test_sprawa_poprawna_rozstrzygniecie_skierowanie(f_poprawna):
    dane = _dane(uruchom_kontrole(f_poprawna))
    assert dane["rozstrzygniecie"] == SKIEROWANIE


def test_sprawa_poprawna_srodek_zarzuty_pozytywne(f_poprawna_srodek):
    dane = _dane(uruchom_kontrole(f_poprawna_srodek))
    wg = _wg_kontroli(dane)
    assert wg["Poprawność zarzutów"]["wynik"] == POZYTYWNY
    assert dane["rozstrzygniecie"] == SKIEROWANIE


# ═══════════════════════════════════════════════════════════════════════════
# Sprawa z celowymi uchybieniami
# ═══════════════════════════════════════════════════════════════════════════
def test_sprawa_wadliwa_negatywne_na_wlasciwych(f_wadliwa):
    dane = _dane(uruchom_kontrole(f_wadliwa))
    wg = _wg_kontroli(dane)
    assert wg["Terminy i koszty"]["wynik"] == NEGATYWNY
    assert wg["Pochodzenie źródeł prawa"]["wynik"] == NEGATYWNY


def test_sprawa_wadliwa_rozstrzygniecie_przedlozenie(f_wadliwa):
    dane = _dane(uruchom_kontrole(f_wadliwa))
    # Uchybienia krytyczne/blokujace => obligatoryjne przedlozenie.
    assert dane["rozstrzygniecie"] == PRZEDLOZENIE
    obl = dane["ocena_zbiorcza"]["metryki"]["przedlozenia_obligatoryjne"]
    assert "Terminy i koszty" in obl
    assert "Pochodzenie źródeł prawa" in obl


def test_sprawa_wadliwa_lekka_rozstrzygniecie_zwrot(f_wadliwa_lekka):
    dane = _dane(uruchom_kontrole(f_wadliwa_lekka))
    wg = _wg_kontroli(dane)
    # Jedyne uchybienie: Poprawnosc jezykowa (srednia) => negatywny,
    # ale brak uchybien krytycznych/blokujacych => zwrot, nie przedlozenie.
    assert wg["Poprawność językowa"]["wynik"] == NEGATYWNY
    assert wg["Poprawność językowa"]["kategoria"] == SREDNIA
    assert dane["rozstrzygniecie"] == ZWROT


# ═══════════════════════════════════════════════════════════════════════════
# Slownik wynikow — nigdy PASS/FAIL/POMINIETA
# ═══════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("buduj", [
    D.sprawa_pusta, D.sprawa_niepelna, D.sprawa_poprawna, D.sprawa_wadliwa,
    D.sprawa_wadliwa_lekka,
])
def test_slownictwo_wynikow_kanoniczne(buduj):
    dane = _dane(uruchom_kontrole(buduj()))
    for w in dane["kontrole"]:
        assert w["wynik"] in _DOZWOLONE_WYNIKI, w
        assert w["wynik"] not in _ZAKAZANE_WYNIKI
    # Ocena zbiorcza nie wydaje wyniku czastkowego, lecz rozstrzygniecie.
    assert dane["rozstrzygniecie"] in (SKIEROWANIE, ZWROT, PRZEDLOZENIE)


# ═══════════════════════════════════════════════════════════════════════════
# Kategorie kontroli (kanon 5.2)
# ═══════════════════════════════════════════════════════════════════════════
def test_kategorie_kontroli(f_poprawna_srodek):
    dane = _dane(uruchom_kontrole(f_poprawna_srodek))
    wg = _wg_kontroli(dane)
    oczekiwane = {
        "Dopuszczalność postępowania": KRYTYCZNA,
        "Terminy i koszty": KRYTYCZNA,
        "Pokrycie dowodowe": KRYTYCZNA,
        "Kompletność i prekluzja": KRYTYCZNA,
        "Pochodzenie źródeł prawa": BLOKUJACA,
        "Zgodność z konspektem": WYSOKA,
        "Poprawność zarzutów": WARUNKOWA,
        "Poprawność językowa": SREDNIA,
        "Spójność ustaleń": WYSOKA,
        "Wierność przywołań": WYSOKA,
    }
    for nazwa, kat in oczekiwane.items():
        assert wg[nazwa]["kategoria"] == kat, (nazwa, wg[nazwa]["kategoria"])


# ═══════════════════════════════════════════════════════════════════════════
# Mechanicznosc kontroli
# ═══════════════════════════════════════════════════════════════════════════
def test_mechanicznosc_terminy_rachunek_dat():
    """Rachunek dat: data_uplywu < data_wniesienia => przekroczenie."""
    idx = {"sekcje": {"terminy": {"dane": {"lista": [{
        "przedmiot": "sprzeciw",
        "data_zdarzenia": "2026-01-01", "sposob_doreczenia": "awizo",
        "podstawa": "art. 502 KPC", "sposob_liczenia": "dwutygodniowy",
        "regula_konca": "dzien roboczy",
        "data_uplywu": "2026-01-15", "data_wniesienia": "2026-02-01",
    }]}}}}
    w = K.terminy_i_koszty(idx)
    assert w["wynik"] == NEGATYWNY
    assert w["metryki"]["przekroczone"] == 1
    # Termin dotrzymany (wniesienie przed uplywem) => brak przekroczenia.
    idx["sekcje"]["terminy"]["dane"]["lista"][0]["data_wniesienia"] = "2026-01-10"
    w2 = K.terminy_i_koszty(idx)
    assert w2["metryki"]["przekroczone"] == 0
    assert w2["wynik"] == POZYTYWNY


def test_mechanicznosc_wiernosc_slowo_w_slowo():
    """Cytat dosłowny sprawdzany slowo-w-slowo; niezgodnosc => zniekształcony."""
    idx = {"sekcje": {"przywolania": {"dane": [{
        "numer_lex": "LEX-1", "rodzaj": "doslowne",
        "teza_pisma": "kupujacy obowiazany jest zaplacic cene",
        "tresc_zrodlowa": "kupujacy obowiazany jest wydac rzecz",  # inne slowa
    }]}}}
    w = K.wiernosc_przywolan(idx)
    assert w["wynik"] == NEGATYWNY
    assert w["metryki"]["zniekształcone"] == 1
    # Pelna zgodnosc slowo-w-slowo => pozytywny.
    idx["sekcje"]["przywolania"]["dane"][0]["tresc_zrodlowa"] = \
        "kupujacy obowiazany jest zaplacic cene"
    w2 = K.wiernosc_przywolan(idx)
    assert w2["wynik"] == POZYTYWNY


def test_mechanicznosc_pokrycie_teza_bez_dowodu():
    """Teza bez krawedzi dowodowej => brak pokrycia."""
    idx = {"sekcje": {"mapa_sprawy": {"dane": {
        "wezly": [{"id": "t1", "typ": "teza", "opis": "twierdzenie bez dowodu"}],
        "krawedzie": [],
    }}}}
    w = K.pokrycie_dowodowe(idx)
    assert w["wynik"] == NEGATYWNY
    assert w["metryki"]["bez_dowodu"] == 1


def test_mechanicznosc_pokrycie_dowod_bez_karty_akt():
    """Dowod bez wskazania karty akt => pokrycie niedomkniete."""
    idx = {"sekcje": {"mapa_sprawy": {"dane": {
        "wezly": [
            {"id": "t1", "typ": "teza", "opis": "teza"},
            {"id": "d1", "typ": "dowod", "opis": "dokument bez karty"},
        ],
        "krawedzie": [{"od": "d1", "do": "t1"}],
    }}}}
    w = K.pokrycie_dowodowe(idx)
    assert w["wynik"] == NEGATYWNY
    assert w["metryki"]["bez_karty_akt"] == 1
    # Wskazanie karty akt (k. 12) w opisie => pokrycie domkniete.
    idx["sekcje"]["mapa_sprawy"]["dane"]["wezly"][1]["karta_akt"] = "k. 12"
    assert K.pokrycie_dowodowe(idx)["wynik"] == POZYTYWNY


def test_mechanicznosc_pochodzenie_numer_lex_vs_slad():
    """Numer LEX przywolania nieobecny w sladzie bazy => brak pochodzenia."""
    idx = {"sekcje": {
        "przywolania": {"dane": [{"numer_lex": "LEX-77", "tresc_przywolania": "x"}]},
        "slad_lex": {"dane": [{"numer_lex": "LEX-11", "zrodla": ["LEX-11"]}]},
    }}
    w = K.pochodzenie_zrodel_prawa(idx)
    assert w["wynik"] == NEGATYWNY
    assert w["metryki"]["bez_pochodzenia"] == 1
    # Ten sam numer w sladzie => pochodzenie potwierdzone.
    idx["sekcje"]["slad_lex"]["dane"][0] = {"numer_lex": "LEX-77", "zrodla": ["LEX-77"]}
    assert K.pochodzenie_zrodel_prawa(idx)["wynik"] == POZYTYWNY


# ═══════════════════════════════════════════════════════════════════════════
# Poprawnosc zarzutow — odstapiona poza srodkiem zaskarzenia
# ═══════════════════════════════════════════════════════════════════════════
def test_zarzuty_odstapione_gdy_nie_srodek_zaskarzenia():
    idx = {"metryka": {"profil": "pozew"},
           "sekcje": {"zarzuty": {"dane": [{"przepis": "art. 233 KPC"}]}}}
    w = K.poprawnosc_zarzutow(idx)
    assert w["wynik"] == ODSTAPIONY
    assert "nie jest środkiem zaskarżenia" in (w["adnotacja"] or "")


def test_zarzuty_negatywne_gdy_srodek_i_wadliwe():
    idx = {"metryka": {"profil": "apelacja"},
           "sekcje": {"zarzuty": {"dane": [{"przepis": "brak formatu"}]}}}
    w = K.poprawnosc_zarzutow(idx)
    assert w["wynik"] == NEGATYWNY
    # Warunkowa eskaluje do krytycznej w skutkach (kanon: warunkowa (krytyczna)).
    assert w["metryki"]["kategoria_warunku"] == KRYTYCZNA


# ═══════════════════════════════════════════════════════════════════════════
# Zakres ZESTAW_PISMO
# ═══════════════════════════════════════════════════════════════════════════
def test_zakres_zestaw_pismo(f_poprawna_srodek):
    dane = _dane(uruchom_kontrole(f_poprawna_srodek, ktore=list(ZESTAW_PISMO)))
    assert dane["liczba_kontroli"] == len(ZESTAW_PISMO)
    assert dane["zakres"] == list(ZESTAW_PISMO)
    # Dopuszczalnosc nie nalezy do zestawu pisma — nie powinno jej byc.
    assert "Dopuszczalność postępowania" not in _wg_kontroli(dane)


def test_zakres_pelny_domyslnie(f_poprawna):
    dane = _dane(uruchom_kontrole(f_poprawna))
    assert dane["zakres"] == "pełny"
    assert dane["liczba_kontroli"] == len(REJESTR_KONTROLI)


# ═══════════════════════════════════════════════════════════════════════════
# Obsluga bledow
# ═══════════════════════════════════════════════════════════════════════════
def test_blad_nieznana_kontrola(f_poprawna):
    kop = uruchom_kontrole(f_poprawna, ktore=["nieistniejaca-kontrola"])
    assert kop["ok"] is False
    assert kop["blad"]["kod"] == "NIEZNANA_KONTROLA"
    assert "nieistniejaca-kontrola" in kop["blad"]["szczegoly"]["nieznane"]


def test_blad_zle_dane():
    kop = uruchom_kontrole(12345)  # nie slownik
    assert kop["ok"] is False
    assert kop["blad"]["kod"] == "ZLE_DANE"


# ═══════════════════════════════════════════════════════════════════════════
# Rejestracja narzedzia kontrola_uruchom (tryb RO)
# ═══════════════════════════════════════════════════════════════════════════
class _FakeMcp:
    def __init__(self):
        self.zarejestrowane = {}

    def tool(self, name=None, description=None, **kwargs):
        # Atrapa odzwierciedla sygnaturę FastMCP.tool (m.in. structured_output).
        def dekorator(fn):
            self.zarejestrowane[name] = (fn, description)
            return fn
        return dekorator


class _FakeRejestr:
    def __init__(self):
        self.wpisy = []

    def dodaj(self, **kw):
        self.wpisy.append(kw)


class _FakeKontekst:
    def __init__(self):
        self.rejestr_narzedzi = _FakeRejestr()


def test_rejestracja_kontrola_uruchom_tryb_ro(f_poprawna):
    mcp = _FakeMcp()
    kontekst = _FakeKontekst()
    nazwy = zarejestruj(mcp, kontekst)
    assert nazwy == ["kontrola_uruchom"]
    assert "kontrola_uruchom" in mcp.zarejestrowane
    fn, _opis = mcp.zarejestrowane["kontrola_uruchom"]
    # Zarejestrowana funkcja zwraca kompletna odpowiedź.
    kop = fn(f_poprawna)
    assert kop["ok"] is True
    assert kop["dane"]["rozstrzygniecie"] == SKIEROWANIE
    # Tryb RO w rejestrze narzedzi.
    wpis = kontekst.rejestr_narzedzi.wpisy[0]
    assert wpis["tryb"] == "RO"
    assert wpis["wersja"] == WERSJA


# ═══════════════════════════════════════════════════════════════════════════
# Ustalenie regresyjne — robustnosc _sekcja na niepoprawny ksztalt sekcji
# ═══════════════════════════════════════════════════════════════════════════
def test_sekcja_odporna_na_gola_liste_pod_sekcje():
    # Ksztalt spotykany, gdy ktos zapisze sekcje bez opakowania {'dane': ...}.
    # Po naprawie _sekcja() przyjmuje gołą listę bez wyjatku (lagodna degradacja).
    idx = {"metryka": {"profil": "apelacja"},
           "sekcje": {"zarzuty": [{"przepis": "art. 233 KPC"}]}}
    kop = uruchom_kontrole(idx)
    # Odpowiedz sukcesu — nie porazka BLAD_WEWNETRZNY.
    assert kop["ok"] is True
