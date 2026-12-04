<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Tryby wdrożenia DANACO CORE LEXAI PRO

Dokument opisuje trzy tryby uruchomienia warstwy narzędziowej (serwer MCP) oraz
zasadę położenia bazy kolekcji źródeł prawa. Warstwa narzędziowa jest napisana
w Pythonie i wystawia narzędzia przez protokół MCP; ten sam kod obsługuje
wszystkie trzy tryby, a wybór następuje przez zmienne środowiskowe.

## Zasada nadrzędna: baza LEX jest zasobem serwerowym

Baza kolekcji źródeł prawa (DANACO LEX) ma rozmiar rzędu dziesiątek gigabajtów.
**Nie jest pakowana ani instalowana razem z wtyczką.** Znajduje się na serwerze i
tam odbywa się wyszukiwanie — narzędzia `lex_*` uruchamiają się w procesie
serwera, który ma bezpośredni dostęp do pliku bazy. Klient lokalny nie posiada
bazy; korzysta z LEX wyłącznie łącząc się z serwerem.

Ścieżkę bazy wskazuje zmienna środowiskowa `DANACO_LEX_DB` (np.
`/danaco-server/danaco-projects/danaco-core/environments/production/databases/lex/lex.db`). Przy braku bazy narzędzia `lex_*` schodzą w tryb
łagodnej degradacji (kod błędu `LEX_DB_NIEDOSTEPNA`) — serwer działa dalej,
a pozostałe rodziny narzędzi pozostają dostępne. Weryfikacja integralności bazy
(SHA-256 / `PRAGMA quick_check`) jest osobną czynnością serwisową, nie uruchamia
się przy każdym starcie (dla bazy tej wielkości byłaby kosztowna).

## Tryb 1 — obsługa ręczna (klient lokalny + narzędzia na serwerze)

Klient (Claude Code) działa lokalnie u Prowadzącego sprawę; narzędzia serwera —
w tym LEX z bazą — działają na serwerze. Połączenie: transport strumieniowy HTTP
z nagłówkiem uwierzytelniającym Bearer.

- Transport: `DANACO_MCP_TRANSPORT=http`; adres i token po stronie klienta w
  konfiguracji połączenia (zmienne środowiskowe, nigdy w pakiecie).
- LEX: dostępny (baza na serwerze). Rozdział dostępu odczyt/zapis przez token.
- Akta, kontrole, kalkulatory, generatory, przetwarzanie dokumentów: wykonują się
  po stronie serwera; wyniki wracają do klienta.

## Tryb 2 — obsługa automatyczna (całość na serwerze)

Serwer i baza są współlokowane; zlecenia trafiają do kolejki, a proces roboczy
wywołuje narzędzia automatycznie, bez zatwierdzania każdego kroku przez człowieka.

- Transport: dowolny (stdio dla procesu współlokowanego albo HTTP dla rozdzielenia
  warstw).
- LEX: dostępny (baza lokalna dla serwera, wskazana przez `DANACO_LEX_DB`).
- Zapisy do akt (rejestry nieusuwalne) i procedury zdarzeniowe działają w pełni.

## Tryb 3 — obsługa w pełni lokalna (offline)

Cała warstwa narzędziowa uruchamia się lokalnie przez transport stdio, bez
połączenia sieciowego.

- Transport: `DANACO_MCP_TRANSPORT=stdio` (domyślny), uruchomienie przez
  `bootstrap.py` (jednorazowe środowisko + zależności).
- Dostępne lokalnie: akta i rejestry, kontrole obligatoryjne, kalkulatory
  (terminy, koszty, właściwość, odsetki), generatory dokumentów, przetwarzanie
  dokumentów.
- **LEX niedostępny offline.** Baza (dziesiątki GB) nie jest lokalna; wyszukiwanie
  źródeł prawa wymaga połączenia z serwerem (tryb 1) albo pracy na serwerze
  (tryb 2). Bez bazy narzędzia `lex_*` zwracają `LEX_DB_NIEDOSTEPNA` (łagodna
  degradacja), a kontrole zależne od LEX (Pochodzenie źródeł prawa, Wierność
  przywołań) w zakresie wymagającym bazy wydają wynik odstąpiony z adnotacją.

## Zmienne środowiskowe (skrót)

| Zmienna | Znaczenie |
|---|---|
| `DANACO_MCP_TRANSPORT` | `stdio` (domyślny) albo `http` |
| `DANACO_MCP_URL`, `DANACO_MCP_TOKEN` | adres i token dla klienta w trybie HTTP (poza pakietem) |
| `DANACO_LEX_DB` | ścieżka bazy kolekcji źródeł prawa na serwerze |
| `DANACO_KANCELARIA_KATALOG` | położenie ksiąg ogólnokancelaryjnych (Repertorium, Dziennik Korespondencji) |
| `SOFFICE_CMD` / `LIBREOFFICE_CMD` / `TESSERACT_CMD` | ścieżki modułów składu PDF i rozpoznawania treści |
| `DANACO_SZABLONY_FIRMOWE`, `DANACO_SZABLON_PISMA` | wsad szablonów firmowych i wzorca pisma |

Żaden adres serwera, token ani ścieżka bazy nie są zaszyte w kodzie ani w
pakiecie — wyłącznie z konfiguracji środowiska.
