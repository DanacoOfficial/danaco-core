# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
serwer.wspolne.progi — jedno źródło prawdy dla progów liczbowych
================================================================

Progi wymuszane przez warstwę narzędzi MUSZĄ pochodzić z tego samego miejsca,
co progi egzekwowane przez kontrole obligatoryjne. Wcześniej każda czynność
trzymała własne literały, co groziło rozjazdem względem kontroli. Tutaj
definiujemy progi raz; kontrakty czynności i kontrole konsumują te same stałe.
Zmiana progu = zmiana w jednym pliku.

NAZEWNICTWO: trzy poziomy staranności analizy prawnej (dawniej „rygory")
oznaczają głębokość badania i minimalną liczbę wywołań kolekcji źródeł prawa:
  • podstawowy  — bieżący tok pierwszej instancji,
  • wzmozony    — środki zaskarżenia, sprawy o podwyższonej staranności,
  • kasacyjny   — ścieżka Sądu Najwyższego / skarga kasacyjna (najwyższa głębia).
"""
from __future__ import annotations

# Trzy poziomy staranności — nazwy kanoniczne używane w kluczach progów.
POZIOMY_STARANNOSCI = ("podstawowy", "wzmozony", "kasacyjny")

# ── Czynność dekonstrukcyjna (rozbiór stanowiska) — sześć wymiarów ────────────
DEKONSTRUKCJA = {
    "min_znalezisk_per_wymiar": 3,
    "min_znalezisk_lacznie": 18,   # 6 wymiarów × 3
    "liczba_wymiarow": 6,
}

# ── Nawigacja kolekcji źródeł prawa — minimalne wywołania per poziom staranności ─
# Kolejność metod: pokaz_artykul / orzecznictwo_powolujace / znajdz_linie / pokaz_komentarz
LEX_PER_STARANNOSC = {
    "podstawowy": {"pokaz_artykul": 3,  "orzecznictwo_powolujace": 5,  "znajdz_linie": 1, "pokaz_komentarz": 0},
    "wzmozony":   {"pokaz_artykul": 5,  "orzecznictwo_powolujace": 10, "znajdz_linie": 3, "pokaz_komentarz": 2},
    "kasacyjny":  {"pokaz_artykul": 10, "orzecznictwo_powolujace": 20, "znajdz_linie": 5, "pokaz_komentarz": 4},
}

# ── Inwentaryzacja akt — minimalny zakres ustaleń ────────────────────────────
KONSTRUKCJA = {
    "min_faktow_zidentyfikowanych": 30,
    "min_dowodow_powiazanych": 15,
    "min_korelacji_miedzy_dokumentami": 5,
}

# ── Subsumpcja klasyczna ─────────────────────────────────────────────────────
SUBSUMPCJA_KLASYCZNA = {
    "min_elementow_podstawy": 5,        # norma + próg uznania + fakt + dowód + skutek
    "min_wariantow_linii": 3,          # warianty A/B/C zasadniczej linii procesowej
    "min_kandydatow_argumentu_rozstrzygajacego": 1,
}

# ── Subsumpcja twórcza — sześć wymiarów argumentacji nieoczywistej ────────────
SUBSUMPCJA_TWORCZA = {
    "min_propozycji_per_wymiar": 2,
    "min_propozycji_lacznie": 12,       # poziom podstawowy / wzmozony
    "min_propozycji_kasacyjny": 20,     # poziom kasacyjny
    "liczba_wymiarow": 6,
}

# ── Kontrargumentacja — macierz kontrargumentów ──────────────────────────────
KONTRARGUMENTACJA = {
    "min_kontrargumentow": 6,           # 6 wymiarów rozbioru
    "min_pozycji_macierzy_ryzyka": 3,
}

# ── Selekcja pozycji decydujących — liczba to PODŁOGA, kryterium jest TRAFNOŚĆ ──
# Liczby zostają jako podłoga przeciw lenistwu, ale przejście wymaga wskazania
# tych nielicznych pozycji, które realnie zmieniają wynik — z uzasadnieniem
# każdej i uzasadnieniem, czemu reszta to rezerwa.
SELEKCJA = {
    "min_decydujacych": 2,                  # wskaż ≥ 2 pozycje realnie zmieniające wynik
    "min_uzasadnienie_decyzji_znakow": 40,  # każda z uzasadnieniem (czemu zmienia wynik)
}

# ── Konspekt pisma — elementy konstytutywne ──────────────────────────────────
KONSPEKT = {
    "liczba_elementow_konstytutywnych": 11,
}

# ── Kontrole obligatoryjne — liczba i warunek dopuszczenia ───────────────────
# Kanon 5.2: jedenaście nazwanych kontroli (bez numerków). Dopuszczenie do
# wydania jest fail-closed: żadna kontrola krytyczna/blokująca nie może mieć
# wyniku negatywnego ani zostać przemilczana.
KONTROLE_OBLIGATORYJNE = {
    "liczba_kontroli": 11,
    "wymagany_wynik_pozytywny_dla_dopuszczenia": 11,
}

# ── Diagnostyka subsumpcji/argumentacji — siedem warstw ──────────────────────
DIAGNOSTYKA = {
    "min_faktow_rekonstrukcja": 30,
    "min_norm_oczywistych_per_teza": 5,
    "min_norm_nieoczywistych_per_teza": 3,
    "min_kontrargumentow_per_teza": 3,
    "max_kandydatow_argumentu_glownego": 2,   # 1–2 głównych argumentów rozstrzygających
    "min_kandydatow_argumentu_glownego": 1,
}

# ── Selekcja argumentu rozstrzygającego: ocena ścieżki grafu sprawy ───────────
# Siła łączy dwa sygnały (nie średnią pewności węzłów):
#   ocena = waga_min · min_skladnika  +  waga_ev · wartość_oczekiwana
#   • min_skladnika           = MINIMUM pewności na ścieżce (najsłabszy składnik) — podłoga
#                            odporności: łańcuch z jednym fatalnym składnikiem nie wygrywa „średnią";
#   • wartość_oczekiwana   = pułap (MAX pewności) × prawdopodobieństwo (średnia geometryczna
#                            pewności — nie karze długości łańcucha jak iloczyn).
# Wagi sumują się do 1.0; wartość oczekiwana waży więcej niż podłoga, by upside realnie ważył.
ARGUMENT_ROZSTRZYGAJACY_SELEKCJA = {
    "waga_min_skladnika": 0.4,             # udział najsłabszego składnika (odporność)
    "waga_wartosc_oczekiwana": 0.6,     # udział wartości oczekiwanej (upside)
}

# ── Progi merytoryczne kontroli jakości pisma ────────────────────────────────
# Literały przeniesione z kontroli, by nie dryfowały względem dokumentacji.
KONTROLA_MIN_ZNAKOW_UZASADNIENIA_WPLYWU = 100  # zarzut: uzasadnienie wpływu < N znaków = brak
KONTROLA_LIMIT_LISTOWANYCH_NARUSZEN_STYLU = 20  # ile naruszeń lintera trafia do uwag raportu
KONTROLA_PROG_PEWNOSCI_SKLADNIKA = 0.3             # najsłabszy składnik grafu poniżej progu = uwaga
KONTROLA_PROG_PODOBIENSTWA_CYTATU = 0.3         # podobieństwo teza↔orzeczenie poniżej = „naciągany"

# ── Koszty i opłaty sądowe (cywilne) ─────────────────────────────────────────
# Podstawa: Ustawa o kosztach sądowych w sprawach cywilnych (KSC).
OPLATA_STOSUNKOWA_ULAMEK = 0.05        # 5% wartości przedmiotu sporu (art. 13 KSC; apelacja/kasacja art. 18 KSC)
OPLATA_ZAZALENIE_ULAMEK = 0.01         # 1% wartości = 1/5 wpisu od pozwu (art. 19 ust. 3 KSC)
OPLATA_STOSUNKOWA_MIN_PLN = 30         # minimum opłaty stosunkowej (art. 13 KSC)
OPLATA_STOSUNKOWA_MAX_PLN = 100_000    # maksimum opłaty stosunkowej (art. 13 ust. 2 u.k.s.c.)
# UWAGA: tabela opłat stałych (art. 13 ust. 1 u.k.s.c.) NIE jest tu powielana —
# domena kosztów korzysta z niej w serwer/narzedzia/koszty/konfiguracja.py.
# Przy ewentualnym scaleniu progów należy tabelę opłat stałych przenieść tutaj.
OPLATA_ZAZALENIE_MAX_PLN = 40_000      # maksimum opłaty od zażalenia cywilnego (art. 19 ust. 3 KSC)
# Heurystyka zwolnienia od kosztów (art. 102 ust. 1 KSC / art. 246 PPSA):
ZWOLNIENIE_PROG_PROCENT_DOCHODU = 50   # koszty sprawy > N% dochodu miesięcznego = przesłanka
MINIMUM_SOCJALNE_PLN_OSOBA = 1500      # próg minimum socjalnego/osobę (heurystyka — weryfikować aktualność)

# ── Opłaty komornicze ────────────────────────────────────────────────────────
# Podstawa: Ustawa z 28.02.2018 o kosztach komorniczych (u.k.k.).
KOMORNIK_OPLATA_ULAMEK = 0.10          # opłata stosunkowa od egzekucji świadczeń pieniężnych (art. 27 ust. 1 u.k.k.)
KOMORNIK_OPLATA_MIN_PLN = 200          # minimum opłaty (art. 27 ust. 1 u.k.k.)
KOMORNIK_OPLATA_MAX_PLN = 50_000       # maksimum opłaty (art. 27 ust. 1 u.k.k.)

# ── Terminy — próg operacyjny ostrzeżenia ────────────────────────────────────
# Długości terminów ustawowych pozostają w tabeli TERMINY_USTAWOWE (rodzina
# narzędzi terminów) — tu wyłącznie luźny próg operacyjny.
TERMINY_PROG_OSTRZEZENIA_DNI = 3  # pozostało ≤ N dni → ostrzeżenie o bliskim upływie terminu

# ── Kontrola jakości pisma — wspólne progi redakcyjne ────────────────────────
PISMO_LINT = {
    "min_odwolan_do_rol_stron": 3,   # odwołań do ról stron < N → uzasadnienie zbyt abstrakcyjne
    "max_zdan_warunkowych": 3,       # zdań warunkowych > N → błąd warunkowości
    "max_linii_wypunktowanych": 3,   # linii wypunktowanych > N → zakaz wypunktowania w uzasadnieniu
    "min_linii_pisma": 15,           # poniżej → pismo zbyt krótkie
}

# ── Nawrót do wzmocnienia linii po sądzie próbnym ────────────────────────────
# Kanon 5.6: przy stanowisku nieutrzymanym bieg wraca do czynności budującej
# linię, celem wzmocnienia; nie więcej niż trzy posiedzenia. Po wyczerpaniu
# limitu bieg staje twardo i czeka na rozstrzygnięcie Starszego Referenta —
# zamiast przelatywać dalej.
SAD_PROBNY = {
    "max_posiedzen": 3,              # nie więcej niż trzy posiedzenia sądu próbnego
    "prog_utrzymania_stanowiska": 0.75,  # próg przekonania (siedemdziesiąt pięć procent)
}

# ── Rejestr Sprawy — dziennik (nieusuwalność wpisów) ─────────────────────────
# Rotacja zgodna z doktryną nieusuwalności — po przekroczeniu progu bieżący plik
# jest przemianowywany na archiwum (nic nie jest usuwane), a nowy plik otwiera
# wpis archiwizacyjny z sumą SHA-256 archiwum.
DZIENNIK_PROG_ARCHIWIZACJI_BAJTOW = 50 * 1024 * 1024  # 50 MB
