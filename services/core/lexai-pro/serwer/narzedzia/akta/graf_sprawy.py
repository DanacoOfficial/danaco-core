# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Zapytania nad grafem sprawy
===========================

Graf żyje jako sekcja stanu sprawy (węzły + krawędzie). Tu są czyste funkcje
zapytań zamieniające pracę na tekście na operacje policzalne:

  - sprzecznosci()          — węzły konfliktowe (ta sama strona jednocześnie
                              wzmacnia i podważa tezę) oraz jawne wykluczenia,
  - najslabszy_skladnik()     — węzeł o najniższej pewności na drogach argumentacji,
  - najsilniejsza_linia()   — najmocniejszy łańcuch fakt→dowód→norma→orzeczenie→skutek,
  - normy_przecinajace()    — normy/orzeczenia podważające drogę strony przeciwnej.

Pewność węzła: 'wysoka'=1.0 'srednia'=0.6 'niska'=0.3 (brak=0.5).

Siła łańcucha (wybór wiodącej linii) NIE jest średnią pewnością węzłów (średnia
premiowała wariant ostrożny i karała ryzykowny — wybór zbiegał do przeciętności),
lecz połączeniem najsłabszego składnika (podłoga odporności) z wartością oczekiwaną
(pułap × prawdopodobieństwo). Dzięki temu ryzykowna, ale wysoko punktująca linia
może przejść wybór. Szczegóły: `_profil_oceny`.

Uwaga do scalenia: wybór wiodącej linii może być wzbogacony o warianty
strategiczne z domeny strategii procesowej — to należy do tamtej warstwy i nie
jest tu portowane (usunięto zależność krzyżową).
"""
from __future__ import annotations

_PEWNOSC = {"wysoka": 1.0, "srednia": 0.6, "niska": 0.3}
_WZMACNIA = {"udowadnia", "wzmacnia", "wynika_z"}
_OSLABIA = {"podwaza", "wyklucza"}
_KOLEJNOSC = ["fakt", "dowod", "norma", "orzeczenie", "skutek"]

# Wagi wyboru wiodącej linii: udział najsłabszego składnika (odporność) i wartości
# oczekiwanej (pułap × prawdopodobieństwo — „upside"). Suma = 1,0.
_WAGA_MIN_SKLADNIKA = 0.4
_WAGA_WARTOSC_OCZEKIWANA = 0.6

# Zgodność słownika relacji/typów z warstwą integralności (wykrycie rozjazdu
# między modułami — dodanie typu/relacji w jednym miejscu nie może milcząco
# rozjechać drugiego).
try:
    from .integralnosc_grafu import RELACJE as _RELACJE_KANON, TYPY_WEZLOW as _TYPY_KANON
    assert _WZMACNIA | _OSLABIA <= _RELACJE_KANON, "graf_sprawy: relacja spoza słownika integralności"
    assert set(_KOLEJNOSC) <= _TYPY_KANON, "graf_sprawy: typ spoza słownika integralności"
except ImportError:
    pass


def _pewnosc(w: dict) -> float:
    return _PEWNOSC.get(str(w.get("pewnosc", "")).lower(), 0.5)


def _profil_oceny(pewnosci: list[float]) -> dict:
    """Profil oceny łańcucha z pewności jego węzłów — bez średniej arytmetycznej.
    Składowe (jawne, sprawdzalne przy zatwierdzaniu wiodącej linii):
      - min_skladnika         = najsłabszy składnik (podłoga odporności),
      - pulap              = najmocniejsze składnik,
      - prawdopodobienstwo = średnia geometryczna pewności,
      - wartosc_oczekiwana = pułap × prawdopodobieństwo,
      - ocena               = waga_min·min_skladnika + waga_ev·wartosc_oczekiwana."""
    if not pewnosci:
        return {"ocena": 0.0, "min_skladnika": 0.0, "pulap": 0.0,
                "prawdopodobienstwo": 0.0, "wartosc_oczekiwana": 0.0}
    min_skladnika = min(pewnosci)
    pulap = max(pewnosci)
    iloczyn = 1.0
    for p in pewnosci:
        iloczyn *= p
    prawdopodobienstwo = iloczyn ** (1.0 / len(pewnosci))
    wartosc_oczekiwana = pulap * prawdopodobienstwo
    ocena = (_WAGA_MIN_SKLADNIKA * min_skladnika + _WAGA_WARTOSC_OCZEKIWANA * wartosc_oczekiwana)
    return {"ocena": round(ocena, 3), "min_skladnika": round(min_skladnika, 3),
            "pulap": round(pulap, 3), "prawdopodobienstwo": round(prawdopodobienstwo, 3),
            "wartosc_oczekiwana": round(wartosc_oczekiwana, 3)}


def _indeks(graf: dict):
    wezly = {w["id"]: w for w in graf.get("wezly", [])}
    kraw = graf.get("krawedzie", [])
    return wezly, kraw


def _strona_krawedzi(k: dict, wezly: dict) -> str:
    """Strona procesu, z której pochodzi krawędź: jawne pole 'strona' na
    krawędzi → 'strona' węzła źródłowego → 'neutralna' (zachowawczo)."""
    s = (k.get("strona") or "").strip().lower()
    if s:
        return s
    wez_od = wezly.get(k.get("od"), {})
    s = (wez_od.get("strona") or "").strip().lower()
    return s or "neutralna"


def sprzecznosci(graf: dict) -> list[dict]:
    """Węzły konfliktowe oraz jawne wykluczenia.

    W sporze sądowym ten sam węzeł BYWA wzmacniany przez własną stronę i
    podważany przez przeciwnika — to kontradyktoryjność sporu, nie niespójność
    narracji. Sprzeczność zgłaszamy tylko gdy TA SAMA strona jednocześnie
    wzmacnia i podważa tezę (konflikt wewnątrz linii). Krawędzie bez oznaczenia
    strony liczymy zachowawczo."""
    wezly, kraw = _indeks(graf)
    wzm: dict[tuple, list] = {}
    osl: dict[tuple, list] = {}
    for k in kraw:
        cel = k.get("do")
        strona = _strona_krawedzi(k, wezly)
        if k.get("relacja") in _WZMACNIA:
            wzm.setdefault((cel, strona), []).append(k.get("od"))
        elif k.get("relacja") in _OSLABIA:
            osl.setdefault((cel, strona), []).append(k.get("od"))
    out = []
    for (cel, strona) in set(wzm) & set(osl):
        out.append({"wezel": cel, "typ": wezly.get(cel, {}).get("typ"), "strona": strona,
                    "wzmacniaja": wzm[(cel, strona)], "oslabiaja": osl[(cel, strona)],
                    "opis": ("węzeł jednocześnie wzmacniany i podważany przez "
                             f"tę samą stronę ({strona})")})
    for k in kraw:
        if k.get("relacja") == "wyklucza":
            out.append({"wezel": k.get("do"), "wyklucza_od": k.get("od"),
                        "opis": "jawne wykluczenie"})
    return out


def najslabszy_skladnik(graf: dict) -> dict | None:
    """Węzeł o najniższej pewności spośród uczestniczących w argumentacji."""
    wezly, kraw = _indeks(graf)
    uczestnicy = set()
    for k in kraw:
        uczestnicy.add(k.get("od"))
        uczestnicy.add(k.get("do"))
    kand = [wezly[i] for i in uczestnicy if i in wezly]
    if not kand:
        return None
    naj = min(kand, key=_pewnosc)
    return {"id": naj["id"], "typ": naj.get("typ"),
            "pewnosc": naj.get("pewnosc", "nieokreslona"), "pewnosc_num": _pewnosc(naj)}


def najsilniejsza_linia(graf: dict, limit: int = 3, *,
                        max_eksploracji: int = 50000, max_glebokosc: int = 200) -> list[dict]:
    """Najsilniejsze łańcuchy fakt→…→skutek. Siła = najsłabszy składnik + wartość
    oczekiwana (patrz `_profil_oceny`) — każdy wynik niesie jawne składowe,
    czytelne przy zatwierdzaniu wiodącej linii.

    Przeszukiwanie iteracyjne (jawny stos) z twardymi limitami — bez rekurencji
    i bez wykładniczego rozrostu na gęstych grafach: `max_eksploracji` ogranicza
    liczbę rozwiniętych dróg, `max_glebokosc` długość pojedynczego łańcucha.
    Cykle odcięte przez sprawdzenie obecności węzła w bieżącym śladzie."""
    wezly, kraw = _indeks(graf)
    nastepcy: dict[str, list[str]] = {}
    for k in kraw:
        if k.get("relacja") in _WZMACNIA:
            nastepcy.setdefault(k.get("od"), []).append(k.get("do"))
    sciezki = []
    starty = [w["id"] for w in wezly.values() if w.get("typ") == "fakt"] or list(wezly)
    stos: list[list[str]] = [[s] for s in starty]
    licznik = 0
    while stos and licznik < max_eksploracji:
        slad = stos.pop()
        licznik += 1
        nast = [n for n in nastepcy.get(slad[-1], []) if n not in slad]
        if not nast or len(slad) >= max_glebokosc:
            if len(slad) >= 2:
                pew = [_pewnosc(wezly[i]) for i in slad if i in wezly]
                profil = _profil_oceny(pew)
                sciezki.append({"sciezka": slad, **profil, "liczba_skladnikow": len(slad)})
            continue
        for n in nast:
            stos.append(slad + [n])
    sciezki.sort(key=lambda x: (-x["ocena"], -x["wartosc_oczekiwana"],
                                -x["min_skladnika"], -x["liczba_skladnikow"]))
    return sciezki[:limit]


def normy_przecinajace(graf: dict) -> list[dict]:
    """Węzły (normy/orzeczenia) przecinające drogę strony przeciwnej — relacja
    'podwaza'/'wyklucza' skierowana na węzły typu teza/fakt przeciwnika."""
    wezly, kraw = _indeks(graf)
    out = []
    for k in kraw:
        if k.get("relacja") in _OSLABIA:
            zrod = wezly.get(k.get("od"), {})
            cel = wezly.get(k.get("do"), {})
            if zrod.get("typ") in ("norma", "orzeczenie"):
                out.append({"norma_przecinajaca": k.get("od"), "typ": zrod.get("typ"),
                            "przecina": k.get("do"), "cel_typ": cel.get("typ"),
                            "ocena": _pewnosc(zrod)})
    out.sort(key=lambda x: -x["ocena"])
    return out


def podsumowanie(graf: dict) -> dict:
    return {
        "wezly": len(graf.get("wezly", [])),
        "krawedzie": len(graf.get("krawedzie", [])),
        "sprzecznosci": len(sprzecznosci(graf)),
        "najslabszy_skladnik": najslabszy_skladnik(graf),
        "linii_argumentacji": len(najsilniejsza_linia(graf, 99)),
    }
