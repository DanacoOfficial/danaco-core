# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Moduł korelacji krzyżowej faktów — hipoteza obalająca wiarygodność
===================================================================

Z własnych, wzajemnie sprzecznych oświadczeń i dokumentów strony przeciwnej
buduje falsyfikowalne hipotezy niewiarygodności (korelacja → wzorzec →
hipoteza → dowodzenie).

Wejście:
  twierdzenia[]   — twierdzenia przeciwnika 1:1: {id?, podmiot, twierdzenie,
                    przedmiot?, wartosc?, data?, dokument, strona?, akapit?, status?}
                    status ∈ {sporne, bezsporne, przyznane}
  chronologia[]   — oś czasu: {data, zdarzenie, przedmiot?, dokument?}
  wykaz_dowodow[] — dowody: {dowod_id?, opis, przedmiot?, podmiot?, wartosc?, data?,
                    wspiera?, dokument, strona?, akapit?}  wspiera ∈ {przeciwnik, my, neutralny}

Wyjście:
  hipotezy_niewiarygodnosci[] — falsyfikowalne hipotezy + dowody z przywołaniem
                                (dokument/strona/akapit) + siła
  sprzecznosci[]              — wykryte kandydatury sprzeczności (trzy klasy)
  kontrole                    — kontrola progu sprzeczności oraz kontrola
                                falsyfikowalności (nazwane, bez oznaczeń liczbowych)

Zasada: moduł oceny STRUKTURYZUJE i sprawdza korelacje (egzekwuje progi), nie zastępuje
oceny prawnej. Domniemanie: brak sprzeczności, póki dane nie wykażą. Podstawa:
art. 233 §1 KPC (swobodna ocena — sprzeczność wewnętrzna jako argument przeciw
wiarygodności); wymóg przywołania (dokument/strona/akapit) na każdym dowodzie.

Wynik jest czystą analizą (tylko odczyt); zapis do akt sprawy realizuje warstwa
prowadzenia akt.
"""
from __future__ import annotations

import re

_STATUS = ("sporne", "bezsporne", "przyznane")
_WSPIERA = ("przeciwnik", "my", "neutralny")
# Wagi klas sprzeczności do oceny siły (krok dowodzenia).
_WAGA_KLASY = {"teza_vs_dowod": 3, "wewnatrzdokumentowa": 3,
               "miedzydokumentowa": 2, "chronologiczna": 2}

# Wartości oceny kontroli — nazwane, bez dawnych oznaczeń wynikowych:
WYNIK_SPELNIONA = "spelniona"
WYNIK_NIESPELNIONA = "niespelniona"
WYNIK_ODSTAPIONY = "wynik odstapiony"


def _norm(x) -> str:
    if x is None:
        return ""
    s = re.sub(r"\s+", " ", str(x).strip().lower())
    return s.strip(" .,;:—-")


def _przywolanie(d: dict) -> str:
    """Przywołanie: dokument:strona:akapit (czytelny ciąg) albo '' gdy brak."""
    dok = (d.get("dokument") or "").strip()
    if not dok:
        return ""
    czesci = [dok]
    if d.get("strona") not in (None, ""):
        czesci.append(f"s.{d.get('strona')}")
    if d.get("akapit") not in (None, ""):
        czesci.append(f"akap.{d.get('akapit')}")
    return ":".join(czesci)


def _ma_przywolanie(d: dict) -> bool:
    return bool((d.get("dokument") or "").strip())


def _etykieta(d: dict) -> str:
    t = (d.get("twierdzenie") or d.get("opis") or "").strip()
    return (t[:120] + "…") if len(t) > 121 else t


def ocena(twierdzenia=None, chronologia=None, wykaz_dowodow=None,
           oznaczenie_trybu: str = "standardowy") -> dict:
    """Moduł hipotezy obalającej wiarygodność (korelacja → wzorzec → hipoteza →
    dowodzenie). Zwraca strukturę (odpowiedź nakłada warstwa narzędzia). Nie
    podnosi wyjątków na pustym/niepełnym wejściu — wówczas kontrola progu
    sprzeczności odstępuje od oceny (brak danych ≠ wynik spełniony)."""
    twierdzenia = [p for p in (twierdzenia or []) if isinstance(p, dict)]
    chronologia = [c for c in (chronologia or []) if isinstance(c, dict)]
    mapa = [m for m in (wykaz_dowodow or []) if isinstance(m, dict)]

    for i, p in enumerate(twierdzenia):
        p.setdefault("id", f"T{i + 1}")
    for i, m in enumerate(mapa):
        m.setdefault("dowod_id", f"D{i + 1}")

    sprzecznosci: list[dict] = []
    _licznik = [0]

    def _dodaj(typ, podmiot, przedmiot, a, b, opis):
        _licznik[0] += 1
        sprzecznosci.append({"id": f"S{_licznik[0]}", "typ": typ, "podmiot": podmiot,
                             "przedmiot": przedmiot, "a": a, "b": b, "opis": opis})

    # ── korelacja: wykryj trzy klasy sprzeczności ──
    # (a) wewnątrz/między-dokumentowa: ten sam podmiot + przedmiot, różna wartość/data
    for i in range(len(twierdzenia)):
        for j in range(i + 1, len(twierdzenia)):
            pi, pj = twierdzenia[i], twierdzenia[j]
            if _norm(pi.get("podmiot")) != _norm(pj.get("podmiot")):
                continue
            if not _norm(pi.get("przedmiot")) or _norm(pi.get("przedmiot")) != _norm(pj.get("przedmiot")):
                continue
            roznica = []
            if _norm(pi.get("wartosc")) and _norm(pi.get("wartosc")) != _norm(pj.get("wartosc")):
                roznica.append(f"wartość: «{pi.get('wartosc')}» vs «{pj.get('wartosc')}»")
            if _norm(pi.get("data")) and _norm(pi.get("data")) != _norm(pj.get("data")):
                roznica.append(f"data: {pi.get('data')} vs {pj.get('data')}")
            if not roznica:
                continue
            typ = ("wewnatrzdokumentowa"
                   if _norm(pi.get("dokument")) and _norm(pi.get("dokument")) == _norm(pj.get("dokument"))
                   else "miedzydokumentowa")
            _dodaj(typ, pi.get("podmiot"), pi.get("przedmiot"), pi, pj,
                   f"Ten sam podmiot, ten sam przedmiot «{pi.get('przedmiot')}», "
                   + " ; ".join(roznica) + ".")

    # (b) chronologiczna: twierdzenie o przedmiocie obecnym w chronologii z inną datą
    chron_idx: dict[str, list] = {}
    for c in chronologia:
        klucz = _norm(c.get("przedmiot")) or _norm(c.get("zdarzenie"))
        if klucz:
            chron_idx.setdefault(klucz, []).append(c)
    for p in twierdzenia:
        if not _norm(p.get("data")):
            continue
        klucz = _norm(p.get("przedmiot"))
        for c in chron_idx.get(klucz, []):
            if _norm(c.get("data")) and _norm(c.get("data")) != _norm(p.get("data")):
                _dodaj("chronologiczna", p.get("podmiot"), p.get("przedmiot"), p, c,
                       f"Twierdzenie datuje «{p.get('przedmiot')}» na {p.get('data')}, "
                       f"lecz oś czasu wskazuje {c.get('data')} "
                       f"({c.get('zdarzenie', c.get('dokument', 'oś czasu'))}).")

    # (c) teza_vs_dowod: twierdzenie sprzeczne z dowodem (dokument przeciwnika/neutralny)
    for p in twierdzenia:
        for d in mapa:
            if _norm(d.get("wspiera")) == "my":
                continue
            zgodny_podmiot = (not _norm(d.get("podmiot"))) or _norm(d.get("podmiot")) == _norm(p.get("podmiot"))
            zgodny_przedmiot = _norm(p.get("przedmiot")) and _norm(p.get("przedmiot")) == _norm(d.get("przedmiot"))
            if not (zgodny_podmiot and zgodny_przedmiot):
                continue
            roznica = []
            if _norm(d.get("wartosc")) and _norm(p.get("wartosc")) and _norm(d.get("wartosc")) != _norm(p.get("wartosc")):
                roznica.append(f"wartość dowodu «{d.get('wartosc')}» ≠ twierdzenie «{p.get('wartosc')}»")
            if _norm(d.get("data")) and _norm(p.get("data")) and _norm(d.get("data")) != _norm(p.get("data")):
                roznica.append(f"data dowodu {d.get('data')} ≠ twierdzenie {p.get('data')}")
            if not roznica:
                continue
            _dodaj("teza_vs_dowod", p.get("podmiot"), p.get("przedmiot"), p, d,
                   f"Twierdzenie przeciwnika «{p.get('przedmiot')}» przeczy dowodowi "
                   f"{d.get('dowod_id')} ({_przywolanie(d) or 'bez przywołania'}; "
                   f"wspiera={d.get('wspiera', '—')}): " + " ; ".join(roznica) + ".")

    # ── wzorzec: grupuj per podmiot, wykryj systemowość ──
    wg_podmiotu: dict[str, list] = {}
    for s in sprzecznosci:
        wg_podmiotu.setdefault(_norm(s.get("podmiot")) or "(brak podmiotu)", []).append(s)

    hipotezy: list[dict] = []
    h_licznik = 0
    for _podmiot_klucz, lista in wg_podmiotu.items():
        if len(lista) < 2:  # ≥2 sprzeczności tego samego podmiotu = wzorzec systemowy
            continue
        klasy = {}
        for s in lista:
            klasy[s["typ"]] = klasy.get(s["typ"], 0) + 1
        klasa_dom = max(klasy, key=klasy.get)
        podmiot_etyk = lista[0].get("podmiot") or "strona przeciwna"

        h_licznik += 1
        # dowodzenie: zbierz dowody z przywołaniem (dedup po przywołaniu — ten sam
        # dokument:strona:akapit to jeden dowód, choćby wystąpił w wielu sprzecznościach)
        dowody_map: dict[str, dict] = {}
        bez_przywolania = 0
        for s in lista:
            for składnik in (s["a"], s["b"]):
                if _ma_przywolanie(składnik):
                    pp = _przywolanie(składnik)
                    wpis = dowody_map.setdefault(
                        pp, {"przywolanie": pp, "tresc": _etykieta(składnik), "zrodla_sprzecznosci": []})
                    if s["id"] not in wpis["zrodla_sprzecznosci"]:
                        wpis["zrodla_sprzecznosci"].append(s["id"])
                else:
                    bez_przywolania += 1
        dowody = list(dowody_map.values())
        waga = sum(_WAGA_KLASY.get(s["typ"], 1) for s in lista)
        if len(lista) >= 3 and waga >= 8:
            ocena = "rozstrzygajaca"
        elif len(lista) >= 2 and waga >= 4:
            ocena = "istotna"
        else:
            ocena = "podstawowa"

        teza = (f"Strona [{podmiot_etyk}] przedstawia wzajemnie sprzeczne "
                f"oświadczenia/dokumenty co do tych samych okoliczności "
                f"({len(lista)} sprzeczności, klasa dominująca: {klasa_dom}); "
                f"sprzeczności te podważają wiarygodność jej twierdzeń (art. 233 §1 KPC).")
        warunek_obalenia = ("Hipoteza upada, jeśli sprzeczności dotyczą RÓŻNYCH "
                            "przedmiotów/zdarzeń (nie jednego), wynikają z oczywistej "
                            "omyłki pisarskiej sprostowanej w aktach, albo zostały "
                            "usunięte uzupełnieniem strony.")
        hip = {
            "id": f"H{h_licznik}", "podmiot": podmiot_etyk, "teza": teza,
            "klasa": klasa_dom, "wzorzec": [s["id"] for s in lista],
            "warunek_obalenia": warunek_obalenia, "dowody": dowody, "ocena": ocena,
        }
        if len(dowody) < 2:
            hip["wniosek_dowodowy"] = (
                "Brak ≥2 dowodów z przywołaniem — zażądać przedłożenia dokumentów "
                "źródłowych na okoliczność wskazanych rozbieżności (art. 248 §1 KPC) "
                "lub wezwać stronę do złożenia wyjaśnień (art. 3, 232 KPC).")
        if bez_przywolania:
            hip["uwaga_przywolania"] = (
                f"{bez_przywolania} składników bez przywołania — uzupełnić przed użyciem w zarzucie.")
        hipotezy.append(hip)

    # ── kontrole (nazwane, bez oznaczeń liczbowych) ──
    n_sprz = len(sprzecznosci)
    progi = {
        "min_sprzecznosci": 3, "sprzecznosci": n_sprz,
        "min_dowody_na_hipoteze": 2,
        "hipotezy_z_falsyfikowalnoscia": sum(1 for h in hipotezy if h.get("warunek_obalenia")),
        "hipotezy": len(hipotezy),
    }
    if not twierdzenia:
        kontrola_progu = {"wynik": WYNIK_ODSTAPIONY,
                          "powod": "brak twierdzeń na wejściu — brak danych do korelacji "
                                   "(odstąpienie ≠ wynik spełniony)"}
    elif n_sprz >= 3 and any(len(h["dowody"]) >= 2 for h in hipotezy):
        kontrola_progu = {"wynik": WYNIK_SPELNIONA,
                          "powod": f"{n_sprz} sprzeczności, ≥1 hipoteza z ≥2 dowodami z przywołaniem"}
    else:
        kontrola_progu = {"wynik": WYNIK_NIESPELNIONA,
                          "powod": f"progi niespełnione: {n_sprz}/3 sprzeczności; hipotezy z ≥2 "
                                   f"dowodami: {sum(1 for h in hipotezy if len(h['dowody']) >= 2)}"}
    kontrola_falsyfikowalnosci = (
        {"wynik": WYNIK_SPELNIONA, "powod": "każda hipoteza ma warunek obalenia i jeden wzorzec"}
        if hipotezy and all(h.get("warunek_obalenia") and h.get("wzorzec") for h in hipotezy)
        else {"wynik": WYNIK_ODSTAPIONY, "powod": "brak hipotez do oceny spójności"})

    return {
        "narzedzie": "korelacje_niewiarygodnosc", "wersja": "1.0",
        "oznaczenie_trybu": oznaczenie_trybu,
        "wejscie": {"twierdzenia": len(twierdzenia), "chronologia": len(chronologia),
                    "wykaz_dowodow": len(mapa)},
        "sprzecznosci": sprzecznosci,
        "hipotezy_niewiarygodnosci": hipotezy,
        "kontrole": {"kontrola_progu_sprzecznosci": kontrola_progu,
                     "kontrola_falsyfikowalnosci": kontrola_falsyfikowalnosci, "progi": progi},
        "diagnostyka": {
            "klasy_sprzecznosci": {t: sum(1 for s in sprzecznosci if s["typ"] == t)
                                   for t in sorted({s["typ"] for s in sprzecznosci})},
            "podmioty_z_wzorcem": [h["podmiot"] for h in hipotezy],
        },
        "zasada": ("jeden wzorzec = jedna hipoteza; falsyfikowalność obligatoryjna; "
                   "przywołanie (dokument/strona/akapit) na każdym dowodzie; wynik tylko "
                   "do odczytu — zapis do akt realizuje warstwa prowadzenia akt."),
    }
