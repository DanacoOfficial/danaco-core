---
tytul: DANACO CORE LEXAI PRO — architektura techniczna
wersja: 1.0
data: 2026-07-08
wydawca: Danaco Core CRS (Danaco Holding Group Sp. z o.o.)
przedmiot: implementacja techniczna systemu zgodnego z architekturą merytoryczną 3.0
---

# Architektura techniczna

Dokument opisuje techniczną realizację systemu DANACO CORE LEXAI PRO. Warstwę
merytoryczną (tok pracy, role, kontrole, czynności) określa `danaco-architektura-merytoryczna.md`
(wersja 3.0); niniejszy dokument opisuje sposób jej wykonania w kodzie. Odwzorowanie
między nazwami prozą a oznaczeniami kodu określa `../tabela-nazw-technicznych.md`.

## 1. Dwie strefy

System rozdziela dwie przestrzenie nazewnicze:

- **strefa treści** — proza, akta, pisma, opracowania, moduły czynności (`skills/`),
  definicje ról (`agents/`), dokumentacja merytoryczna. Obowiązuje pełne brzmienie
  prozą i zakaz oznaczeń skrótowych oraz metafor.
- **strefa kodu** — zamknięte środowisko warstwy technicznej: serwer narzędziowy,
  identyfikatory narzędzi, klucze danych. Nazwy formalne, po polsku, bez żargonu i
  bez numerków jako uchwytów; zakaz jest egzekwowany mechanicznie (rozdz. 4.2).

## 2. Warstwa narzędziowa — serwer MCP

Warstwę narzędziową stanowi serwer protokołu MCP napisany w Pythonie (`serwer/`).
Serwer jest cienki: rdzeń (`serwer/rdzen/`) plus rodziny narzędzi
(`serwer/narzedzia/*`), odkrywane przy budowie.

### 2.1. Jednolita odpowiedź serwera (`serwer/rdzen/odpowiedz.py`)

Każde narzędzie zwraca jednolitą odpowiedź:

- wynik pozytywny: `{ "ok": true, "dane": <…>, "wersja": <str>, "ostrzezenia": [<str>]? }`
- wynik negatywny: `{ "ok": false, "blad": { "kod", "opis", "szczegoly" }, "wersja": <str> }`

Dekorator `narzedzie(mcp, kontekst, wersja, tryb, limit_s)` zapewnia: kształt
odpowiedzi, przechwycenie wyjątku domenowego (`DanacoBlad`/`BladNarzedzia`) na własny
kod błędu oraz każdego innego wyjątku na `BLAD_WEWNETRZNY` (bez śladu stosu w
odpowiedzi), egzekucję rozdziału odczyt/zapis (tryb `RO`/`RW`), opcjonalny budżet
czasu odpowiedzi, przeniesienie ostrzeżeń niesionych w danych do pola `ostrzezenia`.
Kontrakt wyniku jest jednolity: odpowiedź trafia w kanale `content` odpowiedzi MCP,
`structuredContent` nie jest używane dla żadnego narzędzia (przewidywalny odczyt).

### 2.2. Rejestr i kontekst

`serwer/rdzen/rejestr.py` prowadzi katalog kontraktów narzędzi (nazwa, wersja, tryb,
rodzina, opis) i egzekwuje zakaz oznaczeń żargonowych oraz numerków-uchwytów przy
rejestracji. `serwer/rdzen/kontekst.py` przechowuje dostępność środowiska, tryb
transportu, kontekst dostępu zapisu, blokady per sprawa oraz ślad prowenancji LEX;
udostępnia nawigator kolekcji źródeł prawa (leniwie) i utrwalanie śladu do Rejestru
Sprawy.

### 2.3. Transport i tryby (`serwer/rdzen/transport.py`)

Przełącznik transportu przez zmienną `DANACO_MCP_TRANSPORT`:

- `stdio` (domyślny) — tryb lokalny/offline; klient uruchamia serwer przez
  `bootstrap.py`.
- `http` — streamable HTTP z nagłówkiem `Authorization: Bearer`; token statyczny =
  pełny dostęp, tokeny OAuth z rozdziałem `danaco.read` (tylko odczyt) / `danaco.write`
  (zapis). Konfiguracja wyłącznie ze zmiennych środowiskowych; żadnych sekretów w
  pakiecie. Healthcheck: `/zdrowie`.

Trzy tryby wdrożenia (ręczny, automatyczny, offline) opisuje `../tryby-wdrozenia.md`.

## 3. Rodziny narzędzi (`serwer/narzedzia/`)

Serwer wystawia 66 narzędzi w rodzinach:

| Rodzina | Zakres |
|---|---|
| `lex_*` (11) | kolekcja źródeł prawa: trzy wymiary wyszukiwania (dokładny/pełnotekstowy, morfologiczny, znaczeniowy LSA), ślad prowenancji, wierność przywołania, wejście orzeczenia, aktualność, samosprawdzalność |
| `kontrola_uruchom` | jedenaście kontroli obligatoryjnych kanonu 5.2; wynik pozytywny/negatywny/odstąpiony |
| `terminy_*` (4) | rachunek terminu, przedawnienie, katalog doręczeń |
| `koszty_*` (10) | opłaty, wartość przedmiotu sporu, odsetki, właściwość; stawki w konfiguracji z datą stanu prawnego |
| `akta_*`, `rejestr_*`, `graf_*`, `repertorium_*`, `dziennik_*` | prowadzenie akt (rejestry nieusuwalne, łańcuch skrótów SHA-256), graf sprawy, księgi ogólnokancelaryjne |
| `korelacje_niewiarygodnosc`, `sprawy_powiazane` | korelacja krzyżowa faktów, sprawy powiązane |
| `dokument_*` (11) | analiza PDF, rozpoznanie treści, podział pliku wpływu, skład DOCX→PDF, suma kontrolna, różnica |
| `zloz_*` (10) | generatory dokumentów na szablonie firmowym: nagłówek, stopka, metryka, tabele, sekcje, pismo, opracowania |
| `srodowisko` | diagnostyka: katalog narzędzi i dostępność składników |

Baza kolekcji źródeł prawa (DANACO LEX) jest **zasobem serwerowym** (dziesiątki GB)
wskazywanym przez `DANACO_LEX_DB`, nie jest pakowana z wtyczką; przy braku bazy
narzędzia `lex_*` schodzą w łagodną degradację (`LEX_DB_NIEDOSTEPNA`).

## 4. Model delegacji

### 4.1. Pojęcia

- **umiejętność** (`skills/`) — merytoryka czynności prozą; jedno źródło wiedzy o
  tym, jak wykonać czynność.
- **postępowanie** (Główne/Pionowe/Poziome/w Sprawie) — etap procedowania, nie
  umiejętność; moduł generuje z niego delegacje.
- **kontrakt czynności** (`kontrakty/`) — deklaracja delegacji wytworzona z tabel
  czynności kanonu (wykonawca, materiał wejściowy, kontrole, narzędzia, punkty
  decyzyjne); bez merytoryki, strefa kodu.
- **powołanie** — instancja czasu wykonania: Starszy Referent powołuje Referenta
  Sprawozdawcę do jednej oznaczonej czynności na wskazanym materiale.

Generator `kontrakty/generator.py` parsuje tabele czynności (rozdz. 6–9) oraz
odwzorowuje czynności redakcyjne (rozdz. 10, proza) i zapisuje deklaracje do
`kontrakty/wygenerowane/` (34 czynności w 5 postępowaniach).

### 4.2. Egzekucja mechaniczna

System nie polega na dyscyplinie — odmawia stanów niezgodnych z kanonem:

- **rozdział odczyt/zapis** — odpowiedź odrzuca narzędzie zapisu (`RW`) bez kontekstu
  dostępu zapisu (`BRAK_UPRAWNIEN_ZAPISU`).
- **wykaz narzędzi per rola** — `serwer/rdzen/uprawnienia_rol.py` wyprowadza z
  katalogu kontraktów zbiór narzędzi wątku powołanego (wyłącznie odczyt, spoza rodzin
  zastrzeżonych: kontrole, generatory, rejestry). Wątek powołany (Referent
  Sprawozdawca) ma to ograniczenie zapisane w polu `tools:` swojego agenta —
  egzekwuje je harness.
- **nieusuwalność rejestrów** — dwuwarstwowo: rejestry dopisywane z łańcuchem
  skrótów SHA-256 (wykrycie zmiany wcześniejszego wpisu) oraz procedura zdarzeniowa
  `hooks/ochrona_nieusuwalnosci.py` (odrzucenie zmiany/usunięcia wpisu rejestru
  niezależnie od użytego narzędzia, z odnotowaniem próby).
- **zakaz żargonu** — rejestr narzędzi odrzuca nazwy z oznaczeniami żargonowymi i
  numerkami-uchwytami; test kontroli słownikowej skanuje strefę kodu (AST) i strefę
  treści.

## 5. Role (`agents/`)

- **Starszy Referent** (`agents/starszy-referent.md`) — wątek główny; koordynacja,
  kontrole, prowadzenie akt (zapis), generowanie dokumentów, rozstrzygnięcie sądu
  próbnego. Pełny dostęp do narzędzi.
- **Referent Sprawozdawca** (`agents/referent-sprawozdawca.md`) — wątek powołany;
  jedna czynność na powołanie, wyłącznie narzędzia odczytu spoza rodzin zastrzeżonych;
  z czynności sporządza Referat. Nie prowadzi akt, nie generuje dokumentów, nie
  przeprowadza kontroli.

Obie definicje zawierają Zasadę nadrzędną w brzmieniu kanonicznym: Starszy Referent
i Referenci Sprawozdawcy występują wyłącznie i bezwarunkowo po stronie Prowadzącego
sprawę, wszelkimi prawnie dostępnymi metodami.

## 6. Uruchomienie i pakowanie

- `bootstrap.py` — jednorazowe środowisko (`.danaco-venv`) + zależności z markerem
  SHA-256, następnie uruchomienie serwera; stdout wyłącznie dla protokołu, diagnostyka
  na stderr. Ścieżki rozwiązywane względem położenia pliku (niezależne od katalogu
  roboczego).
- `.claude-plugin/plugin.json` — manifest wtyczki. Serwer MCP (`.mcp.json`),
  procedury zdarzeniowe (`hooks/hooks.json`), role (`agents/`) i umiejętności
  (`skills/`) ładują się automatycznie wg konwencji Claude Code; ścieżki wykonawcze
  przez `${CLAUDE_PLUGIN_ROOT}`.

## 7. Weryfikacja (`tests/`)

- `tests/kontrole` — model uczciwości kontroli, mechaniczność, słownictwo wyników.
- `tests/generatory` — odpowiedź, degradacja składu PDF→DOCX, rachunek terminów/kosztów/odsetek.
- `tests/zloty-test` — pełny tok na realnych narzędziach scalonego serwera: łańcuch
  skrótów, rozdział ról, egzekucja zapisu, brak fałszywego wyniku pozytywnego.
- `tests/kontrola-slownikowa` — zakaz żargonu (strefa kodu AST + strefa treści).
- `tests/integracja` — serwer jako żywy serwer MCP przez stdio (handshake, katalog,
  wywołania), jak Claude Code przy ładowaniu.

Stan: `python -m pytest tests/` = 121 zaliczonych, 1 pominięty (krok LEX bez bazy),
1 udokumentowany do rozstrzygnięcia; `python serwer/server.py --selftest` = OK,
66 narzędzi.
