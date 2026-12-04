#!/bin/bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# Kopia zapasowa danych systemu Danaco LexAI Pro (repertorium, Hub, konfiguracje).
# Bierze wyłącznie to, czego nie utrzyma repozytorium: dane robocze i sekrety.
# Ścieżki przestawione 09.09.2026 z /opt/danaco na /srv/danaco (przebudowa katalogów 07.09);
# od 08.09 skrypt pakował nieistniejący katalog i przez wyciszony strumień błędów meldował sukces.
set -uo pipefail

ZNACZNIK=$(date +%Y%m%d-%H%M%S)
CEL=/opt/danaco-kopie/danaco-${ZNACZNIK}.tar.gz
KORZEN=/srv/danaco
PROG_ROZMIARU=100000        # archiwum mniejsze = coś się nie spakowało, lepiej zgłosić awarię

CELE=(
  danaco-hub/repertorium
  danaco-hub/aplikacja/magazyn-spraw.json
  danaco-hub/aplikacja/.env
  danaco-mcp/.env
)

BRAKI=()
for POZYCJA in "${CELE[@]}"; do
  [ -e "${KORZEN}/${POZYCJA}" ] || BRAKI+=("${POZYCJA}")
done
if [ ${#BRAKI[@]} -gt 0 ]; then
  echo "kopia zapasowa PRZERWANA — brak celów w ${KORZEN}: ${BRAKI[*]}" >&2
  exit 1
fi

if ! tar czf "$CEL" -C "$KORZEN" "${CELE[@]}"; then
  echo "kopia zapasowa PRZERWANA — tar zgłosił błąd" >&2
  rm -f "$CEL"
  exit 1
fi

ROZMIAR=$(stat -c %s "$CEL")
if [ "$ROZMIAR" -lt "$PROG_ROZMIARU" ]; then
  echo "kopia zapasowa PODEJRZANA — ${CEL} ma ${ROZMIAR} B, próg ${PROG_ROZMIARU} B" >&2
  rm -f "$CEL"   # niepełne archiwum nie może zajmować miejsca w rotacji i wypychać dobrego
  exit 1
fi

ls -t /opt/danaco-kopie/danaco-*.tar.gz | tail -n +15 | xargs -r rm --
echo "kopia zapasowa: $CEL ($(du -h "$CEL" | cut -f1))"
