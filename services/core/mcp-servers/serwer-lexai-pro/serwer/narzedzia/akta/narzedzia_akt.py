# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Narzędzia prowadzenia akt, grafu sprawy i ksiąg ogólnokancelaryjnych
====================================================================

Rejestruje na serwerze narzędziowym rodzinę narzędzi prowadzenia akt:
założenie teczki, zapis i odczyt ustaleń, nieusuwalny Rejestr Sprawy, tory
(postępowania incydentalne), graf sprawy (dodanie podgrafu, walidacja
integralności, zapytania) oraz księgi ogólnokancelaryjne (Repertorium,
Dziennik Korespondencji).

Wszystkie narzędzia zwracają wspólną odpowiedź odpowiedzi (dostarcza ją rdzeń
serwera; tu wariant zastępczy do czasu scalenia).
"""
from __future__ import annotations

from pathlib import Path

from serwer.rdzen.odpowiedz import narzedzie, BladNarzedzia

from . import graf_sprawy as _graf
from .integralnosc_grafu import BladGrafu
from .rejestr_sprawy import (Akta, BladAkt, rozwiaz_teczke,
                             zaindeksuj_lokalizacje_akt)
from .repertorium import DziennikKorespondencji, Repertorium, korzen_magazynu
from .uklad_teczki import inwentarz_teczki, sanityzuj_nazwe_folderu


def _wymagaj_teczki(teczka_sprawy: str) -> None:
    p = Path(teczka_sprawy or "")
    if not str(teczka_sprawy or "").strip():
        raise BladNarzedzia("BRAK_TECZKI_SPRAWY", "Pusta ścieżka teczki sprawy.")
    if p.exists() and not p.is_dir():
        raise BladNarzedzia("BRAK_TECZKI_SPRAWY",
                            f"Ścieżka teczki sprawy nie jest katalogiem: {p}")


def _mapuj_blad_akt(e: BladAkt) -> BladNarzedzia:
    return BladNarzedzia(e.kod or "BLAD_AKT", e.opis, e.szczegoly)


def _akta(teczka_sprawy: str, sygnatura: str, tor: str | None = None) -> Akta:
    _wymagaj_teczki(teczka_sprawy)
    return Akta(teczka_sprawy, sygnatura, tor=tor or None)


def _akta_rozwiazana(teczka_sprawy: str, sygnatura: str, *, tor: str | None = None,
                     id_sprawy: str = "") -> Akta:
    """Rozwiązuje lokalizację teczki i buduje Akta. Reguła (wsteczna zgodność):
    gdy podano `id_sprawy` → lokalizacja z `rozwiaz_teczke(id_sprawy)` (odporne na
    zmianę nazwy folderu), a brakującą sygnaturę czyta z nagłówka stanu; gdy
    `id_sprawy` puste → zachowanie jak dotąd (po `teczka_sprawy`)."""
    if str(id_sprawy or "").strip():
        try:
            teczka = rozwiaz_teczke(id_sprawy.strip())
        except BladAkt as e:
            raise _mapuj_blad_akt(e)
        teczka_sprawy = str(teczka)
        if not str(sygnatura or "").strip():
            try:
                sygnatura = Akta(teczka_sprawy, "").mapa_stanu().get("sygnatura", "") or ""
            except BladAkt:
                sygnatura = sygnatura or ""
    return _akta(teczka_sprawy, sygnatura, tor)


def register(serwer, ctx) -> None:
    def narz(**kw):
        return narzedzie(serwer, ctx, **kw)

    # ── prowadzenie akt ──
    @narz(tryb="RW")
    def akta_zaloz(teczka_sprawy: str, sygnatura: str, metryka: dict | None = None) -> dict:
        """Zakłada teczkę sprawy (stan + nieusuwalny Rejestr Sprawy). Generuje
        STAŁY, dożywotni `id_sprawy` (niezmienny mimo zmiany nazwy folderu),
        indeksuje lokalizację w Repertorium i ZWRACA `id_sprawy` w mapie stanu.
        Pierwszy wpis Rejestru Sprawy obejmuje założenie teczki. Idempotentne —
        istniejącą teczkę tylko otwiera (id_sprawy zachowane)."""
        a = _akta(teczka_sprawy, sygnatura)
        a.zaloz(metryka=metryka)
        try:
            zaindeksuj_lokalizacje_akt(a)
        except Exception:  # noqa: BLE001 — indeks lokalizacji to udogodnienie, nie blokuje założenia
            pass
        return a.mapa_stanu()

    @narz(tryb="RO")
    def akta_mapa_stanu(teczka_sprawy: str = "", sygnatura: str = "",
                        id_sprawy: str = "") -> dict:
        """Mapa stanu sprawy (skrót: `id_sprawy`, dane ewidencyjne, sekcje
        ustaleń, rozmiar grafu, odpisy). Lokalizację można wskazać przez
        `teczka_sprawy` (jak dotąd) albo przez stały `id_sprawy` (odporny na
        zmianę nazwy folderu)."""
        try:
            return _akta_rozwiazana(teczka_sprawy, sygnatura, id_sprawy=id_sprawy).mapa_stanu()
        except BladAkt as e:
            raise _mapuj_blad_akt(e)

    @narz(tryb="RO")
    def akta_inwentarz(teczka_sprawy: str = "", sygnatura: str = "",
                       id_sprawy: str = "") -> dict:
        """Inwentarz sprawy do analizy: listy plików w KAŻDYM z 5 podfolderów
        kontraktu (akta, pisma, opracowania, lex, rejestr) + mapa stanu.
        Projekcja widzi WSZYSTKIE 5 folderów — wsad, pisma Prowadzącego,
        wcześniejsze opracowania, materiały LEX i wiedzę maszynową z rejestru —
        nie tylko akta. Gdy magazyn nieustawiony albo sprawy nie odnaleziono,
        zwraca JASNY błąd (MAGAZYN_SPRAW_NIEUSTAWIONY / SPRAWA_NIEODNALEZIONA),
        nigdy cichy pusty wynik. Lokalizacja: przez `teczka_sprawy` albo
        stały `id_sprawy`."""
        klucz: object
        if str(id_sprawy or "").strip():
            klucz = id_sprawy.strip()
        else:
            _wymagaj_teczki(teczka_sprawy)
            klucz = teczka_sprawy
        try:
            inw = inwentarz_teczki(klucz)
            a = _akta_rozwiazana(inw["teczka"], sygnatura, id_sprawy=id_sprawy)
            inw["mapa_stanu"] = a.mapa_stanu() if a.istnieje() else None
            return inw
        except BladAkt as e:
            raise _mapuj_blad_akt(e)

    @narz(tryb="RW")
    def akta_zapisz_ustalenie(teczka_sprawy: str = "", sygnatura: str = "", nazwa: str = "",
                              dane: object = None, etap: str = "?",
                              wersja_oczekiwana: int = -1, id_sprawy: str = "") -> dict:
        """Zapisuje sekcję ustalenia (wpis odpowiadający Mapie Sprawy).
        `wersja_oczekiwana >= 0` włącza kontrolę wersji — zapis odrzucony kodem
        KONFLIKT_WERSJI, gdy sekcja zmieniła się w międzyczasie. Lokalizacja: przez
        `teczka_sprawy` albo stały `id_sprawy`."""
        a = _akta_rozwiazana(teczka_sprawy, sygnatura, id_sprawy=id_sprawy)
        try:
            a.zapisz_ustalenie(nazwa, dane, etap=etap, wersja_oczekiwana=wersja_oczekiwana)
        except BladAkt as e:
            raise _mapuj_blad_akt(e)
        return {"sekcja": nazwa, "etap": etap}

    @narz(tryb="RO")
    def akta_odczytaj_ustalenie(teczka_sprawy: str = "", sygnatura: str = "", nazwa: str = "",
                                id_sprawy: str = "") -> dict:
        """Odczyt sekcji ustalenia ze stanu sprawy. Lokalizacja: przez
        `teczka_sprawy` albo stały `id_sprawy`."""
        try:
            dane = _akta_rozwiazana(teczka_sprawy, sygnatura,
                                    id_sprawy=id_sprawy).odczytaj_ustalenie(nazwa)
        except BladAkt as e:
            raise _mapuj_blad_akt(e)
        return {"sekcja": nazwa, "dane": dane}

    @narz(tryb="RW")
    def rejestr_sprawy_dopisz(teczka_sprawy: str = "", sygnatura: str = "", zdarzenie: str = "",
                              etap: str = "?", szczegoly: dict | None = None,
                              id_sprawy: str = "") -> dict:
        """Dopisuje wpis do Rejestru Sprawy (nieusuwalny, tylko dopisywany,
        z łańcuchem skrótów). Lokalizacja: przez `teczka_sprawy` albo `id_sprawy`."""
        try:
            _akta_rozwiazana(teczka_sprawy, sygnatura, id_sprawy=id_sprawy).dopisz_rejestr(
                zdarzenie, etap=etap, szczegoly=szczegoly)
        except BladAkt as e:
            raise _mapuj_blad_akt(e)
        return {"zdarzenie": zdarzenie, "etap": etap}

    @narz(tryb="RO")
    def rejestr_sprawy_przyrost(teczka_sprawy: str = "", sygnatura: str = "", od: str = "",
                                id_sprawy: str = "") -> dict:
        """Przyrost czynności Rejestru Sprawy od znacznika czasu `od` (dla biegu
        sprawy w toku). Lokalizacja: przez `teczka_sprawy` albo `id_sprawy`."""
        try:
            return _akta_rozwiazana(teczka_sprawy, sygnatura, id_sprawy=id_sprawy).od_znacznika(od)
        except BladAkt as e:
            raise _mapuj_blad_akt(e)

    @narz(tryb="RO")
    def rejestr_sprawy_weryfikuj(teczka_sprawy: str = "", sygnatura: str = "",
                                 id_sprawy: str = "") -> dict:
        """Weryfikuje łańcuch skrótów Rejestru Sprawy (dowód nienaruszalności):
        {ok, zweryfikowane, problemy}. Lokalizacja: przez `teczka_sprawy` albo
        `id_sprawy`."""
        try:
            return _akta_rozwiazana(teczka_sprawy, sygnatura,
                                    id_sprawy=id_sprawy).weryfikuj_lancuch_rejestru()
        except BladAkt as e:
            raise _mapuj_blad_akt(e)

    @narz(tryb="RW")
    def akta_tor(teczka_sprawy: str = "", sygnatura: str = "", tor: str = "",
                 id_sprawy: str = "") -> dict:
        """Zakłada tor (postępowanie incydentalne) dziedziczący dane ewidencyjne
        i graf sprawy głównej w trybie tylko do odczytu. Lokalizacja: przez
        `teczka_sprawy` albo `id_sprawy`."""
        try:
            t = _akta_rozwiazana(teczka_sprawy, sygnatura, id_sprawy=id_sprawy).utworz_tor(tor)
        except BladAkt as e:
            raise _mapuj_blad_akt(e)
        return t.mapa_stanu()

    @narz(tryb="RW")
    def akta_zmien_oznaczenie(id_sprawy: str, nowa_nazwa_folderu: str = "",
                              nowa_sygnatura: str = "") -> dict:
        """Zmienia nazwę folderu teczki i/lub bieżącą sygnaturę sprawy — stały
        `id_sprawy` pozostaje niezmieniony. Zmiana nazwy folderu to przeniesienie
        katalogu; wpis lokalizacji w Repertorium jest atomowo aktualizowany, więc
        sprawa pozostaje odnajdywalna po id. Zwraca zaktualizowaną mapę stanu."""
        if not str(id_sprawy or "").strip():
            raise BladNarzedzia("ID_SPRAWY_PUSTE", "Zmiana oznaczenia wymaga id_sprawy.")
        try:
            teczka = rozwiaz_teczke(id_sprawy.strip())
        except BladAkt as e:
            raise _mapuj_blad_akt(e)
        nowa_teczka = teczka
        if str(nowa_nazwa_folderu or "").strip():
            bezpieczna = sanityzuj_nazwe_folderu(nowa_nazwa_folderu.strip())
            nowa_teczka = teczka.parent / bezpieczna
            if nowa_teczka.resolve() != teczka.resolve():
                if nowa_teczka.exists():
                    raise BladNarzedzia("FOLDER_ISTNIEJE",
                                        f"Katalog docelowy już istnieje: {nowa_teczka}")
                try:
                    teczka.rename(nowa_teczka)
                except OSError as e:
                    raise BladNarzedzia("ZMIANA_NAZWY_NIEUDANA", f"{type(e).__name__}: {e}")
        try:
            # pełny układ 5 podfolderów zachowany również po zmianie oznaczenia
            from .uklad_teczki import sciezki_teczki
            sciezki_teczki(str(nowa_teczka)).utworz()
            biezaca_syg = Akta(str(nowa_teczka), "").mapa_stanu().get("sygnatura", "") or ""
            a = _akta(str(nowa_teczka), biezaca_syg)
            if str(nowa_sygnatura or "").strip():
                a.zmien_sygnature(nowa_sygnatura.strip())
            a.dopisz_rejestr("OZNACZENIE_ZMIENIONE", etap="ProwadzenieAkt",
                             szczegoly={"nowa_nazwa_folderu": nowa_nazwa_folderu or None,
                                        "nowa_sygnatura": nowa_sygnatura or None})
            zaindeksuj_lokalizacje_akt(a)
            return a.mapa_stanu()
        except BladAkt as e:
            raise _mapuj_blad_akt(e)

    # ── graf sprawy ──
    @narz(tryb="RW")
    def graf_dodaj_podgraf(teczka_sprawy: str = "", sygnatura: str = "",
                           wezly: list | None = None, krawedzie: list | None = None,
                           id_sprawy: str = "") -> dict:
        """Atomowo dodaje podgraf sprawy (teza + dowody + krawędzie): walidacja
        całości przed zapisem (zamknięte słowniki typów/relacji, końce krawędzi,
        zakaz duplikatów), zapis jedną mutacją — błąd w środku nie zostawia
        częściowego grafu. wezly: [{id, typ, pewnosc?, ...}];
        krawedzie: [{od, do, relacja, ...}]. Lokalizacja: przez `teczka_sprawy`
        albo `id_sprawy`."""
        a = _akta_rozwiazana(teczka_sprawy, sygnatura, id_sprawy=id_sprawy)
        try:
            return a.dodaj_podgraf(wezly or [], krawedzie or [])
        except BladGrafu as e:
            raise BladNarzedzia(e.kod, e.opis, e.szczegoly)
        except BladAkt as e:
            raise _mapuj_blad_akt(e)

    @narz(tryb="RO")
    def graf_waliduj(teczka_sprawy: str = "", sygnatura: str = "", id_sprawy: str = "") -> dict:
        """Pełny przebieg integralności grafu sprawy: sieroce krawędzie,
        duplikaty węzłów/krawędzi, złe typy/relacje, cykle w relacjach wynika_z,
        węzły bez pewności. {ok, problemy} — ok=False tylko przy problemach wagi
        'blad'. Lokalizacja: przez `teczka_sprawy` albo `id_sprawy`."""
        try:
            return _akta_rozwiazana(teczka_sprawy, sygnatura, id_sprawy=id_sprawy).graf_waliduj()
        except BladAkt as e:
            raise _mapuj_blad_akt(e)

    @narz(tryb="RO")
    def graf_sprzecznosci(teczka_sprawy: str = "", sygnatura: str = "", id_sprawy: str = "") -> dict:
        """Węzły konfliktowe (ta sama strona jednocześnie wzmacnia i podważa
        tezę) oraz jawne wykluczenia. Lokalizacja: przez `teczka_sprawy` albo
        `id_sprawy`."""
        try:
            graf = _akta_rozwiazana(teczka_sprawy, sygnatura,
                                    id_sprawy=id_sprawy)._wczytaj_stan().get("graf", {})
        except BladAkt as e:
            raise _mapuj_blad_akt(e)
        return {"sprzecznosci": _graf.sprzecznosci(graf)}

    @narz(tryb="RO")
    def graf_najslabszy_skladnik(teczka_sprawy: str = "", sygnatura: str = "",
                                 id_sprawy: str = "") -> dict:
        """Węzeł o najniższej pewności spośród uczestniczących w argumentacji.
        Lokalizacja: przez `teczka_sprawy` albo `id_sprawy`."""
        try:
            graf = _akta_rozwiazana(teczka_sprawy, sygnatura,
                                    id_sprawy=id_sprawy)._wczytaj_stan().get("graf", {})
        except BladAkt as e:
            raise _mapuj_blad_akt(e)
        return {"najslabszy_skladnik": _graf.najslabszy_skladnik(graf)}

    @narz(tryb="RO")
    def graf_najsilniejsza_linia(teczka_sprawy: str = "", sygnatura: str = "", limit: int = 3,
                                 id_sprawy: str = "") -> dict:
        """Najsilniejsze łańcuchy argumentacji fakt→…→skutek (ocena = najsłabsze
        składnik + wartość oczekiwana; jawne składowe dla zatwierdzenia wiodącej
        linii). Lokalizacja: przez `teczka_sprawy` albo `id_sprawy`."""
        try:
            graf = _akta_rozwiazana(teczka_sprawy, sygnatura,
                                    id_sprawy=id_sprawy)._wczytaj_stan().get("graf", {})
        except BladAkt as e:
            raise _mapuj_blad_akt(e)
        return {"linie": _graf.najsilniejsza_linia(graf, limit)}

    @narz(tryb="RO")
    def graf_normy_przecinajace(teczka_sprawy: str = "", sygnatura: str = "",
                                id_sprawy: str = "") -> dict:
        """Normy i orzeczenia przecinające drogę strony przeciwnej
        (podważające/wykluczające jej tezy i fakty). Lokalizacja: przez
        `teczka_sprawy` albo `id_sprawy`."""
        try:
            graf = _akta_rozwiazana(teczka_sprawy, sygnatura,
                                    id_sprawy=id_sprawy)._wczytaj_stan().get("graf", {})
        except BladAkt as e:
            raise _mapuj_blad_akt(e)
        return {"normy_przecinajace": _graf.normy_przecinajace(graf)}

    # ── księgi ogólnokancelaryjne ──
    @narz(tryb="RW")
    def repertorium_wpisz(sygnatura: str, strony: list | None = None, przedmiot: str = "",
                          organ: str = "", data_wszczecia: str = "",
                          szczegoly: dict | None = None, id_sprawy: str = "") -> dict:
        """Wpisuje sygnaturę do Repertorium (przy dekretacji nowej sprawy).
        `strony` służą powiązaniom podmiotowym, `przedmiot` — przedmiotowym.
        Opcjonalny `id_sprawy` wiąże wpis ze stałym identyfikatorem sprawy."""
        try:
            return Repertorium().wpisz_sprawe(
                sygnatura, strony=strony, przedmiot=przedmiot, organ=organ,
                data_wszczecia=data_wszczecia, szczegoly=szczegoly, id_sprawy=id_sprawy)
        except ValueError as e:
            raise BladNarzedzia("REPERTORIUM_WEJSCIE_NIEPOPRAWNE", str(e))

    @narz(tryb="RW")
    def dziennik_korespondencji_wpisz(kierunek: str, sygnatura: str = "",
                                      nadawca_adresat: str = "", data_dokumentu: str = "",
                                      numer_rejestracyjny: str = "", wynik_dekretacji: str = "",
                                      szczegoly: dict | None = None) -> dict:
        """Wpis zupełny do Dziennika Korespondencji: kierunek
        (przychodzaca/wychodzaca), oznaczenie sprawy i wynik dekretacji."""
        try:
            return DziennikKorespondencji().wpisz(
                kierunek=kierunek, sygnatura=sygnatura, nadawca_adresat=nadawca_adresat,
                data_dokumentu=data_dokumentu, numer_rejestracyjny=numer_rejestracyjny,
                wynik_dekretacji=wynik_dekretacji, szczegoly=szczegoly)
        except ValueError as e:
            raise BladNarzedzia("DZIENNIK_WEJSCIE_NIEPOPRAWNE", str(e))
