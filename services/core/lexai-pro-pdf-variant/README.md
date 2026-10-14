# DANACO CORE LEXAI PRO

System obsługi spraw prowadzonych przez kancelarie prawne — pełny tok od przyjęcia korespondencji przychodzącej do wydania pisma procesowego. Wtyczka środowiska wykonawczego (Claude Code), wydawana przez Danaco Core CRS (Danaco Holding Group Sp. z o.o.).

## Podstawa

Wtyczka odwzorowuje **projekt architektury merytorycznej w wersji 3.0** — jedyne źródło prawdy:
[`docs/architektura/danaco-architektura-merytoryczna.md`](docs/architektura/danaco-architektura-merytoryczna.md).

Rozbieżność między zachowaniem wtyczki a architekturą merytoryczną stanowi wadę podlegającą usunięciu; w razie sporu rozstrzyga brzmienie architektury merytorycznej (rozdz. 11.6 — kryteria zgodności implementacji).

## Model działania

- **Starszy Referent** — wątek główny: koordynacja, dekretacja, zarządzenie, kontrole obligatoryjne, ocena Referatów, rozstrzygnięcie sądu próbnego, opracowania, weryfikacja końcowa, wyłączne prowadzenie akt i rejestrów.
- **Referent Sprawozdawca** — wątek powołany: wykonawca jednej czynności na powołanie, z dostępem do kolekcji źródeł prawa (DANACO LEX); nie dokonuje wpisów w aktach ani rejestrach.

Tok: **DANACO KANCELARIA** (przyjęcie korespondencji, dekretacja, analiza wstępna) → **zarządzenie** z wyborem jednego z czterech postępowań (Główne / Pionowe / Poziome / w Sprawie) → czynności biegu → **sąd próbny** (etap wspólny) → **czynności redakcyjne** (konspekt, redakcja, weryfikacja końcowa, wydanie).

## Struktura

```
danaco-core-lexai-pro/
├── .claude-plugin/plugin.json   manifest wtyczki
├── agents/                      definicje ról (Starszy Referent, Referent Sprawozdawca)
├── skills/                      moduły czynności (Agent Skills)
├── hooks/                       procedury zdarzeniowe (nieusuwalność rejestrów)
├── .mcp.json                    połączenie z serwerem narzędziowym (DANACO LEX)
├── szablony/                    szablony teczki sprawy i pism (firmowy Danaco Core)
├── docs/architektura/           architektura merytoryczna 3.0 (kanon) i techniczna
└── tests/                       złoty test toku i kontrole
```

## Zasada nazewnictwa (dwie strefy)

- **Strefa treści** — dokumentacja, opisy czynności, Referaty, konspekty, pisma, wpisy akt: wyłącznie proza formalna według słownika pojęć architektury merytorycznej. Zero określeń dotychczasowych, zero oznaczeń skrótowych.
- **Strefa kodu** — nazwy plików, funkcji, kluczy: dopuszcza identyfikatory techniczne wyłącznie tu, przez tabelę odpowiedniości ([`docs/tabela-nazw-technicznych.md`](docs/tabela-nazw-technicznych.md)); nigdy nie przenosi się ich do treści.

## Serwer narzędziowy i baza DANACO LEX

Narzędzia systemu (przeszukiwanie kolekcji źródeł prawa, rachunek terminów i kosztów, przetwarzanie dokumentów, generator PDF) udostępnia serwer narzędziowy MCP (66 narzędzi), wraz z bazą DANACO LEX. Szczegóły w [`docs/architektura/danaco-architektura-techniczna.md`](docs/architektura/danaco-architektura-techniczna.md).

Baza DANACO LEX (ustawy, orzeczenia, komentarze) jest **zasobem serwerowym** wskazywanym przez zmienną `DANACO_LEX_DB` — nie jest pakowana z wtyczką. Wyszukiwanie źródeł prawa odbywa się na serwerze, na którym baza leży; przy braku bazy narzędzia `lex_*` schodzą w łagodną degradację, a pozostałe (akta, kontrole, kalkulatory, generatory) działają lokalnie.

## Instalacja i uruchomienie

Wtyczka ładuje się w Claude Code z tego katalogu; komponenty (serwer MCP `.mcp.json`, procedury zdarzeniowe `hooks/`, role `agents/`, umiejętności `skills/`) są odkrywane automatycznie. Serwer narzędziowy startuje przez `bootstrap.py` (jednorazowy `.danaco-venv` + zależności).

Weryfikacja lokalna:

```
python serwer/server.py --selftest      # wypis: 66 narzędzia, dostępność składników
python -m pytest tests/                 # zestawy weryfikacyjne
```

Trzy tryby pracy (ręczny z serwerem, automatyczny na serwerze, offline lokalnie) opisuje [`docs/tryby-wdrozenia.md`](docs/tryby-wdrozenia.md). Aktywację bazy LEX na serwerze — [`docs/wdrozenie-serwer.md`](docs/wdrozenie-serwer.md).

## Status

Warstwa kodu domknięta i zweryfikowana: serwer MCP (66 narzędzi), role, procedury zdarzeniowe, generatory, kalkulatory, kontrole obligatoryjne; zestawy testów zielone; serwer sprawdzony jako żywy serwer MCP. Umiejętności prozą (`skills/`) prowadzi pisarz. Postęp: [`CHANGELOG.md`](CHANGELOG.md), [`STAN-BUDOWY.md`](STAN-BUDOWY.md).
