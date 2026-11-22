#!/bin/bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# Danaco — straznik stanu e-kancelaria.app.
# Skrypt cichy: bez wyjscia i bez poczty, dopoki nie wykryje problemu.
# Kontrole: punkty koncowe HTTP, uslugi na danaco-web i danaco-system,
# waznosc certyfikatu, wolne miejsce na danaco-web.
# Tlumienie powtorzen: znacznik per typ alarmu, okno 6 godzin.
set -u

KATALOG="/srv/danaco/wspolne/monitoring/ekancelaria"
ZNACZNIKI="$KATALOG/znaczniki"
ADRES="dnaharnowicz@danaco-group.pl"
MSMTPRC="/srv/danaco/baza-lex/dane/.msmtprc"
TERAZ="$(TZ=Europe/Warsaw date '+%Y-%m-%d %H:%M')"
OKNO_TLUMIENIA=21600
PROG_CERT_DNI=21
PROG_DYSK_GB=10
PROG_WYMIANA_PROC=85
PROG_DESKRYPTORY=900
WEB="ubuntu@10.66.0.3"
SYSTEM="ubuntu@10.66.0.1"

mkdir -p "$ZNACZNIKI"
PROBLEMY=()
WYSLANE=()

wolno_wyslac() {
    local znacznik="$ZNACZNIKI/$1"
    [[ -f "$znacznik" ]] || return 0
    local wiek=$(( $(date +%s) - $(stat -c %Y "$znacznik") ))
    [[ $wiek -ge $OKNO_TLUMIENIA ]]
}

kod_http() { curl -s -o /dev/null -w '%{http_code}' --max-time 20 "$1" 2>/dev/null; }

# 1. Punkty koncowe widziane przez klienta
NIEDOSTEPNE=()
for cel in \
    "strona glowna|https://e-kancelaria.app/" \
    "api zdrowia|https://e-kancelaria.app/api/health" \
    "ikona iOS|https://e-kancelaria.app/apple-icon" \
    "przepisy KC|https://e-kancelaria.app/przepisy/kodeks-cywilny/art-415" \
    "przepisy KRO|https://e-kancelaria.app/przepisy/kodeks-rodzinny-i-opiekunczy/art-138" \
    "przepisy KPC|https://e-kancelaria.app/przepisy/kodeks-postepowania-cywilnego/art-187" \
    "Worker|https://api.e-kancelaria.app/health"
do
    NAZWA="${cel%%|*}"; URL="${cel#*|}"
    KOD="$(kod_http "$URL")"
    [[ "$KOD" == "000" || -z "$KOD" ]] && KOD="brak odpowiedzi"
    [[ "$KOD" != "200" ]] && NIEDOSTEPNE+=("${NAZWA} → ${KOD}")
done
if [[ ${#NIEDOSTEPNE[@]} -gt 0 ]] && wolno_wyslac alarm_http; then
    LISTA="$(printf '%s, ' "${NIEDOSTEPNE[@]}")"
    PROBLEMY+=("PUNKTY KONCOWE NIE ODPOWIADAJA POPRAWNIE: ${LISTA%, } (oczekiwane 200).")
    WYSLANE+=(alarm_http)
fi

# 1b. Tresc strefy przepisow. Kod 200 z pamieci podrecznej (revalidate 86400)
# przez dobe ukrywa martwe zaplecze LEX (04.09 02:00-02:25). Parametr ?kontrola=
# omija pamiec podreczna; fraza „baza Danaco LEX” jest w opisie kazdej strony artykulu.
tresc_ok() { curl -s --max-time 25 "$1?kontrola=$(date +%s)" 2>/dev/null | grep -q 'baza Danaco LEX'; }
BEZ_TRESCI=()
for cel in \
    "KC art. 415|https://e-kancelaria.app/przepisy/kodeks-cywilny/art-415" \
    "KRO art. 138|https://e-kancelaria.app/przepisy/kodeks-rodzinny-i-opiekunczy/art-138" \
    "KPC art. 187|https://e-kancelaria.app/przepisy/kodeks-postepowania-cywilnego/art-187"
do
    NAZWA="${cel%%|*}"; URL="${cel#*|}"
    tresc_ok "$URL" || BEZ_TRESCI+=("$NAZWA")
done
if [[ ${#BEZ_TRESCI[@]} -gt 0 ]] && wolno_wyslac alarm_tresc; then
    LISTA="$(printf '%s, ' "${BEZ_TRESCI[@]}")"
    PROBLEMY+=("STREFA PRZEPISOW BEZ TRESCI (zaplecze LEX nie oddaje artykulow, pamiec podreczna ukrywa awarie): ${LISTA%, }.")
    WYSLANE+=(alarm_tresc)
fi

# 2. Uslugi
MARTWE=()
BEZ_LACZNOSCI=()
# Zerwane polaczenie to nie to samo co martwa usluga. Bez tego rozroznienia
# chwilowa awaria sieci zglasza wszystkie uslugi zdalne jako niedzialajace.
lacznosc() { ssh -o BatchMode=yes -o ConnectTimeout=15 "$1" true 2>/dev/null; }
lacznosc "$WEB"    || BEZ_LACZNOSCI+=("danaco-web")
lacznosc "$SYSTEM" || BEZ_LACZNOSCI+=("danaco-system")

if lacznosc "$WEB"; then
  ssh -o BatchMode=yes -o ConnectTimeout=15 "$WEB" 'systemctl is-active --quiet e-kancelaria' 2>/dev/null || MARTWE+=("e-kancelaria.service na danaco-web")
  ssh -o BatchMode=yes -o ConnectTimeout=15 "$WEB" 'systemctl is-active --quiet nginx' 2>/dev/null || MARTWE+=("nginx na danaco-web")
fi
if ssh -o BatchMode=yes -o ConnectTimeout=15 "$WEB" 'systemctl list-unit-files ekancelaria-most.service >/dev/null 2>&1 && systemctl is-enabled --quiet ekancelaria-most' 2>/dev/null; then
    ssh -o BatchMode=yes -o ConnectTimeout=15 "$WEB" 'systemctl is-active --quiet ekancelaria-most' 2>/dev/null || MARTWE+=("ekancelaria-most.service na danaco-web")
fi
if ssh -o BatchMode=yes -o ConnectTimeout=15 "$SYSTEM" 'systemctl list-unit-files ekancelaria-silnik.service >/dev/null 2>&1 && systemctl is-enabled --quiet ekancelaria-silnik' 2>/dev/null; then
    ssh -o BatchMode=yes -o ConnectTimeout=15 "$SYSTEM" 'systemctl is-active --quiet ekancelaria-silnik' 2>/dev/null || MARTWE+=("ekancelaria-silnik.service na danaco-system")
fi

# Strefa przepisow (most na danaco-web + most LEX na danaco-data)
if ssh -o BatchMode=yes -o ConnectTimeout=15 "$WEB" 'systemctl list-unit-files ekancelaria-most-przepisy.service >/dev/null 2>&1 && systemctl is-enabled --quiet ekancelaria-most-przepisy' 2>/dev/null; then
    ssh -o BatchMode=yes -o ConnectTimeout=15 "$WEB" 'systemctl is-active --quiet ekancelaria-most-przepisy' 2>/dev/null || MARTWE+=("ekancelaria-most-przepisy.service na danaco-web")
fi
# Trzy odczyty, nie jeden: pojedyncze `is-active` potrafi zawiesc przy
# obciazonym hoscie i wyslac list o martwej usludze, ktora zyje (07.09.2026,
# falszywy alarm o most-witryna — ta sama poprawka w monitoring/lex/alarm.sh).
lex_most_nieczynny() {
    local i
    for i in 1 2 3; do
        systemctl is-active --quiet danaco-lex-most-ekancelaria 2>/dev/null && return 1
        [ "$i" -lt 3 ] && sleep 2
    done
    return 0
}
if systemctl list-unit-files danaco-lex-most-ekancelaria.service >/dev/null 2>&1 && systemctl is-enabled --quiet danaco-lex-most-ekancelaria 2>/dev/null; then
    lex_most_nieczynny && MARTWE+=("danaco-lex-most-ekancelaria.service na danaco-data")
fi
# Most ma Restart=on-failure i wraca w sekundy — is-active go nie zdradzi.
# Pilnujemy skumulowanego licznika restartow miedzy kontrolami (5 zabic OOM 04.09 bez sladu).
LICZNIK="$ZNACZNIKI/.restarty-most-ekancelaria"
RESTARTY_TERAZ="$(systemctl show danaco-lex-most-ekancelaria -p NRestarts --value 2>/dev/null || echo 0)"
RESTARTY_POPRZEDNIO="$(cat "$LICZNIK" 2>/dev/null || echo "$RESTARTY_TERAZ")"
if [[ "$RESTARTY_TERAZ" =~ ^[0-9]+$ && "$RESTARTY_POPRZEDNIO" =~ ^[0-9]+$ && "$RESTARTY_TERAZ" -gt "$RESTARTY_POPRZEDNIO" ]] && wolno_wyslac alarm_restarty; then
    PROBLEMY+=("MOST LEX E-KANCELARII RESTARTOWAL SIE $((RESTARTY_TERAZ-RESTARTY_POPRZEDNIO)) raz(y) od ostatniej kontroli (licznik $RESTARTY_TERAZ).")
    WYSLANE+=(alarm_restarty)
fi
echo "$RESTARTY_TERAZ" > "$LICZNIK"

if [[ ${#BEZ_LACZNOSCI[@]} -gt 0 ]] && wolno_wyslac alarm_lacznosc; then
    LISTA_L="$(printf '%s, ' "${BEZ_LACZNOSCI[@]}")"
    PROBLEMY+=("BRAK LACZNOSCI SSH: ${LISTA_L%, }. Stanu uslug na tych serwerach nie dalo sie sprawdzic.")
    WYSLANE+=(alarm_lacznosc)
fi

if [[ ${#MARTWE[@]} -gt 0 ]] && wolno_wyslac alarm_uslugi; then
    LISTA="$(printf '%s, ' "${MARTWE[@]}")"
    PROBLEMY+=("USLUGI NIE DZIALAJA: ${LISTA%, }.")
    WYSLANE+=(alarm_uslugi)
fi

# 3. Waznosc certyfikatu
KONIEC="$(echo | openssl s_client -connect e-kancelaria.app:443 -servername e-kancelaria.app 2>/dev/null | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2)"
if [[ -n "$KONIEC" ]]; then
    DNI=$(( ( $(date -d "$KONIEC" +%s) - $(date +%s) ) / 86400 ))
    if [[ $DNI -lt $PROG_CERT_DNI ]] && wolno_wyslac alarm_certyfikat; then
        PROBLEMY+=("CERTYFIKAT WYGASA ZA $DNI DNI ($KONIEC).")
        WYSLANE+=(alarm_certyfikat)
    fi
fi

# 4. Wolne miejsce na danaco-web
WOLNE_GB="$(ssh -o BatchMode=yes -o ConnectTimeout=15 "$WEB" "df --output=avail -BG / | tail -1 | tr -dc '0-9'" 2>/dev/null)"
if [[ -n "$WOLNE_GB" && "$WOLNE_GB" -lt "$PROG_DYSK_GB" ]] && wolno_wyslac alarm_dysk; then
    PROBLEMY+=("MALO MIEJSCA NA danaco-web: ${WOLNE_GB} GB (prog ${PROG_DYSK_GB} GB).")
    WYSLANE+=(alarm_dysk)
fi

# 5. Pamiec na danaco-data. Baza prawa wazy ponad 100 GB i przy braku pamieci
#    SQLite nie otwiera nowych polaczen. Awaria jest wtedy czesciowa: watki
#    z juz otwartym polaczeniem odpowiadaja dalej, wiec pojedyncza sonda HTTP
#    moze jej nie zobaczyc. Miary "wolne" i "dostepne" tego nie rozroznily
#    (2773 MB dostepnych w chwili awarii 04.09) - rozroznila tylko wymiana.
WYMIANA_PROC="$(free -m | awk 'NR==3{if ($2>0) printf "%d", $3*100/$2; else print 0}')"
if [[ -n "$WYMIANA_PROC" && "$WYMIANA_PROC" -ge "$PROG_WYMIANA_PROC" ]] && wolno_wyslac alarm_wymiana; then
    PROBLEMY+=("PRZESTRZEN WYMIANY NA danaco-data ZAPELNIONA W ${WYMIANA_PROC}% (prog ${PROG_WYMIANA_PROC}%).")
    WYSLANE+=(alarm_wymiana)
fi

# 6. Deskryptory danaco-lex-api. Usluga przecieka po 2 polaczenia SQLite na
#    zadanie i przy 1024 przestaje otwierac baze: /artykul oddaje 500, strefa
#    /przepisy e-kancelarii 404 (04.09.2026: 1023/1024, 66 stron). Restart jest
#    udokumentowana lata doraźna, wiec przy progu robimy go sami i zglaszamy.
PID_LEX_API="$(systemctl show -p MainPID --value danaco-lex-api 2>/dev/null)"
if [[ -n "$PID_LEX_API" && "$PID_LEX_API" != "0" ]]; then
    DESKRYPTORY="$(ls /proc/"$PID_LEX_API"/fd 2>/dev/null | wc -l)"
    if [[ "$DESKRYPTORY" -ge "$PROG_DESKRYPTORY" ]]; then
        sudo -n systemctl restart danaco-lex-api 2>/dev/null
        sleep 8
        PO="$(ls /proc/"$(systemctl show -p MainPID --value danaco-lex-api)"/fd 2>/dev/null | wc -l)"
        echo "$TERAZ restart danaco-lex-api: deskryptory $DESKRYPTORY -> $PO" >> "$KATALOG/samonaprawa.log"
        if wolno_wyslac alarm_deskryptory; then
            PROBLEMY+=("danaco-lex-api MIAL ${DESKRYPTORY} DESKRYPTOROW (prog ${PROG_DESKRYPTORY}, limit 1024) - ZRESTARTOWANY, po restarcie ${PO}. Wyciek polaczen w api_lex.py nadal nienaprawiony.")
            WYSLANE+=(alarm_deskryptory)
        fi
    fi
fi

[[ ${#PROBLEMY[@]} -eq 0 ]] && exit 0

{
    echo "To: $ADRES"
    echo "From: Danaco e-kancelaria <dnaharnowicz@danaco-group.pl>"
    _TEMAT_RFC="$(printf '%s' "[ALARM] e-kancelaria.app — wykryto problem $TERAZ" | base64 -w0)"
    echo "Subject: =?UTF-8?B?${_TEMAT_RFC}?="
    echo "Content-Type: text/plain; charset=UTF-8"
    echo "MIME-Version: 1.0"
    echo "Content-Transfer-Encoding: 8bit"
    echo
    echo "E-KANCELARIA.APP — ALARM STRAZNIKA STANU"
    echo "Data i godzina: $TERAZ (Europe/Warsaw)"
    echo
    echo "Wykryte problemy:"
    for p in "${PROBLEMY[@]}"; do echo "  - $p"; done
    echo
    echo "Dziennik uslugi:  ssh ubuntu@10.66.0.3 'journalctl -u e-kancelaria -n 50'"
    echo "Dziennik nginx:   /var/log/nginx/e-kancelaria.error.log"
} | msmtp --file="$MSMTPRC" "$ADRES" 2>/dev/null

for z in "${WYSLANE[@]}"; do touch "$ZNACZNIKI/$z"; done
