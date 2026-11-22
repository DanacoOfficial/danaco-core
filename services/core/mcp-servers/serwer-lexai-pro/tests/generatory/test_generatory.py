# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Testy regresyjne warstwy generatorow (serwer/narzedzia/generatory).

Kontrakt sprawdzany dla kazdego z 10 narzedzi ``zloz_*``:
  * odpowiedz sukcesu na danych syntetycznych,
  * niepusty plik wynikowy (DOCX albo PDF),
  * lagodna degradacja: brak programu PDF -> DOCX z ostrzezeniem (nie blad),
  * brak tresci -> odpowiedz bledu BRAK_DANYCH_DOKUMENTU (zarzadzenie, pismo,
    opracowanie bez blokow),
  * generator nie zmienia tresci przekazanego kontekstu (ctx).

Dane wejsciowe sa w pelni syntetyczne. Baza lex.db i szablony/firmowe/
oznaczenia.json moga byc nieobecne — objawia sie to wylacznie ostrzezeniami
konfiguracyjnymi w odpowiedzi sukcesu, co testy toleruja.
"""
from __future__ import annotations

import copy
import os

import pytest

from conftest import sprawdz_odpowiedz

from serwer.narzedzia.generatory import narzedzia_generatorow as G
from serwer.narzedzia.generatory.wspolne.odpowiedz import BLAD_BRAK_DANYCH

# Fragment ostrzezenia sygnalizujacego degradacje skladu PDF -> DOCX.
_DEGRADACJA = "sklad PDF niewykonany"


def _ctx_pelny() -> dict:
    """Buduje kompletny, syntetyczny kontekst dla wszystkich generatorow."""
    return {
        "meta": {"sygnatura": "SYNT-1/2026", "data_gen": "2026-07-07"},
        "tytul": "Opracowanie syntetyczne",
        "akta": {
            "rekonstrukcja_warstwy": {
                "W1_chronologia": [
                    {"data": "2026-01-02", "zdarzenie": "zdarzenie testowe"},
                ],
                "W2_mapa_faktow": [
                    {"fakt": "fakt testowy", "status": "sporny",
                     "dowody": ["k. 1"]},
                ],
            },
        },
        "bloki": [
            {"naglowek": "Sekcja I", "tresc": "Tresc syntetyczna pierwsza."},
            {"naglowek": "Sekcja II", "tresc": "Tresc syntetyczna druga."},
        ],
        "zarzadzenie": {"tresc": "Zarzadzam przeprowadzenie czynnosci."},
        "pismo": {
            "komparycja": "Sad Rejonowy w miejscowosci; powod; pozwany",
            "tytul": "Pozew o zaplate",
            "petitum": "Wnosze o zasadzenie kwoty 1000 zl.",
            "uzasadnienie": "Roszczenie wynika z umowy syntetycznej.",
            "konkluzja": "Wnosze jak w petitum.",
        },
    }


# Generatory jednoplikowe: (nazwa, oczekiwano_pdf).
# oczekiwano_pdf=False dla pisma procesowego — z zalozenia edytowalny DOCX.
_GENERATORY_PLIK = [
    ("zloz_odpis_karty_sprawy", True),
    ("zloz_odpis_mapy_sprawy", True),
    ("zloz_analize_prawna", True),
    ("zloz_memorandum_sprawy", True),
    ("zloz_opracowanie", True),
    ("zloz_konspekt", True),
    ("zloz_zarzadzenie", True),
    ("zloz_pismo_procesowe", False),
    ("zloz_pismo_procesowe_pdf", True),
]


@pytest.mark.parametrize("nazwa, oczekiwano_pdf", _GENERATORY_PLIK)
def test_generator_daje_odpowiedz_i_niepusty_plik(tmp_path, nazwa, oczekiwano_pdf):
    """Kazdy generator daje odpowiedź sukcesu i realny, niepusty plik."""
    fn = getattr(G, nazwa)
    sciezka = str(tmp_path / f"{nazwa}.pdf")
    kop = sprawdz_odpowiedz(fn(_ctx_pelny(), sciezka))
    assert kop["ok"] is True, f"{nazwa}: oczekiwano sukcesu, otrzymano {kop.get('blad')}"

    dane = kop["dane"]
    postac = dane["postac"]
    assert postac in ("pdf", "docx"), f"{nazwa}: nieznana postac {postac}"

    plik = dane["sciezka"]
    assert os.path.isfile(plik), f"{nazwa}: brak pliku wynikowego {plik}"
    assert os.path.getsize(plik) > 0, f"{nazwa}: plik wynikowy jest pusty"
    # Postac pliku musi odpowiadac rozszerzeniu deklarowanemu w danych.
    assert plik.lower().endswith("." + postac)

    # Lagodna degradacja: gdy oczekiwano PDF, a powstal DOCX (brak programu
    # skladu) — musi pojawic sie ostrzezenie, a NIE blad.
    if oczekiwano_pdf and postac == "docx":
        assert any(_DEGRADACJA in o for o in kop["ostrzezenia"]), (
            f"{nazwa}: degradacja do DOCX bez ostrzezenia")
    # Pismo procesowe z zalozenia jest DOCX — degradacja nie jest zglaszana.
    if nazwa == "zloz_pismo_procesowe":
        assert not any(_DEGRADACJA in o for o in kop["ostrzezenia"])


def test_pakiet_opracowan_daje_cztery_niepuste_pliki(tmp_path):
    """zloz_opracowania_sprawy sklada cztery opracowania jako realne pliki."""
    kop = sprawdz_odpowiedz(G.zloz_opracowania_sprawy(_ctx_pelny(), str(tmp_path)))
    assert kop["ok"] is True
    opracowania = kop["dane"]["opracowania"]
    assert len(opracowania) == 4, "pakiet liczy cztery opracowania"
    for poz in opracowania:
        assert poz["postac"] in ("pdf", "docx")
        assert os.path.isfile(poz["sciezka"])
        assert os.path.getsize(poz["sciezka"]) > 0


def test_lagodna_degradacja_bez_silnika_pdf(tmp_path, monkeypatch):
    """Bez programu skladu PDF generator degraduje do DOCX z ostrzezeniem.

    Wymuszamy brak programu: neutralizujemy detekcje LibreOffice i czyscimy
    zmienne wskazujace binarke. Wynik musi byc DOCX + ostrzezenie, nie blad.
    """
    import serwer.narzedzia.generatory.wspolne.sklad_pdf as sklad
    monkeypatch.setattr(sklad, "wykryj_libreoffice", lambda: None)
    monkeypatch.delenv("SOFFICE_CMD", raising=False)
    monkeypatch.delenv("LIBREOFFICE_CMD", raising=False)
    # docx2pdf dziala tylko z MS Word; w srodowisku CI zwykle nieobecny —
    # jesli obecny, degradacja moze nie zajsc, wowczas pomijamy asercje o DOCX.
    sciezka = str(tmp_path / "degrad.pdf")
    kop = sprawdz_odpowiedz(G.zloz_analize_prawna(_ctx_pelny(), sciezka))
    assert kop["ok"] is True
    if kop["dane"]["postac"] == "docx":
        assert any(_DEGRADACJA in o for o in kop["ostrzezenia"])
        assert kop["dane"]["sciezka"].lower().endswith(".docx")
    assert os.path.getsize(kop["dane"]["sciezka"]) > 0


# ── Brak tresci -> odpowiedz bledu BRAK_DANYCH_DOKUMENTU ──────────────────────

def test_zarzadzenie_bez_tresci_daje_blad(tmp_path):
    ctx = _ctx_pelny()
    ctx["zarzadzenie"] = {}
    kop = sprawdz_odpowiedz(G.zloz_zarzadzenie(ctx, str(tmp_path / "z.pdf")))
    assert kop["ok"] is False
    assert kop["blad"]["kod"] == BLAD_BRAK_DANYCH


def test_pismo_bez_tresci_daje_blad(tmp_path):
    ctx = _ctx_pelny()
    ctx["pismo"] = {}
    kop = sprawdz_odpowiedz(G.zloz_pismo_procesowe(ctx, str(tmp_path / "p.docx")))
    assert kop["ok"] is False
    assert kop["blad"]["kod"] == BLAD_BRAK_DANYCH


def test_pismo_pdf_bez_tresci_daje_blad(tmp_path):
    ctx = _ctx_pelny()
    ctx["pismo"] = {}
    kop = sprawdz_odpowiedz(G.zloz_pismo_procesowe_pdf(ctx, str(tmp_path / "p.pdf")))
    assert kop["ok"] is False
    assert kop["blad"]["kod"] == BLAD_BRAK_DANYCH


def _ctx_pismo_szablon(klasa: str) -> dict:
    """Kompletny, FIKCYJNY kontekst pisma (nowy model danych markerow).

    Dane sa wymyslone (fikcyjny sad, fikcyjna sygnatura) — nie dotykaja zadnych
    rzeczywistych akt. Sluza sprawdzeniu wypelniania dedykowanego szablonu."""
    return {
        "meta": {"sporzadzajacy": "Dariusz Naharnowicz"},
        "pismo": {
            "klasa": klasa,
            "data": "7 lipca 2026",
            "odbiorca": {
                "sad": "Sąd Rejonowy w Fikcyjnowie",
                "wydzial": "I Wydział Cywilny",
                "adres": "ul. Fikcyjna 1",
                "kod_miasto": "00-000 Fikcyjnów",
            },
            "sygnatura": "I C 999/26",
            "sad_i_wydzial": "Sąd Rejonowy w Fikcyjnowie, I Wydział Cywilny",
            "rola": "POWÓD",
            "strona_przeciwna": {
                "rola": "POZWANY",
                "imie_nazwisko": "Jan Fikcyjny",
                "adres": "ul. Testowa 2",
                "kod_miasto": "11-111 Testowo",
                "pesel": "00000000000",
            },
            "tytul": "POZEW O ZAPŁATĘ",
            "podtytul": "w postępowaniu zwykłym",
            "podstawa": {
                "prawna": "art. 720 § 1 k.c.",
                "faktyczna": "Strony zawarły umowę pożyczki.",
            },
            "wprowadzenie": "Niniejszym wnosi się pozew o zapłatę.",
            "petitum": ["zasądzenie kwoty 1000 zł", "zasądzenie kosztów procesu"],
            "uzasadnienie": [
                {"tytul": "Stan faktyczny", "tresc": "Opis faktów.\nDrugi akapit."},
                {"tytul": "Ocena prawna", "tresc": "Ocena prawna roszczenia."},
            ],
            "konkluzja": "Wnosi się jak w petitum.",
            "zalaczniki": ["odpis pozwu", "dowód uiszczenia opłaty"],
            "bibliografia": [
                "T. Fikcyjny, Prawo pożyczki, Fikcyjnów 2020",
                "Wyrok SN z 1 stycznia 2020 r., I CSK 1/20 (fikcyjny)",
            ],
        },
    }


@pytest.mark.parametrize("klasa", ["obszerne", "krotkie"])
def test_pismo_wypelnia_szablon_bez_surowych_markerow(tmp_path, klasa):
    """Pismo skladane przez wypelnienie realnego szablonu repo (obszerne/krotkie):
    (a) zero surowych markerow [ ] (poza swiadomymi adnotacjami),
    (b) obecnosc stylow nazwanych z szablonu (TYTUŁ, Heading 1),
    (c) zachowanie stopki (marker sygnatury podstawiony),
    (d) plik .docx otwiera sie poprawnie."""
    from docx import Document

    from serwer.narzedzia.generatory.pismo import pismo as _pismo

    kop = sprawdz_odpowiedz(
        G.zloz_pismo_procesowe(_ctx_pismo_szablon(klasa), str(tmp_path / "p.docx")))
    assert kop["ok"] is True, kop.get("blad")
    plik = kop["dane"]["sciezka"]
    assert plik.lower().endswith(".docx")

    doc = Document(plik)  # (d) — otwiera sie poprawnie
    # (a) — brak surowych markerow (adnotacje [do uzupełnienia: ...] pominiete)
    assert _pismo.waliduj_brak_markerow(doc) == []
    # (b) — style nazwane z szablonu obecne w wyniku
    style = {p.style.name for p in doc.paragraphs if p.style}
    assert "TYTUŁ" in style
    assert "Heading 1" in style
    # tresc sekcji wstawiona pod naglowkiem petitum (numeracja z tabem —
    # wciecie wiszace: "1.\t{tresc}")
    teksty = [p.text for p in doc.paragraphs]
    # pierwsza litera pozycji petitum jest kapitalizowana ("zasądzenie" ->
    # "Zasądzenie") — patrz test_pismo_petitum_pierwsza_litera_wielka
    assert any(t.startswith("1.\tZasądzenie kwoty 1000 zł") for t in teksty)
    # tytul rozdzialu uzasadnienia stylem Heading 2
    assert any(p.style and p.style.name == "Heading 2"
               and "Stan faktyczny" in p.text for p in doc.paragraphs)
    # (c) — stopka zachowana, marker sygnatury podstawiony (bez surowego [sygn.])
    stopka = doc.sections[0].footer.paragraphs[0].text
    assert "I C 999/26" in stopka
    assert "[sygn.]" not in stopka


def test_pismo_obszerne_ma_wiecej_sekcji_niz_krotkie(tmp_path):
    """Klasa 'obszerne' renderuje sekcje podstawy/wstepu/konkluzji; 'krotkie'
    ich nie dorabia (renderuje tylko sekcje obecne w swoim szablonie)."""
    from docx import Document

    obsz = G.zloz_pismo_procesowe(_ctx_pismo_szablon("obszerne"),
                                  str(tmp_path / "obszerne.docx"))
    krot = G.zloz_pismo_procesowe(_ctx_pismo_szablon("krotkie"),
                                  str(tmp_path / "krotkie.docx"))
    t_obsz = "\n".join(p.text for p in Document(obsz["dane"]["sciezka"]).paragraphs)
    t_krot = "\n".join(p.text for p in Document(krot["dane"]["sciezka"]).paragraphs)
    # podstawa prawna wystepuje w obszernym, nie w krotkim (brak sekcji w szablonie)
    assert "art. 720" in t_obsz
    assert "art. 720" not in t_krot
    # petitum i uzasadnienie sa w obu
    assert "Zasądzenie kwoty 1000 zł" in t_obsz
    assert "Zasądzenie kwoty 1000 zł" in t_krot


def test_pismo_marker_pozycyjny_rola_kolejnoscia(tmp_path):
    """Marker pozycyjny [ROLA PROCESOWA] (2x) podstawia sie kolejka: najpierw
    rola nadawcy, potem rola strony przeciwnej."""
    from docx import Document

    out = G.zloz_pismo_procesowe(_ctx_pismo_szablon("obszerne"),
                                 str(tmp_path / "p.docx"))
    teksty = [p.text for p in Document(out["dane"]["sciezka"]).paragraphs]
    role = [t for t in teksty if t.startswith("POWÓD") or t.startswith("POZWANY")]
    assert role[0].startswith("POWÓD")     # nadawca — pierwszy
    assert role[1].startswith("POZWANY")   # strona przeciwna — drugi


def _run_all_caps(run) -> bool:
    """True, gdy run niesie w:caps (WIELKIE LITERY) — czyta atrybut wprost z XML
    (run.font.all_caps zwraca None, gdy dziedziczone; tu sprawdzamy jawne
    ustawienie nalozone przez generator)."""
    from docx.oxml.ns import qn
    rpr = run._element.rPr
    if rpr is None:
        return False
    c = rpr.find(qn("w:caps"))
    if c is None:
        return False
    return c.get(qn("w:val")) not in ("0", "false")


def _znajdz_akapit(akapity, podciag):
    for p in akapity:
        if podciag in p.text:
            return p
    return None


@pytest.mark.parametrize("klasa", ["obszerne", "krotkie"])
def test_pismo_formatowanie_A_do_K(tmp_path, klasa):
    """Wierne oddanie formatowania szablonu Prowadzacego — punkty A–K:
      A. nazwa sadu + wydzial odbiorcy WIELKIMI LITERAMI (all_caps),
      B. [sad i wydzial] pod sygnatura KURSYWA,
      C. dane strony przeciwnej (imie/nazwisko, adres, kod+miasto) KURSYWA,
      D. tytul WIELKIMI LITERAMI, E. podtytul WIELKIMI LITERAMI,
      F. petitum/zalaczniki/bibliografia z wcieciem wiszacym (li>0, fli<0),
      J. proza i pozycje petitum justowane obustronnie,
      K. tytuly rozdzialow uzasadnienia WIELKIMI LITERAMI,
      G. bibliografia wypelniona gdy podana,
      H. 'Spis treści' i 'Bibliografia' NADAL obecne (nie usuniete).
    Dane sa FIKCYJNE."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    from serwer.narzedzia.generatory.pismo import pismo as _pismo

    out = G.zloz_pismo_procesowe(_ctx_pismo_szablon(klasa), str(tmp_path / "p.docx"))
    plik = out["dane"]["sciezka"]
    doc = Document(plik)
    body_stopka = _pismo._akapity_body_i_stopki(doc)
    glebokie = _pismo._akapity_glebokie(doc)

    # A — nazwa sadu odbiorcy oraz wydzial: WIELKIE LITERY (all_caps na runie)
    p_sad = _znajdz_akapit(body_stopka, "Fikcyjnowie")
    assert p_sad is not None and _run_all_caps(p_sad.runs[0]), "A: nazwa sadu bez all_caps"
    p_wydz = _znajdz_akapit(body_stopka, "I Wydział Cywilny")
    assert p_wydz is not None and _run_all_caps(p_wydz.runs[0]), "A: wydzial bez all_caps"

    # B — [sad i wydzial] pod sygnatura: KURSYWA
    p_syg = _znajdz_akapit(body_stopka, "Sąd Rejonowy w Fikcyjnowie, I Wydział")
    assert p_syg is not None and p_syg.runs[0].font.italic is True, "B: brak kursywy"

    # C — nazwa strony przeciwnej WIELKIMI LITERAMI + POGRUBIONA (jak nadawca),
    #     NIE kursywa; dane adresowe strony przeciwnej zwykle (nie caps, nie kursywa).
    p_prz = _znajdz_akapit(body_stopka, "Jan Fikcyjny")
    assert p_prz is not None
    assert _run_all_caps(p_prz.runs[0]), "C: nazwa strony przeciwnej bez wielkich liter"
    assert p_prz.runs[0].font.bold is True, "C: nazwa strony przeciwnej nie jest pogrubiona"
    assert p_prz.runs[0].font.italic is not True, "C: nazwa strony przeciwnej nie powinna byc kursywa"
    for sub in ("ul. Testowa 2", "11-111 Testowo"):
        p = _znajdz_akapit(body_stopka, sub)
        assert p is not None and p.runs[0].font.italic is not True, \
            f"C: {sub!r} nie powinno byc kursywa"
        assert not _run_all_caps(p.runs[0]), f"C: {sub!r} nie powinno byc wielkimi literami"
    # kod+miasto ODBIORCY (pierwsze wystapienie) rowniez nie jest kursywa
    p_odb_kod = _znajdz_akapit(body_stopka, "00-000 Fikcyjnów")
    assert p_odb_kod is not None
    assert p_odb_kod.runs[0].font.italic is not True, "C: kod odbiorcy nie powinien byc kursywa"

    # D/E — tytul i podtytul: WIELKIE LITERY (all_caps na runie)
    p_tyt = _znajdz_akapit(body_stopka, "POZEW O ZAPŁATĘ")
    assert p_tyt is not None and _run_all_caps(p_tyt.runs[0]), "D: tytul bez all_caps"
    p_pod = _znajdz_akapit(body_stopka, "w postępowaniu zwykłym")
    assert p_pod is not None and _run_all_caps(p_pod.runs[0]), "E: podtytul bez all_caps"

    # F/J — pozycje petitum: wciecie wiszace (li>0, fli<0) i justowanie
    poz_pet = [p for p in doc.paragraphs if p.text.startswith(("1.\t", "2.\t"))
               and "asądzenie" in p.text]
    assert poz_pet, "F: brak pozycji petitum z tabem"
    for p in poz_pet:
        pf = p.paragraph_format
        assert pf.left_indent is not None and pf.left_indent > 0, "F: brak left_indent"
        assert pf.first_line_indent is not None and pf.first_line_indent < 0, "F: brak wciecia wiszacego"
        assert pf.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY, "J: petitum niejustowane"

    # K — tytuly rozdzialow uzasadnienia (Heading 2): WIELKIE LITERY
    poz_uz = [p for p in doc.paragraphs if p.style and p.style.name == "Heading 2"
              and ("Stan faktyczny" in p.text or "Ocena prawna" in p.text)]
    assert poz_uz, "K: brak tytulow rozdzialow uzasadnienia"
    for p in poz_uz:
        assert _run_all_caps(p.runs[0]), f"K: tytul rozdzialu {p.text!r} bez all_caps"

    # G — bibliografia wypelniona (w kontrolce w:sdt, poza doc.paragraphs);
    #     pozycje z wcieciem wiszacym i justowaniem
    biblio = [p for p in glebokie if "Prawo pożyczki" in p.text or "I CSK 1/20" in p.text]
    assert biblio, "G: bibliografia nie zostala wypelniona"
    for p in biblio:
        pf = p.paragraph_format
        assert pf.left_indent is not None and pf.left_indent > 0, "F: bibliografia bez left_indent"
        assert pf.first_line_indent is not None and pf.first_line_indent < 0, "F: bibliografia bez wciecia wiszacego"
        assert pf.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY, "J: bibliografia niejustowana"

    # H — 'Spis treści' i 'Bibliografia' NADAL obecne (nie usuniete)
    teksty_gleb = [p.text for p in glebokie]
    assert any(t.strip() == "Bibliografia" for t in teksty_gleb), "H: brak naglowka Bibliografia"
    assert any("Spis treści" in t for t in teksty_gleb), "H: brak Spisu treści"


@pytest.mark.parametrize("klasa", ["obszerne", "krotkie"])
def test_pismo_petitum_pierwsza_litera_wielka(tmp_path, klasa):
    """Uwaga 8: pierwsza litera kazdej pozycji petitum (i zalacznikow) jest
    kapitalizowana. Dane wejsciowe 'zasądzenie...' -> 'Zasądzenie...'."""
    from docx import Document

    out = G.zloz_pismo_procesowe(_ctx_pismo_szablon(klasa), str(tmp_path / "p.docx"))
    teksty = [p.text for p in Document(out["dane"]["sciezka"]).paragraphs]
    poz = [t for t in teksty if t.startswith(("1.\t", "2.\t"))]
    petita = [t for t in poz if "asądzenie" in t]
    assert petita, "brak pozycji petitum"
    for t in petita:
        tresc = t.split("\t", 1)[1]
        assert tresc[:1].isupper(), f"petitum nie zaczyna sie wielka litera: {t!r}"


@pytest.mark.parametrize("klasa", ["obszerne", "krotkie"])
def test_pismo_strona_przeciwna_caps_bold_bez_kursywy(tmp_path, klasa):
    """Uwaga 3 + uzup.1: nazwa strony przeciwnej WIELKIMI LITERAMI (all_caps) i
    POGRUBIONA (jak nadawca), NIE kursywa. Rodziny czcionki nie narzucamy."""
    from docx import Document

    from serwer.narzedzia.generatory.pismo import pismo as _pismo

    out = G.zloz_pismo_procesowe(_ctx_pismo_szablon(klasa), str(tmp_path / "p.docx"))
    doc = Document(out["dane"]["sciezka"])
    p = _znajdz_akapit(_pismo._akapity_body_i_stopki(doc), "Jan Fikcyjny")
    assert p is not None, "brak akapitu nazwy strony przeciwnej"
    assert _run_all_caps(p.runs[0]), "nazwa strony przeciwnej bez wielkich liter"
    assert p.runs[0].font.bold is True, "nazwa strony przeciwnej nie jest pogrubiona"
    assert p.runs[0].font.italic is not True, "nazwa strony przeciwnej jest kursywa"


@pytest.mark.parametrize("klasa", ["obszerne", "krotkie"])
def test_pismo_proza_dziedziczy_motyw_bez_narzucania(tmp_path, klasa):
    """Uwaga 5 (KOREKTA): generator NIE narzuca rodziny czcionki. Proza sekcji i
    wstawiane pozycje (petitum, bibliografia) oraz markery Normal (adres, kod,
    pesel) dziedzicza motyw (Cambria) — run NIE ma jawnego ``w:ascii``
    (font.name is None). Komparycja pozostaje Garamondem, bo run niesie Garamond
    ze stylu Komparycja 1 (nie ruszamy go)."""
    from docx import Document

    from serwer.narzedzia.generatory.pismo import pismo as _pismo

    out = G.zloz_pismo_procesowe(_ctx_pismo_szablon(klasa), str(tmp_path / "p.docx"))
    doc = Document(out["dane"]["sciezka"])
    body = _pismo._akapity_body_i_stopki(doc)
    glebokie = _pismo._akapity_glebokie(doc)

    # Proza/markery Normal oraz wstawiane pozycje — BEZ jawnej rodziny (dziedzicza
    # motyw = Cambria). font.name is None oznacza brak jawnego ``w:ascii``.
    kontrolne = ["ul. Fikcyjna 1", "00-000 Fikcyjnów",  # adres/kod odbiorcy
                 "ul. Testowa 2", "11-111 Testowo",       # adres/kod str. przeciwnej
                 "00000000000",                            # pesel str. przeciwnej
                 "Zasądzenie kwoty 1000 zł"]               # pozycja petitum
    for sub in kontrolne:
        p = _znajdz_akapit(body, sub)
        assert p is not None, f"brak akapitu {sub!r}"
        assert p.runs[0].font.name is None, \
            f"run {sub!r} ma narzucona rodzine {p.runs[0].font.name!r} (ma dziedziczyc motyw)"

    # pozycja bibliografii (w kontrolce w:sdt) — rowniez bez narzuconej rodziny
    b = _znajdz_akapit(glebokie, "Prawo pożyczki")
    assert b is not None and b.runs[0].font.name is None, \
        "run bibliografii ma narzucona rodzine (ma dziedziczyc motyw)"


@pytest.mark.parametrize("klasa", ["obszerne", "krotkie"])
def test_pismo_nazwa_sadu_wciecie_od_ramki(tmp_path, klasa):
    """Uwaga 1: akapit nazwy sadu odbiorcy ma wciecie od lewej (waska kolumna po
    prawej), by dluga nazwa zawijala sie, a nie nachodzila na ramke pieczeci."""
    from docx import Document

    from serwer.narzedzia.generatory.pismo import pismo as _pismo

    out = G.zloz_pismo_procesowe(_ctx_pismo_szablon(klasa), str(tmp_path / "p.docx"))
    doc = Document(out["dane"]["sciezka"])
    p = _znajdz_akapit(_pismo._akapity_body_i_stopki(doc), "Fikcyjnowie")
    assert p is not None, "brak akapitu nazwy sadu odbiorcy"
    assert p.paragraph_format.left_indent is not None \
        and p.paragraph_format.left_indent > 0, "nazwa sadu bez wciecia od ramki"


@pytest.mark.parametrize("klasa", ["obszerne", "krotkie"])
def test_pismo_brak_pustej_ostatniej_strony(tmp_path, klasa):
    """Uwaga 4: brak koncowych pustych akapitow tuz przed finalnym w:sectPr
    (usunieta pusta ostatnia strona / poprawny licznik stron). Spis tresci i
    bibliografia pozostaja obecne."""
    from docx import Document
    from docx.oxml.ns import qn

    from serwer.narzedzia.generatory.pismo import pismo as _pismo

    out = G.zloz_pismo_procesowe(_ctx_pismo_szablon(klasa), str(tmp_path / "p.docx"))
    doc = Document(out["dane"]["sciezka"])
    body = doc.element.body
    kids = list(body)
    sect = body.find(qn("w:sectPr"))
    assert sect is not None, "brak finalnego sectPr"
    poprzedni = kids[kids.index(sect) - 1]
    # element bezposrednio przed sectPr NIE moze byc pustym akapitem
    assert not (poprzedni.tag == qn("w:p") and _pismo._akapit_pusty(poprzedni)), \
        "pusty akapit przed finalnym sectPr (ryzyko pustej ostatniej strony)"

    # spis tresci i bibliografia nadal obecne (nie usuniete przy przycinaniu)
    teksty = [p.text for p in _pismo._akapity_glebokie(doc)]
    assert any(t.strip() == "Bibliografia" for t in teksty), "usunieto Bibliografie"
    assert any("Spis treści" in t for t in teksty), "usunieto Spis treści"


@pytest.mark.parametrize("klasa", ["obszerne", "krotkie"])
def test_pismo_czcionki_zgodne_z_szablonem(tmp_path, klasa):
    """Uwaga 1 (KOREKTA kierunku): szablon CELOWO uzywa dwoch krojow. Generator
    NIE narzuca rodziny — dziedziczy style i motyw:
      * Heading 1 (naglowki A–G) = Garamond (jawnie w stylu),
      * Heading 2 (C.1, C.2, tytuly rozdzialow uzasadnienia) = motyw (Cambria);
        run NIE ma jawnego ``w:ascii`` (font.name None), C.1 i C.2 IDENTYCZNE."""
    from docx import Document

    out = G.zloz_pismo_procesowe(_ctx_pismo_szablon(klasa), str(tmp_path / "p.docx"))
    doc = Document(out["dane"]["sciezka"])

    # Heading 1 = Garamond (jawnie w stylu nazwanym)
    assert doc.styles["Heading 1"].font.name == "Garamond", \
        "Heading 1 nie jest Garamondem w stylu"
    # Heading 2 = motyw (Cambria) — styl bez jawnej rodziny
    assert doc.styles["Heading 2"].font.name is None, \
        "Heading 2 ma jawna rodzine w stylu (ma dziedziczyc motyw = Cambria)"

    # Nagłówki Heading 2 (statyczne C.x + wstawiane tytuly) — runy BEZ narzuconej
    # rodziny (dziedzicza motyw Cambria), a nie wymuszony Garamond.
    h2 = [p for p in doc.paragraphs
          if p.style and p.style.name == "Heading 2" and p.text.strip()]
    assert h2, "brak nagłówków Heading 2 do sprawdzenia"
    for p in h2:
        for r in p.runs:
            if r.text.strip():
                assert r.font.name is None, \
                    f"Heading 2 {p.text[:24]!r} ma narzucona rodzine {r.font.name!r}"

    # C.1 i C.2 IDENTYCZNE pod wzgledem rodziny (obie None -> motyw)
    if klasa == "obszerne":
        c1 = _znajdz_akapit(doc.paragraphs, "PODSTAWA PRAWA")
        c2 = _znajdz_akapit(doc.paragraphs, "PODSTAWA FAKTYCZNA")
        assert c1 is not None and c2 is not None, "brak nagłówków C.1/C.2"
        assert c1.runs[0].font.name == c2.runs[0].font.name, "C.1 i C.2 rozne rodziny"


@pytest.mark.parametrize("klasa", ["obszerne", "krotkie"])
def test_pismo_wydzial_mniejszy_od_nazwy_sadu(tmp_path, klasa):
    """Uwaga 2: wydzial odbiorcy ([WYDZIAŁ]) ma mniejszy rozmiar niz nazwa sadu
    (styl Komparycja 1 = 14 pt); zachowuje wielkie litery i Garamond."""
    from docx import Document
    from docx.shared import Pt

    from serwer.narzedzia.generatory.pismo import pismo as _pismo

    out = G.zloz_pismo_procesowe(_ctx_pismo_szablon(klasa), str(tmp_path / "p.docx"))
    doc = Document(out["dane"]["sciezka"])
    body = _pismo._akapity_body_i_stopki(doc)
    p_wydz = _znajdz_akapit(body, "I Wydział Cywilny")
    p_sad = _znajdz_akapit(body, "Fikcyjnowie")
    assert p_wydz is not None and p_sad is not None, "brak akapitu odbiorcy"
    # rozmiar nazwy sadu: jawny na runie albo dziedziczony ze stylu akapitu (14 pt)
    rozmiar_sadu = p_sad.runs[0].font.size or (
        p_sad.style.font.size if p_sad.style else None) or Pt(14)
    assert p_wydz.runs[0].font.size is not None, "wydzial bez jawnego rozmiaru"
    assert p_wydz.runs[0].font.size < rozmiar_sadu, "wydzial nie jest mniejszy od nazwy sadu"
    assert p_wydz.runs[0].font.size < Pt(14)
    assert p_wydz.runs[0].font.name == "Garamond"
    assert _run_all_caps(p_wydz.runs[0]), "wydzial bez wielkich liter"


@pytest.mark.parametrize("klasa", ["obszerne", "krotkie"])
def test_pismo_lista_przerwa_numer_tekst_mniejsza(tmp_path, klasa):
    """Uwaga 3: przerwa numer-tekst listy numerowanej zmniejszona (~0,5 cm),
    hanging zachowany (zawijanie pod trescia): left_indent ~0,75 cm,
    first_line_indent ~-0,5 cm."""
    from docx import Document
    from docx.shared import Cm

    out = G.zloz_pismo_procesowe(_ctx_pismo_szablon(klasa), str(tmp_path / "p.docx"))
    doc = Document(out["dane"]["sciezka"])
    poz = [p for p in doc.paragraphs if p.text.startswith(("1.\t", "2.\t"))
           and "asądzenie" in p.text]
    assert poz, "brak pozycji petitum"
    for p in poz:
        pf = p.paragraph_format
        assert Cm(0.6) < pf.left_indent < Cm(0.9), \
            f"left_indent listy poza zakresem: {pf.left_indent}"
        assert -Cm(0.6) < pf.first_line_indent < -Cm(0.4), \
            f"first_line_indent listy poza zakresem: {pf.first_line_indent}"
        # przerwa numer-tekst = -first_line_indent (~0,5 cm) — mniejsza niz 0,6 cm
        assert -pf.first_line_indent < Cm(0.6), "przerwa numer-tekst nadal za duza"


@pytest.mark.parametrize("klasa", ["obszerne", "krotkie"])
def test_pismo_uzasadnienie_tresc_wcieta(tmp_path, klasa):
    """Uwaga 4: tresc rozdzialow uzasadnienia (akapity Normal pod ponumerowanym
    tytulem) jest wcieta od lewej (left_indent>0), justowanie zachowane."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    out = G.zloz_pismo_procesowe(_ctx_pismo_szablon(klasa), str(tmp_path / "p.docx"))
    doc = Document(out["dane"]["sciezka"])
    p = _znajdz_akapit(doc.paragraphs, "Opis faktów")
    assert p is not None, "brak akapitu tresci rozdzialu uzasadnienia"
    assert p.paragraph_format.left_indent is not None \
        and p.paragraph_format.left_indent > 0, "tresc rozdzialu bez wciecia"
    assert p.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY, \
        "tresc rozdzialu niejustowana"


def test_pismo_bez_bibliografii_zostawia_pusta_sekcje(tmp_path):
    """Punkt G/H: brak danych bibliografii NIE kasuje naglowka 'Bibliografia'
    (sekcja zostaje pusta), a 'Spis treści' pozostaje nietkniety."""
    from docx import Document

    from serwer.narzedzia.generatory.pismo import pismo as _pismo

    ctx = _ctx_pismo_szablon("obszerne")
    ctx["pismo"].pop("bibliografia", None)
    out = G.zloz_pismo_procesowe(ctx, str(tmp_path / "p.docx"))
    doc = Document(out["dane"]["sciezka"])
    teksty = [p.text for p in _pismo._akapity_glebokie(doc)]
    assert any(t.strip() == "Bibliografia" for t in teksty), "naglowek Bibliografia usuniety"
    assert any("Spis treści" in t for t in teksty), "Spis treści usuniety"


def test_opracowanie_bez_blokow_daje_blad(tmp_path):
    ctx = _ctx_pelny()
    ctx["bloki"] = []
    kop = sprawdz_odpowiedz(G.zloz_opracowanie(ctx, str(tmp_path / "o.pdf")))
    assert kop["ok"] is False
    assert kop["blad"]["kod"] == BLAD_BRAK_DANYCH


@pytest.mark.parametrize("nazwa", [n for n, _ in _GENERATORY_PLIK])
def test_generator_nie_zmienia_kontekstu(tmp_path, nazwa):
    """Generator odpowiada wylacznie za POSTAC — nie mutuje kontekstu wejscia."""
    fn = getattr(G, nazwa)
    ctx = _ctx_pelny()
    odbicie = copy.deepcopy(ctx)
    fn(ctx, str(tmp_path / f"{nazwa}.pdf"))
    assert ctx == odbicie, f"{nazwa}: kontekst wejsciowy zostal zmieniony"
