<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# 20-silnik-wyszukiwania — kod, ktory czyta baze

Moduly wyszukiwania, narzedzia reczne, testy oraz **jedyne srodowisko Pythona**
wszystkich uslug LEX na tym hoscie.

- `srodowisko-python/` — dawne `.venv`. Z niego startuje **kazda** usluga `danaco-lex-*`.
  Przeniesienie albo przebudowa tego katalogu zatrzymuje caly system.
- `testy/` — testy kontraktu, zestaw kontrolny, zloty test
- `dzienniki/` — dzienniki pracy, znaczniki stanu, pliki `.pid` i `.lock`
- `narzedzia/`, `konfiguracja/` — skrypty reczne i ustawienia silnika

**Uwaga o katalogu `kod/`.** Kod silnika i importery zasilania nadal leza razem
w katalogu `/srv/danaco/lex` pod dawna nazwa. Rozdzielenie ich na dwa drzewa
(`20-silnik-wyszukiwania/kod` i `60-zasilanie-zrodel/kod`) zostalo **swiadomie odlozone**
do osobnego zlecenia: osiemnascie plikow siega po moduly sasiednie forma samo-wzgledna
(`Path(__file__).parent`), ktorej zaden przeglad tekstu nie wykryje, wiec rozbicie
zerwaloby nocne zasilanie po cichu. Powod i sposob naprawy: `80-dokumentacja/`.
