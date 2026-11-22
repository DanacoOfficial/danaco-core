# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Podział pliku wpływu według granic pism i rozpoznanie rodzaju dokumentu
=======================================================================

Przyjęcie korespondencji obejmuje rozpoznanie i podział: jeden plik wpływu
(skan albo PDF) potrafi obejmować kilka odrębnych pism. Ten moduł ustala
granice pism i rozpoznaje rodzaj każdego wyodrębnionego dokumentu, tak by każdy
mógł zostać zarejestrowany jako odrębny plik pod własnym numerem rejestracyjnym.

Rozpoznanie jest heurystyczne (sygnały nagłówkowe i tytułowe) — służy jako
propozycja podziału i dekretacji, nie wiąże Starszego Referenta. Sam podział
pliku (o ile dostępny zapis PDF) zachowuje treść bez zmiany.

Wynik podziału: lista wyodrębnionych pism {od_strony, do_strony, rodzaj,
pewnosc, sygnaly} oraz — jeśli poproszono i zapis PDF jest dostępny — ścieżki
plików składowych.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

# ── słownik rodzajów pism (sygnały tytułowe/treściowe) ──
# Kolejność ma znaczenie: bardziej szczegółowe wzorce przed ogólnymi.
_RODZAJE = [
    ("odpowiedz_na_pozew", [r"odpowied[źz]\s+na\s+pozew"]),
    ("odpowiedz_na_apelacje", [r"odpowied[źz]\s+na\s+apelacj"]),
    ("pozew", [r"\bpozew\b", r"wnosz[ęe]\s+o\s+zas[ąa]dzenie", r"pozew\s+o\s+zap[łl]at"]),
    ("apelacja", [r"\bapelacj[aię]"]),
    ("skarga_kasacyjna", [r"skarga\s+kasacyjna"]),
    ("skarga_przewleklosc", [r"skarga\s+na\s+przewlek[łl]o[śs][ćc]"]),
    ("zazalenie", [r"za[żz]alenie"]),
    ("sprzeciw", [r"sprzeciw\s+od", r"sprzeciw\s+wobec"]),
    ("zarzuty_od_nakazu", [r"zarzuty\s+od\s+nakazu"]),
    ("nakaz_zaplaty", [r"nakaz\s+zap[łl]aty"]),
    ("wyrok", [r"\bwyrok\b", r"w\s+imieniu\s+rzeczypospolitej"]),
    ("postanowienie", [r"\bpostanowienie\b", r"\bpostanawia\b"]),
    ("zarzadzenie", [r"\bzarz[ąa]dzenie\b"]),
    ("wezwanie", [r"\bwezwanie\b", r"wzywa\s+si[ęe]"]),
    ("zawiadomienie", [r"\bzawiadomienie\b", r"zawiadamia\s+si[ęe]"]),
    ("pelnomocnictwo", [r"pe[łl]nomocnictwo", r"udzielam\s+pe[łl]nomocnictwa"]),
    ("wniosek", [r"\bwniosek\s+o\b", r"wnosz[ęe]\s+o\b"]),
    ("pismo_przygotowawcze", [r"pismo\s+przygotowawcze"]),
]

# ── sygnały granicy pisma (początek nowego dokumentu na stronie) ──
_RE_MIEJSCOWOSC_DATA = re.compile(
    r"[A-ZŁŚŻŹĆÓĄĘŃ][\wąęółśżźćń]+,\s*(?:dnia\s+)?\d{1,2}[.\s]\s*"
    r"(?:\d{1,2}|stycznia|lutego|marca|kwietnia|maja|czerwca|lipca|sierpnia|"
    r"wrze[śs]nia|pa[źz]dziernika|listopada|grudnia)[.\s]", re.IGNORECASE)
_RE_SAD = re.compile(r"\bs[ąa]d\s+(rejonowy|okr[ęe]gowy|apelacyjny|najwy[żz]szy)\b", re.IGNORECASE)
_RE_SYGN = re.compile(r"\bsygn\.?\s*akt\b", re.IGNORECASE)
_RE_ZALACZNIKI = re.compile(r"\bza[łl][ąa]cznik(?:i|[óo]w)?\s*:", re.IGNORECASE)


def rozpoznaj_rodzaj(tekst: str) -> dict:
    """Rozpoznaje rodzaj dokumentu z jego treści. Zwraca {rodzaj, pewnosc,
    sygnaly}. `pewnosc` ∈ {wysoka, srednia, niska, brak}. Nagłówek (pierwsze
    ~800 znaków) waży mocniej — tytuł pisma stoi u góry."""
    t = (tekst or "").lower()
    naglowek = t[:800]
    trafienia: list[dict] = []
    for rodzaj, wzorce in _RODZAJE:
        sygnaly = []
        w_naglowku = False
        for w in wzorce:
            if re.search(w, naglowek):
                sygnaly.append(w)
                w_naglowku = True
            elif re.search(w, t):
                sygnaly.append(w)
        if sygnaly:
            trafienia.append({"rodzaj": rodzaj, "sygnaly": sygnaly, "w_naglowku": w_naglowku})
    if not trafienia:
        return {"rodzaj": "nierozpoznany", "pewnosc": "brak", "sygnaly": []}
    # pierwszeństwo: trafienie w nagłówku, potem kolejność słownika (szczegółowe wpierw)
    trafienia.sort(key=lambda x: (not x["w_naglowku"],
                                  [r for r, _ in _RODZAJE].index(x["rodzaj"])))
    wybrane = trafienia[0]
    pewnosc = ("wysoka" if wybrane["w_naglowku"]
               else ("srednia" if len(wybrane["sygnaly"]) > 1 else "niska"))
    return {"rodzaj": wybrane["rodzaj"], "pewnosc": pewnosc,
            "sygnaly": wybrane["sygnaly"],
            "inne_kandydaci": [t["rodzaj"] for t in trafienia[1:4]]}


def _sygnaly_granicy(tekst: str, pierwsza: bool) -> list[str]:
    """Sygnały początku nowego pisma na stronie (górna część strony)."""
    gora = (tekst or "")[:700]
    sygnaly = []
    if pierwsza:
        sygnaly.append("pierwsza_strona_pliku")
    if _RE_MIEJSCOWOSC_DATA.search(gora):
        sygnaly.append("naglowek_miejscowosc_data")
    if _RE_SAD.search(gora):
        sygnaly.append("adres_sadu")
    if _RE_SYGN.search(gora):
        sygnaly.append("sygnatura_akt")
    rodzaj = rozpoznaj_rodzaj(tekst)
    if rodzaj["rodzaj"] != "nierozpoznany" and rodzaj["pewnosc"] in ("wysoka", "srednia"):
        sygnaly.append(f"tytul_pisma:{rodzaj['rodzaj']}")
    return sygnaly


def granice_pism(strony: list[dict]) -> list[dict]:
    """Ustala granice pism na podstawie listy stron [{numer, tekst}].

    Strona rozpoczyna nowe pismo, gdy niesie sygnał początku (nagłówek
    miejscowość+data, adres sądu, sygnatura akt lub rozpoznany tytuł pisma).
    Pierwsza strona zawsze otwiera pierwsze pismo. Zwraca listę pism
    {od_strony, do_strony, rodzaj, pewnosc, sygnaly, sygnaly_granicy}."""
    if not strony:
        return []
    strony = sorted(strony, key=lambda s: s.get("numer", 0))
    granice: list[dict] = []
    biezaca: Optional[dict] = None
    for i, s in enumerate(strony):
        numer = s.get("numer", i + 1)
        tekst = s.get("tekst", "") or ""
        sygnaly_gr = _sygnaly_granicy(tekst, pierwsza=(i == 0))
        # granica = pierwsza strona, albo mocny sygnał tytułu/adresu na kolejnej
        mocny = any(x.startswith("tytul_pisma:") or x in ("adres_sadu",)
                    for x in sygnaly_gr)
        naglowkowy = "naglowek_miejscowosc_data" in sygnaly_gr and "sygnatura_akt" in sygnaly_gr
        if biezaca is None or mocny or naglowkowy:
            if biezaca is not None:
                granice.append(biezaca)
            biezaca = {"od_strony": numer, "do_strony": numer, "_tekst": tekst,
                       "sygnaly_granicy": sygnaly_gr}
        else:
            biezaca["do_strony"] = numer
            biezaca["_tekst"] += "\n" + tekst
    if biezaca is not None:
        granice.append(biezaca)

    wynik = []
    for pismo in granice:
        rozpoznanie = rozpoznaj_rodzaj(pismo.pop("_tekst"))
        wynik.append({"od_strony": pismo["od_strony"], "do_strony": pismo["do_strony"],
                      "rodzaj": rozpoznanie["rodzaj"], "pewnosc": rozpoznanie["pewnosc"],
                      "sygnaly": rozpoznanie["sygnaly"],
                      "sygnaly_granicy": pismo["sygnaly_granicy"]})
    return wynik


def _strony_pliku(sciezka: Path, jezyk: str, dpi: int) -> tuple[list[dict], str]:
    """Tekst per strona pliku wpływu: PDF natywny (ekstrakcja) albo skan
    (rozpoznanie treści). Zwraca (strony, tryb)."""
    from . import analiza_pdf
    analiza = analiza_pdf.analizuj_pdf(str(sciezka))
    if not analiza.get("rozpoznanie_tresci_potrzebne"):
        strony = analiza_pdf.ekstraktuj_strony(str(sciezka))
        return [{"numer": s["numer"], "tekst": s["tekst"]} for s in strony], "tekst_natywny"
    from . import rozpoznawanie_tresci
    wynik = rozpoznawanie_tresci.rozpoznaj_pdf(str(sciezka), jezyk=jezyk, dpi=dpi)
    return [{"numer": s["numer"], "tekst": s["tekst"]} for s in wynik["strony"]], "rozpoznanie_tresci"


def _zapisz_skladowe(sciezka: Path, pisma: list[dict], katalog_wyj: Path) -> list[dict]:
    """Zapisuje wyodrębnione pisma jako odrębne PDF (o ile dostępny pypdf).
    Treść jest kopiowana bez zmiany. Zwraca listę {plik} dołączaną do pism."""
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        return []
    katalog_wyj.mkdir(parents=True, exist_ok=True)
    czytnik = PdfReader(str(sciezka))
    wyniki = []
    for i, pismo in enumerate(pisma, 1):
        pisarz = PdfWriter()
        for nr in range(pismo["od_strony"], pismo["do_strony"] + 1):
            if 1 <= nr <= len(czytnik.pages):
                pisarz.add_page(czytnik.pages[nr - 1])
        nazwa = f"{sciezka.stem}_pismo-{i:02d}_{pismo['rodzaj']}.pdf"
        cel = katalog_wyj / nazwa
        with cel.open("wb") as f:
            pisarz.write(f)
        wyniki.append({"indeks": i, "plik": str(cel)})
    return wyniki


def podzial_pliku_wplywu(sciezka: str, *, jezyk: str = "pol", dpi: int = 300,
                         zapisz_skladowe: bool = False,
                         katalog_wyj: "str | None" = None) -> dict:
    """Dzieli plik wpływu według granic pism i rozpoznaje rodzaj każdego pisma.

    Odczytuje tekst per strona (PDF natywny albo rozpoznanie treści skanu),
    ustala granice pism i rozpoznaje ich rodzaj. Gdy `zapisz_skladowe=True` i
    dostępny jest zapis PDF (pypdf), zapisuje każde pismo jako odrębny plik
    (treść bez zmiany). Zwraca {liczba_pism, pisma, tryb_odczytu, ...}."""
    p = Path(sciezka)
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"Brak pliku wpływu: {p}")
    if p.suffix.lower() != ".pdf":
        raise ValueError(f"Podział obsługuje plik PDF; otrzymano: {p.suffix}")
    strony, tryb = _strony_pliku(p, jezyk, dpi)
    pisma = granice_pism(strony)
    ostrzezenia = []
    if zapisz_skladowe:
        cel = Path(katalog_wyj) if katalog_wyj else p.parent / f"{p.stem}_pisma"
        zapisane = _zapisz_skladowe(p, pisma, cel)
        if zapisane:
            for pismo, z in zip(pisma, zapisane):
                pismo["plik"] = z["plik"]
        else:
            ostrzezenia.append(
                "Zapis plików składowych pominięty — brak biblioteki pypdf "
                "(pip install pypdf). Zwrócono sam plan podziału.")
    wynik = {"sciezka": str(p), "liczba_stron": len(strony), "tryb_odczytu": tryb,
             "liczba_pism": len(pisma), "pisma": pisma}
    if ostrzezenia:
        wynik["_ostrzezenie"] = "; ".join(ostrzezenia)
    return wynik
