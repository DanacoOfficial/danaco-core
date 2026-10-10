# danaco-core/environments/production/lexai-pro

## Cel
Serwer MCP LexAI Pro (usługa `danaco-mcp-lex`, 127.0.0.1:8765) i jego dane.

## Kto korzysta
Usługa `danaco-mcp-lex` (konto `danaco-system`), usługa `danaco-lex-pdf` (dane `pdf/`), e-kancelaria przez most MCP.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten opis | admin (porządek katalogów 10.10.2026) | tak |
| `app/` | kod serwera LexAI Pro z własnym środowiskiem `.danaco-venv`. Zawartość zarządzana przez wdrożenie z repositories/baza-lex-asystent-pdf. | przeprowadzka VPS | tak |
| `data/` | dane: `baza-lex/` (lex.db i eksporty), `pdf/` (usługa danaco-lex-pdf), `serwis/` (dom konta danaco-serwis). Zawartość zarządzana przez usługi LexAI Pro. | przeprowadzka VPS | tak |

## Sprzątanie
Bazy nie czyści się automatycznie; zmiany tylko przez wdrożenie.
