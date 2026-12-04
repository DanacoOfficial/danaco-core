#!/bin/bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# Danaco — obserwator indeksacji e-kancelaria.app.
#
# Strażnik stanu (alarm_ekancelaria.sh) pilnuje, czy witryna żyje. Ten skrypt
# odpowiada na inne pytanie: czy Googlebot wraca po strony, które raport
# indeksowania odrzucił. Search Console pokaże to za tygodnie — dzienniki
# nginx wiedzą od razu.
#
# Dwie rzeczy, których wersja pierwsza nie robiła i przez to dała fałszywy
# sygnał już na pierwszym przebiegu:
#
#  1. NAGŁÓWEK PRZEGLĄDARKI NIE JEST DOWODEM. Podczas audytu 02.09 z danaco-data
#     poszły 23 żądania z nagłówkiem "Googlebot" — własne sondy, nie robot.
#     Google podaje jedną wiarygodną metodę: odwrotny DNS musi kończyć się
#     na googlebot.com albo google.com, a wynik musi się potwierdzać w przód.
#  2. OKNO CZASOWE. Dziennik sięga wstecz przed wdrożenia z 02.09, więc kody
#     sprzed poprawek wyglądały jak regresja. Liczymy tylko świeże wpisy.
#
# Skrypt cichy: do własnego dziennika pisze zawsze, pocztę wysyła wyłącznie
# przy zdarzeniu wartym uwagi.
set -u

KATALOG="/srv/danaco/wspolne/monitoring/ekancelaria"
ZNACZNIKI="$KATALOG/znaczniki"
DZIENNIK="$KATALOG/indeksacja.log"
BUFOR_DNS="$KATALOG/znaczniki/.roboty-potwierdzone"
ADRES="dnaharnowicz@danaco-group.pl"
MSMTPRC="/srv/danaco/baza-lex/dane/.msmtprc"
WEB="ubuntu@10.66.0.3"
TERAZ="$(TZ=Europe/Warsaw date '+%Y-%m-%d %H:%M')"
OKNO_GODZIN="${1:-26}"

mkdir -p "$ZNACZNIKI"
touch "$BUFOR_DNS"

# Dziewięć adresów z raportu indeksowania z 28.08.2026, które są realnymi
# stronami. Reszta z 32 pozycji to zasoby, warianty protokołu i zamierzone
# wykluczenia — zob. dane/gsc-kubelki-20260902.md w pakiecie przekazania.
SPORNE=(
    "/rozwod/katowice"
    "/rozwod/wroclaw"
    "/prawo-pracy/warszawa"
    "/spadki/poznan"
    "/windykacja/gdynia"
    "/porady/alimenty-jak-uzyskac"
    "/porady/rozwod-krok-po-kroku"
    "/dla-mediow"
    "/miasta/gdansk"
)

# Dziennik nginx rotuje, więc czytamy bieżący i poprzednie.
LOG="$(ssh -o BatchMode=yes -o ConnectTimeout=25 "$WEB" \
    'sudo -n cat /var/log/nginx/e-kancelaria.access.log 2>/dev/null;
     sudo -n cat /var/log/nginx/e-kancelaria.access.log.1 2>/dev/null;
     sudo -n zcat /var/log/nginx/e-kancelaria.access.log.*.gz 2>/dev/null' 2>/dev/null)"
if [[ -z "$LOG" ]]; then
    echo "$TERAZ  BLAD: nie udalo sie odczytac dziennika nginx na danaco-web" >> "$DZIENNIK"
    exit 1
fi

# Okno czasowe. Format nginx: [02/Sep/2026:03:02:27 +0000]
#
# Dolna granica to późniejsza z dwóch: początek okna i początek obserwacji.
# Bez tego drugiego wpisy sprzed wdrożenia poprawek z 02.09 wyglądają jak
# regresja — kody 200 na zasobach ?dpl= są tam poprawne, bo reguły 410
# jeszcze nie było. Pierwszy przebieg wyznacza próg i sam nie alarmuje.
POCZATEK="$ZNACZNIKI/.poczatek-obserwacji"
PIERWSZY_PRZEBIEG=0
if [[ ! -f "$POCZATEK" ]]; then
    date +%s > "$POCZATEK"
    PIERWSZY_PRZEBIEG=1
fi
OD_EPOCH=$(( $(date +%s) - OKNO_GODZIN * 3600 ))
OD_OBSERWACJI="$(cat "$POCZATEK")"
[[ "$OD_OBSERWACJI" -gt "$OD_EPOCH" ]] && OD_EPOCH="$OD_OBSERWACJI"
SWIEZE="$(awk -v od="$OD_EPOCH" '
    BEGIN {
        split("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec", m, " ")
        for (i = 1; i <= 12; i++) nr[m[i]] = i
    }
    {
        if (match($0, /\[[0-9]{2}\/[A-Za-z]{3}\/[0-9]{4}:[0-9]{2}:[0-9]{2}:[0-9]{2}/)) {
            s = substr($0, RSTART + 1, 20)
            d = substr(s, 1, 2); mc = substr(s, 4, 3); y = substr(s, 8, 4)
            hh = substr(s, 13, 2); mm = substr(s, 16, 2); ss = substr(s, 19, 2)
            t = mktime(y " " nr[mc] " " d " " hh " " mm " " ss)
            if (t >= od) print
        }
    }' <<<"$LOG")"

# Potwierdzenie robota po odwrotnym DNS. Adresów z nagłówkiem Googlebot jest
# niewiele, więc rozwiązujemy każdy raz i zapamiętujemy wynik.
potwierdzony_robot() {
    local ip="$1" wpis nazwa
    wpis="$(grep -m1 "^${ip} " "$BUFOR_DNS" 2>/dev/null)"
    if [[ -n "$wpis" ]]; then
        [[ "${wpis##* }" == "tak" ]] && return 0 || return 1
    fi
    nazwa="$(timeout 8 dig +short -x "$ip" 2>/dev/null | head -1)"
    if [[ "$nazwa" =~ \.(googlebot|google)\.com\.$ ]] \
       && [[ -n "$(timeout 8 dig +short "${nazwa%.}" 2>/dev/null | grep -Fx "$ip")" ]]; then
        echo "$ip tak" >> "$BUFOR_DNS"; return 0
    fi
    echo "$ip nie" >> "$BUFOR_DNS"; return 1
}

ADRESY_ROBOTA=()
while read -r ip; do
    [[ -z "$ip" ]] && continue
    potwierdzony_robot "$ip" && ADRESY_ROBOTA+=("$ip")
done < <(grep -F "Googlebot" <<<"$SWIEZE" | awk '{print $1}' | sort -u)

if [[ ${#ADRESY_ROBOTA[@]} -gt 0 ]]; then
    WZOR_ROBOTA="$(printf '^%s |' "${ADRESY_ROBOTA[@]}")"
    ROBOT="$(grep -E "${WZOR_ROBOTA%|}" <<<"$SWIEZE")"
else
    ROBOT=""
fi

ZDARZENIA=()

# 1. Czy potwierdzony Googlebot pobrał którąś ze spornych stron.
POBRANE=()
for sciezka in "${SPORNE[@]}"; do
    N=0
    [[ -n "$ROBOT" ]] && N="$(grep -cE "\"GET ${sciezka}(\?[^ ]*)? HTTP" <<<"$ROBOT")"
    if [[ "$N" -gt 0 ]]; then
        POBRANE+=("${sciezka} (${N}x)")
        Z="$ZNACZNIKI/pobrana$(tr '/' '_' <<<"$sciezka")"
        if [[ ! -f "$Z" ]]; then
            ZDARZENIA+=("GOOGLEBOT WROCIL PO STRONE ${sciezka} — pierwsze potwierdzone pobranie od wdrozenia poprawek 02.09.")
            touch "$Z"
        fi
    fi
done

# 2. Adresy ze śladem po Vercelu muszą oddawać 410. Kod 200 znaczy, że
#    wdrożenie nadpisało regułę w vhoscie.
KODY_DPL="$(grep -F 'dpl=dpl_' <<<"$SWIEZE" | awk '{print $9}' | sort | uniq -c | tr -s ' ' | paste -sd' ')"
ZLE_DPL="$(grep -F 'dpl=dpl_' <<<"$SWIEZE" | awk '$9 == 200' | wc -l)"
if [[ "$ZLE_DPL" -gt 0 && ! -f "$ZNACZNIKI/regresja_dpl" ]]; then
    ZDARZENIA+=("REGULA 410 NA ZASOBACH ?dpl= PRZESTALA DZIALAC — ${ZLE_DPL} zadan oddalo 200 w ostatnich ${OKNO_GODZIN} h. Sprawdz blok 'if (\$args ~ \"dpl=dpl_\")' w /etc/nginx/sites-available/e-kancelaria.")
    touch "$ZNACZNIKI/regresja_dpl"
fi

# 3. Ikona iOS. Do 02.09 trasa oddawala 502 robotowi obrazow.
ZLE_IKONA="$(grep -E '"GET /apple-icon(\.png)?(\?[^ ]*)? HTTP' <<<"$SWIEZE" | awk '$9 != 200 && $9 != 304' | wc -l)"
if [[ "$ZLE_IKONA" -gt 0 && ! -f "$ZNACZNIKI/regresja_ikona" ]]; then
    ZDARZENIA+=("IKONA /apple-icon ZNOWU ZWRACA BLEDY — ${ZLE_IKONA} zadan poza 200/304 w ostatnich ${OKNO_GODZIN} h.")
    touch "$ZNACZNIKI/regresja_ikona"
fi

# 4. Strefa /przepisy — ile potwierdzony Googlebot pobral stron przepisow (bramka D-4).
PRZEPISY_ROBOT=0
[[ -n "$ROBOT" ]] && PRZEPISY_ROBOT="$(grep -cE '"GET /przepisy(/[^ ]*)? HTTP' <<<"$ROBOT")"

ZADAN_ROBOTA=0
[[ -n "$ROBOT" ]] && ZADAN_ROBOTA="$(wc -l <<<"$ROBOT")"
PODSZYTE=$(( $(grep -cF "Googlebot" <<<"$SWIEZE") - ZADAN_ROBOTA ))
WSZYSTKIE="$(grep -c . <<<"$SWIEZE")"

{
    echo "$TERAZ  okno=${OKNO_GODZIN}h  robot_potwierdzony=${ZADAN_ROBOTA}  podszyte=${PODSZYTE}  wszystkie=${WSZYSTKIE}  dpl=[${KODY_DPL}]  bledy_ikony=${ZLE_IKONA}  przepisy_robot=${PRZEPISY_ROBOT}"
    if [[ ${#POBRANE[@]} -gt 0 ]]; then
        echo "          sporne strony pobrane przez robota: $(printf '%s, ' "${POBRANE[@]}" | sed 's/, $//')"
    else
        echo "          sporne strony pobrane przez robota: zadna"
    fi
} >> "$DZIENNIK"

if [[ "$PIERWSZY_PRZEBIEG" -eq 1 ]]; then
    echo "          przebieg pierwszy — wyznaczony prog obserwacji, bez alarmowania" >> "$DZIENNIK"
    exit 0
fi

[[ ${#ZDARZENIA[@]} -eq 0 ]] && exit 0

{
    echo "To: $ADRES"
    echo "From: Danaco e-kancelaria <dnaharnowicz@danaco-group.pl>"
    _TEMAT_RFC="$(printf '%s' "[INDEKSACJA] e-kancelaria.app — $TERAZ" | base64 -w0)"
    echo "Subject: =?UTF-8?B?${_TEMAT_RFC}?="
    echo "Content-Type: text/plain; charset=UTF-8"
    echo "MIME-Version: 1.0"
    echo "Content-Transfer-Encoding: 8bit"
    echo
    echo "E-KANCELARIA.APP — OBSERWATOR INDEKSACJI"
    echo "Data i godzina: $TERAZ (Europe/Warsaw)"
    echo
    for z in "${ZDARZENIA[@]}"; do echo "  - $z"; done
    echo
    echo "Okno obserwacji: ostatnie ${OKNO_GODZIN} h."
    echo "Zadania potwierdzonego Googlebota: ${ZADAN_ROBOTA} na ${WSZYSTKIE} wszystkich."
    echo "Kody na zasobach ?dpl=: ${KODY_DPL}"
    echo
    echo "Pelny dziennik obserwatora: $DZIENNIK"
    echo "Pakiet przekazania: /srv/danaco/wspolne/monitoring/ekancelaria/indeksacja/PRZEKAZANIE.md"
} | msmtp --file="$MSMTPRC" "$ADRES" 2>/dev/null
