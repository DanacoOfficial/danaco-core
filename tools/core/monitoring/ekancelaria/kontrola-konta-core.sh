#!/bin/bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# Jednorazowa kontrola: pelna analiza przez most na koncie support@danaco-core.pl.
# Uruchamiana po odnowieniu limitu sesyjnego konta.
set -uo pipefail
WYNIK="/srv/danaco/wspolne/monitoring/ekancelaria/wyniki-kontroli/kontrola-konta-core.txt"
SEKRET="$(ssh -o BatchMode=yes ubuntu@10.66.0.3 "sudo grep -oP '(?<=^MOST_SEKRET=).*' /srv/danaco/e-kancelaria/serwis/most/konfiguracja.env" 2>/dev/null)"
[ -z "$SEKRET" ] && { echo "$(date -Is) BLAD: brak sekretu mostu" >> "$WYNIK"; exit 1; }

CIALO='{"sprawa_id":"kontrola-konta-core","kategoria":"windykacja","podtyp":"wezwanie-do-zaplaty","plan":"basic","odpowiedzi":{"opis":"Kontrola konta. Wezwanie do zaplaty 450 zl za parkowanie przy markecie, brak podpisanej umowy.","kwota":"450 zl"}}'
TS="$(date +%s)"
PODPIS="$(printf '%s' "$TS.$CIALO" | openssl dgst -sha256 -hmac "$SEKRET" -hex | sed 's/.*= //')"
PLIK="/srv/danaco/wspolne/monitoring/ekancelaria/wyniki-kontroli/kontrola-konta-core.json"

KOD="$(curl -s -o "$PLIK" -w '%{http_code}' --max-time 1000 \
  -X POST https://e-kancelaria.app/silnik/analiza \
  -H 'Content-Type: application/json' \
  -H "X-Worker-Timestamp: $TS" -H "X-Worker-Signature: $PODPIS" -d "$CIALO")"

python3 - "$PLIK" "$KOD" >> "$WYNIK" <<'PY'
import json, sys, datetime
sciezka, kod = sys.argv[1], sys.argv[2]
czas = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
try:
    d = json.load(open(sciezka, encoding="utf-8"))
except Exception:
    print(f"{czas} kod={kod} BLAD: odpowiedz nie jest JSON"); raise SystemExit
if not d.get("ok"):
    print(f"{czas} kod={kod} NIEUDANE: {d.get('kod')}"); raise SystemExit
w = d.get("wynik", {})
m = w.get("_meta", {})
print(f"{czas} kod={kod} OK konto={m.get('konto')} model={m.get('model')} "
      f"ustalen={len(w.get('findings', []))} warstw={len(w.get('layers', []))} "
      f"czas_ms={d.get('czas_ms')}")
PY
