<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Szablony firmowe — wsad do generatorów dokumentów

Katalog dostarcza treści firmowe (identyfikacja wizualna Danaco Core), którymi
generatory składają dokumenty. Treści **nie są zaszyte w kodzie** — czyta je
`serwer/generatory/wspolne/oznaczenia_firmowe.py` z pliku
`oznaczenia.json` oraz z zasobu logo w `assets/`.

Położenie katalogu rozstrzyga się kolejno:
1. zmienna środowiskowa `DANACO_SZABLONY_FIRMOWE` (ścieżka katalogu),
2. `serwer/generatory/szablony/firmowe/` w repozytorium (domyślnie).

Gdy pliku brak, generatory nie padają — składają dokument na wartościach
zastępczych i dopisują ostrzeżenie w odpowiedzi.

## `oznaczenia.json` — pola

| Pole | Znaczenie | Do potwierdzenia |
|---|---|---|
| `wydawca` | nazwa wydawcy w nagłówku/oznaczeniach | — |
| `klasyfikator` | pełne oznaczenie podmiotu (wiersz pod wydawcą) | — |
| `naglowek_tekst` | tekst nagłówka opisu | brzmienie |
| `stopka_tekst` | tekst stopki obok sygnatury i daty | brzmienie |
| `akcent` | kolor akcentu (HEX, bez `#`), np. ramki i linie | kolor marki |
| `akcent_pomocniczy` | kolor pomocniczy (HEX) | kolor marki |
| `krój` | krój pisma dokumentu | — |
| `logo` | nazwa pliku logo w `assets/` | plik logo |

## Logo

Umieść plik logo w `szablony/firmowe/assets/` pod nazwą wskazaną w polu `logo`
(domyślnie `danaco_logo.png`). Przy braku pliku nagłówek składa się bez logo,
z ostrzeżeniem w odpowiedzi.

## Uwaga

Pismo procesowe (finalne) składa się **bez** identyfikacji Danaco (kanon) — te
oznaczenia dotyczą opracowań wewnętrznych, odpisów akt i zarządzeń, nie pisma
kierowanego do sądu.
