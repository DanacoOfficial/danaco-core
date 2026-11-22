<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# 40-witryna-lex — usluga danaco-lex-web, port 8770

Witryna wyszukiwarki prawa. Sama nie czyta bazy prawa — pyta `30-api-wyszukiwania` (8761).
Sekcje instytucji obsluguje `lex_web_instytucje.py` (API 8772) z zapasem `instytucje_zapas.py`
czytajacym baze `45-repozytorium-instytucji/instytucje.db` w trybie tylko-odczyt.

Uklad plaski (bez podkatalogu `kod/`) — `WorkingDirectory` jednostki wskazuje ten katalog,
a `uvicorn app:app` wymaga `app.py` wprost tutaj.

- `app.py`, `static/`, `templates/`, `lex_web_instytucje.py`, `instytucje_zapas.py`
- `bufor/` — bufor statystyk na dysku (`DANACO_LEX_WEB_BUFOR`, domyslnie `<katalog>/bufor`)

Sprawdzenie: `curl -o /dev/null -w '%{http_code}' http://10.66.0.2:8770` — ma zwrocic 200.
