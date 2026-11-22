# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Stałe, dożywotnie id_sprawy — odporność tożsamości sprawy na zmianę nazwy folderu
=================================================================================

Dowód, że sprawa jest identyfikowana STAŁYM `id_sprawy` (uuid4.hex), a nie
ścieżką folderu:

  (a) akta_zaloz nadaje id (raz, niezmienne przy ponownym otwarciu),
  (b) rozwiaz_teczke odnajduje sprawę po id z indeksu Repertorium,
  (c) po ZMIANIE NAZWY FOLDERU (przeniesienie katalogu) rozwiaz_teczke nadal
      odnajduje sprawę przez skan magazynu i NAPRAWIA indeks,
  (d) migracja v2→v3 nadaje id sprawie bez id,
  (e) wsteczna zgodność: stare wywołania po teczka_sprawy działają, a warstwa
      narzędzi rozwiązuje lokalizację po id albo po teczce.

Dane fikcyjne, tmp_path. Korzeń magazynu i katalog kancelarii wskazane zmiennymi
środowiskowymi na katalogi tymczasowe (izolacja od realnego środowiska).
"""
from __future__ import annotations

import json
import shutil

import pytest

from serwer.narzedzia.akta.rejestr_sprawy import (PLIK_STAN, SCHEMAT_PREFIKS,
                                                  SCHEMAT_STAN, Akta,
                                                  rozwiaz_teczke,
                                                  zaindeksuj_lokalizacje_akt,
                                                  zaindeksuj_magazyn)
from serwer.narzedzia.akta.uklad_teczki import podfolder_rejestr
from serwer.narzedzia.akta.repertorium import Repertorium


# ── zastępnik FastMCP (przechwytuje opakowane w odpowiedź narzędzia) ──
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
    """Korzeń magazynu teczek + katalog kancelarii (Repertorium) na tmp_path."""
    korzen = tmp_path / "magazyn"
    kanc = tmp_path / "kancelaria"
    korzen.mkdir()
    kanc.mkdir()
    monkeypatch.setenv("DANACO_SPRAWY_KATALOG", str(korzen))
    monkeypatch.setenv("DANACO_KANCELARIA_KATALOG", str(kanc))
    return korzen, kanc


@pytest.fixture
def narzedzia_akta(magazyn):
    """Zarejestrowane, opakowane w odpowiedź narzędzia rodziny akta."""
    from serwer.narzedzia.akta import narzedzia_akt
    from serwer.rdzen.kontekst import KontekstSerwera
    from serwer.rdzen.rejestr import RejestrNarzedzi

    kontekst = KontekstSerwera()
    kontekst.rejestr_narzedzi = RejestrNarzedzi()
    kol = _Kolektor()
    narzedzia_akt.register(kol, kontekst)
    return kol.narzedzia


# ═════════════════════════ (a) zaloz nadaje id ══════════════════════════════
def test_zaloz_nadaje_stale_id(magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-A"
    a = Akta(teczka, "I C 1/25")
    a.zaloz()
    assert a.id_sprawy and len(a.id_sprawy) == 32

    # utrwalone w nagłówku stanu (odczyt świeżą instancją)
    assert Akta(teczka, "I C 1/25").id_sprawy == a.id_sprawy

    # niezmienne przy ponownym (idempotentnym) założeniu
    a2 = Akta(teczka, "I C 1/25")
    a2.zaloz()
    assert a2.id_sprawy == a.id_sprawy


# ═════════════════════════ (b) rozwiaz z indeksu ════════════════════════════
def test_rozwiaz_teczke_z_indeksu(magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-B"
    a = Akta(teczka, "II K 2/25")
    a.zaloz()
    zaindeksuj_lokalizacje_akt(a)

    znaleziona = rozwiaz_teczke(a.id_sprawy)
    assert znaleziona.resolve() == teczka.resolve()

    wpis = Repertorium().lokalizacja(a.id_sprawy)
    assert wpis is not None
    assert wpis["sciezka_wzgledna"] == "sprawa-B"        # względem korzenia magazynu
    assert wpis["sygnatura_biezaca"] == "II K 2/25"


# ═════════════════════ (c) zmiana nazwy folderu + samonaprawa ═══════════════
def test_rozwiaz_teczke_po_zmianie_nazwy_folderu(magazyn):
    korzen, _ = magazyn
    stara = korzen / "stara-nazwa"
    a = Akta(stara, "III Ca 3/25")
    a.zaloz()
    zaindeksuj_lokalizacje_akt(a)
    idp = a.id_sprawy

    # symulacja ręcznej zmiany nazwy folderu = przeniesienie katalogu
    nowa = korzen / "nowa-nazwa"
    shutil.move(str(stara), str(nowa))

    # indeks wciąż wskazuje starą (nieistniejącą) ścieżkę → fallback: skan magazynu
    znaleziona = rozwiaz_teczke(idp)
    assert znaleziona.resolve() == nowa.resolve()

    # samonaprawa: indeks dopisał aktualną ścieżkę
    wpis = Repertorium().lokalizacja(idp)
    assert wpis["sciezka_wzgledna"] == "nowa-nazwa"


# ═════════════════════════ (d) migracja v2 → v3 ═════════════════════════════
def test_migracja_v2_v3_nadaje_id(magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-D"
    a = Akta(teczka, "IV P 4/25")
    a.zaloz()

    # cofnięcie stanu do schematu v2 bez id_sprawy (symulacja sprawy sprzed zmiany)
    stan_plik = teczka / podfolder_rejestr() / PLIK_STAN
    dane = json.loads(stan_plik.read_text(encoding="utf-8"))
    dane["schemat"] = SCHEMAT_PREFIKS + "2"
    dane.pop("id_sprawy", None)
    stan_plik.write_text(json.dumps(dane, ensure_ascii=False), encoding="utf-8")

    # pierwsze otwarcie → migracja v2→v3 nadaje id (idempotentnie)
    mapa = Akta(teczka, "IV P 4/25").mapa_stanu()
    assert mapa["id_sprawy"] and len(mapa["id_sprawy"]) == 32

    po = json.loads(stan_plik.read_text(encoding="utf-8"))
    assert po["schemat"] == SCHEMAT_STAN
    assert po["id_sprawy"] == mapa["id_sprawy"]


def test_zaindeksuj_magazyn_idempotentny(magazyn):
    korzen, _ = magazyn
    a = Akta(korzen / "sprawa-M1", "V GC 5/25")
    a.zaloz()
    b = Akta(korzen / "sprawa-M2", "V GC 6/25")
    b.zaloz()

    wynik = zaindeksuj_magazyn()
    assert wynik["przetworzone"] == 2
    assert wynik["zaindeksowane"] == 2
    assert wynik["niezindeksowane"] == 0

    # obie sprawy odnajdywalne po id
    assert rozwiaz_teczke(a.id_sprawy).resolve() == (korzen / "sprawa-M1").resolve()
    assert rozwiaz_teczke(b.id_sprawy).resolve() == (korzen / "sprawa-M2").resolve()


# ═════════════════════════ (e) wsteczna zgodność ════════════════════════════
def test_wsteczna_zgodnosc_po_teczce(magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-E"
    a = Akta(teczka, "VI Nc 6/25")
    a.zaloz()
    a.zapisz_ustalenie("fakty", [{"id": "F1", "tresc": "x"}], etap="Analiza")

    # stare wywołanie po teczka_sprawy (bez id) — bez zmian
    assert Akta(teczka, "VI Nc 6/25").odczytaj_ustalenie("fakty") == [{"id": "F1", "tresc": "x"}]


def test_resolver_narzedzi_id_albo_teczka(magazyn):
    from serwer.narzedzia.akta.narzedzia_akt import _akta_rozwiazana
    korzen, _ = magazyn
    teczka = korzen / "sprawa-R"
    a = Akta(teczka, "VII Nc 7/25")
    a.zaloz()
    zaindeksuj_lokalizacje_akt(a)

    # po id — brakującą sygnaturę czyta z nagłówka stanu
    ak = _akta_rozwiazana("", "", id_sprawy=a.id_sprawy)
    assert ak.teczka_sprawy.resolve() == teczka.resolve()
    assert ak.sygnatura == "VII Nc 7/25"

    # po teczce (jak dotąd)
    ak2 = _akta_rozwiazana(str(teczka), "VII Nc 7/25")
    assert ak2.teczka_sprawy.resolve() == teczka.resolve()


# ═══════════════ warstwa narzędzi: zaloz zwraca id, zmiana oznaczenia ════════
def test_tool_zaloz_zwraca_id_i_indeksuje(narzedzia_akta, magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-T"
    odp = narzedzia_akta["akta_zaloz"](str(teczka), "VIII K 8/25")
    assert odp["ok"] is True, odp
    idp = odp["dane"]["id_sprawy"]
    assert idp and len(idp) == 32
    assert Repertorium().lokalizacja(idp) is not None


def test_tool_zmien_oznaczenie_zachowuje_id(narzedzia_akta, magazyn):
    korzen, _ = magazyn
    teczka = korzen / "sprawa-Z"
    odp = narzedzia_akta["akta_zaloz"](str(teczka), "IX C 9/25")
    idp = odp["dane"]["id_sprawy"]

    # zmiana nazwy folderu + sygnatury; id niezmienne
    odp2 = narzedzia_akta["akta_zmien_oznaczenie"](idp, "sprawa-Z-nowa", "IX C 9/25 popr")
    assert odp2["ok"] is True, odp2
    assert odp2["dane"]["id_sprawy"] == idp
    assert odp2["dane"]["sygnatura"] == "IX C 9/25 popr"

    # stary katalog zniknął, sprawa odnajdywalna po id pod nową nazwą
    assert not (korzen / "sprawa-Z").exists()
    znaleziona = rozwiaz_teczke(idp)
    assert znaleziona.name == "sprawa-Z-nowa"

    # mapa stanu po id niesie nową sygnaturę
    mapa = narzedzia_akta["akta_mapa_stanu"]("", "", idp)
    assert mapa["ok"] is True
    assert mapa["dane"]["sygnatura"] == "IX C 9/25 popr"
    assert mapa["dane"]["id_sprawy"] == idp
