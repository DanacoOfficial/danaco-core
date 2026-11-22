---
name: danaco-odsetki
description: Moduł stosowany w analizie wstępnej sprawy do ustalenia rodzaju, wysokości i daty początkowej naliczania odsetek na korzyść Operatora oraz do ich obliczenia narzędziem rachunkowym; uczy rozróżniania odsetek ustawowych, ustawowych za opóźnienie, za opóźnienie w transakcjach handlowych, umownych i maksymalnych, wyznaczenia daty wymagalności i podstawy żądania oraz poprawnego sformułowania żądania odsetkowego w piśmie.
---
<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->

| Pole | Wartość |
|---|---|
| Przedmiot | Rachunek odsetek |
| Zakres | Ustalenie rodzaju odsetek, ich wysokości oraz daty początkowej naliczania wraz z podstawą; rachunek narzędziem systemu i odniesienie stawek do źródła z datą; sformułowanie żądania odsetkowego w piśmie; kontrola „Terminy i koszty"; katalog typowych błędów rachunku odsetek ze skutkiem procesowym. |
| Wersja | 3.0 |
| Data | 07.07.2026 |
| Wydawca | Danaco Core CRS · Danaco Holding Group Sp. z o.o. |
| Status | Opracowanie merytoryczne — do wdrożenia |

# Rachunek odsetek — dokumentacja czynności modułu `danaco-odsetki`

## 1. Cel i pozycja czynności; Zasada nadrzędna

### 1.1. Przedmiot czynności

Czynność rachunku odsetek polega na ustaleniu trzech powiązanych ze sobą wielkości: rodzaju odsetek przysługujących w danej sprawie, ich wysokości oraz daty początkowej naliczania wraz z podstawą prawną żądania. Ustalenia te są następnie przeliczane na konkretną kwotę narzędziem rachunkowym systemu i wprowadzane do żądania pisma. Czynność nie kończy się na wskazaniu, że „odsetki się należą"; kończy się dopiero wtedy, gdy dla oznaczonej należności głównej wyznaczono właściwy rodzaj odsetek, przypisano im wysokość opartą na źródle z datą, oznaczono dzień, od którego biegną, i sformułowano żądanie, które sąd może uwzględnić bez modyfikacji.

Odsetki są świadczeniem ubocznym względem należności głównej. Ich byt zależy od bytu wierzytelności głównej i od popadnięcia dłużnika w opóźnienie albo od istnienia tytułu do odsetek kapitałowych. Świadczenie uboczne nie oznacza jednak świadczenia drugorzędnego w sensie ekonomicznym. W sprawach o dłuższym czasie trwania sporu odsetki narosłe za okres od wymagalności do zapłaty potrafią przewyższyć należność główną. Zaniechanie ich prawidłowego ustalenia jest wymierną stratą Operatora, a błąd w dacie początkowej lub w rodzaju odsetek jest błędem, który przekłada się wprost na kwotę zasądzoną albo na kwotę utraconą.

### 1.2. Umiejscowienie czynności w toku

Rachunek odsetek jest składnikiem kosztów sprawy ustalanym w fazie analizy wstępnej. Wynik tej czynności zasila trzy dalsze obszary pracy nad sprawą. Zasila analizę wstępną, ponieważ odsetki wchodzą do wartości przedmiotu sporu w zakresie odsetek skapitalizowanych i współokreślają wysokość opłaty sądowej. Zasila analizę prawną, ponieważ podstawa żądania odsetkowego — przepis, z którego odsetki wynikają, oraz zdarzenie, które uruchomiło ich bieg — musi być wykazana tak samo starannie jak podstawa roszczenia głównego. Zasila redakcję pisma, ponieważ żądanie odsetkowe jest odrębnym członem żądania pozwu lub wniosku i podlega osobnemu sformułowaniu w petitum.

Wartości liczbowe rachunku ustala się wyłącznie narzędziem rachunkowym systemu, nie zaś oszacowaniem ani rachunkiem odręcznym. Stawki odsetek odnosi się każdorazowo do źródła z datą — do przepisu w brzmieniu obowiązującym w okresie naliczania oraz do obwieszczenia właściwego organu określającego wysokość stopy, od której odsetki są liczone. Poprawność rachunku odsetek weryfikuje kontrola obligatoryjna „Terminy i koszty".

Czynność wykonuje jeden Referent Sprawozdawca w ramach jednego powołania; zasada „jedna czynność = jeden Referent Sprawozdawca = jedno powołanie" obowiązuje także tutaj. Wykonawca sporządza Referat dokumentujący ustalenia rachunku odsetek, a materiał ten wchodzi do Rejestru Sprawy.

### 1.3. Zasada nadrzędna

> **Zasada nadrzędna.** Odsetki ustala się w interesie Operatora — w najkorzystniejszym prawnie dopuszczalnym rodzaju, w najwyższej prawnie dopuszczalnej wysokości i od najwcześniejszej uzasadnionej daty.

Zasada nadrzędna nie jest hasłem; jest regułą wyboru rozstrzygającą każdą wątpliwość rachunku odsetek. Przekłada się na trzy dyrektywy postępowania.

Dyrektywa rodzaju. Jeżeli stan faktyczny i prawny dopuszcza więcej niż jeden rodzaj odsetek — na przykład gdy wierzytelność wynika z transakcji handlowej, co otwiera odsetki ustawowe za opóźnienie w transakcjach handlowych obok zwykłych odsetek ustawowych za opóźnienie — wybiera się rodzaj korzystniejszy dla Operatora, o ile przesłanki jego zastosowania są spełnione i możliwe do wykazania. Wybór korzystniejszego rodzaju nie może jednak wyprzedzać ustalenia, że jego przesłanki rzeczywiście zachodzą; korzyść pozorna, oparta na rodzaju odsetek bez spełnionych przesłanek, obraca się przeciwko Operatorowi na etapie orzekania.

Dyrektywa wysokości. Wysokość odsetek ustala się na poziomie najwyższym, jaki dopuszcza podstawa prawna właściwa dla danej wierzytelności. Przy odsetkach umownych oznacza to dążenie do granicy odsetek maksymalnych, lecz nigdy jej przekroczenie; przekroczenie granicy nie zwiększa korzyści, lecz redukuje żądanie z mocy prawa do poziomu maksymalnego i naraża konstrukcję żądania na zarzut.

Dyrektywa daty. Dzień początkowy naliczania odsetek wyznacza się na dzień najwcześniejszy, który da się uzasadnić stanem wymagalności i — gdy jest to konieczne — wezwaniem do zapłaty. Każdy dzień przesunięcia daty początkowej „w prawo", to jest na później, jest dniem odsetek utraconych. Dążenie do daty najwcześniejszej ma wszakże granicę w postaci uzasadnienia; data, której nie da się obronić przesłanką wymagalności, jest datą wadliwą i prowadzi do oddalenia żądania w części, a nie do korzyści.

Zasada nadrzędna działa więc dwukierunkowo: nakazuje sięgać po rozwiązanie najkorzystniejsze i zarazem zakazuje sięgać po korzyść nieuzasadnioną. Korzyść Operatora realizuje się przez żądanie, które sąd uwzględni, a nie przez żądanie najwyższe z możliwych do wypisania.

### 1.4. Ujęcie reguł czynności — rozdział 1

Rachunek odsetek ustala rodzaj, wysokość i datę początkową naliczania odsetek, przelicza je narzędziem rachunkowym i wprowadza do żądania pisma. Odsetki są świadczeniem ubocznym, lecz ich rozmiar bywa decydujący dla wyniku ekonomicznego sprawy. Czynność należy do analizy wstępnej i zasila analizę wstępną, analizę prawną oraz redakcję. Zasada nadrzędna nakazuje wybór rodzaju, wysokości i daty najkorzystniejszych dla Operatora spośród prawnie dopuszczalnych i możliwych do wykazania; korzyść nieuzasadniona przesłankami nie jest korzyścią. Weryfikację przeprowadza kontrola „Terminy i koszty".

---

## 2. Rodzaje odsetek i ich dobór

### 2.1. Podział ogólny

Kodeks cywilny rozróżnia dwie funkcje odsetek, którym odpowiadają dwie grupy przepisów. Odsetki kapitałowe pełnią funkcję wynagrodzenia za korzystanie z cudzego kapitału w czasie i przysługują wtedy, gdy wynikają z czynności prawnej, ustawy, orzeczenia lub decyzji właściwego organu (art. 359 § 1 KC). Odsetki za opóźnienie pełnią funkcję rekompensaty za nieterminowe spełnienie świadczenia pieniężnego i przysługują wierzycielowi za sam czas opóźnienia, niezależnie od tego, czy poniósł szkodę, i niezależnie od tego, czy opóźnienie było następstwem okoliczności zależnych od dłużnika (art. 481 § 1 KC).

Rozróżnienie tych dwóch funkcji jest pierwszym rozstrzygnięciem rachunku odsetek. Odsetki kapitałowe i odsetki za opóźnienie mają odmienne przesłanki, odmienne daty początkowe i — co do zasady — odmienną wysokość ustawową. W większości spraw dochodzonych na korzyść Operatora podstawą żądania są odsetki za opóźnienie, ponieważ istotą sporu jest brak zapłaty w terminie. Odsetki kapitałowe pojawiają się tam, gdzie tytuł do nich wynika z umowy — na przykład z umowy pożyczki oprocentowanej — lub z przepisu szczególnego.

W obrębie każdej z funkcji przepisy przewidują odmianę ustawową oraz odmianę umowną, a dla odmiany umownej ustanawiają górną granicę w postaci odsetek maksymalnych. Do tego dochodzi odrębny system odsetek za opóźnienie w transakcjach handlowych, uregulowany poza Kodeksem cywilnym, oraz szczególna instytucja odsetek od zaległych odsetek. Rachunek odsetek wymaga przejścia przez ten katalog w oznaczonej kolejności i przypisania wierzytelności właściwego rodzaju.

### 2.2. Odsetki ustawowe kapitałowe (art. 359 KC)

Odsetki ustawowe w rozumieniu art. 359 § 2 KC należą się wtedy, gdy wysokość odsetek nie jest w inny sposób oznaczona, a odsetki jako takie się należą — to jest istnieje ich tytuł wynikający z czynności prawnej, ustawy, orzeczenia albo decyzji. Są to odsetki kapitałowe: wynagradzają korzystanie z kapitału, nie zaś opóźnienie w zapłacie. Ich wysokość określa art. 359 § 2 KC jako sumę stopy referencyjnej Narodowego Banku Polskiego i stałej liczby punktów procentowych ustalonej w tym przepisie; wartość wynikowa jest ogłaszana obwieszczeniem właściwego ministra i obowiązuje w okresie objętym obwieszczeniem.

Odsetki ustawowe kapitałowe pojawiają się w rachunku rzadziej niż odsetki za opóźnienie, ponieważ ich przesłanką jest tytuł do wynagrodzenia za kapitał, a nie samo opóźnienie. Typowym polem ich zastosowania jest sytuacja, w której strony zastrzegły oprocentowanie, lecz nie oznaczyły jego stawki — wówczas w miejsce nieoznaczonej stawki wchodzą odsetki ustawowe kapitałowe. Referent Sprawozdawca nie może mylić tych odsetek z odsetkami ustawowymi za opóźnienie; są to dwie odrębne wielkości o odrębnych stawkach i odrębnych podstawach.

### 2.3. Odsetki ustawowe za opóźnienie (art. 481 KC)

Odsetki ustawowe za opóźnienie są podstawowym rodzajem odsetek dochodzonych w sprawach o zapłatę. Zgodnie z art. 481 § 1 KC, jeżeli dłużnik opóźnia się ze spełnieniem świadczenia pieniężnego, wierzyciel może żądać odsetek za czas opóźnienia, chociażby nie poniósł żadnej szkody i chociażby opóźnienie było następstwem okoliczności, za które dłużnik odpowiedzialności nie ponosi. Przesłanką jest samo opóźnienie, rozumiane jako niespełnienie świadczenia pieniężnego po nadejściu jego wymagalności; wina dłużnika ani szkoda wierzyciela nie należą do przesłanek.

Wysokość odsetek ustawowych za opóźnienie określa art. 481 § 2 KC jako sumę stopy referencyjnej Narodowego Banku Polskiego i stałej liczby punktów procentowych wskazanej w tym przepisie. Stawka odsetek ustawowych za opóźnienie jest wyższa od stawki odsetek ustawowych kapitałowych, ponieważ dolicza się do stopy referencyjnej większą liczbę punktów procentowych. Ta różnica ma znaczenie praktyczne: pomylenie odsetek za opóźnienie z kapitałowymi zaniża żądanie i działa na niekorzyść Operatora.

Odsetki ustawowe za opóźnienie należą się z mocy ustawy, bez potrzeby ich zastrzegania w umowie. Gdy strony nie umówiły się co do odsetek, a doszło do opóźnienia w zapłacie, żądanie odsetkowe opiera się wprost na art. 481 § 1 i § 2 KC. Gdy strony zastrzegły odsetki umowne za opóźnienie w wysokości niższej niż ustawowa, wierzycielowi i tak przysługują odsetki ustawowe za opóźnienie, ponieważ art. 481 § 2 zdanie drugie KC przyznaje odsetki ustawowe za opóźnienie także wtedy, gdy stopa umowna jest od nich niższa — o ile nie zastrzeżono odsetek wyższych. Dobór na korzyść Operatora polega tu na porównaniu stawki umownej ze stawką ustawową i wyborze wyższej z nich w granicach dopuszczalnych.

### 2.4. Odsetki umowne i granica odsetek maksymalnych (art. 359 § 2¹ KC)

Strony mogą oznaczyć wysokość odsetek w drodze czynności prawnej. Swoboda ta jest jednak ograniczona granicą odsetek maksymalnych. Zgodnie z art. 359 § 2¹ KC maksymalna wysokość odsetek wynikających z czynności prawnej nie może w stosunku rocznym przekraczać dwukrotności wysokości odsetek ustawowych (odsetki maksymalne). Odpowiednikiem tej granicy dla odsetek za opóźnienie jest art. 481 § 2¹ KC, zgodnie z którym maksymalna wysokość odsetek za opóźnienie nie może w stosunku rocznym przekraczać dwukrotności wysokości odsetek ustawowych za opóźnienie (odsetki maksymalne za opóźnienie).

Konstrukcja granicy maksymalnej działa automatycznie. Jeżeli wysokość odsetek wynikających z czynności prawnej przekracza wysokość odsetek maksymalnych, należą się odsetki maksymalne (art. 359 § 2² KC); odpowiednio przy odsetkach za opóźnienie należą się odsetki maksymalne za opóźnienie (art. 481 § 2² KC). Postanowienie umowne zastrzegające odsetki wyższe niż maksymalne nie jest nieważne w całości — wywołuje skutek do wysokości granicy maksymalnej, a ponad tę granicę jest bezskuteczne. Zastrzeżenie sprzeczne z granicą maksymalną nie zwiększa więc należności; redukuje ją do poziomu maksymalnego i naraża żądanie na zarzut przekroczenia granicy.

Dla rachunku odsetek wynika z tego reguła: przy odsetkach umownych ustala się najpierw stawkę wynikającą z czynności prawnej, następnie porównuje ją z aktualną wysokością odsetek maksymalnych obowiązującą w okresie naliczania, a do żądania wprowadza się stawkę niższą z tych dwóch — to jest stawkę umowną, jeżeli mieści się w granicy, albo stawkę maksymalną, jeżeli stawka umowna granicę przekracza. Wysokość odsetek maksymalnych zmienia się w czasie wraz ze stopą referencyjną Narodowego Banku Polskiego, dlatego porównania dokonuje się dla każdego podokresu naliczania odrębnie, a nie jednorazowo dla całego okresu.

### 2.5. Odsetki za opóźnienie w transakcjach handlowych

Odrębny od Kodeksu cywilnego system odsetek za opóźnienie ustanawia ustawa z dnia 8 marca 2013 r. o przeciwdziałaniu nadmiernym opóźnieniom w transakcjach handlowych (obecnie w brzmieniu tekstu jednolitego). Ustawa ta ma zastosowanie do transakcji handlowych, to jest do umów, których przedmiotem jest odpłatna dostawa towaru lub odpłatne świadczenie usługi, zawieranych między przedsiębiorcami lub między przedsiębiorcą a podmiotem publicznym w związku z wykonywaną działalnością. Jeżeli wierzytelność Operatora wynika z takiej transakcji, otwiera się droga do odsetek ustawowych za opóźnienie w transakcjach handlowych, które są wyższe od zwykłych odsetek ustawowych za opóźnienie z art. 481 KC.

Wysokość odsetek ustawowych za opóźnienie w transakcjach handlowych ustala się jako sumę stopy referencyjnej Narodowego Banku Polskiego i liczby punktów procentowych wskazanej w ustawie; liczba ta jest większa niż przy odsetkach z art. 481 KC, co czyni ten rodzaj odsetek korzystniejszym dla wierzyciela. Ustawa różnicuje wysokość w zależności od tego, czy dłużnikiem jest podmiot publiczny będący podmiotem leczniczym, czy inny dłużnik; dla dłużnika niebędącego takim podmiotem leczniczym liczba doliczanych punktów procentowych jest wyższa. Konkretna wartość procentowa obowiązująca w danym półroczu jest ogłaszana obwieszczeniem ministra właściwego do spraw gospodarki i odnosi się do stopy referencyjnej z oznaczonego dnia.

Dobór tego rodzaju odsetek na korzyść Operatora wymaga uprzedniego wykazania, że wierzytelność wynika z transakcji handlowej w rozumieniu ustawy oraz że spełnione są przesłanki naliczania odsetek przewidziane w ustawie, w tym przesłanka spełnienia własnego świadczenia przez wierzyciela i przesłanka nieotrzymania zapłaty w terminie. Odsetki w transakcjach handlowych naliczane są, co do zasady, od dnia wymagalności świadczenia pieniężnego do dnia zapłaty, z uwzględnieniem szczególnych terminów zapłaty przewidzianych w ustawie. Gdy przesłanki są spełnione, wybór tego rodzaju odsetek — jako wyżej oprocentowanego — realizuje Zasadę nadrzędną. Gdy przesłanki nie są spełnione albo nie dają się wykazać, sięganie po ten rodzaj odsetek jest korzyścią pozorną i naraża żądanie na oddalenie w części dotyczącej nadwyżki ponad odsetki z art. 481 KC.

### 2.6. Odsetki od zaległych odsetek (anatocyzm, art. 482 KC)

Artykuł 482 § 1 KC ustanawia zakaz anatocyzmu z wyjątkami. Zgodnie z tym przepisem od zaległych odsetek można żądać odsetek za opóźnienie dopiero od chwili wytoczenia o nie powództwa, chyba że po powstaniu zaległości strony zgodziły się na doliczenie zaległych odsetek do dłużnej sumy. Reguła ta oznacza, że co do zasady nie wolno naliczać odsetek od odsetek na bieżąco, w miarę ich narastania; naliczanie odsetek od zaległych odsetek staje się dopuszczalne dopiero z chwilą wytoczenia powództwa o te odsetki albo na podstawie zgody stron wyrażonej po powstaniu zaległości.

Instytucja ta ma bezpośrednie znaczenie dla rachunku odsetek na korzyść Operatora. Odsetki zaległe — narosłe za zamknięty okres od wymagalności do oznaczonego dnia — mogą zostać skapitalizowane, to jest zsumowane w jedną kwotę, i objęte odrębnym żądaniem odsetkowym. Odsetki od tak skapitalizowanej sumy biegną jednak nie od dnia jej powstania, lecz najwcześniej od dnia wytoczenia powództwa o nie, o ile strony nie umówiły się inaczej po powstaniu zaległości. Prawidłowy rachunek wymaga zatem oddzielenia dwóch wielkości: sumy odsetek zaległych, którą kapitalizuje się na oznaczony dzień, oraz odsetek od tej sumy, których dzień początkowy wyznacza art. 482 § 1 KC.

Kwestia, do których odsetek odnosi się dopuszczalność żądania odsetek od zaległych odsetek, była przedmiotem rozstrzygnięcia Sądu Najwyższego. W uchwale z dnia 18 maja 1994 r. (III CZP 70/94) Sąd Najwyższy przyjął, że jeżeli strony nie umówiły się inaczej, odsetki od zaległych odsetek należą się od dnia wytoczenia o nie powództwa (art. 482 § 1 KC). W późniejszym orzecznictwie stanowisko to było rozwijane i uściślane; w wyroku z dnia 25 października 2002 r. (IV CKN 1430/00) Sąd Najwyższy odniósł się do skutków objęcia zaległych odsetek żądaniem pozwu, wskazując, że z chwilą wytoczenia powództwa wierzyciel nabywa prawo do żądania odsetek za opóźnienie od zaległych odsetek, a nie prawo do samoczynnej kapitalizacji zaległości jako odrębnego roszczenia z mocy samego wniesienia pozwu. Rachunek odsetek na korzyść Operatora korzysta z tej instytucji ostrożnie: kapitalizuje odsetki zaległe na oznaczony dzień, a odsetki od nich nalicza od dnia dopuszczonego przez art. 482 § 1 KC, nie wcześniej.

### 2.7. Skapitalizowane odsetki jako osobne roszczenie

Odsetki narosłe za zamknięty okres, po ich zsumowaniu na oznaczony dzień, tworzą kwotę o samodzielnym bycie procesowym. Skapitalizowana suma odsetek jest osobnym roszczeniem: podlega odrębnemu oznaczeniu w żądaniu, wchodzi do wartości przedmiotu sporu i może być objęta odsetkami za opóźnienie na warunkach art. 482 § 1 KC. Odrębność ta ma dwie konsekwencje dla rachunku.

Po pierwsze, skapitalizowane odsetki, wchodząc do wartości przedmiotu sporu, wpływają na wysokość opłaty od pisma. Referent Sprawozdawca ustala kwotę skapitalizowanych odsetek na dzień oznaczony w żądaniu i przekazuje ją do ustalenia wartości przedmiotu sporu oraz opłaty. Po drugie, skapitalizowana suma, jako osobne roszczenie, podlega własnemu biegowi przedawnienia i własnym warunkom wymagalności; nie dzieli automatycznie losu należności głównej w każdym aspekcie, choć jako świadczenie uboczne pozostaje z nią funkcjonalnie związana. Kapitalizacja jest narzędziem korzystnym dla Operatora, ponieważ pozwala żądać odsetek od odsetek od dnia wytoczenia powództwa, lecz wymaga oznaczenia dnia kapitalizacji i utrzymania spójności między sumą skapitalizowaną a dalszym biegiem odsetek od należności głównej za okres po dniu kapitalizacji.

### 2.8. Kolejność doboru rodzaju odsetek

Dobór rodzaju odsetek przebiega w oznaczonej kolejności, której nie wolno odwracać.

Krok pierwszy: ustalenie funkcji. Ustala się, czy odsetki mają charakter kapitałowy (wynagrodzenie za korzystanie z kapitału), czy za opóźnienie (rekompensata za nieterminową zapłatę). W sprawach o zapłatę należności niezapłaconej w terminie właściwe są odsetki za opóźnienie.

Krok drugi: ustalenie źródła stawki. Ustala się, czy wysokość odsetek wynika z czynności prawnej (odsetki umowne), czy z ustawy (odsetki ustawowe). Przy odsetkach umownych stosuje się granicę maksymalną.

Krok trzeci: ustalenie systemu szczególnego. Ustala się, czy wierzytelność wynika z transakcji handlowej w rozumieniu ustawy z dnia 8 marca 2013 r.; jeżeli tak i jeżeli przesłanki są spełnione, właściwe są korzystniejsze odsetki za opóźnienie w transakcjach handlowych.

Krok czwarty: ustalenie odsetek od odsetek. Ustala się, czy zachodzi podstawa i celowość kapitalizacji odsetek zaległych oraz żądania odsetek od nich na warunkach art. 482 § 1 KC.

Dobór na korzyść Operatora polega na wyborze — w każdym z tych kroków — rozwiązania korzystniejszego spośród dopuszczalnych i wykazywalnych. Wybór rodzaju odsetek nigdy nie jest wyborem swobodnym; jest wyborem związanym stanem faktycznym i przesłankami danego rodzaju odsetek.

Poniższe zestawienie porządkuje rodzaje odsetek według podstawy prawnej, funkcji i sposobu ustalenia wysokości. Zestawienie służy przypisaniu wierzytelności właściwego rodzaju; nie zastępuje sprawdzenia przesłanek danego rodzaju w konkretnej sprawie.

```
RODZAJ                              PODSTAWA           FUNKCJA            WYSOKOŚĆ
odsetki ustawowe (kapitałowe)       art. 359 § 2 KC    wynagrodzenie      stopa ref. NBP + pkt proc.
                                                       za kapitał         (obwieszczenie)
odsetki maksymalne                  art. 359 § 2¹ KC   granica umownych   2 × odsetki ustawowe
odsetki ustawowe za opóźnienie      art. 481 § 2 KC    rekompensata       stopa ref. NBP + pkt proc.
                                                       za opóźnienie      (wyższa marża niż kapitałowe)
odsetki maksymalne za opóźnienie    art. 481 § 2¹ KC   granica umownych   2 × odsetki ustawowe
                                                       za opóźnienie      za opóźnienie
odsetki za opóźnienie               ustawa z            rekompensata      stopa ref. NBP + pkt proc.
w transakcjach handlowych           8.03.2013 r.        za opóźnienie      (marża wyższa niż art. 481 KC;
                                                        w obrocie          różna dla podmiotu leczniczego)
                                                        profesjonalnym
odsetki umowne                      czynność prawna     wg woli stron      wg umowy, nie wyżej niż maksymalne
odsetki od zaległych odsetek        art. 482 § 1 KC     odsetki od         od dnia wytoczenia powództwa
                                                        skapitalizowanych  (albo zgoda stron po zaległości)
```

Zestawienie wskazuje kierunek doboru zgodny z Zasadą nadrzędną: przy tej samej wierzytelności odsetki za opóźnienie są korzystniejsze od kapitałowych, odsetki w transakcjach handlowych — od odsetek z art. 481 KC, a odsetki umowne — korzystne do granicy maksymalnej. Każdorazowo korzyść jest jednak warunkowana wykazaniem przesłanek właściwego rodzaju.

### 2.9. Ujęcie reguł czynności — rozdział 2

Odsetki dzielą się na kapitałowe (art. 359 KC) i za opóźnienie (art. 481 KC); w obrębie każdej funkcji występuje odmiana ustawowa i umowna, a odmianę umowną ogranicza granica odsetek maksymalnych (art. 359 § 2¹ oraz art. 481 § 2¹ KC). Odrębny, korzystniejszy system stanowią odsetki za opóźnienie w transakcjach handlowych z ustawy z dnia 8 marca 2013 r. Odsetki od zaległych odsetek są dopuszczalne najwcześniej od dnia wytoczenia powództwa o nie (art. 482 § 1 KC), a odsetki skapitalizowane stanowią osobne roszczenie wchodzące do wartości przedmiotu sporu. Dobór rodzaju przebiega w kolejności: funkcja, źródło stawki, system szczególny, odsetki od odsetek; w każdym kroku wybiera się rozwiązanie korzystniejsze spośród dopuszczalnych i możliwych do wykazania.

---

## 3. Data początkowa naliczania i podstawa

### 3.1. Dwa pojęcia: wymagalność świadczenia a początek opóźnienia

Wyznaczenie daty początkowej naliczania odsetek za opóźnienie wymaga rozdzielenia dwóch pojęć, które w praktyce bywają mylone: wymagalności świadczenia oraz początku opóźnienia. Wymagalność to stan, w którym wierzyciel może żądać spełnienia świadczenia, a dłużnik ma obowiązek je spełnić. Opóźnienie to stan, w którym dłużnik nie spełnił świadczenia mimo nadejścia jego wymagalności. Odsetki za opóźnienie biegną od pierwszego dnia opóźnienia, to jest od dnia następującego po dniu, w którym świadczenie stało się wymagalne i powinno było zostać spełnione.

Reguła jest więc następująca: dzień wymagalności wyznacza granicę, po której przekroczeniu rozpoczyna się opóźnienie; odsetki nalicza się za czas opóźnienia, a zatem od dnia następnego po dniu, w którym świadczenie było wymagalne i niespełnione. Precyzyjne oznaczenie dnia wymagalności jest przesłanką precyzyjnego oznaczenia dnia początkowego odsetek. Błąd w ustaleniu wymagalności przenosi się wprost na błąd w dacie początkowej.

### 3.2. Świadczenia terminowe

Jeżeli termin spełnienia świadczenia jest oznaczony — w umowie, w fakturze akceptowanej przez strony, w przepisie albo w orzeczeniu — świadczenie staje się wymagalne z nadejściem tego terminu. Opóźnienie rozpoczyna się z dniem następującym po upływie terminu, a odsetki nalicza się od tego dnia. Przy świadczeniu z oznaczonym terminem nie jest potrzebne odrębne wezwanie do zapłaty odsetek; opóźnienie w zapłacie należności głównej samo rodzi obowiązek odsetkowy.

Stanowisko to potwierdza wyrok Sądu Najwyższego z dnia 8 marca 2002 r. (III CKN 548/00), w którym przyjęto, że odsetki za opóźnienie w spełnieniu świadczenia pieniężnego z oznaczonym terminem stają się zaległym świadczeniem ubocznym bez potrzeby uprzedniego wezwania dłużnika do zapłaty tych odsetek. Orzeczenie to podkreśla akcesoryjny charakter odsetek: obowiązek ich zapłaty nie powstaje samodzielnie, lecz jako następstwo opóźnienia w zapłacie należności głównej, i nie wymaga odrębnego wezwania, gdy termin świadczenia głównego był oznaczony. Dla rachunku odsetek oznacza to, że przy wierzytelności z oznaczonym terminem dzień początkowy odsetek wyznacza się bezpośrednio z upływu terminu, bez poszukiwania odrębnego wezwania do zapłaty odsetek.

### 3.3. Świadczenia bezterminowe i rola wezwania do zapłaty (art. 455 KC)

Jeżeli termin spełnienia świadczenia nie jest oznaczony ani nie wynika z właściwości zobowiązania, świadczenie powinno być spełnione niezwłocznie po wezwaniu dłużnika do wykonania (art. 455 KC). Zobowiązanie takie jest zobowiązaniem bezterminowym; jego wymagalność zależy od wezwania. Do czasu wezwania dłużnik nie pozostaje w opóźnieniu, ponieważ nie nadszedł jeszcze moment, w którym byłby zobowiązany świadczyć. Odsetki za opóźnienie od świadczenia bezterminowego biegną zatem od dnia następującego po upływie okresu „niezwłocznego" wyznaczonego wezwaniem, a nie od dnia powstania zobowiązania.

Dla rachunku odsetek przy zobowiązaniu bezterminowym kluczowe jest ustalenie dwóch dat: dnia dojścia do dłużnika wezwania do zapłaty oraz dnia, w którym upłynął wyznaczony w wezwaniu albo wynikający z właściwości zobowiązania okres na spełnienie świadczenia. Odsetki nalicza się od dnia następującego po upływie tego okresu. Referent Sprawozdawca ustala te daty na podstawie materiału sprawy — dowodu doręczenia wezwania i jego treści — i wprowadza dzień początkowy odsetek jako dzień po upływie okresu niezwłocznego.

Termin wskazany w wezwaniu ma przy tym charakter porządkujący, a nie prekluzyjny. W wyroku z dnia 9 maja 2019 r. (I CSK 243/18) Sąd Najwyższy wskazał, że doręczenie wezwania do zapłaty i upływ oznaczonego w nim terminu nie wiążą w sposób bezwzględny co do chwili popadnięcia dłużnika w opóźnienie; ocena tej chwili następuje z uwzględnieniem art. 455 KC i okoliczności sprawy, a termin z wezwania nie wyznacza jej w oderwaniu od realnej możliwości spełnienia świadczenia. Wynika stąd wskazówka dla rachunku odsetek: przy zobowiązaniu bezterminowym datę początkową opóźnienia ustala się nie mechanicznie z dnia oznaczonego w wezwaniu, lecz z uwzględnieniem tego, kiedy — po wezwaniu — świadczenie powinno było zostać spełnione niezwłocznie.

### 3.4. Data początkowa odsetek od odszkodowania i zadośćuczynienia

Zobowiązanie do naprawienia szkody czynem niedozwolonym jest zobowiązaniem bezterminowym; wymagalność świadczenia odszkodowawczego, a w konsekwencji dzień początkowy odsetek za opóźnienie, wyznacza się z zastosowaniem art. 455 KC. Zagadnienie daty początkowej odsetek od zadośćuczynienia pieniężnego było przedmiotem obszernego rozstrzygnięcia w wyroku Sądu Najwyższego z dnia 18 lutego 2011 r. (I CSK 243/10). Sąd Najwyższy przyjął w nim, że jeżeli zobowiązany nie spełnia świadczenia w terminie wynikającym z przepisu lub z art. 455 in fine KC, uprawniony nie ma możliwości korzystania z należnego mu świadczenia już w tym okresie, wobec czego odsetki za opóźnienie w zapłacie należnego zadośćuczynienia powinny być zasądzone od tego dnia. Sąd wskazał zarazem, że początek biegu odsetek może — zależnie od okoliczności sprawy — przypadać zarówno na dzień poprzedzający wyrokowanie o zadośćuczynieniu, jak i na dzień wyrokowania, ponieważ wymagalność zadośćuczynienia zależy od tego, kiedy rozmiar krzywdy był już znany albo dający się ustalić.

Wskazówka wynikająca z tego orzeczenia dla rachunku odsetek na korzyść Operatora jest podwójna. Gdy rozmiar świadczenia był znany dłużnikowi już przed procesem — na przykład został zgłoszony w wezwaniu wraz z jego uzasadnieniem — datę początkową odsetek wyznacza się na dzień po upływie okresu niezwłocznego liczonego od wezwania, a nie na dzień wyrokowania; przyjęcie dnia wyrokowania byłoby w takim wypadku datą zaniżoną i sprzeczną z Zasadą nadrzędną. Gdy natomiast rozmiar świadczenia został ustalony dopiero w toku procesu i wcześniej nie był dłużnikowi znany, data początkowa może przypadać później. Referent Sprawozdawca dobiera datę najwcześniejszą, którą da się obronić stanem wiedzy dłużnika o rozmiarze świadczenia, i tę datę wprowadza do żądania.

### 3.5. Podstawa żądania odsetkowego

Każdemu żądaniu odsetkowemu towarzyszy podstawa dwuskładnikowa: podstawa normatywna i podstawa faktyczna. Podstawa normatywna to przepis, z którego odsetki wynikają — art. 481 KC dla odsetek ustawowych za opóźnienie, art. 359 KC dla odsetek kapitałowych, przepisy ustawy z dnia 8 marca 2013 r. dla odsetek w transakcjach handlowych, postanowienie umowne dla odsetek umownych, art. 482 KC dla odsetek od zaległych odsetek. Podstawa faktyczna to zdarzenie, które uruchomiło bieg odsetek — upływ oznaczonego terminu albo dojście wezwania i upływ okresu niezwłocznego.

Podstawę żądania odsetkowego wykazuje się z tą samą starannością, z jaką wykazuje się podstawę roszczenia głównego. W rzeczywistym Referacie i w piśmie procesowym każde przywołanie orzeczenia wspierającego podstawę żądania odsetkowego nosi numer pozycji identyfikacyjnej kolekcji źródeł prawa DANACO LEX; przywołania „z pamięci", bez wskazania pozycji kolekcji, są niedopuszczalne. Reguła ta zapewnia, że teza przypisana orzeczeniu odpowiada jego rzeczywistej treści i że orzeczenie w brzmieniu przywołanym istnieje. W niniejszym opracowaniu, mającym charakter merytoryczny, orzeczenia oznaczono pełnym oznaczeniem — rodzajem orzeczenia, sądem, datą i sygnaturą — bez przypisywania im numeru pozycji kolekcji, ponieważ numer taki nadaje się dopiero w konkretnej sprawie.

### 3.6. Przedawnienie roszczenia o odsetki

Roszczenie o odsetki za opóźnienie jest roszczeniem o świadczenie okresowe i podlega przedawnieniu w terminie właściwym dla świadczeń okresowych. W uchwale składu siedmiu sędziów z dnia 26 stycznia 2005 r. (III CZP 42/04) Sąd Najwyższy przyjął, że ustanowiony w art. 118 KC termin przedawnienia roszczeń o świadczenia okresowe stosuje się do roszczenia o odsetki za opóźnienie; odsetki za opóźnienie mają charakter świadczenia okresowego, ponieważ ich rozmiar zależy od upływu czasu, a poszczególne należności układają się w szereg kolejno wymagalnych świadczeń. Konsekwencją jest przedawnienie roszczenia o odsetki za opóźnienie w terminie przewidzianym w art. 118 KC dla świadczeń okresowych, przy czym w orzecznictwie przyjmuje się, że roszczenie o odsetki za opóźnienie przedawnia się najpóźniej z chwilą przedawnienia roszczenia głównego.

Dla rachunku odsetek na korzyść Operatora ma to znaczenie praktyczne. Przy ustalaniu okresu, za jaki nalicza się odsetki, uwzględnia się granicę przedawnienia: odsetki za okres objęty przedawnieniem mogą zostać skutecznie zakwestionowane zarzutem przedawnienia i w tej części żądanie zostanie oddalone. Referent Sprawozdawca ustala zatem nie tylko datę początkową odsetek, lecz także sprawdza, czy okres naliczania nie sięga wstecz poza granicę przedawnienia liczoną od dnia wniesienia pisma inicjującego postępowanie albo innego zdarzenia przerywającego bieg przedawnienia. Naliczenie odsetek za okres przedawniony jest korzyścią pozorną, ponieważ w razie podniesienia zarzutu przedawnienia część odsetkowa żądania upada.

### 3.7. Przykład wyznaczenia daty początkowej na chronologii zdarzeń

Poniższy przykład pokazuje sposób wyznaczenia dnia początkowego odsetek przy zobowiązaniu bezterminowym na podstawie chronologii zdarzeń sprawy. Dane są przykładowe i służą wyłącznie zilustrowaniu toku ustalenia.

```
CHRONOLOGIA ZDARZEŃ                          USTALENIE RACHUNKU
1. wykonanie usługi, brak oznaczonego        zobowiązanie bezterminowe (art. 455 KC):
   terminu zapłaty                            wymagalność zależy od wezwania
2. nadanie wezwania do zapłaty z terminem    wezwanie wyznacza początek okresu
   7 dni                                      niezwłocznego
3. dojście wezwania do dłużnika              od tego dnia liczy się okres niezwłoczny
4. upływ okresu niezwłocznego                po upływie: dłużnik w opóźnieniu
5. pierwszy dzień po upływie okresu           DZIEŃ POCZĄTKOWY ODSETEK za opóźnienie
   niezwłocznego                              (art. 481 § 1 KC)
6. wniesienie pozwu                          granica przedawnienia liczona wstecz
                                              od zdarzenia przerywającego bieg
7. dzień zapłaty (lub „do dnia zapłaty")     DZIEŃ KOŃCOWY naliczania
```

Wniosek z chronologii jest następujący: dzień początkowy odsetek nie przypada na dzień wykonania usługi ani na dzień nadania wezwania, lecz na pierwszy dzień po upływie okresu niezwłocznego liczonego od dojścia wezwania do dłużnika. Przyjęcie dnia wcześniejszego jest błędem prowadzącym do oddalenia żądania odsetkowego w części, a przyjęcie dnia późniejszego — utratą odsetek za okres pominięty. Referent Sprawozdawca ustala każde ze zdarzeń dokumentem sprawy i wyznacza dzień początkowy jako dzień po upływie okresu niezwłocznego.

### 3.8. Ujęcie reguł czynności — rozdział 3

Datę początkową odsetek za opóźnienie wyznacza pierwszy dzień opóźnienia, to jest dzień następujący po dniu wymagalności niespełnionego świadczenia. Przy świadczeniu z oznaczonym terminem opóźnienie biegnie od upływu terminu bez odrębnego wezwania o odsetki (III CKN 548/00). Przy zobowiązaniu bezterminowym wymagalność zależy od wezwania do zapłaty i upływu okresu niezwłocznego (art. 455 KC), a termin z wezwania nie wiąże w sposób bezwzględny co do chwili opóźnienia (I CSK 243/18). Przy odszkodowaniu i zadośćuczynieniu datę wyznacza się z uwzględnieniem stanu wiedzy dłużnika o rozmiarze świadczenia (I CSK 243/10). Podstawa żądania jest dwuskładnikowa: przepis oraz zdarzenie uruchamiające bieg. Okres naliczania ogranicza przedawnienie roszczenia o odsetki jako świadczenie okresowe (art. 118 KC; III CZP 42/04). Datę dobiera się najwcześniejszą możliwą do obrony, nie sięgając poza granicę przedawnienia.

---

## 4. Rachunek narzędziem systemu i odniesienie stawek do źródła z datą

### 4.1. Zakaz oszacowania; wymóg rachunku narzędziem

Wartości liczbowe odsetek ustala się wyłącznie narzędziem rachunkowym systemu. Oszacowanie, rachunek odręczny albo przybliżenie są niedopuszczalne, ponieważ odsetki nalicza się dzień po dniu według stawki obowiązującej w każdym podokresie, a stawka zmienia się w czasie wraz ze stopą referencyjną Narodowego Banku Polskiego. Rachunek prowadzony inaczej niż narzędziem systemu jest obarczony ryzykiem błędu, którego nie da się usunąć na etapie orzekania, ponieważ sąd bada zgodność żądania odsetkowego z okresami obowiązywania poszczególnych stawek.

Narzędzie rachunkowe systemu przyjmuje na wejściu: kwotę należności głównej albo skapitalizowanej sumy odsetek, dzień początkowy naliczania, dzień końcowy naliczania (albo oznaczenie „do dnia zapłaty" dla odsetek biegnących nadal), rodzaj odsetek oraz — dla odsetek umownych — stawkę wynikającą z czynności prawnej. Na wyjściu narzędzie zwraca kwotę odsetek za wskazany okres z rozbiciem na podokresy odpowiadające zmianom stawki. Referent Sprawozdawca kontroluje, czy wejścia odpowiadają ustaleniom rachunku odsetek co do rodzaju, daty i stawki, i przyjmuje wynik narzędzia jako wielkość rachunku.

### 4.2. Podokresy naliczania i zmienność stopy referencyjnej

Odsetki nalicza się metodą podokresów. Cały okres od daty początkowej do daty końcowej dzieli się na podokresy odpowiadające okresom, w których obowiązywała jednakowa stawka odsetek. Dla każdego podokresu narzędzie liczy odsetki według stawki obowiązującej w tym podokresie, a wynik sumuje. Zmiana stopy referencyjnej Narodowego Banku Polskiego w trakcie okresu naliczania powoduje powstanie nowego podokresu; zmiana liczby punktów procentowych doliczanych do stopy, dokonana zmianą przepisu, również powoduje powstanie nowego podokresu.

Metoda podokresów jest jedynym poprawnym sposobem naliczenia odsetek za okres, w którym stawka się zmieniała. Przyjęcie jednej stawki dla całego okresu — na przykład stawki z dnia wnoszenia pisma zastosowanej wstecz do całego okresu — zawyża albo zaniża odsetki i naraża żądanie na zarzut. Narzędzie rachunkowe systemu stosuje metodę podokresów samoczynnie, pod warunkiem że otrzyma poprawne daty graniczne i poprawny rodzaj odsetek.

### 4.3. Odniesienie stawek do źródła z datą

Każda stawka odsetek użyta w rachunku musi być odniesiona do źródła z datą. Źródłem stawki jest przepis określający sposób jej wyliczenia oraz obwieszczenie właściwego organu ogłaszające jej wartość na oznaczony okres.

Dla odsetek ustawowych i odsetek ustawowych za opóźnienie źródłem jest art. 359 § 2 oraz art. 481 § 2 KC, które określają stawkę jako sumę stopy referencyjnej Narodowego Banku Polskiego i stałej liczby punktów procentowych; wartość wynikową ogłasza obwieszczenie Ministra Sprawiedliwości. Dla odsetek maksymalnych źródłem jest art. 359 § 2¹ oraz art. 481 § 2¹ KC, które określają granicę jako dwukrotność odpowiednio odsetek ustawowych albo odsetek ustawowych za opóźnienie. Dla odsetek za opóźnienie w transakcjach handlowych źródłem jest ustawa z dnia 8 marca 2013 r. oraz obwieszczenie ministra właściwego do spraw gospodarki ogłaszające wysokość tych odsetek na dane półrocze.

Zasada odniesienia do źródła z datą oznacza, że w Referacie odnotowuje się nie samą liczbę procentową, lecz liczbę wraz ze wskazaniem przepisu i obwieszczenia, z których wynika, oraz okresu jej obowiązywania. Stawka bez daty jest stawką niesprawdzalną; przy zmienności stopy referencyjnej ta sama liczba procentowa może być prawidłowa dla jednego okresu i błędna dla innego.

### 4.4. Przykład odniesienia stawki do źródła z datą

Przykład dotyczy odsetek ustawowych za opóźnienie w transakcjach handlowych i ma wyłącznie charakter ilustracji sposobu odniesienia stawki do źródła z datą; nie jest stawką bieżącą i nie może być stosowany do okresów innych niż wskazany. Dla okresu od dnia 1 lipca 2023 r. do dnia 31 grudnia 2023 r. wysokość odsetek ustawowych za opóźnienie w transakcjach handlowych — ogłoszona obwieszczeniem Ministra Rozwoju i Technologii z dnia 29 czerwca 2023 r. (M.P. 2023 poz. 626) — wynosiła 16,75% w stosunku rocznym dla transakcji, w których dłużnikiem nie był podmiot publiczny będący podmiotem leczniczym, oraz 14,75% w stosunku rocznym dla transakcji, w których dłużnikiem był podmiot publiczny będący podmiotem leczniczym. Wartości te wynikają z sumy stopy referencyjnej Narodowego Banku Polskiego obowiązującej w oznaczonym dniu oraz — odpowiednio — dziesięciu albo ośmiu punktów procentowych.

Ilustracja pokazuje, jak zapis stawki w Referacie ma wyglądać: liczba procentowa, okres jej obowiązywania, obwieszczenie z datą i miejscem publikacji oraz przepis, z którego wynika sposób jej wyliczenia. Ten sam zapis stosuje się do odsetek ustawowych za opóźnienie z art. 481 KC oraz do odsetek maksymalnych. Wartość bieżącą stawki dla okresu rozliczanego w konkretnej sprawie ustala się zawsze z aktualnego obwieszczenia obowiązującego w tym okresie, a nie z wartości przykładowej przytoczonej wyżej.

### 4.5. Rachunek odsetek skapitalizowanych

Rachunek odsetek skapitalizowanych przebiega dwuetapowo. Najpierw narzędzie rachunkowe systemu liczy odsetki od należności głównej za okres zamknięty — od daty początkowej do dnia kapitalizacji — metodą podokresów, i sumuje je w jedną kwotę. Ta kwota jest sumą skapitalizowaną. Następnie, jeżeli zachodzi podstawa z art. 482 § 1 KC, od sumy skapitalizowanej nalicza się odsetki za opóźnienie od dnia wytoczenia powództwa o nie.

Przy kapitalizacji zachowuje się spójność między sumą skapitalizowaną a dalszym biegiem odsetek od należności głównej. Odsetki od należności głównej za okres po dniu kapitalizacji biegną nadal, aż do dnia zapłaty; nie wolno ich pominąć wskutek kapitalizacji odsetek za okres wcześniejszy. Rachunek obejmuje zatem trzy wielkości: sumę skapitalizowaną odsetek za okres do dnia kapitalizacji, odsetki od tej sumy od dnia wytoczenia powództwa oraz odsetki od należności głównej za okres od dnia następującego po dniu kapitalizacji do dnia zapłaty. Narzędzie prowadzi każdą z tych wielkości odrębnie, a Referent Sprawozdawca kontroluje ich wzajemną spójność.

### 4.6. Zaliczanie zapłaty częściowej na odsetki i sposób liczenia dni

Gdy dłużnik spełnił świadczenie w części, sposób zarachowania zapłaty ma wpływ na dalszy rachunek odsetek. Zgodnie z art. 451 § 1 zdanie drugie KC to, co przypada na poczet danego długu, wierzyciel może zaliczyć przede wszystkim na związane z tym długiem zaległe należności uboczne oraz na zalegające świadczenia główne. Odsetki są zaległą należnością uboczną w rozumieniu tego przepisu. Wynika stąd, że zapłatę częściową zalicza się w pierwszej kolejności na zaległe odsetki i koszty, a dopiero pozostałą część — na należność główną. Reguła ta działa na korzyść Operatora: dopóki zapłata częściowa nie pokryje zaległych odsetek, należność główna nie ulega obniżeniu, a od niepomniejszonej należności głównej biegną dalsze odsetki za opóźnienie.

Dla rachunku odsetek przy zapłacie częściowej Referent Sprawozdawca ustala dzień zapłaty częściowej i jej kwotę, zalicza ją najpierw na odsetki zaległe do dnia zapłaty, następnie — w części pozostałej — na należność główną, i od tak ustalonej, obniżonej należności głównej nalicza odsetki za okres po dniu zapłaty częściowej. Pominięcie kolejności zarachowania i zaliczenie zapłaty częściowej wprost na należność główną zaniża odsetki i działa na niekorzyść Operatora.

Sposób liczenia dni jest jednolity: odsetki nalicza się za rzeczywistą liczbę dni opóźnienia w każdym podokresie, przy przyjęciu roku jako podstawy przeliczenia stawki rocznej na należność za dany podokres. Dzień początkowy naliczania wlicza się do okresu opóźnienia, a dzień zapłaty — zależnie od przyjętej konwencji rachunku — wyznacza koniec okresu naliczania. Narzędzie rachunkowe systemu stosuje przyjętą konwencję jednolicie dla wszystkich podokresów, co wyklucza rozbieżności wynikające z niejednolitego liczenia dni granicznych. Referent Sprawozdawca kontroluje, czy daty graniczne podokresów są przekazane narzędziu bez luk i bez nakładania się okresów.

### 4.7. Ujęcie reguł czynności — rozdział 4

Wartości odsetek ustala się wyłącznie narzędziem rachunkowym systemu, nie oszacowaniem. Odsetki liczy się metodą podokresów odpowiadających zmianom stawki wynikającym ze zmian stopy referencyjnej Narodowego Banku Polskiego lub zmian przepisu. Każdą stawkę odnosi się do źródła z datą: przepisu określającego sposób jej wyliczenia i obwieszczenia ogłaszającego jej wartość na oznaczony okres. Stawkę bieżącą dla rozliczanego okresu ustala się z aktualnego obwieszczenia, a wartość przykładowa służy wyłącznie do pokazania sposobu zapisu. Rachunek odsetek skapitalizowanych obejmuje sumę skapitalizowaną, odsetki od niej od dnia wytoczenia powództwa oraz odsetki od należności głównej za okres po dniu kapitalizacji, prowadzone odrębnie i spójnie.

---

## 5. Sformułowanie żądania odsetkowego

### 5.1. Żądanie odsetkowe jako odrębny człon żądania pisma

Żądanie odsetkowe jest odrębnym członem żądania pozwu lub wniosku i podlega osobnemu sformułowaniu w petitum obok żądania zapłaty należności głównej. Sformułowanie żądania odsetkowego przekłada ustalenia rachunku odsetek na treść, którą sąd może uwzględnić w sentencji bez modyfikacji. Wynikowość czynności realizuje się właśnie tutaj: każdy element rachunku — rodzaj odsetek, wysokość, dzień początkowy i dzień końcowy — musi znaleźć odzwierciedlenie w treści żądania. Element rachunku, który nie został przeniesiony do żądania, jest elementem utraconym, ponieważ sąd orzeka w granicach żądania.

Żądanie odsetkowe zawiera cztery składniki: oznaczenie kwoty, od której nalicza się odsetki; oznaczenie rodzaju odsetek; oznaczenie dnia początkowego; oznaczenie dnia końcowego albo wskazanie, że odsetki biegną do dnia zapłaty. Brak któregokolwiek składnika czyni żądanie niepełnym i naraża je na oddalenie w części albo na potraktowanie odsetek jako nieobjętych żądaniem.

### 5.2. Oznaczenie rodzaju odsetek w żądaniu

Rodzaj odsetek oznacza się w żądaniu w sposób nazwany, zgodny z podstawą prawną ustaloną w rachunku. Przy odsetkach ustawowych za opóźnienie żądanie wskazuje „odsetki ustawowe za opóźnienie"; przy odsetkach za opóźnienie w transakcjach handlowych — „odsetki ustawowe za opóźnienie w transakcjach handlowych"; przy odsetkach umownych — odsetki w oznaczonej stawce, nie wyższej niż maksymalna, z zastrzeżeniem że w razie przekroczenia granicy żąda się odsetek maksymalnych. Nazwa rodzaju odsetek w żądaniu musi odpowiadać nazwie przyjętej w przepisie stanowiącym podstawę; użycie nazwy niewłaściwej — na przykład żądanie „odsetek ustawowych" tam, gdzie chodzi o odsetki ustawowe za opóźnienie — prowadzi do zasądzenia odsetek według niższej stawki kapitałowej i działa na niekorzyść Operatora.

Rozróżnienie „odsetek ustawowych" i „odsetek ustawowych za opóźnienie" w treści żądania jest rozróżnieniem o skutku pieniężnym. Odsetki ustawowe w rozumieniu art. 359 § 2 KC są niższe niż odsetki ustawowe za opóźnienie w rozumieniu art. 481 § 2 KC. Żądanie sformułowane jako „odsetki ustawowe" bez dodania „za opóźnienie" naraża Operatora na zasądzenie odsetek według stawki kapitałowej mimo że przysługiwały odsetki za opóźnienie. Sformułowanie rodzaju odsetek jest zatem czynnością wymagającą ścisłości terminologicznej.

### 5.3. Oznaczenie kwoty, od której nalicza się odsetki

Kwotę, od której nalicza się odsetki, oznacza się jednoznacznie. Przy odsetkach od należności głównej jest to kwota należności głównej albo jej oznaczona część. Przy odsetkach od sumy skapitalizowanej jest to kwota skapitalizowana, wskazana jako osobna suma z oznaczeniem, że jest to skapitalizowana kwota odsetek. Gdy odsetki nalicza się od kilku kwot cząstkowych o różnych datach wymagalności — na przykład od kolejnych rat albo od kolejnych faktur — żądanie oznacza każdą kwotę cząstkową wraz z przypisanym jej dniem początkowym odsetek. Zbiorcze oznaczenie odsetek „od całości" bez rozbicia na kwoty cząstkowe i przypisane im daty prowadzi do niejasności żądania, którą sąd rozstrzygnie na niekorzyść strony żądającej.

### 5.4. Oznaczenie dnia początkowego i dnia końcowego

Dzień początkowy oznacza się datą dzienną, wyznaczoną zgodnie z ustaleniami rozdziału 3. Przy świadczeniu z oznaczonym terminem jest to dzień następujący po upływie terminu; przy zobowiązaniu bezterminowym — dzień następujący po upływie okresu niezwłocznego liczonego od wezwania. Dzień końcowy oznacza się datą dzienną, gdy okres naliczania jest zamknięty, albo formułą „do dnia zapłaty", gdy odsetki biegną nadal do chwili spełnienia świadczenia.

Formuła „do dnia zapłaty" jest korzystna dla Operatora, ponieważ obejmuje żądaniem odsetki narastające także po dniu wniesienia pisma, aż do rzeczywistej zapłaty. Jej użycie wymaga jednak, aby dzień początkowy był oznaczony precyzyjnie; formuła otwarta na końcu nie zwalnia z precyzji na początku. Gdy część odsetek została skapitalizowana na oznaczony dzień, żądanie rozdziela okresy: odsetki skapitalizowane za okres do dnia kapitalizacji jako osobna suma oraz odsetki od należności głównej „od dnia następującego po dniu kapitalizacji do dnia zapłaty".

### 5.5. Związanie sądu granicami żądania odsetkowego

Sąd orzeka w granicach żądania i nie może zasądzić odsetek za okres wcześniejszy ani według stawki wyższej niż objęte żądaniem (art. 321 § 1 KPC). Reguła związania granicami żądania działa na niekorzyść strony, która sformułowała żądanie odsetkowe zbyt wąsko: jeżeli żądano odsetek od daty późniejszej niż uzasadniona, sąd nie uzupełni żądania o okres wcześniejszy, choćby odsetki za ten okres rzeczywiście przysługiwały. Konsekwencją Zasady nadrzędnej jest zatem takie sformułowanie żądania, które obejmuje najwcześniejszą uzasadnioną datę początkową; żądanie zaniżone co do daty zamyka drogę do odsetek za okres pominięty.

Reguła związania działa również w kierunku przeciwnym: żądanie zawyżone co do daty albo co do stawki nie zostanie uwzględnione w części nieuzasadnionej i w tej części zostanie oddalone. Oddalenie części odsetkowej żądania jest przegraną w tej części, z konsekwencjami w zakresie kosztów procesu. Sformułowanie żądania odsetkowego wymaga więc trafienia w datę i stawkę uzasadnioną — nie wcześniejszą i nie późniejszą, nie wyższą i nie niższą niż wynika to z rachunku odsetek.

### 5.6. Przeniesienie ustaleń rachunku do żądania — kontrola spójności

Przed zamknięciem czynności Referent Sprawozdawca porównuje treść żądania odsetkowego z ustaleniami rachunku odsetek. Kontrola spójności obejmuje cztery zestawienia: rodzaj odsetek w żądaniu wobec rodzaju ustalonego w rachunku; kwotę, od której nalicza się odsetki, w żądaniu wobec kwoty w rachunku; dzień początkowy w żądaniu wobec dnia ustalonego z wymagalności; dzień końcowy albo formułę „do dnia zapłaty" w żądaniu wobec ustalenia rachunku co do dalszego biegu odsetek. Rozbieżność w którymkolwiek zestawieniu jest błędem przeniesienia, który usuwa się przed zamknięciem czynności. Wynikowość rachunku odsetek polega na tym, że żądanie i rachunek są zgodne co do każdego z czterech składników.

### 5.7. Wzorce sformułowania żądania odsetkowego

Poniższe wzorce pokazują sposób ujęcia żądania odsetkowego w petitum dla trzech układów. Kwoty i daty są przykładowe; wzorce ilustrują rozmieszczenie czterech składników — kwoty, rodzaju, dnia początkowego i dnia końcowego.

Układ pierwszy — odsetki od jednej należności głównej, biegnące nadal. „(...) zasądzenie od pozwanego na rzecz powoda kwoty [kwota] zł wraz z odsetkami ustawowymi za opóźnienie liczonymi od dnia [data początkowa] do dnia zapłaty." Składniki: kwota należności głównej, rodzaj — odsetki ustawowe za opóźnienie, dzień początkowy — data, dzień końcowy — formuła otwarta „do dnia zapłaty".

Układ drugi — kwoty cząstkowe o różnych datach wymagalności. „(...) zasądzenie od pozwanego na rzecz powoda kwoty [suma] zł, na którą składają się: kwota [A] zł z odsetkami ustawowymi za opóźnienie od dnia [data A] do dnia zapłaty oraz kwota [B] zł z odsetkami ustawowymi za opóźnienie od dnia [data B] do dnia zapłaty." Każdej kwocie cząstkowej przypisano odrębny dzień początkowy, zgodnie z odrębną datą wymagalności.

Układ trzeci — odsetki skapitalizowane jako osobne roszczenie. „(...) zasądzenie od pozwanego na rzecz powoda kwoty [należność główna] zł z odsetkami ustawowymi za opóźnienie od dnia [data] do dnia zapłaty oraz kwoty [suma skapitalizowana] zł tytułem skapitalizowanych odsetek za okres od dnia [data początkowa] do dnia [dzień kapitalizacji] wraz z odsetkami ustawowymi za opóźnienie od tej kwoty od dnia wniesienia pozwu do dnia zapłaty." Suma skapitalizowana jest wskazana jako osobne roszczenie, a odsetki od niej biegną od dnia wniesienia pozwu zgodnie z art. 482 § 1 KC.

Wzorce te pokazują, że treść żądania odsetkowego jest bezpośrednim przełożeniem rachunku odsetek. Każdy składnik wzorca odpowiada ustaleniu rachunku; brak odzwierciedlenia któregokolwiek ustalenia w treści żądania jest utratą odpowiadającej mu części odsetek.

### 5.8. Ujęcie reguł czynności — rozdział 5

Żądanie odsetkowe jest odrębnym członem żądania pisma i zawiera cztery składniki: kwotę, rodzaj odsetek, dzień początkowy oraz dzień końcowy albo formułę „do dnia zapłaty". Rodzaj odsetek oznacza się nazwą zgodną z podstawą prawną; rozróżnienie „odsetek ustawowych" i „odsetek ustawowych za opóźnienie" ma skutek pieniężny. Kwoty cząstkowe o różnych datach wymagalności oznacza się osobno z przypisanymi datami. Sąd jest związany granicami żądania odsetkowego (art. 321 § 1 KPC): żądanie zaniżone co do daty zamyka drogę do odsetek za okres pominięty, a żądanie zawyżone zostaje oddalone w części nieuzasadnionej. Przed zamknięciem czynności porównuje się żądanie z rachunkiem co do rodzaju, kwoty, dnia początkowego i dnia końcowego.

---

## 6. Kontrola „Terminy i koszty"

### 6.1. Zakres kontroli

Poprawność rachunku odsetek weryfikuje kontrola obligatoryjna „Terminy i koszty", jedna z kontroli obligatoryjnych oznaczonych numerami od 0 do 9. Kontrola ta bada rachunek odsetek w powiązaniu z ustaleniami terminowymi sprawy oraz z ustaleniami kosztowymi, ponieważ odsetki są składnikiem kosztów sprawy, a ich data początkowa zależy od ustaleń dotyczących wymagalności i wezwań. Kontrola obejmuje pięć zagadnień: rodzaj odsetek, wysokość i jej odniesienie do źródła z datą, datę początkową naliczania, okres naliczania wobec granicy przedawnienia oraz spójność żądania odsetkowego z rachunkiem.

### 6.2. Zagadnienia kontroli

Zagadnienie rodzaju. Kontrola sprawdza, czy rodzaj odsetek przyjęty w rachunku odpowiada stanowi faktycznemu i prawnemu wierzytelności oraz czy — gdy przyjęto rodzaj korzystniejszy, na przykład odsetki w transakcjach handlowych — spełnione są jego przesłanki i czy są one wykazane materiałem sprawy. Przyjęcie rodzaju korzystniejszego bez wykazanych przesłanek jest zastrzeżeniem kontroli.

Zagadnienie wysokości. Kontrola sprawdza, czy każda stawka użyta w rachunku jest odniesiona do źródła z datą — do przepisu i obwieszczenia obowiązującego w okresie naliczania — oraz czy przy odsetkach umownych nie przekroczono granicy odsetek maksymalnych w żadnym podokresie.

Zagadnienie daty początkowej. Kontrola sprawdza, czy dzień początkowy odsetek został wyznaczony z wymagalności świadczenia zgodnie z regułami rozdziału 3, a przy zobowiązaniu bezterminowym — czy w materiale sprawy znajduje się wezwanie do zapłaty i dowód jego dojścia do dłużnika, uzasadniające przyjętą datę.

Zagadnienie okresu naliczania. Kontrola sprawdza, czy okres naliczania nie sięga wstecz poza granicę przedawnienia roszczenia o odsetki jako świadczenie okresowe oraz czy dzień końcowy albo formuła „do dnia zapłaty" są zgodne z ustaleniem co do dalszego biegu odsetek.

Zagadnienie spójności. Kontrola sprawdza, czy żądanie odsetkowe w piśmie odpowiada rachunkowi co do rodzaju, kwoty, dnia początkowego i dnia końcowego, oraz czy skapitalizowane odsetki wykazano jako osobne roszczenie wchodzące do wartości przedmiotu sporu i do podstawy opłaty.

### 6.3. Wynik kontroli

Kontrola „Terminy i koszty" kończy się jednym z trzech ustaleń. Zgodność potwierdzona — gdy wszystkie pięć zagadnień nie budzi zastrzeżeń; rachunek odsetek wchodzi wówczas do dalszej pracy nad sprawą. Zastrzeżenie — gdy co najmniej jedno zagadnienie budzi wątpliwość dającą się usunąć uzupełnieniem materiału albo poprawą rachunku; czynność wraca do Referenta Sprawozdawcy w celu usunięcia zastrzeżenia. Wstrzymanie — gdy stwierdzono błąd, którego nie da się usunąć bez zmiany ustaleń rodzaju, daty albo wysokości; rachunek odsetek nie może wówczas zasilić żądania pisma do czasu usunięcia błędu.

Kontrola nie zastępuje czynności rachunku odsetek ani jej nie powtarza; sprawdza jej wynik pod kątem pięciu zagadnień i przypisuje mu jedno z trzech ustaleń. Ustalenie kontroli odnotowuje się w Rejestrze Sprawy. Zgodność potwierdzona nie może być przyjęta w sposób pozorny; brak wykazania którejkolwiek przesłanki rodzaju albo brak odniesienia stawki do źródła z datą wyklucza ustalenie zgodności.

### 6.4. Ujęcie reguł czynności — rozdział 6

Kontrola obligatoryjna „Terminy i koszty" weryfikuje rachunek odsetek w pięciu zagadnieniach: rodzaj i jego przesłanki, wysokość odniesiona do źródła z datą i granica maksymalna, data początkowa oparta na wymagalności i wezwaniu, okres naliczania wobec granicy przedawnienia oraz spójność żądania z rachunkiem. Kontrola kończy się ustaleniem zgodności potwierdzonej, zastrzeżenia albo wstrzymania; ustalenie odnotowuje się w Rejestrze Sprawy. Zgodność potwierdzona nie może być pozorna — brak wykazania przesłanki rodzaju albo brak odniesienia stawki do źródła z datą wyklucza jej stwierdzenie.

---

## 7. Katalog typowych błędów rachunku odsetek ze skutkiem procesowym

### 7.1. Błąd rodzaju: żądanie odsetek ustawowych zamiast odsetek ustawowych za opóźnienie

Opis. Żądanie sformułowane jako „odsetki ustawowe" w sytuacji, w której przysługiwały odsetki ustawowe za opóźnienie, albo zaniechanie sięgnięcia po odsetki w transakcjach handlowych mimo spełnionych przesłanek. Skutek procesowy. Zasądzenie odsetek według niższej stawki kapitałowej w miejsce wyższej stawki za opóźnienie, a w przypadku transakcji handlowych — zasądzenie odsetek z art. 481 KC w miejsce wyższych odsetek ustawowych za opóźnienie w transakcjach handlowych. Różnica stawki jest korzyścią bezpowrotnie utraconą wskutek związania sądu granicami żądania (art. 321 § 1 KPC). Zapobieganie. Ustalenie rodzaju odsetek w rachunku i przeniesienie nazwy rodzaju do żądania w brzmieniu zgodnym z podstawą prawną.

### 7.2. Błąd rodzaju odwrotny: żądanie odsetek w transakcjach handlowych bez wykazanych przesłanek

Opis. Przyjęcie odsetek za opóźnienie w transakcjach handlowych mimo że wierzytelność nie wynika z transakcji handlowej w rozumieniu ustawy albo mimo niewykazania przesłanek naliczania. Skutek procesowy. Oddalenie żądania w części dotyczącej nadwyżki ponad odsetki z art. 481 KC, z konsekwencjami w zakresie kosztów procesu; korzyść pozorna obraca się w częściową przegraną. Zapobieganie. Wykazanie, że wierzytelność wynika z transakcji handlowej, oraz wykazanie przesłanek naliczania przed przyjęciem tego rodzaju odsetek; przy braku wykazania — przyjęcie odsetek z art. 481 KC.

### 7.3. Błąd daty początkowej: naliczenie od dnia powstania zobowiązania bezterminowego

Opis. Wyznaczenie dnia początkowego odsetek na dzień powstania zobowiązania bezterminowego albo na dzień wystawienia dokumentu, z pominięciem wymogu wezwania do zapłaty i upływu okresu niezwłocznego (art. 455 KC). Skutek procesowy. Oddalenie żądania odsetkowego za okres od przyjętej daty do dnia rzeczywistej wymagalności; sąd zasądzi odsetki dopiero od dnia opóźnienia liczonego od wezwania. Odsetki za okres nadwyżkowy upadają. Zapobieganie. Ustalenie dnia dojścia wezwania i upływu okresu niezwłocznego oraz wyznaczenie dnia początkowego na dzień następujący po tym upływie; przy świadczeniu z oznaczonym terminem — na dzień po upływie terminu.

### 7.4. Błąd daty początkowej odwrotny: zaniżenie daty przez przyjęcie dnia wyrokowania

Opis. Wyznaczenie dnia początkowego odsetek od odszkodowania albo zadośćuczynienia na dzień wyrokowania mimo że rozmiar świadczenia był dłużnikowi znany wcześniej, na przykład z wezwania zawierającego uzasadnienie wysokości. Skutek procesowy. Utrata odsetek za okres od wcześniejszej uzasadnionej daty do dnia wyrokowania; wskutek związania granicami żądania sąd nie zasądzi odsetek za okres, którego żądanie nie objęło. Zapobieganie. Dobór daty najwcześniejszej dającej się obronić stanem wiedzy dłużnika o rozmiarze świadczenia, zgodnie z wyrokiem Sądu Najwyższego z dnia 18 lutego 2011 r. (I CSK 243/10).

### 7.5. Błąd wysokości: stawka bez odniesienia do źródła z datą albo jedna stawka dla całego okresu

Opis. Przyjęcie jednej stawki dla całego okresu naliczania mimo że stopa referencyjna Narodowego Banku Polskiego zmieniała się w tym okresie, albo użycie stawki bez wskazania źródła i okresu jej obowiązywania. Skutek procesowy. Zawyżenie albo zaniżenie odsetek; w części zawyżonej żądanie zostaje oddalone, a nieścisłość rachunku podważa wiarygodność całego żądania odsetkowego. Zapobieganie. Rachunek narzędziem systemu metodą podokresów oraz odniesienie każdej stawki do przepisu i obwieszczenia obowiązującego w danym podokresie.

### 7.6. Błąd granicy: żądanie odsetek umownych ponad granicę odsetek maksymalnych

Opis. Żądanie odsetek umownych w stawce przekraczającej wysokość odsetek maksymalnych obowiązującą w okresie naliczania (art. 359 § 2¹ oraz art. 481 § 2¹ KC). Skutek procesowy. Zasądzenie odsetek jedynie do wysokości granicy maksymalnej; nadwyżka nie zostaje uwzględniona, a żądanie w części ponad granicę zostaje oddalone. Zapobieganie. Porównanie stawki umownej z aktualną wysokością odsetek maksymalnych w każdym podokresie i wprowadzenie do żądania stawki niższej z tych dwóch, z zastrzeżeniem żądania odsetek maksymalnych na wypadek przekroczenia granicy.

### 7.7. Błąd anatocyzmu: naliczenie odsetek od odsetek przed dniem wytoczenia powództwa

Opis. Naliczenie odsetek od zaległych odsetek za okres wcześniejszy niż dzień wytoczenia powództwa o te odsetki, mimo braku zgody stron na doliczenie zaległych odsetek do dłużnej sumy po powstaniu zaległości (art. 482 § 1 KC). Skutek procesowy. Oddalenie żądania odsetek od odsetek w części dotyczącej okresu przed dniem wytoczenia powództwa; żądanie w tej części nie ma podstawy. Zapobieganie. Naliczanie odsetek od sumy skapitalizowanej najwcześniej od dnia wytoczenia powództwa o nie, zgodnie z uchwałą Sądu Najwyższego z dnia 18 maja 1994 r. (III CZP 70/94) oraz wyrokiem z dnia 25 października 2002 r. (IV CKN 1430/00), chyba że wykazano zgodę stron na doliczenie zaległych odsetek do dłużnej sumy.

### 7.8. Błąd przedawnienia: naliczenie odsetek za okres przedawniony

Opis. Naliczenie odsetek za opóźnienie za okres sięgający wstecz poza granicę przedawnienia roszczenia o odsetki jako świadczenie okresowe (art. 118 KC). Skutek procesowy. Oddalenie żądania odsetkowego w części objętej przedawnieniem, gdy dłużnik podniesie zarzut przedawnienia; odsetki za okres przedawniony upadają mimo że rachunkowo były prawidłowe. Zapobieganie. Ustalenie granicy przedawnienia liczonej od zdarzenia przerywającego bieg przedawnienia i ograniczenie okresu naliczania do okresu nieprzedawnionego, zgodnie z uchwałą składu siedmiu sędziów Sądu Najwyższego z dnia 26 stycznia 2005 r. (III CZP 42/04).

### 7.9. Błąd spójności: rozbieżność żądania z rachunkiem

Opis. Żądanie odsetkowe w piśmie niezgodne z ustaleniami rachunku co do rodzaju, kwoty, dnia początkowego albo dnia końcowego; pominięcie kwot cząstkowych o różnych datach wymagalności; niewykazanie skapitalizowanych odsetek jako osobnego roszczenia. Skutek procesowy. Częściowe oddalenie żądania, niejasność żądania rozstrzygana na niekorzyść strony żądającej albo zaniżenie wartości przedmiotu sporu i opłaty przy pominięciu skapitalizowanych odsetek. Zapobieganie. Porównanie żądania z rachunkiem co do czterech składników przed zamknięciem czynności oraz wykazanie skapitalizowanych odsetek jako osobnej sumy.

### 7.10. Błąd narzędzia: rachunek oszacowaniem zamiast narzędziem systemu

Opis. Ustalenie kwoty odsetek oszacowaniem, rachunkiem odręcznym albo przybliżeniem, z pominięciem narzędzia rachunkowego systemu. Skutek procesowy. Ryzyko błędu rachunkowego niewykrywalnego przed orzekaniem; rozbieżność między kwotą żądaną a kwotą wynikającą z prawidłowego naliczenia, prowadząca do częściowego oddalenia albo do konieczności korekty żądania w toku sprawy. Zapobieganie. Ustalanie wszystkich wartości liczbowych wyłącznie narzędziem rachunkowym systemu, z kontrolą zgodności wejść narzędzia z ustaleniami rachunku odsetek.

### 7.11. Ujęcie reguł czynności — rozdział 7

Typowe błędy rachunku odsetek dzielą się na błędy rodzaju (zaniżenie stawki albo przyjęcie rodzaju bez przesłanek), błędy daty początkowej (naliczenie zbyt wczesne przy zobowiązaniu bezterminowym albo zaniżenie daty przez przyjęcie dnia wyrokowania), błędy wysokości (stawka bez źródła z datą albo jedna stawka dla całego okresu), błąd granicy maksymalnej, błąd anatocyzmu, błąd przedawnienia, błąd spójności żądania z rachunkiem oraz błąd narzędzia. Każdy z nich prowadzi do częściowego oddalenia żądania albo do utraty odsetek wskutek związania sądu granicami żądania (art. 321 § 1 KPC). Wspólnym zabezpieczeniem jest ustalenie rodzaju, wysokości i daty w rachunku, odniesienie stawek do źródła z datą, obliczenie narzędziem systemu i przeniesienie ustaleń do żądania w sposób spójny — zgodnie z Zasadą nadrzędną, która nakazuje korzyść uzasadnioną, a nie korzyść pozorną.

---

*Danaco Core CRS v3.0*
*© 2025–2026 Danaco Holding Group Sp. z o.o. Wszelkie prawa zastrzeżone — LICENCJA, Dariusz Naharnowicz*

---
_Nota techniczna (poza treścią opracowania): objętość pliku — 65 252 znaków ze spacjami._
