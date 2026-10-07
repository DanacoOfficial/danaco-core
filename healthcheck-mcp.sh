#!/usr/bin/env bash
# =============================================================================
# healthcheck-mcp.sh — kontrola dostępności serwera MCP Danaco LexAI Pro
# Z PERSPEKTYWY KLIENTA: wywołuje realne narzędzie MCP przez `claude -p`
# (dokładnie tak, jak robi to kanał roboczy) i sprawdza, czy wraca sensowny
# wynik — nie 401 (zły token) i nie timeout (usługa/łącze padło).
#
# UŻYCIE:
#   ./healthcheck-mcp.sh
# Zmienne środowiskowe (opcjonalne):
#   DANACO_HEALTHCHECK_MODEL     model do testu (domyślnie: haiku — tani)
#   DANACO_HEALTHCHECK_TIMEOUT   limit czasu w sekundach (domyślnie: 90)
#   DANACO_HUB_CLAUDE            ścieżka programu claude (domyślnie: z PATH)
#
# KODY WYJŚCIA:
#   0  OK — narzędzie MCP odpowiedziało poprawnie
#   3  TIMEOUT — brak odpowiedzi w limicie (usługa/łącze/serwer)
#   4  AUTORYZACJA — 401 / brak uprawnienia (rozjazd tokenu → rotacja-tokenu.sh)
#   5  NIEJEDNOZNACZNY — brak markera poprawnego wyniku w odpowiedzi
#   6  BŁĄD ŚRODOWISKA — brak programu claude
#
# WPIĘCIE CYKLICZNE (propozycja — patrz raport): timer systemd co N minut
# albo cron; NIE wpinać do obserwator_zlecen.py (plik innego agenta).
#
# Danaco Core CRS / © Danaco Holding Group
# =============================================================================
set -euo pipefail

MODEL="${DANACO_HEALTHCHECK_MODEL:-haiku}"
# Domyślnie 150 s — z zapasem na „zimny start" klienta (pierwsza inicjalizacja
# MCP/pluginów bywa wolniejsza; w stanie ustalonym wywołanie trwa ~15 s).
LIMIT="${DANACO_HEALTHCHECK_TIMEOUT:-150}"
PROG="${DANACO_HUB_CLAUDE:-claude}"
NARZEDZIE="mcp__danaco-lexai-pro__srodowisko"

command -v "$PROG" >/dev/null 2>&1 || { echo "BŁĄD: brak programu claude ($PROG)"; exit 6; }

PROMPT="Wywołaj narzędzie ${NARZEDZIE} bez argumentów. Wypisz surowy wynik."

# Uwagi do wywołania:
#  · prompt przez stdin — flaga --allowedTools jest wariadyczna i pochłonęłaby
#    pozycyjny argument-prompt (dlatego nic po niej nie stawiamy);
#  · --output-format stream-json — w strumieniu jest DOSŁOWNY wynik narzędzia
#    (tool_result), niezależnie od tego, jak model streści go w tekście; dzięki
#    temu detekcja sukcesu jest deterministyczna (marker z realnej odpowiedzi).
set +e
WYJSCIE="$(printf '%s' "$PROMPT" | timeout "${LIMIT}s" "$PROG" -p \
  --model "$MODEL" \
  --allowedTools "$NARZEDZIE" \
  --output-format stream-json --verbose 2>&1)"
KOD=$?
set -e

# Timeout polecenia `timeout` → kod 124.
if [[ "$KOD" -eq 124 ]]; then
  echo "NIEDOSTĘPNY: timeout ${LIMIT}s — serwer MCP/łącze nie odpowiada."
  exit 3
fi

# NAJPIERW sukces: pola obecne WYŁĄCZNIE w realnej, udanej odpowiedzi narzędzia
# 'srodowisko' (nie w echu nazwy narzędzia): 'narzedzia_lacznie', 'wydawca'
# albo znak firmowy wydawcy. Sprawdzamy to przed autoryzacją, bo w strumieniu
# stream-json „401" trafia się jako fragment liczb/identyfikatorów (fałszywy
# alarm) — gdy narzędzie zwróciło dane, to na pewno NIE był 401.
if grep -qE 'narzedzia_lacznie|wydawca|Danaco Core CRS' <<<"$WYJSCIE"; then
  echo "OK: serwer MCP odpowiedział poprawnie (narzędzie ${NARZEDZIE#mcp__danaco-lexai-pro__})."
  exit 0
fi

# Dopiero potem błąd autoryzacji — dopasowanie do FAKTYCZNEJ sygnatury odmowy
# (treść odpowiedzi 401 serwera to „Brak uprawnienia."), nie do samej cyfry 401.
if grep -qiE 'Brak uprawnienia|401 Unauthorized|HTTP[^0-9]{0,4}401|"?(status|code)"?[[:space:]]*:?[[:space:]]*401|Unauthorized' <<<"$WYJSCIE"; then
  echo "AUTORYZACJA: 401 / brak uprawnienia — prawdopodobny rozjazd tokenu."
  echo "  Napraw: /opt/danaco/mcp-server/rotacja-tokenu.sh"
  exit 4
fi

echo "NIEJEDNOZNACZNY: brak markera poprawnego wyniku (kod claude=${KOD})."
echo "── ostatnie linie odpowiedzi ─────────────────────────────────────────"
tail -n 12 <<<"$WYJSCIE"
exit 5
