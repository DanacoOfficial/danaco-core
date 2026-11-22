<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# 30-api-wyszukiwania — usluga danaco-lex-api, port 8761

Jedyny wlasciciel indeksu wektorowego. **Wszyscy pytaja tedy** — witryna, trzy mosty
dla klientow, e-kancelaria z danaco-web. Nikt inny nie otwiera indeksu bezposrednio,
i tak ma zostac: druga kopia indeksu w pamieci oznacza brak pamieci na tym hoscie.

Uklad plaski (bez podkatalogow `kod/`, `konfiguracja/`) — tak przyszlo z `/srv/danaco/lex-api`
w fali B cz. 1 (05.09.2026 11:01 UTC); rozbicie na podkatalogi wymagaloby zmiany
`ExecStart` i importow, a to nie jest celem przepakowania.

- `api_lex.py` i moduly pomocnicze
- `.env` oraz `.env-odczyt` — **czytany przez cztery inne uslugi**; zmiana sciezki
  tego pliku wymaga poprawki w pieciu jednostkach systemd naraz
- `bufor-stanu.json` — bufor odpowiedzi `/stan` na dysku (`DANACO_LEX_PLIK_STANU`)

Sprawdzenie, czy zyje: `curl http://10.66.0.2:8761/zdrowie`.
