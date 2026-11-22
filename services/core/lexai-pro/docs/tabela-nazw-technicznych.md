<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Tabela odpowiedniości nazw i oznaczeń technicznych

Dokument roboczy warstwy technicznej. Stanowi jedyne miejsce odwzorowania między identyfikatorem technicznym (przestrzeń kodu) a nazwą prozą (przestrzeń treści). Odpowiada Załącznikowi D architektury merytorycznej 3.0.

## Zasada dwóch stref

**Strefa treści** (dokumentacja, opisy czynności, komunikaty do Prowadzącego sprawę, Referaty, konspekty, pisma, wpisy Karty Sprawy, Mapy Sprawy, Rejestru Sprawy, Dziennika Korespondencji i Repertorium): obowiązuje wyłącznie proza formalna według słownika pojęć. Nie występują tu ani identyfikatory techniczne, ani określenia dotychczasowe. Wystąpienie oznaczenia technicznego poza przestrzenią kodu stanowi wadę w rozumieniu kontroli Poprawności językowej i podlega usunięciu przed dalszym biegiem.

**Strefa kodu** (nazwy plików i folderów, nazwy funkcji i narzędzi serwera, klucze zapisu danych): dopuszcza krótkie identyfikatory techniczne, w tym dotychczasowe, do czasu ich technicznego przemianowania. Warstwa treści czerpie etykiety wyłącznie z niniejszej tabeli.

## Tabela odpowiedniości

| Nazwa w warstwie treści (proza) | Dawna nazwa komponentu (kod) | Oznaczenie techniczne |
|---|---|---|
| Starszy Referent | danaco-orchestrator | SR |
| Referent Sprawozdawca | agent komponentu | RS |
| przyjęcie korespondencji (rozpoznanie i podział) | danaco-entry, danaco-dissect | OBK |
| czynność rejestracyjno-ewidencyjna | danaco-rejestr (część ewidencji dokumentacji) | REW |
| dekretacja, założenie teczki, wszczęcie sprawy | danaco-wszczecie | WSZ |
| pełna ewidencja: właściwość, tryb, instancja | danaco-forum | FOR |
| terminy i rachunek terminów | danaco-terminy | TER |
| koszty, opłaty, wartość przedmiotu sporu | danaco-koszty | KOS |
| sprawy powiązane (zapytania do Repertorium) | danaco-korelacje | KOR |
| narzędzia przetwarzania dokumentów | danaco-tools | NAR |
| analiza akt — zakres inwentaryzacji i klasyfikacji | danaco-compas | AKT-1 |
| analiza akt — zakres wydobycia danych o znaczeniu procesowym | danaco-proof, danaco-streszczenia | AKT-2 |
| analiza akt — zakres krzyżowej weryfikacji | danaco-diagnostic | AKT-3 |
| analiza prawna | danaco-sentinel, danaco-lex, danaco-orzecznictwo, danaco-subsumpcja, danaco-flow | APR |
| badanie zgodności konstytucyjno-konwencyjnej | danaco-zgodnosc | ZGD |
| poszukiwanie argumentu rozstrzygającego | danaco-armata, danaco-korelacje (część krzyżowa) | PAR |
| strategia procesowa, strategia zaskarżenia | danaco-contra, danaco-trigger, danaco-prognoza | STR |
| analiza ugodowa i granice ustępstw | danaco-ugoda | UGD |
| sąd próbny | danaco-sedzia | SAD |
| konspekt i redakcja | danaco-studio, danaco-styl | RED |
| zarzuty zaskarżeniowe | danaco-zarzuty | ZRZ |
| zabezpieczenie roszczenia | danaco-zabezpieczenie | ZAB |
| pakiet redakcyjny, doręczenia | danaco-doreczenia, danaco-reach | PZL |
| Postępowanie w Sprawie (zdarzenia i ujęcie zmian) | danaco-update, danaco-event | PWS |
| czynności egzekucyjne i klauzulowe | danaco-egzekucja | EGZ |
| kontrole obligatoryjne | danaco-gate | KTR |
| prowadzenie akt: Karta Sprawy, Mapa Sprawy, Rejestr Sprawy | danaco-rejestr, danaco-most | AKA |
| kolekcja źródeł prawa (DANACO LEX) | danaco-lex (baza) | LEX |

Szczegółowe przyporządkowanie identyfikatorów strefy kodu do nazw modułów utrzymuje architektura techniczna. Przemianowanie identyfikatorów technicznych (usunięcie dawnych nazw komponentów) wykonuje się osobnym krokiem, łącznie ze zmianą nazw w testach.
