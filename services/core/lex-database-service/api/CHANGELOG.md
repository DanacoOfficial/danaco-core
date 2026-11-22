---
name: changelog-danaco-lex-api
description: Historia zmian kontraktu i zachowania API LEX (api_lex.py, server_version DanacoLexAPI/x.y)
product: Danaco Core CRS
version: v1.0.0
date: 05.09.2026
mark: Danaco Core CRS
---
<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->

# CHANGELOG — API LEX (`/srv/danaco/30-api-wyszukiwania/api_lex.py`)

Wersja API = `Obsluga.server_version` (`DanacoLexAPI/x.y`) i pole `wersja` w `GET /zdrowie`.
Kopie sprzed każdej zmiany: `api_lex.py.bak-konsolidacja-20260905`, `api_lex.py.bak-naprawy-20260905`.
Protokoły: `/srv/danaco/konsolidacja-lex/protokol.log`, `/srv/danaco/konsolidacja-lex/naprawy/etap{1,2,4}.md`.

## [1.6] — 05.09.2026 — audyt bazy, etap 3 (trafność: indeks górny, ranking rangą sądu, router, „nie znaleziono")
Silnik `lex_query.py` za trzema flagami (`DANACO_LEX_INDEKS_GORNY`, `DANACO_LEX_RANKING_RANGA`, `DANACO_LEX_ROUTER_V2`;
domyślnie 1; klucze `lex_konfig`: `indeks_gorny.wlaczony`, `ranking.ranga`, `router.v2`). Stare pola zachowane, nowe dopisane.
### Dodane
- Rekord przepisu: `numer_kanon` („385^1"), `numer_druk` („385¹"), `oznaczenie_druk` („art. 385¹ KC"); `jednostka` i `cytat`
  z indeksem górnym („art. 385¹ Kodeksu cywilnego"). Wejście `jednostka`/fraza rozumie `385¹`, `385^1`, `385(1)`, `385_1`,
  `385[1]`, „385 z indeksem 1" i zapis spłaszczony `3851` (rozstrzyga pozycja w akcie: `/artykul KC 221` = art. 221, nie 22¹).
- `POST /szukaj`, `/szukaj_pakiet`, `/pakiet`: pole `znaleziono` (bool); sygnatura (także TK „K 1/20") rozpoznawana w każdym
  zakresie — trafienie na 1. miejscu (`trasa: klucz-sygnatura`), sygnatura spoza bazy → `znaleziono: false` + `powod`
  i puste listy zamiast pakietu z przypadkowych trafień; „art. N" z pełną nazwą aktu („kodeks pracy art. 52",
  „art. 52 § 1 pkt 1 kodeksu pracy") → `trasa: klucz-przepis`; przepis spoza aktu → `znaleziono: false` + `powod`.
- `POST /szukaj zakres=linie` → `200` z listą (`typ: linia`) — dawniej `400`.
- Orzecznictwo do przepisu (`/pakiet`, trasa klucz-przepis, `/szukaj_pakiet`): kolejność wg rangi sądu
  (SN > NSA > TK/TSUE > SA > WSA/SO > KIO/SR …) i daty malejąco, bez orzeczeń z `duplikat_danaco_id` i powtórzeń
  (sygnatura, data); nowe pole `ranga_sadu`; tabela pomocnicza `orzeczenia_ranga` (art. 98 k.p.c. 21–25 s → < 1 s).
### Zmienione
- `server_version` → `DanacoLexAPI/1.6`.

## [1.4] — 05.09.2026 06:41 UTC — naprawy po audycie, etap 4 (odporność, porządek)
### Dodane
- Sufit równoczesnych żądań `DANACO_LEX_MAKS_WATKOW` (domyślnie 64): powyżej → `503` + `Retry-After: 5`
  bez uwierzytelniania i bez czytania ciała; `/zdrowie` nie liczone; licznik 503 z powodem `watki`.
- Limit czasu gniazda `DANACO_LEX_GNIAZDO_S` (60 s) na odczyt nagłówków/ciała i zapis odpowiedzi.
- Drugi token tylko-odczyt `DANACO_LEX_TOKEN_ODCZYT` (wszystkie trasy poza `POST /subskrypcje` → `403`);
  klienci (lex-web, 3 mosty) używają `.env-odczyt`.
- Słownik aliasów aktów odświeżany po `DANACO_LEX_ALIASY_TTL_S` (3600 s) — nowe akty z importu widoczne bez restartu;
  `try` wyłącznie wokół `akty_aliasy`, błąd odczytu `akty` idzie w górę (500).
- `/zdrowie`: pola `watki_aktywne`, `watki_maks`, `token_odczyt`, `slownik_wiek_s`.
- Trasy lekkie (`/artykul`, `/komentarz`, `/aktualnosc`, `/eksport`, `/orzeczenie`, `/prowenancja`) nie przechodzą
  przez bramkę ani rozgrzewkę (szybka ścieżka e-kancelarii; 4.1).
### Zmienione (kontrakt)
- `POST /szukaj`: jedna tabela zakresów z `lex_wspolne.ZAKRESY` (`typ_zakresu`); nieznany `zakres` → `400`
  (dawniej `200` z `_blad: nieznany typ`); `zakres=linie` → `400` z podpowiedzią użycia `/szukaj_pakiet` z `typy: ["linie"]`.
- Jedna normalizacja aktu (`artykul_z_normalizacja`): postać kanoniczna, przy chybieniu oznaczenie klienta.
- Usunięte słowniki `ZAKRES_NA_TYP`, `_TYPY_PAKIETU` (zastąpione przez `lex_wspolne`).

## [1.3] — 05.09.2026 06:23 UTC — naprawy po audycie, etap 2 (szybkość)
### Dodane
- `POST /szukaj_pakiet`: pole `typy` — lista sekcji (`przepisy/orzecznictwo/komentarze/linie`, także `orzeczenia/artykuly`
  lub nazwy typów silnika) albo tekst po przecinku; brak/`null`/`[]` = wszystkie; zły typ, > 8 pozycji, nieznana nazwa → `400`.
  Sekcje pominięte wracają jako `[]` — kształt pakietu bez zmian.
### Poza API (silnik, ta sama wersja wdrożenia)
- `lex_query.py`: stop-słowa (tokeny ≤ 2 znaków) poza warstwą dokładną FTS; `szukaj_pakiet(typy=…)`.
- `lex_hybryda.py`: deduplikacja dokumentów na numpy; magazyn int8 typów rzadkich zrzucany do `magazyn_maly.npz`
  (start lex-api 80–90 s → ~10 s z ważnego zrzutu); drop-in `MALLOC_ARENA_MAX=2`.

## [1.2] — 05.09.2026 03:51 UTC — naprawy po audycie, etap 1 (widoczność, bezpieczeństwo)
### Dodane
- `GET /zdrowie` (token, bez bazy i nawigatora, < 50 ms): `gotowy`, `nawigator_gotowy`, `rozgrzewka_trwa`,
  `rozgrzewka_s`, `czas_pracy_s`, `fd`, `watki`, `wersja`, `bramka_wolne`, `stan_bufor_wiek_s`, liczniki 503/400/413/500/zerwane.
- Rozgrzewka: trasy ciężkie odpowiadają `503` + `Retry-After: 60` zamiast wisieć na ryglu.
- Bufor `GET /stan` (TTL 1 h) — koniec skanów 94 GB przy każdym wywołaniu po restarcie (2.4a).
### Zmienione (kontrakt)
- Kody HTTP rozdzielone: `400` dla złego JSON/typu/braku pola/nie-dict (`BladWejscia`), `404` tylko nieznana
  ścieżka (`NieznanaSciezka`), komunikaty bez tekstu wyjątku.
- Sufit `Content-Length` `DANACO_LEX_MAKS_CIALO_B` (64 KB) → `413`; `try` wokół `int()`; limity długości pól:
  `zapytanie` 2000, `sygnatura` 200, `akt` 100, `jednostka` 50.
- `BrokenPipe`/`ConnectionReset` tylko w dzienniku (bez śladu stosu).
- Jednostka `danaco-lex-api.service` w `/etc` z właścicielem `root:root`.

## [1.1] — 05.09.2026 01:52–02:33 UTC — konsolidacja LEX (jeden proces z indeksem)
### Dodane
- lex-api jedyny proces trzymający indeks (faiss + magazyn wektorów + ONNX); lex-web i 3 mosty MCP = cienkie klienty
  (`klient_lex_api.KlientLexApi`, `EnvironmentFile .env`, `After=danaco-lex-api`).
- Trasy dla cienkich klientów: `POST /szukaj_pakiet` (komplet limitów), `POST /orzeczenie` (sygnatura|id, stronicowanie).
- Bramka współbieżności tras ciężkich: `DANACO_LEX_ROWNOLEGLE` (4), `503` po `DANACO_LEX_BRAMKA_CZEKAJ_S` (30 s).
- Nagłówek modułu z listą klientów; `kopia.sh` obejmuje lex-api, lex-web, silnik i jednostki.
### Naprawione
- Wyciek deskryptorów: połączenie SQLite wątku żądania zamykane w `Obsluga.finish()` (fd stałe: 5 po 50 żądaniach).
- Słownik aliasów aktów budowany krótkim połączeniem.
- Silnik: `lex_hybryda.py` int8 + `einsum` (etap 5 konsolidacji; zloty 0 regresji, 0 różnic list).

## 1.7a — 05.09.2026 10:40 UTC (szturm, kategoria 11: dziedzina, okno filtra, strona dokumentacji)
Domknięcie etapu 5 bez zmiany numeru kontraktu (`wersja_kontraktu` zostaje `1.7` — pole jest
odczytywane przez klientów i przez `zloty_test`; zmiany są wyłącznie dopisujące).
### Dodane
- Filtr `dziedzina` w `/szukaj`, `/orzecznictwo` i `/szukaj_pakiet` (kolumna `orzeczenia.dziedzina`):
  tekst albo lista, porównanie po postaci ujednoliconej — bez ogonków, bez wielkości liter, spacja
  i podkreślenie równoważne myślnikowi, plus aliasy naturalne („prawo pracy" → `pracy`,
  „Ubezpieczeń" → `ubezpieczen`, „podatki" → `podatkowe`). Kolumna jest w bazie wypełniona
  wybiórczo, więc rekord bez dziedziny **nie przechodzi** tego filtru — zapisane w `/openapi`
  i na stronie `/dokumentacja`. Pole `dziedzina` dochodzi też do metryki uzupełnianej z bazy.
- `GET /dokumentacja` — krótka strona HTML budowana **z** `opis_openapi()` (nie może się z nim
  rozjechać: nowa trasa albo nowy filtr pojawia się na niej sam), bez zewnętrznych zasobów,
  z nagłówkiem `Content-Security-Policy: default-src 'none'`. `/openapi` i `/openapi.json`
  bez zmian — nadal JSON. Trasa `/dokumentacja` dopisana do `paths` specyfikacji (18 tras).
### Zmienione
- Okno kandydatów przy aktywnym filtrze: ×3 (sufit 200) → **×8 (sufit 300)**; do przestawienia
  zmiennymi `DANACO_LEX_NADMIAR` i `DANACO_LEX_MAKS_KANDYDATOW`. Powód: ×3 dawało przy
  `liczba: 3` okno 9 kandydatów i **0 dopasowań** dla `sad_typ: "SN"` mimo pełnej bazy orzeczeń SN.
  Pomiar kosztu okna na produkcji (`/szukaj`, zakres orzeczenie): limit 10 → 0,84 s, 30 → 0,19 s,
  60 → 0,24 s, 100 → 0,18 s — koszt jest płaski, więc szersze okno nic nie kosztuje.
  Po zmianie to samo zapytanie zwraca 3 z 5 dopasowanych w oknie 24.
### Kontrakt
- Bez pól filtrów odpowiedzi `/szukaj` i `/szukaj_pakiet` mają dokładnie klucze sprzed zmiany
  (sprawdzone na stagingu 127.0.0.1:8762). `okno()` bez aktywnego filtru zwraca `limit` — ścieżka
  bez filtrów jest bit w bit ta sama, więc poszerzenie okna nie dotyka zwykłego wyszukiwania.

## 1.7 — 05.09.2026 (etap 5 audytu bazy: filtry, przypis, opis kontraktu, brzmienie na dzień)
### Dodane
- Filtry orzecznictwa w `/szukaj`, `/orzecznictwo` i `/szukaj_pakiet`: `sad_typ`, `rodzaj`
  (postać ujednolicona — `"wyrok"` łapie także wariant `wyrok SN`), `rok_od`/`rok_do`
  (aliasy `data_od`/`data_do` w postaci RRRR-MM-DD) oraz stronicowanie `od`. Odsiew jest
  wykonywany PO fuzji, w warstwie API — silnik `lex_query.py` pozostał nietknięty; przy
  aktywnym filtrze okno kandydatów rośnie ×3 (sufit 200).
- Pole `przypis` — gotowa postać do cytowania — przy orzeczeniach („Uchwała Sądu Najwyższego
  z 13 maja 2022 r., sygn. III CZP 46/22”) i przepisach („art. 118 Kodeksu cywilnego
  (Dz.U. 1964 nr 16 poz. 93)”, pełna nazwa aktu przez `lex_nazwy`).
- Bloki `filtry` i `stronicowanie` w odpowiedzi — wyłącznie gdy filtr podano.
- `GET /openapi` (także `/openapi.json`, `/dokumentacja`) — OpenAPI 3.1, 17 tras, bez dotykania
  bazy (odpowiada również w czasie rozgrzewki). Kopia statyczna: `openapi.json`.
- `/aktualnosc`: przy podanym polu `data` (i jednostce) odpowiedź niesie blok `brzmienie_na_dzien`
  z `lex_wersje.brzmienie_na_dzien` — typy tekstu U/T/O/H, przedział obowiązywania, ELI źródła.
  Import modułu jest leniwy: nie dokłada nic do rozgrzewki, a jego brak nie wywraca procesu.
- `wersja_kontraktu` w `/stan`.
### Zmienione
- Podgląd buforów warstwy znaczeniowej w `/stan` ma budżet 0,5 s zamiast 2 s (rygiel zasobów
  jest zajęty niemal stale, więc pełne 2 s były płacone przy każdym wywołaniu).
### Kontrakt
- Wyłącznie DOPISYWANIE: bez pól filtrów i bez `data` odpowiedzi mają kształt sprzed zmiany.
  Bramka: `zloty_test.py --porownaj zloty-po-int8b.json` = 0 regresji;
  `testy-kontraktu/test_api_etap5.py` = 21 zdanych / 0 oblanych.

Danaco Core CRS v1.0.0 / © Danaco Holding Group
