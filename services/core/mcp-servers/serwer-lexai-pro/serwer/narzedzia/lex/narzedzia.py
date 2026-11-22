# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
DANACO LEX — narzędzia serwera (lex_*; read-only, odkłada ślad zapytań per sprawa)
==================================================================================

Rejestracja narzędzi kolekcji źródeł prawa w serwerze narzędziowym MCP. Każde
narzędzie lex_* przyjmuje opcjonalne `katalog_sprawy` + `sygnatura` i wpina do
sprawy DELTĘ swojego śladu zapytań — to podstawa kontroli Pochodzenia źródeł
prawa: przywołanie bez śladu jest blokowane. Bez tych parametrów ślad żyje tylko
w pamięci procesu (odpowiedz niesie ostrzeżenie o niezapisanej prowenancji).

Kontrakt integracyjny (dostarcza rdzeń serwera przez obiekt `ctx`):
  ctx.nav()            → NawigatorLex (jeden na proces, baza read-only)
  ctx.lex_ze_sladem(katalog_sprawy, sygnatura, wywolanie) → wynik ze śladem wpiętym w sprawę
  ctx.lex_db           → Path do lex.db
"""
from __future__ import annotations

# Odpowiedz: kanonicznie z rdzenia serwera; lokalny zgodny zastępnik na czas budowy.
try:                                                    # rdzeń serwera (docelowo)
    from serwer.rdzen.odpowiedz import narzedzie, DanacoBlad  # type: ignore
except Exception:                                       # noqa: BLE001 — fallback lokalny
    try:                                                # import pakietowy
        from ._odpowiedz import narzedzie, DanacoBlad
    except ImportError:                                 # uruchomienie płaskie (testy/CLI)
        from _odpowiedz import narzedzie, DanacoBlad      # type: ignore


def _czy_element_ostrzezenia(x) -> bool:
    """Czy element listy to znacznik ostrzeżenia odpowiedzi (a NIE właściwy wynik)."""
    return isinstance(x, dict) and set(x) == {"_ostrzezenie"}


def _oznacz_pustke_listy(wynik: list, marker: dict) -> list:
    """Dla listowego wyniku: gdy nie zawiera ŻADNEGO właściwego elementu (jest
    pusta albo niesie wyłącznie znacznik `_ostrzezenie`), wstawia jawny marker
    pustki PRZED ewentualnym ostrzeżeniem — tak, by odpowiedz dalej poprawnie zdjęła
    `_ostrzezenie` z końca listy. Niepusty wynik zwracany bez zmian."""
    if not isinstance(wynik, list):
        return wynik
    wlasciwe = [x for x in wynik if not _czy_element_ostrzezenia(x)]
    if wlasciwe:
        return wynik
    ostrz = [x for x in wynik if _czy_element_ostrzezenia(x)]
    return [marker, *ostrz]


def zarejestruj(mcp, ctx) -> None:
    """Rejestruje wszystkie narzędzia lex_* w serwerze (kontrakt rodziny narzędzi —
    rdzeń odkrywa i woła `zarejestruj(mcp, kontekst)`)."""
    def narz(**kw):
        return narzedzie(mcp, ctx, **kw)

    def _aktualnosc():
        try:                                            # import pakietowy (serwer)
            from . import aktualnosc as A
        except ImportError:                             # uruchomienie płaskie
            import aktualnosc as A                       # type: ignore
        return A

    @narz(tryb="RO")
    def lex_stan() -> dict:
        """Stan kolekcji LEX liczony na zywo — jedno zrodlo prawdy dla statystyk."""
        return ctx.nav().stan_bazy()

    @narz(tryb="RO")
    def lex_artykul(akt: str, numer: str,
                    katalog_sprawy: str = "", sygnatura: str = "") -> dict:
        """Brzmienie artykulu (np. akt='KK', numer='286'). Wymiar dokladny.
        Z katalog_sprawy+sygnatura wpina slad zapytan do sprawy (Pochodzenie zrodel)."""
        return ctx.lex_ze_sladem(
            katalog_sprawy, sygnatura,
            lambda nav: nav.pokaz_artykul(akt, numer)
            or {"_brak": True, "akt": akt, "numer": numer})

    @narz(tryb="RO")
    def lex_orzecznictwo(akt: str, numer: str, limit: int = 20,
                     katalog_sprawy: str = "", sygnatura: str = "",
                     paragraf: str = "") -> list:
        """Orzeczenia powolujace dany przepis (powiazania). Opcjonalny `paragraf`
        zaweza wynik do orzeczen powolujacych konkretny § przepisu.
        Z katalog_sprawy+sygnatura wpina slad zapytan do sprawy (Pochodzenie zrodel)."""
        wynik = ctx.lex_ze_sladem(
            katalog_sprawy, sygnatura,
            lambda nav: nav.orzecznictwo_powolujace(akt, str(numer), limit, paragraf or None))
        return _oznacz_pustke_listy(
            wynik, {"_brak_orzecznictwa": True, "akt": akt, "numer": str(numer)})

    @narz(tryb="RO")
    def lex_komentarz(akt: str, numer: str,
                      katalog_sprawy: str = "", sygnatura: str = "") -> list:
        """Komentarze doktrynalne do artykulu.
        Z katalog_sprawy+sygnatura wpina slad zapytan do sprawy (Pochodzenie zrodel)."""
        return ctx.lex_ze_sladem(katalog_sprawy, sygnatura,
                                 lambda nav: nav.pokaz_komentarz(akt, str(numer)))

    @narz(tryb="RO")
    def lex_szukaj(fraza: str, typ: str = "orzeczenie", limit: int = 10,
                   katalog_sprawy: str = "", sygnatura: str = "") -> dict:
        """Hybryda: tekstowo (dokladny+morfologiczny) + znaczeniowo (LSA).
        typ: orzeczenie/artykul/komentarz.
        Z katalog_sprawy+sygnatura wpina slad zapytan do sprawy (Pochodzenie zrodel)."""
        wynik = ctx.lex_ze_sladem(katalog_sprawy, sygnatura,
                                  lambda nav: nav.szukaj(fraza, typ, limit))
        if (isinstance(wynik, dict) and "_blad" not in wynik
                and not wynik.get("tekstowo") and not wynik.get("znaczeniowo")):
            wynik["_pusty"] = True
        return wynik

    @narz(tryb="RO")
    def lex_pakiet(akt: str, numer: str, katalog_sprawy: str = "", sygnatura: str = "") -> dict:
        """Przepis + orzecznictwo + komentarze + linie.
        Z katalog_sprawy+sygnatura wpina slad zapytan do sprawy (Pochodzenie zrodel)."""
        wynik = ctx.lex_ze_sladem(katalog_sprawy, sygnatura,
                                  lambda nav: nav.pakiet(akt, str(numer)))
        if isinstance(wynik, dict) and wynik.get("przepis") is None:
            wynik["_brak_przepisu"] = True
        return wynik

    @narz(tryb="RO")
    def lex_wiernosc_cytatu(teza_pisma: str, sygnatura: str = "",
                            katalog_sprawy: str = "", sygnatura_sprawy: str = "",
                            sygnatura_orzeczenia: str = "") -> dict:
        """Wiernosc przywolania (kontrola Wiernosci przywolan): cosine(teza_pisma,
        teza_orzeczenia) w LSA. Wykrywa cytat niezgodny z tresciowo z orzeczeniem.

        UWAGA: `sygnatura_orzeczenia` (alias wsteczny: `sygnatura`) to sygnatura
        ORZECZENIA, nie sprawy — inaczej niz w pozostalych narzedziach, gdzie
        `sygnatura` = sprawa. Slad zapytan wpina sie przez katalog_sprawy+
        sygnatura_sprawy. Podanie sygnatury SPRAWY tutaj liczy wiernosc dla
        nieistniejacego orzeczenia (NIE_ZNALEZIONO)."""
        syg_orz = sygnatura_orzeczenia or sygnatura
        if not syg_orz:
            raise DanacoBlad("PARAMETR_WYMAGANY",
                             "lex_wiernosc_cytatu: podaj sygnatura_orzeczenia "
                             "(sygnatura ORZECZENIA, nie sprawy).")
        return ctx.lex_ze_sladem(katalog_sprawy, sygnatura_sprawy,
                                 lambda nav: nav.wiernosc_cytatu(teza_pisma, syg_orz))

    # ── aktualność i prowenancja kolekcji ──
    @narz(tryb="RO")
    def lex_aktualnosc(prog_przeglad_dni: int = 180, prog_przestarzaly_dni: int = 365,
                       dzis: str = "", akt: str = "", limit: int = 50,
                       pomin_uchylone: bool = True) -> dict:
        """Znacznik aktualnosci kolekcji: liczby aktow wg statusu AKTUALNY / DO_PRZEGLADU /
        PRZESTARZALY / NIEUSTALONY, najnowsza data snapshotu (`najnowsza_wersja_od`) i do
        `limit` aktow wymagajacych uwagi (domyslnie bez uchylonych). Pozycje konkretnych
        aktow: `akt` = skroty rozdzielone przecinkiem. Pelnej listy ok. 43 tys. aktow nie
        zwraca - nie miesci sie w odpowiedzi. Tylko odczyt - raport nadzoru, nie zastepuje
        weryfikacji stanu prawnego przez prowadzacego."""
        nav = ctx.nav()
        if getattr(nav, "tryb_api", False):
            # Backend API LEX v2: metryki wskazanych aktów (pełnego wykazu API nie wystawia).
            skroty = [x.strip() for x in (akt or "").split(",") if x.strip()]
            r = nav.raport_aktualnosci(skroty, dzis or None)
            uwagi = r.get("wymagaja_uwagi") or []
            r["wymagaja_uwagi_liczba"] = len(uwagi)
            r["wymagaja_uwagi"] = uwagi[:max(0, int(limit))]
            wersje = [a["wersja_od"] for a in r.get("akty", []) if a.get("wersja_od")]
            r["najnowsza_wersja_od"] = max(wersje) if wersje else None
            r["wersje_z_data_przyszla"] = 0
            return r
        r = _aktualnosc().raport_aktualnosci(
            str(ctx.lex_db), dzis or None, prog_przeglad_dni, prog_przestarzaly_dni)
        akty = r.pop("akty", None) or []
        do_uwagi = r.pop("wymagaja_uwagi", None) or []
        if pomin_uchylone:
            do_uwagi = [a for a in do_uwagi if a.get("status_aktu") != "uchylony"]
        dzis_iso = str(r.get("dzis") or "")
        wersje = [a["wersja_od"] for a in akty if a.get("wersja_od")]
        dotychczasowe = [w for w in wersje if not dzis_iso or w <= dzis_iso]
        r["najnowsza_wersja_od"] = max(dotychczasowe) if dotychczasowe else None
        r["wersje_z_data_przyszla"] = len(wersje) - len(dotychczasowe)
        r["wymagaja_uwagi_liczba"] = len(do_uwagi)
        r["wymagaja_uwagi"] = do_uwagi[:max(0, int(limit))]
        if akt:
            wskazane = {s.strip() for s in akt.split(",") if s.strip()}
            r["akty"] = [a for a in akty if a.get("skrot") in wskazane]
        return r

    @narz(tryb="RO")
    def lex_manifest(znacznik: str = "") -> dict:
        """Odcisk stanu kolekcji (znacznik synchronizacji do zapisania przez hosta): per-akt
        wersja_od + liczba jednostek, liczby zbiorcze i deterministyczny `odcisk` (sha256)."""
        nav = ctx.nav()
        if getattr(nav, "tryb_api", False):
            return nav.manifest(znacznik or None)
        return _aktualnosc().manifest_bazy(str(ctx.lex_db), znacznik or None)

    @narz(tryb="RO")
    def lex_synchronizacja_diff(manifest_poprzedni: dict) -> dict:
        """„Co sie zmienilo od ostatniej synchronizacji": porownuje zapisany wczesniej
        manifest z biezacym stanem kolekcji. Zwraca akty dodane/usuniete/zmienione i delty liczb."""
        A = _aktualnosc()
        nav = ctx.nav()
        if getattr(nav, "tryb_api", False):
            return A.diff_manifestow(manifest_poprzedni, nav.manifest())
        return A.diff_manifestow(manifest_poprzedni, A.manifest_bazy(str(ctx.lex_db)))



    @narz(tryb="RO")
    def lex_eksport(orzeczenie: str = "", akt: str = "",
                    format: str = "pdf") -> dict:
        """Eksport pelnego dokumentu z bazy w papeterii Danaco Core CRS:
        orzeczenie (numer DanacoLex albo sygnatura) LUB akt (skrot, np. KK).
        format: pdf/docx. Zwraca sciezke gotowego pliku na serwerze."""
        import os
        import subprocess
        if bool(orzeczenie) == bool(akt):
            raise DanacoBlad("ZLE_WEJSCIE",
                             "podaj dokladnie jedno: orzeczenie albo akt")
        if getattr(ctx.nav(), "tryb_api", False):
            return ctx.nav().eksport(orzeczenie=orzeczenie, akt=akt, format=format)
        arg =(["--orzeczenie", orzeczenie] if orzeczenie else ["--akt", akt])
        cmd = ["/danaco-server/danaco-projects/danaco-core/environments/production/databases/lex/.venv/bin/python",
               "/danaco-server/danaco-projects/danaco-core/environments/production/databases/lex/lex_eksport.py", "--db", str(ctx.lex_db),
               *arg, "--wyjscie", "/danaco-server/danaco-projects/danaco-core/environments/production/databases/lex/eksporty"]
        if format == "pdf":
            cmd.append("--pdf")
        srodowisko = {**os.environ, "HOME": "/tmp"}   # profil LibreOffice
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=240, env=srodowisko,
                           cwd="/danaco-server/danaco-projects/danaco-core/environments/production/databases/lex")
        if r.returncode != 0:
            raise DanacoBlad("EKSPORT_NIEUDANY",
                             (r.stdout + r.stderr)[-400:].strip())
        linie = [ln for ln in r.stdout.splitlines()
                 if ln.startswith("GOTOWE:")]
        return {"plik": linie[-1].split("GOTOWE:", 1)[1].strip()
                if linie else "", "format": format}

    @narz(tryb="RO")
    def lex_prowenancja_orzeczenia(orzeczenie: dict) -> dict:
        """Kontrola wejscia (antyhalucynacja): orzeczenie nie wchodzi do bazy bez kompletu
        prowenancji — sygnatura, sad, data wyroku, zrodlo, teza. Zwraca {przyjete, braki}.
        Nie dociaga ani nie zapisuje — to KONTRAKT wejscia, ktory kazda sciezka zasilania musi spelnic."""
        return _aktualnosc().kontrola_wejscia_orzeczenia(orzeczenie)

    # ── rozgrzewka: pierwsze zapytanie po restarcie nie placi kosztu ──
    # ladowania (indeksy FTS w page cache, model E5 w pamieci procesu)
    def _rozgrzej():
        import time as _t
        _t.sleep(3)                          # serwer HTTP najpierw wstaje
        try:
            nav = ctx.nav()
            if getattr(nav, "tryb_api", False):
                nav.stan_bazy()              # API trzyma indeksy po swojej stronie
                return
            nav.szukaj_tekst("rozgrzewka kolekcji", limit=1)
            nav.szukaj_znaczeniowo("rozgrzewka kolekcji", limit=1)
        except Exception:                    # noqa: BLE001 — nie ubija uslugi
            pass

    import threading
    threading.Thread(target=_rozgrzej, daemon=True,
                     name="lex-rozgrzewka").start()
