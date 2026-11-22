<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# /danaco-server/danaco-projects/danaco-core

## Cel
Projekt danaco-core: LexAI Pro (serwer MCP na bazie LEX), mosty MCP, narzędzia wspólne oraz aplikacje produkcyjne przeniesione z VPS (Nextcloud cloud.danaco-core.pl, lexai-pro).

## Kto korzysta
Usługi produkcyjne projektu na danaco-server, właściciel, konta admin i agent.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | admin | tak |
| `environments/production/cloud/` | Nextcloud cloud.danaco-core.pl: app/html, config/ (compose, override, compose.sh z --env-file /etc/danaco/secrets/danaco-core/cloud/compose.env; bez dowiązania .env), data/{files,db,redis} — z danaco-web | przeprowadzka VPS | tak |
| `environments/production/lexai-pro/` | serwer MCP lexai-pro (usługa danaco-mcp-lex, 127.0.0.1:8765): app/ (kod z danaco-data), data/baza-lex (lex.db i pozostałe pliki bazy) | przeprowadzka VPS | tak |
| `.git/` | repozytorium git projektu (opisy i układ katalogów; kod, dane i sekrety poza nim według `.gitignore`). Zawartość zarządzana przez git. | admin (08.10.2026) | tak |
| `.gitignore` | wykluczenia repozytorium projektu: dane środowisk, wydania, sekrety, zagnieżdżone repozytoria | admin (08.10.2026) | tak |
| `releases/` | wydania (przygotowane, puste do wydania końcowego); plan przełączenia w README katalogu | skrypty wydań | tak |
| `repositories/` | repozytoria Danaco Core: `mosty-mcp/` (usługa danaco-mcp, 127.0.0.1:8766), `serwer-mcp-stdio/` (MCP na stdio: healthcheck, rotacja tokenu, transport awaryjny), `baza-lex-silnik/` (API, silnik, witryna, zasilanie bazy LEX), `baza-lex-asystent-pdf/` (asystent, LexAI Pro, PDF; usługa danaco-lex-pdf), `wspolne/` (narzędzia, monitoring, design system, lustra repozytoriów). Zawartość zarządzana przez git. | przeprowadzka | tak |
| `docs/Danaco-Core-LexAI-Pro-0.1.0.zip` | paczka wydania LexAI Pro 0.1.0 | właściciel | tak |
| `docs/USTALENIA-MIGRACJA-20260911.md` | ustalenia migracji z 11.09.2026 (dokument historyczny) | właściciel | tak |

## Sprzątanie
Bez automatycznego czyszczenia; kasowanie wyłącznie przez kosz, decyzją właściciela.
