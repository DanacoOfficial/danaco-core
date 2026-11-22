<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Wykaz zmian

Format według Keep a Changelog. Wersjonowanie semantyczne (główna.podrzędna.poprawkowa).

## [Nieopublikowane]

### Zmienione (usunięcie metafor z identyfikatorów kodu — decyzja Prowadzącego 08.07.2026)
Pełne usunięcie określeń metaforycznych ze strefy kodu (identyfikatory, nazwy plików, klucze danych, dokumentacja), aby nie przenosiły się do okna rozmowy. Zamiany na nazwy formalne i dosłowne:
- `koperta` → `odpowiedz` (moduł/klasa/funkcja; 6 plików `koperta.py`/`_koperta.py` → `odpowiedz.py`/`_odpowiedz.py`, korekta importów);
- `silnik` → `wykonanie` (kontrole) i `ocena_niewiarygodnosci` (korelacje; funkcja `ocena`); proza → `moduł` / `program składu`;
- `ogniwo` → `składnik` (funkcja, narzędzie **`graf_najslabsze_ogniwo` → `graf_najslabszy_skladnik`**, klucze zwrotu, stałe progów);
- `kotwica` → `podstawa` (funkcja `_elementy_podstawy`, teksty dokumentów, klucze i stałe);
- `portfel` → `wykaz spraw powiązanych`; `korzeń` → `katalog_glowny` / `log_glowny`.
- Druga fala (audyt słownikowy silników): `lex_wzmocnij` → **`lex_orzecznictwo`** (metoda `wzmocnij` → `orzecznictwo_powolujace`); `mapa_dowodowa` → `wykaz_dowodow`; `sila`/`sila_wstepna`/`model_sily` → `ocena`/`ocena_wstepna`/`model_oceny`; „siła orzecznictwa" → **`ranga`** (moc precedensowa); wartości niewiarygodności `druzgocaca|kluczowa|prosta` → `rozstrzygajaca|istotna|podstawowa`; `_KORZEN` → `_KATALOG_GLOWNY`; kody błędów `BRAK_SILNIKA_SKLADU`/`KORELACJE_SILNIK_BLAD` → `BRAK_PROGRAMU_SKLADU`/`KORELACJE_OCENA_BLAD`.
- Usunięto aliasy-żargon w kluczach danych generatora: `armata`, `cios`, `brief`, `draft` (pozostają kanoniczne `argument_rozstrzygajacy`, `podwazenie`, `konspekt`); komentarze: „most argumentacyjny" → „spójność argumentacji", „wrapper" → „nakładka", „flagujemy" → „oznaczamy".
- **Naprawa regresji**: `agents/referent-sprawozdawca.md` wskazywał nieistniejące `graf_najslabsze_ogniwo` (pozostałość po zmianie nazwy narzędzia) → `graf_najslabszy_skladnik`; allowlista 44 narzędzi bez widm.
- Nietknięte: listy słów zakazanych w detektorze żargonu (`most`, `bramka`, `gate`…) — to dane strażnika, nie nazwy w użyciu; oraz terminy kanonu `graf`, `tor`, `linia`.
- Weryfikacja: selftest = 66 narzędzi OK; `pytest tests/` = 121 passed, 1 skipped, 1 xfailed (bez regresji).

### Naprawiono (nakaz naprawy — audyt zgodności 08.07.2026)
- **pkt 2** — skills/danaco-sad/SKILL.md: usunięto rodzinę słowotwórczą rdzenia „uderz-" (21 wystąpień, w tym dwa tytuły rozdziałów 13 i 17); zamiana na terminy kanonu „podważenie / podważać / wskazać podważeniem / kierunek podważenia". Weryfikacja: liczba „uderz" = 0.
- **pkt 4** — skills/danaco-argument/SKILL.md: usunięto rodzinę słowotwórczą rdzenia „atak-" (4 wiersze: 131, 285, 363, 409); zamiana na „wskazać / wskazywać podważeniem". Weryfikacja: liczba „atak" = 0.
- **pkt 3** — STAN-BUDOWY.md wiersz 12: „21 modułów" → „24 katalogi skilli" (zgodnie z wierszem 110).
- **pkt 5a** — docs/tryby-wdrozenia.md: usunięto generyczne „operatora" (kolizja z zastrzeżonym pojęciem „Operator"); przeredagowano na „bez zatwierdzania każdego kroku przez człowieka".
- **pkt 5b** — STAN-BUDOWY.md: „oś czasu" → „chronologia zdarzeń".
- **pkt 5c** — SECURITY.md: „danych syntetycznych" → „danych fikcyjnych (próbnych), niepochodzących z rzeczywistych akt".
- **pkt 5d** — słowo „rygor" (33 wystąpienia): pozostawione bez zmian decyzją Prowadzącego. Wszystkie wystąpienia to terminologia prawnicza (dosłowne brzmienie art. 130 § 1 k.p.c. „pod rygorem zwrotu pisma", „rygory koncentracji materiału procesowego", „pod rygorem prekluzji"), nie żargon nazwy trybu. Pozycja audytu zamknięta jako niezasadna.
- **pkt 6** — skills/danaco-redakcja/SKILL.md wiersz 131: „zwalcza żądanie strony przeciwnej" → „kwestionuje żądanie strony przeciwnej" (decyzja Prowadzącego).

### Dodane (Faza 1 — struktura i fundament nazewnictwa)
- Manifest wtyczki (`.claude-plugin/plugin.json`), nazwa `danaco-core-lexai-pro`, wersja 0.1.0.
- Struktura folderów: `agents/`, `skills/`, `hooks/`, `szablony/`, `docs/architektura/`, `tests/`.
- Kanon architektury merytorycznej 3.0 umieszczony jako jedyne źródło prawdy: `docs/architektura/danaco-architektura-merytoryczna.md`.
- Definicje ról: `agents/starszy-referent.md` (wątek główny), `agents/referent-sprawozdawca.md` (wątek powołany) — z Zasadą nadrzędną w brzmieniu kanonicznym.
- Tabela odpowiedniości nazw i oznaczeń technicznych (`docs/tabela-nazw-technicznych.md`) — jedyne miejsce odwzorowania między strefą kodu a strefą treści.
- `.gitignore` chroniący akta spraw, dane poufne, sekrety i bazę DANACO LEX przed umieszczeniem w repozytorium.
- README, LICENCJA, SECURITY.

### Do wykonania (kolejne fazy)
- Faza 2 — serwer narzędziowy MCP + baza DANACO LEX (port modułu z generacji 29.06, zdjęcie żargonu, przemianowanie narzędzi).
- Faza 3 — procedury zdarzeniowe (nieusuwalność rejestrów), wykaz narzędzi per rola.
- Faza 4 — moduły czynności (24 katalogi skilli: 8 procesowych + 15 incydentalnych + 1 skill roli) odwzorowujące czynności architektury merytorycznej 3.0.
- Faza 5 — weryfikacja: złoty test pełnego toku, kontrola słownikowa, kryteria zgodności implementacji.
