# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Sprawy powiązane — zapytanie do Repertorium
============================================

Ustala powiązania sprawy z innymi sprawami prowadzonymi w systemie na podstawie
Repertorium:

- **powiązanie podmiotowe** — wspólne strony (te same podmioty),
- **powiązanie przedmiotowe** — zbieżny przedmiot sprawy.

Zbieżność obu przesłanek jednocześnie (te same strony i ten sam przedmiot)
sygnalizuje możliwą przeszkodę procesową ze spraw powiązanych — powagę rzeczy
osądzonej albo zawisłość sporu — do zbadania w kontroli dopuszczalności
postępowania. Wynik jest wyłącznie sygnałem do oceny, nie rozstrzygnięciem.

Zapytanie jest czystym odczytem Repertorium (bez zapisu).
"""
from __future__ import annotations

import re

from ..akta.repertorium import Repertorium


def _tokeny(x) -> set:
    return {t for t in re.split(r"\W+", str(x or "").lower()) if len(t) >= 3}


def _norm_strona(x) -> str:
    return " ".join(str(x or "").strip().lower().split())


def _podobienstwo(a: set, b: set) -> float:
    """Miara pokrycia zbiorów tokenów (Jaccard)."""
    if not a or not b:
        return 0.0
    wspolne = a & b
    return round(len(wspolne) / len(a | b), 3)


def sprawy_powiazane(sygnatura: str, strony=None, przedmiot: str = "", *,
                     prog_przedmiotu: float = 0.34, id_sprawy: str = "") -> dict:
    """Zwraca sprawy powiązane z Repertorium dla sprawy o danych stronach i
    przedmiocie. Tożsamość „samej siebie" ustala stały `id_sprawy`, gdy jest
    dostępny (sygnatura pozostaje wtedy atrybutem opisowym); w razie braku id —
    pomijanie po sygnaturze jak dotąd. Każde powiązanie niesie klasę
    (podmiotowe/przedmiotowe/podmiotowo-przedmiotowe), wspólne strony,
    podobieństwo przedmiotu oraz — przy zbieżności obu przesłanek — sygnał
    możliwej przeszkody procesowej."""
    strony_zb = {_norm_strona(s) for s in (strony or []) if _norm_strona(s)}
    przedmiot_tok = _tokeny(przedmiot)
    ta_syg = _norm_strona(sygnatura)
    to_id = str(id_sprawy or "").strip()

    powiazania: list[dict] = []
    for wpis in Repertorium().sprawy():
        # tożsamość samej siebie: po stałym id, gdy dostępne po obu stronach;
        # w przeciwnym razie po sygnaturze (wsteczna zgodność)
        if to_id and wpis.get("id_sprawy"):
            if str(wpis.get("id_sprawy")).strip() == to_id:
                continue
        elif _norm_strona(wpis.get("sygnatura")) == ta_syg:
            continue
        strony_innej = {_norm_strona(s) for s in (wpis.get("strony") or []) if _norm_strona(s)}
        wspolne_strony = sorted(strony_zb & strony_innej)
        pod_przedmiotu = _podobienstwo(przedmiot_tok, _tokeny(wpis.get("przedmiot")))
        podmiotowe = bool(wspolne_strony)
        przedmiotowe = pod_przedmiotu >= prog_przedmiotu
        if not (podmiotowe or przedmiotowe):
            continue
        if podmiotowe and przedmiotowe:
            klasa = "podmiotowo-przedmiotowe"
        elif podmiotowe:
            klasa = "podmiotowe"
        else:
            klasa = "przedmiotowe"
        powiazania.append({
            "sygnatura": wpis.get("sygnatura"),
            "klasa": klasa,
            "wspolne_strony": wspolne_strony,
            "podobienstwo_przedmiotu": pod_przedmiotu,
            "organ": wpis.get("organ", ""),
            "mozliwa_przeszkoda_procesowa": bool(podmiotowe and przedmiotowe),
        })

    # najpierw powiązania najsilniejsze (obie przesłanki), potem po podobieństwie
    powiazania.sort(key=lambda p: (not p["mozliwa_przeszkoda_procesowa"],
                                   -len(p["wspolne_strony"]),
                                   -p["podobienstwo_przedmiotu"]))
    przeszkody = [p["sygnatura"] for p in powiazania if p["mozliwa_przeszkoda_procesowa"]]
    return {
        "sygnatura": sygnatura,
        "liczba_powiazanych": len(powiazania),
        "powiazania": powiazania,
        "mozliwe_przeszkody_procesowe": przeszkody,
        "uwaga": ("Zbieżność stron i przedmiotu jest sygnałem możliwej powagi rzeczy "
                  "osądzonej albo zawisłości sporu — do zbadania w kontroli "
                  "dopuszczalności postępowania; nie stanowi rozstrzygnięcia."),
    }
