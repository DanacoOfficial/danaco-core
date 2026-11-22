---
name: README
description: Gałąź 70 — strażnicy stanu LEX i e-kancelarii, alarmy pocztą
product: Danaco LEX
version: 1.1.0
date: 05.09.2026
mark: przegląd środowiska
---
<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->

# 70 — monitoring i alarmy

Skrypty wywoływane timerami systemd. Sprawdzają, czy usługi żyją, czy zasilanie
posuwa się do przodu i czy zostało miejsce na dysku; przy odchyleniu wysyłają pocztę.

## Zawartość

- `lex/sprawdz.sh` — pełny przegląd hosta (usługi, porty, baza, dysk); uruchamiany też ręcznie
- `lex/alarm.sh` + `danaco-lex-alarm.timer` — kontrola usług i portów co ~30 min
- `lex/alarm_zasilanie.sh` + `danaco-lex-alarm-zasilanie.timer` — postęp importu i kolejki wektorów
- `lex/alarm_zasilanie_poczta.py` — wysyłka powiadomień
- `lex/lex_api_kontrole.sh` — kontrole API 8761 (pamięć, dziennik, czas odpowiedzi)
- `lex/sonda_mostu.py` — sonda mostów dla klientów
- `lex/kopia.sh` — kopia bazy na dysk drugi
- `lex/znaczniki/`, `lex/znaczniki-zasilanie/` — puste pliki-znaczniki stanu alarmu;
  **nie są śmieciem** — ich obecność oznacza alarm już zgłoszony, kasowanie powoduje ponowną wysyłkę
- `ekancelaria/` — nadzór **cudzego** serwera danaco-web z zewnątrz (decyzja Operatora)
- `dzienniki/` — wyniki biegów

## Kontrola ręczna

```
bash lex/sprawdz.sh
systemctl list-timers --all | grep danaco
```

## Stan po przeprowadzce (audyt 07.10.2026)

Na danaco-server żaden timer ani cron nie wywołuje skryptów z tej gałęzi (`danaco-lex-alarm*`
nie istnieją; `lex/alarm*.sh` i `kopia.sh` usunięto z drzewa). Pozostałe skrypty mają ścieżki VPS
(`/srv/danaco/...`, hosty 10.66.0.x), więc uruchomione ręcznie zgłoszą błędy. Monitoring LEX na
danaco-server należy do obszaru danaco-lex; `ekancelaria/` — do e-kancelarii.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
