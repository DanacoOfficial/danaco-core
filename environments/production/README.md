# /danaco-server/danaco-projects/danaco-core/environments/production

## Cel
Produkcja aplikacji danaco-core przeniesionych z VPS.

## Kto korzysta
Usługi produkcyjne przeniesione z VPS (danaco-web, danaco-data, danaco-system), właściciel, konta admin i agent.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | przeprowadzka VPS | tak |
| `cloud/` | Nextcloud cloud.danaco-core.pl (app/html, config/, data/{files,db,redis}); kontenery danaco-core-cloud-{app,db,redis} (127.0.0.1:8201), zadania w tle: timer danaco-core-cloud-cron (cron.php co 5 min) | przeprowadzka VPS | tak |
| `lexai-pro/` | serwer MCP lexai-pro na lex.db (app/, data/baza-lex) | przeprowadzka VPS | tak |
| `cloud/app/scripts/kopia-bazy.sh` | dobowa kopia bazy nextcloud (pg_dump -Fc z danaco-core-cloud-db-1, kontrola pg_restore -l) i config.php; timer danaco-core-cloud-kopia (02:50 UTC, Persistent) | fala 2 audytu 07.10.2026 | tak |
| `cloud/data/kopie/` | kopie: nextcloud-<dzień>.dump, config-<dzień>.php (rotacja 7 dni przez nadpisanie; katalog 2770, pliki 0640 - config.php zawiera sekrety; bez plików użytkowników data/files). Odtworzenie: komentarz w kopia-bazy.sh | timer danaco-core-cloud-kopia | tak |
| `cloud/app/html/` | kod Nextcloud (wolumen kontenera danaco-core-cloud-app). Zawartość zarządzana przez Nextcloud (obraz kontenera). | przeprowadzka VPS | tak |
| `cloud/data/db/` | dane PostgreSQL Nextcloud. Zawartość zarządzana przez PostgreSQL (kontener danaco-core-cloud-db). | przeprowadzka VPS | tak |
| `cloud/data/files/` | pliki użytkowników Nextcloud. Zawartość zarządzana przez Nextcloud. | przeprowadzka VPS | tak |
| `cloud/data/redis/` | dane Redis Nextcloud. Zawartość zarządzana przez Redis (kontener danaco-core-cloud-redis). | przeprowadzka VPS | tak |
| `cloud/config/docker-compose.yml`, `cloud/config/docker-compose.override.yml` | definicja kontenerów Nextcloud i nakładka wolumenów | przeprowadzka VPS | tak |
| `cloud/config/compose.sh` | uruchamia docker compose stosu przez `sudo ./compose.sh ...` z `--env-file /etc/danaco/secrets/danaco-core/cloud/compose.env` (plik root 0600; w katalogu nie ma dowiązania `.env`) | admin (11.10.2026) | tak |

## Sprzątanie
Bez automatycznego czyszczenia; kasowanie wyłącznie przez kosz, decyzją właściciela.
