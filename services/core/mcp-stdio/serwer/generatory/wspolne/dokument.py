# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
dokument.py — budowa dokumentu na szablonie firmowym i wysokopoziomowe generatory.

Wspolny sklad PDF na szablonie firmowym Danaco Core. Buduje dokument (format A4,
marginesy 25,4 mm, naglowek firmowy z logo, stopka z sygnatura, data i numeracja
stron, blok tytulowy) i wypelnia go trescia opracowania przekazanego przez
Prowadzącego sprawę. Generator odpowiada wylacznie za POSTAC — nie zmienia
tresci przekazanego dokumentu.

Wysokopoziomowe generatory:
  zloz_odpis_mapy_sprawy    — odpis Mapy Sprawy,
  zloz_odpis_karty_sprawy   — odpis Karty Sprawy,
  zloz_analize_prawna       — Analiza Prawna,
  zloz_memorandum_sprawy    — Memorandum Sprawy,
  zloz_opracowanie          — opracowanie ogolne z blokow tresci,
  zloz_konspekt             — konspekt pisma (postac robocza do zatwierdzenia),
  zloz_zarzadzenie          — zarzadzenie Prowadzącego sprawę,
  zloz_opracowania_sprawy   — pakiet czterech opracowan sprawy.
"""
from __future__ import annotations

import os

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt

from serwer.generatory.naglowek import naglowek as _naglowek
from serwer.generatory.stopka import stopka as _stopka
from serwer.generatory.metryka import metryka as _metryka
from serwer.generatory.tabele import tabele as _tabele
from serwer.generatory.sekcje import sekcje as _sekcje
from serwer.generatory.wspolne import oznaczenia_firmowe as _of
from serwer.generatory.wspolne import podstawy_docx as _pd
from serwer.generatory.wspolne import sklad_pdf as _sklad

_SZ = _pd.SZEROKOSC_KOLUMNY_CALE


# ── Budowa dokumentu na szablonie firmowym ──────────────────────────────────
def zbuduj_dokument(tytul: str, sygnatura: str, data: str, oznaczenia=None):
    """Buduje pusty dokument na szablonie firmowym i zwraca go wraz ze stylem.

    Zwraca krotke (dokument, styl, oznaczenia, ostrzezenia). Ostrzezenia
    pochodza z wczytania oznaczen firmowych (np. brak skonfigurowanego szablonu).
    """
    if oznaczenia is None:
        oznaczenia = _of.wczytaj()
    styl = _pd.StylWizualny.z_oznaczen(oznaczenia)

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    for m in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(sec, m, Inches(1))
    doc.styles["Normal"].font.name = styl.kroj
    doc.styles["Normal"].font.size = Pt(10)
    try:
        z = doc.settings.element.find(qn("w:zoom"))
        if z is not None and z.get(qn("w:percent")) is None:
            z.set(qn("w:percent"), "100")
    except (AttributeError, KeyError, ValueError):
        # Ustawienie podgladu 100% jest wylacznie kosmetyczne — swiadomie
        # niekrytyczne, bez wplywu na tresc i waznosc dokumentu.
        pass

    _naglowek.naglowek_firmowy(sec, styl, oznaczenia)
    _stopka.stopka_firmowa(sec, styl, oznaczenia, sygnatura, data)
    _naglowek.blok_tytulowy(doc, styl, oznaczenia, tytul, sygnatura, data)
    return doc, styl, oznaczenia, list(oznaczenia.ostrzezenia)


def _meta(ctx) -> tuple[str, str]:
    """Wyciaga sygnature i date sporzadzenia z kontekstu."""
    m = ctx.get("meta") or {}
    return str(m.get("sygnatura", "—")), str(m.get("data_gen") or m.get("data", "—"))


# ── Odpis Mapy Sprawy ───────────────────────────────────────────────────────
def zloz_odpis_mapy_sprawy(ctx: dict, sciezka: str) -> str:
    """Sklada odpis Mapy Sprawy na szablonie firmowym.

    Odwzorowuje ustalenia Mapy Sprawy: os czasu, wykaz twierdzen i dowodow,
    analiza argumentacyjna, ujecie narracji strony przeciwnej, mapa domnieman
    i szczegolnych regul dowodowych, harmonogram terminow oraz mapa dowodowa.
    Tresc pochodzi z akt sprawy — generator sklada wylacznie postac.
    """
    ak = ctx.get("akta") or {}
    sygn, data = _meta(ctx)
    rek = ak.get("rekonstrukcja_warstwy") or {}
    doc, styl, ozn, ostrz = zbuduj_dokument("Mapa sprawy", sygn, data)

    # Otwarcie: dane ewidencyjne + stan sprawy w skrocie (odczyt na pierwszy rzut oka).
    ev = ak.get("dane_ewidencyjne") or {}
    if ev:
        _metryka.metryka_dokumentu(doc, styl, {
            "sygnatura": ev.get("sygnatura") or sygn,
            "strony": ev.get("strony"), "organ": ev.get("organ"),
            "etap": ev.get("etap"), "terminy": ev.get("terminy"), "data": data,
        })
    _sekcje.naglowek_sekcji(doc, styl, "Stan sprawy w skrócie")
    _sekcje.akapit(doc, styl, str(ak.get("aktualny_stan")
                   or "[aktualny stan postępowania — wpis do uzupełnienia]"))
    gc = ak.get("glowne_cytaty") or []
    if gc:
        _sekcje.podtytul(doc, styl, "Główne cytaty stron:")
        for x in gc:
            _sekcje.punkt(doc, styl, str(x))

    _sekcje.naglowek_sekcji(doc, styl, "1. Os czasu (chronologia jako dowod)")
    _tabele.os_czasu(doc, styl, rek.get("W1_chronologia") or [],
                     komunikat_pusty="[brak osi czasu — wpis do uzupelnienia]")

    _sekcje.naglowek_sekcji(doc, styl,
                            "2. Wykaz twierdzen i dowodow (ciezar dowodu — art. 6 KC)")
    w2 = rek.get("W2_mapa_faktow") or []
    _tabele.tabela_naglowkowa(
        doc, styl, ["Twierdzenie", "Status", "Dowod (odwolanie do akt)"],
        [[str(x.get("fakt") or x.get("teza", "—")), str(x.get("status", "—")),
          ("; ".join(str(d) for d in (x.get("dowody") or [])))[:120] or "—"]
         for x in w2 if isinstance(x, dict)],
        [_SZ - 4.0, 1.2, 2.8],
        komunikat_pusty="[brak wykazu twierdzen — wpis do uzupelnienia]")

    _sekcje.naglowek_sekcji(doc, styl, "3. Analiza argumentacyjna i osie sporu")
    w3 = rek.get("W3_argumentacja")
    if isinstance(w3, (list, tuple)) and w3:
        for x in w3:
            _sekcje.punkt(doc, styl, str(x))
    elif isinstance(w3, str) and w3.strip():
        _sekcje.akapit(doc, styl, w3)
    else:
        _sekcje.akapit(doc, styl, "[brak analizy argumentacyjnej — wpis do uzupelnienia]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "4. Ujecie narracji strony przeciwnej")
    dek = ak.get("dekompozycja_narracji") or {}
    wym = dek.get("wymiary") if isinstance(dek.get("wymiary"), dict) \
        else (dek if isinstance(dek, dict) else {})
    rows = []
    for k, v in (wym or {}).items():
        if k in ("pary_adwersaryjne_v7",):
            continue
        rows.append([str(k), (" ; ".join(str(z) for z in v)
                              if isinstance(v, (list, tuple)) else str(v))[:160]])
    _tabele.tabela_naglowkowa(
        doc, styl, ["Zakres", "Ustalenie (co eksponuje / co przemilcza)"], rows,
        [1.7, _SZ - 1.7],
        komunikat_pusty="[brak ujecia narracji — wpis do uzupelnienia]")

    _sekcje.naglowek_sekcji(doc, styl,
                            "5. Mapa domnieman i szczegolnych regul dowodowych")
    hip = ak.get("hipotezy_niewiarygodnosci") or []
    if hip:
        for i, h in enumerate(hip, 1):
            _sekcje.podtytul(doc, styl, f"Domniemanie {i} · ocena: {h.get('ocena', '—')}")
            _sekcje.akapit(doc, styl, str(h.get("teza", "—")))
            dow = h.get("dowody_pinpoint") or h.get("dowody") or []
            if dow:
                _sekcje.akapit(doc, styl, "Dowody: " + "; ".join(str(d) for d in dow),
                               justowanie=False, kolor=styl.akcent_pomocniczy)
            if h.get("warunek_obalenia"):
                _sekcje.akapit(doc, styl, "Warunek obalenia: " + str(h["warunek_obalenia"]),
                               justowanie=False, kolor=styl.akcent_pomocniczy)
    else:
        _sekcje.akapit(doc, styl,
                       "[brak mapy domnieman — brak ustalonych sprzecznosci]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "6. Harmonogram i terminy krytyczne")
    har = ak.get("harmonogram") or {}
    tk = har.get("terminy_krytyczne") or har.get("os_czasu") or []
    _tabele.tabela_naglowkowa(
        doc, styl, ["Termin / data", "Czynnosc", "Skutek / uwaga"],
        [[str(x.get("data", "—")), str(x.get("czynnosc") or x.get("zdarzenie", "—")),
          str(x.get("skutek", "—"))] for x in tk if isinstance(x, dict)]
        if isinstance(tk, list) else [],
        [1.4, _SZ - 3.8, 2.4],
        komunikat_pusty="[brak harmonogramu — wpis do uzupelnienia]")

    _sekcje.naglowek_sekcji(doc, styl, "7. Mapa dowodowa — ciezar, luki, wnioski dowodowe")
    md = ak.get("wykaz_dowodow") or {}
    if md.get("ciezar"):
        _sekcje.akapit(doc, styl, "Ciezar dowodu: " + str(md["ciezar"]))
    luki = md.get("luki") or []
    if luki:
        _sekcje.podtytul(doc, styl, "Luki dowodowe:")
        for x in luki:
            _sekcje.punkt(doc, styl, str(x))
    wd = md.get("wnioski_dow") or md.get("wnioski") or []
    if wd:
        _sekcje.podtytul(doc, styl, "Wnioski dowodowe (art. 235[1] KPC):")
        for x in wd:
            _sekcje.punkt(doc, styl, str(x))
    if not (md.get("ciezar") or luki or wd):
        _sekcje.akapit(doc, styl, "[brak mapy dowodowej — wpis do uzupelnienia]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "8. Linie procesowe wraz z ocenami")
    lp = ak.get("linie_procesowe") or []
    _tabele.tabela_naglowkowa(
        doc, styl, ["Linia procesowa", "Ocena", "Uwaga"],
        [[str(x.get("opis") or x.get("nazwa", "—"))[:100],
          str(x.get("ocena", "—")), str(x.get("uwaga", "—"))[:60]]
         for x in lp if isinstance(x, dict)],
        [_SZ - 3.4, 1.2, 2.2],
        komunikat_pusty="[brak ustalonych linii procesowych — wpis do uzupełnienia]")

    _sekcje.naglowek_sekcji(doc, styl, "9. Rejestr szans procesowych i zasób argumentów")
    rs = ak.get("rejestr_szans") or []
    if rs:
        _sekcje.podtytul(doc, styl, "Szanse procesowe:")
        for x in rs:
            _sekcje.punkt(doc, styl, str(x))
    za = ak.get("zasob_argumentow") or []
    if za:
        _sekcje.podtytul(doc, styl, "Zasób argumentów:")
        for x in za:
            _sekcje.punkt(doc, styl, str(x))
    if not (rs or za):
        _sekcje.akapit(doc, styl, "[brak rejestru szans / zasobu argumentów]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "10. Wektory ryzyka utrzymane")
    wr = ak.get("wektory_ryzyka") or []
    if wr:
        for x in wr:
            _sekcje.punkt(doc, styl, str(x))
    else:
        _sekcje.akapit(doc, styl, "[brak utrzymanych wektorów ryzyka]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "11. Rozstrzygnięcia posiedzeń sądu próbnego")
    sp = ak.get("sad_probny") or []
    if sp:
        for x in sp:
            _sekcje.punkt(doc, styl, str(x if not isinstance(x, dict)
                          else x.get("rozstrzygniecie") or x.get("opis", "—")))
    else:
        _sekcje.akapit(doc, styl, "[brak rozstrzygnięć sądu próbnego]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)
    return _sklad.zloz_do_pdf(doc, sciezka)


# ── Odpis Karty Sprawy ──────────────────────────────────────────────────────
# Etykiety kontroli obligatoryjnych — wylacznie nazwane klucze (bez numerkow
# jako uchwytow i bez oznaczen zargonowych); postac dokumentu posluguje sie nazwami.
_ETYKIETY_KONTROLI = {
    "dopuszczalnosc_wlasciwosc": "Kontrola dopuszczalnosci i wlasciwosci",
    "terminy_koszty": "Kontrola terminow i kosztow",
    "powiazania": "Kontrola powiazan",
}


def _nazwa_wyniku(styl, surowy):
    """Mapuje surowy wynik kontroli na nazwany wynik i kolor."""
    tekst = str(surowy or "—").strip().upper()
    if tekst in ("POZYTYWNY", "WYNIK POZYTYWNY"):
        return "wynik pozytywny", styl.stan_pozytywny
    if tekst in ("NEGATYWNY", "WYNIK NEGATYWNY"):
        return "wynik negatywny", styl.stan_negatywny
    if tekst in ("ODSTAPIONY", "WYNIK ODSTAPIONY"):
        return "wynik odstapiony", styl.stan_ostrzegawczy
    return str(surowy or "—"), styl.tekst


def zloz_odpis_karty_sprawy(ctx: dict, sciezka: str) -> str:
    """Sklada Karte sprawy — karte ewidencyjna akt (sekretariat/rozdzielnik teczki).

    Dwie czesci, bez tresci analitycznych (te naleza do pozostalych opracowan):
    (1) naglowek ewidencyjny — data, sygnatura, organ prowadzacy, strony, etap
    procesowy, terminy oznaczone; (2) chronologiczny wykaz dokumentow akt —
    rodzaj/przedmiot dokumentu (nie nazwy plikow), data dokumentu, strona
    sporzadzajaca, doreczenie, numery kart, zalaczniki/uwagi. Celem jest pewnosc,
    ze dokumenty fizycznie obecne w teczce sa ujete w aktach i opracowaniach.
    """
    ca = ctx.get("karta") or ctx.get("case") or {}
    sygn, data = _meta(ctx)
    doc, styl, ozn, ostrz = zbuduj_dokument("Karta sprawy", sygn, data)

    # 1. Naglowek ewidencyjny — mala tabela metryczna, tylko pola niezbedne.
    strony = ca.get("strony")
    if isinstance(strony, (list, tuple)):
        strony = "; ".join(
            f"{s.get('rola', '—')}: {s.get('nazwa', '—')}"
            if isinstance(s, dict) else str(s) for s in strony)
    terminy = ca.get("terminy")
    if isinstance(terminy, (list, tuple)):
        terminy = "; ".join(str(t) for t in terminy)
    _metryka.metryka_dokumentu(doc, styl, {
        "sygnatura": sygn,
        "strony": strony or "—",
        "organ": ca.get("organ", "—"),
        "etap": ca.get("etap", "—"),
        "terminy": terminy or "—",
        "data": data,
    })

    # 2. Wykaz dokumentow akt — chronologicznie.
    _sekcje.naglowek_sekcji(doc, styl, "Wykaz dokumentów akt")
    wykaz = ca.get("wykaz") or ca.get("dokumenty") or []
    naglowki = ["Lp.", "Data", "Rodzaj / przedmiot dokumentu",
                "Strona sporządzająca", "Doręczenie", "Karty", "Załączniki"]
    dane = []
    for i, d in enumerate(wykaz, 1):
        if isinstance(d, dict):
            zal = d.get("zalaczniki")
            if isinstance(zal, (list, tuple)):
                zal = "; ".join(str(z) for z in zal)
            dane.append([
                str(i),
                str(d.get("data", "—")),
                str(d.get("rodzaj") or d.get("przedmiot", "—")),
                str(d.get("strona") or d.get("od", "—")),
                str(d.get("doreczenie", "—")),
                str(d.get("karty") or d.get("karta", "—")),
                str(zal or d.get("uwagi", "—")),
            ])
        else:
            dane.append([str(i), "—", str(d), "—", "—", "—", "—"])
    szer = [0.35, 0.98, 1.42, 1.02, 0.90, 0.60, 1.00]
    _tabele.tabela_naglowkowa(
        doc, styl, naglowki, dane, szer,
        komunikat_pusty="[brak dokumentów w wykazie — wpis do uzupełnienia]")
    return _sklad.zloz_do_pdf(doc, sciezka)


# ── Analiza Prawna ──────────────────────────────────────────────────────────
def zloz_analize_prawna(ctx: dict, sciezka: str) -> str:
    """Sklada Analize Prawna na szablonie firmowym.

    Odwzorowuje zbiorcze ustalenia prawne: podstawy prawne wraz z metryka
    temporalna (tempus regit actum), linie orzecznicze wraz z hierarchia rangi
    i prowenancja, kontrola zgodnosci konstytucyjno-konwencyjnej, subsumpcja
    (podstawy piecioelementowe), argumentacja nieoczywista oraz kandydaci na
    zasadnicza linie procesowa. Tresc pochodzi z ustalen — generator sklada postac.
    """
    ra = ctx.get("ratio") or ctx.get("analiza") or {}
    sygn, data = _meta(ctx)
    doc, styl, ozn, ostrz = zbuduj_dokument("Analiza prawna", sygn, data)

    _sekcje.naglowek_sekcji(doc, styl,
                            "1. Podstawy prawne i metryki temporalne (tempus regit actum)")
    pp = ra.get("podstawy_prawne") or []

    def _mt(x):
        mt = x.get("metryka_temporalna")
        return str(mt.get("w_dacie_zdarzenia", "—")) if isinstance(mt, dict) \
            else str(mt or "—")

    _tabele.tabela_naglowkowa(
        doc, styl, ["Norma", "Metryka temporalna", "Teza / zastosowanie"],
        [[str(x.get("norma", "—")), _mt(x),
          str(x.get("teza") or x.get("komentarz", "—"))[:140]]
         for x in pp if isinstance(x, dict)],
        [1.8, 1.8, _SZ - 3.6],
        komunikat_pusty="[brak podstaw prawnych — ustalenie do uzupelnienia]")

    _sekcje.naglowek_sekcji(doc, styl,
                            "2. Linie orzecznicze (ranking rangi · prowenancja)")
    orz = ra.get("orzecznictwo") or []

    def _sila(x):
        rs = x.get("ranking_rangi")
        return f"  ·  ranga {rs.get('waga', '—')}" if isinstance(rs, dict) else ""

    _tabele.tabela_naglowkowa(
        doc, styl, ["Sygnatura / pozycja", "Prowenancja (odwolanie)", "Teza / ocena"],
        [[str(x.get("oznaczenie") or x.get("cytat_pinpoint", "—")),
          str(x.get("prowenancja", "—"))[:60],
          str(x.get("teza", "—"))[:120] + _sila(x)]
         for x in orz if isinstance(x, dict)],
        [1.8, 1.8, _SZ - 3.6],
        komunikat_pusty="[brak linii orzeczniczych — ustalenie do uzupelnienia]")

    _sekcje.naglowek_sekcji(doc, styl,
                            "3. Kontrola zgodnosci konstytucyjno-konwencyjnej")
    zk = ra.get("zgodnosc_konst")
    if isinstance(zk, dict) and zk:
        _metryka.zestawienie(doc, styl, [(k, str(v)) for k, v in list(zk.items())[:6]])
    else:
        _sekcje.akapit(doc, styl,
                       "Nie dotyczy — brak zarzutu niekonstytucyjnosci lub niezgodnosci konwencyjnej.",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl,
                            "4. Subsumpcja — podstawy piecioelementowe (norma / prog / fakt / dowod / skutek)")
    sub = ra.get("subsumpcja") or []
    if sub:
        for i, k in enumerate(sub, 1):
            war = k.get("warianty") if isinstance(k.get("warianty"), dict) else {"A": k}
            for wkey, w in war.items():
                _sekcje.podtytul(doc, styl,
                                 f"Podstawa {i}" + (f" · wariant {wkey}" if wkey != "A" else ""))
                _metryka.zestawienie(doc, styl, [
                    ("Norma", str(w.get("norma", "—"))),
                    ("Prog", str(w.get("prog", "—"))),
                    ("Fakt", str(w.get("fakt", "—"))),
                    ("Dowod", str(w.get("dowod", "—"))),
                    ("Skutek", str(w.get("skutek", "—"))),
                ])
    else:
        _sekcje.akapit(doc, styl,
                       "[brak podstaw subsumpcyjnych — ustalenie do uzupelnienia]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "5. Argumentacja nieoczywista")
    ar = ra.get("argumentacja_niezbo") or {}
    kg = ar.get("klauzule_gen") or []
    ls = ar.get("lex_specialis_ukryta") or ar.get("lex_specialis") or []
    if kg:
        _sekcje.podtytul(doc, styl, "Klauzule generalne:")
        for x in kg:
            _sekcje.punkt(doc, styl, str(x))
    if ls:
        _sekcje.podtytul(doc, styl, "Lex specialis (nieoczywista):")
        for x in ls:
            _sekcje.punkt(doc, styl, str(x))
    if ar.get("synteza"):
        _sekcje.akapit(doc, styl, "Synteza: " + str(ar["synteza"]))
    if not (kg or ls or ar.get("synteza")):
        _sekcje.akapit(doc, styl,
                       "[brak argumentacji nieoczywistej — ustalenie do uzupelnienia]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "6. Doktryna")
    dok = ra.get("doktryna") or []
    if dok:
        for x in dok:
            if isinstance(x, dict):
                _sekcje.punkt_definicyjny(
                    doc, styl, str(x.get("zrodlo", "—")), str(x.get("teza", "—")))
            else:
                _sekcje.punkt(doc, styl, str(x))
    else:
        _sekcje.akapit(doc, styl, "[brak powołań doktryny — ustalenie do uzupełnienia]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(
        doc, styl,
        "7. Weryfikacja prawidłowości przepisów zastosowanych przez stronę przeciwną albo organ")
    wp = ra.get("weryfikacja_przeciwnika") or ra.get("weryfikacja") or []
    _tabele.tabela_naglowkowa(
        doc, styl, ["Przepis / zastosowanie", "Ustalenie", "Zarzut / sprzeczność"],
        [[str(x.get("przepis", "—")), str(x.get("ustalenie", "—"))[:120],
          str(x.get("zarzut", "—"))[:100]]
         for x in wp if isinstance(x, dict)],
        [1.9, _SZ - 3.9, 2.0],
        komunikat_pusty="[brak uchybień w zastosowaniu przepisów — bez zarzutu]")

    _sekcje.naglowek_sekcji(doc, styl, "8. Poszukiwanie argumentu rozstrzygającego")
    ar2 = ra.get("argument_rozstrzygajacy") or {}
    if ar2:
        _metryka.zestawienie(doc, styl, [
            ("Punkt nośny strony przeciwnej", str(ar2.get("punkt_nosny", "—"))),
            ("Podważenie", str(ar2.get("podwazenie", "—"))),
            ("Warunek obalenia", str(ar2.get("warunek", "—"))),
        ])
    else:
        _sekcje.akapit(doc, styl,
                       "[argument rozstrzygający — ustalenie do uzupełnienia]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl,
                            "9. Zasadnicza linia procesowa i Ocena linii procesowej")
    zl = ra.get("zasadnicza_linia") or {}
    if zl:
        if zl.get("opis"):
            _sekcje.akapit(doc, styl, str(zl["opis"]))
        oc = zl.get("ocena")
        if isinstance(oc, dict):
            _metryka.zestawienie(doc, styl, [(k, str(v)) for k, v in oc.items()])
        elif oc:
            _sekcje.akapit(doc, styl, "Ocena: " + str(oc), justowanie=False,
                           kolor=styl.akcent)
        for s in (zl.get("skladowe") or []):
            _sekcje.punkt(doc, styl, str(s))
    else:
        _sekcje.akapit(doc, styl,
                       "[zasadnicza linia procesowa — ustalenie do uzupełnienia]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "10. Wynik posiedzeń sądu próbnego")
    sp = ra.get("sad_probny") or {}
    if sp:
        if sp.get("wynik"):
            _sekcje.teza(doc, styl, str(sp["wynik"]))
        for p in (sp.get("posiedzenia") or []):
            _sekcje.punkt(doc, styl, str(p if not isinstance(p, dict)
                          else p.get("rozstrzygniecie") or p.get("opis", "—")))
    else:
        _sekcje.akapit(doc, styl, "[brak posiedzeń sądu próbnego]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "11. Wnioski co do zasadności roszczeń i zarzutów")
    wn = ra.get("wnioski")
    if isinstance(wn, (list, tuple)) and wn:
        for x in wn:
            _sekcje.punkt(doc, styl, str(x))
    elif isinstance(wn, str) and wn.strip():
        _sekcje.akapit(doc, styl, wn)
    else:
        _sekcje.akapit(doc, styl, "[wnioski — ustalenie do uzupełnienia]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)
    return _sklad.zloz_do_pdf(doc, sciezka)


# ── Memorandum Sprawy ───────────────────────────────────────────────────────
def zloz_memorandum_sprawy(ctx: dict, sciezka: str) -> str:
    """Sklada Memorandum — dokument przygotowania do rozprawy dla Operatora.

    Memorandum sporzadza sie wylacznie, gdy w sprawie jest wyznaczony termin
    rozprawy; nie jest dokumentem wiedzy o sprawie (te dostarcza Mapa sprawy).
    Zawiera pelne przygotowanie do rozprawy: przedmiot i stan rozprawy, scenariusz
    z wariantami warunkowymi, tresci wystapien do odczytania, pytania do swiadkow
    budowane pod strategie, wnioski procesowe i uwagi do protokolu, punkty
    krytyczne, mowe koncowa (gdy stadium tego wymaga), terminy oraz rekomendacje.
    Uklad jest adaptacyjny — sekcje pojawiaja sie wylacznie, gdy dana czesc jest
    przewidziana w sprawie. Tresc przekazuje sie w ctx['memorandum'].
    """
    m = ctx.get("memorandum") or ctx.get("strategia") or {}
    sygn, data = _meta(ctx)
    doc, styl, ozn, ostrz = zbuduj_dokument("Memorandum", sygn, data)

    # Naglowek ewidencyjny z terminem rozprawy.
    _metryka.metryka_dokumentu(doc, styl, {
        "sygnatura": sygn,
        "strony": m.get("strony", "—"),
        "organ": m.get("organ", "—"),
        "etap": m.get("etap", "—"),
        "terminy": m.get("termin_rozprawy", "—"),
        "data": data,
    })

    # Numeracja dynamiczna — sekcje sa warunkowe, wiec numer nadaje sie kolejnym
    # faktycznie zlozonym sekcjom (brak luk przy pominietych czesciach).
    _numer = [0]

    def _sekcja(tytul):
        _numer[0] += 1
        _sekcje.naglowek_sekcji(doc, styl, f"{_numer[0]}. {tytul}")

    _sekcja("Przedmiot i stan rozprawy")
    _sekcje.akapit(doc, styl, str(m.get("stan")
                   or "[stan sprawy i przedmiot rozprawy — do uzupełnienia]"))

    _sekcja("Scenariusz rozprawy (warianty warunkowe)")
    scen = m.get("scenariusze") or m.get("scenariusz") or []
    if scen:
        for i, s in enumerate(scen, 1):
            if isinstance(s, dict):
                _sekcje.podtytul(doc, styl,
                                 f"{i}. {s.get('punkt') or s.get('sytuacja', '—')}")
                for w in (s.get("warianty") or []):
                    if isinstance(w, dict):
                        _sekcje.punkt_definicyjny(
                            doc, styl,
                            f"jeżeli {w.get('gdy') or w.get('jesli', '—')}",
                            str(w.get("tok") or w.get("wowczas", "—")))
                    else:
                        _sekcje.punkt(doc, styl, str(w))
            else:
                _sekcje.punkt(doc, styl, str(s))
    else:
        _sekcje.akapit(doc, styl, "[scenariusz rozprawy — do uzupełnienia]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    wyst = m.get("wystapienia") or []
    if wyst:
        _sekcja("Treści wystąpień")
        for w in wyst:
            if isinstance(w, dict):
                if w.get("moment"):
                    _sekcje.podtytul(doc, styl, str(w["moment"]))
                _sekcje.blok(doc, styl, w.get("cel"), str(w.get("tresc", "—")))
            else:
                _sekcje.akapit(doc, styl, str(w))

    pyt = m.get("pytania_swiadkom") or m.get("pytania") or []
    if pyt:
        _sekcja("Pytania do świadków (pod strategię procesową)")
        for grupa in pyt:
            if isinstance(grupa, dict):
                naglow = str(grupa.get("swiadek") or "Świadek")
                if grupa.get("cel"):
                    naglow += f" — cel: {grupa['cel']}"
                _sekcje.podtytul(doc, styl, naglow)
                _sekcje.lista_numerowana(doc, styl, grupa.get("pytania") or [])
            else:
                _sekcje.punkt(doc, styl, str(grupa))

    wnioski = m.get("wnioski") or []
    uwagi = m.get("uwagi_protokol") or m.get("zarzuty_protokol") or []
    if wnioski or uwagi:
        _sekcja("Wnioski procesowe i uwagi do protokołu")
        if wnioski:
            _sekcje.podtytul(doc, styl, "Wnioski:")
            for x in wnioski:
                _sekcje.punkt(doc, styl, str(x))
        if uwagi:
            _sekcje.podtytul(doc, styl, "Uwagi i zastrzeżenia do protokołu:")
            for x in uwagi:
                _sekcje.punkt(doc, styl, str(x))

    kryt = m.get("punkty_krytyczne") or m.get("uwaga") or []
    if kryt:
        _sekcja("Na co zwrócić uwagę")
        for x in kryt:
            _sekcje.punkt(doc, styl, str(x))

    mk = m.get("mowa_koncowa")
    if mk:
        _sekcja("Mowa końcowa")
        for ak in (mk if isinstance(mk, (list, tuple)) else [mk]):
            _sekcje.akapit(doc, styl, str(ak))

    terminy = m.get("terminy")
    if terminy:
        _sekcja("Terminy i termin reakcji")
        if isinstance(terminy, dict):
            _metryka.zestawienie(doc, styl,
                                 [(k, str(v)) for k, v in terminy.items()])
        elif isinstance(terminy, (list, tuple)):
            for x in terminy:
                _sekcje.punkt(doc, styl, str(x))
        else:
            _sekcje.akapit(doc, styl, str(terminy))

    rek = m.get("rekomendacje") or m.get("rekomendacja")
    if rek:
        _sekcja("Rekomendacje")
        for x in (rek if isinstance(rek, (list, tuple)) else [rek]):
            _sekcje.punkt(doc, styl, str(x))
    return _sklad.zloz_do_pdf(doc, sciezka)


# ── Opracowanie ogolne (z blokow tresci) ────────────────────────────────────
def zloz_opracowanie(ctx: dict, sciezka: str) -> str:
    """Sklada opracowanie ogolne z blokow tresci na szablonie firmowym.

    Tresc opracowania przekazuje sie jako liste blokow (ctx['bloki']); generator
    sklada wylacznie ich postac. Obslugiwane typy blokow:
      {typ:'naglowek'|'podtytul'|'akapit', tekst}
      {typ:'teza', tekst}                            — wyrozniony lead
      {typ:'blok', lead?, tekst}                     — separowany pasaz
      {typ:'lista'|'lista_num', punkty:[...]}
      {typ:'lista_def', pary:[[lead,tresc],...]}
      {typ:'tabela_meta', wiersze:[[klucz,wartosc],...]}
      {typ:'tabela', naglowki:[...], wiersze:[[...]], szerokosci?:[...], pusty?:str}
    Opcjonalne ctx['oznaczenie_robocze'] renderuje pas oznaczenia roboczego.
    """
    sygn, data = _meta(ctx)
    doc, styl, ozn, ostrz = zbuduj_dokument(str(ctx.get("tytul", "Opracowanie")),
                                            sygn, data)
    znak = ctx.get("oznaczenie_robocze")
    if znak:
        _sekcje.oznaczenie_robocze(doc, styl, str(znak))
    for blk in (ctx.get("bloki") or []):
        t = blk.get("typ")
        if t == "naglowek":
            _sekcje.naglowek_sekcji(doc, styl, str(blk.get("tekst", "")))
        elif t == "podtytul":
            _sekcje.podtytul(doc, styl, str(blk.get("tekst", "")))
        elif t == "teza":
            _sekcje.teza(doc, styl, str(blk.get("tekst", "")))
        elif t == "akapit":
            _sekcje.akapit(doc, styl, str(blk.get("tekst", "")))
        elif t == "lista":
            for x in (blk.get("punkty") or []):
                _sekcje.punkt(doc, styl, str(x))
        elif t == "lista_num":
            _sekcje.lista_numerowana(doc, styl, blk.get("punkty") or [])
        elif t == "lista_def":
            for par in (blk.get("pary") or []):
                lead, tresc = (par[0], par[1]) if isinstance(par, (list, tuple)) \
                    and len(par) > 1 else (par, "")
                _sekcje.punkt_definicyjny(doc, styl, lead, tresc)
        elif t == "blok":
            _sekcje.blok(doc, styl, blk.get("lead"), str(blk.get("tekst", "")))
        elif t == "tabela_meta":
            _metryka.zestawienie(doc, styl, blk.get("wiersze") or [])
        elif t == "tabela":
            ngl = blk.get("naglowki") or []
            szer = blk.get("szerokosci")
            if not szer and ngl:
                szer = [round(_SZ / len(ngl), 2)] * len(ngl)
            _tabele.tabela_naglowkowa(doc, styl, ngl, blk.get("wiersze") or [],
                                      szer or [_SZ], blk.get("pusty"))
    return _sklad.zloz_do_pdf(doc, sciezka)


# ── Konspekt pisma ──────────────────────────────────────────────────────────
# Kolejnosc i etykiety pol konspektu wedle slownika pojec kanonu.
_POLA_KONSPEKTU = [
    ("oznaczenie_sprawy", "Oznaczenie sprawy"),
    ("strona_obslugiwana", "Strona obslugiwana w sprawie"),
    ("zadania", "Zadania"),
    ("cel", "Cel pisma w toku sprawy"),
    ("porzadek", "Porzadek zarzutow albo twierdzen"),
    ("podstawy", "Podstawy"),
    ("wykaz_dowodow", "Wykaz dowodow"),
    ("linia_procesowa", "Zasadnicza linia procesowa"),
    ("material_odroczony", "Material swiadomie odroczony (wraz z podstawa dopuszczalnosci)"),
    ("terminy", "Terminy"),
    ("zastrzezenia", "Zastrzezenia"),
    ("wnioski", "Wnioski"),
]


def zloz_konspekt(ctx: dict, sciezka: str) -> str:
    """Sklada konspekt pisma na szablonie firmowym (postac robocza do zatwierdzenia).

    Konspekt jest planem pisma sporzadzanym przed redakcja i podlega przedlozeniu
    Operatorowi do zatwierdzenia. Pola konspektu przekazuje sie w
    ctx['konspekt'] jako slownik; kazde pole moze byc tekstem lub lista pozycji.
    Brakujace pole renderuje sie jako jawny znak uzupelnienia w redakcji.
    """
    ko = ctx.get("konspekt") or {}
    sygn, data = _meta(ctx)
    # Tytul = realny rodzaj pisma (Pozew / Sprzeciw / Pismo procesowe / Wniosek);
    # slowo "Konspekt" nie przechodzi do tytulu druku.
    tytul = str(ko.get("rodzaj_pisma") or ko.get("cel_pisma")
                or ko.get("profil") or "Pismo procesowe")
    doc, styl, ozn, ostrz = zbuduj_dokument(tytul, sygn, data)
    _sekcje.oznaczenie_robocze(
        doc, styl,
        "Konspekt do zatwierdzenia przez Operatora — postać robocza; "
        "po zatwierdzeniu redaguje się pełne pismo procesowe.")

    # Naglowek ewidencyjny zamiast komparycji.
    _metryka.metryka_dokumentu(doc, styl, {
        "sygnatura": sygn,
        "strony": ko.get("strony", "—"),
        "organ": ko.get("organ", "—"),
        "data": data,
    })

    # Petitum — w calosci (jak w finalnym pismie).
    _sekcje.naglowek_sekcji(doc, styl, "Petitum")
    pet = ko.get("petitum")
    if isinstance(pet, (list, tuple)) and pet:
        _sekcje.lista_numerowana(
            doc, styl,
            [str(p.get("tresc") if isinstance(p, dict) else p) for p in pet])
    elif isinstance(pet, str) and pet.strip():
        _sekcje.akapit(doc, styl, pet)
    else:
        _sekcje.akapit(doc, styl, "[petitum — do uzupełnienia]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    # Szkielet rozdzialow uzasadnienia — po 1–2 zdania (zamiar rozdzialu).
    _sekcje.naglowek_sekcji(doc, styl, "Uzasadnienie — szkielet rozdziałów")
    rozdz = ko.get("rozdzialy") or ko.get("uzasadnienie") or []
    if rozdz:
        for i, r in enumerate(rozdz, 1):
            if isinstance(r, dict):
                _sekcje.podtytul(doc, styl, f"{i}. {r.get('tytul', '—')}")
                _sekcje.akapit(doc, styl, str(
                    r.get("skrot") or r.get("zamiar") or r.get("tresc", "—")))
            else:
                _sekcje.punkt(doc, styl, str(r))
    else:
        _sekcje.akapit(doc, styl, "[rozdziały uzasadnienia — do uzupełnienia]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    # Wnioski dowodowe / zalaczniki — skrotem, jesli podane.
    for klucz, etykieta in (("wnioski", "Wnioski dowodowe"),
                            ("zalaczniki", "Załączniki")):
        v = ko.get(klucz)
        if v:
            _sekcje.naglowek_sekcji(doc, styl, etykieta)
            for x in (v if isinstance(v, (list, tuple)) else [v]):
                _sekcje.punkt(doc, styl, str(x))
    return _sklad.zloz_do_pdf(doc, sciezka)


# ── Zarzadzenie Prowadzącego sprawę ─────────────────────────────────────────
def zloz_zarzadzenie(ctx: dict, sciezka: str) -> str:
    """Sklada zarzadzenie Prowadzącego sprawę na szablonie firmowym.

    Odwzorowuje zapisy zarzadzenia: oznaczenie sprawy, strony i pelnomocnicy,
    organ i instancja, daty, wykaz dokumentow korespondencji, stwierdzenie
    prawidlowosci dekretacji, wyniki analizy wstepnej, rozstrzygniecie o brakach
    formalnych, kwalifikacja dalszego biegu, termin reakcji z klauzula pilnosci,
    polecenia dla dalszego biegu oraz oznaczenie Prowadzącego sprawę i miejsce
    na adnotacje Operatora. Tresc pochodzi z zarzadzenia — generator
    sklada postac.
    """
    z = ctx.get("zarzadzenie") or {}
    sygn, data = _meta(ctx)
    doc, styl, ozn, ostrz = zbuduj_dokument("Zarzadzenie Prowadzącego sprawę",
                                            sygn, data)

    _sekcje.naglowek_sekcji(doc, styl, "1. Oznaczenie sprawy i stron")
    ozn_spr = z.get("oznaczenie_sprawy") or {}
    _metryka.metryka_dokumentu(doc, styl, {
        "sygnatura": ozn_spr.get("sygnatura") or sygn,
        "strony": ozn_spr.get("strony"),
        "organ": ozn_spr.get("organ"),
        "instancja": ozn_spr.get("instancja"),
        "data_wszczecia": ozn_spr.get("data_wszczecia"),
        "data": z.get("data_wydania") or data,
    })
    strony = z.get("strony") or []
    if strony:
        _tabele.tabela_naglowkowa(
            doc, styl, ["Rola procesowa", "Strona", "Pelnomocnik"],
            [[str(x.get("rola", "—")), str(x.get("nazwa", "—")),
              str(x.get("pelnomocnik", "—"))]
             for x in strony if isinstance(x, dict)],
            [1.8, _SZ - 4.2, 2.4])

    _sekcje.naglowek_sekcji(doc, styl, "2. Wykaz dokumentow korespondencji objetych zarzadzeniem")
    dok = z.get("wykaz_dokumentow") or []
    _tabele.tabela_naglowkowa(
        doc, styl,
        ["Numer rejestracyjny", "Rodzaj dokumentu", "Data dokumentu", "Data doreczenia"],
        [[str(x.get("numer", "—")), str(x.get("rodzaj", "—")),
          str(x.get("data_dokumentu", "—")), str(x.get("data_doreczenia", "—"))]
         for x in dok if isinstance(x, dict)],
        [1.7, _SZ - 5.1, 1.7, 1.7],
        komunikat_pusty="[brak wykazu dokumentow korespondencji]")

    _sekcje.naglowek_sekcji(doc, styl, "3. Stwierdzenie prawidlowosci dekretacji")
    _sekcje.akapit(doc, styl, str(z.get("dekretacja")
                   or "Dekretacje korespondencji uznaje sie za prawidlowa."))

    _sekcje.naglowek_sekcji(doc, styl, "4. Wyniki analizy wstepnej")
    aw = z.get("analiza_wstepna") or {}
    wiersze_aw = []
    for klucz, etykieta in (("terminy", "Terminy procesowe"),
                            ("koszty", "Koszty"),
                            ("rodzaj_postepowania", "Rodzaj postepowania"),
                            ("sprawy_powiazane", "Sprawy powiazane")):
        wartosc = aw.get(klucz)
        if isinstance(wartosc, (list, tuple)):
            wartosc = "; ".join(str(x) for x in wartosc)
        if wartosc not in (None, "", "—"):
            wiersze_aw.append((etykieta, str(wartosc)))
    if wiersze_aw:
        _metryka.zestawienie(doc, styl, wiersze_aw)
    znaczenie = aw.get("znaczenie_dokumentow") or []
    if znaczenie:
        _sekcje.podtytul(doc, styl, "Znaczenie procesowe dokumentow:")
        for x in znaczenie:
            _sekcje.punkt(doc, styl, str(x))
    if not (wiersze_aw or znaczenie):
        _sekcje.akapit(doc, styl, "[brak wynikow analizy wstepnej]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "5. Rozstrzygniecie o brakach formalnych")
    braki = z.get("braki_formalne") or {}
    wykaz_brakow = braki.get("wykaz") or []
    if wykaz_brakow:
        for x in wykaz_brakow:
            _sekcje.punkt(doc, styl, str(x))
        _metryka.zestawienie(doc, styl, [
            ("Termin uzupelnienia", str(braki.get("termin", "—"))),
            ("Skutek nieuzupelnienia", str(braki.get("skutek", "—"))),
        ])
    else:
        _sekcje.akapit(doc, styl, "Brakow formalnych nie stwierdzono.",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "6. Kwalifikacja dalszego biegu")
    kb = z.get("kwalifikacja_biegu") or {}
    _sekcje.teza(doc, styl, str(kb.get("postepowanie", "—")))
    if kb.get("uzasadnienie"):
        _sekcje.akapit(doc, styl, "Uzasadnienie wyboru: " + str(kb["uzasadnienie"]))
    if kb.get("adnotacja_rownolegla"):
        _sekcje.akapit(doc, styl, "Adnotacja o rownoleglej czynnosci procesowej: "
                       + str(kb["adnotacja_rownolegla"]), justowanie=True,
                       kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "7. Termin reakcji i klauzula pilnosci")
    tr = z.get("termin_reakcji") or {}
    klauzula = str(tr.get("klauzula", "—")).strip().upper()
    kolor_kl = styl.stan_ostrzegawczy if "PRZYSPIESZ" in klauzula else styl.tekst
    _metryka.zestawienie(doc, styl, [
        ("Zatwierdzony termin reakcji", str(tr.get("termin", "—"))),
        ("Klauzula pilnosci", (str(tr.get("klauzula", "—")), kolor_kl)),
    ])

    _sekcje.naglowek_sekcji(doc, styl, "8. Polecenia dla dalszego biegu")
    polecenia = z.get("polecenia") or []
    if polecenia:
        for x in polecenia:
            _sekcje.punkt(doc, styl, str(x))
    else:
        _sekcje.akapit(doc, styl, "[brak polecen dla dalszego biegu]",
                       justowanie=False, kolor=styl.akcent_pomocniczy)

    _sekcje.naglowek_sekcji(doc, styl, "Oznaczenie i adnotacje")
    _metryka.zestawienie(doc, styl, [
        ("Wydal", str(z.get("prowadzacy_sprawe") or ozn.wydawca)),
        ("Data wydania", str(z.get("data_wydania") or data)),
    ])
    _sekcje.podtytul(doc, styl, "Miejsce na adnotacje Operatora:")
    _sekcje.akapit(doc, styl, str(z.get("adnotacje_prowadzacego") or " "))
    return _sklad.zloz_do_pdf(doc, sciezka)


# ── Pakiet opracowan sprawy ─────────────────────────────────────────────────
def zloz_opracowania_sprawy(ctx: dict, katalog: str) -> list[str]:
    """Sklada pakiet czterech opracowan sprawy na szablonie firmowym.

    Opracowania sprawy (wedle kanonu): odpis Karty Sprawy, odpis Mapy Sprawy,
    Analiza Prawna oraz Memorandum Sprawy. Zwraca liste sciezek zapisanych
    dokumentow (kolejnosc jak wyzej).
    """
    os.makedirs(katalog, exist_ok=True)
    return [
        zloz_odpis_karty_sprawy(ctx, os.path.join(katalog, "01_odpis_karty_sprawy.pdf")),
        zloz_odpis_mapy_sprawy(ctx, os.path.join(katalog, "02_odpis_mapy_sprawy.pdf")),
        zloz_analize_prawna(ctx, os.path.join(katalog, "03_analiza_prawna.pdf")),
        zloz_memorandum_sprawy(ctx, os.path.join(katalog, "04_memorandum_sprawy.pdf")),
    ]
