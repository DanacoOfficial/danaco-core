#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# Przeglad stanu trzech serwerow Danaco. Tylko odczyt.
# Kazdy wiersz podaje HOST, na ktorym wykonano sprawdzenie — bez tego
# "inactive" znaczy tylko "nie na tej maszynie" (pomylka z 04.09.2026).
set -uo pipefail
SYSTEM="ubuntu@10.66.0.1"; WEB="ubuntu@10.66.0.3"

# NIE uruchamiac przez `sudo` — jako root nie ma kluczy SSH i wiersze [system]
# oraz [web] wyjda PUSTE, co wyglada jak brak odpowiedzi serwera. Skrypt sam
# siega po `sudo -n` tam, gdzie tego potrzebuje (licznik zdarzen OOM).
if [[ "${EUID}" -eq 0 ]]; then
    echo "UWAGA: uruchomiono jako root — sprawdzenia zdalne ([system], [web])"
    echo "       najpewniej wroca puste. Uruchom jako zwykly uzytkownik."
fi

naglowek() { printf "\n== %s ==\n" "$1"; }
zdalnie()  { ssh -o BatchMode=yes -o ConnectTimeout=10 "$1" "$2" 2>/dev/null; }

naglowek "Uslugi (host w nawiasie)"
for u in danaco-lex-most-ekancelaria danaco-lex-web danaco-lex-api; do
    printf "  %-32s [data]   %s\n" "$u" "$(systemctl is-active "$u" 2>/dev/null)"
done
for u in danaco-hub danaco-hotmail ekancelaria-silnik; do
    printf "  %-32s [system] %s\n" "$u" "$(zdalnie "$SYSTEM" "systemctl is-active $u")"
done
for u in e-kancelaria ekancelaria-most nginx fail2ban; do
    printf "  %-32s [web]    %s\n" "$u" "$(zdalnie "$WEB" "systemctl is-active $u")"
done

naglowek "Pamiec i dysk"
printf "  %-32s [data]   %s MB dostepne, swap %s/%s MB\n" "pamiec" \
    "$(free -m | awk '/^Mem:/{print $7}')" \
    "$(free -m | awk '/^Swap:/{print $3}')" "$(free -m | awk '/^Swap:/{print $2}')"
# UWAGA: bez sudo journalctl pokazuje tylko dziennik uzytkownika i ZAWSZE zwroci 0.
if sudo -n true 2>/dev/null; then
    _oom="$(sudo journalctl --since '-24 hours' --no-pager 2>/dev/null | grep -c "Failed with result 'oom-kill'")"
else
    _oom="brak uprawnien — uruchom przez sudo"
fi
printf "  %-32s [data]   %s\n" "zabicia OOM (24 h)" "$_oom"
for h in "data:" "system:$SYSTEM" "web:$WEB"; do
    n="${h%%:*}"; a="${h#*:}"
    d=$([ -z "$a" ] && df -h / | tail -1 | awk '{print $5" zajete, "$4" wolne"}' \
        || zdalnie "$a" "df -h / | tail -1 | awk '{print \$5\" zajete, \"\$4\" wolne\"}'")
    printf "  %-32s [%-6s] %s\n" "dysk /" "$n" "$d"
done

naglowek "Witryny i punkty koncowe"
for u in https://e-kancelaria.app/ https://e-kancelaria.app/api/health \
         https://danaco-lex.pl/ https://cloud.danaco-core.pl/ ; do
    printf "  %-46s %s\n" "$u" "$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$u")"
done

naglowek "Certyfikaty — najblizsze terminy"
for d in mail.danaco-core.pl mail.danaco-group.pl e-kancelaria.app danaco-lex.pl; do
    k="$(echo | timeout 12 openssl s_client -connect "$d:443" -servername "$d" 2>/dev/null \
         | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2)"
    if [[ -n "$k" ]]; then
        dni=$(( ( $(date -d "$k" +%s) - $(date +%s) ) / 86400 ))
        printf "  %-28s %s dni\n" "$d" "$dni"
    else
        printf "  %-28s brak odpowiedzi\n" "$d"
    fi
done

naglowek "Poczta — zgodnosc nazwy na portach klienta"
for hp in mail.danaco-core.pl:993 mail.danaco-group.pl:993; do
    h="${hp%%:*}"; p="${hp##*:}"
    if timeout 12 openssl s_client -connect "$hp" -servername "$h" -verify_hostname "$h" \
        2>&1 </dev/null | grep -q "hostname mismatch"; then
        printf "  %-28s port %s  NIEZGODNOSC NAZWY\n" "$h" "$p"
    else
        printf "  %-28s port %s  ok\n" "$h" "$p"
    fi
done
echo
