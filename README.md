<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.png">
  <img src=".github/assets/banner.png" alt="Danaco Core" width="100%">
</picture>
</p>

> **About.** Danaco Core: LexAI Pro MCP server, MCP bridges, PDF generator, assistant and the LEX database engine (monorepo). Part of [Danaco Official](https://github.com/DanacoOfficial), owned by Danaco Holding Group sp. z o.o. The documentation below is written in Polish.

# danaco-core — repozytorium projektu (układ monorepo, P11)

Jedno repozytorium projektu Danaco Core złożone 14.10.2026 z sześciu historii (scalenie poddrzew, commity źródłowe bez
przepisywania; gałęzie źródeł: `archive/<źródło>/<gałąź>`).

| Katalog | Zawartość | Źródło |
|---|---|---|
| `services/core/lexai-pro/` | serwer MCP LexAI Pro (`danaco-mcp-lex`, 8765) | korzeń projektu: `environments/production/lexai-pro/app` |
| `services/core/mcp-servers/` | mosty MCP: `serwer-lexai-pro` (`danaco-mcp`, 8766, mcp.danaco-core.pl), `serwer-repozytorium-prawa` | `repositories/mosty-mcp` (`mosty/`) |
| `services/core/mcp-stdio/` | serwer MCP stdio (transport awaryjny) | `repositories/serwer-mcp-stdio` |
| `services/core/lex-pdf/` | generator PDF (`danaco-lex-pdf`, 8796) | `repositories/baza-lex-asystent-pdf` (`pdf/`) |
| `services/core/assistant/`, `services/core/lexai-pro-pdf-variant/` | asystent i wariant LexAI Pro z repozytorium asystent-pdf | `repositories/baza-lex-asystent-pdf` |
| `services/core/lex-database-service/` | dawny silnik bazy LEX (API, web, zasilanie) | `repositories/baza-lex-silnik` |
| `packages/core/design-system/` | system wizualny | `repositories/wspolne` |
| `tools/core/{monitoring,scripts}/`, `docs/core/` | monitoring, narzędzia, dokumentacja | `repositories/wspolne`, korzeń projektu |
| `deploy/` | przepis wydania (`danaco-managed-deploy --project`) | P11 |

Środowiska Pythona usług: `/danaco-server/danaco-services/runtimes/{venv-core-lexai-pro,venv-core-mcp}` (S-7 B — na
danaco-server nie ma `ensurepip`, więc wydanie nie buduje venv). Dane: `environments/production/{databases/lex,data/{lex-pdf,service}}`.
