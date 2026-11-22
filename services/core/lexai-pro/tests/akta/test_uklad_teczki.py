# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Kontrakt folderów sprawy (uklad_teczki) — jeden konfigurowalny układ teczki
===========================================================================

Dowód, że cały silnik trzyma się JEDNEGO kontraktu 5 podfolderów sprawy
(akta, pisma, opracowania, lex, rejestr), a wiedza maszynowa (stan + Rejestr
Sprawy) żyje w `rejestr/`, nie w ukrytym `.danaco-akta/`:

  (a) akta_zaloz tworzy pełny układ 5 podfolderów,
  (b) stan i Rejestr Sprawy lądują w rejestr/, nie w .danaco-akta/,
  (c) jednorazowa, idempotentna migracja starego .danaco-akta/ → rejestr/,
  (d) rozwiaz_teczke odnajduje sprawę po id skanując rejestr/,
  (e) inwentarz/projekcja obejmuje WSZYSTKIE 5 folderów,
  (f) JASNY błąd, gdy magazyn nieustawiony albo sprawy nie odnaleziono,
  (g) wsteczna zgodność istniejących wywołań + nadpisywalność nazw env.

Dane fikcyjne, tmp_path. Operujemy na strukturze/ścieżkach — nie czytamy treści
dokumentów klientów.
"""
from __future__ import annotations

import json

import pytest

from serwer.narzedzia.akta.rejestr_sprawy import (KAT_AKTA_LEGACY, PLIK_REJESTR,
                                                  PLIK_STAN, Akta,
                                                  migruj_lokalizacje_stanu,
                                                  rozwiaz_teczke,
                                                  zaindeksuj_lokalizacje_akt)
from serwer.narzedzia.akta.uklad_teczki import (inwentarz_teczki,
                                                nazwa_teczki,
                                                podfolder_rejestr,
                                                sanityzuj_nazwe_folderu,
                                                sciezki_teczki)


# ── zastępnik FastMCP (jak w test_id_sprawy) ──
class _Kolektor:
    def __init__(self) -> None:
        self.narzedzia: dict = {}

    def tool(self, *args, name=None, description=None, annotations=None, **kwargs):
        def dekorator(fn):
            self.narzedzia[name or getattr(fn, "__name__", None)] = fn
            return fn
        return dekorator


@pytest.fixture
def magazyn(tmp_path, monkeypatch):
    korzen = tmp_path / "magazyn"
    kanc = tmp_path / "kancelaria"
    korzen.mkdir()
    kanc.mkdir()
    monkeypatch.setenv("DANACO_SPRAWY_KATALOG", str(korzen))
    monkeypatch.setenv("DANACO_KANCELARIA_KATALOG", str(kanc))
    return korzen, kanc


@pytest.fixture
def narzedzia_akta(magazyn):
    from serwer.narzedzia.akta import narzedzia_akt
    from serwer.rdzen.kontekst import KontekstSerwera
    from serwer.rdzen.rejestr import RejestrNarzedzi

    kontekst = KontekstSerwera()
    kontekst.rejestr_narzedzi = RejestrNarzedzi()
    kol = _Kolektor()
    narzedzia_akt.register(kol, kontekst)
    return kol.narzedzia


PIEC = ("akta", "pisma", "opracowania", "lex", "rejestr")


# ═══════════════════ (a) zaloz tworzy 5 podfolderów ═════════════════════════
def test_zaloz_tworzy_piec_podfolderow(magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-uklad-A"
    Akta(teczka, "I C 1/25").zaloz()
    for pod in PIEC:
        assert (teczka / pod).is_dir(), f"brak podfolderu kontraktu: {pod}"


def test_tool_zaloz_tworzy_piec_podfolderow(narzedzia_akta, magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-uklad-A2"
    odp = narzedzia_akta["akta_zaloz"](str(teczka), "I C 2/25")
    assert odp["ok"] is True, odp
    for pod in PIEC:
        assert (teczka / pod).is_dir()


# ═══════════ (b) stan/rejestr w rejestr/, nie w .danaco-akta/ ═══════════════
def test_stan_i_rejestr_w_rejestr(magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-uklad-B"
    a = Akta(teczka, "II K 2/25")
    a.zaloz()
    a.dopisz_rejestr("PROBNE", etap="Test")

    assert (teczka / "rejestr" / PLIK_STAN).exists()
    assert (teczka / "rejestr" / PLIK_REJESTR).exists()
    # stary ukryty katalog NIE powstaje
    assert not (teczka / KAT_AKTA_LEGACY).exists()


# ═══════════ (c) migracja starego .danaco-akta/ → rejestr/ ══════════════════
def test_migracja_lokalizacji_ze_starego_ukladu(magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-uklad-C"
    # zbuduj sprawę w NOWYM układzie, potem przenieś do legacy (symulacja sprzed zmiany)
    a = Akta(teczka, "III Ca 3/25")
    a.zaloz()
    a.zapisz_ustalenie("fakty", [{"id": "F1"}], etap="Analiza")
    idp = a.id_sprawy

    rejestr = teczka / podfolder_rejestr()
    legacy = teczka / KAT_AKTA_LEGACY
    rejestr.rename(legacy)  # teraz stan i rejestr są w .danaco-akta/
    assert (legacy / PLIK_STAN).exists()
    assert not rejestr.exists()

    # świeża instancja: odczyt wyzwala jednorazową migrację legacy → rejestr/
    b = Akta(teczka, "III Ca 3/25")
    assert b.odczytaj_ustalenie("fakty") == [{"id": "F1"}]
    assert b.id_sprawy == idp

    assert (rejestr / PLIK_STAN).exists()
    assert (rejestr / PLIK_REJESTR).exists()
    assert not legacy.exists(), "stary katalog nie został sprzątnięty po migracji"
    # łańcuch Rejestru Sprawy nienaruszony po przeniesieniu plików
    assert b.weryfikuj_lancuch_rejestru()["ok"] is True


def test_migracja_idempotentna(magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-uklad-C2"
    Akta(teczka, "III Ca 4/25").zaloz()
    # brak legacy → migracja to no-op
    assert migruj_lokalizacje_stanu(teczka) is False
    # ponowne wywołanie także no-op
    assert migruj_lokalizacje_stanu(teczka) is False


# ═══════════ (d) rozwiaz_teczke odnajduje po id skanując rejestr/ ═══════════
def test_rozwiaz_teczke_skanuje_rejestr(magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-uklad-D"
    a = Akta(teczka, "IV P 5/25")
    a.zaloz()
    idp = a.id_sprawy
    # bez indeksu lokalizacji — wyłącznie skan magazynu po pliku stanu w rejestr/
    znaleziona = rozwiaz_teczke(idp)
    assert znaleziona.resolve() == teczka.resolve()


# ═══════════ (e) inwentarz obejmuje wszystkie 5 folderów ════════════════════
def test_inwentarz_widzi_piec_folderow(magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-uklad-E"
    a = Akta(teczka, "V GC 6/25")
    a.zaloz()

    s = sciezki_teczki(teczka)
    # rozłóż po jednym pliku-znaczniku w każdym z 4 folderów wsadowych
    (s.akta / "wplyw_pozew.pdf").write_bytes(b"%PDF-DEMO")
    (s.pisma / "odpowiedz.docx").write_bytes(b"DEMO")
    (s.opracowania / "karta_sprawy.pdf").write_bytes(b"%PDF-DEMO")
    (s.lex / "KC-627.txt").write_text("art. 627 KC", encoding="utf-8")

    inw = inwentarz_teczki(teczka)
    foldery = inw["foldery"]
    assert set(foldery.keys()) == set(PIEC)
    assert foldery["akta"]["pliki"] == ["wplyw_pozew.pdf"]
    assert foldery["pisma"]["pliki"] == ["odpowiedz.docx"]
    assert foldery["opracowania"]["pliki"] == ["karta_sprawy.pdf"]
    assert foldery["lex"]["pliki"] == ["KC-627.txt"]
    # rejestr niesie wiedzę maszynową (stan + Rejestr Sprawy)
    assert PLIK_STAN in foldery["rejestr"]["pliki"]
    assert PLIK_REJESTR in foldery["rejestr"]["pliki"]


def test_tool_inwentarz_po_id(narzedzia_akta, magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-uklad-E2"
    odp = narzedzia_akta["akta_zaloz"](str(teczka), "V GC 7/25")
    idp = odp["dane"]["id_sprawy"]
    (teczka / "akta" / "skan.pdf").write_bytes(b"%PDF-DEMO")

    odp_inw = narzedzia_akta["akta_inwentarz"]("", "", idp)
    assert odp_inw["ok"] is True, odp_inw
    dane = odp_inw["dane"]
    assert set(dane["foldery"].keys()) == set(PIEC)
    assert dane["foldery"]["akta"]["pliki"] == ["skan.pdf"]
    assert dane["mapa_stanu"]["id_sprawy"] == idp


# ═══════════ (f) jasny błąd: magazyn nieustawiony / sprawa nieodnaleziona ════
def test_blad_magazyn_nieustawiony(tmp_path, monkeypatch):
    monkeypatch.delenv("DANACO_SPRAWY_KATALOG", raising=False)
    monkeypatch.setenv("DANACO_KANCELARIA_KATALOG", str(tmp_path / "kanc"))
    fikcyjne_id = "0" * 32
    with pytest.raises(Exception) as exc:
        inwentarz_teczki(fikcyjne_id)
    assert getattr(exc.value, "kod", "") == "MAGAZYN_SPRAW_NIEUSTAWIONY"


def test_tool_inwentarz_sprawa_nieodnaleziona(narzedzia_akta, magazyn):
    odp = narzedzia_akta["akta_inwentarz"]("", "", "f" * 32)
    assert odp["ok"] is False
    assert odp["blad"]["kod"] == "SPRAWA_NIEODNALEZIONA"


def test_inwentarz_teczka_nieistniejaca(magazyn):
    korzen, _ = magazyn
    with pytest.raises(Exception) as exc:
        inwentarz_teczki(str(korzen / "nie-ma-takiej"))
    assert getattr(exc.value, "kod", "") == "SPRAWA_NIEODNALEZIONA"


# ═══════════ (g) wsteczna zgodność + nadpisywalność nazw env ════════════════
def test_wsteczna_zgodnosc_wywolan(magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-uklad-G"
    a = Akta(teczka, "VI Nc 8/25")
    a.zaloz()
    zaindeksuj_lokalizacje_akt(a)
    a.zapisz_ustalenie("fakty", [{"id": "F1"}], etap="Analiza")
    # stare wywołania działają bez zmian
    assert Akta(teczka, "VI Nc 8/25").odczytaj_ustalenie("fakty") == [{"id": "F1"}]
    # dawne aliasy ścieżek wskazują nowy układ
    assert a.kat_akta == a.kat_rejestr
    assert a.kat_odpisy == a.kat_opracowania


def test_nadpisanie_nazw_env(magazyn, monkeypatch):
    korzen, _ = magazyn
    monkeypatch.setenv("DANACO_PODFOLDER_REJESTR", "wiedza")
    monkeypatch.setenv("DANACO_PODFOLDER_AKTA", "wsad")
    teczka = korzen / "sprawa-uklad-ENV"
    a = Akta(teczka, "VII Nc 9/25")
    a.zaloz()
    # stan trafia do nadpisanego podfolderu
    assert (teczka / "wiedza" / PLIK_STAN).exists()
    assert (teczka / "wsad").is_dir()
    # inwentarz raportuje nadpisane nazwy katalogów
    inw = inwentarz_teczki(teczka)
    assert inw["nazwy_podfolderow"]["rejestr"] == "wiedza"
    assert inw["nazwy_podfolderow"]["akta"] == "wsad"


def test_helper_nazwa_teczki_sanityzacja():
    n = nazwa_teczki("abc123", "II K 1329/24", "ACME sp. z o.o.")
    assert " " not in n and "/" not in n and "\\" not in n
    assert n.startswith("abc123-")
    assert sanityzuj_nazwe_folderu("a/b c:d") == "a-b_cd"
