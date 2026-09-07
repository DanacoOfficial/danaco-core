# dane-akt-klientow — pozycja D.1, czeka na decyzje Operatora

Akta 38 spraw klientow (`repozytorium-akt`) oraz `danaco-cloud`. Do 05.09.2026 lezaly
w `/srv/danaco/repozytorium` — nazwa mylila sie z `85-narzedzia-operatora/lustra-repozytoriow`.

Czyta je **wylacznie** most `serwer-lexai-pro` (usluga `danaco-mcp`, port 8765) przez
`bridge/.env` → `DANACO_SPRAWY_KATALOG`. Zaden inny program na tym hoscie ich nie dotyka.

**Propozycja koncepcji (D.1):** przeniesc na danaco-web, bo to produkt e-kancelarii,
a nie baza prawa. Nie wykonano — to sa dane osobowe klientow i przeniesienie miedzy
hostami wymaga decyzji Operatora. Prawa 0750, wlasciciel `danaco-data`.
