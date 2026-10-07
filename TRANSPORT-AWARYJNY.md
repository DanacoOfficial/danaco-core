---
name: TRANSPORT-AWARYJNY
description: Awaryjny transport stdio serwera MCP Danaco LexAI Pro (fallback, gdy pada HTTP/bramka)
product: Danaco Core CRS
version: 1.0.0
date: 2026-07-15
mark: © Danaco Holding Group
---

# Transport awaryjny MCP — fallback stdio

Serwer MCP Danaco LexAI Pro (`/opt/danaco/mcp-server/serwer/start.py`) obsługuje
**dwa transporty**, wybierane zmienną środowiskową `DANACO_MCP_TRANSPORT`:

| Transport | Kiedy | Uwierzytelnienie |
|-----------|-------|------------------|
| `http` (obecny, produkcyjny) | usługa systemd `danaco-mcp.service` za odwrotnym proxy Caddy, nasłuch `127.0.0.1:8760` | token Bearer (`DANACO_MCP_TOKEN`), nagłówek `Authorization` |
| `stdio` (awaryjny, domyślny w kodzie) | klient sam uruchamia serwer jako proces potomny i rozmawia przez stdin/stdout | **brak** — nie ma warstwy HTTP, więc token Bearer nie występuje |

Potwierdzenie w kodzie (`serwer/start.py`): przy `DANACO_MCP_TRANSPORT` innym niż
`http` serwer wywołuje `mcp.run()` (czysty stdio); tryb `http` wymaga tokenu i
odrzuca żądania bez poprawnego `Authorization`.

## Kiedy przełączyć na stdio

Przełącz, gdy transport HTTP jest niedostępny, a praca musi trwać, np.:

- usługa `danaco-mcp.service` nie wstaje (`systemctl is-active` ≠ `active`),
- bramka Caddy / odwrotne proxy pada,
- port `8760` zajęty lub zablokowany,
- utrzymujący się `401` mimo poprawnego tokenu (uszkodzony stan HTTP).

W trybie stdio **token Bearer jest nieistotny** — to eliminuje całą klasę
awarii 401 na czas naprawy transportu HTTP.

## Jak przełączyć (klient Claude Code)

Rotacja transportu = podmiana wpisu serwera w `~/.claude.json`
(`mcpServers.danaco-lexai-pro`). Wpis stdio i wpis http się wykluczają —
w danym momencie obowiązuje jeden.

### Wariant zalecany — przez skrypt opakowujący (jedno źródło konfiguracji)

Gotowy skrypt `/opt/danaco/mcp-server/uruchom-stdio.sh` wczytuje konfigurację
z `/opt/danaco/mcp-server/.env` (repertorium, `DANACO_LEX_API`,
`DANACO_LEX_TOKEN`) i wymusza `DANACO_MCP_TRANSPORT=stdio`. Dzięki temu
sekrety NIE są powielane w `~/.claude.json`.

Wpis w `~/.claude.json` (sekcja `mcpServers`):

```json
"danaco-lexai-pro": {
  "type": "stdio",
  "command": "/opt/danaco/mcp-server/uruchom-stdio.sh"
}
```

### Wariant bez skryptu — bezpośrednio interpreter venv

```json
"danaco-lexai-pro": {
  "type": "stdio",
  "command": "/opt/danaco/mcp-server/.venv/bin/python",
  "args": ["serwer/start.py"],
  "cwd": "/opt/danaco/mcp-server",
  "env": {
    "DANACO_MCP_TRANSPORT": "stdio",
    "DANACO_REPERTORIUM": "/opt/danaco/repertorium",
    "DANACO_LEX_API": "http://10.66.0.2:8761",
    "DANACO_LEX_TOKEN": "<sekret_LEX>"
  }
}
```

> W tym wariancie sekrety LEX trafiają do `~/.claude.json` (plaintext) — dlatego
> wariant ze skryptem opakowującym jest bezpieczniejszy.

## Powrót do transportu HTTP

1. Przywróć w `~/.claude.json` wpis http:
   ```json
   "danaco-lexai-pro": {
     "type": "http",
     "url": "http://127.0.0.1:8760/mcp",
     "headers": { "Authorization": "Bearer <token>" }
   }
   ```
   (token = `DANACO_MCP_TOKEN` z `.env`; do spójnej podmiany użyj
   `/opt/danaco/mcp-server/rotacja-tokenu.sh`).
2. Upewnij się, że usługa działa: `systemctl is-active danaco-mcp.service`.
3. Sprawdź z perspektywy klienta: `/opt/danaco/mcp-server/healthcheck-mcp.sh`.

## Uwagi

- **stdio ≠ współdzielenie**: w trybie stdio każdy klient uruchamia własny
  proces serwera (brak jednego wspólnego procesu HTTP). To akceptowalne jako
  tymczasowy fallback, nie jako stan docelowy.
- **STOP „LEX niedostępny"**: niezależnie od transportu, osiągalność zdalnego
  DANACO LEX (10.66.0.2) sprawdza narzędzie `lex_stan` (patrz raport) —
  transport stdio nie zmienia tej reguły.
- Po awaryjnym przełączeniu odnotuj to w dzienniku i wróć na HTTP po naprawie.
