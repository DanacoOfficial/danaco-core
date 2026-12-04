#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# =============================================================================
# uruchom-stdio.sh — awaryjne uruchomienie serwera MCP w transporcie stdio.
#
# Fallback, gdy pada transport HTTP (usługa danaco-mcp.service, 127.0.0.1:8766,
# bramka Caddy mcp.danaco-core.pl). W trybie stdio klient (Claude Code) sam
# uruchamia serwer jako proces potomny i rozmawia z nim przez stdin/stdout —
# bez HTTP, bez bramki, bez tokenu Bearer.
#
# Po przeprowadzce (audyt 07.10.2026): uruchamia TEN SAM kod, który obsługuje
# usługa danaco-mcp (mosty-mcp/mosty/serwer-lexai-pro), zamiast dawnego
# /opt/danaco/mcp-server (VPS, nie istnieje). Konfiguracja: plik usługi
# /etc/danaco/mcp-lexai-pro.env, jeśli jest czytelny dla wywołującego
# (root / grupa danaco-lex-api-service); w przeciwnym razie narzędzia lex_* czytają
# lokalny plik bazy lex.db w trybie tylko do odczytu (DANACO_LEX_DB).
#
# Danaco Core CRS / © Danaco Holding Group
# =============================================================================
set -euo pipefail

KATALOG="/danaco-server/danaco-projects/danaco-core/mosty-mcp/mosty/serwer-lexai-pro"
PLIK_ENV="${DANACO_MCP_PLIK_ENV:-/etc/danaco/mcp-lexai-pro.env}"
PYTHON="${KATALOG}/.danaco-venv/bin/python"
LEX_DB_DOMYSLNA="/danaco-server/danaco-projects/danaco-core/environments/production/databases/lex/lex.db"

[[ -x "$PYTHON" ]] || { echo "BŁĄD: brak interpretera $PYTHON" >&2; exit 1; }

if [[ -r "$PLIK_ENV" ]]; then
  set -a
  # shellcheck disable=SC1090
  . "$PLIK_ENV"
  set +a
else
  echo "UWAGA: $PLIK_ENV nieczytelny — lex_* na lokalnym $LEX_DB_DOMYSLNA" >&2
  unset DANACO_LEX_ZDALNY
  export DANACO_LEX_DB="${DANACO_LEX_DB:-$LEX_DB_DOMYSLNA}"
fi

# Wymuszenie transportu stdio niezależnie od wartości w pliku env.
export DANACO_MCP_TRANSPORT=stdio

cd "$KATALOG"
exec "$PYTHON" serwer/server.py
