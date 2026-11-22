#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# Kontrola calosci danaco-lex.pl — uruchamiac z danaco-data.
# Sprawdza wszystkie trzy warstwy: baze (danaco-data), silnik (danaco-system)
# i witryne (danaco-web) oraz to, ze zadna z nich nie jest wystawiona szerzej,
# niz powinna.
set -uo pipefail

SYSTEM="ubuntu@10.66.0.1"
WEB="ubuntu@10.66.0.3"
ADRES="https://danaco-lex.pl"
OK=0
BLEDY=0
POMINIETE=0
# Kontrole API LEX (jedyny proces z indeksem po konsolidacji 05.09.2026) —
# wspolna biblioteka z alarm.sh; zmienne LEX_API/LEX_MOSTY pozwalaja na probe
# wobec stagingu bez dotykania produkcji.
. "$(dirname "$(readlink -f "$0")")/lex_api_kontrole.sh"

sprawdz() {
    local opis="$1"; shift
    if "$@" >/dev/null 2>&1; then
        printf '%-52s OK\n' "$opis"; OK=$((OK+1))
    else
        printf '%-52s BLAD\n' "$opis"; BLEDY=$((BLEDY+1))
    fi
}

kod() {  # kod <oczekiwany> <url>
    local chce="$1" url="$2"
    [ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "$url")" = "$chce" ]
}

echo "== API LEX — jedyny proces z indeksem (danaco-data) =="
sprawdz "usluga danaco-lex-api aktywna" systemctl is-active --quiet "$LEX_USLUGA"
sprawdz "nasluch 10.66.0.2:8761" bash -c "ss -ltn | grep -q '10.66.0.2:8761'"
ZDROWIE="$(lex_zdrowie || echo '')"
sprawdz "GET /zdrowie odpowiada (JSON, ok:true)" bash -c "grep -q '\"ok\": true' <<<'$ZDROWIE'"
ROZGRZEWKA="$(lex_pole "$ZDROWIE" rozgrzewka_trwa)"
CZAS_PRACY="$(lex_pole "$ZDROWIE" czas_pracy_s | cut -d. -f1)"
if [ "$ROZGRZEWKA" = "true" ]; then
    # Stan przejsciowy po restarcie (80-100 s): nie jest bledem, o ile nie trwa
    # dluzej niz 10 min — wtedy indeks sie nie zbudowal.
    if [ "${CZAS_PRACY:-0}" -gt 600 ]; then
        printf '%-52s BLAD\n' "rozgrzewka utknela (proces pracuje ${CZAS_PRACY}s)"; BLEDY=$((BLEDY+1))
    else
        printf '%-52s ROZGRZEWKA (%ss od startu)\n' "indeks jeszcze sie buduje — stan przejsciowy" "${CZAS_PRACY:-?}"
    fi
else
    sprawdz "nawigator i indeks gotowe (/zdrowie gotowy:true)" bash -c "[ \"$(lex_pole "$ZDROWIE" gotowy)\" = true ]"
fi
sprawdz "POST /artykul KC 415 znaleziono:true w < 5 s" lex_artykul_ok 5
if [ "$ROZGRZEWKA" = "true" ]; then
    printf '%-52s POMINIETO (rozgrzewka)\n' "POST /szukaj_pakiet trasa hybryda w < 30 s"; POMINIETE=$((POMINIETE+1))
else
    sprawdz "POST /szukaj_pakiet trasa hybryda w < 30 s" lex_szukaj_ok 30
fi
FD="$(lex_fd "$ZDROWIE")"
sprawdz "deskryptory procesu <= $LEX_FD_PROG (jest: ${FD:-?})" bash -c "[ -n '$FD' ] && [ '$FD' -le '$LEX_FD_PROG' ]"
sprawdz "cgroup: brak oom_kill (memory.events)" bash -c "[ \"$(lex_memory_event oom_kill)\" = 0 ]"
MAXY="$(lex_memory_event max)"
PLIK_MAXY="$(dirname "$(readlink -f "$0")")/znaczniki/stan_memory_max"
POPRZ_MAXY="$(cat "$PLIK_MAXY" 2>/dev/null || echo "${MAXY:-0}")"
sprawdz "cgroup: memory.events max bez przyrostu (jest: ${MAXY:-?}, bylo: $POPRZ_MAXY)" bash -c "[ -n '$MAXY' ] && [ '$MAXY' -le '$POPRZ_MAXY' ]"
[ -n "$MAXY" ] && echo "$MAXY" > "$PLIK_MAXY"
sprawdz "NRestarts = 0 (jest: $(lex_nrestarts))" bash -c "[ \"$(lex_nrestarts)\" = 0 ]"
sprawdz "dziennik 30 min: brak Traceback (jest: $(lex_dziennik_ile Traceback))" bash -c "[ \"$(lex_dziennik_ile Traceback)\" -eq 0 ]"
sprawdz "dziennik 30 min: < 20 odpowiedzi 503 (jest: $(lex_dziennik_ile ' 503 '))" bash -c "[ \"$(lex_dziennik_ile ' 503 ')\" -lt 20 ]"
sprawdz "API nieosiagalne z sieci publicznej" bash -c "! curl -s --max-time 5 http://162.19.226.145:8761/zdrowie"

echo
echo "== Mosty MCP do bazy prawa (danaco-data) =="
sprawdz "usluga most-pp (8012) aktywna" systemctl is-active --quiet danaco-lex-most-pp
sprawdz "usluga most-ekancelaria (8013) aktywna" systemctl is-active --quiet danaco-lex-most-ekancelaria
sprawdz "usluga most-witryna (8014) aktywna" systemctl is-active --quiet danaco-lex-most-witryna
sprawdz "nasluch 10.66.0.2:8014" bash -c "ss -ltn | grep -q '10.66.0.2:8014'"
for MOST in $LEX_MOSTY; do
    if [ "$ROZGRZEWKA" = "true" ]; then
        sprawdz "most $MOST: lex_artykul przez API" lex_most_ok "$MOST"
        printf '%-52s POMINIETO (rozgrzewka)\n' "most $MOST: lex_szukaj"; POMINIETE=$((POMINIETE+1))
    else
        sprawdz "most $MOST: lex_artykul + lex_szukaj przez API" lex_most_ok "$MOST" --szukaj
    fi
done
sprawdz "baza lex.db na miejscu" test -s /srv/danaco/baza-lex/dane/lex.db
# Dziennik WAL rosnie do rozmiaru najdluzszej transakcji i sam nie maleje.
# 07.09.2026 zastano 26 GB przy 768 zywych ramkach: zabralo miejsce potrzebne
# kopii bazy i obciazalo kazdy odczyt. Prog 4 GiB lapie rozdecie, nie prace.
# Plik indeksu ANN wskazany w lex_konfig musi istniec. 07.09.2026 klucz
# `ann.plik` wskazywal sciezke usunieta przy konsolidacji: po restarcie API
# kazde zapytanie znaczeniowe szlo skanem vec0 (28 s zamiast 2,5 s), a zaden
# dziennik tego nie mowil. Ta bramka lapie przyczyne, nie skutek.
ANN_PLIK="$(sqlite3 -readonly /srv/danaco/baza-lex/dane/lex.db \
    "SELECT wartosc FROM lex_konfig WHERE klucz='ann.plik'" 2>/dev/null)"
sprawdz "plik indeksu ANN z lex_konfig istnieje" \
    bash -c "[ -n '$ANN_PLIK' ] && [ -s '$ANN_PLIK' ]"
WAL_B="$(stat -c %s /srv/danaco/baza-lex/dane/lex.db-wal 2>/dev/null || echo 0)"
sprawdz "dziennik WAL <= 4 GiB (jest: $((WAL_B / 1073741824)) GiB)" \
    bash -c "[ '$WAL_B' -le 4294967296 ]"
sprawdz "most nieosiagalny z sieci publicznej" bash -c "! curl -s --max-time 5 http://162.19.226.145:8014/mcp"

echo
echo "== Silnik wyszukiwarki (danaco-system) =="
sprawdz "usluga silnika aktywna" ssh -o BatchMode=yes "$SYSTEM" "systemctl is-active --quiet danaco-lex-search-service"
sprawdz "nasluch 10.66.0.1:8793" ssh -o BatchMode=yes "$SYSTEM" "ss -ltn | grep -q '10.66.0.1:8793'"
# Silnik celowo wpuszcza wylacznie danaco-web (ufw), wiec z danaco-data pytamy
# o niego przez danaco-system — inaczej kontrola zglaszalaby blad tam, gdzie
# dziala zamierzona zapora.
sprawdz "stan silnika odpowiada" ssh -o BatchMode=yes "$SYSTEM" "curl -s --max-time 10 http://10.66.0.1:8793/stan | grep -q model"
sprawdz "silnik odrzuca bez sekretu" ssh -o BatchMode=yes "$SYSTEM" "[ \"\$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 -X POST http://10.66.0.1:8793/szukaj -d '{}')\" = 401 ]"
sprawdz "cztery konta w rotacji" ssh -o BatchMode=yes "$SYSTEM" "curl -s --max-time 10 http://10.66.0.1:8793/stan | grep -q '\"profile\": 4'"
sprawdz "silnik nieosiagalny z danaco-data" bash -c "! curl -s --max-time 5 http://10.66.0.1:8793/stan"

echo
echo "== Pokrycie indeksu pelnotekstowego (danaco-data) =="
# 05.09.2026: 1 044 artykuly aktow o roli „reprezentant tekstu jednolitego" wypadly
# z fts_artykuly i nikt tego nie zmierzyl. Ta kontrola liczy artykuly aktow
# NIEKOPIOWYCH, ktorych nie ma w indeksie. Kopie t.j. sa poza indeksem celowo.
LUKA_FTS="$(python3 - <<'PY' 2>/dev/null
import sqlite3
con = sqlite3.connect("file:/srv/danaco/baza-lex/dane/lex.db?mode=ro", uri=True)
con.execute("PRAGMA busy_timeout=120000")
print(con.execute("""
  SELECT count(*) FROM artykuly a
   WHERE a.akt_skrot IN (SELECT skrot FROM akty
                          WHERE rola_tj IS NULL OR rola_tj='reprezentant tekstu jednolitego')
     AND NOT EXISTS (SELECT 1 FROM fts_artykuly_docsize d WHERE d.id = a.id)""").fetchone()[0])
PY
)"
# Prog, nie zero: dlug 1 044 jest znany, zmierzony i zapisany (RAPORT-WDROZENIA-AUDYTOW
# 05.09.2026, poz. A6). Zglaszanie go co godzine jako bledu zaslonilo by to, po co ta
# kontrola powstala — wykrycie NASTEPNEGO cichego wypadniecia z indeksu. Po dograniu
# 1 044 artykulow obnizyc prog do 0.
LEX_FTS_LUKA_PROG="${LEX_FTS_LUKA_PROG:-1044}"
sprawdz "artykuly niekopiowe poza FTS <= $LEX_FTS_LUKA_PROG (jest: ${LUKA_FTS:-?})" \
    bash -c "[ -n '$LUKA_FTS' ] && [ '$LUKA_FTS' -le '$LEX_FTS_LUKA_PROG' ]"

echo
echo "== Warstwy pochodne bazy (danaco-data) =="
# 07.09.2026 (sprostowanie 34j-34p): graf powolan, autorytet i linie nie mialy
# timera i stanely — graf na id 3 159 029, linie z 06.09. Te kontrole mierza,
# czy potok jakosci (jakosc_dograj.sh co godzine, jakosc_dobowa.sh 04:30) nadaza.
WARSTWY="$(python3 - <<'PY' 2>/dev/null
import sqlite3, datetime
con = sqlite3.connect("file:/srv/danaco/baza-lex/dane/lex.db?mode=ro", uri=True)
con.execute("PRAGMA busy_timeout=120000")
zw = con.execute("SELECT wartosc FROM lex_konfig WHERE klucz='graf_powolan.max_id'").fetchone()
mx = con.execute("SELECT MAX(id) FROM orzeczenia").fetchone()[0] or 0
graf = mx - int(zw[0]) if zw and str(zw[0]).isdigit() else -1
aut = sqlite3.connect("file:/srv/danaco/baza-lex/dane/lex_autorytet.db?mode=ro", uri=True)
def wiek(sql):
    try:
        t = aut.execute(sql).fetchone()[0]
        return int((datetime.datetime.now(datetime.UTC) - datetime.datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.UTC)).total_seconds() // 3600)
    except Exception:
        return -1
print(graf, wiek("SELECT MAX(policzono) FROM linia_wyliczona"), wiek("SELECT MAX(policzono) FROM orzeczenia_autorytet"))
PY
)"
read -r GRAF_ZALEGLOSC LINIE_H AUT_H <<< "${WARSTWY:--1 -1 -1}"
sprawdz "graf powolan: znak wodny nie dalej niz 5000 id od MAX(orzeczenia) (jest: $GRAF_ZALEGLOSC)" \
    bash -c "[ '$GRAF_ZALEGLOSC' -ge 0 ] && [ '$GRAF_ZALEGLOSC' -le 5000 ]"
sprawdz "linie orzecznicze przeliczone < 48 h (wiek: ${LINIE_H} h)" \
    bash -c "[ '$LINIE_H' -ge 0 ] && [ '$LINIE_H' -lt 48 ]"
sprawdz "autorytet orzeczen przeliczony < 48 h (wiek: ${AUT_H} h)" \
    bash -c "[ '$AUT_H' -ge 0 ] && [ '$AUT_H' -lt 48 ]"
sprawdz "timer jakosc_dobowa aktywny" systemctl is-active --quiet danaco-lex-jakosc-dobowa.timer
sprawdz "timer jakosc_dograj aktywny" systemctl is-active --quiet danaco-lex-jakosc-dograj.timer

echo
echo "== Zaplecze produktu (danaco-system, danaco-data) =="
sprawdz "usluga kont aktywna" ssh -o BatchMode=yes "$SYSTEM" "systemctl is-active --quiet danaco-lex-konta-witryna"
sprawdz "konta: stan odpowiada i SMTP skonfigurowany" ssh -o BatchMode=yes "$SYSTEM" "curl -s --max-time 10 http://10.66.0.1:8794/stan | grep -q '\"smtp_skonfigurowany\": true'"
sprawdz "konta: kolejka poczty bez zaleglosci > 1 h" ssh -o BatchMode=yes "$SYSTEM" "curl -s --max-time 10 http://10.66.0.1:8794/stan | python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(0 if d[\"poczta_najstarszy_s\"] < 3600 else 1)'"
sprawdz "konta odrzucaja bez sekretu" ssh -o BatchMode=yes "$SYSTEM" "[ \"\$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 -X POST http://10.66.0.1:8794/sesja -d '{}')\" = 403 ]"
sprawdz "usluga PDF aktywna" ssh -o BatchMode=yes "$SYSTEM" "systemctl is-active --quiet danaco-lex-pdf && curl -s --max-time 10 http://10.66.0.1:8796/stan | grep -q danaco-lex-pdf"
sprawdz "poczta serwisowa: Stalwart czynny, submission 587" ssh -o BatchMode=yes "$SYSTEM" "systemctl is-active --quiet danaco-hotmail && ss -ltn | grep -q ':587 '"
sprawdz "usluga odczytu repozytorium aktywna" systemctl is-active --quiet danaco-lex-repo
sprawdz "repozytorium: baza czyta akty (dane, nie proces)" bash -c "curl -s --max-time 15 http://10.66.0.2:8015/stan | python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(0 if d.get(\"akty\",0) > 30000 else 1)'"
sprawdz "repozytorium odrzuca bez sekretu" bash -c "[ \"\$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 http://10.66.0.2:8015/akty)\" = 403 ]"
sprawdz "DKIM danaco-lex.pl w DNS" bash -c "dig +short TXT v1-ed25519-20260818._domainkey.danaco-lex.pl | grep -q DKIM1"
sprawdz "DMARC danaco-lex.pl w DNS (czeka na Operatora)" bash -c "dig +short TXT _dmarc.danaco-lex.pl | grep -q DMARC1"

echo
echo "== Witryna (danaco-web) =="
sprawdz "usluga witryny aktywna" ssh -o BatchMode=yes "$WEB" "systemctl is-active --quiet danaco-lex-witryna"
sprawdz "nasluch 127.0.0.1:3300" ssh -o BatchMode=yes "$WEB" "ss -ltn | grep -q '127.0.0.1:3300'"
sprawdz "strona glowna 200" kod 200 "$ADRES/"
sprawdz "wyszukiwarka 200" kod 200 "$ADRES/szukaj"
sprawdz "dokumentacja 200" kod 200 "$ADRES/dokumentacja"
sprawdz "mapa witryny 200" kod 200 "$ADRES/sitemap.xml"
sprawdz "stan uslugi widzi silnik" bash -c "curl -s --max-time 15 $ADRES/api/stan | grep -q '\"silnik\":\"sprawny\"'"
sprawdz "wyszukiwanie odrzuca obce zrodlo" bash -c "[ \"\$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 -X POST $ADRES/api/szukaj -H 'Origin: https://obcy.example' -H 'Content-Type: application/json' -d '{\"pytanie\":\"x\"}')\" = 403 ]"
sprawdz "bramka: /szukaj bez sesji zaprasza do konta" bash -c "curl -s --max-time 15 $ADRES/szukaj | grep -q 'po zalogowaniu'"
sprawdz "bramka: /repo bez sesji zaprasza do konta" bash -c "curl -s --max-time 15 $ADRES/repo | grep -q 'po zalogowaniu'"
sprawdz "bramka: /panel bez sesji przekierowuje" bash -c "[ \"\$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 $ADRES/panel)\" = 307 ]"
sprawdz "wyszukiwanie bez sesji: 401" bash -c "[ \"\$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 -X POST $ADRES/api/szukaj -H 'Origin: $ADRES' -H 'Content-Type: application/json' -d '{\"pytanie\":\"x\"}')\" = 401 ]"
sprawdz "webhook platnosci odrzuca obcy podpis" bash -c "[ \"\$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 -X POST $ADRES/api/platnosci/webhook -d '{}')\" = 400 ]"
sprawdz "rejestracja 200" kod 200 "$ADRES/rejestracja"
sprawdz "cennik 200" kod 200 "$ADRES/cennik"
sprawdz "www przekierowuje na kanoniczny" bash -c "curl -s -o /dev/null -w '%{redirect_url}' --max-time 15 https://www.danaco-lex.pl/ | grep -q '^https://danaco-lex.pl/'"

echo
echo "Wynik: $OK OK, $BLEDY bledow, $POMINIETE pominietych (rozgrzewka)"
[ "$BLEDY" -eq 0 ]
