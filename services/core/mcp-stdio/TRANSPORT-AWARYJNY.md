---
name: TRANSPORT-AWARYJNY
description: Awaryjny transport stdio serwera MCP Danaco LexAI Pro (fallback, gdy pada HTTP/bramka)
product: Danaco Core CRS
version: 1.0.0
date: 2026-07-15
mark: © Danaco Holding Group
---
<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->

# Transport awaryjny MCP — fallback stdio

> **Stan po przeprowadzce (audyt 07.10.2026).** Na danaco-server serwer MCP to usługa
> `danaco-mcp` (kod `mosty-mcp/mosty/serwer-lexai-pro`, nasłuch `127.0.0.1:8766`, bramka
> `https://mcp.danaco-core.pl/mcp`, konfiguracja `/etc/danaco/mcp-lexai-pro.env`).
> `uruchom-stdio.sh` uruchamia ten sam kod w trybie stdio; `healthcheck-mcp.sh` sprawdza
> usługę bezpośrednio protokołem MCP; `rotacja-tokenu.sh` zmienia `DANACO_MCP_TOKEN`
> w `/etc/danaco/mcp-lexai-pro.env` (uruchamiać przez sudo). Instrukcja poniżej opisuje
> stan na danaco-server (ścieżki VPS `/opt/danaco/mcp-server`, port `8760` i łącze
> `10.66.0.x` zostały wycofane). Katalog `serwer/` to dawna wersja serwera, nieużywana.

Serwer MCP Danaco LexAI Pro (`/danaco-server/danaco-projects/danaco-core/mosty-mcp/mosty/serwer-lexai-pro/serwer/server.py`)
obsługuje **dwa transporty**, wybierane zmienną środowiskową `DANACO_MCP_TRANSPORT`:

| Transport | Kiedy | Uwierzytelnienie |
|-----------|-------|------------------|
| `http` (produkcyjny) | usługa systemd `danaco-mcp.service` za Caddy (`mcp.danaco-core.pl`), nasłuch `127.0.0.1:8766` | token Bearer (`DANACO_MCP_TOKEN`), nagłówek `Authorization` |
| `stdio` (awaryjny) | klient sam uruchamia serwer jako proces potomny i rozmawia przez stdin/stdout | **brak** — nie ma warstwy HTTP, więc token Bearer nie występuje |

Narzędzia `lex_*` w obu transportach idą do usługi `danaco-mcp-lex` (`127.0.0.1:8765`),
gdy plik konfiguracji jest czytelny (zmienna `DANACO_LEX_ZDALNY`). Bez niego
`uruchom-stdio.sh` otwiera lokalnie, tylko do odczytu, plik
`environments/production/lexai-pro/data/baza-lex/lex.db`.

## Kiedy przełączyć na stdio

Przełącz, gdy transport HTTP jest niedostępny, a praca musi trwać, np.:

- usługa `danaco-mcp.service` nie wstaje (`systemctl is-active` ≠ `active`),
- Caddy (`danaco-caddy`) nie obsługuje `mcp.danaco-core.pl`,
- port `8766` zajęty lub zablokowany,
- utrzymujący się `401` mimo poprawnego tokenu (uszkodzony stan HTTP).

W trybie stdio **token Bearer jest nieistotny** — to eliminuje całą klasę
awarii 401 na czas naprawy transportu HTTP.

## Jak przełączyć (klient Claude Code)

Rotacja transportu = podmiana wpisu serwera w `~/.claude.json`
(`mcpServers.danaco-lexai-pro`). Wpis stdio i wpis http się wykluczają —
w danym momencie obowiązuje jeden.

Wpis w `~/.claude.json` (sekcja `mcpServers`):

```json
"danaco-lexai-pro": {
  "type": "stdio",
  "command": "/danaco-server/danaco-projects/danaco-core/serwer-mcp-stdio/uruchom-stdio.sh"
}
```

Skrypt wczytuje `/etc/danaco/mcp-lexai-pro.env` (czytelny dla root i grupy
`danaco-serwis`) i wymusza `DANACO_MCP_TRANSPORT=stdio`, więc sekrety NIE są
powielane w `~/.claude.json`. Konto bez dostępu do tego pliku dostaje narzędzia
`lex_*` na lokalnym `lex.db` (tylko odczyt).

## Powrót do transportu HTTP

1. Przywróć w `~/.claude.json` wpis http:
   ```json
   "danaco-lexai-pro": {
     "type": "http",
     "url": "https://mcp.danaco-core.pl/mcp",
     "headers": { "Authorization": "Bearer <token>" }
   }
   ```
   (token = `DANACO_MCP_TOKEN` z `/etc/danaco/mcp-lexai-pro.env`; do spójnej
   podmiany użyj `sudo /danaco-server/danaco-projects/danaco-core/serwer-mcp-stdio/rotacja-tokenu.sh`).
2. Upewnij się, że usługa działa: `systemctl is-active danaco-mcp.service`.
3. Sprawdź z perspektywy klienta:
   `/danaco-server/danaco-projects/danaco-core/serwer-mcp-stdio/healthcheck-mcp.sh` (kod 0 = OK;
   adres lokalny: `DANACO_HEALTHCHECK_URL=http://127.0.0.1:8766/mcp`).

## Uwagi

- **stdio ≠ współdzielenie**: w trybie stdio każdy klient uruchamia własny
  proces serwera (brak jednego wspólnego procesu HTTP). To akceptowalne jako
  tymczasowy fallback, nie jako stan docelowy.
- **STOP „LEX niedostępny"**: niezależnie od transportu osiągalność bazy
  DANACO LEX sprawdza narzędzie `lex_stan` — transport stdio nie zmienia tej reguły.
- Po awaryjnym przełączeniu odnotuj to w dzienniku i wróć na HTTP po naprawie.
