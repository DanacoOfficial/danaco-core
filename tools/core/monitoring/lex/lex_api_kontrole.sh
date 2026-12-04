#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# Wspólne kontrole API LEX (danaco-lex-api, 10.66.0.2:8761) dla sprawdz.sh
# i alarm.sh — naprawy po audycie 05.09.2026, etap 1 (audyt-stabilnosc rozdz. 8).
# Po konsolidacji lex-api jest JEDYNYM procesem z indeksem: jego awaria kładzie
# witrynę, trzy mosty MCP i strefę przepisów e-kancelarii. Te funkcje pytają go
# wprost (GET /zdrowie — trasa bez bazy, ms) i funkcjonalnie (POST /artykul).
#
# Zmienne (do prób bez dotykania produkcji):
#   LEX_API     adres API (domyślnie http://10.66.0.2:8761)
#   LEX_ENV     plik z DANACO_LEX_TOKEN (domyślnie /srv/danaco/baza-lex/api/.env)
#   LEX_MOSTY   lista adresów MCP (domyślnie 8012 lokalny, 8013 i 8014 na 10.66.0.2)
#   LEX_USLUGA  nazwa jednostki (domyślnie danaco-lex-api)
# Plik jest tylko biblioteką funkcji — do `source`, nie do uruchamiania.

LEX_API="${LEX_API:-http://10.66.0.2:8761}"
LEX_ENV="${LEX_ENV:-/srv/danaco/baza-lex/api/.env}"
LEX_USLUGA="${LEX_USLUGA:-danaco-lex-api}"
LEX_MOSTY="${LEX_MOSTY:-http://127.0.0.1:8012/mcp http://10.66.0.2:8013/mcp http://10.66.0.2:8014/mcp}"
LEX_PYTHON="${LEX_PYTHON:-/srv/danaco/baza-lex/dane/.venv/bin/python}"
LEX_SONDA_MOSTU="${LEX_SONDA_MOSTU:-/srv/danaco/wspolne/monitoring/lex/sonda_mostu.py}"
LEX_CGROUP="/sys/fs/cgroup/system.slice/${LEX_USLUGA}.service"
LEX_FD_PROG="${LEX_FD_PROG:-200}"

lex_token() {
    [ -r "$LEX_ENV" ] || return 1
    grep '^DANACO_LEX_TOKEN=' "$LEX_ENV" | head -1 | cut -d= -f2- | tr -d '"'"'"
}

# GET /zdrowie → JSON na stdout (pusty przy braku odpowiedzi). Limit 5 s.
lex_zdrowie() {
    local tok; tok="$(lex_token)" || return 1
    curl -s --max-time 5 -H "X-Danaco-Lex-Token: $tok" "$LEX_API/zdrowie" 2>/dev/null
}

# lex_pole <json> <klucz> → wartość (python, bez zależności); pusty gdy brak.
lex_pole() {
    python3 -c 'import json,sys
try:
    d=json.load(sys.stdin); v=d
    for k in sys.argv[1].split("."): v=v[k]
    print("" if v is None else (str(v).lower() if isinstance(v,bool) else v))
except Exception: print("")' "$2" <<<"$1" 2>/dev/null
}

# POST /artykul KC 415 → 0 gdy znaleziono:true w < limit s (domyślnie 5).
lex_artykul_ok() {
    local limit="${1:-5}" tok; tok="$(lex_token)" || return 1
    local odp
    odp="$(curl -s --max-time "$limit" -H "X-Danaco-Lex-Token: $tok" \
        -H 'Content-Type: application/json' \
        -d '{"akt":"KC","jednostka":"415"}' "$LEX_API/artykul" 2>/dev/null)" || return 1
    grep -q '"znaleziono": true' <<<"$odp"
}

# POST /szukaj_pakiet „rękojmia" → 0 gdy trasa hybryda w < limit s (domyślnie 30).
lex_szukaj_ok() {
    local limit="${1:-30}" tok; tok="$(lex_token)" || return 1
    local odp
    odp="$(curl -s --max-time "$limit" -H "X-Danaco-Lex-Token: $tok" \
        -H 'Content-Type: application/json' \
        -d '{"zapytanie":"rękojmia","limit_orzeczenia":2,"limit_przepisy":2,"limit_komentarze":1,"limit_linie":1}' \
        "$LEX_API/szukaj_pakiet" 2>/dev/null)" || return 1
    grep -q '"trasa": "hybryda"' <<<"$odp"
}

# Liczba deskryptorów procesu: z /zdrowie, a gdy brak — z /proc (ten sam użytkownik).
lex_fd() {
    local z="$1" fd
    fd="$(lex_pole "$z" fd)"
    if [ -z "$fd" ]; then
        local pid; pid="$(systemctl show "$LEX_USLUGA" -p MainPID --value 2>/dev/null)"
        [ -n "$pid" ] && [ "$pid" != 0 ] && fd="$(ls "/proc/$pid/fd" 2>/dev/null | wc -l)"
    fi
    echo "${fd:-}"
}

# memory.events cgroupu: lex_memory_event max|oom_kill → liczba (pusty gdy brak).
lex_memory_event() {
    [ -r "$LEX_CGROUP/memory.events" ] || return 1
    awk -v k="$1" '$1==k {print $2}' "$LEX_CGROUP/memory.events"
}

lex_nrestarts() {
    systemctl show "$LEX_USLUGA" -p NRestarts --value 2>/dev/null
}

# Wpisy dziennika z ostatnich 30 min: lex_dziennik_ile ' 503 ' | Traceback
lex_dziennik_ile() {
    journalctl -u "$LEX_USLUGA" --since -30min -q --no-pager 2>/dev/null | grep -c -- "$1"
}

# Sonda mostu MCP: lex_most_ok <url> [--szukaj] → 0 gdy lex_artykul (i opcjonalnie
# lex_szukaj) przez most zwraca treść. Wymaga fastmcp w .venv silnika.
lex_most_ok() {
    [ -x "$LEX_PYTHON" ] && [ -r "$LEX_SONDA_MOSTU" ] || return 1
    "$LEX_PYTHON" "$LEX_SONDA_MOSTU" "$@" >/dev/null 2>&1
}
