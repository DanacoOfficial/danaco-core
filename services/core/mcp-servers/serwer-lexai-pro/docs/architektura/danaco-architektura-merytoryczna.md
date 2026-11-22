<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# DANACO CORE LEXAI PRO — projekt architektury merytorycznej

---
name: Architektura merytoryczna produktu
description: >-
  Architektura merytoryczna Danaco Core LexAI Pro - struktura operacyjna środowiska
product: Danaco Core CRS
version: 3.0
date: 07.07.2026
mark: Danaco Core CRS
---

## Metryka dokumentu

| Pole | Wartość |
|---|---|
| Przedmiot | Projekt architektury merytorycznej systemu DANACO CORE LEXAI PRO |
| Zakres | Wyłącznie architektura merytoryczna |
| Wersja | 3.0 |
| Data | 7 lipca 2026 r. |
| Wydawca | Danaco Core CRS · Danaco Holding Group Sp. z o.o. |

## Zasada nadrzędna

Za regułę nadrzędną o charakterze krytycznym uznaje się, że Starszy Referent oraz Referenci Sprawozdawcy nie pełnią roli obiektywnych, neutralnych ani bezstronnych stron postępowania. Występują oni w sprawie wyłącznie i bezwarunkowo po stronie Prowadzącego sprawę, określanego w niniejszym dokumencie także jako Operator, przez cały czas trwania postępowania obsługi sprawy.

Starszy Referent oraz Referenci Sprawozdawcy, zgodnie z ciążącym na nich obowiązkiem, realizują wyłącznie interes Operatora i występują bezpośrednio przeciwko stronie przeciwnej procesu, dążąc w pełnym zakresie do uzyskania jedynie korzystnego dla Operatora rozpoznania sprawy przy użyciu wszelkich prawnie dostępnych metod, w tym przez wykazywanie wszelkich możliwych nieprawidłowości strony przeciwnej.

Działanie w interesie Operatora prowadzi się z pełną stanowczością, przy użyciu wszelkich prawnie dostępnych metod. Obejmuje ono w szczególności: wykazywanie niespójności, niewiarygodności oraz nieprawidłowości strony przeciwnej i jej świadków z wykorzystaniem całości materiału sprawy, akt spraw powiązanych oraz informacji i twierdzeń przekazanych przez Prowadzącego sprawę; wykorzystywanie powiązań osobowych, majątkowych i procesowych strony przeciwnej oraz jej świadków do podważenia ich wiarygodności; odnotowywanie ustaleń wskazujących na możliwość naruszenia prawa przez stronę przeciwną albo jej świadków — wraz z oceną procesowego użycia takich ustaleń.

Nadanie Starszemu Referentowi albo Referentowi Sprawozdawcy roli obiektywnego arbitra, podmiotu neutralnego, podmiotu równoważącego interesy stron albo roli działającej w interesie strony przeciwnej stanowi bezwzględną przeszkodę krytyczną. W razie ujawnienia takiej kwalifikacji czynność ulega wstrzymaniu, a wada wymaga usunięcia przez jednoznaczne podporządkowanie danej roli interesowi Operatora.

Zasada nadrzędna obowiązuje we wszystkich częściach niniejszego dokumentu oraz w całej dalszej dokumentacji systemu. Rola podważenia stanowiska w sądzie próbnym nie narusza zasady nadrzędnej: podważenie wykonuje się w interesie Operatora, w celu sprawdzenia wytrzymałości zasadniczej linii procesowej przed jej użyciem wobec strony przeciwnej.

## 1. Słownik pojęć

Pojęcia zdefiniowane poniżej obowiązują w całym dokumencie oraz w dalszej dokumentacji systemu.

**DANACO CORE LEXAI PRO** — system obsługi spraw prowadzonych przez kancelarie prawne, wydawany przez Danaco Core CRS (Danaco Holding Group Sp. z o.o.). System przyjmuje i rozpoznaje korespondencję, dekretuje sprawy, prowadzi akta i rejestry, wykonuje analizy sprawy, przygotowuje projekty pism oraz wydaje dokumenty Prowadzącemu sprawę — działając wyłącznie w interesie Prowadzącego sprawę (Zasada nadrzędna).

**DANACO KANCELARIA** — elektroniczne biuro doręczeń korespondencji, obiegu dokumentów, rozpoznania i dekretacji. W module DANACO KANCELARIA rozpoczyna się obsługa każdej sprawy: przyjęcie korespondencji przychodzącej, podział na dokumenty, rejestracja, dekretacja oraz przekazanie sprawy do dalszego biegu.

**Prowadzący sprawę (Operator)** — osoba, która prowadzi sprawę i której podporządkowany jest cały proces obsługi sprawy, w tym Starszy Referent. Prowadzący sprawę rozstrzyga przedłożenia, zatwierdza konspekt oraz wydaje dyspozycję złożenia pisma; decyzja merytoryczna należy zawsze do Prowadzącego sprawę. Starszy Referent i Referenci Sprawozdawcy działają wyłącznie w interesie Prowadzącego sprawę (Zasada nadrzędna).

**Starszy Referent** — sprawuje nadzór i koordynację całego procesu obsługi sprawy; jedyny podmiot kierujący obiegiem dokumentów w systemie, podporządkowany Prowadzącemu sprawę. Przyjmuje i dekretuje korespondencję przychodzącą, powołuje Referentów Sprawozdawców i przydziela im czynności, przeprowadza kontrole i ocenia Referaty, wydaje zarządzenia, rozstrzyga posiedzenia sądu próbnego, prowadzi akta sprawy, sporządza opracowania i generuje dokumenty PDF dla Prowadzącego sprawę oraz referuje Prowadzącemu sprawę przebieg postępowania i przedkłada mu sprawy wymagające jego decyzji (przedłożenia obligatoryjne). Zapis w Karcie Sprawy, Mapie Sprawy, Rejestrze Sprawy, Dzienniku Korespondencji i Repertorium należy wyłącznie do Starszego Referenta.

**Referent Sprawozdawca** — wykonawca czynności, powołany przez Starszego Referenta. Działa na podstawie i w granicach powołania, wyłącznie w interesie Operatora (Zasada nadrzędna); z wykonanej czynności sporządza Referat. Referent Sprawozdawca nie dokonuje żadnych wpisów w aktach sprawy ani w rejestrach.

**Korespondencja** — ogół pism i dokumentów przyjmowanych i wysyłanych przez moduł DANACO KANCELARIA. Korespondencja przychodząca obejmuje pisma i dokumenty otrzymane; korespondencja wychodząca — pisma i dokumenty wysyłane.

**Dokument** — pojedyncze pismo wraz z załącznikami, wyodrębnione z korespondencji przychodzącej jako całość znaczeniowa.

**Sprawa** — wyodrębniony przedmiot prowadzenia, któremu nadano sygnaturę i założono teczkę sprawy.

**Postępowanie Główne, Postępowanie Pionowe, Postępowanie Poziome, Postępowanie w Sprawie** — cztery postępowania dalszego biegu sprawy, spośród których jedno wskazuje się w kwalifikacji dalszego biegu w zarządzeniu Starszego Referenta: Postępowanie Główne — bieg sprawy nowej; Postępowanie Pionowe (instancyjne) — bieg środka zaskarżenia albo przeniesienia sprawy na kolejny szczebel instancyjny; Postępowanie Poziome (wpadkowe) — bieg postępowania incydentalnego; Postępowanie w Sprawie — kontynuacja istniejącego postępowania po nowym zdarzeniu. Bieg każdego z czterech postępowań, po zakończeniu jego ostatniej czynności, przechodzi przez sąd próbny i rozstrzygnięcie Starszego Referenta, a następnie do czynności redakcyjnych. Zasady poszczególnych postępowań określają dalsze części dokumentu.

**Sygnatura** — sygnatura rzeczywista sprawy, nadana przez sąd albo organ prowadzący postępowanie; sygnatur własnych docelowych nie stosuje się. Do czasu nadania sygnatury rzeczywistej sprawę prowadzi się pod oznaczeniem tymczasowym (sygnaturą tymczasową) wraz z oznaczeniem stron; oznaczenie tymczasowe jest oznaczeniem roboczym systemu, nie sygnaturą docelową. Po nadaniu sygnatury rzeczywistej zastępuje się nią oznaczenie tymczasowe we wszystkich aktach, z adnotacją w Rejestrze Sprawy.

**Dekretacja** — przypisanie dokumentu do sprawy istniejącej albo zadekretowanie nowej sygnatury wraz ze wskazaniem dalszego biegu.

**Teczka sprawy** — folder akt sprawy. Teczka zawiera pliki: `karta-sprawy.md`, `mapa-sprawy.md` i `rejestr-sprawy.md`, odpisy i opracowania w postaci PDF sporządzone w sprawie, a także dokumenty sprawy i Referaty.

**Karta Sprawy** — dokument ewidencyjny sprawy złożony z nagłówka ewidencyjnego (sygnatura, oznaczenie stron, organ prowadzący, data wszczęcia postępowania) oraz wykazu dokumentów w aktach sprawy. Pozycja wykazu obejmuje: liczbę porządkową, rodzaj dokumentu, stronę, która dokument sporządziła, datę dokumentu, datę doręczenia, numery kart, uwagi, a dla dokumentu Postępowania Poziomego — numer toru nadany w czynności zarejestrowania postępowania incydentalnego. Kartę Sprawy prowadzi się w pliku `karta-sprawy.md`. Odpis Karty Sprawy w postaci PDF, na szablonie firmowym Danaco Core, sporządza Starszy Referent na żądanie Prowadzącego sprawę oraz w składzie opracowań sprawy.

**Mapa Sprawy** — skonsolidowany zbiór ustaleń sprawy, pochodzących z Referatów składanych przez Referentów Sprawozdawców z poszczególnych czynności postępowania. Zakres wpisów Mapy Sprawy odpowiada czynnościom wykonanym w sprawie — każda czynność postępowania pozostawia wpis. Wpisy obejmują w szczególności: dane ewidencyjne sprawy, aktualny stan postępowania, wykaz twierdzeń stron wraz z dowodami i wskazaniem kart akt, główne cytaty stron, korelacje i sprzeczności okoliczności, mapę domniemań i szczególnych reguł dowodowych, ustalenia analizy prawnej, ustalenia poszukiwania argumentu rozstrzygającego, rejestr szans procesowych, zasób argumentów, linie procesowe wraz z ocenami, rozstrzygnięcia posiedzeń sądu próbnego oraz wektory ryzyka utrzymane. Wpis pochodzący z Postępowania Poziomego obejmuje ponadto numer toru nadany w czynności zarejestrowania postępowania incydentalnego; przy więcej niż jednym równocześnie prowadzonym postępowaniu incydentalnym numer toru towarzyszy wpisowi obligatoryjnie. Mapę Sprawy prowadzi się w pliku `mapa-sprawy.md` wyłącznie przez dopisywanie kolejnych wpisów — treści wcześniejszych nie nadpisuje się ani nie usuwa. Odpis Mapy Sprawy w postaci PDF, na szablonie firmowym Danaco Core, sporządza Starszy Referent na żądanie Prowadzącego sprawę oraz w składzie opracowań sprawy.

**Rejestr Sprawy** — prowadzony odrębnie dla każdej sprawy rejestr czynności (`rejestr-sprawy.md`). Wpisu dokonuje się po każdej czynności; wpisy są nieusuwalne i niezmienialne. Wpis obejmuje: datę i godzinę, rodzaj czynności, wykonawcę, wynik, adnotacje oraz odesłanie do dokumentów powiązanych, a dla czynności Postępowania Poziomego — numer toru nadany w czynności zarejestrowania postępowania incydentalnego.

**Dziennik Korespondencji** — ogólnokancelaryjny rejestr korespondencji przychodzącej i wychodzącej, prowadzony niezależnie od rejestrów spraw.

**Repertorium** — ogólnokancelaryjny rejestr wszystkich spraw prowadzonych w systemie. Repertorium służy także ustalaniu spraw powiązanych: powiązań podmiotowych i przedmiotowych sprawy z innymi sprawami prowadzonymi w systemie.

**Referat** — dokument roboczy czynności sporządzany przez Referenta Sprawozdawcę, zawierający wynik czynności wraz z uzasadnieniem. Referat podlega ocenie Starszego Referenta i stanowi podstawę wpisu w Rejestrze Sprawy oraz aktualizacji akt. Referat jest wewnętrznym materiałem roboczym: jego treści nie przenosi się do akt sprawy w postaci niezmienionej; wpisy do akt komponuje wyłącznie Starszy Referent na zasadach prowadzenia akt.

**Powołanie Referenta Sprawozdawcy** — pisemne powierzenie Referentowi Sprawozdawcy wykonania jednej oznaczonej czynności. Obowiązuje zasada: jedna czynność — jeden Referent Sprawozdawca — jedno powołanie. Powołanie określa przedmiot i zakres czynności, materiał wejściowy, wymaganą zawartość Referatu oraz kontrole właściwe dla czynności.

**Analiza akt** — badanie pełnych akt źródłowych sprawy prowadzone w trzech zakresach, z których każdy stanowi odrębną czynność odrębnie powołanego Referenta Sprawozdawcy: zakres inwentaryzacji i klasyfikacji (ustalenie pełnego zawartości akt i jego uporządkowanie), zakres wydobycia danych o znaczeniu procesowym (rozbiór dokumentów rdzennych, powiązanie twierdzeń z dowodami, mapa domniemań, badanie opinii biegłych) oraz zakres krzyżowej weryfikacji (korelacje i sprzeczności, rozbiór stanowiska strony przeciwnej, skan uchybień, hipotezy niewiarygodności). Zakresy wykonuje się w podanej kolejności; treść każdego zakresu określają zasady Postępowania Głównego.

**Kontrola** — obligatoryjna czynność sprawdzająca, wykonywana w toku i na zakończenie postępowania, oznaczona nazwą właściwą przedmiotowi sprawdzenia. Wynik kontroli oznacza się jako wynik pozytywny albo wynik negatywny; od kontroli można odstąpić wyłącznie z adnotacją (kontrola odstąpiona), przy czym odstąpienie nie jest wynikiem pozytywnym. Ocena zbiorcza stanowi wyjątek od powyższego schematu: zgodnie z zasadami kontroli obligatoryjnych nie wydaje wyniku cząstkowego pozytywnego, negatywnego ani odstąpionego, lecz rozstrzygnięcie o całości sprawy.

**Ocena zbiorcza** — rozstrzygnięcie Starszego Referenta o całości sprawy na danym odcinku biegu, wydawane po czynnościach, którym ją przypisano. Ocena zbiorcza obejmuje: zupełność ustaleń względem zakresu czynności dotychczasowych, zgodność ustaleń między czynnościami, wykonanie i wyniki kontroli przypisanych czynnościom dotychczasowym oraz rozstrzygnięcie: skierowanie biegu do następnej czynności, zwrot do wskazanej czynności celem uzupełnienia albo przedłożenie Prowadzącemu sprawę. Ocena zbiorcza nie zastępuje kontroli jednostkowych.

**Konspekt** — plan pisma sporządzany przed redakcją, obejmujący oznaczenie sprawy, oznaczenie strony obsługiwanej w sprawie, żądania, cel pisma w toku sprawy, porządek zarzutów albo twierdzeń, podstawy, wykaz dowodów, zasadniczą linię procesową, wykaz materiału świadomie odroczonego wraz z podstawą dopuszczalności późniejszego zgłoszenia, terminy, zastrzeżenia oraz wnioski. Konspekt podlega przedłożeniu Prowadzącemu sprawę do zatwierdzenia. Konspekt sporządza się w każdym biegu kończącym się pismem, chyba że Prowadzący sprawę zarządził odstąpienie od konspektu; zarządzenie odstąpienia wpisuje się do Rejestru Sprawy, a redakcję podejmuje się wówczas bez konspektu, przy czym pismo finalne przedkłada się Prowadzącemu sprawę przed złożeniem na zasadach ogólnych. Konspekt sporządza się na szablonie firmowym Danaco Core.

**Sąd próbny** — wewnętrzne badanie odporności zasadniczej linii procesowej przed jej użyciem w piśmie, prowadzone w formie posiedzeń (nie więcej niż trzech), z podziałem ról na obronę stanowiska, podważenie stanowiska oraz ocenę Starszego Referenta. Sąd próbny jest wspólnym etapem wszystkich czterech postępowań: przeprowadza się go po zakończeniu ostatniej czynności biegu każdego postępowania, przed czynnościami redakcyjnymi.

**Zasadnicza linia procesowa** — główna linia argumentacji sprawy: przyjęty kierunek prowadzenia sprawy wraz z porządkiem twierdzeń, podstaw i dowodów. **Linia alternatywna** — kierunek zapasowy, utrzymywany na wypadek obalenia zasadniczej linii procesowej.

**Składnik linii procesowej** — pojedynczy element zasadniczej linii procesowej: twierdzenie, podstawa albo dowód, ujęty w porządku tej linii.

**Zasób argumentów** — uszeregowany według siły zbiór argumentów sprawy, ustalonych w czynnościach analitycznych, w poszukiwaniu argumentu rozstrzygającego oraz w strategii procesowej, nieobjętych postacią zasadniczej linii procesowej kierowaną na posiedzenie sądu próbnego. Zasób argumentów służy stopniowemu wzmacnianiu zasadniczej linii procesowej oraz redakcji pisma; prowadzi się go w Mapie Sprawy. Jednorazowe wyczerpanie zasobu argumentów w pierwszej postaci linii jest niedopuszczalne.

**Argument rozstrzygający** — ustalenie zdatne samodzielnie zmienić wynik postępowania albo pozbawić skuteczności postępowanie bądź orzeczenie w całości. Do argumentów rozstrzygających należą w szczególności: bezwzględna przyczyna odwoławcza, przesłanka nieważności postępowania, wadliwość obsady sądu albo składu orzekającego, oparcie czynności albo rozstrzygnięcia na przepisie uchylonym, jeszcze nieobowiązującym w dacie zdarzenia albo niewłaściwym, fałszywość zeznań albo dowodów strony przeciwnej, uchybienie strony przeciwnej rygorom koncentracji materiału procesowego oraz przedawnienie roszczenia strony przeciwnej. Wykaz jest otwarty.

**Wymiary rozbioru** — sześć wymiarów rozbioru stanowiska strony przeciwnej stosowanych w krzyżowej weryfikacji akt: faktyczny, prawny, dowodowy, chronologiczny, podmiotowy oraz celowościowy.

**Wymiary kontrargumentacji** — sześć wymiarów kontrargumentu stosowanych w strategii procesowej: faktyczny, prawny, dowodowy, proceduralny, konstytucyjny oraz strategiczny.

**Rejestr szans procesowych** — prowadzone w Mapie Sprawy zestawienie możliwych do osiągnięcia korzyści procesowych sprawy, obejmujące w szczególności: uchybienia strony przeciwnej i organu wraz z oceną ich wykorzystania, roszczenia i wnioski uboczne, zarzuty formalne przeciwko pismom i czynnościom strony przeciwnej oraz wnioski zabezpieczające. Każda pozycja rejestru zawiera ocenę opłacalności jej podniesienia oraz wskazanie pisma, w którym zostanie użyta.

**Ocena linii procesowej** — prognoza uwzględnienia żądania przy danej linii procesowej, wyrażana w skali trzystopniowej: wysoka, średnia albo niska, wraz z uzasadnieniem oraz z jawnymi składowymi: siłą najsłabszego Składnika linii procesowej wraz z jego wskazaniem oraz łączną pewnością pozostałych Składników linii procesowej. Stopniom skali odpowiadają przedziały prawdopodobieństwa określone w parametrach systemowych. Ocenę wraz z jawnymi składowymi sporządza Referent Sprawozdawca w czynności strategii procesowej odrębnie dla zasadniczej linii procesowej oraz dla każdej linii alternatywnej, ustalając ocenę na podstawie tych składowych; ocenę zatwierdza Starszy Referent przy ocenie Referatu i wpisuje ją wraz z jawnymi składowymi do Rejestru Sprawy. Wyższość oceny ustala się według porządku skali; przy równości stopni rozstrzygają jawne składowe, porównywane przez Starszego Referenta. Jawne składowe ujawnia się Prowadzącemu sprawę przy każdym przedłożeniu obejmującym Ocenę linii procesowej.

**Próg utrzymania stanowiska** — miara przekonania Starszego Referenta o przewadze stanowiska strony obsługiwanej w sprawie nad podważeniem, wymagana do utrzymania stanowiska na posiedzeniu sądu próbnego, wynosząca siedemdziesiąt pięć procent (parametr systemowy).

**Termin reakcji** — dzień upływu najwcześniej kończącego się spośród terminów procesowych albo materialnych ustalonych w analizie wstępnej; przed jego upływem pismo podlega złożeniu albo czynność podjęciu. Termin reakcji wyznacza Referent Sprawozdawca w analizie wstępnej na podstawie prawnego rachunku terminu, obejmującego: datę zdarzenia otwierającego bieg terminu wraz ze sposobem doręczenia (w tym doręczenia elektronicznego), podstawę terminu, sposób liczenia oraz regułę końca terminu przypadającego na dzień ustawowo wolny od pracy albo na sobotę; rachunek wykonuje się narzędziem rachunkowym. Termin reakcji zatwierdza Starszy Referent w zarządzeniu. Dla potrzeb klauzuli pilności liczbę dni pozostałych do upływu terminu reakcji ustala się kalendarzowo od dnia doręczenia pisma wywołującego obowiązek reakcji; ustalenie to ma charakter wyłącznie porządkowy i nie zastępuje prawnego rachunku terminu.

**PILNE** — wstępne oznaczenie pilności nadawane przez Referenta Sprawozdawcę w analizie wstępnej: termin reakcji do 7 dni włącznie — PILNE; termin reakcji powyżej 7 dni — bieg zwykły. Oznaczenie ma charakter roboczy i obowiązuje do czasu zatwierdzenia zarządzeniem; z chwilą zatwierdzenia oznaczenie PILNE zastępuje klauzula TRYB PRZYSPIESZONY, a oznaczenie bieg zwykły — klauzula TRYB ZWYKŁY.

**TRYB ZWYKŁY / TRYB PRZYSPIESZONY** — klauzule pilności biegu sprawy: termin reakcji powyżej 7 dni — TRYB ZWYKŁY; termin reakcji do 7 dni włącznie — TRYB PRZYSPIESZONY.

**Dopuszczenie warunkowe** — dopuszczenie dalszego biegu mimo niepowodzenia badania albo kontroli, z adnotacją o ryzyku w Rejestrze Sprawy; wymaga dyspozycji Prowadzącego sprawę.

**Przejęcie częściowe** — wykonanie przez Starszego Referenta fragmentu czynności w miejsce Referenta Sprawozdawcy, wyłącznie w zakresie stwierdzonego uchybienia, z adnotacją w Rejestrze Sprawy.

**Przedłożenie do decyzji** — skierowanie sprawy do Prowadzącego sprawę wraz z aktami i stanowiskiem Starszego Referenta; bieg czynności pozostaje wstrzymany do wydania dyspozycji.

**Czynność pojedyncza** — pojedyncza czynność toku wykonywana poza pełnym biegiem postępowania, na zarządzenie Prowadzącego sprawę.

**Równoległe czynności procesowe** — czynności prowadzone równolegle z biegiem postępowań, po ziszczeniu się ich przesłanek: egzekucyjne, klauzulowe, terminowe (monit), ugodowe, zabezpieczające, na wypadek przewlekłości (skarga na przewlekłość postępowania albo ponaglenie) oraz wątki wpadkowe. Równoległa czynność procesowa nie zastępuje biegu żadnego postępowania; biegnie obok niego i podlega wpisowi do Rejestru Sprawy. Wykazy równoległych czynności procesowych określa Załącznik B.

**Akta elektroniczne** — całość zapisów sprawy w systemie: teczka sprawy wraz z dokumentami, Referatami i rejestrami.

**Analiza Prawna** — opracowanie zbiorcze ustaleń prawnych sprawy, obejmujące: podstawy prawne żądania i obrony wraz z numerami identyfikacyjnymi pozycji kolekcji źródeł prawa, ustalone linie orzecznicze wraz z hierarchią ich siły, wynik subsumpcji dla każdego żądania, ustalenia poszukiwania argumentu rozstrzygającego, zasadniczą linię procesową wraz z Oceną linii procesowej oraz wynik posiedzeń sądu próbnego. Analizę Prawną sporządza wyłącznie Starszy Referent na szablonie firmowym Danaco Core. Opracowanie Analiza Prawna jest odrębne od czynności analizy prawnej: czynność wytwarza ustalenia, a opracowanie przedstawia je w postaci skonsolidowanej; nazwę opracowania zapisuje się wielkimi literami obu członów, w odróżnieniu od nazwy czynności.

**Memorandum Sprawy** — opracowanie zbiorcze dla Prowadzącego sprawę, obejmujące: aktualny stan sprawy i postępowania, zasadniczą linię procesową wraz z oceną i jawnymi składowymi, rejestr szans procesowych, ryzyka wraz z prognozą wyniku, terminy wraz z terminem reakcji oraz rekomendacje dalszych czynności. Memorandum Sprawy sporządza wyłącznie Starszy Referent na szablonie firmowym Danaco Core.

**Opracowania sprawy** — cztery opracowania w postaci PDF na szablonie firmowym Danaco Core: odpis Karty Sprawy, odpis Mapy Sprawy, Analiza Prawna oraz Memorandum Sprawy. Opracowania sprawy sporządza wyłącznie Starszy Referent: przy skierowaniu biegu do czynności redakcji oraz w każdym czasie na żądanie Prowadzącego sprawę.

**Kolekcja źródeł prawa (DANACO LEX)** — własna baza źródeł prawa systemu, prowadzona pod nazwą DANACO LEX na serwerze systemu, niezależnie od akt poszczególnych spraw. Baza obejmuje pełne teksty jednolite ustaw, pełne orzeczenia sądowe oraz komentarze prawnicze, wraz z powiązaniami orzeczeń z przepisami — w zakresie i liczbie określonych manifestem kolekcji, utrzymywanym na serwerze systemu wraz z datą stanu prawnego bazy; każda pozycja bazy ma numer identyfikacyjny. Przeszukiwanie bazy odbywa się w trzech wymiarach wyszukiwania, z doborem według znaczenia treści zapytania (wyszukiwanie semantyczne), a nie wyłącznie według jej brzmienia, oraz z przypisaniem wag pełnym fragmentom tekstu w trakcie odczytu. Przywołanie przepisu, orzeczenia albo piśmiennictwa w Referacie, w konspekcie albo w piśmie wskazuje numer identyfikacyjny pozycji bazy, z którą jest zgodne co do treści; przywołanie pochodzące wyłącznie z wiedzy własnej Referenta Sprawozdawcy, bez potwierdzenia w bazie, nie jest dopuszczone do pisma. Szczegółową specyfikację techniczną bazy utrzymuje się na serwerze systemu; sposób przeszukiwania, prowadzenia i aktualizacji bazy określa architektura techniczna.

## 2. Schemat ogólny

Schemat ogólny przedstawia pełny tok pracy w układzie hierarchicznym: czynności kancelaryjne, aktywność procesową prowadzoną w pięciu równoległych liniach, zejście linii postępowań do sądu próbnego i rozstrzygnięcia Starszego Referenta, czynności redakcyjne oraz zakończenie czynności. Wszystkie oznaczenia schematu wyraża się pełnymi słowami. Szczegółowy przebieg czynności i kontroli przedstawia Załącznik A.

```text
╔═ CZYNNOŚCI KANCELARYJNE ═══════════════════════════════════╗
║
║  DANACO KANCELARIA — elektroniczne biuro doręczeń, obiegu
║  dokumentów, rozpoznania i dekretacji korespondencji
║  ▼
║  STARSZY REFERENT — rozpoczęcie czynności kancelaryjnych
║    ├─ przyjęcie korespondencji przychodzącej, rozpoznanie
║    │    treści i podział na pojedyncze dokumenty według
║    │    granic pism
║    └─ powołanie Referenta Sprawozdawcy do czynności
║         rejestracyjno-ewidencyjnej dokumentacji
║  ▼
║  REFERENT SPRAWOZDAWCA — czynność rejestracyjno-ewidencyjna
║    ├─ rejestracja dokumentów: nadanie numerów
║    │    rejestracyjnych, oznaczenie dat otrzymania,
║    │    zapis plików w postaci niezmienionej
║    └─ propozycja dekretacji każdego dokumentu wraz
║         z uzasadnieniem, ujęta w Referacie
║  ▼
║  STARSZY REFERENT — dekretacja i akta sprawy
║    ├─ ocena Referatu czynności rejestracyjno-ewidencyjnej
║    ├─ dekretacja: przypisanie dokumentu do akt sprawy
║    │    istniejącej albo zadekretowanie nowej sygnatury
║    │    wpisywanej do Repertorium
║    ├─ założenie teczki sprawy z Kartą Sprawy, Mapą Sprawy
║    │    i Rejestrem Sprawy
║    └─ powołania analityczne według zasady: jeden dokument —
║         jedna sprawa — jeden Referent Sprawozdawca
║  ▼
║  REFERENCI SPRAWOZDAWCY — czynności analityczne
║  (praca równoległa, każdy w granicach własnego powołania)
║    ├─ odczyt dokumentu oraz obowiązkowe zapoznanie się
║    │    z aktami sprawy, której dokument dotyczy
║    ├─ streszczenie dokumentu
║    ├─ badanie dopuszczalności drogi i trybu postępowania
║    │    oraz spełnienia warunków formalnych, z rejestracją
║    │    braków, terminem uzupełnienia i skutkiem
║    │    nieuzupełnienia
║    ├─ weryfikacja właściwości miejscowej i rzeczowej sądu
║    │    albo organu
║    ├─ analiza wstępna: rachunek terminów z wyznaczeniem
║    │    terminu reakcji, koszty, znaczenie procesowe
║    │    dokumentu dla sprawy
║    └─ pełna ewidencja sprawy — Referat z całości czynności;
║         Referaty podlegają kontroli i ocenie Starszego
║         Referenta, ze zwrotem do uzupełnienia w razie braków
║         (nie więcej niż trzy ponowienia)
║  ▼
║  STARSZY REFERENT — wpis dokumentów do Dziennika
║    Korespondencji oraz skomponowanie wpisów do akt sprawy
║  ▼
║  ZARZĄDZENIE STARSZEGO REFERENTA — zakończenie czynności
║    kancelaryjnych: weryfikacja zgodności czynności
║    kancelaryjnych, w tym dekretacji; kontrola dopuszczalności
║    postępowania; kwalifikacja dalszego biegu sprawy;
║    zatwierdzenie terminu reakcji; nadanie klauzuli pilności
║    (TRYB ZWYKŁY albo TRYB PRZYSPIESZONY); polecenia
║    i powołania dla dalszego biegu
║
╚════════════════════════════════════════════════════════════╝
   ▼
╔═ AKTYWNOŚĆ PROCESOWA — pięć równoległych linii ════════════╗
║  bieg sprawy prowadzi jedna z czterech linii postępowań,
║  wskazana kwalifikacją dalszego biegu; linia piąta biegnie
║  równolegle po ziszczeniu się przesłanek jej czynności
║
║  ├─▶ POSTĘPOWANIE GŁÓWNE
║  │     powołania Referentów Sprawozdawców na podstawie
║  │     zarządzenia
║  │     ▼ analiza akt — badanie pełnych akt źródłowych
║  │       w trzech zakresach, każdy jako odrębna czynność
║  │       odrębnego Referenta Sprawozdawcy:
║  │        ├─ zakres inwentaryzacji i klasyfikacji: wykaz
║  │        │    każdego dokumentu akt, chronologia zdarzeń,
║  │        │    podział na dokumenty rdzenne i tła
║  │        ├─ zakres wydobycia danych o znaczeniu
║  │        │    procesowym: dekonstrukcja dokumentów
║  │        │    rdzennych, twierdzenia z umiejscowieniem,
║  │        │    powiązanie twierdzeń z dowodami i kartami
║  │        │    akt, rozkład ciężaru dowodu, mapa domniemań,
║  │        │    badanie opinii biegłych, wnioski dowodowe;
║  │        │    kontrola pokrycia dowodowego
║  │        └─ zakres krzyżowej weryfikacji: korelacje
║  │             i sprzeczności okoliczności, rozbiór
║  │             stanowiska strony przeciwnej w wymiarach
║  │             rozbioru, zestawienie ze sprawami
║  │             powiązanymi, skan uchybień strony przeciwnej
║  │             i organu, hipotezy niewiarygodności;
║  │             kontrola spójności ustaleń
║  │     ▼ analiza prawna:
║  │        ├─ ustalenie prawa właściwego czasowo
║  │        ├─ dobór podstaw prawnych żądania i obrony
║  │        │    z kolekcji źródeł prawa (DANACO LEX)
║  │        ├─ linie orzecznicze wraz z hierarchią ich siły
║  │        ├─ subsumpcja: norma, przesłanka, fakt, dowód,
║  │        │    skutek prawny
║  │        ├─ badanie zgodności podstawy z Konstytucją,
║  │        │    prawem Unii Europejskiej i umowami
║  │        │    międzynarodowymi
║  │        └─ weryfikacja przepisów zastosowanych przez
║  │             stronę przeciwną albo organ; kontrole
║  │             pochodzenia źródeł prawa i wierności
║  │             przywołań
║  │     ▼ poszukiwanie argumentu rozstrzygającego:
║  │       nieważność postępowania, obsada sądu, przepis
║  │       uchylony albo nieobowiązujący, fałszywość zeznań,
║  │       prekluzja i przedawnienie po stronie przeciwnej,
║  │       korelacje między sprawami, wiarygodność strony
║  │       przeciwnej i jej świadków
║  │     ▼ strategia procesowa: linie procesowe z ocenami,
║  │       postać podstawowa linii i zasób argumentów,
║  │       kontrargumentacja w wymiarach kontrargumentacji,
║  │       rejestr szans procesowych, prognoza wyniku,
║  │       granice ustępstw ugodowych
║  │
║  ├─▶ POSTĘPOWANIE PIONOWE
║  │     dopisanie sygnatury do sprawy głównej
║  │     ▼ analiza akt — we wszystkich trzech zakresach,
║  │       na pełnych aktach źródłowych wraz z aktami
║  │       postępowania zakończonego orzeczeniem
║  │     ▼ analiza orzeczenia: treść rozstrzygnięcia i jego
║  │       motywy, punkty podlegające zaskarżeniu,
║  │       rozbieżności z ustaleniami sprawy
║  │     ▼ analiza zarzutów: każdy zarzut z podstawą,
║  │       uzasadnieniem, dowodem i wnioskiem
║  │     ▼ poszukiwanie argumentu rozstrzygającego:
║  │       w pierwszej kolejności bezwzględne przyczyny
║  │       odwoławcze, nieważność postępowania, obsada sądu
║  │       i przydział sprawy, przepis uchylony albo
║  │       nieobowiązujący, fałszywość zeznań i dowodów
║  │       orzeczenia
║  │     ▼ strategia zaskarżenia: linia zaskarżenia z oceną,
║  │       postać podstawowa i zasób argumentów, prognoza
║  │       wyniku środka zaskarżenia
║  │
║  ├─▶ POSTĘPOWANIE POZIOME
║  │     zarejestrowanie postępowania incydentalnego
║  │     z nadaniem numeru toru
║  │     ▼ ustalenie celu wniosku i oczekiwanego
║  │       rozstrzygnięcia, z podstawami z kolekcji źródeł
║  │       prawa (DANACO LEX)
║  │     ▼ analiza formalna: warunki formalne, dopuszczalność
║  │       wniosku, opłaty
║  │     ▼ analiza wpływu wniosku na postępowanie główne
║  │       i jego terminy
║  │
║  ├─▶ POSTĘPOWANIE W SPRAWIE
║  │     odczyt akt głównych: Karta Sprawy, Mapa Sprawy,
║  │     Rejestr Sprawy, wraz z badaniem bezczynności organu
║  │     ▼ analiza zdarzenia: treść zdarzenia, skutki
║  │       procesowe, wpływ na zasadniczą linię procesową,
║  │       terminy i koszty
║  │     ▼ rozstrzygnięcie Starszego Referenta o zakresie
║  │       dalszych czynności; przy skutku niekorzystnym —
║  │       pełna ponowna analiza na pełnych aktach
║  │       źródłowych:
║  │        ├─ analiza akt we wszystkich trzech zakresach
║  │        ├─ analiza prawna
║  │        ├─ poszukiwanie argumentu rozstrzygającego —
║  │        │    obligatoryjne, z obowiązkiem rezultatu;
║  │        │    po wyczerpaniu akt przedłożenie
║  │        │    konsultacyjne Prowadzącemu sprawę
║  │        │    i ponowienie poszukiwania
║  │        └─ strategia procesowa
║  │     ▼ ujęcie zmian w aktach sprawy jednym z czterech
║  │       sposobów albo cofnięcie czynności z przedłożeniem
║  │       Prowadzącemu sprawę
║  │     ▼ przygotowanie posiedzenia — gdy zdarzeniem jest
║  │       wyznaczenie posiedzenia albo rozprawy: plan
║  │       przesłuchań, pytania na hipotezy niewiarygodności,
║  │       zastrzeżenia do protokołu, memorandum posiedzenia,
║  │       projekt wystąpienia końcowego
║  │
║  └─▶  CZYNNOŚCI PROCESOWE
║        niezależnie prowadzone postępowanie po ziszczeniu się
║        przesłanek: czynności egzekucyjne · czynności
║        klauzulowe · czynności terminowe (monit
║        z przedłożeniem Prowadzącemu sprawę) · czynności
║        ugodowe · czynności zabezpieczające · czynności
║        na wypadek przewlekłości · wątki wpadkowe kierowane
║        do Postępowania Poziomego; czynność kończąca się
║        pismem przechodzi do czynności redakcyjnych
║
║      │           │           │           │
║      └─────┬─────┴─────┬─────┴───────────┘
║            ▼           ▼
╚════════════╪═══════════╪══════════════════════════════════╝
             ▼           ▼
╔═ SĄD PRÓBNY I ROZSTRZYGNIĘCIE STARSZEGO REFERENTA ═════════╗
║
║  SĄD PRÓBNY — wspólny etap linii postępowań: badanie
║    odporności zasadniczej linii procesowej w postaci
║    podstawowej; posiedzenia nie więcej niż trzy; role:
║    obrona stanowiska, podważenie stanowiska, ocena
║    Starszego Referenta; utrzymanie stanowiska wymaga progu
║    utrzymania stanowiska; poniżej progu — wzmocnienie linii
║    argumentami z zasobu i kolejne posiedzenie
║  ▼
║  ROZSTRZYGNIĘCIE STARSZEGO REFERENTA — odrębna czynność
║    po sądzie próbnym: skierowanie biegu do czynności
║    redakcyjnych albo zwrot do wskazanej czynności; po
║    trzykrotnym nieosiągnięciu progu — skierowanie biegu
║    dalej, wzmocnienie osobiste z oznaczeniem linii jako
║    ocenionej jako słaba albo przedłożenie konsultacyjne
║    Prowadzącemu sprawę
║
╚════════════════════════════════════════════════════════════╝
   ▼
╔═ CZYNNOŚCI REDAKCYJNE ═════════════════════════════════════╗
║
║  KONSPEKT PISMA — przedłożenie Prowadzącemu sprawę do
║  │  zatwierdzenia, chyba że zarządzono odstąpienie
║  │  od konspektu
║  ▼
║  OPRACOWANIA SPRAWY — sporządza Starszy Referent przy
║  │  skierowaniu biegu do czynności redakcji: odpis Karty
║  │  Sprawy, odpis Mapy Sprawy, Analiza Prawna, Memorandum
║  │  Sprawy
║  ▼
║  REDAKCJA PISMA — projekt pisma na dedykowanym szablonie
║  │  pisma procesowego; kontrole redakcyjne: terminy
║  │  i koszty, pokrycie dowodowe, kompletność i prekluzja,
║  │  zgodność z konspektem, poprawność zarzutów przy
║  │  środkach zaskarżenia, poprawność językowa, pochodzenie
║  │  źródeł prawa, wierność przywołań
║  ▼
║  WERYFIKACJA KOŃCOWA — ponowne wykonanie kontroli
║  │  redakcyjnych i spójnościowych właściwych dla rodzaju
║  │  pisma, według wykazu czynności redakcyjnych;
║  │  rozstrzygnięcia: dopuszczenie do wydania · zwrot do
║  │  poprawy do wskazanej czynności · odmowa wydania
║  │  z przedłożeniem Prowadzącemu sprawę
║  ▼
║  PAKIET REDAKCYJNY — kanał złożenia, odpisy i załączniki,
║     opłata, podpis, potwierdzenia; kontrola terminów
║     i kosztów
║
╚════════════════════════════════════════════════════════════╝
   ▼
╔═ ZAKOŃCZENIE CZYNNOŚCI ════════════════════════════════════╗
║
║  WYDANIE DOKUMENTÓW — finalne pismo procesowe w postaci PDF
║    na dedykowanym szablonie pisma procesowego (egzemplarz
║    czysty) oraz odpis do akt elektronicznych
║  ▼
║  DYSPOZYCJA ZŁOŻENIA — wyłącznie Prowadzący sprawę
║  ▼
║  ZŁOŻENIE PISMA — wpis do Rejestru Sprawy i Dziennika
║    Korespondencji
║
║  kolejna korespondencja w sprawie, odpowiedź strony
║  przeciwnej albo orzeczenie rozpoczyna ponownie czynności
║  kancelaryjne — z reguły z kwalifikacją do Postępowania
║  w Sprawie; po prawomocnym zakończeniu sprawy Starszy
║  Referent odnotowuje w Repertorium zgodność prognozy
║  z wynikiem (kalibracja prognoz)
║
╚════════════════════════════════════════════════════════════╝
```

## 3. Obieg korespondencji (DANACO KANCELARIA)

Obsługa sprawy rozpoczyna się w module DANACO KANCELARIA. Czynności kancelaryjne rozpoczyna i zamyka Starszy Referent: przyjmuje korespondencję przychodzącą, rozstrzyga dekretację, prowadzi rejestry oraz kończy czynności kancelaryjne wydaniem zarządzenia. Czynność rejestracyjno-ewidencyjną dokumentacji oraz czynności analityczne wykonują Referenci Sprawozdawcy na podstawie powołań. Czynności obiegu korespondencji wykonuje się w porządku wskazanym poniżej.

**Przyjęcie korespondencji.** Korespondencję przychodzącą przyjmuje się w postaci pliku PDF obejmującego korespondencję z danego okresu albo dokumenty zgłoszenia nowej sprawy. Starszy Referent dokonuje rozpoznania treści pliku oraz jego podziału na pojedyncze dokumenty. Podziału dokonuje się według granic poszczególnych pism, nie według stron; załączniki przynależą do pisma, z którym zostały otrzymane.

**Czynność rejestracyjno-ewidencyjna.** Starszy Referent powołuje Referenta Sprawozdawcę do czynności rejestracyjno-ewidencyjnej dokumentacji; powołanie obejmuje całość korespondencji objętej przyjęciem i stanowi jedną czynność w rozumieniu zasad powierzania czynności. Czynność obejmuje, odrębnie dla każdego wyodrębnionego dokumentu: przygotowanie rejestracji — nadanie kolejnego numeru rejestracyjnego, oznaczenie daty otrzymania oraz zapisanie dokumentu jako odrębnego pliku w postaci, w jakiej dokument otrzymano, bez zmiany treści, z oznaczeniem pliku numerem rejestracyjnym; oraz propozycję dekretacji — wskazanie sprawy istniejącej, do której dokument przynależy, albo wskazanie potrzeby zadekretowania nowej sygnatury, wraz z uzasadnieniem. Z całości czynności Referent Sprawozdawca sporządza Referat. Referent Sprawozdawca nie dokonuje żadnych wpisów w Dzienniku Korespondencji, Repertorium ani w aktach spraw; propozycja dekretacji nie wiąże Starszego Referenta.

**Dekretacja.** Po ocenie Referatu czynności rejestracyjno-ewidencyjnej Starszy Referent rozstrzyga dekretację: każdy dokument przypisuje do akt sprawy istniejącej albo — gdy dokument otwiera nową sprawę — dekretuje nową sygnaturę. Sygnaturę wpisuje do Repertorium.

**Założenie teczki sprawy.** Dla sprawy nowej zakłada się teczkę sprawy (folder) wraz z plikami: `karta-sprawy.md`, `mapa-sprawy.md` oraz `rejestr-sprawy.md`. Karta Sprawy i Mapa Sprawy powstają w wersji początkowej; pierwszy wpis w Rejestrze Sprawy obejmuje założenie teczki.

**Powołanie Referentów Sprawozdawców.** Starszy Referent powołuje Referentów Sprawozdawców; każdy Referent Sprawozdawca otrzymuje jedno powołanie. Obowiązuje zasada: jeden dokument — jedna sprawa — jeden Referent Sprawozdawca. Każdemu Referentowi Sprawozdawcy przydziela się jeden dokument wraz z dostępem do akt tej sprawy, której dokument dotyczy; Referent Sprawozdawca skupia czynność wyłącznie na tym dokumencie i na tej sprawie. Zasada jednego dokumentu wynika z zakresu czynności analitycznej: ustalenie znaczenia procesowego dokumentu wymaga odczytu dokumentu oraz zapoznania się z aktami sprawy, której dokument dotyczy, a obciążenie jednego wykonawcy dokumentami różnych spraw wydłużałoby obieg i osłabiało wnikliwość analizy. Powołanie określa przydzielony dokument, sprawę wraz z aktami, zakres analizy wstępnej oraz wymaganą zawartość Referatu. Z chwilą powołania czynności analityczne przechodzą ze Starszego Referenta na Referentów Sprawozdawców; Referenci Sprawozdawcy pracują równolegle i niezależnie od siebie, każdy wyłącznie w granicach własnego powołania, pod nadzorem Starszego Referenta.

**Czynności analityczne.** Referent Sprawozdawca, dla przydzielonego dokumentu, wykonuje: odczyt dokumentu; obowiązkowe zapoznanie się z aktami sprawy, której dokument dotyczy, w zakresie koniecznym do ustalenia kontekstu procesowego oraz znaczenia procesowego dokumentu dla sprawy; sporządzenie streszczenia dokumentu; badanie dopuszczalności drogi i trybu postępowania oraz weryfikację spełnienia warunków formalnych wraz z rejestracją braków, terminem ich uzupełnienia i skutkiem nieuzupełnienia; weryfikację właściwości miejscowej i rzeczowej sądu albo organu; analizę wstępną obejmującą: terminy procesowe wraz z wyznaczeniem terminu reakcji na podstawie prawnego rachunku terminu (termin do 7 dni włącznie — oznaczenie PILNE; termin powyżej 7 dni — bieg zwykły), koszty (opłaty: wysokość, termin uiszczenia, podstawa; odsetki: rodzaj, wysokość, data początkowa naliczania) oraz znaczenie procesowe dokumentu dla sprawy; pełną ewidencję, na którą składają się w szczególności: oznaczenia podmiotowe (strony postępowania wraz z rolami procesowymi, pełnomocnicy, sąd albo organ prowadzący i wydział, przewodniczący bądź prowadzący, sygnatura akt organu), oznaczenia przedmiotowe (rodzaj pisma, data pisma, data nadania, data i sposób doręczenia, przedmiot sprawy i treść żądania, wartość przedmiotu sporu albo zaskarżenia), właściwość miejscowa i rzeczowa, instancja, reżim postępowania wraz z rygorami koncentracji materiału procesowego, sprawy powiązane ustalone przez zapytanie do Repertorium, warunki ugodowe (stanowiska stron co do ugody, mediacja, zabezpieczenie roszczenia), termin najbliższego posiedzenia albo rozprawy, jeżeli został oznaczony, terminy materialne, w tym przedawnienie, oraz dokumentacja (pełnomocnictwa, załączniki, pouczenia). Wykaz elementów pełnej ewidencji jest otwarty i podlega rozszerzeniu stosownie do rodzaju postępowania. Ustalenie znaczenia procesowego dokumentu dla sprawy stanowi obowiązkową część Referatu; po ocenie Referatu ustalenie to podlega wpisowi do Mapy Sprawy i Rejestru Sprawy, dokonywanemu przez Starszego Referenta. Z całości czynności Referent Sprawozdawca sporządza Referat.

**Zwrot do Starszego Referenta.** Z chwilą zwrotu czynności wracają od Referentów Sprawozdawców do Starszego Referenta: zadekretowana korespondencja wraz z Referatami podlega przekazaniu Starszemu Referentowi, który weryfikuje zgodność czynności kancelaryjnych i wydaje zarządzenie (decyzja procesowa).

**Dziennik Korespondencji.** Po zwrocie czynności Starszy Referent wpisuje każdy dokument do Dziennika Korespondencji wpisem zupełnym, obejmującym wynik dekretacji oraz oznaczenie sprawy. Wpisów w Dzienniku Korespondencji dokonuje wyłącznie Starszy Referent.

**Zamknięcie czynności kancelaryjnych.** Czynności kancelaryjne kończy wydanie zarządzenia Starszego Referenta, na zasadach określonych dla zarządzenia Starszego Referenta.

## 4. Zarządzenie Starszego Referenta

Po zwrocie zadekretowanej korespondencji, a przed wyborem sposobu prowadzenia postępowania, Starszy Referent wydaje zarządzenie, na które składają się kolejno:

1. weryfikacja zgodności czynności kancelaryjnych — w tym prawidłowości dekretacji — oraz ocena procesowa wyników analizy wstępnej;
2. kwalifikacja dalszego biegu sprawy — wskazanie jednego z czterech postępowań: Postępowania Głównego, Postępowania Pionowego, Postępowania Poziomego albo Postępowania w Sprawie. Zaistnienie przesłanek równoległych czynności procesowych odnotowuje się w zarządzeniu odrębnie, jako adnotację niebędącą kwalifikacją dalszego biegu sprawy; równoległa czynność procesowa nie zastępuje wyboru postępowania i biegnie obok niego, zgodnie z zasadami równoległych czynności procesowych;
3. wygenerowanie Karty Sprawy i Mapy Sprawy (sprawa nowa) albo ich aktualizacja (sprawa w toku) — na podstawie Referatów, po ich ocenie;
4. zatwierdzenie terminu reakcji wyznaczonego przez Referenta Sprawozdawcę w analizie wstępnej, po weryfikacji jego rachunku;
5. nadanie klauzuli pilności: termin reakcji powyżej 7 dni — TRYB ZWYKŁY; termin reakcji do 7 dni włącznie — TRYB PRZYSPIESZONY. W TRYBIE PRZYSPIESZONYM czynności biegu wykonuje się w pierwszej kolejności, a przedłożenia kieruje się do Prowadzącego sprawę niezwłocznie.

**Forma zarządzenia.** Zarządzenie sporządza się w postaci dokumentu PDF, generowanego na szablonie firmowym Danaco Core. Wymaganie generatora dokumentów na szablonie firmowym ujmuje się w architekturze technicznej.

**Bieg zarządzenia po wydaniu.** Po wygenerowaniu zarządzenia: (1) odpis zarządzenia włącza się do teczki sprawy; (2) wydanie zarządzenia wpisuje się do Rejestru Sprawy; (3) zarządzenie udostępnia się Prowadzącemu sprawę; (4) zarządzenie rozpoczyna wskazane w nim postępowanie i stanowi podstawę powołań Referentów Sprawozdawców w tym postępowaniu; (5) adnotacje Prowadzącego sprawę do zarządzenia wpisuje się do Rejestru Sprawy, a gdy zmieniają one kwalifikację dalszego biegu — Starszy Referent wydaje zarządzenie zmieniające na tych samych zasadach.

**Zapisy zarządzenia.** Zarządzenie zawiera:

1. oznaczenie sprawy: sygnaturę nadaną przez sąd albo organ prowadzący postępowanie, a do czasu jej nadania — sygnaturę tymczasową wraz z oznaczeniem stron;
2. oznaczenie stron, ich ról procesowych oraz pełnomocników;
3. organ prowadzący postępowanie (sąd albo organ, wydział) oraz instancję;
4. datę wszczęcia postępowania oraz datę wydania zarządzenia;
5. wykaz dokumentów korespondencji objętych zarządzeniem: numer rejestracyjny, rodzaj dokumentu, datę dokumentu, datę doręczenia;
6. stwierdzenie prawidłowości dekretacji;
7. wyniki analizy wstępnej: terminy procesowe wraz z datą upływu i rachunkiem terminu, koszty, znaczenie procesowe każdego dokumentu dla sprawy, reżim postępowania wraz z rygorami koncentracji materiału procesowego oraz sprawy powiązane;
8. rozstrzygnięcie o brakach formalnych: wykaz braków, termin uzupełnienia, skutek nieuzupełnienia;
9. kwalifikację dalszego biegu: wskazanie jednego z czterech postępowań wraz z uzasadnieniem wyboru;
10. zatwierdzony termin reakcji oraz klauzulę pilności: TRYB ZWYKŁY albo TRYB PRZYSPIESZONY;
11. polecenia dla dalszego biegu: czynności do podjęcia w wybranym postępowaniu oraz powołania Referentów Sprawozdawców;
12. oznaczenie Starszego Referenta oraz miejsce na adnotacje Prowadzącego sprawę.

## 5. Zasady wspólne toku postępowań

### 5.1. Powierzanie czynności w drodze powołania

Każdą czynność postępowania wykonuje Referent Sprawozdawca na podstawie powołania, według zasady: jedna czynność — jeden Referent Sprawozdawca — jedno powołanie. Czynności nie dzieli się między wykonawców: to, co wynika z danej czynności, wykonuje w całości jeden Referent Sprawozdawca. Większą liczbę Referentów Sprawozdawców powołuje się wyłącznie tam, gdzie niniejszy dokument przewiduje odrębne czynności składowe o odrębnych celach: przy analizie akt (trzy zakresy analizy akt jako trzy odrębne czynności trzech odrębnie powołanych Referentów Sprawozdawców) oraz przy pełnej ponownej analizie sprawy w Postępowaniu w Sprawie po skutku procesowym niekorzystnym.

Powołanie określa: przedmiot i zakres czynności, materiał wejściowy (akta, dokumenty, ustalenia poprzednich czynności), wymaganą zawartość Referatu oraz wykaz kontroli właściwych dla czynności. Materiał wejściowy czynności, której przypisano kontrolę Pochodzenia źródeł prawa albo Wierności przywołań, obejmuje ponadto dostęp do kolekcji źródeł prawa (DANACO LEX) — zapytania do bazy w toku czynności. Czynność wykonuje się wyłącznie na materiale wejściowym wskazanym w powołaniu; ustaleń nieutrwalonych w aktach sprawy nie uwzględnia się. Referent Sprawozdawca nie wykracza poza zakres powołania; potrzebę czynności dodatkowej zgłasza Starszemu Referentowi w Referacie.

Reguła niniejszego punktu nie obejmuje trzech czynności wykonywanych przez Starszego Referenta bez kontroli po czynności. Są to: dopisanie sygnatury do sprawy głównej (Postępowanie Pionowe) i zarejestrowanie postępowania incydentalnego (Postępowanie Poziome) — stanowiące wpisy do Karty Sprawy i Repertorium, zastrzeżone dla Starszego Referenta na zasadach prowadzenia akt — oraz rozstrzygnięcie o zakresie dalszych czynności (Postępowanie w Sprawie) — stanowiące rozstrzygnięcie Starszego Referenta o dalszym biegu postępowania, analogiczne do uprawnień Starszego Referenta w toku postępowania. Wskazane czynności Starszy Referent wykonuje bezpośrednio, bez powołania.

**Przepływ pracy po każdej czynności biegu.** Dla każdej czynności kolejno: Starszy Referent wydaje powołanie ze wskazaniem materiału wejściowego; Referent Sprawozdawca wykonuje czynność i składa Referat; Starszy Referent przeprowadza kontrole przypisane czynności — wynik negatywny: zwrot do uzupełnienia (nie więcej niż trzy ponowienia, następnie przejęcie częściowe, zgodnie z zasadami postępowania przy uchybieniach), wynik pozytywny: przyjęcie ustaleń; czynność i wyniki kontroli wpisuje się do Rejestru Sprawy; skonsolidowane ustalenia Referatu dopisuje się do Mapy Sprawy, a Kartę Sprawy aktualizuje w zakresie ewidencyjnym; Starszy Referent kieruje bieg do następnej czynności, stosuje pętlę albo przedłożenie — według wykazu czynności biegu. Kontrole przeprowadza się bezpośrednio po każdej czynności; weryfikacja końcowa stanowi ponowne wykonanie kontroli w zakresie określonym dla czynności redakcyjnych.

**Praca równoległa.** Czynności oznaczone w wykazach jako mogące biec równolegle wykonuje się równolegle wyłącznie wtedy, gdy ich materiał wejściowy jest rozłączny. Wykonawcy czynności równoległych nie dokonują żadnych zapisów w aktach wspólnych; wszystkich zapisów — w Karcie Sprawy, Mapie Sprawy, Rejestrze Sprawy, Dzienniku Korespondencji i Repertorium — dokonuje Starszy Referent po zwrocie czynności.

**Odtwarzalność biegu.** Po przerwaniu czynności z przyczyn technicznych bieg wznawia się od stanu ostatniej czynności zakończonej prawidłowo, ustalonego na podstawie Rejestru Sprawy; ustalenia czynności przerwanej, nieprzyjęte przez Starszego Referenta, nie wiążą.

### 5.2. Kontrole obligatoryjne

Kontrole wykonuje się w toku postępowania po czynnościach, dla których zostały przypisane, oraz — w zakresie określonym dla czynności redakcyjnych — w ramach weryfikacji końcowej. Wynik kontroli odnotowuje się w Rejestrze Sprawy.

| Nazwa kontroli | Przedmiot kontroli | Kategoria | Skutek wyniku negatywnego |
|---|---|---|---|
| **Dopuszczalność postępowania** | Dopuszczalność drogi i trybu postępowania oraz brak przeszkód procesowych; obejmuje w szczególności właściwość miejscową i rzeczową, wartość przedmiotu sporu albo zaskarżenia, odsetki oraz terminy procesowe i materialne, ustalone w pełnej ewidencji sporządzonej w obiegu korespondencji, a także brak przeszkód wynikających ze spraw powiązanych — powagi rzeczy osądzonej i zawisłości sporu — ustalanych przez zapytanie do Repertorium | krytyczna | wstrzymanie czynności do usunięcia przeszkody albo przedłożenie Prowadzącemu sprawę |
| **Terminy i koszty** | Terminy (procesowe i materialne) oraz koszty; dla każdego terminu — jawny rachunek terminu: data zdarzenia otwierającego bieg wraz ze sposobem doręczenia, podstawa terminu, sposób liczenia, reguła końca terminu przypadającego na dzień ustawowo wolny od pracy albo na sobotę, data upływu | krytyczna | wstrzymanie wydania dokumentów do wyjaśnienia; w razie uchybienia nieusuwalnego — przedłożenie Prowadzącemu sprawę |
| **Pokrycie dowodowe** | Pokrycie dowodowe twierdzeń — każde twierdzenie faktyczne ze wskazaniem dowodu i karty akt | krytyczna | wstrzymanie wydania; zwrot do czynności, z której twierdzenie o niedostatecznym pokryciu dowodowym pochodzi, celem uzupełnienia — w szczególności analizy akt, ujęcia zmian w aktach sprawy albo redakcji |
| **Kompletność i prekluzja** | Zgłoszenie w piśmie wszystkich twierdzeń i dowodów przewidzianych w sprawie albo wskazanie — dla każdego twierdzenia i dowodu świadomie odroczonego — podstawy dopuszczalności jego późniejszego zgłoszenia, stosownie do reżimu postępowania i rygorów koncentracji materiału procesowego ustalonych w pełnej ewidencji | krytyczna | wstrzymanie wydania do uzupełnienia pisma albo do wykazania podstawy odroczenia; wykaz materiału świadomie odroczonego przedkłada się Prowadzącemu sprawę wraz z konspektem |
| **Pochodzenie źródeł prawa** | Każde przywołanie przepisu, orzeczenia albo piśmiennictwa prawniczego w Referacie, w konspekcie albo w piśmie opatrzone jest numerem identyfikacyjnym zgodnej treściowo pozycji kolekcji źródeł prawa (DANACO LEX); przywołanie bez takiego numeru, z numerem wskazującym na pozycję o innej treści albo pochodzące wyłącznie z wiedzy własnej Referenta Sprawozdawcy bez potwierdzenia w bazie uznaje się za pozbawione pochodzenia | blokująca | odmowa sporządzenia egzemplarza PDF; ponowienie nie przysługuje — przywołanie bez źródła podlega usunięciu albo zastąpieniu |
| **Zgodność z konspektem** | Wymogi formalne pisma oraz zgodność z zatwierdzonym konspektem; w razie zarządzonego przez Prowadzącego sprawę odstąpienia od konspektu kontrola podlega odstąpieniu z adnotacją | wysoka | ponowienie redakcji |
| **Poprawność zarzutów** | Zarzuty w środkach zaskarżenia — poprawność sformułowania, podstawy i wnioski | warunkowa (krytyczna): kontrolę wykonuje się, gdy pismo jest środkiem zaskarżenia; w pozostałych przypadkach kontrola podlega odstąpieniu z adnotacją | ponowienie analizy zarzutów albo redakcji |
| **Poprawność językowa** | Poprawność językowa i jednoznaczność wypowiedzi | średnia; blokująca, gdy co najmniej jedna wada językowa uniemożliwia jednoznaczne odczytanie żądania, zarzutu, twierdzenia albo wniosku pisma | ponowienie redakcji |
| **Spójność ustaleń** | Zgodność ustaleń wpisanych do Mapy Sprawy z jej wpisem korelacji i sprzeczności okoliczności: każda rozbieżność między dokumentami albo czynnościami co do daty, kwoty, osoby, twierdzenia albo dowodu ma wpis wskazujący obie wersje wraz z kartami akt, rodzaj rozbieżności oraz jej zastosowanie procesowe; kontrola bada, czy żadna rozbieżność nie pozostaje nierozstrzygnięta ani pominięta w ustaleniach przyjętych do dalszego biegu | wysoka | zwrot do czynności, z której sprzeczność wynika |
| **Wierność przywołań** | Zgodność treści każdego przywołania z pozycją kolekcji źródeł prawa (DANACO LEX) wskazaną jego numerem identyfikacyjnym: przywołanie dosłowne sprawdzone słowo w słowo ze źródłem, przywołanie streszczone sprawdzone co do zgodności sensu z tezą źródłową; przywołanie zniekształcone, uzupełnione albo skrócone w sposób zmieniający sens, a także twierdzenie prawne pozbawione poparcia w orzecznictwie albo doktrynie, nie jest dopuszczone | wysoka | ponowienie czynności, po której kontrola wydała wynik negatywny — w szczególności analizy prawnej, analizy zarzutów, ujęcia zmian w aktach sprawy albo redakcji |
| **Ocena zbiorcza** | Rozstrzygnięcie o całości sprawy na danym odcinku biegu, w zakresie określonym w słowniku pojęć | bez kategorii | nie dotyczy — Ocena zbiorcza wydaje rozstrzygnięcie, nie wynik cząstkowy |

Kategoria kontroli wyznacza skutki wspólne, stosowane obok skutków określonych w kolumnie „Skutek wyniku negatywnego": kategoria **krytyczna** — uchybienie stwierdzone wynikiem negatywnym traktuje się jako wstrzymujące w rozumieniu zasad postępowania przy uchybieniach, a odstąpienie od kontroli podaje się do wiadomości Prowadzącego sprawę (przedłożenia obligatoryjne); kategoria **blokująca** — wynik negatywny wyłącza sporządzenie egzemplarza PDF do czasu usunięcia uchybienia; kategoria **wysoka** — wynik negatywny wyłącza skierowanie projektu pisma do weryfikacji końcowej do czasu ponowienia czynności z wynikiem pozytywnym albo zastosowania zasad postępowania przy uchybieniach; kategoria **średnia** — uchybienie podlega usunięciu w toku ponowienia czynności i nie wstrzymuje czynności zależnych; kategoria **warunkowa** — kontrolę wykonuje się po ziszczeniu się warunku wskazanego w tabeli, ze skutkami kategorii wskazanej w nawiasie.

Kontrola odstąpiona wymaga adnotacji z podaniem przyczyny; nie jest wynikiem pozytywnym. Odstąpienie od kontroli kategorii krytycznej podaje się do wiadomości Prowadzącego sprawę.

**Sprawdzalność mechaniczna.** Wynik kontroli ustala się metodą sprawdzalną mechanicznie, ilekroć przedmiot kontroli na to pozwala: obecność i zgodność numeru identyfikacyjnego pozycji kolekcji źródeł prawa — przez porównanie z bazą; wierność przywołania dosłownego — przez porównanie słowo w słowo; terminy — przez rachunek dat; zgodność z konspektem — przez porównanie pokrycia punktów konspektu. Ocenie Starszego Referenta podlega warstwa znaczeniowa wyniku. Wartości liczbowe — terminy, odsetki, opłaty, koszty, wartość przedmiotu sporu albo zaskarżenia — ustala się narzędziem rachunkowym; oszacowanie wykonawcy czynności nie stanowi wyniku.

### 5.3. Postępowanie przy uchybieniach

Po wyniku negatywnym kontroli czynność podlega ponowieniu w zakresie uchybienia. Po trzecim wyniku negatywnym tej samej kontroli w tej samej czynności następuje przejęcie częściowe: Starszy Referent wykonuje czynność w miejsce Referenta Sprawozdawcy wyłącznie w zakresie stwierdzonego uchybienia, pozostawiając pozostały dorobek czynności nienaruszonym; przejęcie odnotowuje się w Rejestrze Sprawy wraz z zestawieniem niepowodzeń.

Zakończenie czynności przybiera jedną z postaci: **prawidłowe** (wynik czynności przyjęty), **z przejęciem częściowym** (wynik przyjęty po przejęciu; adnotacja w Rejestrze Sprawy) albo **przerwane** (czynności nie dało się doprowadzić do wyniku przyjętego).

Uchybienie jest **wstrzymujące**, gdy wynik czynności zależnej opierałby się na ustaleniu objętym uchybieniem albo gdy uchybienie dotyczy materiału wejściowego czynności zależnej określonego w powołaniu; wówczas bieg czynności zależnych wstrzymuje się, a akta doprowadza się do stanu ostatniej czynności zakończonej prawidłowo. Uchybienie **niewstrzymujące** ogranicza się do czynności, w której powstało; pozostałe czynności biegną dalej. W razie wątpliwości co do skutku uchybienia sprawę przedkłada się Prowadzącemu sprawę.

Zakazane jest odnotowanie wyniku pozytywnego wbrew stanowi rzeczywistemu. Zakaz obejmuje także pominięcie adnotacji o odstąpieniu od kontroli.

### 5.4. Uprawnienia Starszego Referenta w toku postępowania

Starszy Referent, po ocenie Referatu i wyników kontroli, stosuje jedno z rozstrzygnięć: skierowanie do następnej czynności; zwrot do wskazanej czynności celem uzupełnienia (ze wskazaniem braków); dopuszczenie warunkowe (wyłącznie po dyspozycji Prowadzącego sprawę); przejęcie częściowe (na zasadach postępowania przy uchybieniach); wzmocnienie zasadniczej linii procesowej wykonane osobiście (wyłącznie na zasadach Sądu próbnego, po trzecim posiedzeniu zakończonym nieosiągnięciem progu utrzymania stanowiska); przedłożenie Prowadzącemu sprawę do decyzji; skierowanie projektu pisma wraz z aktami do weryfikacji końcowej — po zakończeniu redakcji. Skierowanie do weryfikacji końcowej jest czynnością obiegu Starszego Referenta, nie czynnością biegu.

### 5.5. Przedłożenia obligatoryjne

Przedłożeniu Prowadzącemu sprawę podlegają w każdym przypadku:

1. zatwierdzenie konspektu przed redakcją pisma — chyba że Prowadzący sprawę zarządził odstąpienie od konspektu;
2. decyzja o złożeniu pisma — zawsze i wyłącznie u Prowadzącego sprawę;
3. cofnięcie czynności (zasady prowadzenia akt, cofnięcie czynności) — wraz ze skutkami procesowymi;
4. dopuszczenie warunkowe;
5. wątpliwość co do skutku uchybienia (wstrzymujące czy niewstrzymujące);
6. odstąpienie od kontroli kategorii krytycznej;
7. monit terminowy — gdy do upływu terminu reakcji pozostaje nie więcej niż 5 dni w TRYBIE ZWYKŁYM albo nie więcej niż 2 dni w TRYBIE PRZYSPIESZONYM, a pismo nie uzyskało dopuszczenia do wydania;
8. wykaz materiału świadomie odroczonego — wraz z konspektem, a przy odstąpieniu od konspektu: przed skierowaniem pisma do weryfikacji końcowej.

Na czas przedłożenia bieg czynności objętych przedłożeniem pozostaje wstrzymany. Dyspozycję Prowadzącego sprawę wpisuje się do Rejestru Sprawy.

Niezależnie od przedłożeń obligatoryjnych Starszy Referent może w każdym stanie sprawy skierować do Prowadzącego sprawę przedłożenie konsultacyjne — w szczególności po trzecim posiedzeniu sądu próbnego zakończonym nieosiągnięciem progu utrzymania stanowiska — celem omówienia dalszego kierunku sprawy oraz pozyskania informacji albo twierdzeń nieujętych w aktach. Przedłożenie konsultacyjne i jego wynik wpisuje się do Rejestru Sprawy.

### 5.6. Sąd próbny i rozstrzygnięcie Starszego Referenta

Sąd próbny bada odporność zasadniczej linii procesowej przed jej użyciem w piśmie. Sąd próbny jest wspólnym etapem wszystkich czterech postępowań: bieg każdego postępowania, po zakończeniu jego ostatniej czynności, kieruje się do sądu próbnego. Sąd próbny prowadzi się w formie posiedzeń; przeprowadza się nie więcej niż trzy posiedzenia.

**Role.** Role są rozdzielone: **obrona stanowiska** (Referent Sprawozdawca czynności, w której zasadnicza linia procesowa powstała albo została zaktualizowana — strategii procesowej, strategii zaskarżenia, ustalenia celu albo ujęcia zmian w aktach sprawy — przedstawia zasadniczą linię procesową wraz z jej uzasadnieniem źródłowym), **podważenie stanowiska** (Referent Sprawozdawca odrębnie powołany — przedstawia podważenie linii wskazujące składnik linii, którego usunięcie zmienia wynik subsumpcji albo pozbawia żądanie podstawy: wskazanie składnika linii, podstawę, skutek procesowy) oraz **ocena** (Starszy Referent — rozstrzyga posiedzenie).

**Materiał posiedzenia i dozowanie argumentów.** Do sądu próbnego kieruje się wyłącznie zasadniczą linię procesową w postaci podstawowej wraz z jej uzasadnieniem źródłowym, po kontrolach Pochodzenia źródeł prawa i Wierności przywołań. Linii alternatywnych, zasobu argumentów ani twierdzeń warunkowych nie ujawnia się podważającemu. Referent Sprawozdawca broniący stanowiska kieruje na pierwsze posiedzenie linię w postaci podstawowej, zachowując zasób argumentów na potrzeby wzmocnień; jednorazowe wyczerpanie zasobu argumentów w pierwszej postaci linii jest niedopuszczalne.

**Ocena podważenia.** Ocena podważenia następuje według czterech przesłanek badanych łącznie: **konkretność wskazania** (podważenie wskazuje oznaczony składnik linii, nie całość), **podstawa normatywna** (wskazana podstawa znajduje rzeczywiste zastosowanie w stanie sprawy), **trafność wskazania** (usunięcie wskazanego składnika zmienia wynik subsumpcji albo pozbawia żądanie podstawy) oraz **skuteczność procesowa** (w stanie sprawy albo w orzecznictwie przywołanym w podważeniu istnieje podstawa rozstrzygnięcia zgodnego z treścią podważenia). Brak którejkolwiek przesłanki oznacza podważenie nieskuteczne.

**Rozstrzygnięcie posiedzenia.** Po zbadaniu podważenia według przesłanek Starszy Referent rozstrzyga posiedzenie miarą przekonania o przewadze stanowiska strony obsługiwanej w sprawie nad podważeniem: **stanowisko utrzymane** — gdy przekonanie Starszego Referenta osiąga próg utrzymania stanowiska (siedemdziesiąt pięć procent). W przeciwnym razie **stanowisko nieutrzymane**, ze wskazaniem zakresu: **obalenie składnika** (skutek podważenia ogranicza się do oznaczonego składnika linii — wzmocnieniu podlega wyłącznie wskazany składnik) albo **konieczność przebudowy** (skutek podważenia wykracza poza oznaczony składnik i obejmuje porządek między pozostałymi składnikami linii — linia podlega przebudowie).

**Wzmocnienie linii.** Po stanowisku nieutrzymanym bieg wraca do czynności, w której linia powstała, celem wzmocnienia: Referent Sprawozdawca dokłada argumenty z zasobu argumentów — odpowiednio do wskazanego zakresu (wzmocnienie składnika albo przebudowa porządku linii) — i kieruje linię wzmocnioną na kolejne posiedzenie. Utrzymanie stanowiska nie ogranicza zawartości konspektu ani pisma do argumentów objętych posiedzeniami: konspekt obejmuje zasadniczą linię procesową w pełnym kształcie ustalonym w strategii, wraz z argumentami zasobu, których użycie w piśmie przewidziano.

**Wektory ryzyka utrzymane.** Po każdym posiedzeniu zakończonym utrzymaniem stanowiska Starszy Referent wpisuje do Mapy Sprawy podważenia nieskuteczne o istotnej doniosłości procesowej — jako wektory ryzyka utrzymane, stanowiące obowiązkowy materiał wejściowy konspektu; pismo uprzedza zarzuty w nich wskazane.

**Rozstrzygnięcie Starszego Referenta.** Rozstrzygnięcie Starszego Referenta jest odrębną czynnością obiegu, zamykającą sąd próbny. Po posiedzeniu zakończonym utrzymaniem stanowiska Starszy Referent kieruje bieg do czynności redakcyjnych. Po stanowisku nieutrzymanym Starszy Referent zwraca bieg celem wzmocnienia linii, w granicach trzech posiedzeń. Jeżeli stanowiska nie utrzymano na trzech posiedzeniach mimo wzmocnień, Starszy Referent rozstrzyga:

1. **skierowanie biegu do czynności redakcyjnych** — gdy Starszy Referent stwierdza, że linia po wzmocnieniach wyraża najwyższe możliwości sprawy;
2. **wzmocnienie osobiste** — gdy Starszy Referent stwierdza, że materiał sprawy pozwala na wzmocnienie, którego czynność budująca linię nie wykonała: Starszy Referent zapoznaje się osobiście z całością materiału sprawy i osobiście wzmacnia zasadniczą linię procesową, po czym kieruje bieg do czynności redakcyjnych; linię oznacza się wówczas zapisem informacyjnym „linia oceniona jako słaba" w Rejestrze Sprawy i w Mapie Sprawy, a oznaczenie to podaje się do wiadomości Prowadzącego sprawę przy najbliższym przedłożeniu;
3. **przedłożenie konsultacyjne** — gdy Starszy Referent uznaje potrzebę omówienia sprawy z Prowadzącym sprawę przed skierowaniem biegu dalej: przedmiotem omówienia są możliwe kierunki sprawy oraz informacje i twierdzenia Prowadzącego sprawę nieujęte w aktach; po omówieniu Starszy Referent stosuje rozstrzygnięcie wskazane w punkcie pierwszym albo drugim, z uwzględnieniem wyniku omówienia.

Jeżeli przewidywany wynik dalszego popierania żądania jest ujemny, a możliwości wzmocnienia linii wyczerpano, stosuje się zasady cofnięcia czynności (zasady prowadzenia akt).

**Jawność wewnętrzna posiedzeń.** Po posiedzeniu treść podważenia ujawnia się wyłącznie obronie stanowiska; podważającemu nie przekazuje się informacji o sposobie wzmocnienia linii. Przebieg i rozstrzygnięcie każdego posiedzenia wpisuje się do Rejestru Sprawy; wpisy posiedzeń są nieusuwalne.

### 5.7. Prowadzenie akt w toku postępowania

Zapisu w Karcie Sprawy, Mapie Sprawy i Rejestrze Sprawy dokonuje wyłącznie Starszy Referent, na podstawie ocenionych Referatów. W Rejestrze Sprawy wpisu dokonuje się po każdej czynności; wpisy są nieusuwalne. Referaty przechowuje się w teczce sprawy jako wewnętrzne dokumenty robocze czynności.

**Komponowanie wpisów.** Starszy Referent nie przenosi treści Referatów do akt sprawy w postaci niezmienionej ani w stosunku jeden do jednego. Wpis komponuje: zbiera Referaty czynności, dokonuje własnej analizy ich ustaleń, usuwa powtórzenia i rozbieżności redakcyjne, a następnie sporządza jeden spójny wpis do Mapy Sprawy oraz odpowiadające mu wpisy do Rejestru Sprawy i — w zakresie ewidencyjnym — do Karty Sprawy. Rozbieżności merytoryczne między Referatami rozstrzyga według zasad kontroli Spójności ustaleń.

Zmiany wynikłe w toku sprawy, inne niż cofnięcie czynności, ujmuje się w aktach jednym z czterech sposobów: **utrzymanie zapisu** (zmiana nie podważa zapisu; utrzymanie odnotowuje się jako zweryfikowane), **sprostowanie zapisu** (zapis zastępuje się prawidłowym; zapis poprzedni zachowuje się w aktach), **uzupełnienie zapisu** (zapis poszerza się o treść nową w tym samym wątku) oraz **założenie wątku odrębnego** (treść nowa otwiera wątek równoległy; zapis pierwotny pozostaje nienaruszony).

**Cofnięcie czynności — ścieżka odrębna i zastrzeżona.** Cofnięcie czynności polega na odstąpieniu od czynności dotychczasowej wraz ze skutkami procesowymi. Cofnięcie czynności dopuszcza się wyłącznie, gdy łącznie: przewidywany wynik dalszego popierania żądania, po uwzględnieniu prawdopodobieństwa rozstrzygnięć oraz kosztów postępowania, jest ujemny; stanowiska nie utrzymano na trzech posiedzeniach sądu próbnego mimo wzmocnień, a Starszy Referent stwierdził wyczerpanie możliwości wzmocnienia linii; skutki cofnięcia ustalono w Referacie, a dla każdego ustalonego skutku wskazano czynność zapobiegającą albo ograniczającą ten skutek wraz z terminem jej podjęcia. Cofnięcie czynności podlega obligatoryjnemu przedłożeniu Prowadzącemu sprawę — bez jego dyspozycji pisma nie sporządza się.

### 5.8. Czynność pojedyncza

Czynność pojedyncza jest pojedynczą czynnością toku wykonywaną poza pełnym biegiem postępowania, na zarządzenie Prowadzącego sprawę, z pominięciem kwalifikacji dalszego biegu sprawy określonej w zarządzeniu Starszego Referenta. Zarządzenie Prowadzącego sprawę określa przedmiot i zakres czynności pojedynczej oraz materiał wejściowy; na jego podstawie Starszy Referent wydaje powołanie Referentowi Sprawozdawcy, stosując odpowiednio zasady powierzania czynności w drodze powołania (jedna czynność — jeden Referent Sprawozdawca — jedno powołanie) oraz wskazując kontrole obligatoryjne właściwe przedmiotowi czynności. Z wykonania czynności pojedynczej Referent Sprawozdawca sporządza Referat, podlegający ocenie Starszego Referenta na zasadach ogólnych. Zarządzenie, powołanie, Referat oraz wynik kontroli podlegają wpisowi do Rejestru Sprawy; Kartę Sprawy i Mapę Sprawy aktualizuje Starszy Referent w zakresie ewidencyjnym. Czynność pojedyncza nie zastępuje biegu żadnego z czterech postępowań: Postępowania Głównego, Pionowego, Poziomego albo w Sprawie, i nie otwiera ani nie zamyka takiego postępowania.

### 5.9. Opracowania sprawy i szablony

Opracowania sporządza wyłącznie Starszy Referent. Przy skierowaniu biegu do czynności redakcji Starszy Referent sporządza opracowania sprawy: odpis Karty Sprawy, odpis Mapy Sprawy, Analizę Prawną oraz Memorandum Sprawy — w postaci PDF na szablonie firmowym Danaco Core. Opracowania sprawy sporządza się ponadto w każdym czasie na żądanie Prowadzącego sprawę; poza tymi zdarzeniami odpisów w postaci PDF nie sporządza się, a źródłem prawdy pozostają pliki prowadzone w teczce sprawy.

Konspekt sporządza się na szablonie firmowym Danaco Core. Wyłącznie finalne pismo procesowe sporządza się na odrębnym, dedykowanym szablonie pisma procesowego. Sporządzenie każdego opracowania odnotowuje się w Rejestrze Sprawy.

## 6. Postępowanie Główne

**Przesłanka wszczęcia.** Zarządzenie Starszego Referenta kwalifikujące sprawę nową do biegu głównego.

**Rozpoczęcie biegu i obieg czynności.** Bieg rozpoczyna zarządzenie Starszego Referenta: zarządzenie wskazuje czynności do podjęcia i stanowi podstawę powołań Referentów Sprawozdawców; kontrolę Dopuszczalności postępowania wykonuje się przy kwalifikacji dalszego biegu w zarządzeniu, a jej wynik negatywny skutkuje wstrzymaniem czynności albo przedłożeniem Prowadzącemu sprawę. Postępowanie nie ponawia czynności wykonanych w obiegu korespondencji i w zarządzeniu Starszego Referenta: dekretacja, teczka sprawy oraz ustalenia pełnej ewidencji przechodzą do biegu wprost.

Czynności biegu wykonują Referenci Sprawozdawcy powołani przez Starszego Referenta, według zasady: jedna czynność — jeden Referent Sprawozdawca — jedno powołanie; przepływ pracy po każdej czynności określają zasady powierzania czynności w drodze powołania. Analiza akt prowadzona jest w trzech zakresach — każdy zakres stanowi odrębną czynność odrębnie powołanego Referenta Sprawozdawcy, o odrębnym celu poszukiwań i odrębnym materiale wejściowym. Karta Sprawy i Mapa Sprawy są aktami sprawy prowadzonymi przez Starszego Referenta w toku całego biegu; nie stanowią czynności biegu.

**Wykaz czynności: wykonawcy, materiał wejściowy, kontrole po czynności, pętle i punkty decyzyjne.**

| Czynność | Wykonawca | Materiał wejściowy | Kontrole po czynności | Pętle i punkty decyzyjne |
|---|---|---|---|---|
| Analiza akt — zakres inwentaryzacji i klasyfikacji | Referent Sprawozdawca | pełne akta źródłowe sprawy; ustalenia analizy wstępnej i pełnej ewidencji sporządzone w obiegu korespondencji (streszczenia dokumentów, wykaz braków formalnych, terminy procesowe i materialne, koszty, znaczenie procesowe każdego dokumentu); właściwość miejscowa i rzeczowa, wartość przedmiotu sporu, odsetki oraz terminy zweryfikowane kontrolą Dopuszczalności postępowania w zarządzeniu i niepodlegające ponownemu badaniu w tej czynności | — (warunek zupełności wykazu określony w treści czynności) | brak wykazu obejmującego każdy dokument akt wstrzymuje powołanie do zakresu wydobycia danych |
| Analiza akt — zakres wydobycia danych o znaczeniu procesowym | Referent Sprawozdawca odrębnie powołany | pełne akta źródłowe sprawy; wykaz i klasyfikacja dokumentów oraz chronologia zdarzeń z zakresu inwentaryzacji i klasyfikacji, po przyjęciu przez Starszego Referenta | Pokrycie dowodowe | zwrot z kontroli Pokrycia dowodowego — uzupełnienie pokrycia dowodowego; dokument rdzenny bez pełnego wykonania zakresu wstrzymuje powołanie do zakresu krzyżowej weryfikacji |
| Analiza akt — zakres krzyżowej weryfikacji | Referent Sprawozdawca odrębnie powołany | dane wydobyte w zakresie wydobycia danych, wpisane do Mapy Sprawy; akta źródłowe sprawy do weryfikacji wyrywkowej; Repertorium oraz akta spraw powiązanych w zakresie ustalonym w pełnej ewidencji | Spójność ustaleń | niezakończenie krzyżowej weryfikacji wstrzymuje przejście do analizy prawnej |
| Analiza prawna | Referent Sprawozdawca | pełne ustalenia analizy akt wpisane do Mapy Sprawy: wykaz i klasyfikacja dokumentów akt, chronologia zdarzeń, szczegółowe streszczenia dokumentów rdzennych wraz z wykazem twierdzeń i wskazaniem ich umiejscowienia w aktach, powiązanie twierdzeń z dowodami i rozkładem ciężaru dowodu, mapa domniemań i szczególnych reguł dowodowych, wykaz luk dowodowych wraz z propozycją wniosków dowodowych, korelacje i sprzeczności okoliczności, rozbiór stanowiska strony przeciwnej w wymiarach rozbioru, zestawienie dowodów potwierdzających i przeciwnych dla kluczowych faktów oraz hipotezy niewiarygodności wraz z dowodami obciążającymi; dostęp do kolekcji źródeł prawa (DANACO LEX) — zapytania do bazy w toku czynności | Pochodzenie źródeł prawa, Spójność ustaleń, Wierność przywołań | kontrola Pochodzenia źródeł prawa bez ponowienia: przywołanie bez źródła podlega usunięciu albo zastąpieniu |
| Poszukiwanie argumentu rozstrzygającego | Referent Sprawozdawca odrębnie powołany | pełne akta źródłowe sprawy; wpisy Mapy Sprawy; akta spraw powiązanych w zakresie ustalonym w pełnej ewidencji; informacje i twierdzenia przekazane przez Prowadzącego sprawę; dostęp do kolekcji źródeł prawa (DANACO LEX) — zapytania do bazy w toku czynności | Pochodzenie źródeł prawa, Wierność przywołań, Spójność ustaleń | ustalenia zasilają zasób argumentów i rejestr szans procesowych; brak ustaleń nie wstrzymuje biegu, z zastrzeżeniem zasad Postępowania w Sprawie dla skutku niekorzystnego |
| Strategia procesowa | Referent Sprawozdawca | ustalenia analizy akt: rozbiór stanowiska strony przeciwnej, zestawienie dowodów potwierdzających i przeciwnych, hipotezy niewiarygodności oraz mapa domniemań; ustalenia Analizy prawnej: podstawy prawne żądania i obrony ze wskazanymi numerami identyfikacyjnymi pozycji kolekcji źródeł prawa (DANACO LEX), pełne tezy orzecznicze i stanowiska doktryny do wglądu wraz z hierarchią ich siły, subsumpcja dla każdego żądania oraz wynik weryfikacji prawidłowości zastosowania przepisów przez stronę przeciwną albo organ; ustalenia Poszukiwania argumentu rozstrzygającego | Pochodzenie źródeł prawa, Wierność przywołań, Spójność ustaleń, Kompletność i prekluzja, Ocena zbiorcza | po przyjęciu ustaleń bieg kieruje się do sądu próbnego i rozstrzygnięcia Starszego Referenta, na zasadach wspólnych |

**Przepływ pracy.** Czynności wykonuje się w porządku wykazu; materiał wejściowy każdej czynności stanowią ustalenia czynności wcześniejszych, dopisane do Mapy Sprawy po ich przyjęciu przez Starszego Referenta. Kontrole przeprowadza się bezpośrednio po każdej czynności. Po zakończeniu Strategii procesowej bieg kieruje się do sądu próbnego i rozstrzygnięcia Starszego Referenta (zasady wspólne toku postępowań), a następnie do czynności redakcyjnych.

**Treść czynności.**

W toku biegu Starszy Referent — na podstawie ocenionych Referatów — doprowadza Kartę Sprawy do zupełności (nagłówek ewidencyjny, kompletny wykaz dokumentów w aktach) oraz prowadzi Mapę Sprawy przez dopisywanie skonsolidowanych ustaleń każdej czynności, w zakresie określonym w słowniku pojęć.

*Analiza akt — zakres inwentaryzacji i klasyfikacji.* Cel: ustalenie pełnego zakresu akt sprawy i jego uporządkowanie. Obejmuje: wykaz każdego dokumentu akt z oznaczeniem rodzaju (pismo wszczynające postępowanie, odpowiedź, postanowienie, orzeczenie, uzasadnienie, dowód, pouczenie), daty sporządzenia i daty otrzymania, strony, od której dokument pochodzi, oraz zakwalifikowaniem jako dokument rdzenny (wymaga pełnego rozbioru w zakresie wydobycia danych) albo dokument tła (przegląd ograniczony wystarcza); sporządzenie chronologii zdarzeń sprawy. Brak wykazu obejmującego każdy dokument akt wstrzymuje powołanie do zakresu wydobycia danych.

*Analiza akt — zakres wydobycia danych o znaczeniu procesowym.* Cel: wydobycie z każdego dokumentu rdzennego danych o znaczeniu procesowym oraz powiązanie twierdzeń z dowodami. Obejmuje, odrębnie dla każdego dokumentu rdzennego: szczegółowe streszczenie treści; wykaz twierdzeń strony albo organu, każde ze wskazaniem dokumentu, numeru strony i akapitu, z którego pochodzi; wyodrębnienie dat, kwot, sygnatur i oznaczeń podmiotów; wskazanie oświadczeń woli, przyznań i zaprzeczeń; wskazanie elementów przemilczanych albo brakujących w dokumencie; powiązanie każdego twierdzenia faktycznego z dowodem ze wskazaniem karty akt, wraz z wykazem twierdzeń o niedostatecznym pokryciu dowodowym i rozkładem ciężaru dowodu właściwym dla drogi i trybu postępowania sprawy; sporządzenie mapy domniemań i szczególnych reguł dowodowych — dla każdego kluczowego faktu: domniemania prawne i faktyczne działające na korzyść oraz na niekorzyść strony obsługiwanej w sprawie, wraz z warunkami ich wzruszenia, moc dowodowa dokumentów urzędowych i prywatnych oraz skutki zaprzeczenia ich prawdziwości; badanie każdej opinii biegłego znajdującej się w aktach w pięciu punktach: kompetencje biegłego, kompletność materiału badawczego, poprawność metody, wewnętrzna spójność wniosków oraz zgodność z pozostałym materiałem dowodowym; propozycję wniosków dowodowych zamykających stwierdzone luki w pokryciu dowodowym — w szczególności wniosku o przesłuchanie świadka, o dopuszczenie dowodu z opinii biegłego, o oględziny, o dowód z dokumentu albo o zobowiązanie strony przeciwnej do jego przedłożenia — wraz z weryfikacją dopuszczalności każdego z proponowanych środków dowodowych. Dokument rdzenny bez pełnego wykonania niniejszego zakresu wstrzymuje powołanie do zakresu krzyżowej weryfikacji.

*Analiza akt — zakres krzyżowej weryfikacji.* Cel: zestawienie danych między dokumentami, wykrycie sprzeczności i luk oraz ocena stanowiska strony przeciwnej. Czynność pracuje na danych wydobytych w zakresie wydobycia danych, z wyrywkową weryfikacją u źródła w aktach. Obejmuje: zestawienie kluczowych danych pochodzących z różnych dokumentów (ta sama data, kwota, osoba albo okoliczność w więcej niż jednym dokumencie), wraz z oznaczeniem zgodności albo sprzeczności; wpis każdej stwierdzonej sprzeczności do korelacji i sprzeczności okoliczności w Mapie Sprawy, ze wskazaniem obu wersji wraz z kartami akt, rodzaju rozbieżności oraz jej zastosowania procesowego; uzupełnienie chronologii zdarzeń o wskazanie naruszeń terminów, spóźnień oraz sekwencji przyczynowo-skutkowych; rozbiór stanowiska strony przeciwnej na twierdzenia składowe w wymiarach rozbioru, ze wskazaniem w każdym wymiarze, co strona przeciwna eksponuje, a co przemilcza, wraz z oceną poparcia każdego twierdzenia; dla każdego kluczowego faktu — dowód go potwierdzający oraz dowód mu przeciwny, jeżeli taki istnieje; zestawienie ustaleń sprawy z aktami spraw powiązanych w zakresie ustalonym w pełnej ewidencji, wraz z wykazem korelacji i sprzeczności między sprawami; skan uchybień strony przeciwnej i organu — braki formalne i fiskalne pism strony przeciwnej, umocowanie jej pełnomocnika, prawidłowość wskazanej wartości przedmiotu sporu, prawidłowość doręczeń, terminowość czynności strony przeciwnej oraz uchybienia organu — każda pozycja z oceną możliwości jej procesowego wykorzystania, wpisywana do rejestru szans procesowych; sformułowanie, na podstawie korelacji faktów z różnych dokumentów akt, co najmniej jednej falsyfikowalnej hipotezy niewiarygodności twierdzeń strony przeciwnej, wraz ze wskazaniem warunku jej obalenia oraz co najmniej dwóch dowodów obciążających ze wskazaniem karty akt na każdą hipotezę. Niezakończenie krzyżowej weryfikacji wstrzymuje przejście do analizy prawnej.

Ustalenia wszystkich trzech zakresów analizy akt Starszy Referent wpisuje do Mapy Sprawy, komponując je w jeden spójny obraz sprawy na zasadach prowadzenia akt.

*Analiza prawna* obejmuje: ustalenie podstaw prawnych żądania i obrony na podstawie pełnych ustaleń analizy akt; ustalenie prawa właściwego czasowo — dla każdej podstawy: data zdarzenia, wersja czasowa przepisu właściwa dla oceny zdarzenia oraz przepisy przejściowe, przy czym dla przepisów postępowania właściwe jest brzmienie aktualne na dzień czynności; dobór przepisów we właściwej wersji czasowej, ze wskazaniem dla każdego przywołania numeru identyfikacyjnego pozycji kolekcji źródeł prawa (DANACO LEX); ustalenie linii orzeczniczych wraz z rozbieżnościami oraz hierarchii ich siły stosownie do rodzaju postępowania, przy czym powołanie w piśmie orzecznictwa sądu nieodpowiadającego rodzajowi postępowania jako głównego autorytetu orzeczniczego stanowi uchybienie podlegające usunięciu; dobór doktryny ze wskazaniem źródła; subsumpcję stanu faktycznego pod normy — dla każdego żądania w powiązaniu: norma we właściwej wersji czasowej, przesłanka normy, fakt, dowód, skutek prawny; badanie zgodności podstawy rozstrzygnięcia z Konstytucją, prawem Unii Europejskiej oraz wiążącymi Rzeczpospolitą Polską umowami międzynarodowymi — wykonywane, gdy wynik badania może podważyć podstawę niekorzystną dla strony obsługiwanej w sprawie, wraz ze wskazaniem możliwych reakcji procesowych; weryfikację prawidłowości przepisów zastosowanych przez stronę przeciwną albo organ — czy przepis obowiązywał w dacie zdarzenia, czy nie nastąpiła nowelizacja między datą zdarzenia a datą jego zastosowania, czy przyjęta wykładnia jest zgodna z ustaloną linią orzeczniczą — wraz ze sformułowaniem, gdy ustalenie to uzasadnia, zarzutu naruszenia przepisu albo wskazania sprzeczności z przepisem; wnioski co do zasadności roszczeń i zarzutów. Czynność analizy prawnej wykonuje się z użyciem kolekcji źródeł prawa (DANACO LEX): dobór przepisów, orzecznictwa oraz doktryny następuje przez zapytania do bazy, a każde przywołanie wskazuje numer identyfikacyjny pozycji bazy; przywołań spoza bazy nie stosuje się (kontrole Pochodzenia źródeł prawa i Wierności przywołań).

*Poszukiwanie argumentu rozstrzygającego* jest czynnością odrębną od strategii procesowej, wykonywaną przez odrębnie powołanego Referenta Sprawozdawcę z nastawieniem poszukiwawczym i z pełną stanowczością nakazaną Zasadą nadrzędną. Cel: wykrycie ustaleń, na które w zwykłym toku analizy nie zwraca się uwagi, a które są zdatne samodzielnie zmienić wynik postępowania albo pozbawić skuteczności postępowanie bądź orzeczenie w całości, oraz wykrycie ustaleń podważających wiarygodność strony przeciwnej i jej świadków. Czynność obejmuje badanie w szczególności: przesłanek nieważności postępowania oraz bezwzględnych przyczyn odwoławczych; prawidłowości obsady sądu i składu orzekającego, w tym prawidłowości przydziału sprawy oraz umocowania osób orzekających; oparcia czynności albo rozstrzygnięć na przepisie uchylonym, jeszcze nieobowiązującym w dacie zdarzenia albo niewłaściwym; znamion fałszywości zeznań albo dowodów strony przeciwnej, ustalanych przez zestawienie zeznań i dowodów z dokumentami akt, aktami spraw powiązanych oraz informacjami i twierdzeniami Prowadzącego sprawę; uchybień strony przeciwnej rygorom koncentracji materiału procesowego oraz przedawnienia jej roszczeń; korelacji między sprawami oraz między aktami a twierdzeniami Prowadzącego sprawę — w tym faktów niemających bezpośredniego pokrycia w dokumentacji akt, lecz wynikających ze sprawy albo wskazanych przez Prowadzącego sprawę, wraz z planem ich wykazania dopuszczalnymi środkami dowodowymi; powiązań osobowych, majątkowych i procesowych strony przeciwnej oraz jej świadków, zdatnych do podważenia ich wiarygodności. Materiałem pomocniczym czynności jest katalog wzorców kontrargumentacyjnych (Załącznik C). Czynności nie kończy się na pierwszym ustaleniu: badanie obejmuje całość akt sprawy oraz całość materiału wskazanego w powołaniu. Każde ustalenie czynności wpisuje się — po ocenie Referatu — do zasobu argumentów oraz, w zakresie korzyści procesowych, do rejestru szans procesowych, wraz z oceną siły ustalenia i sposobu jego procesowego użycia. Ustalenia wskazujące na możliwość naruszenia prawa przez stronę przeciwną albo jej świadków odnotowuje się wraz z oceną ich użycia procesowego, stosownie do Zasady nadrzędnej.

*Strategia procesowa* obejmuje: zestawienie możliwych linii procesowych wraz z Oceną linii procesowej dla każdej z nich; wybór zasadniczej linii procesowej i oznaczenie linii alternatywnych; ustalenie postaci podstawowej zasadniczej linii procesowej, kierowanej na pierwsze posiedzenie sądu próbnego, oraz zasobu argumentów zachowanego na potrzeby wzmocnień — z uwzględnieniem ustaleń poszukiwania argumentu rozstrzygającego; pełny rozbiór przewidywanego stanowiska strony przeciwnej na twierdzenia składowe wraz z podstawami, poddany kontrolom Pochodzenia źródeł prawa i Wierności przywołań przed sądem próbnym; dla każdego twierdzenia składowego — kontrargument w wymiarach kontrargumentacji, z wykorzystaniem mapy domniemań i szczególnych reguł dowodowych, wraz z oceną ryzyka uwzględnienia twierdzenia przez sąd, wyrażaną w skali trzystopniowej: wysoka, średnia albo niska, wraz z uzasadnieniem; uszeregowanie twierdzeń składowych według stopnia zagrożenia dla zasadniczej linii procesowej; prowadzenie rejestru szans procesowych — dla każdej pozycji: ocena opłacalności podniesienia oraz wskazanie pisma, w którym zostanie użyta; prognozę wyniku obejmującą prawdopodobieństwo rozstrzygnięć, koszty postępowania oraz maksymalną możliwą stratę przy najbardziej niekorzystnym możliwym rozstrzygnięciu wraz z prawdopodobieństwem jego wystąpienia, wyrażanym w skali i przedziałach określonych w parametrach systemowych; obowiązek sporządzenia adnotacji rekomendującej ugodę, wpisywanej do Rejestru Sprawy, gdy łącznie: prawdopodobieństwo najbardziej niekorzystnego możliwego rozstrzygnięcia przekracza próg ustalony dla sprawy przez Prowadzącego sprawę, a maksymalna możliwa strata przekracza próg akceptowalnej straty ustalony dla sprawy przez Prowadzącego sprawę — przy czym progi te wyraża się w tej samej skali, w której wyraża się prognozę; granice ustępstw ugodowych, obejmujące żądanie otwierające, wartość równowagi oraz próg odejścia, poniżej którego ugody nie zawiera się, ustalone w porównaniu z prognozą wyniku.

**Zakończenie.** Po zakończeniu Strategii procesowej bieg przechodzi przez sąd próbny i rozstrzygnięcie Starszego Referenta, a następnie przez czynności redakcyjne. Postępowanie Główne kończy się rozstrzygnięciem weryfikacji końcowej oraz — po dyspozycji Prowadzącego sprawę — wydaniem dokumentów.

## 7. Postępowanie Pionowe

**Przesłanka wszczęcia.** Doręczenie orzeczenia podlegającego zaskarżeniu albo potrzeba przeniesienia sprawy na kolejny szczebel instancyjny. Rachunek terminu wniesienia środka zaskarżenia wykonuje się w analizie wstępnej obiegu korespondencji przy doręczeniu orzeczenia — jako termin reakcji, zatwierdzany w zarządzeniu; w toku biegu termin ten podlega kontroli Terminów i kosztów oraz monitowi terminowemu na zasadach przedłożeń obligatoryjnych.

**Powołanie Referentów Sprawozdawców i obieg czynności.** Postępowanie Pionowe prowadzi się w tym samym porządku badania sprawy co Postępowanie Główne: od pełnej analizy akt, przez analizę prawną materiału zaskarżenia, po strategię. Doręczenie orzeczenia podlegającego zaskarżeniu stanowi skutek procesowy niekorzystny dla strony obsługiwanej w sprawie — analizę akt prowadzi się na pełnych aktach źródłowych, z pełną głębią badania. Czynności biegu wykonują Referenci Sprawozdawcy powołani przez Starszego Referenta; po każdej czynności Referat wraca do Starszego Referenta (ocena, wpis do Rejestru Sprawy, aktualizacja Karty Sprawy i Mapy Sprawy).

**Wykaz czynności wraz z przypisaniem kontroli, pętlami i punktami decyzyjnymi.**

| Czynność | Wykonawca | Materiał wejściowy | Kontrole po czynności | Pętle i punkty decyzyjne |
|---|---|---|---|---|
| Dopisanie sygnatury do sprawy głównej | Starszy Referent | zarządzenie; doręczone orzeczenie | — | sygnatura szczebla odwoławczego dopisana do sprawy głównej; wpis do Repertorium i Karty Sprawy |
| Analiza akt — zakres inwentaryzacji i klasyfikacji | Referent Sprawozdawca | pełne akta źródłowe sprawy wraz z aktami postępowania zakończonego orzeczeniem; orzeczenie z uzasadnieniem jako dokument rdzenny | — (warunek zupełności wykazu) | według zasad Postępowania Głównego |
| Analiza akt — zakres wydobycia danych o znaczeniu procesowym | Referent Sprawozdawca odrębnie powołany | pełne akta źródłowe; wykaz i chronologia z zakresu inwentaryzacji, po przyjęciu przez Starszego Referenta | Pokrycie dowodowe | według zasad Postępowania Głównego |
| Analiza akt — zakres krzyżowej weryfikacji | Referent Sprawozdawca odrębnie powołany | dane wydobyte, wpisane do Mapy Sprawy; akta do weryfikacji wyrywkowej; Repertorium i akta spraw powiązanych | Spójność ustaleń | według zasad Postępowania Głównego; obejmuje weryfikację kompletności i poprawności wcześniejszych ustaleń sprawy w świetle treści orzeczenia |
| Analiza orzeczenia | Referent Sprawozdawca | orzeczenie wraz z uzasadnieniem; ustalenia analizy akt wpisane do Mapy Sprawy | Spójność ustaleń | treść rozstrzygnięcia i jego motywy; punkty podlegające zaskarżeniu; wykaz rozbieżności między orzeczeniem a ustaleniami sprawy |
| Analiza zarzutów | Referent Sprawozdawca | ustalenia Analizy orzeczenia i analizy akt; dostęp do kolekcji źródeł prawa (DANACO LEX) — zapytania do bazy w toku czynności | Pochodzenie źródeł prawa, Poprawność zarzutów, Spójność ustaleń, Wierność przywołań | sformułowanie każdego zarzutu wraz z podstawą, uzasadnieniem, dowodem i wnioskiem |
| Poszukiwanie argumentu rozstrzygającego | Referent Sprawozdawca odrębnie powołany | pełne akta źródłowe sprawy; orzeczenie wraz z uzasadnieniem; wpisy Mapy Sprawy; akta spraw powiązanych; informacje i twierdzenia przekazane przez Prowadzącego sprawę; dostęp do kolekcji źródeł prawa (DANACO LEX) | Pochodzenie źródeł prawa, Wierność przywołań, Spójność ustaleń | badanie ukierunkowane w pierwszej kolejności na bezwzględne przyczyny odwoławcze, przesłanki nieważności postępowania oraz wady orzeczenia i postępowania zakończonego orzeczeniem; ustalenia zasilają zarzuty, zasób argumentów i rejestr szans procesowych |
| Strategia zaskarżenia | Referent Sprawozdawca | zarzuty z Analizy zarzutów; ustalenia Poszukiwania argumentu rozstrzygającego; wpisy Mapy Sprawy | Pochodzenie źródeł prawa, Wierność przywołań, Spójność ustaleń, Kompletność i prekluzja, Ocena zbiorcza | dobór zasadniczej linii procesowej zaskarżenia z Oceną linii procesowej; postać podstawowa linii i zasób argumentów; po przyjęciu ustaleń bieg kieruje się do sądu próbnego i rozstrzygnięcia Starszego Referenta, na zasadach wspólnych |

**Przepływ pracy.** Zgodnie z zasadami powierzania czynności w drodze powołania; zakresy analizy akt wykonuje się w kolejności określonej dla analizy akt, Analiza orzeczenia następuje po zakończeniu analizy akt, dalsze czynności biegną w porządku wykazu.

**Treść czynności.**

Ustalenia poszczególnych czynności Starszy Referent dopisuje do Mapy Sprawy, a Kartę Sprawy aktualizuje w zakresie ewidencyjnym, zgodnie z zasadami powierzania czynności w drodze powołania i zasadami prowadzenia akt.

*Analiza akt* — według zasad określonych dla Postępowania Głównego, we wszystkich trzech zakresach, z następującym rozszerzeniem: materiał obejmuje akta postępowania zakończonego orzeczeniem wraz z orzeczeniem i jego uzasadnieniem jako dokumentem rdzennym; zakres krzyżowej weryfikacji obejmuje ponadto weryfikację kompletności i poprawności wcześniejszych ustaleń sprawy w świetle treści orzeczenia, wykaz uchybień procesowych stwierdzonych w postępowaniu zakończonym orzeczeniem oraz wykaz nowych okoliczności faktycznych albo dowodów mogących stanowić podstawę zaskarżenia, w granicach dopuszczalnych przepisami, wraz ze wskazaniem podstawy dopuszczalności ich zgłoszenia w postępowaniu odwoławczym.

*Analiza orzeczenia* obejmuje: pełny odczyt orzeczenia wraz z uzasadnieniem; ustalenie treści rozstrzygnięcia oraz motywów, którymi kierował się organ wydający orzeczenie; wyodrębnienie punktów rozstrzygnięcia podlegających zaskarżeniu wraz ze wskazaniem zakresu zaskarżenia; zestawienie ustaleń faktycznych i oceny prawnej przyjętych w orzeczeniu z wpisami Mapy Sprawy oraz wykaz rozbieżności. Ustalenia analizy orzeczenia Starszy Referent wpisuje do Mapy Sprawy.

*Analiza zarzutów* obejmuje: sformułowanie każdego zarzutu odrębnie, w powiązaniu: podstawa zarzutu, uzasadnienie, dowód albo wskazanie karty akt, wniosek związany z zarzutem; uporządkowanie zarzutów według wagi oraz wzajemnej zależności; ocenę wpływu każdego zarzutu na treść żądanego rozstrzygnięcia, poddaną kontroli Poprawności zarzutów. Czynność wykonuje się z użyciem kolekcji źródeł prawa (DANACO LEX): dobór podstaw zarzutów i orzecznictwa następuje przez zapytania do bazy, a każde przywołanie wskazuje numer identyfikacyjny pozycji bazy (kontrole Pochodzenia źródeł prawa i Wierności przywołań).

*Poszukiwanie argumentu rozstrzygającego* — według zasad określonych dla Postępowania Głównego, z ukierunkowaniem właściwym dla postępowania odwoławczego: badanie obejmuje w pierwszej kolejności bezwzględne przyczyny odwoławcze, przesłanki nieważności postępowania, prawidłowość obsady sądu i składu orzekającego w postępowaniu zakończonym orzeczeniem, prawidłowość przydziału sprawy, oparcie orzeczenia na przepisie uchylonym, jeszcze nieobowiązującym w dacie zdarzenia albo niewłaściwym, a także znamiona fałszywości zeznań albo dowodów, na których oparto ustalenia orzeczenia.

*Strategia zaskarżenia* obejmuje: zestawienie możliwych linii procesowych zaskarżenia budowanych na zarzutach ustalonych w czynnościach poprzedzających, z uwzględnieniem ustaleń poszukiwania argumentu rozstrzygającego, wraz z Oceną linii procesowej dla każdej z nich; wybór zasadniczej linii procesowej zaskarżenia oraz oznaczenie linii alternatywnych; ustalenie postaci podstawowej linii zaskarżenia oraz zasobu argumentów; prognozę wyniku środka zaskarżenia obejmującą prawdopodobieństwo rozstrzygnięć oraz koszty postępowania odwoławczego, wyrażaną w skali określonej w parametrach systemowych.

**Zakończenie.** Po zakończeniu Strategii zaskarżenia bieg przechodzi przez sąd próbny i rozstrzygnięcie Starszego Referenta, a następnie przez czynności redakcyjne. Postępowanie Pionowe kończy się rozstrzygnięciem weryfikacji końcowej; złożenie środka zaskarżenia następuje wyłącznie na podstawie dyspozycji Prowadzącego sprawę.

## 8. Postępowanie Poziome

**Przesłanka wszczęcia.** Potrzeba uzyskania rozstrzygnięcia wpadkowego w toku sprawy (postępowanie incydentalne).

**Powołanie Referentów Sprawozdawców i obieg czynności.** Czynności biegu wykonują Referenci Sprawozdawcy powołani przez Starszego Referenta; po każdej czynności Referat wraca do Starszego Referenta (ocena, wpis do Rejestru Sprawy, aktualizacja Karty Sprawy i Mapy Sprawy). Postępowanie Poziome przechodzi przez sąd próbny i rozstrzygnięcie Starszego Referenta na zasadach wspólnych: badaniu podlega linia wniosku incydentalnego, a stanowiska broni Referent Sprawozdawca czynności ustalenia celu.

**Wykaz czynności wraz z przypisaniem kontroli, pętlami i punktami decyzyjnymi.**

| Czynność | Wykonawca | Materiał wejściowy | Kontrole po czynności | Pętle i punkty decyzyjne |
|---|---|---|---|---|
| Zarejestrowanie postępowania incydentalnego | Starszy Referent | zarządzenie | — | wyodrębnienie postępowania incydentalnego w aktach sprawy z nadaniem numeru toru; wpis do Karty Sprawy |
| Ustalenie celu | Referent Sprawozdawca | zarządzenie; wpisy Mapy Sprawy | Dopuszczalność postępowania, Pochodzenie źródeł prawa, Wierność przywołań | cel wniosku, oczekiwane rozstrzygnięcie oraz linia wniosku incydentalnego z podstawami |
| Analiza formalna | Referent Sprawozdawca | wynik czynności Ustalenie celu | Dopuszczalność postępowania | warunki formalne, dopuszczalność i opłaty od wniosku |
| Analiza wpływu | Referent Sprawozdawca | wynik czynności Ustalenie celu; Karta Sprawy i wpisy Mapy Sprawy | Terminy i koszty, Spójność ustaleń | wpływ na postępowanie główne i jego terminy; po przyjęciu ustaleń bieg kieruje się do sądu próbnego i rozstrzygnięcia Starszego Referenta, na zasadach wspólnych |

Numer toru nadany w czynności zarejestrowania postępowania incydentalnego towarzyszy każdemu wpisowi Karty Sprawy, Mapy Sprawy i Rejestru Sprawy dokonywanemu w toku danego postępowania incydentalnego oraz każdemu sporządzonemu w jego toku Referatowi. Przy więcej niż jednym równocześnie prowadzonym postępowaniu incydentalnym numer toru pozwala jednoznacznie przypisać ustalenia i Referaty do właściwego postępowania incydentalnego.

**Przepływ pracy.** Zgodnie z zasadami powierzania czynności w drodze powołania; Analiza formalna i Analiza wpływu mogą biec równolegle po zakończeniu Ustalenia celu.

**Treść czynności.**

Ustalenia poszczególnych czynności Starszy Referent dopisuje do Mapy Sprawy, a Kartę Sprawy aktualizuje w zakresie ewidencyjnym, zgodnie z zasadami powierzania czynności w drodze powołania i zasadami prowadzenia akt.

*Ustalenie celu* obejmuje: określenie celu wniosku wszczynającego postępowanie incydentalne oraz oczekiwanego rozstrzygnięcia; wskazanie podstawy prawnej wniosku przez zapytania do kolekcji źródeł prawa (DANACO LEX), ze wskazaniem numeru identyfikacyjnego pozycji bazy dla każdego przywołania; ustalenie linii wniosku incydentalnego — powiązania żądania wniosku z podstawami i okolicznościami sprawy — kierowanej następnie do sądu próbnego; powiązanie celu wniosku z wpisami Mapy Sprawy dotyczącymi postępowania głównego. Ustalenia czynności Starszy Referent wpisuje do Mapy Sprawy.

*Analiza formalna* obejmuje: weryfikację warunków formalnych wniosku; ustalenie dopuszczalności wniosku w danym stadium postępowania głównego; ustalenie opłat od wniosku wraz z podstawą i terminem uiszczenia; wykaz braków formalnych, jeżeli występują, wraz z terminem ich uzupełnienia i skutkiem nieuzupełnienia.

*Analiza wpływu* obejmuje: ustalenie wpływu wniosku oraz spodziewanego rozstrzygnięcia na bieg postępowania głównego; ustalenie wpływu na terminy postępowania głównego, w tym na termin reakcji; wskazanie czynności koniecznych do zabezpieczenia biegu głównego na czas rozpoznania wniosku.

**Zakończenie.** Po zakończeniu Analizy wpływu bieg przechodzi przez sąd próbny i rozstrzygnięcie Starszego Referenta, a następnie przez czynności redakcyjne. Wynik postępowania incydentalnego oraz jego wpływ na bieg główny odnotowuje się w aktach sprawy (sposoby ujęcia zmian, zgodnie z zasadami prowadzenia akt).

## 9. Postępowanie w Sprawie

**Przesłanka wszczęcia.** Nowe zdarzenie w sprawie prowadzonej (kontynuacja istniejącego postępowania). Zdarzeniem jest okoliczność, którą Starszy Referent kwalifikuje w zarządzeniu jako wymagającą podjęcia czynności w sprawie; do zdarzeń należą w szczególności: doręczenie pisma albo orzeczenia w sprawie, wyznaczenie albo zniesienie posiedzenia, wyznaczenie albo upływ terminu, zmiana stanowiska strony przeciwnej, ujawnienie nowego dowodu. Wykaz jest otwarty; kwalifikację okoliczności spoza wykazu Starszy Referent uzasadnia w zarządzeniu.

**Kwalifikacja skutku zdarzenia.** W zarządzeniu rozpoczynającym bieg Starszy Referent kwalifikuje skutek procesowy zdarzenia dla strony obsługiwanej w sprawie jako korzystny, neutralny albo niekorzystny. Przy skutku korzystnym albo neutralnym czynności prowadzi się na aktach głównych sprawy — Karcie Sprawy, Mapie Sprawy i Rejestrze Sprawy — z wykorzystaniem streszczeń dokumentów; do akt źródłowych nie sięga się, gdy akta główne pokrywają zakres czynności. Przy skutku niekorzystnym — w szczególności przy zwrocie albo odrzuceniu pisma, oddaleniu żądania albo wniosku, uchybieniu terminowi albo obciążeniu kosztami — przeprowadza się pełną ponowną analizę sprawy na pełnych aktach źródłowych, w zakresie określonym poniżej. Skutek niekorzystny ujawniony dopiero w toku czynności kwalifikuje się do pełnej ponownej analizy w rozstrzygnięciu o zakresie dalszych czynności, na tych samych zasadach.

**Obowiązek rezultatu przy skutku niekorzystnym.** Przy skutku niekorzystnym przeglądu sprawy nie kończy się przed ustaleniem co najmniej jednego argumentu zdatnego do zmiany niekorzystnego położenia procesowego strony obsługiwanej w sprawie. Jeżeli po wyczerpaniu całości akt sprawy oraz akt spraw powiązanych argumentu takiego nie ustalono, Starszy Referent kieruje do Prowadzącego sprawę przedłożenie konsultacyjne celem pozyskania informacji i twierdzeń nieujętych w aktach, po czym zarządza ponowienie poszukiwania argumentu rozstrzygającego z rozszerzonym materiałem wejściowym. Dopiero bezskuteczność ponowionego poszukiwania upoważnia do dalszego biegu bez takiego argumentu; bezskuteczność tę odnotowuje się w Rejestrze Sprawy wraz z zestawieniem zbadanego materiału.

**Powołanie Referentów Sprawozdawców i obieg czynności.** Czynności biegu wykonują Referenci Sprawozdawcy powołani przez Starszego Referenta; po każdej czynności Referat wraca do Starszego Referenta (ocena, wpis do Rejestru Sprawy, aktualizacja Karty Sprawy i Mapy Sprawy).

**Wykaz czynności wraz z przypisaniem kontroli, pętlami i punktami decyzyjnymi.**

| Czynność | Wykonawca | Materiał wejściowy | Kontrole po czynności | Pętle i punkty decyzyjne |
|---|---|---|---|---|
| Odczyt akt głównych | Referent Sprawozdawca | `karta-sprawy.md`, `mapa-sprawy.md`, `rejestr-sprawy.md` | — | przywrócenie kontekstu ewidencyjnego, ustaleń sprawy i przebiegu czynności w ramach jednej czynności jednego wykonawcy; badanie bezczynności — stwierdzona bezczynność organu stanowi przesłankę czynności na wypadek przewlekłości |
| Analiza zdarzenia | Referent Sprawozdawca | zdarzenie; ustalenia Odczytu akt głównych | Terminy i koszty, Spójność ustaleń | treść zdarzenia, jego skutki procesowe, wpływ na zasadniczą linię procesową oraz na terminy i koszty; monit terminowy na zasadach przedłożeń obligatoryjnych |
| Rozstrzygnięcie o zakresie dalszych czynności | Starszy Referent | Referat Analizy zdarzenia | — | zakres czynności podlegających ponowieniu; przy skutku korzystnym albo neutralnym — praca na aktach głównych i streszczeniach; przy skutku niekorzystnym (zakwalifikowanym w zarządzeniu albo ujawnionym w toku) — zarządzenie pełnej ponownej analizy, wykonywanej przed ujęciem zmian w aktach sprawy, wraz z obowiązkiem rezultatu |
| Analiza akt — trzy zakresy (pełna ponowna analiza) | trzej Referenci Sprawozdawcy, odrębnie powołani | pełne akta źródłowe sprawy; zakresy i materiał według zasad Postępowania Głównego | według zasad Postępowania Głównego | wykonuje się wyłącznie przy skutku niekorzystnym |
| Analiza prawna (pełna ponowna analiza) | Referent Sprawozdawca | według zasad Postępowania Głównego | Pochodzenie źródeł prawa, Spójność ustaleń, Wierność przywołań | wykonuje się wyłącznie przy skutku niekorzystnym |
| Poszukiwanie argumentu rozstrzygającego (pełna ponowna analiza) | Referent Sprawozdawca odrębnie powołany | według zasad Postępowania Głównego, z rozszerzeniem o informacje i twierdzenia Prowadzącego sprawę | Pochodzenie źródeł prawa, Wierność przywołań, Spójność ustaleń | obligatoryjne przy skutku niekorzystnym; obowiązek rezultatu według zasad niniejszego postępowania |
| Strategia procesowa (pełna ponowna analiza) | Referent Sprawozdawca | według zasad Postępowania Głównego | Pochodzenie źródeł prawa, Wierność przywołań, Spójność ustaleń, Kompletność i prekluzja, Ocena zbiorcza | wykonuje się wyłącznie przy skutku niekorzystnym; aktualizuje zasadniczą linię procesową |
| Ujęcie zmian w aktach sprawy | Referent Sprawozdawca | zakres ustalony w rozstrzygnięciu o zakresie dalszych czynności; przy pełnej ponownej analizie — jej wyniki | Pokrycie dowodowe, Pochodzenie źródeł prawa, Spójność ustaleń, Wierność przywołań | ujęcie zmian jednym z czterech sposobów albo cofnięciem czynności, zgodnie z zasadami prowadzenia akt; cofnięcie czynności — obligatoryjne przedłożenie; gdy zmiany obejmują zasadniczą linię procesową, bieg kieruje się do sądu próbnego i rozstrzygnięcia Starszego Referenta, na zasadach wspólnych |
| Przygotowanie posiedzenia | Referent Sprawozdawca | wpisy Mapy Sprawy; zasadnicza linia procesowa; powiązanie twierdzeń z dowodami; hipotezy niewiarygodności; zasób argumentów | Pokrycie dowodowe, Spójność ustaleń | wykonuje się, gdy zdarzeniem jest wyznaczenie posiedzenia albo rozprawy bądź gdy zarządzi tak Starszy Referent |

**Przepływ pracy.** Zgodnie z zasadami powierzania czynności w drodze powołania; czynności od Odczytu akt głównych do Rozstrzygnięcia o zakresie dalszych czynności wykonuje się w każdym biegu; czynności pełnej ponownej analizy wykonuje się wyłącznie przy skutku niekorzystnym, po rozstrzygnięciu o zakresie dalszych czynności, a przed Ujęciem zmian w aktach sprawy; Przygotowanie posiedzenia wykonuje się po ziszczeniu się jego przesłanki. Gdy zdarzenie wymaga pisma, bieg przechodzi po Ujęciu zmian w aktach sprawy przez sąd próbny i rozstrzygnięcie Starszego Referenta, a następnie przez czynności redakcyjne.

**Treść czynności.**

*Odczyt akt głównych* obejmuje, w ramach jednej czynności: odczyt Karty Sprawy (przywrócenie kontekstu ewidencyjnego), odczyt Mapy Sprawy (przywrócenie ustaleń sprawy) oraz odczyt Rejestru Sprawy (przywrócenie przebiegu czynności), wraz z badaniem bezczynności organu; stwierdzona bezczynność stanowi przesłankę czynności na wypadek przewlekłości.

*Analiza zdarzenia* obejmuje: ustalenie treści zdarzenia i jego skutków procesowych; ustalenie wpływu zdarzenia na zasadniczą linię procesową; ustalenie wpływu na terminy — wraz z jawnym rachunkiem terminów, których bieg zdarzenie otwiera albo zmienia — oraz na koszty; wniosek co do zakresu czynności koniecznych w sprawie.

*Czynności pełnej ponownej analizy* — analiza akt we wszystkich trzech zakresach, analiza prawna, poszukiwanie argumentu rozstrzygającego oraz strategia procesowa — wykonuje się według zasad określonych dla Postępowania Głównego, na pełnych aktach źródłowych i z pełną głębią badania; wynikami aktualizuje się Kartę Sprawy, Mapę Sprawy oraz zasadniczą linię procesową.

*Ujęcie zmian w aktach sprawy* obejmuje ujęcie zmian wynikłych ze zdarzenia jednym z czterech sposobów określonych w zasadach prowadzenia akt albo — po spełnieniu przesłanek — cofnięciem czynności; przy pełnej ponownej analizie ujęcie obejmuje jej wyniki, w tym zaktualizowaną zasadniczą linię procesową.

*Przygotowanie posiedzenia* obejmuje: plan przesłuchań ze wskazaniem celu dowodowego każdego pytania; pytania weryfikujące hipotezy niewiarygodności twierdzeń strony przeciwnej oraz pytania zmierzające do wykazania niespójności zeznań jej świadków; wykaz przewidywanych uchybień, wobec których zgłasza się zastrzeżenia do protokołu, wraz z podstawą każdego zastrzeżenia; memorandum posiedzenia dla Prowadzącego sprawę — zwięzłe zestawienie celów posiedzenia, porządku czynności, ryzyk i reakcji na przewidywane przebiegi; projekt wystąpienia końcowego, gdy stadium postępowania tego wymaga. Ustalenia czynności Starszy Referent wpisuje do Mapy Sprawy, a memorandum posiedzenia sporządza w postaci PDF na szablonie firmowym Danaco Core i udostępnia Prowadzącemu sprawę.

**Zakończenie.** Postępowanie w Sprawie kończy się rozstrzygnięciem weryfikacji końcowej albo — gdy zdarzenie nie wymaga pisma — ujęciem zmian w aktach sprawy z wpisem do Rejestru Sprawy.

## 10. Czynności redakcyjne

Czynności redakcyjne są wspólnym odcinkiem biegu wszystkich czterech postępowań oraz równoległych czynności procesowych kończących się pismem. Rozpoczynają się po rozstrzygnięciu Starszego Referenta zamykającym sąd próbny (a dla równoległych czynności procesowych — po przyjęciu ustaleń czynności) i obejmują kolejno: konspekt, opracowania sprawy, redakcję, weryfikację końcową, pakiet redakcyjny oraz wydanie dokumentów i złożenie pisma.

**Konspekt.** Konspekt sporządza Referent Sprawozdawca w zakresie określonym w słowniku pojęć, dostosowanym do rodzaju pisma: dla pisma Postępowania Głównego — żądania, cel pisma, porządek zarzutów albo twierdzeń, podstawy, wykaz dowodów, zasadnicza linia procesowa, wykaz materiału świadomie odroczonego, uprzedzenie zarzutów wskazanych w wektorach ryzyka utrzymanych, pozycje rejestru szans procesowych przewidziane do użycia, terminy, zastrzeżenia i wnioski; dla środka zaskarżenia — ponadto zakres zaskarżenia i porządek zarzutów zaskarżenia; dla pisma incydentalnego — cel wniosku, podstawy, wykaz dowodów, terminy, zastrzeżenia i wnioski. Konspekt podlega przedłożeniu Prowadzącemu sprawę do zatwierdzenia, o ile nie zarządzono odstąpienia od konspektu; bez zatwierdzenia konspektu redakcji nie podejmuje się, a przy zarządzonym odstąpieniu redakcję podejmuje się bez konspektu. Materiałem wejściowym konspektu są: linia utrzymana w sądzie próbnym, wektory ryzyka utrzymane, rejestr szans procesowych, wpisy Mapy Sprawy oraz Karta Sprawy.

**Opracowania sprawy.** Przy skierowaniu biegu do czynności redakcji Starszy Referent sporządza opracowania sprawy: odpis Karty Sprawy, odpis Mapy Sprawy, Analizę Prawną oraz Memorandum Sprawy, na zasadach opracowań sprawy i szablonów.

**Redakcja.** Redakcja obejmuje: sporządzenie projektu pisma według dedykowanego szablonu pisma procesowego, zgodnie z zatwierdzonym konspektem albo — przy odstąpieniu od konspektu — zgodnie z utrzymaną zasadniczą linią procesową i wpisami Mapy Sprawy; uzasadnienie wiążące każde żądanie z twierdzeniami, dowodami i podstawami; uprzedzenie zarzutów wskazanych w wektorach ryzyka utrzymanych; w środkach zaskarżenia — zarzuty wraz z uzasadnieniem i wnioskami, obligatoryjne badanie przesłanek zabezpieczenia, w tym zasadności wniosku o wstrzymanie wykonalności zaskarżonego orzeczenia na czas postępowania odwoławczego, oraz ustalenie właściwego trybu wniesienia środka zaskarżenia, w tym organu pośredniczącego w jego wniesieniu, jeżeli przepisy taki tryb przewidują; w pismach incydentalnych — uzasadnienie wiążące żądanie wniosku z podstawami; wnioski o zabezpieczenie, gdy zachodzą jego przesłanki; ustalenie wymogów doręczenia i złożenia pisma. Kontrole po redakcji: Terminy i koszty, Pokrycie dowodowe, Kompletność i prekluzja, Zgodność z konspektem, Poprawność zarzutów (przy środkach zaskarżenia), Poprawność językowa, Pochodzenie źródeł prawa oraz Wierność przywołań; wynik negatywny skutkuje ponowieniem redakcji na zasadach postępowania przy uchybieniach.

**Weryfikacja końcowa.** Weryfikację końcową przeprowadza Starszy Referent na gotowym projekcie pisma wraz z konspektem (jeżeli został sporządzony) i aktami sprawy. Weryfikacja końcowa obejmuje ponowne wykonanie kontroli właściwych dla pisma — i tylko ich: Terminów i kosztów, Pokrycia dowodowego, Kompletności i prekluzji, Zgodności z konspektem, Poprawności zarzutów (wyłącznie gdy pismo jest środkiem zaskarżenia), Poprawności językowej, Pochodzenia źródeł prawa, Wierności przywołań oraz Spójności ustaleń. Kontroli wykonanych w obiegu korespondencji i przy kwalifikacji dalszego biegu — w szczególności kontroli Dopuszczalności postępowania — nie ponawia się w weryfikacji końcowej, chyba że po ich wykonaniu ujawniła się okoliczność podważająca ich wynik.

**Rozstrzygnięcia weryfikacji końcowej:**

1. **dopuszczenie do wydania** — brak uchybień wstrzymujących; następuje pakiet redakcyjny i wydanie dokumentów;
2. **zwrot do poprawy** — ze wskazaniem czynności podlegającej ponowieniu oraz wykazem braków; po poprawie weryfikację końcową przeprowadza się ponownie;
3. **odmowa wydania** — uchybienie wstrzymujące, którego nie usunięto; przyczyny odmowy wpisuje się do Rejestru Sprawy, egzemplarza PDF nie sporządza się, a sprawę przedkłada się Prowadzącemu sprawę.

**Pakiet redakcyjny.** Po dopuszczeniu do wydania wykonuje się czynność pakietu redakcyjnego (jedna czynność jednego Referenta Sprawozdawcy; kontrola po czynności: Terminy i koszty). Czynność obejmuje ustalenie: kanału złożenia właściwego dla pisma i organu, do którego pismo jest kierowane, wraz z wymogami tego kanału; wymaganych odpisów i załączników; opłaty od pisma wraz ze sposobem jej uiszczenia i dowodem uiszczenia; wymogów podpisu; sposobu doręczenia pozostałym uczestnikom postępowania, gdy przepisy tego wymagają; sposobu uzyskania potwierdzenia nadania i doręczenia. Wynik czynności Starszy Referent wpisuje do Rejestru Sprawy.

**Wydanie dokumentów.** Po dopuszczeniu do wydania i wykonaniu pakietu redakcyjnego sporządza się: **egzemplarz dla Prowadzącego sprawę** (finalne pismo procesowe w postaci PDF na dedykowanym szablonie pisma procesowego; egzemplarz czysty — bez adnotacji roboczych, których miejscem jest wyłącznie Rejestr Sprawy) oraz **odpis do akt elektronicznych**. Wydanie odnotowuje się w Rejestrze Sprawy oraz — w zakresie wysyłki — w Dzienniku Korespondencji.

**Złożenie pisma.** Złożenie pisma następuje wyłącznie na podstawie dyspozycji Prowadzącego sprawę. Dyspozycję oraz czynność złożenia wpisuje się do Rejestru Sprawy.

## 11. Parametry systemowe, założenia i zasady dokumentu

### 11.1. Parametry systemowe

Wartości parametryczne systemu wynoszą:

1. próg pilności: termin reakcji do 7 dni włącznie — TRYB PRZYSPIESZONY; powyżej 7 dni — TRYB ZWYKŁY;
2. progi monitu terminowego: nie więcej niż 5 dni do upływu terminu reakcji w TRYBIE ZWYKŁYM; nie więcej niż 2 dni w TRYBIE PRZYSPIESZONYM;
3. granica ponowień czynności po wyniku negatywnym tej samej kontroli: trzy ponowienia, następnie przejęcie częściowe;
4. granica posiedzeń sądu próbnego: trzy posiedzenia;
5. próg utrzymania stanowiska w sądzie próbnym: siedemdziesiąt pięć procent;
6. przedziały skali ocen i prognoz: wysoka — co najmniej siedemdziesiąt pięć procent; średnia — od czterdziestu do mniej niż siedemdziesięciu pięciu procent; niska — poniżej czterdziestu procent; progi ustalane przez Prowadzącego sprawę dla rekomendacji ugodowej wyraża się w tej samej skali;
7. obciążenie czynności analitycznej obiegu korespondencji: jeden dokument i akta jednej sprawy na jednego Referenta Sprawozdawcę.

Wartości parametryczne przywołane w pozostałych częściach dokumentu odpowiadają wartościom niniejszego rozdziału; zmiana wartości parametrycznej następuje wyłącznie przez zmianę dokumentu, obejmującą wszystkie miejsca przywołania.

### 11.2. Kalibracja prognoz

Po prawomocnym zakończeniu sprawy Starszy Referent odnotowuje w Repertorium zgodność prognozy wyniku z wynikiem rzeczywistym. Zbiór tych adnotacji stanowi materiał wejściowy czynności strategii procesowej w sprawach kolejnych i służy poprawie trafności prognoz.

### 11.3. Założenia i ograniczenia

System sporządza projekty pism i opracowania; nie składa pism samodzielnie — złożenie pisma następuje wyłącznie na podstawie dyspozycji Prowadzącego sprawę. System działa wyłącznie na rzecz Prowadzącego sprawę i pod jego nadzorem, sprawowanym przez przedłożenia i dyspozycje; nie świadczy pomocy prawnej osobom trzecim. Akta elektroniczne, opracowania i Referaty zawierają informacje objęte tajemnicą zawodową oraz dane osobowe; przetwarza się je wyłącznie w obrębie systemu, a zasady ich ochrony określa architektura techniczna. Wymagania zgodności regulacyjnej produktu określa odrębna dokumentacja zgodności.

### 11.4. Zasady pisowni nazw i zakaz oznaczeń skrótowych

W treści niniejszego dokumentu — w tym na schematach — oraz we wpisach akt sprawy, opracowaniach, konspektach i pismach nie stosuje się oznaczeń skrótowych, oznaczeń literowych ani cyfrowych, kodów ani numerów identyfikacyjnych czynności, kontroli i ról; wszystkie nazwy i oznaczenia przywołuje się wyłącznie pełnymi słowami. Zakaz nie obejmuje: numerów identyfikacyjnych pozycji kolekcji źródeł prawa (DANACO LEX), sygnatur, numerów rejestracyjnych dokumentów, numerów torów oraz numerów kart akt. Oznaczenia techniczne zestawione w Załączniku D mogą występować wyłącznie w przestrzeni kodu — w zamkniętym środowisku warstwy technicznej systemu — bez możliwości przejścia do jakiejkolwiek warstwy treściowej. Oznaczenia techniczne nie występują w obiegu korespondencji, w piśmiennictwie, w opracowaniach, w raportach, w Referatach, w konspektach, w pismach ani we wpisach Karty Sprawy, Mapy Sprawy, Rejestru Sprawy, Dziennika Korespondencji i Repertorium. Referent Sprawozdawca nie powołuje oznaczeń technicznych w toku czynności ani przy sporządzaniu Referatu; Starszy Referent nie przenosi ich do żadnego wpisu ani opracowania. Wystąpienie oznaczenia technicznego poza przestrzenią kodu stanowi wadę w rozumieniu kontroli Poprawności językowej i podlega usunięciu przed dalszym biegiem. Nazwy własne modułów systemu przywołuje się z klasyfikatorem (moduł DANACO KANCELARIA, kolekcja źródeł prawa DANACO LEX).

### 11.5. Zasady zmiany dokumentu

Dokument podlega wersjonowaniu. Każda zmiana treści następuje przez wydanie kolejnej wersji dokumentu; zmian nie nanosi się bez podniesienia numeru wersji. Zmiany zatwierdza Prowadzący sprawę.

### 11.6. Kryteria zgodności implementacji

Implementację uznaje się za zgodną z niniejszym projektem, gdy odwzorowuje w pełnym zakresie: czynności i ich porządek, wykonawców i zasady powołań, kontrole wraz z kategoriami i skutkami, przedłożenia obligatoryjne, zasady sądu próbnego wraz z progiem utrzymania stanowiska i rozstrzygnięciem Starszego Referenta, zasady prowadzenia akt oraz opracowania i szablony — w brzmieniu niniejszego dokumentu. Warstwa techniczna może posługiwać się oznaczeniami z Załącznika D wyłącznie poza treścią dokumentów i akt. Ocenę zgodności przeprowadza się przed dopuszczeniem implementacji do pracy na sprawach rzeczywistych.

## Załącznik A. Szczegółowy schemat postępowania

```text
DANACO CORE LEXAI PRO ══════════════════════════════════════
│       ← system obsługi spraw prowadzonych przez kancelarie prawne
│       ← Danaco Core CRS · Danaco Holding Group Sp. z o.o.
▼
╔═ CZYNNOŚCI KANCELARYJNE ═══════════════════════════════════╗
║
║  DANACO KANCELARIA — elektroniczne biuro doręczeń, obiegu
║  dokumentów, rozpoznania i dekretacji korespondencji
║  ▼
║  STARSZY REFERENT — rozpoczęcie czynności kancelaryjnych
║  ├─ przyjęcie korespondencji przychodzącej (plik PDF
║  │    z danego okresu albo dokumenty zgłoszenia nowej
║  │    sprawy), rozpoznanie treści i podział na pojedyncze
║  │    dokumenty według granic pism
║  └─ powołanie Referenta Sprawozdawcy do czynności
║       rejestracyjno-ewidencyjnej dokumentacji
║       ▼
║       REFERENT SPRAWOZDAWCA — czynność
║       rejestracyjno-ewidencyjna
║       ├─ rejestracja dokumentów: numery rejestracyjne,
║       │    daty otrzymania, zapis plików w postaci
║       │    niezmienionej
║       └─ propozycja dekretacji każdego dokumentu wraz
║            z uzasadnieniem, ujęta w Referacie
║       ▼
║  STARSZY REFERENT — dekretacja i akta sprawy
║  ├─ ocena Referatu czynności rejestracyjno-ewidencyjnej
║  ├─ dekretacja: przypisanie dokumentu do akt sprawy
║  │    istniejącej albo zadekretowanie nowej sygnatury
║  │    wpisywanej do Repertorium
║  ├─ założenie teczki sprawy: karta-sprawy.md ·
║  │    mapa-sprawy.md · rejestr-sprawy.md
║  └─ powołania analityczne według zasady: jeden dokument —
║       jedna sprawa — jeden Referent Sprawozdawca
║       ▼
║       REFERENCI SPRAWOZDAWCY — czynności analityczne
║       (praca równoległa, każdy wyłącznie w granicach
║       własnego powołania; z każdego dokumentu Referat)
║       ├─ odczyt dokumentu oraz obowiązkowe zapoznanie się
║       │    z aktami sprawy, której dokument dotyczy
║       ├─ streszczenie dokumentu
║       ├─ badanie dopuszczalności drogi i trybu
║       │    postępowania oraz spełnienia warunków
║       │    formalnych, z rejestracją braków, terminem
║       │    uzupełnienia i skutkiem nieuzupełnienia
║       ├─ weryfikacja właściwości miejscowej i rzeczowej
║       │    sądu albo organu
║       ├─ analiza wstępna: rachunek terminów
║       │    z wyznaczeniem terminu reakcji (do 7 dni
║       │    włącznie — oznaczenie PILNE, powyżej 7 dni —
║       │    bieg zwykły), koszty, znaczenie procesowe
║       │    dokumentu dla sprawy
║       └─ pełna ewidencja: oznaczenia podmiotowe
║            i przedmiotowe · właściwość i instancja ·
║            reżim postępowania i rygory koncentracji ·
║            sprawy powiązane z Repertorium · warunki
║            ugodowe · termin posiedzenia · terminy
║            materialne, w tym przedawnienie ·
║            dokumentacja (wykaz otwarty)
║       ▼
║       zwrot czynności wraz z Referatami do Starszego
║       Referenta; Referaty podlegają kontroli i ocenie,
║       ze zwrotem do uzupełnienia w razie braków (nie
║       więcej niż trzy ponowienia)
║  ▼
║  STARSZY REFERENT — wpis dokumentów do Dziennika
║    Korespondencji; skomponowanie wpisów do akt sprawy
║  ▼
║  ZARZĄDZENIE STARSZEGO REFERENTA — zakończenie czynności
║    kancelaryjnych (dokument PDF na szablonie firmowym
║    Danaco Core): weryfikacja zgodności czynności
║    kancelaryjnych, w tym dekretacji · kontrola
║    Dopuszczalności postępowania, obejmująca sprawy
║    powiązane z Repertorium · kwalifikacja dalszego biegu ·
║    zatwierdzenie terminu reakcji · klauzula pilności:
║    powyżej 7 dni TRYB ZWYKŁY, do 7 dni włącznie TRYB
║    PRZYSPIESZONY · polecenia i powołania dla dalszego
║    biegu
║
╚════════════════════════════════════════════════════════════╝
   ▼
╔═ AKTYWNOŚĆ PROCESOWA — pięć równoległych linii ════════════╗
║  każda czynność biegu: powołanie → Referent Sprawozdawca →
║  Referat → kontrole i ocena Starszego Referenta (zwrot do
║  uzupełnienia w razie wyniku negatywnego, nie więcej niż
║  trzy ponowienia, następnie przejęcie częściowe) → wpis do
║  Rejestru Sprawy; Kartę Sprawy, Mapę Sprawy, Rejestr
║  Sprawy, Dziennik Korespondencji i Repertorium prowadzi
║  wyłącznie Starszy Referent, komponując wpisy z Referatów
║
║  ├─▶ POSTĘPOWANIE GŁÓWNE
║  │     powołania Referentów Sprawozdawców na podstawie
║  │     zarządzenia
║  │     ▼ analiza akt — zakres inwentaryzacji
║  │     │   i klasyfikacji: wykaz każdego dokumentu akt,
║  │     │   chronologia zdarzeń, dokumenty rdzenne i tła;
║  │     │   brak pełnego wykazu wstrzymuje dalszy bieg
║  │     ▼ analiza akt — zakres wydobycia danych
║  │     │   o znaczeniu procesowym: dekonstrukcja
║  │     │   dokumentów rdzennych, twierdzenia
║  │     │   z umiejscowieniem, powiązanie twierdzenie —
║  │     │   dowód — karta akt, rozkład ciężaru dowodu,
║  │     │   mapa domniemań, badanie opinii biegłych,
║  │     │   wnioski dowodowe; kontrola Pokrycia dowodowego
║  │     ▼ analiza akt — zakres krzyżowej weryfikacji:
║  │     │   korelacje i sprzeczności, rozbiór stanowiska
║  │     │   strony przeciwnej w wymiarach rozbioru, sprawy
║  │     │   powiązane, skan uchybień strony przeciwnej
║  │     │   i organu, hipotezy niewiarygodności; kontrola
║  │     │   Spójności ustaleń
║  │     ▼ analiza prawna: prawo właściwe czasowo · podstawy
║  │     │   z kolekcji źródeł prawa (DANACO LEX) · linie
║  │     │   orzecznicze z hierarchią siły · subsumpcja:
║  │     │   norma, przesłanka, fakt, dowód, skutek ·
║  │     │   badanie zgodności konstytucyjno-konwencyjnej ·
║  │     │   weryfikacja przepisów zastosowanych przez
║  │     │   stronę przeciwną; kontrole Pochodzenia źródeł
║  │     │   prawa, Spójności ustaleń i Wierności przywołań
║  │     ▼ poszukiwanie argumentu rozstrzygającego:
║  │     │   nieważność, obsada sądu, przepis uchylony albo
║  │     │   nieobowiązujący, fałszywość zeznań, prekluzja
║  │     │   i przedawnienie po stronie przeciwnej,
║  │     │   korelacje między sprawami, wiarygodność strony
║  │     │   przeciwnej i świadków; zasila zasób argumentów
║  │     │   i rejestr szans procesowych; kontrole
║  │     │   Pochodzenia źródeł prawa, Wierności przywołań
║  │     │   i Spójności ustaleń
║  │     ▼ strategia procesowa: linie procesowe z ocenami ·
║  │         postać podstawowa linii i zasób argumentów ·
║  │         kontrargumentacja w wymiarach kontrargumentacji ·
║  │         rejestr szans procesowych · prognoza wyniku ·
║  │         granice ustępstw ugodowych; kontrole Pochodzenia
║  │         źródeł prawa, Wierności przywołań, Spójności
║  │         ustaleń, Kompletności i prekluzji oraz Ocena
║  │         zbiorcza
║  │
║  ├─▶ POSTĘPOWANIE PIONOWE
║  │     dopisanie sygnatury do sprawy głównej (Starszy
║  │     Referent; wpis do Repertorium i Karty Sprawy);
║  │     rachunek terminu środka zaskarżenia wykonany
║  │     w analizie wstępnej obiegu jako termin reakcji
║  │     ▼ analiza akt — wszystkie trzy zakresy, na pełnych
║  │     │   aktach źródłowych wraz z aktami postępowania
║  │     │   zakończonego orzeczeniem; krzyżowa weryfikacja
║  │     │   obejmuje uchybienia procesowe postępowania
║  │     │   zakończonego oraz nowe okoliczności i dowody
║  │     │   z podstawą dopuszczalności ich zgłoszenia
║  │     ▼ analiza orzeczenia: treść rozstrzygnięcia
║  │     │   i motywy, punkty podlegające zaskarżeniu,
║  │     │   rozbieżności z ustaleniami sprawy; kontrola
║  │     │   Spójności ustaleń
║  │     ▼ analiza zarzutów: każdy zarzut z podstawą,
║  │     │   uzasadnieniem, dowodem i wnioskiem; kontrole
║  │     │   Pochodzenia źródeł prawa, Poprawności zarzutów,
║  │     │   Spójności ustaleń i Wierności przywołań
║  │     ▼ poszukiwanie argumentu rozstrzygającego:
║  │     │   w pierwszej kolejności bezwzględne przyczyny
║  │     │   odwoławcze, nieważność postępowania, obsada
║  │     │   sądu i przydział sprawy, przepis uchylony albo
║  │     │   nieobowiązujący, fałszywość zeznań i dowodów
║  │     │   orzeczenia
║  │     ▼ strategia zaskarżenia: linia zaskarżenia z oceną ·
║  │         postać podstawowa i zasób argumentów · prognoza
║  │         wyniku środka zaskarżenia; kontrole jak przy
║  │         strategii procesowej
║  │
║  ├─▶ POSTĘPOWANIE POZIOME
║  │     zarejestrowanie postępowania incydentalnego
║  │     (Starszy Referent; numer toru; wpis do Karty Sprawy)
║  │     ▼ ustalenie celu: cel wniosku, oczekiwane
║  │     │   rozstrzygnięcie, linia wniosku incydentalnego
║  │     │   z podstawami z kolekcji źródeł prawa
║  │     │   (DANACO LEX); kontrole Dopuszczalności
║  │     │   postępowania, Pochodzenia źródeł prawa
║  │     │   i Wierności przywołań
║  │     ▼ analiza formalna: warunki formalne,
║  │     │   dopuszczalność wniosku, opłaty; kontrola
║  │     │   Dopuszczalności postępowania
║  │     ▼ analiza wpływu na postępowanie główne i jego
║  │         terminy; kontrole Terminów i kosztów oraz
║  │         Spójności ustaleń
║  │
║  ├─▶ POSTĘPOWANIE W SPRAWIE
║  │     kwalifikacja skutku zdarzenia w zarządzeniu:
║  │     korzystny · neutralny · niekorzystny
║  │     ▼ odczyt akt głównych: karta-sprawy.md ·
║  │     │   mapa-sprawy.md · rejestr-sprawy.md; badanie
║  │     │   bezczynności organu
║  │     ▼ analiza zdarzenia: treść zdarzenia, skutki
║  │     │   procesowe, wpływ na zasadniczą linię procesową,
║  │     │   terminy i koszty; kontrole Terminów i kosztów
║  │     │   oraz Spójności ustaleń; monit terminowy
║  │     │   z przedłożeniem Prowadzącemu sprawę
║  │     ▼ rozstrzygnięcie Starszego Referenta o zakresie
║  │     │   dalszych czynności; przy skutku niekorzystnym
║  │     │   (z zarządzenia albo ujawnionym w toku) — pełna
║  │     │   ponowna analiza na pełnych aktach źródłowych:
║  │     │   analiza akt we wszystkich trzech zakresach ·
║  │     │   analiza prawna · poszukiwanie argumentu
║  │     │   rozstrzygającego (obligatoryjne, z obowiązkiem
║  │     │   rezultatu; po wyczerpaniu akt przedłożenie
║  │     │   konsultacyjne Prowadzącemu sprawę i ponowienie
║  │     │   poszukiwania) · strategia procesowa
║  │     ▼ ujęcie zmian w aktach sprawy jednym z czterech
║  │     │   sposobów albo cofnięcie czynności
║  │     │   z obligatoryjnym przedłożeniem Prowadzącemu
║  │     │   sprawę; kontrole Pokrycia dowodowego,
║  │     │   Pochodzenia źródeł prawa, Spójności ustaleń
║  │     │   i Wierności przywołań
║  │     ▼ przygotowanie posiedzenia — gdy zdarzeniem jest
║  │         wyznaczenie posiedzenia albo rozprawy: plan
║  │         przesłuchań z celem dowodowym każdego pytania,
║  │         pytania na hipotezy niewiarygodności,
║  │         zastrzeżenia do protokołu z podstawami,
║  │         memorandum posiedzenia, projekt wystąpienia
║  │         końcowego; kontrole Pokrycia dowodowego
║  │         i Spójności ustaleń
║  │
║  └─▶  CZYNNOŚCI PROCESOWE 
║        prowadzona obok linii postępowań po ziszczeniu się
║        przesłanek (wykazy — Załącznik B):
║        czynności egzekucyjne · czynności klauzulowe ·
║        czynności terminowe (monit z przedłożeniem
║        Prowadzącemu sprawę) · czynności ugodowe ·
║        czynności zabezpieczające · czynności na wypadek
║        przewlekłości · wątki wpadkowe kierowane do
║        Postępowania Poziomego; czynność kończąca się
║        pismem przechodzi do czynności redakcyjnych
║
║      │           │           │           │
║      └─────┬─────┴─────┬─────┴───────────┘
║            ▼           ▼
╚════════════╪═══════════╪══════════════════════════════════╝
             ▼           ▼
╔═ SĄD PRÓBNY I ROZSTRZYGNIĘCIE STARSZEGO REFERENTA ═════════╗
║
║  SĄD PRÓBNY — wspólny etap linii postępowań; badaniu
║    podlega zasadnicza linia procesowa w postaci
║    podstawowej, po kontrolach Pochodzenia źródeł prawa
║    i Wierności przywołań
║    ├─ posiedzenia nie więcej niż trzy
║    ├─ role: obrona stanowiska (Referent Sprawozdawca
║    │    czynności, w której linia powstała) · podważenie
║    │    stanowiska (Referent Sprawozdawca odrębnie
║    │    powołany) · ocena (Starszy Referent)
║    ├─ ocena podważenia według przesłanek: konkretność
║    │    wskazania, podstawa normatywna, trafność
║    │    wskazania, skuteczność procesowa
║    ├─ stanowisko utrzymane wymaga progu utrzymania
║    │    stanowiska (siedemdziesiąt pięć procent);
║    │    poniżej progu — wzmocnienie linii argumentami
║    │    z zasobu i kolejne posiedzenie
║    └─ po każdym posiedzeniu z utrzymaniem stanowiska —
║         wektory ryzyka utrzymane do Mapy Sprawy
║  ▼
║  ROZSTRZYGNIĘCIE STARSZEGO REFERENTA — odrębna czynność
║    zamykająca sąd próbny:
║    ├─ skierowanie biegu do czynności redakcyjnych
║    ├─ zwrot celem wzmocnienia linii (w granicach trzech
║    │    posiedzeń)
║    └─ po trzykrotnym nieosiągnięciu progu: skierowanie
║         biegu do czynności redakcyjnych · wzmocnienie
║         osobiste z oznaczeniem linii jako ocenionej jako
║         słaba · przedłożenie konsultacyjne Prowadzącemu
║         sprawę; przy przewidywanym wyniku ujemnym
║         i wyczerpaniu wzmocnień — cofnięcie czynności
║         z obligatoryjnym przedłożeniem
║
╚════════════════════════════════════════════════════════════╝
   ▼
╔═ CZYNNOŚCI REDAKCYJNE ═════════════════════════════════════╗
║
║  KONSPEKT PISMA — zakres według rodzaju pisma; wykaz
║  │  materiału świadomie odroczonego; uprzedzenie zarzutów
║  │  z wektorów ryzyka utrzymanych; przedłożenie
║  │  Prowadzącemu sprawę do zatwierdzenia, chyba że
║  │  zarządzono odstąpienie od konspektu
║  ▼
║  OPRACOWANIA SPRAWY — sporządza Starszy Referent przy
║  │  skierowaniu biegu do czynności redakcji: odpis Karty
║  │  Sprawy · odpis Mapy Sprawy · Analiza Prawna ·
║  │  Memorandum Sprawy (PDF na szablonie firmowym
║  │  Danaco Core)
║  ▼
║  REDAKCJA PISMA — projekt pisma na dedykowanym szablonie
║  │  pisma procesowego, zgodny z zatwierdzonym konspektem;
║  │  kontrole: Terminy i koszty, Pokrycie dowodowe,
║  │  Kompletność i prekluzja, Zgodność z konspektem,
║  │  Poprawność zarzutów przy środkach zaskarżenia,
║  │  Poprawność językowa, Pochodzenie źródeł prawa,
║  │  Wierność przywołań; wynik negatywny — ponowienie
║  │  redakcji
║  ▼
║  WERYFIKACJA KOŃCOWA — Starszy Referent; ponowne wykonanie
║  │  kontroli właściwych dla pisma: Terminy i koszty,
║  │  Pokrycie dowodowe, Kompletność i prekluzja, Zgodność
║  │  z konspektem, Poprawność zarzutów przy środkach
║  │  zaskarżenia, Poprawność językowa, Pochodzenie źródeł
║  │  prawa, Wierność przywołań, Spójność ustaleń
║  │  ├─ dopuszczenie do wydania
║  │  ├─ zwrot do poprawy — do wskazanej czynności
║  │  └─ odmowa wydania — przedłożenie Prowadzącemu sprawę
║  ▼
║  PAKIET REDAKCYJNY — kanał złożenia · odpisy i załączniki ·
║     opłata i sposób uiszczenia · podpis · potwierdzenia;
║     kontrola Terminów i kosztów
║
╚════════════════════════════════════════════════════════════╝
   ▼
╔═ ZAKOŃCZENIE CZYNNOŚCI ════════════════════════════════════╗
║
║  WYDANIE DOKUMENTÓW — finalne pismo procesowe (PDF na
║    dedykowanym szablonie pisma procesowego, egzemplarz
║    czysty) + odpis do akt elektronicznych; wpis do
║    Rejestru Sprawy i — w zakresie wysyłki — do Dziennika
║    Korespondencji
║  ▼
║  DYSPOZYCJA ZŁOŻENIA — wyłącznie Prowadzący sprawę
║  ▼
║  ZŁOŻENIE PISMA — wpis do Rejestru Sprawy i Dziennika
║    Korespondencji
║
║  kolejna korespondencja w sprawie, odpowiedź strony
║  przeciwnej albo orzeczenie rozpoczyna ponownie czynności
║  kancelaryjne, z reguły z kwalifikacją do Postępowania
║  w Sprawie; po prawomocnym zakończeniu sprawy — kalibracja
║  prognoz w Repertorium
║
╚════════════════════════════════════════════════════════════╝
```

## Załącznik B. Wykazy równoległych czynności procesowych

Równoległe czynności procesowe wykonuje się na zasadach ogólnych powierzania czynności w drodze powołania, z zastrzeżeniem czynności terminowych, które wykonuje bezpośrednio Starszy Referent. Każda równoległa czynność procesowa kończąca się pismem przechodzi przez czynności redakcyjne na zasadach ogólnych; pismo powstaje w porządku właściwym dla jego rodzaju.

| Równoległa czynność procesowa | Przesłanka | Zakres czynności | Materiał wejściowy | Kontrole po czynności |
|---|---|---|---|---|
| Czynności klauzulowe | orzeczenie prawomocne bez tytułu wykonawczego | ustalenie prawomocności i wykonalności orzeczenia; ustalenie organu właściwego do nadania klauzuli; projekt wniosku o nadanie klauzuli wykonalności wraz z wykazem załączników; ustalenie opłaty wraz z podstawą | orzeczenie z datą doręczenia i stwierdzeniem prawomocności; wpisy Mapy Sprawy; dostęp do kolekcji źródeł prawa (DANACO LEX) | Terminy i koszty, Pochodzenie źródeł prawa, Wierność przywołań |
| Czynności egzekucyjne | tytuł wykonawczy bez złożonego wniosku egzekucyjnego | ustalenie zakresu egzekwowanego świadczenia wraz z odsetkami i kosztami; zestawienie znanego majątku i źródeł zaspokojenia dłużnika; wybór organu egzekucyjnego wraz z uzasadnieniem; projekt wniosku egzekucyjnego z wykazem załączników; ustalenie opłat i kosztów egzekucji | tytuł wykonawczy; wpisy Mapy Sprawy; informacje Prowadzącego sprawę o majątku dłużnika; dostęp do kolekcji źródeł prawa (DANACO LEX) | Terminy i koszty, Pokrycie dowodowe, Pochodzenie źródeł prawa, Wierność przywołań |
| Czynności terminowe (monit) | do upływu terminu reakcji pozostaje nie więcej niż 5 dni w TRYBIE ZWYKŁYM albo nie więcej niż 2 dni w TRYBIE PRZYSPIESZONYM, a pismo nie uzyskało dopuszczenia do wydania | monit do Prowadzącego sprawę ze wskazaniem terminu, stanu biegu i czynności pozostałych; wykonuje bezpośrednio Starszy Referent, bez powołania | Rejestr Sprawy; rachunek terminu | — (przedłożenie obligatoryjne) |
| Czynności ugodowe | obopólna gotowość stron do ugody | analiza ugodowa metodą granic ustępstw i prognozy określoną dla strategii procesowej: żądanie otwierające, wartość równowagi, próg odejścia; widełki rozstrzygnięć wraz z porównaniem z prognozą wyniku i kosztami dalszego postępowania | wpisy Mapy Sprawy; prognoza wyniku; stanowiska stron co do ugody | Spójność ustaleń, Terminy i koszty |
| Czynności zabezpieczające | przesłanki zabezpieczenia roszczenia | ustalenie interesu prawnego w zabezpieczeniu oraz uprawdopodobnienia roszczenia; dobór sposobu zabezpieczenia; projekt wniosku o zabezpieczenie wraz z wykazem załączników; ustalenie opłaty | wpisy Mapy Sprawy; powiązanie twierdzeń z dowodami; dostęp do kolekcji źródeł prawa (DANACO LEX) | Pokrycie dowodowe, Terminy i koszty, Pochodzenie źródeł prawa, Wierność przywołań |
| Czynności na wypadek przewlekłości | bezczynność organu stwierdzona w czynności odczytu akt głównych | zestawienie chronologii bezczynności wraz z kartami akt; wybór środka: skarga na przewlekłość postępowania albo ponaglenie, stosownie do rodzaju postępowania; projekt środka wraz z żądaniami | Rejestr Sprawy; Karta Sprawy; wpisy Mapy Sprawy; dostęp do kolekcji źródeł prawa (DANACO LEX) | Terminy i koszty, Pochodzenie źródeł prawa, Wierność przywołań, Poprawność językowa |
| Wątki wpadkowe | potrzeba rozstrzygnięcia wpadkowego | skierowanie do Postępowania Poziomego na zasadach tego postępowania | zarządzenie | według wykazu Postępowania Poziomego |

## Załącznik C. Katalog wzorców kontrargumentacyjnych

Katalog stanowi materiał pomocniczy czynności strategii procesowej, podważenia stanowiska w sądzie próbnym oraz poszukiwania argumentu rozstrzygającego. Katalog jest otwarty: nie ogranicza wykonawcy czynności, lecz wyznacza dolną granicę zupełności badania. Każde użycie wzorca wymaga osadzenia w stanie sprawy oraz poparcia źródłowego na zasadach kontroli Pochodzenia źródeł prawa i Wierności przywołań.

**Zarzuty niweczące żądanie strony przeciwnej:** przedawnienie roszczenia; wygaśnięcie zobowiązania wskutek spełnienia, potrącenia, zwolnienia z długu albo odnowienia; nieważność albo bezskuteczność czynności prawnej, z której wywodzone jest żądanie; nadużycie prawa podmiotowego; brak legitymacji procesowej czynnej albo biernej; powaga rzeczy osądzonej; zrzeczenie się roszczenia.

**Zarzuty hamujące żądanie strony przeciwnej:** przedwczesność żądania; niewymagalność roszczenia; zarzut zatrzymania; niespełnienie świadczenia wzajemnego; zawisłość sporu; zapis na sąd polubowny; niedopuszczalność drogi sądowej albo trybu.

**Podważenia wiarygodności osobowej:** sprzeczność wewnętrzna relacji (zmiana wersji zdarzeń między wypowiedziami); sprzeczność relacji z dokumentami akt oraz z aktami spraw powiązanych; sprzeczność relacji z zasadami doświadczenia życiowego i logiki; interes świadka w rozstrzygnięciu; powiązania osobowe, majątkowe albo procesowe świadka ze stroną przeciwną; niepamięć wybiórcza — szczegółowość relacji w części korzystnej przy niepamięci części niekorzystnej; źródło wiedzy świadka pośrednie albo nieustalone.

**Podważenia dokumentów i dowodów:** zaprzeczenie prawdziwości dokumentu prywatnego wraz ze skutkami dowodowymi; wadliwość formalna dokumentu; rozbieżność dat, kwot albo oznaczeń między dokumentami; niekompletność dokumentu albo jego przedstawienie we fragmencie zmieniającym sens; dowód uzyskany w sposób podważający jego wartość; brak ciągłości wykazania pochodzenia dowodu; sprzeczność dowodu z dowodem o wyższej mocy dowodowej.

**Wady formalne pism i czynności strony przeciwnej:** braki formalne pisma; brak albo wadliwość umocowania pełnomocnika; brak opłaty albo opłata w niewłaściwej wysokości; uchybienie terminowi czynności; zaniżenie albo zawyżenie wartości przedmiotu sporu; wadliwość doręczeń; uchybienie rygorom koncentracji materiału procesowego — spóźnione twierdzenia i dowody strony przeciwnej.

**Wady orzeczenia i postępowania:** bezwzględne przyczyny odwoławcze; przesłanki nieważności postępowania; wadliwość obsady sądu albo składu orzekającego, w tym wadliwość przydziału sprawy i umocowania osób orzekających; pozbawienie strony możności obrony jej praw; oparcie rozstrzygnięcia na przepisie uchylonym, jeszcze nieobowiązującym w dacie zdarzenia albo niewłaściwym; sprzeczność istotnych ustaleń z treścią zebranego materiału; nierozpoznanie istoty sprawy; brak albo wadliwość uzasadnienia uniemożliwiająca kontrolę instancyjną.

**Wady opinii biegłego:** brak kompetencji biegłego w dziedzinie objętej opinią; niekompletność materiału badawczego; wadliwość albo nieaktualność metody badawczej; wewnętrzna sprzeczność wniosków opinii; sprzeczność opinii z pozostałym materiałem dowodowym; przekroczenie przez biegłego granic wiadomości specjalnych przez rozstrzyganie zagadnień prawnych.

**Wykorzystanie domniemań i szczególnych reguł dowodowych:** wskazanie domniemania prawnego albo faktycznego przerzucającego ciężar dowodu na stronę przeciwną; wykazanie przesłanek domniemania korzystnego; wzruszenie domniemania niekorzystnego przez dowód przeciwieństwa; wykorzystanie mocy dowodowej dokumentu urzędowego; wykorzystanie skutków nieprzedstawienia dowodu przez stronę przeciwną wbrew zobowiązaniu.

## Załącznik D. Tabela odpowiedniości nazw i oznaczeń technicznych

Z dniem zatwierdzenia niniejszego dokumentu siatka pojęć niniejszego dokumentu zastępuje siatkę pojęć dotychczasowej dokumentacji systemu; dalsza dokumentacja posługuje się wyłącznie nazwami pełnym brzmieniem prozą. Dawne nazwy komponentów oraz oznaczenia techniczne zestawione poniżej mogą występować wyłącznie w przestrzeni kodu — w zamkniętym środowisku warstwy technicznej systemu — bez możliwości przejścia do obiegu korespondencji, piśmiennictwa, opracowań, raportów, Referatów, konspektów, pism ani wpisów akt; nie powołują ich Referenci Sprawozdawcy w toku czynności ani przy sporządzaniu Referatów (zasady pisowni nazw i zakaz oznaczeń skrótowych). Tabela obejmuje odpowiedniości główne; szczegółowe przyporządkowanie utrzymuje architektura techniczna.

| Nazwa w niniejszym dokumencie | Dawna nazwa komponentu | Oznaczenie techniczne |
|---|---|---|
| Starszy Referent | danaco-orchestrator | SR |
| Referent Sprawozdawca | agent komponentu | RS |
| przyjęcie korespondencji (rozpoznanie i podział) | danaco-entry, danaco-dissect | OBK |
| czynność rejestracyjno-ewidencyjna | danaco-rejestr (w części ewidencji dokumentacji) | REW |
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
| poszukiwanie argumentu rozstrzygającego | danaco-armata, danaco-korelacje (w części krzyżowej) | PAR |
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

---

*Danaco Core CRS 3.0*
*© 2025–2026 Danaco Holding Group Sp. z o.o. Wszelkie prawa zastrzeżone — [LICENSE](../LICENSE), Dariusz Naharnowicz*
