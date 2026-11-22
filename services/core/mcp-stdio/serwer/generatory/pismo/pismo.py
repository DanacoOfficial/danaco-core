# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
pismo.py — generator finalnego pisma procesowego (wypelnianie szablonu w miejscu).

Pismo procesowe pozostaje edytowalnym dokumentem DOCX skladanym na dedykowanym,
zatwierdzonym szablonie Prowadzacego. Generator NIE buduje dokumentu od zera i
NIE czysci szablonu — otwiera szablon i wypelnia go w miejscu, dzieki czemu wynik
jest tozsamy z wzorcem: zachowane zostaja kroje (Garamond), style nazwane
(TYTUL, PODTYTUL, Heading 1/2, Komparycja 1, Dane w komparycji), ramka bloku
podpisu (w:pBdr), grafika/pieczatka (w:drawing), stopka oraz wpisana w szablon
tozsamosc nadawcy (Dariusz Naharnowicz, PESEL, adres — nie jest podstawiana).

Mechanizm wypelniania:
  * podstawianie markerow ``[ ]`` przez podmiane WYLACZNIE tekstu runu — bez
    naruszania run.font/run.style/run.bold/italic/caps; marker rozbity na kilka
    runow skleja sie na poziomie akapitu i wpisuje do pierwszego runu;
  * markery pozycyjne (wystepuja dwukrotnie: nadawca vs strona przeciwna —
    ``[ROLA PROCESOWA]``, ``[kod pocztowy i miasto]``) obsluguje kolejka
    konsumowana w kolejnosci wystepowania w dokumencie;
  * przeszukiwane sa naglowek, tresc (body) ORAZ stopka (markery ``[sygn.]`` itd.);
  * tresc sekcji wstawia sie POD istniejacym naglowkiem sekcji przez kopie
    akapitu-wzorca (styl Normal / Heading 2), nie przez doklejanie sztywnej
    czcionki; sekcji nieobecnych w danym szablonie sie nie dorabia (klasa
    "krotkie" ma mniej sekcji niz "obszerne").

Model danych ``ctx['pismo']`` (pola opcjonalne; brak pola nie zostawia surowego
markera — podstawia sie neutralna adnotacje ``[do uzupelnienia: ...]`` albo pomija):
  * ``data``            — data pisma (np. "7 lipca 2026"); brak -> data biezaca PL;
  * ``odbiorca``        — {``sad``, ``wydzial``, ``adres``, ``kod_miasto``};
  * ``sygnatura``       — sygnatura akt; brak -> "(do nadania)";
  * ``sad_i_wydzial``   — laczne oznaczenie sadu i wydzialu (gdy brak -> z odbiorcy);
  * ``rola``            — rola procesowa nadawcy (aktywna/pasywna wg postepowania);
  * ``strona_przeciwna`` — {``rola``, ``imie_nazwisko``, ``adres``, ``kod_miasto``,
                            ``pesel``};
  * ``tytul``           — rodzaj pisma (naglowek, styl TYTUL); brak -> "PISMO PROCESOWE";
  * ``podtytul``        — podtytul i zakres procesowy (styl PODTYTUL);
  * ``podstawa``        — {``prawna``, ``faktyczna``} (str albo lista akapitow);
  * ``wprowadzenie``    — wstep (str albo lista akapitow);
  * ``petitum``         — lista zadan/wnioskow (numeracja 1. 2. 3.);
  * ``uzasadnienie``    — lista rozdzialow [{``tytul``, ``tresc``}] (tytul: Heading 2);
  * ``konkluzja``       — konkluzja i wnioski koncowe (str albo lista);
  * ``zalaczniki``      — lista zalacznikow.
  * ``bibliografia``    — lista pozycji/zrodel (wypelnia sekcje 'Bibliografia'
                          osadzona w kontrolce tresci w:sdt; brak -> pusta sekcja).
Sporzadzajacego (marker stopki) pobiera sie z ``ctx['pismo']['sporzadzajacy']``
albo ``ctx['meta']['sporzadzajacy']`` (brak -> "Dariusz Naharnowicz").

Dwie klasy pisma: "krotkie" (wnioski, pisma incydentalne) i "obszerne" (pozwy,
apelacje, srodki zaskarzenia). Klasa wybiera, ktory z dwoch zatwierdzonych
szablonow dostarcza postac i uklad sekcji; renderuje sie wylacznie sekcje obecne
w danym szablonie. Eksport do PDF wykonuje sie osobno (narzedzie skladu DOCX->PDF).
"""
from __future__ import annotations

import copy
import logging
import os
import re
from datetime import date

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

# Wciecie wiszace list numerowanych (petitum, zalaczniki, bibliografia):
# caly blok wciety od marginesu, z wcieciem wiszacym — numer wysuniety w lewo,
# tresc i zawijanie wciete "jak domyslna lista numerowana Worda" (przerwa
# numer-tresc ~0,5 cm). Realizacja: left_indent = tresc (0,75 cm),
# first_line_indent = -(tresc - numer) (numer wisi na 0,25 cm), tab stop na
# wysokosci tresci — tresc i wiersze zawijane rownane rowno pod TRESCIA.
_LISTA_WCIECIE_TEKST = Cm(0.75)   # wciecie tresci i zawijania (caly blok)
_LISTA_WCIECIE_NUMER = Cm(0.25)   # pozycja numeru (wysunieta w lewo)

# Wciecie lewe tresci rozdzialow uzasadnienia — akapity Normal pod ponumerowanym
# tytulem rozdzialu ("1. ...") maja byc spojnie wciete pod tytulem (nie przy
# marginesie). Ten sam wciecie stosuje sie do tresci pod kazdym ponumerowanym
# PODNAGLOWKIEM (C.1/C.2 podstawy oraz rozdzialy uzasadnienia) — spojnie w calym
# pismie. Justowanie zachowane.
_PODNAGLOWEK_WCIECIE_TRESC = Cm(0.75)

# Rozmiar runu wydzialu odbiorcy ([WYDZIAL]) — MNIEJSZY niz nazwa sadu (styl
# Komparycja 1 = 14 pt). Wydzial pozostaje wielkimi literami, pogrubiony,
# wyrownany do prawej, w kroju runu ze stylu — tylko mniejszy.
_WYDZIAL_ROZMIAR = Pt(11.5)

# DOBOR CZCIONEK — szablon Prowadzacego CELOWO uzywa dwoch krojow, sterowanych
# WYLACZNIE przez style nazwane i motyw (theme). Generator NIE narzuca rodziny
# czcionki na zadnym runie — wiernie dziedziczy to, co niesie szablon:
#   * motyw (theme minor+major) = Cambria — kroj DOMINUJACY i ZAMIERZONY;
#   * Normal (cala proza: podstawa, wstep, petitum, tresc rozdzialow, konkluzja,
#     zalaczniki, bibliografia) oraz Heading 2 (C.1, C.2, tytuly rozdzialow
#     uzasadnienia) NIE niosa jawnej rodziny -> dziedzicza motyw = Cambria;
#   * Heading 1 (naglowki A–G) = Garamond 14; TYTUL 16 / PODTYTUL 12 /
#     Komparycja 1 14 = Garamond — jawnie w stylach.
# Wstawiana tresc dziedziczy krój z wzorca pustego akapitu Normal (run bez
# jawnego ``w:ascii``) -> jednorodna Cambria. Markery wypelnia sie w miejscu,
# zachowujac istniejaca czcionke runu (komparycja pozostaje Garamond, bo run ma
# Garamond ze stylu Komparycja 1). Rozmiar (np. wydzial 11,5), pogrubienie i
# kursywe wolno nakladac jawnie — rodziny czcionki NIE.

# Szerokosc wciecia bloku odbiorcy (nazwa sadu + wydzial) — ramka "[miejsce na
# pieczec sadu]" to grafika kotwiczona przy LEWYM marginesie o szerokosci
# ~7,37 cm (wp:extent cx=2653748 EMU, positionH align=left, wrapNone). Nazwa
# sadu (styl Komparycja 1, wyrownanie do prawej) przy dlugiej tresci siegalaby
# w lewo na ramke i nachodzila na nia. Nadajemy akapitom nazwy sadu i wydzialu
# wciecie od lewej rowne szerokosci ramki z zapasem, przez co dluga nazwa
# ZAWIJA sie w wezszej kolumnie po prawej zamiast nachodzic na ramke pieczeci.
_ODBIORCA_WCIECIE_LEWE = Cm(7.7)

from serwer.generatory.wspolne import sklad_pdf as _sklad
from serwer.modul_glowny.kontrakt_odpowiedzi import BladNarzedzia

_log = logging.getLogger(__name__)

# Ostrzezenia z ostatniego zlozenia (lista pozostalych surowych markerow).
# Walidator zapisuje tu wynik, by warstwa wywolujaca mogla go przekazac w
# odpowiedzi jako ostrzezenie (bez wywracania skladu).
OSTRZEZENIA_OSTATNIEGO_ZLOZENIA: list[str] = []

# Profile pisma przypisane swiadomie do klasy "krotkie" — pisma o waskim,
# jednorodnym przedmiocie (wnioski, pismo przewodnie, pisma incydentalne).
# Kazdy inny profil (w tym nieznany albo niepodany) sklada sie w klasie
# "obszerne" (pozew, sprzeciw, apelacja, skarga i pisma o zlozonej tresci).
KLASA_KROTKIE = "krotkie"
KLASA_OBSZERNE = "obszerne"
_PROFILE_KROTKIE = {
    "wniosek", "wniosek_o_uzasadnienie", "wniosek_o_doreczenie",
    "wniosek_o_informacje", "pismo_przewodnie", "wniosek_o_pelnomocnika",
    "wniosek_o_zwolnienie_z_kosztow", "wniosek_o_zwolnienie_od_kosztow",
    "wniosek_dowodowy", "wniosek_incydentalny",
}


def _klasa_pisma(ctx: dict) -> str:
    """Ustala klase pisma ("krotkie" albo "obszerne").

    Kolejnosc rozstrzygniecia: jawne pole ctx['pismo']['klasa'] (gdy podano
    wprost jedna z dwoch wartosci), nastepnie klasyfikacja wedlug
    ctx['pismo']['profil'] (albo ctx['profil']). Brak sygnalu rozstrzyga
    na korzysc klasy "obszerne" (wzorzec pelny)."""
    pm = ctx.get("pismo") or {}
    jawna = str(pm.get("klasa") or "").strip().lower()
    if jawna in (KLASA_KROTKIE, KLASA_OBSZERNE):
        return jawna
    profil = str(pm.get("profil") or ctx.get("profil") or "").strip().lower()
    if profil in _PROFILE_KROTKIE or "incydentaln" in profil:
        return KLASA_KROTKIE
    if profil.startswith("wniosek") and any(
        k in profil for k in ("uzasadnieni", "doreczeni", "informacj",
                              "pelnomocnik", "zwolnieni", "dowodow",
                              "przewodni")
    ):
        return KLASA_KROTKIE
    return KLASA_OBSZERNE


_NAZWA_SZABLONU = {
    KLASA_OBSZERNE: "szablon-pisma-procesowego-obszerne.docx",
    KLASA_KROTKIE: "szablon-pisma-procesowego-krotkie.docx",
}
_ZMIENNA_SRODOWISKOWA = {
    KLASA_OBSZERNE: "DANACO_SZABLON_PISMA_OBSZERNE",
    KLASA_KROTKIE: "DANACO_SZABLON_PISMA_KROTKIE",
}


def _dedykowany_szablon(klasa: str) -> str | None:
    """Wskazuje dedykowany szablon pisma procesowego dla danej klasy.

    Kolejno: zmienna srodowiskowa wlasciwa klasie (DANACO_SZABLON_PISMA_OBSZERNE
    / DANACO_SZABLON_PISMA_KROTKIE, sciezka pliku .docx), nastepnie zmienna
    ogolna DANACO_SZABLON_PISMA (wymusza jeden plik niezaleznie od klasy —
    zastosowanie doraznie/testowo), nastepnie plik katalogowy wlasciwy klasie:
    serwer/generatory/szablony/pisma/szablon-pisma-procesowego-<klasa>.docx.
    """
    z_env_klasy = os.environ.get(_ZMIENNA_SRODOWISKOWA.get(klasa, ""))
    if z_env_klasy and os.path.isfile(z_env_klasy):
        return z_env_klasy
    z_env_ogolna = os.environ.get("DANACO_SZABLON_PISMA")
    if z_env_ogolna and os.path.isfile(z_env_ogolna):
        return z_env_ogolna
    tu = os.path.dirname(os.path.abspath(__file__))
    katalog_generatorow = os.path.abspath(os.path.join(tu, ".."))
    kandydat = os.path.join(katalog_generatorow, "szablony", "pisma",
                            _NAZWA_SZABLONU.get(klasa, _NAZWA_SZABLONU[KLASA_OBSZERNE]))
    return kandydat if os.path.isfile(kandydat) else None


# ── Model danych: wartosci markerow ──────────────────────────────────────────

_MIESIACE = ["", "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
             "lipca", "sierpnia", "września", "października", "listopada",
             "grudnia"]

# Wzorzec markera: para nawiasow kwadratowych bez zagniezdzen.
_MARKER = re.compile(r"\[[^\]\[]{1,80}\]")
# Prefiks swiadomej adnotacji "do uzupelnienia" — walidator ja pomija.
_ADNOTACJA = "[do uzupełnienia"

# ── Formatowanie pol podstawianych z markera (nakladane JAWNIE) ───────────────
# Szablon nie niesie ani w:caps, ani italic na tych runach — dlatego wlasciwosci
# wymagane przez wzorzec Prowadzacego nakladamy jawnie na akapit po podmianie.
# A + D + E: pola prezentowane WIELKIMI LITERAMI (run.font.all_caps).
_MARKERY_KAPITALIKI = {
    "[DANE ODBIORCY]",                    # A — nazwa sadu odbiorcy
    "[WYDZIAŁ]",                          # A — wydzial odbiorcy
    "[TYTUŁ - RODZAJ PISMA PROCESOWEGO]",  # D — tytul
    "[PODTYTUŁ I ZAKRES PROCESOWY PISMA]",  # E — podtytul
    "[IMIĘ I NAZWISKO]",  # C — strona przeciwna: WIELKIE LITERY (jak nadawca)
}
# B: pole prezentowane KURSYWA (run.font.italic) — oznaczenie sadu i wydzialu
# pod sygnatura (jednoznaczne wystapienie).
_MARKERY_KURSYWA = {
    "[sąd i wydział]",           # B — oznaczenie sadu i wydzialu pod sygnatura
}
# Brak pozycyjnej kursywy: dane strony przeciwnej (imie/nazwisko, adres, kod)
# NIE sa kursywa — patrz _MARKERY_POGRUBIENIE (nazwa strony przeciwnej pogrubiona,
# jak nazwa nadawcy) oraz dziedziczenie formatu wierszy adresowych z wzorca.
_MARKERY_KURSYWA_POZYCYJNE: dict[str, set] = {}
# C: nazwa strony przeciwnej WIELKIMI LITERAMI + POGRUBIONA (all_caps + bold),
# tak jak nazwa nadawcy ("DARIUSZ NAHARNOWICZ" w wzorcu) — dotyczy osoby
# fizycznej i nazwy organu/instytucji. Kapitaliki nakladamy przez
# _MARKERY_KAPITALIKI, pogrubienie ponizej. Rodziny czcionki NIE narzucamy
# (dziedziczy jak reszta). Kursywy nie nakladamy. Dane adresowe strony
# przeciwnej pozostaja zwykle (nie caps).
_MARKERY_POGRUBIENIE = {
    "[IMIĘ I NAZWISKO]",         # C — strona przeciwna: imie i nazwisko (bold)
}
# Blok odbiorcy o wcieciu lewym (waska kolumna po prawej) — nazwa sadu i wydzial:
# dluga nazwa zawija sie, nie nachodzac na ramke pieczeci (patrz _ODBIORCA_WCIECIE_LEWE).
_MARKERY_ODBIORCA_WASKI = {
    "[DANE ODBIORCY]",           # nazwa sadu odbiorcy (styl Komparycja 1)
    "[WYDZIAŁ]",                 # wydzial sadu odbiorcy
}
# Wydzial odbiorcy — rozmiar MNIEJSZY niz nazwa sadu (14 pt). Nazwa sadu bez zmian.
_MARKERY_WYDZIAL = {
    "[WYDZIAŁ]",
}


def _data_pl(d: date | None = None) -> str:
    d = d or date.today()
    return f"{d.day} {_MIESIACE[d.month]} {d.year}"


def _kolejka_pol(pm: dict, meta: dict) -> tuple[dict, dict]:
    """Buduje wartosci markerow z ctx['pismo'] i ctx['meta'].

    Zwraca pare (proste, pozycyjne): ``proste`` — mapa marker -> wartosc,
    ``pozycyjne`` — mapa marker -> lista wartosci konsumowana kolejno (nadawca,
    strona przeciwna). Pole nieobecne rozstrzyga sie na neutralna adnotacje
    ``[do uzupelnienia: ...]`` (gdy pominiecie zafalszowaloby pismo) albo na
    tekst pusty (pole poboczne)."""
    odb = pm.get("odbiorca") or {}
    prz = pm.get("strona_przeciwna") or {}

    data = str(pm.get("data") or "").strip() or _data_pl()
    sad = str(odb.get("sad") or "").strip()
    wydzial = str(odb.get("wydzial") or "").strip()
    sygnatura = str(pm.get("sygnatura") or "").strip() or "(do nadania)"
    sad_i_wydzial = str(pm.get("sad_i_wydzial") or "").strip() \
        or " ".join(x for x in (sad, wydzial) if x)
    tytul = str(pm.get("tytul") or pm.get("rodzaj") or "").strip() or "PISMO PROCESOWE"
    sporzadzajacy = str(pm.get("sporzadzajacy") or meta.get("sporzadzajacy")
                        or "").strip() or "Dariusz Naharnowicz"

    proste = {
        "[DD miesiąc RRRR]": data,
        "[DANE ODBIORCY]": sad or "[do uzupełnienia: nazwa sądu]",
        "[WYDZIAŁ]": wydzial,
        "[adres]": str(odb.get("adres") or "").strip(),
        "[sygnatura akt]": sygnatura,
        "[sąd i wydział]": sad_i_wydzial,
        "[IMIĘ I NAZWISKO]": str(prz.get("imie_nazwisko") or "").strip(),
        "[adres korespondencyjny]": str(prz.get("adres") or "").strip(),
        "[nr pesel lub inne dane identyfikacyjne]": str(prz.get("pesel") or "").strip(),
        "[TYTUŁ - RODZAJ PISMA PROCESOWEGO]": tytul,
        "[PODTYTUŁ I ZAKRES PROCESOWY PISMA]": str(pm.get("podtytul") or "").strip(),
        # Stopka.
        "[sygn.]": sygnatura,
        "[Dariusz Naharnowicz]": sporzadzajacy,
    }
    pozycyjne = {
        # Kolejnosc: [nadawca, strona przeciwna].
        "[ROLA PROCESOWA]": [
            str(pm.get("rola") or "").strip() or "[do uzupełnienia: rola procesowa]",
            str(prz.get("rola") or "").strip(),
        ],
        "[kod pocztowy i miasto]": [
            str(odb.get("kod_miasto") or "").strip(),
            str(prz.get("kod_miasto") or "").strip(),
        ],
    }
    return proste, pozycyjne


# ── Operacje na akapitach szablonu ───────────────────────────────────────────

def _ustaw_tekst(p: Paragraph, nowy: str) -> None:
    """Wpisuje ``nowy`` tekst do akapitu, zachowujac formatowanie pierwszego
    runu (font/style/bold/italic/caps). Marker rozbity na kilka runow skleja
    sie w tresc akapitu i trafia w calosci do runu[0]; pozostale runy zeruje
    sie tekstowo (bez usuwania — wlasciwosci runu pozostaja)."""
    if p.runs:
        p.runs[0].text = nowy
        for r in p.runs[1:]:
            r.text = ""
    else:
        p.add_run(nowy)


def _nalozy_kapitaliki(p: Paragraph) -> None:
    """Naklada WIELKIE LITERY na akapit (run.font.all_caps=True na kazdym runie).
    Tekst pozostaje niezmieniony — Word renderuje go kapitalikami. Skoro
    ``_ustaw_tekst`` scala tresc do runu[0], wystarcza to do pelnego efektu."""
    for r in p.runs:
        r.font.all_caps = True


def _nalozy_kursywe(p: Paragraph) -> None:
    """Naklada KURSYWE na akapit (run.font.italic=True na kazdym runie)."""
    for r in p.runs:
        r.font.italic = True


def _nalozy_pogrubienie(p: Paragraph) -> None:
    """Naklada POGRUBIENIE na akapit (run.font.bold=True na kazdym runie).
    Nie zmienia rodziny ani rozmiaru czcionki."""
    for r in p.runs:
        r.font.bold = True


def _ustaw_rozmiar(p: Paragraph, rozmiar) -> None:
    """Ustawia rozmiar czcionki (run.font.size) na kazdym niepustym runie
    akapitu. Nie zmienia rodziny, bold, italic ani all_caps."""
    for r in p.runs:
        if r.text:
            r.font.size = rozmiar


def _kolumna_odbiorcy(p: Paragraph) -> None:
    """Nadaje akapitowi bloku odbiorcy (nazwa sadu / wydzial) wciecie od lewej
    rowne szerokosci ramki pieczeci — dluga nazwa zawija sie w wezszej kolumnie
    po prawej, nie nachodzac na ramke ``[miejsce na pieczec sadu]`` (grafike
    kotwiczona przy lewym marginesie). Wyrownania NIE zmienia (Komparycja 1 i
    wiersz wydzialu sa juz wyrownane do prawej we wzorcu)."""
    p.paragraph_format.left_indent = _ODBIORCA_WCIECIE_LEWE


def _kapitalizuj_pierwsza(tekst: str) -> str:
    """Kapitalizuje pierwsza LITERE tresci (pierwszy znak alfabetyczny), nie
    ruszajac reszty (skroty, oznaczenia). Gdy brak litery — zwraca bez zmian."""
    for i, ch in enumerate(tekst):
        if ch.isalpha():
            if ch.upper() == ch:
                return tekst
            return tekst[:i] + ch.upper() + tekst[i + 1:]
    return tekst


def _justuj(p: Paragraph) -> None:
    """Wyrownuje akapit obustronnie (WD_ALIGN_PARAGRAPH.JUSTIFY)."""
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def _wciecie_wiszace(p: Paragraph) -> None:
    """Nadaje akapitowi wciecie wiszace wlasciwej listy numerowanej: caly blok
    wciety od marginesu (tresc na ``_LISTA_WCIECIE_TEKST``), numer wysuniety w
    lewo (na ``_LISTA_WCIECIE_NUMER``), zawijanie rownane pod trescia. Zaklada
    tekst w postaci ``"1.\\t{tresc}"`` — tab stop na wysokosci wciecia tresci
    ustawia tresc i wiersze zawijane rowno pod soba."""
    pf = p.paragraph_format
    pf.left_indent = _LISTA_WCIECIE_TEKST
    pf.first_line_indent = -(_LISTA_WCIECIE_TEKST - _LISTA_WCIECIE_NUMER)
    pf.tab_stops.add_tab_stop(_LISTA_WCIECIE_TEKST, WD_TAB_ALIGNMENT.LEFT)


def _akapity_body_i_stopki(doc):
    """Zwraca akapity tresci (body) oraz stopek/naglowkow — do przeszukania
    markerow. Body idzie pierwsze (kolejnosc konsumowania markerow pozycyjnych)."""
    akapity = list(doc.paragraphs)
    for sec in doc.sections:
        for part in (sec.footer, sec.first_page_footer,
                     sec.header, sec.first_page_header):
            akapity.extend(part.paragraphs)
    return akapity


def _podstaw_markery(doc, proste: dict, pozycyjne: dict) -> None:
    """Podstawia markery ``[ ]`` w calym dokumencie (body + stopka + naglowek).

    Markery pozycyjne konsumuje kolejka w kolejnosci wystepowania. Nieznanego
    markera nie rusza (wychwyci go walidator). Podmieniana jest wylacznie tresc
    tekstowa runu — styl, kroj i atrybuty runu pozostaja nietkniete."""
    kolejki = {k: list(v) for k, v in pozycyjne.items()}
    # Licznik wystapien markera (kolejnosc dokumentu) — dla wlasciwosci
    # pozycyjnych (gdyby zaszla potrzeba rozroznienia wystapien).
    licznik: dict[str, int] = {}

    def repl(m):
        tok = m.group(0)
        if tok in kolejki and kolejki[tok]:
            return kolejki[tok].pop(0)
        if tok in proste:
            return proste[tok]
        return tok  # nieznany — zostaw dla walidatora

    for p in _akapity_body_i_stopki(doc):
        t = p.text
        if "[" not in t:
            continue
        # Ustal formatowanie pola wg markerow obecnych w akapicie (przed
        # podmiana), z uwzglednieniem numeru wystapienia markera pozycyjnego.
        kapitaliki = False
        kursywa = False
        pogrubienie = False
        waski_odbiorca = False
        wydzial_mniejszy = False
        for m in _MARKER.finditer(t):
            tok = m.group(0)
            idx = licznik.get(tok, 0)
            if tok in _MARKERY_KAPITALIKI:
                kapitaliki = True
            if tok in _MARKERY_KURSYWA:
                kursywa = True
            if idx in _MARKERY_KURSYWA_POZYCYJNE.get(tok, ()):
                kursywa = True
            if tok in _MARKERY_POGRUBIENIE:
                pogrubienie = True
            if tok in _MARKERY_ODBIORCA_WASKI:
                waski_odbiorca = True
            if tok in _MARKERY_WYDZIAL:
                wydzial_mniejszy = True
            licznik[tok] = idx + 1
        nowy = _MARKER.sub(repl, t)
        if nowy != t:
            _ustaw_tekst(p, nowy)
            if kapitaliki:
                _nalozy_kapitaliki(p)
            if kursywa:
                _nalozy_kursywe(p)
            if pogrubienie:
                _nalozy_pogrubienie(p)
            if waski_odbiorca:
                _kolumna_odbiorcy(p)
            if wydzial_mniejszy:
                _ustaw_rozmiar(p, _WYDZIAL_ROZMIAR)
            # Rodziny czcionki NIE narzucamy — marker wypelniamy w miejscu,
            # zachowujac istniejaca czcionke runu (komparycja: Garamond ze stylu
            # Komparycja 1; adres/kod/pesel: Cambria dziedziczona z Normal).


# ── Wstawianie tresci pod naglowkiem sekcji ──────────────────────────────────

def _tekst_naglowka(p: Paragraph) -> str:
    return " ".join(p.text.upper().split())


def _znajdz_naglowek(doc, *frazy):
    """Pierwszy akapit stylu naglowkowego (Heading*/Nagłówek*), ktorego tekst
    (wielkie litery, znormalizowane spacje) zawiera wszystkie podane frazy.
    Zwraca akapit albo None."""
    fu = [f.upper() for f in frazy]
    for p in doc.paragraphs:
        nm = p.style.name if p.style else ""
        if not (nm.startswith("Heading") or nm.startswith("Nagłówek")):
            continue
        t = _tekst_naglowka(p)
        if all(f in t for f in fu):
            return p
    return None


def _wzorzec_po_naglowku(naglowek: Paragraph) -> Paragraph:
    """Akapit-wzorzec do kopiowania tresci: pusty akapit Normal nastepujacy po
    naglowku (szablon go dostarcza). Gdy go brak — sam naglowek (kopia dostanie
    jawny styl przy wstawianiu)."""
    nast = naglowek._p.getnext()
    if nast is not None and nast.tag == qn("w:p"):
        return Paragraph(nast, naglowek._parent)
    return naglowek


def _poz(tekst: str, styl: str = "Normal", *, justuj: bool = False,
         kapitaliki: bool = False, wiszace: bool = False,
         wciecie_lewe=None) -> dict:
    """Buduje opis pozycji do wstawienia: tekst, styl nazwany oraz flagi
    formatowania nakladanego jawnie (justowanie proze / kapitaliki na tytule
    rozdzialu / wciecie wiszace listy numerowanej / lewe wciecie tresci
    rozdzialu uzasadnienia)."""
    return {"tekst": tekst, "styl": styl, "justuj": justuj,
            "kapitaliki": kapitaliki, "wiszace": wiszace,
            "wciecie_lewe": wciecie_lewe}


def _wstaw_pozycje_po(naglowek: Paragraph, pozycje: list[dict]) -> bool:
    """Wstawia pozycje tresci tuz po naglowku, kopiujac akapit-wzorzec
    (zachowanie stylu Normal szablonu) i nakladajac flagi formatowania z
    ``_poz`` (justowanie J, kapitaliki K, wciecie wiszace F). Zwraca True, gdy
    cokolwiek wstawiono."""
    if not pozycje:
        return False
    wzorzec = _wzorzec_po_naglowku(naglowek)
    kotwica = naglowek
    for poz in pozycje:
        nowy_el = copy.deepcopy(wzorzec._p)
        kotwica._p.addnext(nowy_el)
        nowy = Paragraph(nowy_el, naglowek._parent)
        _ustaw_tekst(nowy, poz["tekst"])
        styl = poz.get("styl")
        if styl:
            try:
                nowy.style = styl
            except (KeyError, ValueError) as exc:  # styl spoza szablonu — pomin
                _log.debug("styl '%s' niedostepny w szablonie: %s", styl, exc)
        # Wciecie wiszace ustawiamy przed justowaniem — obie wlasciwosci na
        # paragraph_format wspolistnieja (numer wisi, tresc wyjustowana).
        if poz.get("wiszace"):
            _wciecie_wiszace(nowy)
        if poz.get("wciecie_lewe") is not None:
            nowy.paragraph_format.left_indent = poz["wciecie_lewe"]
        if poz.get("justuj"):
            _justuj(nowy)
        if poz.get("kapitaliki"):
            _nalozy_kapitaliki(nowy)
        # Rodziny czcionki NIE narzucamy — run wstawiony przez _ustaw_tekst do
        # wzorca pustego akapitu Normal dziedziczy motyw (Cambria); tytuly
        # rozdzialow uzasadnienia (Heading 2) dziedzicza motyw = Cambria.
        kotwica = nowy
    return True


def _akapity_z_tresci(wartosc, styl: str = "Normal") -> list[dict]:
    """Normalizuje tresc prozatorska (str z podzialem na akapity albo liste) do
    listy pozycji ``_poz``. Proza jest justowana obustronnie (punkt J)."""
    poz: list[dict] = []
    if isinstance(wartosc, (list, tuple)):
        for el in wartosc:
            s = str(el).strip()
            if s:
                poz.append(_poz(s, styl, justuj=True))
    elif isinstance(wartosc, str):
        for linia in wartosc.split("\n"):
            if linia.strip():
                poz.append(_poz(linia.strip(), styl, justuj=True))
    return poz


def _wstaw_tresc_prozatorska(doc, frazy, wartosc, adnotacja: str | None = None,
                             wciecie=None) -> None:
    """Wstawia tresc prozatorska pod naglowkiem sekcji (styl Normal, justowanie
    obustronne). Gdy sekcja nie wystepuje w szablonie — pomija (nie dorabia sie
    sekcji). Gdy sekcja jest, a tresci brak i podano ``adnotacja`` — wstawia
    neutralna adnotacje. ``wciecie`` (opcjonalne) nadaje lewe wciecie tresci —
    stosowane pod ponumerowanymi podnaglowkami (C.1/C.2), by tresc byla spojnie
    wcieta jak w rozdzialach uzasadnienia; sekcje pod naglowkiem glownym
    (WSTĘP, KONKLUZJA) pozostaja przy marginesie (wciecie=None)."""
    h = _znajdz_naglowek(doc, *frazy)
    if h is None:
        return
    poz = _akapity_z_tresci(wartosc)
    if not poz and adnotacja:
        poz = [_poz(adnotacja, "Normal", justuj=True)]
    if wciecie is not None:
        for pz in poz:
            pz["wciecie_lewe"] = wciecie
    _wstaw_pozycje_po(h, poz)


def _wstaw_petitum(doc, frazy, petitum) -> None:
    """Petitum: lista numerowana 1. 2. 3. pod naglowkiem PETITUM, z wcieciem
    wiszacym (F) i justowaniem obustronnym (J). Format pozycji: ``"1.\\t{tresc}"``
    — tab oddziela numer od tresci, tab stop rownuje tresc i zawijanie."""
    h = _znajdz_naglowek(doc, *frazy)
    if h is None:
        return
    poz: list[dict] = []
    if isinstance(petitum, (list, tuple)):
        for i, zad in enumerate(petitum, 1):
            tresc = zad.get("tresc", "") if isinstance(zad, dict) else str(zad)
            tresc = _kapitalizuj_pierwsza(str(tresc).strip())
            if tresc:
                poz.append(_poz(f"{i}.\t{tresc}", "Normal",
                                justuj=True, wiszace=True))
    elif isinstance(petitum, str) and petitum.strip():
        for i, linia in enumerate(
                [l for l in petitum.split("\n") if l.strip()], 1):
            poz.append(_poz(f"{i}.\t{_kapitalizuj_pierwsza(linia.strip())}",
                            "Normal", justuj=True, wiszace=True))
    if not poz:
        poz = [_poz("[do uzupełnienia: żądania i wnioski petitum]", "Normal",
                    justuj=True)]
    _wstaw_pozycje_po(h, poz)


def _wstaw_tresc_rozdzialu(wartosc) -> list[dict]:
    """Normalizuje tresc rozdzialu uzasadnienia do pozycji ``_poz`` z lewym
    wcieciem (spojne wciecie pod ponumerowanym tytulem rozdzialu) i justowaniem."""
    poz = _akapity_z_tresci(wartosc)
    for pz in poz:
        pz["wciecie_lewe"] = _PODNAGLOWEK_WCIECIE_TRESC
    return poz


def _wstaw_uzasadnienie(doc, frazy, uzasadnienie) -> None:
    """Uzasadnienie: rozdzialy pod naglowkiem UZASADNIENIE. Tytul rozdzialu
    stylem Heading 2 z numeracja i WIELKIMI LITERAMI (K); tresc stylem Normal,
    justowana obustronnie (J) i wcieta od lewej pod ponumerowanym tytulem."""
    h = _znajdz_naglowek(doc, *frazy)
    if h is None:
        return
    poz: list[dict] = []
    if isinstance(uzasadnienie, (list, tuple)):
        for i, rozdz in enumerate(uzasadnienie, 1):
            if isinstance(rozdz, dict):
                tytul = str(rozdz.get("tytul") or "").strip()
                if tytul:
                    poz.append(_poz(f"{i}. {tytul}", "Heading 2",
                                    kapitaliki=True))
                    poz.extend(_wstaw_tresc_rozdzialu(rozdz.get("tresc", "")))
                else:
                    poz.extend(_akapity_z_tresci(rozdz.get("tresc", "")))
            else:
                poz.extend(_akapity_z_tresci(str(rozdz)))
    else:
        poz.extend(_akapity_z_tresci(uzasadnienie))
    _wstaw_pozycje_po(h, poz)


def _wstaw_zalaczniki(doc, zalaczniki) -> None:
    """Zalaczniki: lista numerowana 1) 2) … pod naglowkiem 'Załączniki', z
    wcieciem wiszacym (F) i justowaniem (J)."""
    h = _znajdz_naglowek(doc, "ZAŁĄCZNIKI")
    if h is None:
        return
    poz: list[dict] = []
    if isinstance(zalaczniki, (list, tuple)):
        for i, zal in enumerate(zalaczniki, 1):
            s = _kapitalizuj_pierwsza(str(zal).strip())
            if s:
                poz.append(_poz(f"{i})\t{s}", "Normal",
                                justuj=True, wiszace=True))
    else:
        poz = _akapity_z_tresci(zalaczniki)
    _wstaw_pozycje_po(h, poz)


# ── Bibliografia (naglowek w kontrolce tresci w:sdt) ──────────────────────────

def _akapity_glebokie(doc):
    """Wszystkie akapity tresci (body) LACZNIE z osadzonymi w kontrolkach
    tresci ``w:sdt`` (naglowek 'Bibliografia', pole TOC 'Spis treści') — te nie
    sa widoczne w ``doc.paragraphs``. Uzywane do odnalezienia naglowka
    Bibliografii i do testow obecnosci sekcji."""
    body = doc.element.body
    parent = doc._body
    return [Paragraph(el, parent) for el in body.iter(qn("w:p"))]


def _wzorzec_normal(doc) -> Paragraph | None:
    """Akapit-wzorzec o stylu Normal (czysty run w kroju szablonu) do kopiowania
    pozycji bibliografii — naglowek Bibliografii tkwi w ``w:sdt`` bez wlasnego
    pustego akapitu-wzorca w srodku."""
    for p in doc.paragraphs:
        if p.style and p.style.name == "Normal":
            return p
    return doc.paragraphs[0] if doc.paragraphs else None


def _wstaw_bibliografie(doc, bibliografia) -> None:
    """Bibliografia (punkt G): wypelnia sekcje pod naglowkiem 'Bibliografia'
    osadzonym w kontrolce tresci ``w:sdt``. Pozycje wstawia jako liste
    numerowana z wcieciem wiszacym (F) i justowaniem (J), przez deep-copy
    akapitu-wzorca Normal. Gdy brak danych — sekcja zostaje pusta (naglowka NIE
    kasujemy). Naglowka szuka w akapitach glebokich (poza ``doc.paragraphs``)."""
    if not bibliografia:
        return
    naglowek = None
    for p in _akapity_glebokie(doc):
        if _tekst_naglowka(p) == "BIBLIOGRAFIA":
            naglowek = p
            break
    if naglowek is None:
        return
    if isinstance(bibliografia, (list, tuple)):
        pozycje = [str(x).strip() for x in bibliografia if str(x).strip()]
    else:
        pozycje = [l.strip() for l in str(bibliografia).split("\n") if l.strip()]
    if not pozycje:
        return
    wzorzec = _wzorzec_normal(doc)
    if wzorzec is None:
        return
    kotwica_el = naglowek._p
    parent = naglowek._parent
    for i, tekst in enumerate(pozycje, 1):
        nowy_el = copy.deepcopy(wzorzec._p)
        kotwica_el.addnext(nowy_el)
        nowy = Paragraph(nowy_el, parent)
        try:
            nowy.style = "Normal"
        except (KeyError, ValueError):
            pass
        _ustaw_tekst(nowy, f"{i}.\t{tekst}")
        _wciecie_wiszace(nowy)
        _justuj(nowy)
        kotwica_el = nowy_el


# ── Walidator markerow ───────────────────────────────────────────────────────

def waliduj_brak_markerow(doc) -> list[str]:
    """Zwraca posortowana liste pozostalych surowych markerow ``[ ]`` w
    dokumencie (body + stopka + naglowek), z pominieciem swiadomych adnotacji
    ``[do uzupelnienia: ...]``. Pusta lista oznacza pelne wypelnienie."""
    poz: list[str] = []
    for p in _akapity_body_i_stopki(doc):
        for m in _MARKER.finditer(p.text):
            tok = m.group(0)
            if tok.startswith(_ADNOTACJA):
                continue
            poz.append(tok)
    return sorted(set(poz))


# ── Przyciecie pustego konca (numeracja stron / pusta ostatnia strona) ────────

def _akapit_pusty(el) -> bool:
    """True, gdy element ``w:p`` jest pusty tresciowo: brak niepustego tekstu i
    brak osadzonych obiektow (grafika w:drawing / w:pict / w:object). Akapit z
    sama grafika/polem NIE jest uznawany za pusty (nie przycinamy go)."""
    if "".join(el.itertext()).strip():
        return False
    zabronione = {qn("w:drawing"), qn("w:pict"), qn("w:object")}
    for sub in el.iter():
        if sub.tag in zabronione:
            return False
    return True


def _przytnij_puste_konca(doc) -> int:
    """Przycina KONCOWE puste akapity stojace bezposrednio przed finalnym
    ``w:sectPr`` (na poziomie body). Puste akapity za spisem tresci potrafia
    utworzyc pusta ostatnia strone i zafalszowac licznik "Strona X z Y";
    usuniecie ich naprawia numeracje. NIE usuwa spisu tresci (``w:sdt``),
    bibliografii ani sectPr — zatrzymuje sie na pierwszym niepustym elemencie.
    Zwraca liczbe usunietych akapitow."""
    body = doc.element.body
    kids = list(body)
    # Finalny sectPr (jesli jest) to ostatni element body; puste akapity szukamy
    # tuz przed nim. Gdy body konczy sie inaczej — przycinamy od konca.
    sect = body.find(qn("w:sectPr"))
    if sect is not None:
        idx = kids.index(sect)
        ogon = kids[:idx]
    else:
        ogon = kids
    usuniete = 0
    for el in reversed(ogon):
        if el.tag == qn("w:p") and _akapit_pusty(el):
            body.remove(el)
            usuniete += 1
        else:
            break
    return usuniete


# ── Sklad pisma ──────────────────────────────────────────────────────────────

def zloz_pismo_procesowe(ctx: dict, sciezka: str) -> "tuple[str, list[str]]":
    """Sklada finalne pismo procesowe (edytowalny DOCX) przez wypelnienie
    dedykowanego szablonu Prowadzacego w miejscu.

    Tresc pisma przekazuje sie w ctx['pismo'] (patrz docstring modulu). Generator
    zachowuje postac szablonu (kroje, style nazwane, blok podpisu z ramka,
    grafika/pieczatka, stopka, tozsamosc nadawcy) i wypelnia markery ``[ ]`` oraz
    tresc sekcji. Opcjonalne ctx['pismo']['klasa']/['profil'] wybiera szablon
    (klasa "krotkie"/"obszerne"); brak sygnalu rozstrzyga na klase "obszerne".
    Zwraca pare ``(sciezka_docx, ostrzezenia)``: sciezke zapisanego pliku .docx
    oraz liste ostrzezen o niewypelnionych markerach szablonu (pusta = pelne
    wypelnienie). Eksport do PDF wykonuje sie osobno.

    Po wypelnieniu liczy pozostale surowe markery: ZWRACA je w ostrzezeniach
    (zrodlo autorytatywne dla warstwy narzedzia, bezpieczne przy wspolbieznosci
    async), loguje oraz — dla zgodnosci wstecznej — odklada w zmiennej modulowej
    OSTRZEZENIA_OSTATNIEGO_ZLOZENIA. Nie przerywa skladu.
    """
    pm = ctx.get("pismo") or {}
    meta = ctx.get("meta") or {}
    klasa = _klasa_pisma(ctx)

    szablon = _dedykowany_szablon(klasa)
    if not szablon:
        raise BladNarzedzia(
            f"szablon niedostępny: brak dedykowanego szablonu pisma "
            f"procesowego dla klasy '{klasa}'")
    doc = Document(szablon)

    # 1) Markery (body + stopka + naglowek), w tym pozycyjne przez kolejke.
    proste, pozycyjne = _kolejka_pol(pm, meta)
    _podstaw_markery(doc, proste, pozycyjne)

    # 2) Tresc sekcji — wstawiana pod istniejacym naglowkiem sekcji. Sekcji
    #    nieobecnych w danym szablonie sie nie dorabia (klasa "krotkie").
    podstawa = pm.get("podstawa") if isinstance(pm.get("podstawa"), dict) else {}
    _wstaw_tresc_prozatorska(doc, ("PODSTAWA PRAWA",), podstawa.get("prawna"),
                             wciecie=_PODNAGLOWEK_WCIECIE_TRESC)
    _wstaw_tresc_prozatorska(doc, ("PODSTAWA FAKTYCZNA",), podstawa.get("faktyczna"),
                             wciecie=_PODNAGLOWEK_WCIECIE_TRESC)
    _wstaw_tresc_prozatorska(doc, ("WSTĘP",), pm.get("wprowadzenie"))
    _wstaw_petitum(doc, ("PETITUM",), pm.get("petitum"))
    _wstaw_uzasadnienie(doc, ("UZASADNIENIE",), pm.get("uzasadnienie"))
    _wstaw_tresc_prozatorska(doc, ("KONKLUZJA",), pm.get("konkluzja"))
    _wstaw_zalaczniki(doc, pm.get("zalaczniki"))
    _wstaw_bibliografie(doc, pm.get("bibliografia"))

    # 3) Przyciecie koncowych pustych akapitow przed finalnym sectPr — usuwa
    #    pusta ostatnia strone (za spisem tresci) i prostuje licznik stron.
    _przytnij_puste_konca(doc)

    # 4) Walidacja — pozostale surowe markery jako ostrzezenie (bez wywracania).
    #    Ostrzezenia ZWRACAMY do warstwy narzedzia (zrodlo autorytatywne, bezpieczne
    #    przy wspolbieznosci async); zmienna modulowa aktualizujemy juz tylko dla
    #    zgodnosci wstecznej (diagnostyka), nie polegajac na niej w propagacji.
    pozostale = waliduj_brak_markerow(doc)
    ostrzezenia: list[str] = []
    OSTRZEZENIA_OSTATNIEGO_ZLOZENIA.clear()
    if pozostale:
        ostrz = (f"pismo procesowe: niewypelnione markery szablonu: "
                 f"{', '.join(pozostale)}")
        ostrzezenia.append(ostrz)
        OSTRZEZENIA_OSTATNIEGO_ZLOZENIA.append(ostrz)
        _log.warning(ostrz)

    baza = os.path.splitext(sciezka)[0]
    sciezka_docx = baza + ".docx"
    os.makedirs(os.path.dirname(os.path.abspath(sciezka_docx)) or ".",
                exist_ok=True)
    doc.save(sciezka_docx)
    return sciezka_docx, ostrzezenia


def zloz_pismo_procesowe_pdf(ctx: dict, sciezka: str) -> "tuple[str, list[str]]":
    """Sklada pismo procesowe i eksportuje je do PDF (na zadanie).

    Buduje DOCX przez wypelnienie szablonu, po czym sklada go do PDF z lagodna
    degradacja. Przy braku programu skladu zwraca sciezke DOCX. Zrodlem edycji
    pozostaje DOCX. Zwraca pare ``(sciezka, ostrzezenia)`` — ostrzezenia o
    niewypelnionych markerach propaguja z warstwy skladu DOCX do odpowiedzi.
    """
    sciezka_docx, ostrzezenia = zloz_pismo_procesowe(ctx, sciezka)
    doc = Document(sciezka_docx)
    sciezka_pdf = _sklad.zloz_do_pdf(doc, sciezka)
    return sciezka_pdf, ostrzezenia
