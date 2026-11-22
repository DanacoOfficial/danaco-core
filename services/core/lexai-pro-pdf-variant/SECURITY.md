<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Bezpieczeństwo i ochrona danych

## Tajemnica zawodowa i dane spraw

Akta spraw, dokumenty klientów, Referaty i opracowania zawierają informacje objęte tajemnicą zawodową oraz dane osobowe. Obowiązują zasady:

- **Dane spraw nigdy nie wchodzą do repozytorium kodu.** Teczki spraw (`karta-sprawy.md`, `mapa-sprawy.md`, `rejestr-sprawy.md`), dokumenty klientów i magazyn teczek są wyłączone przez `.gitignore` i przechowywane poza kontrolą wersji — na stacji roboczej Prowadzącego sprawę oraz na serwerze systemu.
- **Przykłady i testy używają wyłącznie danych fikcyjnych (próbnych), niepochodzących z rzeczywistych akt** (fikcyjne oznaczenia stron, fikcyjne sygnatury). Nie umieszcza się w repozytorium kopii rzeczywistych akt, także zanonimizowanych.
- **Treść sprawy przekazuje się poza stację roboczą i serwer systemu wyłącznie dostawcy modelu językowego**, w zakresie niezbędnym do wykonania czynności, na zasadach umownych obejmujących zakaz trwałego przechowywania po zakończeniu przetwarzania.

## Sekrety i konfiguracja

- Dane uwierzytelnienia serwera narzędziowego, klucze i tokeny **nie stanowią treści dystrybuowanego pakietu**. Podaje się je przez konfigurację środowiskową (poza gitem) albo pozyskuje uwierzytelnieniem serwera.
- Adresy, host i identyfikatory infrastruktury utrzymuje się w konfiguracji środowiskowej, nie w plikach repozytorium.

## Nieusuwalność rejestrów

Rejestr Sprawy, Dziennik Korespondencji i Repertorium prowadzi się wyłącznie przez dopisywanie. Procedury zdarzeniowe (`hooks/`) odrzucają zmianę albo usunięcie wcześniejszego wpisu, niezależnie od użytego narzędzia, wraz z odnotowaniem próby. Zabezpieczeniem uzupełniającym jest kopia zapasowa na serwerze systemu i kontrola integralności.

## Postępowanie w razie przypadkowego ujawnienia danych

W razie umieszczenia danych sprawy w historii repozytorium: natychmiastowe usunięcie z historii (`git filter-repo` / BFG), wymuszony `force-push` po koordynacji z zespołem, rotacja wszelkich ujawnionych sekretów oraz zgłoszenie incydentu. Zdarzenie traktuje się jak naruszenie ochrony danych, nie jak zwykły błąd w kodzie.

## Zgłaszanie podatności

Podatności zgłasza się wydawcy (Danaco Holding Group Sp. z o.o.). Do czasu ustalenia kanału zgłoszeń — bezpośrednio do właściciela projektu.
