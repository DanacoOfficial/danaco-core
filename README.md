# /danaco-server/danaco-projects/danaco-core

## Cel
Projekt danaco-core: LexAI Pro (serwer MCP na bazie LEX), mosty MCP, narzędzia wspólne oraz aplikacje produkcyjne przeniesione z VPS (Nextcloud cloud.danaco-core.pl, lexai-pro).

## Kto korzysta
Usługi produkcyjne projektu na danaco-server, właściciel, konta admin i agent.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | admin | tak |
| `environments/production/cloud/` | Nextcloud cloud.danaco-core.pl: app/html, config/ (compose, override, .env → /etc/danaco/danaco-core-cloud), data/{files,db,redis} — z danaco-web | przeprowadzka VPS | tak |
| `environments/production/lexai-pro/` | serwer MCP lexai-pro (usługa danaco-mcp-lex, 127.0.0.1:8765): app/ (kod z danaco-data), data/baza-lex (lex.db i pozostałe pliki bazy) | przeprowadzka VPS | tak |
| `mosty-mcp/` | mosty MCP (usługa danaco-mcp, 127.0.0.1:8766, z mosty/serwer-lexai-pro). Zawartość zarządzana przez git. | przeprowadzka | tak |
| `serwer-mcp-stdio/` | serwer MCP na stdio z narzędziami (healthcheck, rotacja tokenu, transport awaryjny). Zawartość zarządzana przez git. | przeprowadzka | tak |
| `baza-lex-silnik/` | baza LEX: API, silnik, witryna, zasilanie, dane. Zawartość zarządzana przez git. | przeprowadzka | tak |
| `baza-lex-asystent-pdf/` | baza LEX: asystent, LexAI Pro, PDF (usługa danaco-lex-pdf z pdf/). Zawartość zarządzana przez git. | przeprowadzka | tak |
| `wspolne/` | narzędzia, monitoring, środowiska, design system i dokumentacja wspólne (lustra repozytoriów w narzedzia/lustra-repozytoriow). Zawartość zarządzana przez git (część katalogów spoza historii). | przeprowadzka | tak |
| `.venv-most/` | środowisko Pythona mostów LEX: interpreter usług danaco-lex-api, danaco-lex-repo, danaco-lex-most-{ekancelaria,pp,witryna} (kod w /danaco-server/danaco-projects/danaco-lex/most). Nie usuwać bez przepięcia tych usług. | przeprowadzka | tak |
| `Danaco-Core-LexAI-Pro-0.1.0.zip`, `USTALENIA-MIGRACJA-20260911.md` | paczka wydania LexAI Pro 0.1.0 i ustalenia migracji z 11.09.2026 | właściciel | tak |

## Sprzątanie
Bez automatycznego czyszczenia; kasowanie wyłącznie przez kosz, decyzją właściciela.
