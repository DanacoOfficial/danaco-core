# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Kontrole obligatoryjne — mechaniczne walidatory 11 kontroli kanonu (rozdz. 5.2).
================================================================================

Każda kontrola czyta Mapę Sprawy / sekcje sprawy (`idx`) i wydaje samoopisujący
wiersz: przedmiot, kategoria, wynik (POZYTYWNY / NEGATYWNY / ODSTĄPIONY) oraz
skutek wyniku negatywnego. Sprawdzalność mechaniczna wszędzie, gdzie to możliwe:
numer identyfikacyjny pozycji DANACO LEX, wierność słowo-w-słowo, rachunek dat,
pokrycie twierdzeń dowodem i kartą akt, pokrycie elementów konspektu.

Model uczciwości: brak danych → wynik odstąpiony z adnotacją przyczyny, nigdy
fałszywy pozytywny. Zakaz odnotowania wyniku pozytywnego wbrew stanowi
rzeczywistemu.

Kontrole (kanon 5.2):
  1. Dopuszczalność postępowania   (krytyczna)
  2. Terminy i koszty              (krytyczna)
  3. Pokrycie dowodowe             (krytyczna)
  4. Kompletność i prekluzja       (krytyczna)
  5. Pochodzenie źródeł prawa      (blokująca)
  6. Zgodność z konspektem         (wysoka; warunkowe odstąpienie)
  7. Poprawność zarzutów           (warunkowa → krytyczna dla środków zaskarżenia)
  8. Poprawność językowa           (średnia; blokująca gdy uniemożliwia odczyt)
  9. Spójność ustaleń              (wysoka)
 10. Wierność przywołań            (wysoka)
 11. Ocena zbiorcza                (bez kategorii — rozstrzygnięcie o całości)
"""
from __future__ import annotations

import re
from datetime import date, datetime

from . import progi
from .wyniki import (
    BEZ_KATEGORII, BLOKUJACA, KRYTYCZNA, NEGATYWNY, NIEROZPOZNANY, ODSTAPIONY,
    POZYTYWNY, PROFILE_SRODKA_ZASKARZENIA, SREDNIA, WARUNKOWA, WYSOKA,
    normalizuj_rodzaj_postepowania, wiersz,
)

# ── Wzorce i słowniki pomocnicze ────────────────────────────────────────────
_RE_PRZEPIS = re.compile(r"art\.?\s*\d+", re.IGNORECASE)
_RE_NUMER_LEX = re.compile(r"\b(?:LEX|DL)[-\s]?\d{2,}\b", re.IGNORECASE)
_RE_KARTA_AKT = re.compile(r"\b(?:k\.?|karta)\s*\d+", re.IGNORECASE)

# Zwroty niepewnościowe — miękkie wady jednoznaczności wypowiedzi.
ZWROTY_NIEPEWNE = [
    "wydaje się", "być może", "prawdopodobnie", "możliwe", "chyba", "raczej",
    "przypuszczalnie", "zapewne", "pozornie", "jak gdyby", "jak się zdaje",
]
# Żargon techniczny niedopuszczalny w treści (tabela nazw, zasada dwóch stref).
ZARGON_TECHNICZNY = [
    "orchestrator", "gate", "bramka", "vault", "sentinel", "takeover",
    "brief", "pass/fail", "checkpoint", "petla", "armata",
]

# Pojęcia nieostre wymagające progu uznania w podstawy subsumpcji.
_POJECIA_NIEOSTRE = (
    "rażąc", "istotn", "uzasadnion", "wystarczając", "nadmiern", "należyt",
    "dobre obyczaj", "interes publiczn", "celow", "umyśln", "niedbałość",
    "staranność",
)
_RE_DOKUMENT_ID = re.compile(r"\bD-\d{2,3}\b")


# ── Odczyt sekcji sprawy (tolerancyjny na kształt i aliasy) ──────────────────
def _sekcja(idx: dict, *nazwy: str):
    """Zwraca dane pierwszej niepustej sekcji spośród podanych nazw. Obsługuje
    trzy kształty: `idx['sekcje'][nazwa]['dane']`, `idx['sekcje'][nazwa]` podane
    wprost (np. gołą listą) oraz płaskie `idx[nazwa]`. None gdy żadna z sekcji
    nie istnieje (odróżnia brak warstwy od pustej)."""
    sekcje = idx.get("sekcje") if isinstance(idx, dict) else None
    for nazwa in nazwy:
        if isinstance(sekcje, dict) and nazwa in sekcje:
            wartosc = sekcje.get(nazwa)
            if isinstance(wartosc, dict):
                dane = wartosc.get("dane")
                if dane is not None:
                    return dane
            elif wartosc is not None:
                # Sekcja podana wprost (np. gołą listą) zamiast w opakowaniu
                # {'dane': ...} — kontrola przyjmuje ją bez wyjątku.
                return wartosc
        if isinstance(idx, dict) and idx.get(nazwa) is not None:
            return idx.get(nazwa)
    return None


def _metryka(idx: dict) -> dict:
    m = idx.get("metryka") if isinstance(idx, dict) else None
    return m if isinstance(m, dict) else {}


def _dzis(idx: dict) -> date:
    """Data odniesienia rachunku: `metryka.data_biezaca` jeśli podana, inaczej
    dzień dzisiejszy systemu."""
    surowa = _metryka(idx).get("data_biezaca")
    d = _parsuj_date(surowa)
    return d or date.today()


def _parsuj_date(wartosc):
    """Parsuje datę ISO (YYYY-MM-DD) albo obiekt date/datetime. None gdy się nie da."""
    if wartosc is None or wartosc == "":
        return None
    if isinstance(wartosc, datetime):
        return wartosc.date()
    if isinstance(wartosc, date):
        return wartosc
    try:
        return datetime.strptime(str(wartosc)[:10], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


# ═══════════════════════════════════════════════════════════════════════════
# 1. Dopuszczalność postępowania — krytyczna
# ═══════════════════════════════════════════════════════════════════════════
_SKUTEK_DOPUSZCZALNOSC = ("wstrzymanie czynności do usunięcia przeszkody albo "
                          "przedłożenie Prowadzącemu sprawę")


def dopuszczalnosc_postepowania(idx: dict) -> dict:
    """Dopuszczalność drogi i trybu postępowania oraz brak przeszkód procesowych:
    właściwość miejscowa i rzeczowa, wartość przedmiotu sporu/zaskarżenia, brak
    powagi rzeczy osądzonej i zawisłości sporu. Rodzaj postępowania rozpoznawany
    mechanicznie."""
    nazwa = "Dopuszczalność postępowania"
    sek = _sekcja(idx, "dopuszczalnosc", "forum")
    m = _metryka(idx)
    if not sek and not m.get("rodzaj_postepowania"):
        return wiersz(nazwa, "dopuszczalność drogi i trybu postępowania", KRYTYCZNA,
                      ODSTAPIONY, skutek=_SKUTEK_DOPUSZCZALNOSC,
                      adnotacja="brak ewidencji dopuszczalności i rodzaju postępowania w metryce")
    sek = sek if isinstance(sek, dict) else {}
    uwagi, braki = [], []

    surowy_rodzaj = str(sek.get("rodzaj_postepowania") or m.get("rodzaj_postepowania") or "").strip()
    if surowy_rodzaj:
        rodzaj = normalizuj_rodzaj_postepowania(surowy_rodzaj)
        if rodzaj is NIEROZPOZNANY:
            uwagi.append(f"nierozpoznany rodzaj postępowania: {surowy_rodzaj}")
    else:
        braki.append("rodzaj postępowania")

    if not (sek.get("wlasciwosc_miejscowa")):
        braki.append("właściwość miejscowa")
    if not (sek.get("wlasciwosc_rzeczowa")):
        braki.append("właściwość rzeczowa")
    if sek.get("wartosc_przedmiotu") in (None, "", 0):
        braki.append("wartość przedmiotu sporu/zaskarżenia")

    # Przeszkody procesowe stwierdzone (powaga rzeczy osądzonej / zawisłość sporu).
    przeszkody = sek.get("przeszkody") or {}
    if przeszkody.get("powaga_rzeczy_osadzonej"):
        uwagi.append("przeszkoda: powaga rzeczy osądzonej")
    if przeszkody.get("zawislosc_sporu"):
        uwagi.append("przeszkoda: zawisłość sporu")

    if uwagi:
        return wiersz(nazwa, "przeszkody procesowe i tryb", KRYTYCZNA, NEGATYWNY,
                      skutek=_SKUTEK_DOPUSZCZALNOSC, uwagi=uwagi,
                      metryki={"braki_ewidencji": braki})
    if braki:
        # Brak elementów ewidencji dopuszczalności — kontroli nie da się domknąć.
        return wiersz(nazwa, "dopuszczalność drogi i trybu postępowania", KRYTYCZNA,
                      ODSTAPIONY, skutek=_SKUTEK_DOPUSZCZALNOSC,
                      adnotacja="niepełna ewidencja dopuszczalności: " + ", ".join(braki),
                      metryki={"braki_ewidencji": braki})
    return wiersz(nazwa, "dopuszczalność drogi i trybu postępowania", KRYTYCZNA,
                  POZYTYWNY, skutek=_SKUTEK_DOPUSZCZALNOSC,
                  metryki={"rodzaj_postepowania": normalizuj_rodzaj_postepowania(surowy_rodzaj)})


# ═══════════════════════════════════════════════════════════════════════════
# 2. Terminy i koszty — krytyczna
# ═══════════════════════════════════════════════════════════════════════════
_SKUTEK_TERMINY = ("wstrzymanie wydania dokumentów do wyjaśnienia; w razie "
                   "uchybienia nieusuwalnego — przedłożenie Prowadzącemu sprawę")
# Elementy jawnego rachunku terminu wymagane przez kanon.
_POLA_RACHUNKU_TERMINU = (
    ("data_zdarzenia", "data zdarzenia otwierającego bieg"),
    ("sposob_doreczenia", "sposób doręczenia"),
    ("podstawa", "podstawa terminu"),
    ("sposob_liczenia", "sposób liczenia"),
    ("regula_konca", "reguła końca terminu (dzień wolny/sobota)"),
    ("data_uplywu", "data upływu"),
)


def terminy_i_koszty(idx: dict) -> dict:
    """Terminy (procesowe i materialne) oraz koszty. Dla każdego terminu jawny
    rachunek: zdarzenie otwierające bieg, sposób doręczenia, podstawa, sposób
    liczenia, reguła końca, data upływu. Przekroczenie liczone mechanicznie."""
    nazwa = "Terminy i koszty"
    terminy = _sekcja(idx, "terminy")
    if terminy is None:
        return wiersz(nazwa, "terminy i koszty", KRYTYCZNA, ODSTAPIONY,
                      skutek=_SKUTEK_TERMINY,
                      adnotacja="brak ewidencji terminów w sprawie")
    if isinstance(terminy, dict):
        terminy = terminy.get("lista") or terminy.get("terminy") or []
    if not isinstance(terminy, list) or not terminy:
        return wiersz(nazwa, "terminy i koszty", KRYTYCZNA, ODSTAPIONY,
                      skutek=_SKUTEK_TERMINY,
                      adnotacja="ewidencja terminów pusta — brak terminu do rachunku")

    dzis = _dzis(idx)
    uwagi, niepelne, przekroczone = [], 0, 0
    for i, t in enumerate(terminy, 1):
        t = t if isinstance(t, dict) else {}
        etykieta = t.get("przedmiot") or f"termin #{i}"
        braki_pol = [op for pole, op in _POLA_RACHUNKU_TERMINU if not t.get(pole)]
        if braki_pol:
            niepelne += 1
            uwagi.append(f"{etykieta}: niepełny rachunek — brak: {', '.join(braki_pol)}")
        # Mechaniczny rachunek przekroczenia względem daty upływu.
        data_uplywu = _parsuj_date(t.get("data_uplywu"))
        odniesienie = _parsuj_date(t.get("data_wniesienia")) or dzis
        jawnie_przekroczony = bool(t.get("przekroczony"))
        if jawnie_przekroczony or (data_uplywu is not None and data_uplywu < odniesienie):
            przekroczone += 1
            uwagi.append(f"{etykieta}: termin przekroczony (upływ {t.get('data_uplywu')}, "
                         f"odniesienie {odniesienie.isoformat()})")

    metryki = {"terminow": len(terminy), "niepelny_rachunek": niepelne,
               "przekroczone": przekroczone}
    if przekroczone or niepelne:
        return wiersz(nazwa, "terminy i koszty", KRYTYCZNA, NEGATYWNY,
                      skutek=_SKUTEK_TERMINY, uwagi=uwagi, metryki=metryki)
    return wiersz(nazwa, "terminy i koszty", KRYTYCZNA, POZYTYWNY,
                  skutek=_SKUTEK_TERMINY, metryki=metryki)


# ═══════════════════════════════════════════════════════════════════════════
# 3. Pokrycie dowodowe — krytyczna
# ═══════════════════════════════════════════════════════════════════════════
_SKUTEK_POKRYCIE = ("wstrzymanie wydania; zwrot do czynności, z której twierdzenie "
                    "o niedostatecznym pokryciu dowodowym pochodzi, celem uzupełnienia")


def _graf(idx: dict) -> dict:
    g = _sekcja(idx, "mapa_sprawy", "graf")
    return g if isinstance(g, dict) else (idx.get("graf") or {})


def _integralnosc_grafu(graf: dict) -> list:
    """Lekka kontrola integralności: krawędzie-sieroty (węzeł spoza zbioru)."""
    wezly = {w.get("id") for w in graf.get("wezly", []) if isinstance(w, dict)}
    problemy = []
    for k in graf.get("krawedzie", []):
        if not isinstance(k, dict):
            continue
        for koniec in ("od", "do"):
            if k.get(koniec) not in wezly:
                problemy.append(f"krawędź-sierota: {koniec}={k.get(koniec)} spoza zbioru węzłów")
    return problemy


def pokrycie_dowodowe(idx: dict) -> dict:
    """Pokrycie dowodowe twierdzeń: każde twierdzenie faktyczne ze wskazaniem
    dowodu i karty akt. Liczone na spójnym grafie Mapy Sprawy."""
    nazwa = "Pokrycie dowodowe"
    graf = _graf(idx)
    if not graf.get("wezly"):
        return wiersz(nazwa, "pokrycie dowodowe twierdzeń", KRYTYCZNA, ODSTAPIONY,
                      skutek=_SKUTEK_POKRYCIE,
                      adnotacja="brak Mapy Sprawy (grafu twierdzeń) do oceny")

    problemy_integ = _integralnosc_grafu(graf)
    if problemy_integ:
        return wiersz(nazwa, "pokrycie dowodowe twierdzeń", KRYTYCZNA, NEGATYWNY,
                      skutek=_SKUTEK_POKRYCIE, uwagi=problemy_integ,
                      metryki={"problemy_integralnosci": len(problemy_integ)})

    wezly = {w["id"]: w for w in graf.get("wezly", []) if isinstance(w, dict) and w.get("id")}
    tezy = [w for w in wezly.values() if w.get("typ") in ("teza", "twierdzenie")]
    if not tezy:
        return wiersz(nazwa, "pokrycie dowodowe twierdzeń", KRYTYCZNA, ODSTAPIONY,
                      skutek=_SKUTEK_POKRYCIE,
                      adnotacja="brak twierdzeń faktycznych w Mapie Sprawy")
    kraw = graf.get("krawedzie", [])

    bez_dowodu, bez_karty = [], []
    for t in tezy:
        dowody = [wezly.get(k.get("od")) for k in kraw
                  if isinstance(k, dict) and k.get("do") == t["id"]
                  and wezly.get(k.get("od"), {}).get("typ") in ("dowod", "fakt")]
        if not dowody:
            bez_dowodu.append(t["id"])
            continue
        # Każdy dowód/twierdzenie wymaga wskazania karty akt (mechaniczne).
        ma_karte = any(
            d and (d.get("karta_akt") or _RE_KARTA_AKT.search(str(d.get("opis") or d.get("tresc") or "")))
            for d in dowody
        )
        if not ma_karte:
            bez_karty.append(t["id"])

    uwagi = ([f"twierdzenie bez dowodu: {t}" for t in bez_dowodu]
             + [f"twierdzenie z dowodem bez wskazania karty akt: {t}" for t in bez_karty])
    metryki = {"twierdzen": len(tezy), "bez_dowodu": len(bez_dowodu),
               "bez_karty_akt": len(bez_karty)}
    if bez_dowodu or bez_karty:
        return wiersz(nazwa, "pokrycie dowodowe twierdzeń", KRYTYCZNA, NEGATYWNY,
                      skutek=_SKUTEK_POKRYCIE, uwagi=uwagi, metryki=metryki)
    return wiersz(nazwa, "pokrycie dowodowe twierdzeń", KRYTYCZNA, POZYTYWNY,
                  skutek=_SKUTEK_POKRYCIE, metryki=metryki)


# ═══════════════════════════════════════════════════════════════════════════
# 4. Kompletność i prekluzja — krytyczna
# ═══════════════════════════════════════════════════════════════════════════
_SKUTEK_KOMPLETNOSC = ("wstrzymanie wydania do uzupełnienia pisma albo do "
                       "wykazania podstawy odroczenia")


def _elementy_podstawy(sub: dict) -> int:
    """Liczba wypełnionych elementów pełnej podstawy subsumpcji (0–5):
    norma + próg uznania (warunkowy) + fakt + dowód + skutek. Gdy norma nie ma
    pojęcia nieostrego, próg uznania jest spełniony z definicji."""
    if not isinstance(sub, dict):
        return 0
    norma = str(sub.get("norma_prawna") or "").strip()
    fakty = str(sub.get("fakty") or "").strip()
    zrodla = sub.get("zrodla_dokumenty") or []
    skutek = str(sub.get("skutek") or sub.get("zadanie_procesowe")
                 or sub.get("wynik") or "").strip()
    prog_wymagany = any(p in norma.lower() for p in _POJECIA_NIEOSTRE)
    prog_ok = bool(norma) and ((not prog_wymagany)
                               or bool(sub.get("prog_uznania") or sub.get("kryterium_orzecznicze")))
    el = 0
    el += 1 if norma else 0
    el += 1 if prog_ok else 0
    el += 1 if fakty else 0
    el += 1 if (zrodla or _RE_DOKUMENT_ID.search(fakty)) else 0
    el += 1 if skutek else 0
    return el


def kompletnosc_i_prekluzja(idx: dict) -> dict:
    """Zgłoszenie wszystkich twierdzeń i dowodów przewidzianych w sprawie albo —
    dla każdego świadomie odroczonego — wskazanie podstawy dopuszczalności jego
    późniejszego zgłoszenia. Domknięcie podstawy subsumpcji tam, gdzie obecna."""
    nazwa = "Kompletność i prekluzja"
    prekluzja = _sekcja(idx, "prekluzja", "kompletnosc")
    subsumpcje = _sekcja(idx, "subsumpcje", "subsumpcja_podstawy")
    if prekluzja is None and subsumpcje is None:
        return wiersz(nazwa, "kompletność zgłoszenia i podstawy odroczenia", KRYTYCZNA,
                      ODSTAPIONY, skutek=_SKUTEK_KOMPLETNOSC,
                      adnotacja="brak ewidencji kompletności/prekluzji i warstwy subsumpcji")

    uwagi = []
    # Materiał świadomie odroczony — każdy wymaga podstawy dopuszczalności.
    prekluzja = prekluzja if isinstance(prekluzja, dict) else {}
    odroczone = prekluzja.get("odroczone") or prekluzja.get("twierdzenia_odroczone") or []
    bez_podstawy = [o.get("tresc") or f"pozycja #{i}"
                    for i, o in enumerate(odroczone, 1)
                    if isinstance(o, dict) and not o.get("podstawa_dopuszczalnosci")]
    for o in bez_podstawy:
        uwagi.append(f"materiał odroczony bez podstawy dopuszczalności: {o}")

    # Podstawa subsumpcji — najsłabsza teza jest podłogą (gdy warstwa obecna).
    if isinstance(subsumpcje, dict):
        subsumpcje = subsumpcje.get("lista") if isinstance(subsumpcje.get("lista"), list) else []
    if isinstance(subsumpcje, list) and subsumpcje:
        for i, sub in enumerate(subsumpcje, 1):
            el = _elementy_podstawy(sub)
            if el < progi.KOMPLETNOSC_MIN_ELEMENTOW_PODSTAWY:
                przedmiot = (sub.get("przedmiot") if isinstance(sub, dict) else None) or f"#{i}"
                uwagi.append(f"podstawa subsumpcji #{i} ({przedmiot}): "
                             f"{el}/{progi.KOMPLETNOSC_MIN_ELEMENTOW_PODSTAWY} elementów "
                             f"(norma + próg uznania + fakt + dowód + skutek)")

    metryki = {"odroczone": len(odroczone), "odroczone_bez_podstawy": len(bez_podstawy)}
    if uwagi:
        return wiersz(nazwa, "kompletność zgłoszenia i podstawy odroczenia", KRYTYCZNA,
                      NEGATYWNY, skutek=_SKUTEK_KOMPLETNOSC, uwagi=uwagi, metryki=metryki)
    return wiersz(nazwa, "kompletność zgłoszenia i podstawy odroczenia", KRYTYCZNA,
                  POZYTYWNY, skutek=_SKUTEK_KOMPLETNOSC, metryki=metryki)


# ═══════════════════════════════════════════════════════════════════════════
# 5. Pochodzenie źródeł prawa — blokująca
# ═══════════════════════════════════════════════════════════════════════════
_SKUTEK_POCHODZENIE = ("odmowa sporządzenia egzemplarza PDF; ponowienie nie "
                       "przysługuje — przywołanie bez źródła podlega usunięciu albo zastąpieniu")


def _slad_lex(idx: dict) -> list:
    slad = _sekcja(idx, "slad_lex", "lex_trace")
    return slad if isinstance(slad, list) else (idx.get("lex_trace") or [])


def _przywolania(idx: dict) -> list:
    p = _sekcja(idx, "przywolania", "cytaty")
    return p if isinstance(p, list) else []


def pochodzenie_zrodel_prawa(idx: dict) -> dict:
    """Każde przywołanie przepisu, orzeczenia albo piśmiennictwa opatrzone numerem
    identyfikacyjnym zgodnej treściowo pozycji DANACO LEX. Przywołanie bez numeru,
    z numerem innej pozycji albo wyłącznie z wiedzy własnej — pozbawione pochodzenia."""
    nazwa = "Pochodzenie źródeł prawa"
    przywolania = _przywolania(idx)
    if not przywolania:
        return wiersz(nazwa, "pochodzenie przywołań w bazie DANACO LEX", BLOKUJACA,
                      ODSTAPIONY, skutek=_SKUTEK_POCHODZENIE,
                      adnotacja="brak przywołań źródeł prawa do sprawdzenia")
    slad = _slad_lex(idx)
    if not slad:
        return wiersz(nazwa, "pochodzenie przywołań w bazie DANACO LEX", BLOKUJACA,
                      NEGATYWNY, skutek=_SKUTEK_POCHODZENIE,
                      uwagi=["są przywołania, brak śladu wywołań bazy DANACO LEX — "
                             "przywołanie bez potwierdzenia w bazie (wiedza własna)"],
                      metryki={"przywolan": len(przywolania), "slad": 0})

    # Zbiór potwierdzeń: numery LEX i sygnatury zarejestrowane w śladzie bazy.
    potwierdzone = set()
    for wpis in slad:
        if not isinstance(wpis, dict):
            continue
        for z in (wpis.get("zrodla") or []):
            potwierdzone.add(str(z))
        for pole in ("numer_lex", "argument", "sygnatura"):
            if wpis.get(pole):
                potwierdzone.add(str(wpis.get(pole)))

    bez_pochodzenia = []
    for c in przywolania:
        if not isinstance(c, dict):
            continue
        numer = str(c.get("numer_lex") or c.get("sygnatura") or "").strip()
        if not numer:
            bez_pochodzenia.append(c.get("tresc_przywolania") or "przywołanie bez numeru LEX")
            continue
        trafienie = numer in potwierdzone or any(numer in z for z in potwierdzone)
        if not trafienie:
            bez_pochodzenia.append(numer)

    if bez_pochodzenia:
        return wiersz(nazwa, "pochodzenie przywołań w bazie DANACO LEX", BLOKUJACA,
                      NEGATYWNY, skutek=_SKUTEK_POCHODZENIE,
                      uwagi=[f"przywołanie pozbawione pochodzenia: {s}" for s in bez_pochodzenia],
                      metryki={"przywolan": len(przywolania),
                               "bez_pochodzenia": len(bez_pochodzenia)})
    return wiersz(nazwa, "pochodzenie przywołań w bazie DANACO LEX", BLOKUJACA,
                  POZYTYWNY, skutek=_SKUTEK_POCHODZENIE,
                  metryki={"przywolan": len(przywolania), "slad": len(slad)})


# ═══════════════════════════════════════════════════════════════════════════
# 6. Zgodność z konspektem — wysoka (warunkowe odstąpienie)
# ═══════════════════════════════════════════════════════════════════════════
_SKUTEK_KONSPEKT = "ponowienie redakcji"


def zgodnosc_z_konspektem(idx: dict) -> dict:
    """Wymogi formalne pisma oraz zgodność z zatwierdzonym konspektem. W razie
    zarządzonego przez Prowadzącego sprawę odstąpienia od konspektu — kontrola
    podlega odstąpieniu z adnotacją."""
    nazwa = "Zgodność z konspektem"
    konspekt = _sekcja(idx, "konspekt") or {}
    pismo = _sekcja(idx, "pismo") or {}
    konspekt = konspekt if isinstance(konspekt, dict) else {}
    pismo = pismo if isinstance(pismo, dict) else {}

    if konspekt.get("odstapienie") or konspekt.get("odstapienie_zarzadzone"):
        return wiersz(nazwa, "zgodność pisma z zatwierdzonym konspektem", WYSOKA,
                      ODSTAPIONY, skutek=_SKUTEK_KONSPEKT,
                      adnotacja="Prowadzący sprawę zarządził odstąpienie od konspektu")
    elementy = konspekt.get("elementy") or []
    if not elementy:
        return wiersz(nazwa, "zgodność pisma z zatwierdzonym konspektem", WYSOKA,
                      ODSTAPIONY, skutek=_SKUTEK_KONSPEKT,
                      adnotacja="brak zatwierdzonego konspektu do walidacji")
    realizuje = set(pismo.get("realizuje") or [])
    brak = [e for e in elementy if e not in realizuje]
    if brak:
        return wiersz(nazwa, "zgodność pisma z zatwierdzonym konspektem", WYSOKA,
                      NEGATYWNY, skutek=_SKUTEK_KONSPEKT,
                      uwagi=[f"pismo nie realizuje elementu konspektu: {e}" for e in brak],
                      metryki={"elementow": len(elementy), "brak": len(brak)})
    return wiersz(nazwa, "zgodność pisma z zatwierdzonym konspektem", WYSOKA,
                  POZYTYWNY, skutek=_SKUTEK_KONSPEKT, metryki={"elementow": len(elementy)})


# ═══════════════════════════════════════════════════════════════════════════
# 7. Poprawność zarzutów — warunkowa (krytyczna dla środków zaskarżenia)
# ═══════════════════════════════════════════════════════════════════════════
_SKUTEK_ZARZUTY = "ponowienie analizy zarzutów albo redakcji"


def _jest_srodkiem_zaskarzenia(idx: dict) -> bool:
    profil = str(_metryka(idx).get("profil") or "").strip().lower()
    return profil in PROFILE_SRODKA_ZASKARZENIA


def poprawnosc_zarzutow(idx: dict) -> dict:
    """Zarzuty w środkach zaskarżenia — poprawność sformułowania, podstawy i
    wnioski. Kontrolę wykonuje się, gdy pismo jest środkiem zaskarżenia; w
    pozostałych przypadkach podlega odstąpieniu z adnotacją."""
    nazwa = "Poprawność zarzutów"
    if not _jest_srodkiem_zaskarzenia(idx):
        return wiersz(nazwa, "poprawność sformułowania zarzutów, podstaw i wniosków",
                      WARUNKOWA, ODSTAPIONY, skutek=_SKUTEK_ZARZUTY,
                      adnotacja="pismo nie jest środkiem zaskarżenia — warunek kontroli nie zaszedł")
    zarzuty = _sekcja(idx, "zarzuty")
    if not zarzuty:
        return wiersz(nazwa, "poprawność sformułowania zarzutów, podstaw i wniosków",
                      WARUNKOWA, ODSTAPIONY, skutek=_SKUTEK_ZARZUTY,
                      adnotacja="środek zaskarżenia bez zarzutów w ewidencji")

    uwagi, teksty, krytyczny = [], [], False
    for i, z in enumerate(zarzuty, 1):
        z = z if isinstance(z, dict) else {}
        if not z.get("fragment_wyroku") and not z.get("podstawa"):
            uwagi.append(f"zarzut {i}: brak wskazania podstawy/fragmentu orzeczenia")
            krytyczny = True
        if not _RE_PRZEPIS.search(str(z.get("przepis", ""))):
            uwagi.append(f"zarzut {i}: błędny format przepisu (oczekiwane 'art. N')")
        uzasadnienie = str(z.get("wplyw") or z.get("uzasadnienie") or "")
        if len(uzasadnienie) < progi.ZARZUTY_MIN_ZNAKOW_UZASADNIENIA_WPLYWU:
            uwagi.append(f"zarzut {i}: uzasadnienie wpływu poniżej "
                         f"{progi.ZARZUTY_MIN_ZNAKOW_UZASADNIENIA_WPLYWU} znaków")
        if not z.get("wniosek"):
            uwagi.append(f"zarzut {i}: brak wniosku zaskarżenia")
        teksty.append(str(z.get("tresc") or z.get("przepis") or "").strip().lower())
    duplikaty = len(teksty) - len(set(t for t in teksty if t))
    if duplikaty:
        uwagi.append(f"duplikaty zarzutów: {duplikaty}")

    metryki = {"zarzutow": len(zarzuty), "duplikaty": duplikaty}
    # Warunkowa → kategoria krytyczna w skutkach (kanon: warunkowa (krytyczna)).
    if uwagi:
        return wiersz(nazwa, "poprawność sformułowania zarzutów, podstaw i wniosków",
                      WARUNKOWA, NEGATYWNY, skutek=_SKUTEK_ZARZUTY, uwagi=uwagi,
                      metryki={**metryki, "kategoria_warunku": KRYTYCZNA, "krytyczny": krytyczny})
    return wiersz(nazwa, "poprawność sformułowania zarzutów, podstaw i wniosków",
                  WARUNKOWA, POZYTYWNY, skutek=_SKUTEK_ZARZUTY,
                  metryki={**metryki, "kategoria_warunku": KRYTYCZNA})


# ═══════════════════════════════════════════════════════════════════════════
# 8. Poprawność językowa — średnia; blokująca gdy uniemożliwia odczyt
# ═══════════════════════════════════════════════════════════════════════════
_SKUTEK_JEZYK = "ponowienie redakcji"


def poprawnosc_jezykowa(idx: dict) -> dict:
    """Poprawność językowa i jednoznaczność wypowiedzi. Kategoria średnia; wada
    uniemożliwiająca jednoznaczne odczytanie żądania, zarzutu, twierdzenia albo
    wniosku podnosi kategorię do blokującej."""
    nazwa = "Poprawność językowa"
    pismo = _sekcja(idx, "pismo") or {}
    pismo = pismo if isinstance(pismo, dict) else {}
    tekst = pismo.get("tekst") or pismo.get("proza") or ""
    if not tekst:
        proza = _sekcja(idx, "proza")
        tekst = proza if isinstance(proza, str) else ""
    if not tekst:
        return wiersz(nazwa, "poprawność językowa i jednoznaczność wypowiedzi", SREDNIA,
                      ODSTAPIONY, skutek=_SKUTEK_JEZYK,
                      adnotacja="brak tekstu pisma do oceny językowej")

    low = tekst.lower()
    # Miękkie wady: zwroty niepewnościowe (osłabiają jednoznaczność).
    niepewne = [(z, low.count(z)) for z in ZWROTY_NIEPEWNE if z in low]
    suma_niepewnych = sum(n for _, n in niepewne)
    # Żargon techniczny w treści — wada wg zasady dwóch stref (tabela nazw).
    zargon = [w for w in ZARGON_TECHNICZNY if re.search(rf"\b{re.escape(w)}\b", low)]
    # Wada blokująca: jawnie oznaczona niejednoznaczność żądania/zarzutu/wniosku.
    niejednoznacznosc = pismo.get("niejednoznacznosc_zadania") or pismo.get("niejednoznaczne")

    uwagi = [f"zwrot niepewnościowy '{z}' ×{n}" for z, n in niepewne][:progi.JEZYK_LIMIT_LISTOWANYCH_WAD]
    uwagi += [f"żargon techniczny w treści: '{w}'" for w in zargon]

    if niejednoznacznosc:
        uwagi.append("wada uniemożliwia jednoznaczne odczytanie żądania/zarzutu/wniosku")
        return wiersz(nazwa, "poprawność językowa i jednoznaczność wypowiedzi", BLOKUJACA,
                      NEGATYWNY, skutek=_SKUTEK_JEZYK, uwagi=uwagi,
                      metryki={"niepewne": suma_niepewnych, "zargon": len(zargon)})
    if suma_niepewnych > progi.JEZYK_PROG_WAD_OSTRZEZENIA or zargon:
        return wiersz(nazwa, "poprawność językowa i jednoznaczność wypowiedzi", SREDNIA,
                      NEGATYWNY, skutek=_SKUTEK_JEZYK, uwagi=uwagi,
                      metryki={"niepewne": suma_niepewnych, "zargon": len(zargon)})
    return wiersz(nazwa, "poprawność językowa i jednoznaczność wypowiedzi", SREDNIA,
                  POZYTYWNY, skutek=_SKUTEK_JEZYK,
                  metryki={"niepewne": suma_niepewnych, "zargon": 0})


# ═══════════════════════════════════════════════════════════════════════════
# 9. Spójność ustaleń — wysoka
# ═══════════════════════════════════════════════════════════════════════════
_SKUTEK_SPOJNOSC = "zwrot do czynności, z której sprzeczność wynika"


def spojnosc_ustalen(idx: dict) -> dict:
    """Zgodność ustaleń Mapy Sprawy z wpisem korelacji i sprzeczności: każda
    rozbieżność między dokumentami albo czynnościami (data, kwota, osoba,
    twierdzenie, dowód) ma wpis wskazujący obie wersje; kontrola bada, czy żadna
    rozbieżność nie pozostaje nierozstrzygnięta ani pominięta."""
    nazwa = "Spójność ustaleń"
    korelacje = _sekcja(idx, "korelacje", "spojnosc")
    graf = _graf(idx)
    if korelacje is None and not graf.get("wezly"):
        return wiersz(nazwa, "spójność ustaleń i rozstrzygnięcie rozbieżności", WYSOKA,
                      ODSTAPIONY, skutek=_SKUTEK_SPOJNOSC,
                      adnotacja="brak wpisów korelacji/sprzeczności i Mapy Sprawy")

    korelacje = korelacje if isinstance(korelacje, dict) else {}
    rozbieznosci = korelacje.get("rozbieznosci") or korelacje.get("sprzecznosci") or []
    uwagi = []
    for i, r in enumerate(rozbieznosci, 1):
        r = r if isinstance(r, dict) else {}
        rozstrzygnieta = r.get("rozstrzygnieta") or r.get("zastosowanie_procesowe")
        if not rozstrzygnieta:
            opis = r.get("opis") or r.get("rodzaj") or f"rozbieżność #{i}"
            uwagi.append(f"rozbieżność nierozstrzygnięta/pominięta: {opis}")
        # Wpis musi wskazywać obie wersje wraz z kartami akt.
        if not (r.get("wersje") or (r.get("wersja_a") and r.get("wersja_b"))):
            uwagi.append(f"rozbieżność #{i}: wpis nie wskazuje obu wersji")

    # Sprzeczności strukturalne w grafie (jawnie oznaczone węzły sprzeczne).
    sprzeczne = [w.get("id") for w in graf.get("wezly", [])
                 if isinstance(w, dict) and w.get("sprzeczny")]
    for w in sprzeczne:
        uwagi.append(f"sprzeczność strukturalna w węźle: {w}")

    metryki = {"rozbieznosci": len(rozbieznosci), "nierozstrzygniete_uwagi": len(uwagi),
               "sprzeczne_wezly": len(sprzeczne)}
    if uwagi:
        return wiersz(nazwa, "spójność ustaleń i rozstrzygnięcie rozbieżności", WYSOKA,
                      NEGATYWNY, skutek=_SKUTEK_SPOJNOSC, uwagi=uwagi, metryki=metryki)
    return wiersz(nazwa, "spójność ustaleń i rozstrzygnięcie rozbieżności", WYSOKA,
                  POZYTYWNY, skutek=_SKUTEK_SPOJNOSC, metryki=metryki)


# ═══════════════════════════════════════════════════════════════════════════
# 10. Wierność przywołań — wysoka
# ═══════════════════════════════════════════════════════════════════════════
_SKUTEK_WIERNOSC = ("ponowienie czynności, po której kontrola wydała wynik negatywny "
                    "— w szczególności analizy prawnej, analizy zarzutów albo redakcji")


def _podobienstwo_slowo_w_slowo(a: str, b: str) -> float:
    """Miara pokrycia słów cytatu dosłownego przez źródło (0.0–1.0). Mechaniczna,
    bez zależności zewnętrznych: udział słów przywołania obecnych w źródle."""
    slowa_a = [w for w in re.findall(r"\w+", a.lower()) if w]
    slowa_b = set(re.findall(r"\w+", b.lower()))
    if not slowa_a:
        return 0.0
    trafienia = sum(1 for w in slowa_a if w in slowa_b)
    return trafienia / len(slowa_a)


def wiernosc_przywolan(idx: dict, wiernosc_fn=None) -> dict:
    """Zgodność treści każdego przywołania z pozycją DANACO LEX wskazaną jego
    numerem: przywołanie dosłowne sprawdzone słowo w słowo, streszczone — co do
    zgodności sensu. Przywołanie zniekształcone albo bez poparcia — niedopuszczone.

    `wiernosc_fn(teza, numer)` — opcjonalna warstwa semantyczna LEX; gdy None i
    brak treści źródłowej w sprawie, kontrola odstąpiona (uczciwość pomiaru)."""
    nazwa = "Wierność przywołań"
    przywolania = [c for c in _przywolania(idx)
                   if isinstance(c, dict) and (c.get("numer_lex") or c.get("sygnatura"))
                   and (c.get("teza_pisma") or c.get("tresc_przywolania"))]
    if not przywolania:
        return wiersz(nazwa, "wierność przywołań względem pozycji DANACO LEX", WYSOKA,
                      ODSTAPIONY, skutek=_SKUTEK_WIERNOSC,
                      adnotacja="brak par (treść przywołania, numer LEX) do sprawdzenia")

    znieksztalcone, oceny, sprawdzone = [], [], 0
    for c in przywolania:
        numer = str(c.get("numer_lex") or c.get("sygnatura"))
        teza = str(c.get("teza_pisma") or c.get("tresc_przywolania") or "")
        rodzaj = str(c.get("rodzaj") or "").lower()  # 'doslowne' / 'streszczone'
        zrodlo = c.get("tresc_zrodlowa") or c.get("tresc_zrodla")

        if rodzaj.startswith("doslown") and zrodlo:
            # Mechaniczna weryfikacja słowo-w-słowo (nie wymaga warstwy semantycznej).
            pod = _podobienstwo_slowo_w_slowo(teza, str(zrodlo))
            sprawdzone += 1
            oceny.append({"numer": numer, "rodzaj": "dosłowne", "podobienstwo": round(pod, 3)})
            if pod < 1.0:
                znieksztalcone.append(f"{numer}: cytat dosłowny niezgodny słowo-w-słowo "
                                      f"(pokrycie {pod:.0%})")
            continue

        if wiernosc_fn is not None:
            r = wiernosc_fn(teza, numer) or {}
            oceny.append({"numer": numer, **r})
            status = r.get("status")
            pod = r.get("podobienstwo")
            if status == "NIE_ZNALEZIONO":
                znieksztalcone.append(f"{numer}: pozycja spoza bazy DANACO LEX "
                                      "(przywołanie niepotwierdzone)")
                sprawdzone += 1
            elif pod is not None:
                sprawdzone += 1
                if pod < progi.WIERNOSC_PROG_PODOBIENSTWA:
                    znieksztalcone.append(f"{numer}: przywołanie zniekształcone "
                                          f"(zgodność sensu {pod:.0%})")
            # BRAK_SEMANTYKI/BRAK_WEKTORA — warstwa niedostępna, pomijamy uczciwie.

    if sprawdzone == 0:
        return wiersz(nazwa, "wierność przywołań względem pozycji DANACO LEX", WYSOKA,
                      ODSTAPIONY, skutek=_SKUTEK_WIERNOSC,
                      adnotacja="brak dostępu do treści źródłowej i warstwy semantycznej LEX",
                      metryki={"przywolan": len(przywolania)})
    if znieksztalcone:
        return wiersz(nazwa, "wierność przywołań względem pozycji DANACO LEX", WYSOKA,
                      NEGATYWNY, skutek=_SKUTEK_WIERNOSC, uwagi=znieksztalcone,
                      metryki={"sprawdzone": sprawdzone, "znieksztalcone": len(znieksztalcone),
                               "oceny": oceny})
    return wiersz(nazwa, "wierność przywołań względem pozycji DANACO LEX", WYSOKA,
                  POZYTYWNY, skutek=_SKUTEK_WIERNOSC,
                  metryki={"sprawdzone": sprawdzone, "oceny": oceny})


# ═══════════════════════════════════════════════════════════════════════════
# 11. Ocena zbiorcza — bez kategorii (rozstrzygnięcie o całości)
# ═══════════════════════════════════════════════════════════════════════════
# Rozstrzygnięcia Oceny zbiorczej (kanon: skierowanie / zwrot / przedłożenie).
SKIEROWANIE = "skierowanie biegu do następnej czynności"
ZWROT = "zwrot do wskazanej czynności celem uzupełnienia"
PRZEDLOZENIE = "przedłożenie Prowadzącemu sprawę"


def ocena_zbiorcza(wyniki: list) -> dict:
    """Rozstrzygnięcie o całości sprawy na danym odcinku biegu — nie wydaje wyniku
    cząstkowego (pozytywnego/negatywnego/odstąpionego), lecz jedno z rozstrzygnięć:
    skierowanie biegu, zwrot do czynności celem uzupełnienia albo przedłożenie
    Prowadzącemu sprawę. Nie zastępuje kontroli jednostkowych.

    Uczciwość pomiaru: gdy żadna kontrola nie miała danych (wszystkie odstąpione),
    rozstrzygnięcie to zwrot do uzupełnienia — brak danych nie jest dowodem jakości.
    """
    nazwa = "Ocena zbiorcza"
    negatywne = [w for w in wyniki if w.get("wynik") == NEGATYWNY]
    odstapione = [w for w in wyniki if w.get("wynik") == ODSTAPIONY]
    ocenialne = [w for w in wyniki if w.get("wynik") in (POZYTYWNY, NEGATYWNY)]

    # Uchybienia w kategoriach obligatoryjnego przedłożenia (krytyczna/blokująca).
    przedlozenia = [w for w in negatywne
                    if w.get("kategoria") in (KRYTYCZNA, BLOKUJACA)
                    or w.get("metryki", {}).get("kategoria_warunku") == KRYTYCZNA]

    plan = [{"kontrola": w["kontrola"], "kategoria": w["kategoria"],
             "skutek": w.get("skutek_negatywnego"),
             "do_uzupelnienia": (w.get("uwagi") or [])[:3] or ["uzupełnij dane czynności"]}
            for w in negatywne]

    if not ocenialne:
        rozstrzygniecie = ZWROT
        uzasadnienie = ("żadna kontrola nie miała danych do oceny — wszystkie odstąpione; "
                        "zwrot do uzupełnienia (brak danych nie jest dowodem jakości)")
    elif przedlozenia:
        rozstrzygniecie = PRZEDLOZENIE
        uzasadnienie = ("otwarte uchybienia w kontrolach obligatoryjnego przedłożenia: "
                        + ", ".join(w["kontrola"] for w in przedlozenia))
    elif negatywne:
        rozstrzygniecie = ZWROT
        uzasadnienie = ("uchybienia usuwalne w toku ponowienia czynności: "
                        + ", ".join(w["kontrola"] for w in negatywne))
    else:
        rozstrzygniecie = SKIEROWANIE
        uzasadnienie = "wszystkie przeprowadzone kontrole z wynikiem pozytywnym"

    metryki = {
        "rozstrzygniecie": rozstrzygniecie,
        "kontrole_ocenialne": len(ocenialne),
        "pozytywne": sum(1 for w in ocenialne if w["wynik"] == POZYTYWNY),
        "negatywne": len(negatywne),
        "odstapione": [w["kontrola"] for w in odstapione],
        "przedlozenia_obligatoryjne": [w["kontrola"] for w in przedlozenia],
        "plan_uzupelnienia": plan,
    }
    return wiersz(nazwa, "rozstrzygnięcie o całości sprawy na odcinku biegu",
                  BEZ_KATEGORII, wynik=rozstrzygniecie,
                  skutek="nie dotyczy — Ocena zbiorcza wydaje rozstrzygnięcie, nie wynik cząstkowy",
                  uwagi=[uzasadnienie], metryki=metryki)
