# /danaco-server/danaco-projects/danaco-core/repositories — repozytoria Danaco Core

## Cel
Repozytoria kodu projektu Danaco Core (źródła, z których wdrażane są środowiska w `../environments/`). Każdy podkatalog jest osobnym repozytorium git; tutaj tylko je zbieramy.

## Kto korzysta
Administrator i agenci budujący wydania; wdrożenia czytają wyłącznie wskazane repozytorium.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten opis | admin | tak |
| `mosty-mcp/` | usługa danaco-mcp (127.0.0.1:8766). Zawartość zarządzana przez git (repozytorium). | przeprowadzka | tak |
| `serwer-mcp-stdio/` | MCP na stdio: healthcheck, rotacja tokenu, transport awaryjny. Zawartość zarządzana przez git (repozytorium). | przeprowadzka | tak |
| `baza-lex-silnik/` | API, silnik, witryna i zasilanie bazy LEX. Zawartość zarządzana przez git (repozytorium). | przeprowadzka | tak |
| `baza-lex-asystent-pdf/` | asystent, LexAI Pro i PDF (usługa danaco-lex-pdf). Zawartość zarządzana przez git (repozytorium). | przeprowadzka | tak |
| `wspolne/` | narzędzia, monitoring, design system, lustra repozytoriów. Zawartość zarządzana przez git (repozytorium). | przeprowadzka | tak |

## Sprzątanie
Nic nie jest czyszczone automatycznie; repozytorium usuwa do kosza wyłącznie właściciel.
