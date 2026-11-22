// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
export const meta = {
  name: 'audyt-indeksacji-ekancelaria',
  description: 'Audyt przyczyn niezindeksowania e-kancelaria.app w Google + projekt poprawek, z weryfikacja adwersaryjna',
  phases: [
    { title: 'Rozpoznanie', detail: '8 niezaleznych wymiarow audytu na zywej witrynie i zrodlach' },
    { title: 'Weryfikacja', detail: '3 weryfikatorow zbiorczych, kazdy naklada trzy obiekcje na caly swoj pakiet ustalen' },
    { title: 'Synteza', detail: 'ranking poprawek wedlug wplywu na 32 niezindeksowane strony' },
  ],
}

const KONTEKST = `
KONTEKST (fakty ustalone, nie podwazaj ich bez dowodu):
- Witryna: https://e-kancelaria.app — Next.js 16.2.3 standalone, uslugа e-kancelaria.service na serwerze danaco-web (137.74.41.149), za nginx (vhost /etc/nginx/sites-available/e-kancelaria). Build z 29.07.2026, katalog /srv/e-kancelaria/current (odczyt przez: ssh ubuntu@10.66.0.3 'sudo cat ...').
- Backend API: https://api.e-kancelaria.app (Cloudflare Worker) — poprawnie zablokowany (robots Disallow: /, X-Robots-Tag noindex).
- Zrodla (MIGAWKA z 15.07.2026, tylko do odczytu, moze nie odpowiadac produkcji): /srv/danaco/wzorzec-ekancelaria/e-kancelaria (Next.js App Router, src/app/**).
- Wyniki mojego crawla: /tmp/claude-1000/-home-ubuntu/70321fe7-5637-4859-8c8a-6856bbd347e8/scratchpad/seo/
  urls.txt (165 URL z sitemap), wynik.json (crawl tych 165), poza.json (9 tras spoza sitemapy),
  routes-manifest.json, prerender-manifest.json (181 tras prerenderowanych), s0..s3.xml, index.xml.

STAN W GOOGLE SEARCH CONSOLE (dane z 28.08.2026, wlasnosc sc-domain:e-kancelaria.app):
- Zindeksowano: 156. Nie zindeksowano: 32, w 5 przyczynach:
  * "Strona zeskanowana, ale jeszcze nie zindeksowana" — 23 strony (weryfikacja NIEPOWODZENIE: start 12.07.2026, porazka 22.08.2026)
  * "Strona zawiera przekierowanie" — 4
  * "Strona wykluczona za pomoca tagu noindex" — 2
  * "Nie znaleziono (404)" — 1
  * "Strona wykryta – obecnie niezindeksowana" — 2
- Znane przyklady z listy 23 (data ostatniego skanowania):
  /_next/static/chunks/02wctg67ohe_y.js?dpl=dpl_9RkiGziuPcAeb6MR2Fq2wo5Wfp2k (19.08)
  /_next/static/chunks/0tppnsgjrc38e.js?dpl=dpl_EEC49jjHkXjEr7U8CNvpR7cyYhCo (19.08)
  /favicon.ico?favicon.0x3dzn~oxb6tn.ico?dpl=dpl_9RkiGziuPcAeb6MR2Fq2wo5Wfp2k (18.08)
  /_next/static/chunks/0tppnsgjrc38e.js?dpl=dpl_E6XPCEgwxbzHFoVpgcmKDFl2hEHy (11.07)
  /_next/static/chunks/0uvf.x6fyecdw.js?dpl=dpl_9RkiGziuPcAeb6MR2Fq2wo5Wfp2k (10.07)
  /rozwod/katowice (05.07), /prawo-pracy/warszawa (01.07), /porady/alimenty-jak-uzyskac (28.06),
  /porady/rozwod-krok-po-kroku (27.06), /spadki/poznan (26.06)
- Parametr ?dpl= to pozostalosc po hostingu Vercel (witryna zostala z niego przeniesiona 29.07-01.08.2026). Te pliki nadal zwracaja 200 z naglowkiem X-Robots-Tag: noindex, nofollow.
- Nieistniejacy chunk zwraca poprawne 404 (brak miekkiego 404 na zasobach).

USTALENIA MOJEGO CRAWLA (potwierdzone):
- Wszystkie 165 URL z sitemapy: HTTP 200, kanoniczny samoodnoszacy sie, brak noindex, unikalne title i description, dokladnie jeden H1.
- Struktura: 105 stron miasto x kategoria (7 kategorii x 15 miast: rozwod, alimenty, windykacja, spadki, prawo-pracy, nakaz-zaplaty, pisma-procesowe), 15 stron /miasta/*, 12 /porady/*, 5 /precedensy/*, reszta statyczna.
- Podobienstwo tresci (Jaccard na 8-gramach) miedzy 105 stronami miejskimi: srednio 32,8%, maksymalnie 57,3% (/rozwod/gdansk vs /rozwod/gdynia). Zadna para powyzej 70%. Mediana 1287 slow.
- W buildzie sa, ale BRAK ich w sitemapie: /porady/e-sad-elektroniczny-nakaz-zaplaty, /porady/egzekucja-komornicza-w-pigulce, /porady/upadlosc-konsumencka, /promocje, /mapa-strony (ta ma noindex), /zaloguj.
- /sitemap.xml zwraca 404 (robots.txt wskazuje /sitemap-index.xml oraz /sitemap/0..3.xml — te dzialaja, 200).
- lastmod w sitemapie jest generowany dynamicznie (rowny chwili zadania).
- /_global-error zwraca HTTP 500. /wynik/<dowolny-id> zwraca 200 (robots.txt ma Disallow: /wynik/). /panel zwraca 307. /zaloguj jest index,follow. /zgloszenie ma noindex,nofollow.
- Przekierowania: www -> apex 301, http -> https 301, koncowy ukosnik -> 308. Wszystkie poprawne.

ZASADY:
- Audyt WYLACZNIE do odczytu. Nie zmieniaj zadnego pliku, nie restartuj uslug, nie edytuj konfiguracji.
- Kazde ustalenie musi miec dowod: konkretne polecenie i jego wynik, albo cytat z pliku ze sciezka i numerem linii.
- Nie powtarzaj ustalen z powyzszej listy jako wlasnych odkryc. Szukaj tego, czego tam nie ma.
- Odrzucaj rady ogolnikowe w rodzaju "popraw tresc". Kazda poprawka ma byc konkretna: plik, zmiana, oczekiwany skutek.
- Rozrozniaj: czy dana rzecz REALNIE blokuje indeksacje, czy jest tylko szumem w raporcie GSC.
`

const SCHEMAT_USTALEN = {
  type: 'object',
  required: ['ustalenia'],
  properties: {
    ustalenia: {
      type: 'array',
      items: {
        type: 'object',
        required: ['tytul', 'opis', 'dowod', 'waga', 'poprawka', 'ryzyko_wdrozenia', 'wymaga_przebudowy'],
        properties: {
          tytul: { type: 'string' },
          opis: { type: 'string' },
          dowod: { type: 'string', description: 'polecenie i wynik, albo plik:linia z cytatem' },
          waga: { type: 'string', enum: ['blokujaca', 'istotna', 'drobna', 'szum'] },
          ile_stron: { type: 'string', description: 'ilu z 32 niezindeksowanych stron dotyczy, liczba lub szacunek' },
          poprawka: { type: 'string', description: 'konkretna zmiana: plik, tresc, skutek' },
          ryzyko_wdrozenia: { type: 'string', enum: ['brak', 'niskie', 'srednie', 'wysokie'] },
          wymaga_przebudowy: { type: 'boolean', description: 'czy wymaga npm run build Next.js, czy wystarczy nginx/robots.txt' },
        },
      },
    },
  },
}

const SCHEMAT_WERDYKTOW = {
  type: 'object',
  required: ['werdykty'],
  properties: {
    werdykty: {
      type: 'array',
      items: {
        type: 'object',
        required: ['tytul', 'podtrzymane', 'uzasadnienie', 'korekta_wagi'],
        properties: {
          tytul: { type: 'string', description: 'doslowny tytul ustalenia, ktore oceniasz' },
          podtrzymane: { type: 'boolean' },
          uzasadnienie: { type: 'string', description: 'co sprawdziles i z jakim wynikiem, przy ktorej obiekcji ustalenie padlo lub sie obronilo' },
          korekta_wagi: { type: 'string', enum: ['blokujaca', 'istotna', 'drobna', 'szum', 'bez_zmiany'] },
          poprawka_skorygowana: { type: 'string', description: 'jesli poprawka wymaga zmiany, podaj wlasciwa wersje' },
        },
      },
    },
  },
}

const WYMIARY = [
  {
    klucz: 'zasoby-parametry',
    prompt: `Zbadaj marnowanie budzetu indeksowania na zasobach statycznych i wariantach URL z parametrami.
Pytania: skad Google ma URL-e z ?dpl= (sprawdz, czy cokolwiek w obecnym HTML lub naglowkach nadal je emituje — przeszukaj wyrenderowany HTML kilku stron i pliki buildu); czy URL /favicon.ico?favicon.0x3dzn~oxb6tn.ico?dpl=... da sie odtworzyc z obecnego kodu (podwojny znak zapytania — skad); jakie inne warianty parametrow witryna akceptuje z kodem 200 (przetestuj ?utm_source=, ?fbclid=, ?ref=, ?page=, losowy parametr — czy powstaja duplikaty bez przekierowania i czy kanoniczny je obcina); czy nginx lub Next ustawia naglowek Link rel=canonical na zasobach.
Oceniny osobno: ktore z tych zjawisk realnie szkodza, a ktore sa tylko szumem w raporcie. Zaproponuj najbezpieczniejsza poprawke pamietajac, ze blokowanie /_next/static/ w robots.txt jest SZKODLIWE (Google nie wyrenderuje strony).`,
  },
  {
    klucz: 'mapa-witryny',
    prompt: `Zbadaj mape witryny. Przeczytaj generator w migawce zrodel (src/app/sitemap.ts oraz src/app/sitemap-index.xml, ewentualne generateSitemaps) i porownaj z tym, co realnie serwuje produkcja.
Pytania: dlaczego 3 strony /porady/* i /promocje sa w buildzie, a nie ma ich w sitemapie — czy lista jest wpisana recznie, czy generowana ze zbioru danych, i gdzie jest rozjazd; czy dynamiczny lastmod (rowny chwili zadania) obniza zaufanie Google i jak go zastapic wartoscia stabilna; czy podzial na 4 segmenty przy 165 URL ma sens (limit Google to 50 000); czy brak /sitemap.xml (404) szkodzi, skoro robots.txt wskazuje sitemap-index.xml; czy priority i changefreq sa ustawione i czy Google je ignoruje; czy sitemapy sa zgloszone poprawnie (sprawdz naglowki, kodowanie, format dat W3C).
Podaj konkretna liste URL, ktorych brakuje, i miejsce w kodzie do poprawy.`,
  },
  {
    klucz: 'strony-miejskie',
    prompt: `Zbadaj 105 stron miasto x kategoria (np. /rozwod/katowice, /spadki/poznan, /prawo-pracy/warszawa) — to wlasnie one wystepuja na liscie 23 niezindeksowanych.
Przeczytaj generator w migawce zrodel (src/app/[topic] lub odpowiedni katalog dynamiczny) i pobierz kilka stron z produkcji.
Pytania: jaka czesc tresci jest szablonem, a jaka jest naprawde lokalna (policz — wytnij powtarzalne bloki i zmierz, ile zostaje unikalnego tekstu na strone); czy jest tam cokolwiek, czego uzytkownik nie znajdzie na stronie kategorii bez miasta (adresy sadow, wlasciwosc miejscowa, lokalne stawki, terminy) — jesli nie, to sa strony przelotowe (doorway pages) w rozumieniu wytycznych Google i Google slusznie ich nie indeksuje; ile jest linkow wewnetrznych do kazdej z nich i z jakiej glebokosci klikniec; czy maja dane strukturalne wskazujace na obszar obslugi.
Rozstrzygnij uczciwie: czy poprawka ma polegac na wzbogaceniu tresci, na ograniczeniu liczby tych stron, czy na wycofaniu ich z indeksu. Podaj, co konkretnie dodac, zeby strona miasta byla warta indeksacji.`,
  },
  {
    klucz: 'porady-precedensy',
    prompt: `Zbadaj tresc merytoryczna: 12 stron /porady/* i 5 stron /precedensy/*. Na liscie niezindeksowanych sa /porady/alimenty-jak-uzyskac i /porady/rozwod-krok-po-kroku.
To tresc prawna, czyli w ocenie Google kategoria YMYL (pieniadze albo zycie) — wymagania co do wiarygodnosci sa podwyzszone.
Pytania: czy strony maja autora z nazwiskiem i kwalifikacjami, date publikacji i aktualizacji, zrodla przepisow z odnosnikami, dane strukturalne Article z polem author; czy /precedensy/* (5511-5775 znakow) niosa wlasna analize, czy tylko streszczenie orzeczenia dostepne w kazdym serwisie prawnym; jak wypada objetosc i glebokosc na tle tego, co dla tych fraz jest w wynikach wyszukiwania; czy jest zastrzezenie, ze to nie porada prawna, i czy nie podkopuje ono wiarygodnosci; czy tresc jest w HTML od serwera, czy dorabiana skryptem po stronie klienta.
Podaj konkretnie, czego brakuje na stronie, zeby przeszla prog indeksacji tresci prawnej.`,
  },
  {
    klucz: 'kody-i-przekierowania',
    prompt: `Zbadaj kody odpowiedzi i przekierowania — to zrodlo trzech przyczyn z raportu: "przekierowanie" (4 strony), "404" (1 strona), "noindex" (2 strony).
Ustal, ktore konkretnie URL-e moga za nimi stac. Sprawdz na produkcji: /_global-error (zwraca 500 — czy Googlebot moze go odnalezc i czy jest gdziekolwiek podlinkowany), /wynik/<losowy-id> (zwraca 200 mimo nieistniejacej sprawy — miekki 404), /panel (307 — dokad i czy w petli), /zaloguj (index,follow — czy strona logowania powinna byc w indeksie), /mapa-strony (noindex — czy slusznie), /zgloszenie (noindex,nofollow — czy slusznie, to glowna strona konwersji), /potwierdz-email, /wypisz, /przyklad-analizy.
Sprawdz tez lancuchy przekierowan: czy gdzies wystepuja dwa skoki (np. http://www -> https://www -> https://apex), bo Google raportuje je jako "strona zawiera przekierowanie"; czy w HTML sa linki wewnetrzne prowadzace do wersji z koncowym ukosnikiem albo do www (przeszukaj wyrenderowany HTML kilkunastu stron pod katem href do wariantow, ktore przekierowuja).
Podaj liste URL-i wraz z przypuszczalnym przyporzadkowaniem do przyczyn z raportu i poprawka dla kazdego.`,
  },
  {
    klucz: 'dane-strukturalne',
    prompt: `Zbadaj dane strukturalne i metadane. Pobierz po jednej stronie z kazdego typu (glowna, kategoria x miasto, /miasta/*, /porady/*, /precedensy/*, /cennik, /uslugi, /o-nas, /kontakt) i wyciagnij wszystkie bloki application/ld+json.
Pytania: czy JSON-LD jest skladniowo poprawny i czy typy sa wlasciwe (Organization, LegalService, FAQPage, Article, BreadcrumbList, Product/Offer przy cenniku); czy deklarowane dane zgadzaja sie z trescia widoczna na stronie (Google karze rozjazd — np. FAQPage bez widocznego FAQ, oceny bez zrodla); czy sa okruszki (breadcrumbs) i czy odpowiadaja strukturze URL; czy Organization ma komplet danych firmy (nazwa, NIP/KRS, adres, kontakt) — przy uslugach prawnych to sygnal wiarygodnosci; czy Open Graph i tytuly nie sa ucinane; czy jest deklaracja jezyka i czy nie ma zbednego hreflang (produkt tylko dla Polski).
Zglos wylacznie rzeczy, ktore realnie wplywaja na wyglad w wynikach albo na ocene wiarygodnosci.`,
  },
  {
    klucz: 'linkowanie-wewnetrzne',
    prompt: `Zbadaj linkowanie wewnetrzne i strony osierocone. Pobierz wyrenderowany HTML wszystkich 165 URL z pliku urls.txt (pisz wlasny skrypt, rownolegle, z rozsadnym limitem) i zbuduj graf linkow wewnetrznych.
Policz dla kazdej strony: ile stron do niej linkuje, jaka jest najkrotsza sciezka klikniec od strony glownej, jakie sa teksty odsylaczy.
Wskaz: strony osierocone (zero linkow przychodzacych) — to najsilniejszy sygnal dla "zeskanowana, ale nie zindeksowana"; strony na glebokosci 4 klikniec i dalej; strony miejskie i porady z listy niezindeksowanych (/rozwod/katowice, /prawo-pracy/warszawa, /spadki/poznan, /porady/alimenty-jak-uzyskac, /porady/rozwod-krok-po-kroku) — ile linkow prowadzi do kazdej z nich i skad; czy menu i stopka linkuja do wszystkiego, czy tylko do czesci; czy jest strona /mapa-strony i czy ma noindex, mimo ze mialaby rozprowadzac ruch.
Podaj konkretny plan przelinkowania: gdzie dodac odsylacze i do czego.`,
  },
  {
    klucz: 'renderowanie-wydajnosc',
    prompt: `Zbadaj renderowanie i wydajnosc — dwa czynniki, ktore realnie opozniaja indeksacje.
Pytania: czy glowna tresc jest w HTML od serwera, czy dorabiana po stronie klienta (porownaj tekst z curl bez wykonywania skryptow z tym, co widac w przegladarce — sprawdz kilka typow stron, zwlaszcza miejskie i porady); ile wazy pierwsze zadanie i ile jest zasobow blokujacych; jaki jest czas do pierwszego bajtu na produkcji (zmierz seria zapytan, osobno strona prerenderowana i dynamiczna); czy nginx podaje kompresje (br/gzip) na HTML i czy naglowki pamieci podrecznej sa sensowne; czy hero-bg.jpg (314 KB) jest optymalizowany i czy blokuje wyswietlenie; czy sa przekierowania lub zadania do api.e-kancelaria.app blokujace pierwsze wyswietlenie.
Podaj tylko te ustalenia, ktore mozna powiazac z indeksacja albo z Core Web Vitals, z liczbami.`,
  },
]

log('Audyt indeksacji e-kancelaria.app — 8 wymiarow, weryfikacja adwersaryjna')

const rozpoznanie = await parallel(
  WYMIARY.map((w) => () =>
    agent(`${KONTEKST}\n\nTWOJ WYMIAR AUDYTU: ${w.klucz}\n\n${w.prompt}`, {
      label: `audyt:${w.klucz}`,
      phase: 'Rozpoznanie',
      schema: SCHEMAT_USTALEN,
    })
  )
)

const wgWymiaru = {}
WYMIARY.forEach((w, i) => {
  const r = rozpoznanie[i]
  wgWymiaru[w.klucz] = ((r && r.ustalenia) || []).map((u) => ({ ...u, wymiar: w.klucz }))
})
const zgloszone = Object.values(wgWymiaru).flat()
log(`Rozpoznanie zamkniete: ${zgloszone.length} ustalen w ${WYMIARY.length} wymiarach`)

const OBIEKCJE = `Nalozy na KAZDE ustalenie trzy niezalezne obiekcje i dopiero potem wydaj werdykt:
1. DOWOD — powtorz samodzielnie polecenie lub odczytaj wskazany plik. Jesli dowodu nie da sie potwierdzic, ustalenie upada.
2. REALNY WPLYW — czy po tej poprawce Google zachowa sie inaczej? Jesli zachowalby sie tak samo, to szum w raporcie, nie usterka. Oznacz waga "szum".
3. SZKODA — czy proponowana poprawka nie zepsuje czegos: renderowania, wydajnosci, pozycji juz zindeksowanych 156 stron, wygody uzytkownika. Jesli szkoda przewyzsza zysk, ustalenie upada.
Pracuj adwersaryjnie — staraj sie kazde ustalenie OBALIC. Masz dostep do zywej witryny i zrodel; sprawdzaj, nie zgaduj. Ustalenie, ktore po sprawdzeniu sie broni, podtrzymaj i w razie potrzeby skoryguj mu wage albo poprawke.
Zwroc werdykt dla KAZDEGO ustalenia z listy, uzywajac jego doslownego tytulu.`

const PAKIETY = [
  { nazwa: 'technika-indeksowania', wymiary: ['zasoby-parametry', 'mapa-witryny', 'kody-i-przekierowania'] },
  { nazwa: 'tresc-i-wiarygodnosc', wymiary: ['strony-miejskie', 'porady-precedensy', 'dane-strukturalne'] },
  { nazwa: 'struktura-i-wydajnosc', wymiary: ['linkowanie-wewnetrzne', 'renderowanie-wydajnosc'] },
]

const werdykty = await parallel(
  PAKIETY.map((p) => () => {
    const lista = p.wymiary.flatMap((k) => wgWymiaru[k] || [])
    if (!lista.length) return Promise.resolve({ werdykty: [] })
    return agent(
      `${KONTEKST}\n\nJESTES WERYFIKATOREM ADWERSARYJNYM pakietu "${p.nazwa}" (wymiary: ${p.wymiary.join(', ')}).\n\nUSTALENIA DO SPRAWDZENIA (${lista.length}):\n${JSON.stringify(lista, null, 1)}\n\n${OBIEKCJE}`,
      { label: `weryfikacja:${p.nazwa}`, phase: 'Weryfikacja', schema: SCHEMAT_WERDYKTOW, effort: 'high' }
    )
  })
)

const werdyktWg = {}
werdykty.filter(Boolean).forEach((w) => ((w && w.werdykty) || []).forEach((v) => { werdyktWg[v.tytul] = v }))

const ocenione = zgloszone.map((u) => {
  const v = werdyktWg[u.tytul]
  return {
    ...u,
    przetrwalo: v ? v.podtrzymane : false,
    werdykt: v ? v.uzasadnienie : 'brak werdyktu — weryfikator nie odniosl sie do tego ustalenia',
    waga: v && v.korekta_wagi && v.korekta_wagi !== 'bez_zmiany' ? v.korekta_wagi : u.waga,
    poprawka: (v && v.poprawka_skorygowana) || u.poprawka,
  }
})
const potwierdzone = ocenione.filter((u) => u.przetrwalo && u.waga !== 'szum')
const odrzucone = ocenione.filter((u) => !u.przetrwalo || u.waga === 'szum')
log(`Ustalen zgloszonych: ${zgloszone.length}; potwierdzonych: ${potwierdzone.length}; odrzuconych lub uznanych za szum: ${odrzucone.length}`)

phase('Synteza')
const synteza = await agent(
  `${KONTEKST}\n\nPOTWIERDZONE USTALENIA (przeszly weryfikacje adwersaryjna):\n${JSON.stringify(potwierdzone, null, 1)}\n\nUSTALENIA ODRZUCONE lub uznane za szum (dla twojej wiedzy — nie wracaj do nich, chyba ze odrzucenie bylo bledne):\n${JSON.stringify(odrzucone.map((u) => ({ tytul: u.tytul, werdykt: u.werdykt })), null, 1)}\n\nZADANIE: zbuduj plan poprawek dla Operatora.
Wymagania:
1. Uporzadkuj poprawki wedlug realnego wplywu na 32 niezindeksowane strony — najpierw to, co odblokuje najwiecej stron najmniejszym kosztem.
2. Rozdziel wyraznie dwie grupy: (A) poprawki mozliwe BEZ przebudowy Next.js — czyli tylko nginx, robots.txt w katalogu public, konfiguracja uslugi; (B) poprawki wymagajace przebudowy aplikacji ze zrodel. To rozroznienie jest kluczowe, bo na serwerze NIE MA repozytorium zrodel produkcyjnych — jest tylko migawka z 15.07, a produkcja zostala zbudowana 29.07.
3. Przy kazdej poprawce podaj: czego dotyczy plik lub miejsce, na czym polega zmiana, ilu stron dotyczy, ryzyko, oraz jak sprawdzic skutek.
4. Osobno wypisz to, czego NIE NALEZY robic — poprawki pozornie oczywiste, ktore zaszkodza (np. blokowanie /_next/ w robots.txt).
5. Osobno wypisz, czego nie da sie rozstrzygnac bez danych, ktorych nie mam — i dokladnie jakich danych brakuje (np. pelna lista 23 URL-i z eksportu Search Console).
6. Uczciwie zaznacz, ktore z 32 stron prawdopodobnie NIE POWINNY byc indeksowane i najlepsza decyzja jest zostawic je w spokoju.
Pisz po polsku, rzeczowo, bez ozdobnikow. Nie wymyslaj nazw wlasnych ani kodow.`,
  { label: 'synteza:plan-poprawek', phase: 'Synteza', effort: 'high' }
)

return { zgloszonych: zgloszone.length, potwierdzonych: potwierdzone.length, ustalenia: potwierdzone, plan: synteza }
