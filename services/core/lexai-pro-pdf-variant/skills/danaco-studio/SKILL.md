---
name: danaco-studio
description: >-
  Opracowanie techniczne warstwy składu dokumentów systemu DANACO CORE LEXAI
  PRO. Uczy obsługi rodziny dziesięciu narzędzi składu (`zloz_*`), zastrzeżonej
  wyłącznie dla Starszego Referenta: sposobu wywołania każdego narzędzia,
  wymaganej postaci danych wejściowych, mechaniki szablonu firmowego i
  oznaczeń firmowych, elementów składowych niższego poziomu (nagłówek, stopka,
  metryka, tabele, sekcje), mechanizmu składu PDF z łagodną degradacją oraz
  odrębnego wzorca pisma procesowego. Opracowanie nie zawiera treści prawniczej
  — dotyczy wyłącznie postaci dokumentu, nie jego treści merytorycznej.
---
<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->

| Pole | Wartość |
|---|---|
| Przedmiot | Opracowanie modułu składu dokumentów na szablonie firmowym (moduł `danaco-studio`) — obsługa rodziny narzędzi `zloz_*` |
| Zakres | Wyłącznie warstwa techniczna składu: wspólny kontrakt narzędzi, szablon i oznaczenia firmowe, elementy składowe niższego poziomu (nagłówek, stopka, metryka, tabele, sekcje), mechanizm składu DOCX→PDF, opis każdego z dziesięciu narzędzi składu wraz z wymaganą postacią danych wejściowych, obsługa błędów i ostrzeżeń, stan bieżący wdrożenia szablonów. Nie obejmuje treści prawniczej ani zasad redakcji — te opisuje moduł `danaco-redakcja` |
| Wersja | 3.0 |
| Data | 08.07.2026 |
| Wydawca | Danaco Core CRS · Danaco Holding Group Sp. z o.o. |
| Status | Opracowanie techniczne sporządzone na podstawie rzeczywistego kodu warstwy generatorów |

# Opracowanie modułu — skład dokumentów na szablonie firmowym

## 1. Cel i pozycja modułu w toku sprawy

### 1.1. Przedmiot modułu i granica względem redakcji

Moduł `danaco-studio` opisuje warstwę składu — techniczny proces przekształcenia gotowej, zatwierdzonej treści dokumentu w jego ostateczną postać wizualną: plik PDF albo DOCX, zgodny z identyfikacją wizualną Danaco Core CRS albo, w przypadku pisma procesowego, z kanonicznym wzorcem sądowym. Moduł ten nie ustala treści dokumentu, nie formułuje żądań, nie dobiera podstaw prawnych ani nie ocenia materiału sprawy — wszystkie te czynności należą do modułów poprzedzających skład: analizy akt, analizy prawnej, strategii procesowej oraz redakcji, opisanej w module `danaco-redakcja`. Granica między redakcją a składem jest ostra i powtarzana w każdym module źródłowym warstwy generatorów wprost w jego opisie: „generator odpowiada wyłącznie za postać — nie zmienia treści". Redagujący dostarcza treść w postaci uporządkowanego zbioru danych (dalej: kontekst składu); moduł składu przyjmuje ten zbiór bez modyfikacji i nadaje mu postać dokumentu.

Rozróżnienie to ma znaczenie praktyczne dla wykonawcy tego modułu. Wykonawca posługujący się narzędziami składu nie redaguje zdań, nie skraca ani nie rozszerza treści przekazanej mu do złożenia, nie poprawia sformułowań merytorycznych i nie uzupełnia braków treściowych własnym twierdzeniem. Jeżeli kontekst składu nie zawiera danych wymaganych do wypełnienia danej sekcji dokumentu, moduł składu renderuje w tym miejscu jawny, nazwany komunikat braku (na przykład „[brak wykazu twierdzeń — wpis do uzupełnienia]") zamiast pozostawiać sekcję pustą albo wypełniać ją domysłem. Wypełnienie braku treścią należy do czynności poprzedzającej skład, nie do składu samego.

### 1.2. Pozycja w toku sprawy i wyłączna kompetencja

Skład dokumentu następuje po ustaleniu treści: opracowania sprawy (odpis Karty Sprawy, odpis Mapy Sprawy, Analiza Prawna, Memorandum Sprawy) składa się przy skierowaniu biegu do czynności redakcyjnych, konspekt — po zamknięciu sądu próbnego i przed redakcją właściwą, zarządzenie — po zakończeniu czynności kancelaryjnych, a pismo procesowe — po zatwierdzeniu konspektu i wykonaniu redakcji właściwej. Moduł składu nie inicjuje żadnej z tych czynności samodzielnie; jest wywoływany na ich zakończenie, gdy treść jest już ustalona i gotowa do nadania jej postaci.

Rodzina narzędzi składu (`zloz_*`, dziesięć narzędzi) jest rodziną zastrzeżoną wyłącznie dla wątku głównego systemu — dla Starszego Referenta. Referent Sprawozdawca, wykonawca powołany do czynności analitycznej, strategicznej albo redakcyjnej, nie wywołuje narzędzi składu samodzielnie: przekazuje ustaloną treść Starszemu Referentowi, który — po ocenie Referatu i decyzji o dalszym biegu — wywołuje właściwe narzędzie składu, aby nadać treści postać dokumentu przeznaczonego dla Prowadzącego sprawę albo do złożenia w postępowaniu. Zastrzeżenie to odpowiada ogólnej zasadzie systemu: wpisy do akt sprawy, rejestrów oraz wydanie dokumentów należą wyłącznie do Starszego Referenta; Referent Sprawozdawca takich czynności nie wykonuje.

### 1.3. Zwięzłe ujęcie reguł czynności (rozdział 1)

- Moduł składu nadaje treści postać dokumentu; nie ustala, nie zmienia i nie ocenia treści — treść pochodzi z czynności poprzedzających skład.
- Brak danych wymaganych do wypełnienia sekcji renderuje się jako jawny komunikat braku, nie jako sekcja pusta ani domysł wykonawcy.
- Rodzina narzędzi składu jest zastrzeżona wyłącznie dla Starszego Referenta; Referent Sprawozdawca przekazuje ustaloną treść do złożenia, nie składa dokumentu samodzielnie.
- Skład następuje na zakończenie czynności ustalającej treść (opracowania sprawy, konspekt, zarządzenie, pismo) — nigdy przed jej zakończeniem.

## 2. Wspólny kontrakt narzędzi składu

### 2.1. Postać wywołania

Każde z dziesięciu narzędzi składu przyjmuje dwa parametry: kontekst składu (słownik danych, oznaczany w kodzie źródłowym jako `ctx`) oraz ścieżkę zapisu dokumentu wynikowego (`sciezka` dla dokumentu pojedynczego, `katalog` dla pakietu czterech opracowań sprawy). Kontekst niesie wyłącznie dane potrzebne do wypełnienia sekcji dokumentu — ich zakres i nazwy pól są właściwe rodzajowi składanego dokumentu i zostały opisane odrębnie dla każdego narzędzia w rozdziale 5. Ścieżka zapisu wskazuje miejsce i nazwę pliku wynikowego; rozszerzenie pliku w ścieżce (`.pdf` albo `.docx`) nie przesądza ostatecznej postaci dokumentu — o postaci faktycznie zapisanej rozstrzyga mechanizm składu opisany w rozdziale 4.6.

### 2.2. Postać odpowiedzi

Wywołanie zakończone powodzeniem zwraca odpowiedź złożoną z dwóch części: danych wyniku oraz listy ostrzeżeń. Dane wyniku obejmują ścieżkę zapisanego dokumentu, jego rzeczywistą postać (`pdf` albo `docx` — ustaloną wyłącznie na podstawie rozszerzenia faktycznie zapisanego pliku) oraz nazwę dokumentu. Lista ostrzeżeń jest odrębna od danych wyniku i nie przerywa składu: obejmuje w szczególności niepełną konfigurację szablonu firmowego (brak pliku oznaczeń, brak zasobu logo) oraz degradację składu PDF do postaci DOCX, gdy w środowisku wykonania brak jest programu składu. Wywołanie zakończone niepowodzeniem — wyłącznie z powodu braku danych wymaganych bezwzględnie (na przykład brak treści pisma, brak treści zarządzenia, brak bloków treści opracowania ogólnego) — zwraca błąd oznaczony kodem (`BLAD_BRAK_DANYCH`) wraz z opisem i, gdzie to możliwe, szczegółami wskazującymi brakujące pole.

Rozróżnienie między ostrzeżeniem a błędem ma znaczenie operacyjne: ostrzeżenie informuje o niedoskonałości postaci dokumentu (na przykład nagłówek złożony bez logo albo dokument zapisany w postaci DOCX zamiast PDF), lecz dokument został złożony i jest użyteczny; błąd oznacza, że dokumentu nie złożono w ogóle, ponieważ brak danych uniemożliwił samo wykonanie składu. Wykonawca odczytujący wynik wywołania odróżnia te dwie sytuacje: przy błędzie uzupełnia brakujące dane i ponawia wywołanie; przy samym ostrzeżeniu dokument jest gotowy, a ostrzeżenie odnotowuje się jako informację o stanie konfiguracji szablonu, którą należy w odpowiednim czasie uzupełnić.

### 2.3. Zasada niezmienności treści

Każde narzędzie składu odpowiada wyłącznie za postać przekazanej treści. Zasada ta jest w kodzie warstwy generatorów powtórzona przy każdym z dziesięciu narzędzi wprost w jego opisie i jest przedmiotem odrębnego sprawdzenia technicznego (test potwierdzający, że narzędzie składu nie zmienia przekazanego kontekstu). Dla wykonawcy oznacza to praktyczną regułę: przekazana do składu treść pojawia się w dokumencie wynikowym dosłownie, bez skrótów, uzupełnień ani przeredagowania; jedyna transformacja, jakiej treść podlega, to nadanie jej odpowiedniego formatowania (czcionka, kolor, tabela, ramka, numeracja) właściwego rodzajowi elementu, do którego została przypisana.

### 2.4. Zwięzłe ujęcie reguł czynności (rozdział 2)

- Wywołanie narzędzia składu przyjmuje kontekst danych oraz ścieżkę zapisu; zwraca dane wyniku (ścieżka, postać, nazwa dokumentu) i odrębną listę ostrzeżeń.
- Ostrzeżenie nie przerywa składu (dokument powstaje mimo niedoskonałości postaci); błąd oznacza brak danych bezwzględnie wymaganych i brak złożonego dokumentu.
- Narzędzia składu nie zmieniają przekazanej treści — odpowiadają wyłącznie za jej postać.

## 3. Szablon firmowy i oznaczenia firmowe

### 3.1. Źródło treści firmowej

Treść firmowa dokumentu — oznaczenie wydawcy, tekst nagłówka, tekst stopki, kolor akcentu głównego i pomocniczego, krój pisma oraz logo — nie jest zaszyta w kodzie narzędzi składu. Jest wsadem odczytywanym z pliku `oznaczenia.json`, umieszczonego w katalogu szablonów firmowych repozytorium (`szablony/firmowe/`), oraz z zasobu graficznego logo, umieszczonego w podkatalogu `assets/` tego samego katalogu. Lokalizację katalogu szablonów firmowych można wskazać zmienną środowiskową; w jej braku stosuje się katalog domyślny repozytorium.

Bieżąca zawartość pliku `oznaczenia.json` ustala: wydawcę („Danaco Core CRS"), klasyfikatora („Danaco Holding Group Sp. z o.o."), tekst nagłówka („sporządzono przez Danaco Core CRS"), tekst stopki („Dokument sporządzony przez Danaco Core CRS (Danaco Holding Group Sp. z o.o.)"), kolor akcentu głównego (oznaczenie szesnastkowe `0F6E56`), kolor akcentu pomocniczego (`5F5E5A`), krój pisma („Calibri") oraz nazwę pliku logo („danaco_logo.png"). Plik zawiera adnotację, że brzmienie i kolory pozostają do potwierdzenia przez Prowadzącego sprawę — są to wartości robocze, nie ostateczne rozstrzygnięcie identyfikacji wizualnej produktu.

### 3.2. Odporność na brak konfiguracji

Wczytanie oznaczeń firmowych nie kończy się niepowodzeniem nawet przy braku pliku konfiguracyjnego albo zasobu logo: stosuje się wówczas bezpieczne wartości zastępcze (te same, które figurują dziś w pliku `oznaczenia.json` jako wartości domyślne kodu), a do listy ostrzeżeń dopisuje się informację o niepełnej konfiguracji. Skład dokumentu pozostaje przez to wykonalny niezależnie od stanu wdrożenia szablonu — brak logo skutkuje nagłówkiem złożonym z samego tekstowego oznaczenia wydawcy, pogrubionego, w kolorze akcentu, zamiast obrazu.

### 3.3. Stan bieżący wdrożenia (do uwagi Starszego Referenta)

Na dzień sporządzenia niniejszego opracowania plik `oznaczenia.json` jest wypełniony wartościami roboczymi, lecz katalog `szablony/firmowe/assets/` nie zawiera jeszcze pliku logo — pole `logo` w pliku konfiguracyjnym wskazuje na plik `danaco_logo.png`, którego fizycznie brak. Skutek praktyczny: każdy dokument złożony w obecnym stanie wdrożenia będzie miał nagłówek złożony z samego tekstu wydawcy, z ostrzeżeniem o nieodnalezionym zasobie logo w odpowiedzi narzędzia składu. Uzupełnienie pliku logo we wskazanym katalogu usuwa to ostrzeżenie bez potrzeby jakiejkolwiek zmiany w kodzie narzędzi składu.

### 3.4. Zwięzłe ujęcie reguł czynności (rozdział 3)

- Treść firmowa pochodzi z pliku `oznaczenia.json` i zasobu logo w katalogu szablonów firmowych, nie z kodu narzędzi.
- Brak pliku konfiguracyjnego albo logo nie przerywa składu — stosuje się wartości zastępcze z ostrzeżeniem.
- Obecny stan wdrożenia: konfiguracja tekstowa jest wypełniona, zasobu logo brak — nagłówki składają się bez obrazu logo do czasu jego dostarczenia.

## 4. Elementy składowe niższego poziomu

Wysokopoziomowe narzędzia składu, opisane w rozdziale 5, budują dokument z powtarzalnych elementów składowych niższego poziomu. Znajomość tych elementów pozwala wykonawcy rozumieć, z czego złożony jest każdy dokument, oraz rozpoznawać przyczynę nieprawidłowości postaci, jeżeli taka wystąpi.

### 4.1. Nagłówek

Element nagłówka składa dwie części dokumentu. Nagłówek sekcji strony (powtarzający się na każdej stronie dokumentu) zawiera logo firmowe — gdy dostępne — albo tekstowe oznaczenie wydawcy, wraz z dolną ramką w kolorze akcentu. Blok tytułowy, umieszczony na początku treści dokumentu (nie w nagłówku strony, lecz jako pierwszy akapit treści), zawiera tytuł dokumentu wielką literą, w kolorze akcentu, oraz wiersz oznaczenia łączący sygnaturę akt, tekst firmowy nagłówka i datę sporządzenia, wyróżniony kursywą i lewą ramką akcentu.

### 4.2. Stopka

Element stopki składa wiersz powtarzający się na każdej stronie dokumentu: górną ramkę w kolorze akcentu, tekst łączący sygnaturę akt, tekst firmowy stopki i datę sporządzenia, a na prawym krańcu wiersza — numerację stron w postaci „Strona N z M", z wykorzystaniem pól dynamicznych dokumentu (aktualizowanych automatycznie przez edytor przy każdym otwarciu albo wydruku dokumentu), nie wartości zaszytej na sztywno.

### 4.3. Metryka

Element metryki składa tabelę dwukolumnową klucz–wartość, przeznaczoną do przedstawienia danych ewidencyjnych dokumentu: sygnatury akt, oznaczenia stron, organu prowadzącego, instancji, daty wszczęcia postępowania, daty sporządzenia dokumentu oraz wydawcy. Pola nieobecne albo puste pomija się w składzie — metryka nie zawiera wierszy z wartością pustą ani zastępczą kreską udającą dane. Pola spoza ustalonej listy, jeżeli zostały przekazane w kontekście, dopisuje się na końcu tabeli w kolejności przekazania, z etykietą utworzoną z nazwy pola. Element metryki służy również do składu dowolnych zestawień o tej samej postaci dwukolumnowej — na przykład zestawienia kosztów, zestawienia terminów, zestawienia wyniku kontroli obligatoryjnych — pod inną nazwą funkcji, lecz identyczną postacią wizualną.

### 4.4. Tabele

Element tabel obejmuje cztery odmiany: tabelę metryczną (opisaną w punkcie 4.3), tabelę z wierszem nagłówkowym i dowolną liczbą wierszy danych (przeznaczoną do zestawień wieloelementowych — wykazów, list, macierzy), wykaz dowodów (odmiana wyspecjalizowana tabeli nagłówkowej, z kolumnami: fakt, dowód, karty akt) oraz oś czasu (odmiana wyspecjalizowana, z kolumnami: data, zdarzenie, odwołanie do akt). Reguła istotna dla wiernego odwzorowania stanu sprawy: gdy zbiór danych przekazanych do tabeli jest pusty, a wykonawca składu wskazał komunikat właściwy na wypadek braku, tabela nie składa się w postaci pustej ani z wierszem pozorującym dane — składa się jawny, nazwany komunikat braku (na przykład „[brak osi czasu — wpis do uzupełnienia]"). Element tabel nie maskuje więc braku ustaleń pozorem ich kompletności.

### 4.5. Sekcje

Element sekcji obejmuje zestaw elementów tekstowych składających treść właściwą dokumentu: tytuł sekcji (z dolną ramką akcentu), podtytuł (wyróżnienie śródsekcyjne), akapit tekstu (justowany, chyba że wskazano inaczej), punkt listy wypunktowanej, listę numerowaną, tezę (wyróżniony jednozdaniowy lead z lewą ramką akcentu — przeznaczony do eksponowania rozstrzygającego stwierdzenia), punkt definicyjny (pogrubiony lead wraz z treścią, w postaci skanowalnej — czytelnej bez czytania całego akapitu) oraz blok (separowany pasaż przeznaczony na dłuższą treść, z opcjonalnym leadem). Osobnym elementem jest oznaczenie robocze — pas ostrzegawczy u góry i u dołu fragmentu dokumentu, przeznaczony do jawnego oznaczenia postaci roboczej niepodlegającej jeszcze zatwierdzeniu, wykorzystywany w szczególności przy składzie konspektu (rozdział 5.5).

### 4.6. Skład do postaci PDF — łagodna degradacja

Zbudowany dokument w postaci wewnętrznej (odpowiadającej plikowi DOCX) podlega, tam gdzie narzędzie tego wymaga, konwersji do postaci PDF. Konwersję wykonuje się w trzech kolejnych stopniach, z których każdy następny jest rezerwą na wypadek niepowodzenia poprzedniego:

Pierwszy stopień to program LibreOffice uruchamiany w trybie bezokiennym (bez interfejsu graficznego), z izolowanym profilem użytkownika i limitem czasu wykonania wynoszącym sto osiemdziesiąt sekund. Ten stopień daje skład jeden do jednego z zachowaniem poprawnej numeracji stron i jest stopniem preferowanym. Drugi stopień, stosowany gdy program LibreOffice nie jest dostępny w środowisku wykonania, to konwersja przy użyciu zainstalowanego pakietu Microsoft Word (dostępna praktycznie wyłącznie w środowisku Windows z zainstalowanym pakietem biurowym). Trzeci stopień, stosowany gdy żaden z dwóch poprzednich programów nie jest dostępny, to zapis dokumentu w postaci DOCX zamiast PDF — postać użyteczna, edytowalna, lecz niebędąca ostatecznym plikiem PDF żądanym przez wywołującego.

Mechanizm składu nigdy nie kończy się błędem z powodu braku programu składu ani nie zwraca ścieżki do pliku, który faktycznie nie powstał — zawsze zwraca ścieżkę dokumentu rzeczywiście zapisanego, wraz z jego rzeczywistą postacią. Przejście do trzeciego stopnia (degradacja do DOCX) jest sygnalizowane w liście ostrzeżeń odpowiedzi narzędzia, z zaleceniem wykonania eksportu do PDF odrębnym środkiem. Skład PDF można też celowo wyłączyć zmienną środowiskową — rozwiązanie stosowane w szczególności w środowiskach testowych, gdzie zapis do PDF byłby zbędny i czasochłonny, a wynik ma pozostać w pełni przewidywalny.

### 4.7. Zwięzłe ujęcie reguł czynności (rozdział 4)

- Dokument budują powtarzalne elementy składowe: nagłówek (logo/tekst + blok tytułowy), stopka (oznaczenie + numeracja stron), metryka (para klucz–wartość), tabele (cztery odmiany, z jawnym komunikatem braku zamiast pozoru danych), sekcje (osiem odmian elementów tekstowych) oraz oznaczenie robocze.
- Skład do PDF następuje w trzech stopniach degradacji łagodnej: LibreOffice bezokienny, rezerwowo Word, w ostateczności zapis DOCX — nigdy błąd z powodu braku programu.
- Degradacja do DOCX jest ostrzeżeniem, nie błędem — dokument powstał, lecz w postaci wymagającej odrębnego eksportu do PDF.

## 5. Narzędzia składu dokumentów — opis każdego z osobna

Poniższe rozdziały opisują każde z dziesięciu narzędzi składu z osobna: jego przeznaczenie, wymaganą postać danych w kontekście składu, liczbę i kolejność sekcji dokumentu oraz uwagi praktyczne właściwe temu rodzajowi dokumentu.

### 5.1. Odpis Karty Sprawy

Narzędzie składa odpis Karty Sprawy — dokument ewidencyjny sprawy — na sześciu kolejnych sekcjach: strony i role procesowe (tabela: rola, oznaczenie/nazwa, dane/status); rodzaj postępowania i właściwość (zestawienie: rodzaj postępowania, tryb, droga sądowa, właściwość rzeczowa, właściwość miejscowa, podstawy); terminy materialne i procesowe (zestawienie stanu przedawnienia wraz z kolorem ostrzegawczym przy stanie ryzyka albo stwierdzonym przedawnieniu, oraz tabela terminów procesowych); koszty i ryzyko kosztowe (zestawienie: wartość przedmiotu sporu, opłata, podstawa opłaty, wynagrodzenie pełnomocnika, ryzyko kosztowe); sygnatura i instancja (zestawienie: sąd, sygnatura, instancja); powiązania (wykaz powiązań poziomych — powaga rzeczy osądzonej i zawisłość sporu — oraz pionowych — wykaz spraw powiązanych). Sekcję zamyka zestawienie wyniku trzech kontroli obligatoryjnych właściwych temu dokumentowi: kontroli dopuszczalności i właściwości, kontroli terminów i kosztów oraz kontroli powiązań, z wynikiem nazwanym (wynik pozytywny, wynik negatywny, wynik odstąpiony) i kolorem odpowiadającym wynikowi.

Dane wejściowe: dane ewidencyjne sprawy (strony, rodzaj i właściwość, terminy wejściowe wraz ze stanem przedawnienia, koszty, sygnatura, powiązania) oraz odrębnie — wynik kontroli obligatoryjnych. Brak danej sekcji renderuje się jako jawny komunikat braku właściwy tej sekcji (na przykład brak stron, brak powiązań, brak zarejestrowanych wyników kontroli).

### 5.2. Odpis Mapy Sprawy

Narzędzie składa odpis Mapy Sprawy — skonsolidowany zbiór ustaleń faktycznych i dowodowych sprawy — na siedmiu kolejnych sekcjach: oś czasu (chronologia zdarzeń jako dowód, w postaci tabeli: data, zdarzenie, odwołanie do akt); wykaz twierdzeń i dowodów (tabela: twierdzenie, status, dowód wraz z odwołaniem do akt, w nawiązaniu do ciężaru dowodu); analiza argumentacyjna i osie sporu (tekst ciągły albo lista punktów, zależnie od postaci przekazanych danych); ujęcie narracji strony przeciwnej (tabela zestawiająca zakres ustalenia z tym, co strona przeciwna eksponuje albo przemilcza); mapa domniemań i szczególnych reguł dowodowych (dla każdego domniemania: siła, teza, dowody wskazane z odwołaniem do konkretnego miejsca akt, warunek jego obalenia); harmonogram i terminy krytyczne (tabela: termin/data, czynność, skutek/uwaga); mapa dowodowa — ciężar dowodu, luki dowodowe oraz wnioski dowodowe.

Dane wejściowe pochodzą z ustaleń analizy akt sprawy, w podziale odpowiadającym jej trzem zakresom (rekonstrukcja warstwy faktycznej i dowodowej, dekompozycja narracji strony przeciwnej, hipotezy niewiarygodności, harmonogram, mapa dowodowa). Każda z siedmiu sekcji, przy braku odpowiadających jej danych, renderuje się z jawnym komunikatem braku właściwym jej treści — na przykład brak osi czasu, brak wykazu twierdzeń, brak mapy domniemań (odczytywany wówczas jako brak ustalonych sprzeczności, nie jako błąd składu).

### 5.3. Analiza Prawna

Narzędzie składa Analizę Prawną — zbiorcze opracowanie ustaleń prawnych sprawy — na sześciu kolejnych sekcjach: podstawy prawne wraz z metrykami temporalnymi (tabela: norma, metryka temporalna wskazująca brzmienie obowiązujące w dacie zdarzenia — zasada tempus regit actum, teza albo zastosowanie); linie orzecznicze (tabela: sygnatura albo pozycja źródła, prowieniencja — odwołanie do źródła ustalenia, teza wraz z siłą wynikającą z rankingu, jeżeli ustalono); kontrola zgodności konstytucyjno-konwencyjnej (zestawienie, albo — gdy nie dotyczy sprawy — jawne stwierdzenie braku zarzutu niekonstytucyjności lub niezgodności konwencyjnej); subsumpcja w postaci podstaw pięcioelementowych (dla każdej podstawy, w każdym wariancie, jeżeli ustalono więcej niż jeden: norma, próg, fakt, dowód, skutek); argumentacja nieoczywista (klauzule generalne, ukryta lex specialis, wraz z syntezą, jeżeli ją sformułowano); kandydaci na zasadniczą linię procesową (tabela: podstawa, siła wstępna, uzasadnienie).

Dane wejściowe pochodzą z ustaleń czynności analizy prawnej (podstawy prawne, orzecznictwo, zgodność konstytucyjno-konwencyjna, subsumpcja, argumentacja nieoczywista, kandydaci na linię procesową). Brak danych właściwej sekcji renderuje się jako jawny komunikat braku odpowiadający jej treści — na przykład brak podstaw prawnych, brak linii orzeczniczych, brak podstaw subsumpcyjnych; kandydaci na linię, jeżeli brak ich ustalenia, opisuje się jako przekazanie do czynności strategii procesowej.

### 5.4. Memorandum Sprawy

Narzędzie składa Memorandum Sprawy — zbiorcze opracowanie przeznaczone dla Prowadzącego sprawę — na siedmiu kolejnych sekcjach: zasadnicza linia procesowa wraz z jej oceną (dla każdej ustalonej linii: ocena złożona z wartości, najsłabszego składnika linii i wartości oczekiwanej, wraz z wykazem składników linii); argument rozstrzygający, podważający linię strony przeciwnej (zestawienie: punkt nośny strony przeciwnej, sposób jego podważenia, siła kalkulowana podważenia); macierz kontrargumentów (tabela: zakres, kontrargument, ryzyko — w układzie odpowiadającym sześciu wymiarom kontrargumentacji); prognoza ilościowa (tabela scenariuszy wraz z prawdopodobieństwem i wynikiem pieniężnym, wartość oczekiwana i próg ugodowy, ryzyko ogona rozkładu — maksymalna strata, prawdopodobieństwo ruiny, koszty skrajne); granice ustępstw ugodowych (widełki ugodowe, najlepsza alternatywa dla negocjowanego porozumienia, ocena oferty strony przeciwnej, jeżeli złożono); linie zapasowe, przewidziane na wypadek nieutrzymania stanowiska w sądzie próbnym; rekomendacja końcowa.

Dane wejściowe pochodzą z ustaleń strategii procesowej (linia wiodąca, argument rozstrzygający, kontrargumentacja, prognoza, granice ugody, linie zapasowe, rekomendacja). Rekomendacja, jeżeli nie została sformułowana odrębnie, składa się z tekstu domyślnego wskazującego prowadzenie zasadniczej linii procesowej, akceptowalność ugody powyżej progu wartości oczekiwanej oraz przejście na linię zapasową przy nieutrzymaniu stanowiska w sądzie próbnym — tekst ten stanowi wyłącznie wartość zastępczą składu, nie ustalenie merytoryczne, i podlega zastąpieniu rzeczywistą rekomendacją, gdy tylko zostanie sformułowana w czynności strategii procesowej.

### 5.5. Konspekt pisma

Narzędzie składa konspekt pisma — postać roboczą, jeszcze niepodlegającą złożeniu, przeznaczoną do zatwierdzenia przez Prowadzącego sprawę. Dokument otwiera oznaczenie robocze (pas ostrzegawczy) z tekstem stwierdzającym wprost, że dokument wymaga zatwierdzenia i nie jest pismem procesowym, a następnie — jeżeli wskazano rodzaj pisma — jego oznaczenie. Dalej następuje kolejno dwanaście pól kanonu konspektu, każde jako odrębna sekcja: oznaczenie sprawy, strona obsługiwana w sprawie, żądania, cel pisma w toku sprawy, porządek zarzutów albo twierdzeń, podstawy, wykaz dowodów, zasadnicza linia procesowa, materiał świadomie odroczony wraz z podstawą jego dopuszczalności, terminy, zastrzeżenia, wnioski. Każde pole, którego treści nie przekazano, renderuje się z jawnym oznaczeniem „do uzupełnienia w redakcji" — nigdy jako pole puste bez wyjaśnienia. Dokument zamyka sekcja statusu, z tekstem stwierdzającym, że konspekt wymaga zatwierdzenia Prowadzącego sprawę, a redakcję pisma podejmuje się dopiero po zatwierdzeniu, na podstawie zatwierdzonego konspektu, przy czym finalne pismo procesowe sporządza się na odrębnym, dedykowanym wzorcu (opisanym w rozdziale 5.6), nie na wzorcu opracowań sprawy właściwym konspektowi.

Dane wejściowe: słownik dwunastu pól konspektu, każde jako tekst albo lista pozycji. Uwaga praktyczna: dokument konspektu — inaczej niż odpisy Karty i Mapy Sprawy, Analiza Prawna i Memorandum — nosi identyfikację wizualną Danaco Core (szablon firmowy z nagłówkiem, logo i akcentem), lecz jest wyraźnie oznaczony jako postać robocza pasem ostrzegawczym; nie należy mylić tej postaci z ostatecznym pismem procesowym, które nie nosi identyfikacji wizualnej Danaco w ogóle (rozdział 5.6).

### 5.6. Pismo procesowe — wzorzec krótki i obszerny

Pismo procesowe różni się od pozostałych dokumentów opisanych w niniejszym module dwiema cechami zasadniczymi. Po pierwsze, nie nosi identyfikacji wizualnej Danaco Core (brak nagłówka firmowego, logo, koloru akcentu) — pismo procesowe ma pozostać dokumentem zdatnym do wniesienia w obrocie procesowym, w postaci właściwej pismu kierowanemu do sądu albo organu, nie dokumentem wewnętrznym kancelarii. Po drugie, pozostaje w postaci edytowalnej DOCX jako postać podstawowa; eksport do PDF jest czynnością odrębną, wykonywaną na żądanie.

Pismo składa się według stałego wzorca dziewięciu oznaczonych literami sekcji: komparycja procesowa (oznaczenie stron i organu, sekcja obligatoryjna); tytuł pisma (rodzaj pisma wielką literą, z opcjonalnym podtytułem — sekcja obligatoryjna, renderowana jako nagłówek pisma, nie jako osobna sekcja tytułowana); podstawa prawna i faktyczna (sekcja nieobligatoryjna, z odrębnymi podsekcjami dla podstawy prawnej i podstawy faktycznej, jeżeli obie przekazano); wprowadzenie (nieobligatoryjne); wniosek o zabezpieczenie (nieobligatoryjne — sekcja właściwa wyłącznie pismom łączącym żądanie główne z wnioskiem o zabezpieczenie roszczenia); petitum — żądania pisma (sekcja obligatoryjna, renderowana jako lista numerowana żądań, jeżeli przekazano listę, albo jako tekst ciągły); uzasadnienie (nieobligatoryjne, z możliwością podziału na numerowane rozdziały tematyczne, każdy z własnym tytułem); konkluzja i wnioski końcowe (sekcja obligatoryjna); załączniki (nieobligatoryjne, renderowane jako lista pozycji oznaczonych kolejnym numerem z nawiasem).

Rozróżnienie między pismem „krótkim" a „obszernym", którego oczekuje wykonawca, nie jest rozróżnieniem dwóch odrębnych narzędzi składu — jest jednym narzędziem stosującym dwa uzupełniające się mechanizmy do dwóch odmiennych zakresów treści przekazanej w kontekście. Pierwszy mechanizm dotyczy treści: sekcje nieobligatoryjne (podstawa, wprowadzenie, wniosek o zabezpieczenie, uzasadnienie w postaci rozbudowanej, załączniki), którym nie przekazano treści, pomija się w składzie w całości — nie renderuje się dla nich nawet nagłówka sekcji (reguła skracania). Drugi mechanizm dotyczy postaci strony: kontekst może wskazać wprost klasę pisma (`krótkie` albo `obszerne` w polu `klasa`) albo klasę tę wyprowadza się automatycznie z profilu pisma (na przykład profil „wniosek dowodowy" albo „wniosek o pełnomocnika" rozstrzyga się na klasę krótką; profil „apelacja" albo „pozew" — na klasę obszerną; brak sygnalu rozstrzyga na korzyść klasy obszernej). Klasa wskazuje, który z dwóch zatwierdzonych szablonów firmowych (rozdział 5.6.1) dostarcza geometrię strony złożonego pisma.

Pismo krótkie (typowo: wniosek incydentalny, pismo procesowe o wąskim przedmiocie) przekazuje w kontekście wyłącznie sekcje obligatoryjne — komparycję, tytuł, petitum, konkluzję — i ewentualnie zwięzłą podstawę; skład takiego pisma daje dokument złożony z czterech–pięciu sekcji. Pismo obszerne (typowo: pozew, apelacja, sprzeciw) przekazuje w kontekście pełny zestaw pól, w tym rozbudowane uzasadnienie podzielone na rozdziały tematyczne oraz wykaz załączników; skład takiego pisma daje dokument wielosekcyjny, z pełnym wywodem. Wykonawca przygotowujący kontekst składu decyduje więc o postaci pisma przez dwie niezależne decyzje: zakres treści przekazanej do poszczególnych pól wzorca (rozstrzyga liczbę i dobór sekcji) oraz — opcjonalnie — jawne wskazanie klasy pisma (rozstrzyga, który z dwóch szablonów strony zastosowano); w braku jawnego wskazania klasa wynika z profilu pisma.

Skład pisma odbywa się na czcionce Times New Roman, w rozmiarze dwunastu punktów, z interlinią półtorej, na stronie formatu A4 z marginesami 25,4 milimetra — parametry właściwe wzorcowi sądowemu, odmienne od parametrów opracowań sprawy (Calibri, dziesięć punktów). Pismo składa się na jednym z dwóch dedykowanych szablonów pliku DOCX operatora, właściwym ustalonej klasie pisma (szczegóły w rozdziale 5.6.1); w braku pliku szablonu właściwego danej klasie pismo składa się na czystym dokumencie A4, zgodnie z wzorcem dziewięciu sekcji zaszytym w kodzie narzędzia, bez utraty żadnej z sekcji ani ich kolejności. Stopka pisma zawiera wyłącznie numer ewidencji wewnętrznej dokumentu oraz oznaczenie sporządzającego — nie jest to identyfikacja wizualna Danaco, lecz oznaczenie czysto ewidencyjne egzemplarza; tworzy się ją zawsze od nowa, również gdy szablon niósł własną treść nagłówka albo stopki (na przykład numerację stron albo oznaczenie sygnatury) — treść ta zostaje usunięta przy otwarciu szablonu, tak by w stopce nie pozostał ślad treści niepochodzącej z bieżącego składu.

Narzędzie podstawowe (`zloz_pismo_procesowe`) zwraca ścieżkę pliku DOCX — postać źródłowa i docelowa pisma jednocześnie. Narzędzie rozszerzone (`zloz_pismo_procesowe_pdf`) wykonuje dodatkowo eksport do PDF, z tym samym mechanizmem łagodnej degradacji opisanym w rozdziale 4.6; źródłem edycji pozostaje zawsze plik DOCX, PDF jest egzemplarzem pochodnym przeznaczonym do wydania, nie do dalszej redakcji.

#### 5.6.1. Dwa szablony pisma procesowego (do uwagi Starszego Referenta)

Katalog przeznaczony na dedykowane szablony pisma procesowego (`szablony/pisma/`) zawiera dwa pliki zatwierdzone przez Prowadzącego sprawę: szablon właściwy klasie obszernej (`szablon-pisma-procesowego-obszerne.docx`) i szablon właściwy klasie krótkiej (`szablon-pisma-procesowego-krotkie.docx`). Każdy z dwóch plików można też wskazać osobno zmienną środowiskową (odpowiednio dla klasy obszernej i klasy krótkiej), z pominięciem pliku katalogowego; zmienna środowiskowa ogólna, wskazująca jeden plik niezależnie od klasy, pozostaje dostępna do zastosowania doraźnego.

Oba pliki dostarczają wyłącznie geometrię strony złożonego pisma — marginesy i ustawienia sekcji dokumentu zatwierdzone jako właściwe każdej z dwóch klas. Żaden z dwóch plików nie jest szablonem podstawieniowym: ich własna treść początkowa — w tym nagłówki wzorcowe i oznaczenia w nawiasach kwadratowych przeznaczone do ręcznego wypełnienia, a także wszelka treść niesiona w nagłówku albo stopce strony (na przykład numeracja stron) — zostaje usunięta automatycznie przy otwarciu pliku, zanim narzędzie złoży w dokumencie właściwą treść pisma według wzorca dziewięciu sekcji opisanego powyżej. Innymi słowy: z pliku szablonu przejmuje się układ strony, nie tekst na niej zapisany — cała treść ostatecznego pisma pochodzi wyłącznie z pól kontekstu (`ctx['pismo']`), zgodnie z zasadą, że skład odpowiada wyłącznie za postać. W braku pliku właściwego ustalonej klasie (na przykład po jego przeniesieniu albo usunięciu) pismo składa się na czystym dokumencie A4 zgodnym z wzorcem — bez utraty żadnej sekcji.

### 5.7. Zarządzenie Starszego Referenta

Narzędzie składa zarządzenie Starszego Referenta na ośmiu kolejnych sekcjach: oznaczenie sprawy i stron (metryka: sygnatura, strony, organ, instancja, data wszczęcia, data wydania — wraz z tabelą stron i ich pełnomocników, jeżeli przekazano); wykaz dokumentów korespondencji objętych zarządzeniem (tabela: numer rejestracyjny, rodzaj dokumentu, data dokumentu, data doręczenia); stwierdzenie prawidłowości dekretacji (tekst, z wartością zastępczą stwierdzającą prawidłowość dekretacji w braku odmiennej treści); wyniki analizy wstępnej (zestawienie: terminy procesowe, koszty, rodzaj postępowania, sprawy powiązane, wraz z osobnym wykazem znaczenia procesowego dokumentów, jeżeli przekazano); rozstrzygnięcie o brakach formalnych (wykaz braków wraz z terminem uzupełnienia i skutkiem nieuzupełnienia, albo jawne stwierdzenie braku braków formalnych); kwalifikacja dalszego biegu (teza wskazująca wybrane postępowanie, wraz z uzasadnieniem wyboru i adnotacją o równoległej czynności procesowej, jeżeli zachodzi); termin reakcji i klauzula pilności (zestawienie zatwierdzonego terminu reakcji i klauzuli pilności, z kolorem ostrzegawczym przy klauzuli przyspieszonej); polecenia dla dalszego biegu (wykaz poleceń). Dokument zamyka sekcja oznaczenia i adnotacji: kto wydał zarządzenie i kiedy, oraz wydzielone miejsce na adnotacje Prowadzącego sprawę.

Dane wejściowe: pełny zapis zarządzenia w podziale odpowiadającym ośmiu sekcjom. Narzędzie odmawia składu (zwraca błąd braku danych), jeżeli w kontekście nie przekazano żadnej treści zarządzenia w ogóle — w odróżnieniu od pozostałych narzędzi opisanych w tym rozdziale, które przy braku danych poszczególnych sekcji renderują jawny komunikat braku, nie odmawiają całego składu.

### 5.8. Opracowanie ogólne z bloków treści

Narzędzie stanowi najbardziej ogólny generator warstwy składu — przeznaczony do sporządzania dokumentów niemieszczących się w żadnym z sześciu wyspecjalizowanych wzorców opisanych powyżej (5.1–5.5, 5.7). Treść przekazuje się jako uporządkowaną listę bloków, z których każdy ma określony typ i odpowiadającą mu zawartość: blok nagłówka sekcji, podtytułu albo akapitu (sam tekst); blok tezy (wyróżniony lead); blok separowany (z opcjonalnym leadem i treścią); blok listy wypunktowanej albo listy numerowanej (lista punktów); blok listy definicyjnej (lista par lead–treść); blok tabeli metrycznej (lista par klucz–wartość) oraz blok tabeli z nagłówkiem (nagłówki kolumn, wiersze danych, opcjonalnie szerokości kolumn i komunikat na wypadek braku danych). Opcjonalnie można przekazać oznaczenie robocze dokumentu, renderowane jak w konspekcie (rozdział 5.5). Narzędzie odmawia składu, jeżeli lista bloków treści jest pusta — dokument bez żadnej treści nie zostaje złożony.

Zastosowanie praktyczne: narzędzie to jest właściwe dla dokumentów jednorazowych, niestandardowych, dla których nie przewidziano odrębnego wzorca — na przykład opracowania sporządzanego na potrzeby jednorazowego zestawienia albo raportu wewnętrznego niebędącego żadnym z czterech opracowań sprawy, konspektem, zarządzeniem ani pismem procesowym.

### 5.9. Pakiet czterech opracowań sprawy

Narzędzie łączy w jednym wywołaniu skład czterech opracowań sprawy w ustalonej kolejności: odpis Karty Sprawy, odpis Mapy Sprawy, Analiza Prawna, Memorandum Sprawy — dokładnie w tej kolejności, z nazwami plików odzwierciedlającymi tę kolejność liczbowym przedrostkiem (na przykład plik pierwszy w kolejności nosi przedrostek „01", drugi „02" i tak dalej). Narzędzie przyjmuje jeden wspólny kontekst danych, z którego każde z czterech opracowań czerpie właściwą sobie część (dane akt dla Mapy Sprawy, dane ewidencyjne dla Karty Sprawy, ustalenia prawne dla Analizy Prawnej, ustalenia strategii dla Memorandum), oraz jeden katalog docelowy, w którym zapisuje wszystkie cztery pliki. Zwraca listę czterech ścieżek zapisanych dokumentów wraz z ich postacią; jeżeli którekolwiek z opracowań uległo degradacji do postaci DOCX z braku programu składu PDF, odpowiedź niesie zbiorcze ostrzeżenie o tym fakcie, obok ostrzeżeń szczegółowych właściwych poszczególnym opracowaniom.

Zastosowanie praktyczne: narzędzie to jest właściwe przy skierowaniu biegu sprawy do czynności redakcyjnych, gdy Starszy Referent sporządza od razu komplet czterech opracowań sprawy stanowiących materiał redakcji (rozdział 1.5 modułu `danaco-redakcja`), zamiast wywoływać cztery odrębne narzędzia jedno po drugim.

### 5.10. Zwięzłe ujęcie reguł czynności (rozdział 5)

- Dziewięć wysokopoziomowych narzędzi (poza pakietem zbiorczym) odpowiada dziewięciu odrębnym rodzajom dokumentu; dziesiąte narzędzie (pakiet) łączy cztery z nich w jedno wywołanie.
- Cztery opracowania sprawy oraz zarządzenie i konspekt noszą identyfikację wizualną Danaco Core (nagłówek, logo, akcent); pismo procesowe — w obu odmianach objętościowych — nie nosi tej identyfikacji i jest składane na osobnym wzorcu sądowym.
- Rozróżnienie pisma krótkiego od obszernego nie jest wyborem osobnego narzędzia — jest skutkiem dwóch mechanizmów tego samego narzędzia: reguły skracania (dobór sekcji wedle zakresu treści przekazanej w kontekście) i klasy pisma (dobór szablonu strony spośród dwóch zatwierdzonych plików, rozdział 5.6.1).
- Konspekt jest jedynym dokumentem noszącym jednocześnie identyfikację wizualną Danaco i jawne oznaczenie postaci roboczej — nie należy mylić go z pismem procesowym ostatecznym.
- Każde narzędzie, przy braku danych właściwej sekcji, renderuje jawny komunikat braku; wyjątkiem są narzędzia zarządzenia, opracowania ogólnego i pisma procesowego, które odmawiają całego składu przy całkowitym braku treści wejściowej.

## 6. Obsługa błędów i ostrzeżeń — reguły ogólne

### 6.1. Rozpoznanie rodzaju nieprawidłowości

Wykonawca odczytujący wynik wywołania narzędzia składu rozpoznaje trzy odrębne rodzaje sytuacji, wymagające trzech odrębnych reakcji. Pierwsza — powodzenie pełne: dokument zapisany w żądanej postaci, lista ostrzeżeń pusta; dokument gotowy do dalszego biegu bez zastrzeżeń. Druga — powodzenie z ostrzeżeniem: dokument zapisany, lecz z niedoskonałością postaci (brak logo, degradacja do DOCX zamiast PDF, niepełna konfiguracja szablonu firmowego); dokument jest użyteczny i można go przekazać dalej, lecz ostrzeżenie odnotowuje się i, w miarę możliwości, usuwa się jego przyczynę przed kolejnym wywołaniem (uzupełnienie zasobu logo, zapewnienie dostępności programu składu PDF w środowisku wykonania). Trzecia — niepowodzenie: dokument nie powstał, ponieważ w kontekście zabrakło danych bezwzględnie wymaganych; wykonawca uzupełnia kontekst danymi wskazanymi w opisie błędu i ponawia wywołanie.

### 6.2. Zasada nienaruszalności treści przy naprawianiu błędu

Naprawienie błędu braku danych polega wyłącznie na uzupełnieniu kontekstu danymi pochodzącymi z czynności ustalającej treść (analizy akt, analizy prawnej, strategii procesowej, redakcji) — nigdy na wprowadzeniu przez wykonawcę składu własnego, zastępczego sformułowania w miejsce brakującej treści merytorycznej. Jeżeli danych brakuje, ponieważ czynność ustalająca treść ich jeszcze nie wytworzyła, właściwą reakcją jest zwrócenie się o ich uzupełnienie do czynności właściwej, nie samodzielne uzupełnienie ich przez wykonawcę warstwy składu.

### 6.3. Zwięzłe ujęcie reguł czynności (rozdział 6)

- Trzy rodzaje wyniku: powodzenie pełne, powodzenie z ostrzeżeniem (dokument użyteczny mimo niedoskonałości postaci), niepowodzenie (dokument nie powstał, brak danych bezwzględnie wymaganych).
- Ostrzeżenie odnotowuje się i w miarę możliwości usuwa jego przyczynę; niepowodzenie wymaga uzupełnienia kontekstu i ponowienia wywołania.
- Uzupełnienie brakującej treści następuje wyłącznie z czynności ustalającej treść — nigdy własnym sformułowaniem wykonawcy warstwy składu.

## 7. Katalog typowych błędów obsługi generatorów wraz ze skutkiem

**Potraktowanie ostrzeżenia degradacji jako powodzenia bez zastrzeżeń.** Odczytanie samej ścieżki zapisanego pliku bez sprawdzenia jego rzeczywistej postaci i listy ostrzeżeń, w następstwie czego dokument zdegradowany do DOCX zostaje przekazany dalej jako gotowy PDF. Skutek: dokument przekazany Prowadzącemu sprawę albo do złożenia w postaci niezamierzonej, z zaburzoną numeracją stron względem tej, jaką dałby skład 1:1. Zapobieganie: każdorazowe sprawdzenie pola postaci dokumentu w odpowiedzi narzędzia oraz listy ostrzeżeń przed przekazaniem dokumentu dalej.

**Uzupełnienie brakującej treści własnym sformułowaniem wykonawcy warstwy składu.** Wypełnienie jawnego komunikatu braku (na przykład brakującego wykazu twierdzeń) własnym, niepochodzącym z akt sformułowaniem, zamiast zwrócenia się o uzupełnienie treści do czynności ustalającej ją merytorycznie. Skutek: naruszenie zasady niezmienności treści właściwej warstwie składu; wprowadzenie do dokumentu twierdzenia bez pokrycia w ustaleniach sprawy. Zapobieganie: przestrzeganie granicy między składem a redakcją (rozdział 1.1) — skład nigdy nie jest miejscem wytwarzania treści.

**Pomięcie sekcji obligatoryjnej pisma procesowego przez błędne zakwalifikowanie jej jako zbędnej.** Nieprzekazanie treści dla komparycji, tytułu, petitum albo konkluzji pisma procesowego w błędnym przekonaniu, że regułę skracania stosuje się także do sekcji obligatoryjnych. Skutek: skład pisma z brakującą sekcją obligatoryjną, ponieważ narzędzie renderuje sekcje obligatoryjne zawsze — nawet bez treści renderuje się dla nich nagłówek albo zastępczy komunikat wewnątrz sekcji (na przykład „[petitum — żądania i wnioski do uzupełnienia]"), co pozostawia w dokumencie widoczny ślad niekompletności zamiast oczekiwanej treści właściwej. Zapobieganie: przekazanie treści dla wszystkich czterech sekcji obligatoryjnych pisma (komparycja, tytuł, petitum, konkluzja) niezależnie od tego, czy pismo ma być krótkie, czy obszerne — regułę skracania stosuje się wyłącznie do sekcji nieobligatoryjnych (rozdział 5.6).

**Oczekiwanie, że plik szablonu pisma procesowego przejmuje własną treść do dokumentu końcowego.** Otwarcie jednego z dwóch plików szablonu (rozdział 5.6.1) w edytorze i błędne przyjęcie, że oznaczenia w nawiasach kwadratowych widoczne w pliku (na przykład wskazanie daty, oznaczenia stron albo tytułu pisma) zostaną automatycznie podstawione treścią z kontekstu przy składzie. Skutek: mylne oczekiwanie postaci dokumentu odmiennej od rzeczywiście składanej — plik szablonu dostarcza wyłącznie geometrię strony, jego własna treść początkowa (w tym oznaczenia w nawiasach) zostaje usunięta przy otwarciu, a cała treść ostatecznego pisma pochodzi z pól `ctx['pismo']`. Zapobieganie: przekazanie pełnej treści pisma w kontekście według wzorca dziewięciu sekcji, nie poleganie na treści widocznej w pliku szablonu przy jego bezpośrednim przeglądaniu.

**Pomylenie konspektu z ostatecznym pismem procesowym.** Przekazanie dokumentu konspektu — noszącego identyfikację wizualną Danaco i oznaczenie robocze — jako egzemplarza przeznaczonego do złożenia w postępowaniu, zamiast jako materiału do zatwierdzenia przez Prowadzącego sprawę. Skutek: ryzyko wniesienia w obrocie procesowym dokumentu wyraźnie oznaczonego jako roboczy, z pasem ostrzegawczym i identyfikacją wizualną kancelarii niewłaściwą pismu procesowemu. Zapobieganie: złożenie ostatecznego pisma wyłącznie narzędziem właściwym pismu procesowemu (rozdział 5.6), po zatwierdzeniu konspektu przez Prowadzącego sprawę i wykonaniu redakcji właściwej.

**Wywołanie narzędzia składu przez wykonawcę spoza kręgu uprawnionego.** Próba samodzielnego wywołania narzędzia składu przez Referenta Sprawozdawcę, z pominięciem przekazania ustalonej treści Starszemu Referentowi. Skutek: naruszenie zastrzeżenia rodziny narzędzi składu wyłącznie dla Starszego Referenta (rozdział 1.2); wpis dokumentu do akt i jego wydanie należą wyłącznie do Starszego Referenta. Zapobieganie: przekazanie ustalonej treści w Referacie, z pozostawieniem czynności składu Starszemu Referentowi.

**Traktowanie ostrzeżenia o braku logo albo niepełnej konfiguracji szablonu jako przeszkody dla dalszego biegu.** Wstrzymanie wydania dokumentu z powodu samego ostrzeżenia o niepełnej konfiguracji szablonu firmowego (brak logo, wartości zastępcze tekstu firmowego), mimo że dokument merytorycznie jest kompletny i użyteczny. Skutek: nieuzasadnione opóźnienie biegu sprawy z przyczyny czysto technicznej, niewpływającej na treść ani skuteczność dokumentu. Zapobieganie: odróżnienie ostrzeżenia konfiguracyjnego (niewymagającego wstrzymania biegu) od błędu braku danych merytorycznych (wymagającego uzupełnienia przed dalszym biegiem) — zgodnie z rozdziałem 6.1.

### Zwięzłe ujęcie reguł czynności (rozdział 7)

- Katalog błędów obejmuje w szczególności: mylenie degradacji z pełnym powodzeniem, uzupełnianie treści przez wykonawcę składu, pomijanie sekcji obligatoryjnych pisma, oczekiwanie podstawienia treści z pliku szablonu pisma procesowego, mylenie konspektu z pismem ostatecznym, wywołanie narzędzia poza kręgiem uprawnionym oraz nieuzasadnione wstrzymanie biegu z powodu samego ostrzeżenia konfiguracyjnego.
- Każdy z tych błędów ma odrębny skutek i odrębny sposób zapobiegania, wskazany przy jego opisie; wspólną przyczyną większości jest zatarcie granicy między postacią dokumentu (przedmiot niniejszego modułu) a jego treścią (przedmiot modułów poprzedzających skład).

---

*Danaco Core CRS v3.0*
*© 2025–2026 Danaco Holding Group Sp. z o.o. Wszelkie prawa zastrzeżone — LICENCJA, Dariusz Naharnowicz*

---
_Nota techniczna (poza treścią opracowania): objętość pliku — 43 802 znaki ze spacjami._
