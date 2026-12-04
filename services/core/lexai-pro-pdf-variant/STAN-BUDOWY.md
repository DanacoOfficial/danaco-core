<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Stan budowy DANACO CORE LEXAI PRO

Plik statusu prowadzony na bieżąco. Podstawowe info: co i jak jest wykonane. Legenda: ✅ gotowe · 🔨 w toku · ⬜ do zrobienia. Realizacja: **kod** (moduły/generatory/powiązania) · **proza** (opracowania pisarza).

Konwencja commitów: `[kod] ...` (moduły, generatory, powiązania) · `[proza] ...` (opracowania). Kanon: `docs/architektura/danaco-architektura-merytoryczna.md` (wersja 3.0).

## Faza 1 — struktura i fundament

| Komponent | Status | Realizacja | Uwaga |
|---|---|---|---|
| Manifest wtyczki `.claude-plugin/plugin.json` | ✅ | kod | nazwa danaco-core-lexai-pro 0.1.0 |
| Pełny katalog repozytorium | ✅ | kod | 24 katalogi skilli (8 procesowych + 15 incydentalnych + 1 skill roli) × references/scripts/assets; serwer z modułami i generatorami; szablony; testy |
| Kanon 3.0 w `docs/architektura/` | ✅ | — | jedyne źródło prawdy |
| Definicja roli Starszy Referent | ✅ | proza (wstępnie kod) | Zasada nadrzędna kanoniczna |
| Definicja roli Referent Sprawozdawca | ✅ | proza (wstępnie kod) | Zasada nadrzędna kanoniczna |
| Tabela nazw technicznych | ✅ | kod | strefa kodu ↔ strefa treści |
| `.gitignore`, README, LICENCJA, SECURITY, CHANGELOG | ✅ | kod | dane poufne poza gitem |
| Repozytorium git | 🔨 | kod | wspólne dla kodera i pisarza |

## Faza 2 — serwer narzędziowy i moduły (kod)

| Komponent | Status | Realizacja | Uwaga |
|---|---|---|---|
| Rdzeń serwera MCP (odpowiedź, rejestr, kontekst, transport) | ✅ | kod | port z generacji 29.06; odpowiedź {ok,dane,wersja,ostrzezenia}; rejestr z mechaniczną kontrolą żargonu; przełącznik stdio↔HTTP+Bearer |
| Moduł LEX — trzy wymiary wyszukiwania + prowenancja | ✅ | kod | 11 narzędzi `lex_*`; ślad zapytań, wierność przywołania, samosprawdzalność; **baza podłączona na VPS** (22 GB, 179 aktów, 801 268 orzeczeń) |
| Moduł kontroli obligatoryjnych (11 kontroli) | ✅ | kod | mechaniczna sprawdzalność; wynik pozytywny/negatywny/odstąpiony; narzędzie `kontrola_uruchom` |
| Kalkulator terminów (rachunek terminu) | ✅ | kod | 4 narzędzia `terminy_*`; reguła końca na dzień wolny/sobotę |
| Kalkulator kosztów/opłat/WPS/odsetek | ✅ | kod | 10 narzędzi `koszty_*`; stawki w konfiguracji z datą stanu prawnego |
| Moduł korelacji i grafu sprawy | ✅ | kod | graf sprawy, sprzeczności, najsłabszy składnik, sprawy powiązane |
| Przetwarzanie dokumentów (OCR, podział wpływu) | ✅ | kod | 11 narzędzi `dokument_*`; analiza PDF, rozpoznanie treści, podział wpływu wg granic pism |

## Generatory dokumentów (kod)

| Komponent | Status | Realizacja | Uwaga |
|---|---|---|---|
| Generator nagłówka opisu | ✅ | kod | nagłówek firmowy; tekst nagłówka jako wsad — proza pisarza |
| Generator stopki | ✅ | kod | sygnatura, data, numeracja stron (Strona N z M) |
| Generator metryki dokumentu | ✅ | kod | nagłówek ewidencyjny, zestawienie metryczne |
| Generator tabel (dowody, chronologia zdarzeń) | ✅ | kod | wykaz dowodów, chronologia zdarzeń, tabela metryczna |
| Generator sekcji pisma | ✅ | kod | nagłówki, akapity, listy, tezy, bloki |
| Generator pisma procesowego (skład PDF) | ✅ | kod | edytowalny DOCX (wzorzec A–I) bez identyfikacji Danaco; PDF na żądanie |
| Wspólny skład PDF na szablonie firmowym | ✅ | kod | 10 narzędzi `zloz_*`; **szablony/firmowe/oznaczenia.json do dostarczenia** |

## Faza 3 — powiązania (kod)

| Komponent | Status | Realizacja | Uwaga |
|---|---|---|---|
| Procedury zdarzeniowe (nieusuwalność rejestrów) | ✅ | kod | `hooks/ochrona_nieusuwalnosci.py` + `hooks.json`; odrzucenie zmiany/usunięcia wpisu rejestru niezależnie od narzędzia |
| Konfiguracja połączenia `.mcp.json` | ✅ | kod | domyślnie stdio przez bootstrap; wariant HTTP przez zmienne środowiskowe; bez sekretów w pliku |
| Kontrakty (generowane deklaracje delegacji) | ✅ | kod | `kontrakty/generator.py`; 27 czynności × 4 postępowania z tabel kanonu |
| Wykaz narzędzi per rola | ✅ | kod | `serwer/rdzen/uprawnienia_rol.py` + `docs/wykaz-narzedzi-per-rola.md`; **egzekwowane** frontmatterem `tools:` w `agents/referent-sprawozdawca.md` (44 narzędzia RO, bez rodzin zastrzeżonych) |

**Stan scalenia (koder):** serwer buduje się czysto — **66 narzędzi** w katalogu (rodziny: lex 11, dokument 11, koszty 10, zloz 10, graf 6, akta 5, terminy 4, rejestr 3, kontrola/korelacje/dziennik/repertorium/sprawy/srodowisko po 1), zero awarii rejestracji, `python serwer/server.py --selftest` = OK. Wszystkie nazwy narzędzi przeszły mechaniczną kontrolę zakazu żargonu w rejestrze rdzenia. Prowenancja LEX → Rejestr Sprawy wpięta kanonicznie. Do dostarczenia (poza kodem): baza `lex.db`, wsad `szablony/firmowe/oznaczenia.json`.

## Faza 4 — umiejętności (proza + kod)

Model: skill = umiejętność (nie pojedyncza czynność); czynności postępowań Pionowego/Poziomego/w Sprawie realizuje się jako warianty tych umiejętności przez powołanie.

Nazewnictwo: **proza zostaje jak w głównym opracowaniu** (poszukiwanie argumentu rozstrzygającego, sąd próbny…); **foldery skilli to krótkie identyfikatory `danaco-*`** (strefa kodu). Postępowania (Główne/Pionowe/Poziome/w Sprawie) to etapy procedowania — nie skille; moduł generuje z nich delegacje do skilli.

### Skille procesowe (8) — /skills/

Ustalenie: **żadna umiejętność procesowa nie odwołuje się do własnych skryptów** — SKILL.md steruje gotowymi narzędziami serwera MCP. Kolumna „scripts (kod)" = brak (n/d).

| Skill | SKILL.md (proza) | scripts (kod) | Czynności kanonu, które pokrywa |
|---|---|---|---|
| danaco-kancelaria | ✅ | — | rejestracja + analiza wstępna + pełna ewidencja; odczyt akt głównych, analiza zdarzenia (w Sprawie) |
| danaco-analiza-akt | ✅ | — | trzy zakresy (inwentaryzacja / wydobycie / krzyżowa); analiza orzeczenia (Pionowe) jako wariant |
| danaco-analiza-prawna | ✅ | — | analiza prawna; analiza formalna/wpływu (Poziome) jako wariant |
| danaco-analiza-lex | ✅ | — | wspólna warstwa źródeł prawa (pobieranie + prowenancja + wierność) — używana przez pozostałe skille prawne |
| danaco-argument | ✅ | — | poszukiwanie argumentu rozstrzygającego |
| danaco-strategia | ✅ | — | strategia procesowa / zaskarżenia; analiza zarzutów (Pionowe) jako wariant |
| danaco-sad | ✅ | — | sąd próbny (podważenie stanowiska) |
| danaco-redakcja | ✅ | — | konspekt + redakcja + pakiet redakcyjny |

**Skille procesowe: 8/8 złożone.**

### Skill roli (1) — /skills/

| Skill | SKILL.md (proza) | scripts (kod) | Uwaga |
|---|---|---|---|
| danaco-starszy-referent | ✅ | — | opracowanie doktrynalne roli Starszy Referent (542 wiersze, 11 rozdz.); metodyka nadzoru, zarządzenia, powołań, kontroli i przejęcia częściowego — dopełnia zwięzłą definicję agenta `agents/starszy-referent.md` |

### Skille incydentalne (15) — /skills/

**10/15 złożone; 5 czeka na prozę pisarza** (egzekucja, odsetki, pelnomocnik, przewleklosc, studio). Żaden skill nie ma warstwy skryptów — kolumnę usunięto (n/d).

| Skill | SKILL.md (proza) | Uwaga |
|---|---|---|
| danaco-koszty | ✅ | opłaty, koszty, WPS |
| danaco-odroczenie | ✅ | wniosek o odroczenie |
| danaco-oswiadczenie-majatkowe | ✅ | zwolnienie od kosztów |
| danaco-przywrocenie-terminu | ✅ | wniosek o przywrócenie terminu |
| danaco-raty | ✅ | rozłożenie na raty |
| danaco-skarga | ✅ | skarga (zakres doprecyzowany w prozie) |
| danaco-terminy | ✅ | rachunek terminów |
| danaco-ugoda | 🔨 | **proza urwana po rozdz. 2 (83 wiersze)** — brak zapowiedzianych w „Zakres" rozdziałów (granice ustępstw, mediacja, progi obowiązkowej rekomendacji, Referat, katalog błędów); do dokończenia przez pisarza |
| danaco-uzasadnienie | ✅ | wniosek o uzasadnienie |
| danaco-zabezpieczenie | ✅ | wniosek o zabezpieczenie roszczenia |
| danaco-egzekucja | ⬜ | egzekucyjne + klauzulowe — proza jeszcze nieumieszczona |
| danaco-odsetki | ⬜ | odsetki (rachunek już w narzędziu `koszty_odsetki`) — proza jeszcze nieumieszczona |
| danaco-pelnomocnik | ⬜ | umocowanie / pełnomocnictwo — proza jeszcze nieumieszczona |
| danaco-przewleklosc | ⬜ | skarga na przewlekłość / ponaglenie — proza jeszcze nieumieszczona |
| danaco-studio | ⬜ | skład dokumentów (w tym odpowiedź) — proza jeszcze nieumieszczona |

Uwaga: nazwy folderów ASCII (przewleklosc, oswiadczenie-majatkowe) — konwencja identyfikatorów; nazwy prozą z polskimi znakami w treści.

### Stan zbiorczy skilli

**24 foldery** w `skills/`: 19 z `SKILL.md` (8 procesowych + 10 incydentalnych + 1 skill roli) + 5 pustych (czekają na prozę: egzekucja, odsetki, pelnomocnik, przewleklosc, studio).

**Kontrola słownikowa strefy treści (stan po naprawie):**
- „reżim" — **naprawione**: 2 wiersze wprowadzone przez pisarza (raty:89 „reżimowi postępowania" → „rodzajowi postępowania"; oswiadczenie-majatkowe:43 „dwa reżimy" → „dwa systemy"). Chirurgiczna zmiana pojedynczego słowa, sens zachowany.
- „rygor" — **rozstrzygnięte (decyzja Prowadzącego 08.07.2026): pozostaje bez zmian**. 33 wystąpienia w 7 plikach to formalne terminy prawnicze (dosłowne brzmienie art. 130 § 1 k.p.c. „pod rygorem zwrotu pisma", „rygory koncentracji materiału procesowego", „pod rygorem prekluzji") — nie żargon nazwy trybu. Pozycja audytu zamknięta jako niezasadna; test strefy treści zachowuje je jako udokumentowany wyjątek terminologiczny (xfail, nie defekt).

**Usunięcie metafor z identyfikatorów kodu (decyzja Prowadzącego 08.07.2026, pełny zakres):**
- `koperta` → `odpowiedz` (moduł, klasa, funkcja opakowująca, 6 plików: rdzeń + rodziny kontrole/koszty/terminy/generatory/lex);
- `silnik` → `wykonanie` (moduł kontroli) oraz `ocena_niewiarygodnosci` (moduł korelacji, funkcja `ocena`);
- `ogniwo` → `składnik` (funkcja `najslabszy_skladnik`, narzędzie **`graf_najslabszy_skladnik`**, klucze danych `najslabszy_skladnik`/`min_skladnika`/`waga_min_skladnika`, stałe progów);
- `kotwica` → `podstawa` (funkcja `_elementy_podstawy`, teksty w dokumentach, klucze `subsumpcja_podstawy`/`min_elementow_podstawy`, stała `KOMPLETNOSC_MIN_ELEMENTOW_PODSTAWY`);
- `portfel` → `wykaz spraw powiązanych`; `korzeń` → `katalog_glowny` (ścieżki) / `log_glowny` (rejestr zdarzeń);
- proza `silnik` → `moduł` (moduły obliczeniowe) / `program składu` (LibreOffice/Word przy składzie PDF); nagłówek „szkielet i fundament" → „struktura i fundament".
- Listy słów zakazanych w detektorze (`most`, `bramka`, `gate`, `armata`, `vault`…) **nietknięte** — to dane strażnika żargonu, nie nazwy w użyciu.
- Weryfikacja po przebudowie: **selftest = 66 narzędzi OK**; **`pytest tests/` = 121 passed, 1 skipped, 1 xfailed** (bez regresji); zero pozostałości metafor w kodzie i dokumentacji.

## Szablony (proza)

| Szablon | Status | Uwaga |
|---|---|---|
| Teczka: karta-sprawy / mapa-sprawy / rejestr-sprawy | ⬜ | struktura wpisów |
| Konspekt | ⬜ | — |
| Analiza Prawna (opracowanie) | ⬜ | — |
| Memorandum Sprawy (opracowanie) | ⬜ | — |
| Pismo procesowe (wzorzec sekcji) | ⬜ | — |
| Teksty firmowe nagłówka i stopki | ⬜ | wsad do generatorów |

## Faza 5 — weryfikacja (kod)

| Komponent | Status | Uwaga |
|---|---|---|
| Złoty test pełnego toku | ✅ | `tests/zloty-test/` — realne narzędzia scalonego serwera: łańcuch skrótów, rozdział ról, egzekucja zapisu, brak fałszywego pozytywu |
| Testy kontroli obligatoryjnych | ✅ | `tests/kontrole/` — model uczciwości, mechaniczność, słownictwo wyników |
| Testy generatorów + kalkulatorów | ✅ | `tests/generatory/` — odpowiedź, degradacja PDF→DOCX, rachunek terminów/kosztów/odsetek |
| Kontrola słownikowa (zero żargonu) | ✅ | `tests/kontrola-slownikowa/` — strefa kodu (AST) i strefa treści; straż regresji |
| Żywy protokół MCP (stdio) | ✅ | `tests/integracja/` — serwer uruchamiany jako proces, realny klient MCP (initialize + tools/list + tools/call), jak Claude Code przy ładowaniu; jednolity kontrakt wyniku, łagodna degradacja LEX |

**Żywy serwer MCP:** serwer przetestowany jako realny serwer MCP (nie tylko selftest). Ujednolicono kontrakt wyniku — odpowiedź zawsze w kanale `content` (tekst), `structuredContent=None` dla wszystkich 66 narzędzi. Dodano wyłącznik składu PDF (`DANACO_PDF_ENGINE=off`) — łagodna degradacja do DOCX bez czekania na moduł.

**Regresja (koder):** `python -m pytest tests/` = **121 passed, 1 skipped, 1 xfailed** w ~8 s (było ~22 min — zawieszki na składzie PDF; xfail = „rygor" do decyzji; krok LEX pomijany bez bazy). Testy wykryły i naprawiono dwie usterki produkcyjne: (1) `_sekcja()` w kontrolach rzucał wyjątek na gołej liście — teraz łagodna degradacja; (2) żargon `rezim` jako identyfikator/klucz danych w kontrolach i generatorach → przemianowany na `rodzaj_postepowania` (spójnie z kalkulatorami), usunięto też resztkowe `bramki`, numerki `"0"/"1"/"7"` i wartości `PASS/FAIL/POMINIETA`. Scalono odpowiedzi domen akta/korelacje/dokumenty do rdzenia (usunięto martwe warianty lokalne).

## Korekta architektury LEX (07.07.2026)

Baza DANACO LEX (~40 GB) jest **zasobem serwerowym** — nie jest pakowana ani instalowana z wtyczką; wyszukiwanie LEX odbywa się przez serwer. Ścieżka bazy z `DANACO_LEX_DB`; usunięto ścieżkę bundlowania/rozpakowania `lex.db.xz` przy starcie i pełne SHA-256 przy każdym starcie (weryfikacja integralności jako czynność serwisowa). Tryby wdrożenia opisane w [docs/tryby-wdrozenia.md](docs/tryby-wdrozenia.md); LEX offline niedostępny (łagodna degradacja).

## Wdrożenie produkcyjne — serwer MCP na VPS (08.07.2026)

Serwer MCP wdrożony i **podłączony do bazy DANACO LEX** na VPS (162.19.226.145):
- **Kod**: `/srv/danaco/danaco-core-lexai-pro` (snapshot z gita, HEAD wdrożenia); środowisko `.danaco-venv` (Python 3.14.4, numpy 2.5.0); zależności z `requirements.txt`.
- **Usługa**: systemd `danaco-mcp.service` (User=ubuntu), `enabled` + `active`, `Restart=on-failure`. Zastąpiła martwą usługę poprzedniego systemu `danaco-core` (kopia jednostki i starej wtyczki w `/root/` oraz `/srv/danaco/_backup-lexai-*`).
- **Transport**: streamable HTTP na `127.0.0.1:8765`, ścieżka `/mcp`, bramka Bearer (`DANACO_MCP_TOKEN`), healthcheck `GET /zdrowie`. Konfiguracja w `bridge/.env` (chmod 600).
- **Ekspozycja**: reverse-proxy Caddy (auto-TLS) — `https://mcp.danaco-core.pl/mcp`.
- **Baza**: `DANACO_LEX_DB=/srv/danaco/lex/lex.db` (22 GB; 179 aktów, 38 688 artykułów, 801 268 orzeczeń; FTS5 + trygramy + wektory).
- **Weryfikacja end-to-end**: selftest = 66 narzędzi OK; `GET /zdrowie` = 200; `/mcp` bez tokenu = 401, z tokenem = 200; realne `lex_szukaj` przez pełny protokół MCP (HTTP) → `ok:true`, wynik niepusty; `pokaz_artykul KK 286` → „Oszustwo".
- **Klient (wtyczka lokalna)**: `.mcp.json` wariant HTTP wskazuje `https://mcp.danaco-core.pl/mcp`; token przez zmienną `DANACO_MCP_TOKEN`.

Uwaga eksploatacyjna: budowa wektorów semantycznych e5 (`lex_wektory.py`) nadal trwa w tle — wymiar znaczeniowy uzupełni się po jej zakończeniu; wymiary dokładny (FTS5) i morfologiczny (trygramy) działają w pełni już teraz.
