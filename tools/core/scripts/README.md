---
name: README
description: Gałąź 85 — narzędzia uruchamiane ręcznie przez Operatora
product: Danaco LEX
version: 1.1.0
date: 05.09.2026
mark: przegląd środowiska
---
<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->

# 85 — narzędzia Operatora

Jedyne drzewo, w którym cokolwiek uruchamia człowiek. Wszystko inne na tym hoście
startuje samo — usługą albo timerem.

## Zawartość

- `stan-danaco.sh` — przegląd trzech serwerów przez SSH, **tylko odczyt**, nic nie zmienia
- `lustra-repozytoriow/` — lustra git wypychane cyklicznie z crona (minuty :17, :19, :23);
  dzienniki `lustro-*.log` puste oznaczają bieg bez błędu
- `pakiet-ekancelaria-cli/` — pakiet narzędzi wiersza poleceń e-kancelarii (własny `README.md`)
- `materialy-z-katalogu-domowego/` — dokumenty, zrzuty i materiały robocze przeniesione
  z katalogu domowego, żeby nie zasłaniały widoku dwóch dysków; materiał zimny, nic z tego
  nie jest uruchamiane przez usługi

## Stan po przeprowadzce (audyt 07.10.2026)

Narzędzia z tej gałęzi pochodzą z VPS (danaco-data/-system/-web, adresy 10.66.0.1–3)
i **nie działają na danaco-server**: hosty 10.66.0.x nie istnieją, ścieżki `/srv/danaco/...`
i `/opt/danaco*` nie istnieją, a na danaco-server nie ma żadnego crona ani timera, który by je
wywoływał (lustra repozytoriów nie są odświeżane od przeprowadzki). Dotyczy: `stan-danaco.sh`,
`kopia_zapasowa.sh`, `lustra-repozytoriow/odswiez-lustra.sh`. Materiał archiwalny — do decyzji
Operatora (przenieść na nowe ścieżki albo wycofać).

Danaco Core CRS v1.1.0 / © Danaco Holding Group
