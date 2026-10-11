#!/bin/sh
# Uruchamia docker compose tego stosu (Nextcloud Danaco Core) ze zmiennymi z /etc/danaco/secrets.
# Zmienne CLOUD_DB_PASSWORD, CLOUD_ADMIN_USER i CLOUD_ADMIN_PASSWORD leżą w pliku sekretów; w tym katalogu nie ma
# już dowiązania .env (polecenie właściciela 11.10.2026), więc stos uruchamia się tym skryptem, np. ./compose.sh up -d.
cd "$(dirname "$0")" || exit 1
exec docker compose --env-file /etc/danaco/secrets/danaco-core/cloud/compose.env "$@"
