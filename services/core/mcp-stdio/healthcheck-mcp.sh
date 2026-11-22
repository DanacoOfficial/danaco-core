#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# =============================================================================
# healthcheck-mcp.sh — kontrola dostępności serwera MCP Danaco Core LexAI Pro
# (usługa danaco-mcp, 127.0.0.1:8766, za Caddy https://mcp.danaco-core.pl/mcp).
#
# Z PERSPEKTYWY KLIENTA: pełny przebieg protokołu MCP (initialize →
# notifications/initialized → tools/call `srodowisko`) i sprawdzenie, czy
# wraca poprawny wynik — nie 401 (zły token) i nie timeout.
#
# Po przeprowadzce (audyt 07.10.2026): dawna wersja wołała `claude -p`
# z narzędziem mcp__danaco-lexai-pro__srodowisko, którego żadne konto nie ma
# skonfigurowanego, i szukała markerów nieobecnych w obecnej odpowiedzi
# (zawsze kończyła się kodem 5). Teraz rozmawia z serwerem bezpośrednio.
#
# Zmienne środowiskowe (opcjonalne):
#   DANACO_HEALTHCHECK_URL      adres MCP (domyślnie https://mcp.danaco-core.pl/mcp)
#   DANACO_HEALTHCHECK_TIMEOUT  limit czasu jednego żądania w s (domyślnie 30)
#   DANACO_MCP_TOKEN            token Bearer; gdy pusty — z pliku
#   DANACO_MCP_PLIK_ENV         (domyślnie /etc/danaco/mcp-lexai-pro.env, czytelny
#                               dla root i grupy danaco-lex-api-service)
#
# KODY WYJŚCIA (zgodne z owijką danaco-pilot healthcheck-cron.sh):
#   0  OK — narzędzie MCP odpowiedziało poprawnie
#   3  TIMEOUT / brak połączenia
#   4  AUTORYZACJA — 401 / brak uprawnienia (rozjazd tokenu)
#   5  NIEJEDNOZNACZNY — odpowiedź bez poprawnego wyniku narzędzia
#   6  BŁĄD ŚRODOWISKA — brak curl albo brak dostępu do tokenu
#
# Danaco Core CRS / © Danaco Holding Group
# =============================================================================
set -uo pipefail

URL="${DANACO_HEALTHCHECK_URL:-https://mcp.danaco-core.pl/mcp}"
LIMIT="${DANACO_HEALTHCHECK_TIMEOUT:-30}"
PLIK_ENV="${DANACO_MCP_PLIK_ENV:-/etc/danaco/mcp-lexai-pro.env}"

command -v curl >/dev/null 2>&1 || { echo "BŁĄD: brak programu curl"; exit 6; }

TOKEN="${DANACO_MCP_TOKEN:-}"
if [[ -z "$TOKEN" ]]; then
  if [[ -r "$PLIK_ENV" ]]; then
    TOKEN="$(grep -m1 '^DANACO_MCP_TOKEN=' "$PLIK_ENV" | cut -d= -f2- | tr -d '"'"'"' ')"
  fi
fi
[[ -n "$TOKEN" ]] || { echo "BŁĄD ŚRODOWISKA: brak tokenu (DANACO_MCP_TOKEN ani czytelnego $PLIK_ENV)"; exit 6; }

NAGL="$(mktemp)"; trap 'rm -f "$NAGL"' EXIT
wolaj() {  # $1 = treść JSON-RPC, $2 = identyfikator sesji (opcjonalny)
  curl -sS -m "$LIMIT" -D "$NAGL" -o - -w '\n%{http_code}' -X POST "$URL" \
    -H "Authorization: Bearer $TOKEN" \
    -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
    ${2:+-H "Mcp-Session-Id: $2"} -d "$1" 2>&1
}
kod_http() { tail -n1 <<<"$1"; }

ODP="$(wolaj '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"healthcheck-mcp","version":"2"}}}')"
KOD="$(kod_http "$ODP")"
case "$KOD" in
  200) ;;
  401|403) echo "AUTORYZACJA: HTTP $KOD — prawdopodobny rozjazd tokenu (DANACO_MCP_TOKEN w $PLIK_ENV)."; exit 4 ;;
  000|"") echo "NIEDOSTĘPNY: brak odpowiedzi w ${LIMIT}s ($URL)."; exit 3 ;;
  *) echo "NIEJEDNOZNACZNY: initialize zwróciło HTTP $KOD."; head -c 300 <<<"$ODP"; echo; exit 5 ;;
esac
SESJA="$(grep -i '^mcp-session-id:' "$NAGL" | awk '{print $2}' | tr -d '\r')"

wolaj '{"jsonrpc":"2.0","method":"notifications/initialized"}' "$SESJA" >/dev/null
ODP="$(wolaj '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"srodowisko","arguments":{}}}' "$SESJA")"
KOD="$(kod_http "$ODP")"
[[ -n "$SESJA" ]] && curl -s -m 5 -o /dev/null -X DELETE "$URL" -H "Authorization: Bearer $TOKEN" -H "Mcp-Session-Id: $SESJA"

if [[ "$KOD" == "200" ]] && grep -q 'liczba_narzedzi' <<<"$ODP" && grep -q 'awarie_rejestracji' <<<"$ODP"; then
  if grep -qE 'awarie_rejestracji[^]]*\[\]' <<<"$ODP"; then
    echo "OK: serwer MCP odpowiedział poprawnie (narzędzie srodowisko, $URL)."
    exit 0
  fi
  echo "NIEJEDNOZNACZNY: serwer odpowiada, ale zgłasza awarie rejestracji rodzin narzędzi."
  exit 5
fi
case "$KOD" in
  401|403) echo "AUTORYZACJA: HTTP $KOD przy wywołaniu narzędzia."; exit 4 ;;
  000|"") echo "NIEDOSTĘPNY: timeout wywołania narzędzia."; exit 3 ;;
esac
echo "NIEJEDNOZNACZNY: brak poprawnego wyniku narzędzia srodowisko (HTTP $KOD)."
head -c 400 <<<"$ODP"; echo
exit 5
