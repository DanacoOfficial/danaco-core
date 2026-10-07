#!/usr/bin/env bash
# =============================================================================
# uruchom-stdio.sh — awaryjne uruchomienie serwera MCP w transporcie stdio.
#
# Fallback, gdy pada transport HTTP (usługa danaco-mcp.service, bramka Caddy,
# port 8760). W trybie stdio klient (Claude Code) sam uruchamia serwer jako
# proces potomny i rozmawia z nim przez stdin/stdout — bez HTTP, bez bramki,
# bez tokenu Bearer (uwierzytelnienie HTTP nie występuje).
#
# Konfiguracja pochodzi z jednego źródła prawdy — pliku .env usługi —
# dlatego NIE trzeba powielać sekretów (DANACO_LEX_TOKEN itd.) w ~/.claude.json.
#
# Wpięcie w kliencie: patrz TRANSPORT-AWARYJNY.md (wpis mcpServers typu stdio
# wskazujący na ten skrypt).
#
# Danaco Core CRS / © Danaco Holding Group
# =============================================================================
set -euo pipefail

KATALOG="/opt/danaco/mcp-server"
PLIK_ENV="${KATALOG}/.env"
PYTHON="${KATALOG}/.venv/bin/python"

[[ -f "$PLIK_ENV" ]] || { echo "BŁĄD: brak $PLIK_ENV" >&2; exit 1; }
[[ -x "$PYTHON" ]]   || { echo "BŁĄD: brak interpretera $PYTHON" >&2; exit 1; }

# Wczytanie konfiguracji usługi (repertorium, adres/token LEX) do środowiska.
set -a
# shellcheck disable=SC1090
. "$PLIK_ENV"
set +a

# Wymuszenie transportu stdio niezależnie od wartości w .env.
export DANACO_MCP_TRANSPORT=stdio

cd "$KATALOG"
exec "$PYTHON" serwer/start.py
