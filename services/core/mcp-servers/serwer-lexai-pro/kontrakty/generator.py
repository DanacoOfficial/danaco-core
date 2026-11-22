# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Generator deklaracji delegacji czynności z tabel kanonu
=======================================================

Parsuje tabele czynności postępowań (architektura merytoryczna 3.0, rozdz. 6–9)
oraz odwzorowuje czynności redakcyjne wspólnego odcinka biegu (rozdz. 10, proza)
o kolumnach: Czynność | Wykonawca | Materiał wejściowy | Kontrole po czynności |
Pętle i punkty decyzyjne — i wytwarza deklarację delegacji per czynność.

Deklaracja (jedno źródło prawdy delegacji, oddzielone od merytoryki skilli):
  {
    "postepowanie": "<GŁÓWNE|PIONOWE|POZIOME|W_SPRAWIE>",
    "identyfikator": "<postepowanie>/<slug-czynnosci>",
    "czynnosc": "<nazwa czynności>",
    "wykonawca": "<referent_sprawozdawca|starszy_referent|...>",
    "odrebnie_powolany": <bool>,
    "material_wejsciowy": "<tekst>",
    "kontrole": ["kontrola_...", ...],
    "kontrole_nierozpoznane": [...],
    "wymaga_lex": <bool>,
    "narzedzia": ["kontrola_...", "lex_...", ...],
    "punkty_decyzyjne": "<tekst>"
  }

Uruchomienie:
  python -m kontrakty.generator            # wypisuje deklaracje (JSON) na stdout
  python -m kontrakty.generator --zapisz   # zapisuje do kontrakty/wygenerowane/
  python -m kontrakty.generator --sprawdz  # kod 1, gdy są kontrole nierozpoznane
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata as _ud
from pathlib import Path

from . import kontrole as _kontrole

_KATALOG_GLOWNY = Path(__file__).resolve().parents[1]
KANON = _KATALOG_GLOWNY / "docs" / "architektura" / "danaco-architektura-merytoryczna.md"
KATALOG_WYJSCIA = _KATALOG_GLOWNY / "kontrakty" / "wygenerowane"

WERSJA_KANONU = "3.0"

# nagłówek → (kod postępowania, slug). Kolejność = kolejność w kanonie.
POSTEPOWANIA = (
    ("## 6. Postępowanie Główne", "GŁÓWNE", "glowne"),
    ("## 7. Postępowanie Pionowe", "PIONOWE", "pionowe"),
    ("## 8. Postępowanie Poziome", "POZIOME", "poziome"),
    ("## 9. Postępowanie w Sprawie", "W_SPRAWIE", "w-sprawie"),
)

# narzędzia sugerowane, gdy materiał obejmuje kolekcję źródeł prawa
_NARZEDZIA_LEX = ("lex_szukaj", "lex_pakiet", "lex_wiernosc_cytatu")

_WYRAZ_LEX = re.compile(r"danaco\s*lex|kolekcji?\s+źródeł\s+prawa", re.IGNORECASE)

# Czynności redakcyjne (kanon rozdz. 10) — wspólny odcinek biegu wszystkich
# czterech postępowań, kończący się pismem. Rozdział 10 jest prozą (nie tabelą),
# więc czynności są odwzorowane strukturalnie wprost z jego brzmienia. Każdy
# wiersz: [czynność, wykonawca, materiał wejściowy, kontrole po czynności,
# punkty decyzyjne] — przechodzi przez ten sam _deklaracja co tabele rozdz. 6–9.
REDAKCJA_CZYNNOSCI = (
    ["Konspekt", "Referent Sprawozdawca",
     "linia utrzymana w sądzie próbnym, wektory ryzyka utrzymane, rejestr szans "
     "procesowych, wpisy Mapy Sprawy, Karta Sprawy",
     "—",
     "przedłożenie Prowadzącemu sprawę do zatwierdzenia konspektu (o ile nie "
     "zarządzono odstąpienia od konspektu); bez zatwierdzenia redakcji nie podejmuje się"],
    ["Opracowania sprawy", "Starszy Referent",
     "Karta Sprawy, Mapa Sprawy",
     "—",
     "sporządzenie odpisu Karty Sprawy, odpisu Mapy Sprawy, Analizy Prawnej oraz "
     "Memorandum Sprawy (na zasadach opracowań sprawy i szablonów)"],
    ["Redakcja", "Referent Sprawozdawca",
     "zatwierdzony konspekt albo — przy odstąpieniu — utrzymana zasadnicza linia "
     "procesowa i wpisy Mapy Sprawy",
     "Terminy i koszty, Pokrycie dowodowe, Kompletność i prekluzja, Zgodność z "
     "konspektem, Poprawność zarzutów, Poprawność językowa, Pochodzenie źródeł "
     "prawa, Wierność przywołań",
     "wynik negatywny — ponowienie redakcji na zasadach postępowania przy uchybieniach"],
    ["Weryfikacja końcowa", "Starszy Referent",
     "projekt pisma, konspekt (jeżeli sporządzony), akta sprawy",
     "Terminy i koszty, Pokrycie dowodowe, Kompletność i prekluzja, Zgodność z "
     "konspektem, Poprawność zarzutów, Poprawność językowa, Pochodzenie źródeł "
     "prawa, Wierność przywołań, Spójność ustaleń",
     "rozstrzygnięcie: dopuszczenie do wydania / zwrot do poprawy ze wskazaniem / "
     "odmowa wydania (przy odmowie — przedłożenie Prowadzącemu sprawę)"],
    ["Pakiet redakcyjny", "Referent Sprawozdawca",
     "pismo dopuszczone do wydania",
     "Terminy i koszty",
     "wynik czynności Starszy Referent wpisuje do Rejestru Sprawy"],
    ["Wydanie dokumentów", "Starszy Referent",
     "pismo dopuszczone do wydania, pakiet redakcyjny",
     "—",
     "egzemplarz dla Prowadzącego sprawę (PDF na dedykowanym szablonie pisma) oraz "
     "odpis do akt elektronicznych; odnotowanie w Rejestrze Sprawy i — w zakresie "
     "wysyłki — w Dzienniku Korespondencji"],
    ["Złożenie pisma", "Starszy Referent",
     "dyspozycja Prowadzącego sprawę",
     "—",
     "złożenie wyłącznie na podstawie dyspozycji Prowadzącego sprawę; dyspozycję i "
     "czynność złożenia wpisuje się do Rejestru Sprawy"],
)


# Znaki bez dekompozycji zgodności NFKD, wymagające jawnej transliteracji.
# UWAGA: „ł"/„Ł" (U+0142/U+0141) NIE mają dekompozycji NFKD — unicodedata.normalize
# ("NFKD", …) ich nie rozkłada, więc samo odsianie znaków łączących ich nie usuwa.
# Bez tej mapy „ł" przechodzi do slugów jako znak spoza [a-z0-9] (zamieniany na „-",
# np. „złożenie" → „z-ozenie") i psuje dopasowania tekstowe („powołany" nie trafia
# w test „odrebnie powolan"), przez co pole odrebnie_powolany było zawsze false.
_TRANSLITERACJA = {0x142: "l", 0x141: "L"}


def _bez_diakrytykow(s: str) -> str:
    # Najpierw jawna transliteracja znaków bez dekompozycji NFKD (m.in. „ł"/„Ł"),
    # następnie standardowe usunięcie diakrytyków: NFKD + odsianie znaków łączących.
    s = s.translate(_TRANSLITERACJA)
    nfkd = _ud.normalize("NFKD", s)
    return "".join(c for c in nfkd if not _ud.combining(c))


def _slug(tekst: str) -> str:
    s = _bez_diakrytykow(tekst).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "czynnosc"


def _wykonawca(surowy: str) -> "tuple[str, bool]":
    """Zwraca (kod_wykonawcy, odrebnie_powolany)."""
    n = _bez_diakrytykow(surowy).lower()
    odrebnie = "odrebnie powolan" in n
    if "trzej" in n or "trzech" in n:
        return "trzej_referenci_sprawozdawcy", odrebnie
    if "starszy referent" in n:
        return "starszy_referent", odrebnie
    if "referent sprawozdawca" in n:
        return "referent_sprawozdawca", odrebnie
    return _slug(surowy).replace("-", "_"), odrebnie


def _wiersze_tabeli(sekcja: str) -> "list[list[str]]":
    """Wyodrębnia wiersze danych z tabeli czynności w sekcji (kolumny
    Czynność|Wykonawca|Materiał wejściowy|Kontrole po czynności|Punkty decyzyjne)."""
    wiersze: list[list[str]] = []
    naglowek_znaleziony = False
    for linia in sekcja.splitlines():
        surowa = linia.strip()
        if not surowa.startswith("|"):
            if naglowek_znaleziony and wiersze:
                # tabela się skończyła (pusta linia po wierszach) — nie przerywamy,
                # bo w sekcji jest jedna tabela czynności; kontynuacja bezpieczna
                continue
            continue
        komorki = [c.strip() for c in surowa.strip("|").split("|")]
        if len(komorki) < 5:
            continue
        nag = _bez_diakrytykow(" ".join(komorki)).lower()
        if not naglowek_znaleziony:
            if "czynnosc" in nag and "wykonawca" in nag:
                naglowek_znaleziony = True
            continue
        # pomiń wiersz separatora (---)
        if set("".join(komorki)) <= set("-: "):
            continue
        wiersze.append(komorki[:5])
    return wiersze


def _kolumna_kontroli(kontrole_txt: str) -> "tuple[list[str], list[str], str]":
    """Rozdziela kolumnę „Kontrole po czynności" na (kody, nierozpoznane, uwaga).

    Kolumna bywa placeholderem, nie listą kontroli: wiodący myślnik „—" oznacza
    brak kontroli po czynności (ewentualna adnotacja w nawiasie), a „według zasad
    Postępowania Głównego" to odesłanie, nie kontrola. Takie postaci trafiają do
    `uwaga`, nie do listy nierozpoznanych."""
    txt = kontrole_txt.strip()
    if not txt or txt == "—":
        return [], [], ""
    if txt.startswith("—"):
        return [], [], txt.lstrip("—").strip()
    if "według zasad" in txt.lower():
        return [], [], txt
    kody, nierozpoznane = _kontrole.rozpoznaj_kontrole(txt)
    return kody, nierozpoznane, ""


def _deklaracja(postepowanie: str, slug_post: str, komorki: list[str]) -> dict:
    czynnosc, wykonawca_surowy, material, kontrole_txt, decyzje = komorki
    kody, nierozpoznane, uwaga_kontroli = _kolumna_kontroli(kontrole_txt)
    wykonawca, odrebnie = _wykonawca(wykonawca_surowy)
    wymaga_lex = (
        bool(_WYRAZ_LEX.search(material))
        or bool(_WYRAZ_LEX.search(decyzje))
        or any(k in _kontrole.KONTROLE_WYMAGAJACE_LEX for k in kody)
    )
    narzedzia = list(kody)
    if wymaga_lex:
        for t in _NARZEDZIA_LEX:
            if t not in narzedzia:
                narzedzia.append(t)
    return {
        "postepowanie": postepowanie,
        "identyfikator": f"{slug_post}/{_slug(czynnosc)}",
        "czynnosc": czynnosc,
        "wykonawca": wykonawca,
        "odrebnie_powolany": odrebnie,
        "material_wejsciowy": material,
        "kontrole": kody,
        "kontrole_nierozpoznane": nierozpoznane,
        "kontrole_uwaga": uwaga_kontroli,
        "wymaga_lex": wymaga_lex,
        "narzedzia": narzedzia,
        "punkty_decyzyjne": decyzje,
    }


def _sekcje(tekst: str) -> "list[tuple[str, str, str]]":
    """Zwraca [(kod_postepowania, slug, tekst_sekcji)] wycięte między nagłówkami."""
    wynik = []
    for naglowek, kod, slug in POSTEPOWANIA:
        i = tekst.find(naglowek)
        if i < 0:
            continue
        # koniec sekcji = następny nagłówek poziomu 2
        j = tekst.find("\n## ", i + len(naglowek))
        wynik.append((kod, slug, tekst[i: j if j > 0 else len(tekst)]))
    return wynik


def generuj(sciezka_kanonu: "Path | None" = None) -> dict:
    """Buduje pełną strukturę deklaracji delegacji ze wszystkich postępowań."""
    kanon = Path(sciezka_kanonu) if sciezka_kanonu else KANON
    if not kanon.exists():
        raise FileNotFoundError(f"nie znaleziono kanonu: {kanon}")
    tekst = kanon.read_text(encoding="utf-8")
    postepowania: dict[str, dict] = {}
    for kod, slug, sekcja in _sekcje(tekst):
        czynnosci = [_deklaracja(kod, slug, w) for w in _wiersze_tabeli(sekcja)]
        postepowania[slug] = {"nazwa": kod, "liczba_czynnosci": len(czynnosci),
                              "czynnosci": czynnosci}
    # Czynności redakcyjne (rozdz. 10) — wspólny odcinek biegu, odwzorowany
    # strukturalnie (rozdział jest prozą, nie tabelą).
    redakcja = [_deklaracja("REDAKCJA", "redakcja", list(w)) for w in REDAKCJA_CZYNNOSCI]
    postepowania["redakcja"] = {"nazwa": "REDAKCJA (wspólny odcinek biegu)",
                                "liczba_czynnosci": len(redakcja),
                                "czynnosci": redakcja}
    return {
        "wersja_kanonu": WERSJA_KANONU,
        "wygenerowano_z": str(kanon.relative_to(_KATALOG_GLOWNY)).replace("\\", "/"),
        "kontrole_kanon": [
            {"kod": kod, "nazwa": _kontrole.nazwa_kanoniczna(kod),
             "kategoria": _kontrole.kategoria(kod)}
            for kod in _kontrole.kody()
        ],
        "postepowania": postepowania,
    }


def zapisz(struktura: "dict | None" = None, katalog: "Path | None" = None) -> list[Path]:
    """Zapisuje deklaracje do JSON: zbiorczy `delegacje.json` + jeden plik na
    postępowanie. Zwraca listę zapisanych ścieżek."""
    struktura = struktura or generuj()
    katalog = Path(katalog) if katalog else KATALOG_WYJSCIA
    katalog.mkdir(parents=True, exist_ok=True)
    zapisane = []
    zbior = katalog / "delegacje.json"
    zbior.write_text(json.dumps(struktura, ensure_ascii=False, indent=2), encoding="utf-8")
    zapisane.append(zbior)
    for slug, dane in struktura["postepowania"].items():
        p = katalog / f"{slug}.json"
        p.write_text(json.dumps(dane, ensure_ascii=False, indent=2), encoding="utf-8")
        zapisane.append(p)
    return zapisane


def _nierozpoznane(struktura: dict) -> list[str]:
    braki = []
    for slug, dane in struktura["postepowania"].items():
        for cz in dane["czynnosci"]:
            for n in cz["kontrole_nierozpoznane"]:
                braki.append(f"{cz['identyfikator']}: {n}")
    return braki


def _main(argv: list[str]) -> int:
    for strumien in (sys.stdout, sys.stderr):
        try:
            strumien.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass
    struktura = generuj()
    if "--sprawdz" in argv:
        braki = _nierozpoznane(struktura)
        liczba = sum(d["liczba_czynnosci"] for d in struktura["postepowania"].values())
        print(f"Deklaracje delegacji: {liczba} czynności w "
              f"{len(struktura['postepowania'])} postępowaniach.")
        if braki:
            print(f"KONTROLE NIEROZPOZNANE ({len(braki)}):")
            for b in braki:
                print(f"  - {b}")
            return 1
        print("Wszystkie kontrole rozpoznane wg kanonu 5.2.")
        return 0
    if "--zapisz" in argv:
        for p in zapisz(struktura):
            print(f"zapisano: {p.relative_to(_KATALOG_GLOWNY)}")
        return 0
    print(json.dumps(struktura, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
