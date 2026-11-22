<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Przebudowa serwera danaco-web — plan prac i ustalenia

Dokument roboczy. Stan na 11.09.2026. Poza repozytoriami, do skasowania po zakończeniu prac.

---

# PRZEBIEG PRAC — jedno okno, usługi zatrzymane

Operator zgodził się na przestój do jednego dnia. Znika wymóg ciągłości pracy, a wraz z nim wszystkie obejścia: kopiowanie obok zamiast przenoszenia, dowiązania ratujące sesję, rozbicie na etapy bez przestoju. **Przenosimy wprost, uruchamiamy na końcu.**

## Punkt przekazania

Sesja robocza działa na koncie `ubuntu`. Polecenie zmieniające nazwę tego konta zabije ją w trakcie wykonywania. Dlatego prace dzielą się na dwie części:

| Część | Wykonywana z |
|---|---|
| E0–E5 | sesja bieżąca, konto `ubuntu` |
| **przekazanie** | Operator otwiera sesję jako `danaco-root` |
| E6–E8 | sesja `danaco-root` |

Konsola szeregowa OVH pozostaje otwarta przez cały czas jako droga awaryjna. Nie zamykać jej, dopóki logowanie jako `danaco-users` nie zostanie potwierdzone.

---

## E0 — Kopia przed dotknięciem czegokolwiek

| # | Czynność | Kontrola |
|---|---|---|
| 0.1 | `git bundle create` dla `e-kancelaria` (231 commitów), `danaco-lex-pl` (9), `budowa/witryna` (63) — razem 303 | `git bundle verify` każdego pliku |
| 0.2 | `tar` katalogów `/etc/nginx`, `/etc/systemd/system`, `/etc/letsencrypt`, `/root/.sekrety`, `/srv/danaco/.sekrety` | archiwum rozpakowuje się bez błędu |
| 0.3 | Pobranie obu archiwów na stację Operatora | pliki widoczne po stronie Operatora |

Bez tego kroku nie zaczynamy. Migawki OVH są wyłączone, repozytoria nie mają adresów zdalnych — 303 commity istnieją w jednym egzemplarzu.

## E1 — Zatrzymanie

| # | Czynność |
|---|---|
| 1.1 | `systemctl stop` — `e-kancelaria`, `danaco-lex-witryna`, `ekancelaria-most`, `ekancelaria-most-przepisy`, `ekancelaria-most-instytucje` |
| 1.2 | `docker compose down` w `envs/core` |
| 1.3 | `systemctl stop nginx` |
| 1.4 | Kontrola: `systemctl is-active` wszystkich → `inactive`; `docker ps` → pusto |

Od tej chwili obie witryny i chmura nie odpowiadają. Stan zamierzony.

## E2 — Nowe drzewo i przeniesienie

Przenoszenie przez `mv`, nie kopiowanie. Na tym samym dysku to zmiana nazwy — sekundy, bez podwojenia miejsca.

| # | Czynność | Kontrola |
|---|---|---|
| 2.1 | Utworzenie drzewa według sekcji „Drzewo docelowe", właściciele i prawa | `stat -c '%A %U:%G %n'` zgodne z tabelą |
| 2.2 | `mv /srv/danaco/e-kancelaria/{aplikacja,infrastruktura,worker,skrypty,budowa,.git,.gitignore,CLAUDE.md}` → `/danaco-users/repozytorium/e-kancelaria/` | `git rev-parse HEAD` równe wartości sprzed przeniesienia; `git status --porcelain` pusty |
| 2.3 | `mv` całego `danaco-lex-pl` bez `serwis/` → `/danaco-users/repozytorium/danaco-lex/`, z zachowaniem `budowa/witryna/.git` | `rev-parse HEAD` obu repozytoriów; `rev-list --count HEAD` witryny → 63 |
| 2.4 | `mv /srv/danaco/e-kancelaria/serwis` → `/produkcja/e-kancelaria/`, zmiana nazw: `releases`→`wydania`, `current`→`biezace`, `prev`→`poprzednie`, `most*`→`mosty/` | struktura zgodna z drzewem; dowiązania wskazują istniejące katalogi |
| 2.5 | `mv /srv/danaco/danaco-lex-pl/serwis` → `/produkcja/danaco-lex/`, te same zmiany nazw | jw. |
| 2.6 | `mv /srv/danaco/envs/core` → `/produkcja/cloud-danaco-core/` | `docker-compose.yml` na miejscu |
| 2.7 | `mv /opt/danaco/przegladarki` → `/programs/przegladarka`; `mv /opt/danaco/most-konsoli` → `/mcp/narzedzia/most-konsoli` | pliki na miejscu, prawa wykonywania zachowane |
| 2.8 | `mv /home/ubuntu` → `/danaco-users` wraz z `.claude`, `.npm`, `.config`, `.ssh`, `.local`, `.claude.json`, `.bashrc`, `.profile` | `ls -la /danaco-users` kompletne |
| 2.9 | `mv` sekretów: `/root/.sekrety/ovh.ini` i `/srv/danaco/.sekrety/ovh-api.conf` → `/danaco-root/.api/` | prawa `600`, katalog `700` |
| 2.10 | Przemontowanie `sdb`: wpis w `/etc/fstab` na `/produkcja`, `umount /srv/danaco`, `mount -a` | `df -hT /produkcja` pokazuje `sdb`; `/srv/danaco` nie istnieje |

## E3 — Przepisanie ścieżek

Podstawa: sekcja „Mapa powiązań". **Mapę odtworzyć bezpośrednio przed tym etapem** — repozytorium zmienia się poza sesją.

| # | Obszar | Liczba miejsc |
|---|---|---|
| 3.1 | jednostki systemd w `/etc` | 5 plików, 18 odwołań |
| 3.2 | vhost `e-kancelaria` w `/etc/nginx` | 3 odwołania |
| 3.3 | pliki odnowienia certbota — **3, nie 5** | `dns_ovh_credentials` |
| 3.4 | `docker-compose.yml` | 1 linia |
| 3.5 | `/etc/environment` — `PLAYWRIGHT_BROWSERS_PATH` | 1 |
| 3.6 | dowiązania w `/usr/local/bin` — `chrome`, `chrome-headless-shell`, `wdroz-ekancelaria`, `wdroz-lex` | 4 |
| 3.7 | skrypty, kod, dokumentacja w repozytoriach | 42 pliki |
| 3.8 | klucze ze ścieżkami w plikach środowiskowych mostów | 4 |
| 3.9 | Kontrola: `grep -rlE '/srv/danaco\|/home/ubuntu\|/opt/danaco'` po `/etc` i repozytoriach → **pusto** |

## E4 — Konta

| # | Czynność | Kontrola |
|---|---|---|
| 4.1 | `useradd -m -d /danaco-root -s /bin/bash -G sudo danaco-root` | `getent passwd danaco-root` |
| 4.2 | Klucz publiczny Operatora do `/danaco-root/.ssh/authorized_keys`, prawa `700` i `600` | **logowanie kluczem sprawdzone z drugiej strony** |
| 4.3 | Właściciel `/kosz` i grupa `/danaco-root/.api` → `danaco-root` | `ls` jako `ubuntu` → odmowa |
| 4.4 | `cloud.cfg`: `default_user: name: danaco-users` | wpis zmieniony |
| 4.5 | `/etc/sudoers.d/90-cloud-init-users` przepisany na `danaco-users` | `visudo -c` bez błędu |

**Krok 4.2 jest bramką.** Dopóki logowanie jako `danaco-root` nie zadziała, nie przechodzimy dalej — inaczej zmiana nazwy konta odetnie dostęp do serwera.

## E5 — Mechanizmy

| # | Czynność |
|---|---|
| 5.1 | `gitignore/` w obu repozytoriach, prawa `1770 danaco-users`, wewnątrz `.no_remove/` jako `root`, `chattr +i` |
| 5.2 | Skrypt czyszczący i timer w `.no_remove/`, retencja 7 dni, pominięcie samego siebie |
| 5.3 | `/kosz` `700 danaco-root`, skrypt `do-kosza`, retencja 30 dni, wyjątki: `node_modules`, `.next`, `dist`, `__pycache__` |
| 5.4 | Obwoluta `rm` w katalogu wystawianym przez `env.PATH` w `settings.json` — **nie w `/usr/local/bin`**, bo `secure_path` skierowałby tam `sudo rm` i 149 skryptów opiekuna pakietów |
| 5.5 | Dozorca — timer przenoszący do `gitignore/` pliki nieśledzone i spoza zamkniętej listy, po dobie od modyfikacji |
| 5.6 | Timer kontroli rozmiaru kosza — zgłasza, nie kasuje |

## PRZEKAZANIE

Operator otwiera sesję jako `danaco-root`. Konsola OVH pozostaje otwarta.

## E6 — Zmiana nazwy konta

Wykonywane **wyłącznie z sesji `danaco-root`**.

| # | Czynność | Kontrola |
|---|---|---|
| 6.1 | Zerwanie sesji konta `ubuntu`: `loginctl terminate-user ubuntu` | `ps -u ubuntu` pusto |
| 6.2 | `usermod -l danaco-users ubuntu` oraz `groupmod -n danaco-users ubuntu` | UID pozostaje **1000**, więc własność plików przechodzi sama — bez `chown` na dziesiątkach tysięcy pozycji |
| 6.3 | `usermod -d /danaco-users danaco-users` | `getent passwd danaco-users` wskazuje nowy katalog |
| 6.4 | Usunięcie `danaco-users` z grupy `docker` | `id danaco-users` bez `docker` |
| 6.5 | `chown root:root /etc/systemd/system/*.service` | żaden plik jednostki nie należy do konta roboczego |
| 6.6 | **Sprawdzenie logowania jako `danaco-users`** | dopiero po tym można zamknąć konsolę OVH |

## E7 — Uruchomienie

| # | Czynność | Kontrola |
|---|---|---|
| 7.1 | `systemctl daemon-reload`, `nginx -t` | bez błędu |
| 7.2 | Start: nginx, obie witryny, trzy mosty, kontenery | `systemctl is-active` → 5× `active`, `docker ps` → 3 |
| 7.3 | Kontrola ruchu | `e-kancelaria.app` 200, `danaco-lex.pl` 200, `cloud.danaco-core.pl` 302 |
| 7.4 | Kontrola mostów | porty 3100, 3200, 3400 odpowiadają |
| 7.5 | Kontrola certyfikatów | `certbot renew --cert-name X --dry-run` dla 3 certyfikatów OVH |

## E8 — Domknięcie

| # | Czynność |
|---|---|
| 8.1 | Usunięcie pustego `/srv/danaco`, zamknięcie `/srv`, `/var/tmp`, `/var/crash` na zapis |
| 8.2 | Wdrożenie obu witryn z bieżącego stanu repozytoriów — produkcja jest 30 plików źródłowych w tyle |
| 8.3 | Tagi wydań, scalenie gałęzi `zmiana/dokonczenie-prac-20260910` |
| 8.4 | Włączenie migawek OVH |

---

## Co odpadło wobec wersji wcześniejszej

| Obejście | Powód, dla którego już niepotrzebne |
|---|---|
| `cp -a` obok i późniejsze usuwanie starego drzewa | `mv` na tym samym dysku to zmiana nazwy — sekundy, bez podwojenia miejsca |
| dowiązanie `/home/ubuntu` → `/danaco-users` ratujące sesję | sesja może zginąć, usługi i tak stoją |
| rozbicie na etapy bez przestoju | wszystko mieści się w jednym oknie |
| `usermod` z konsoli, bo odmawia przy procesach | sesje zrywamy świadomie w kroku 6.1 |

---

# MAPA POWIĄZAŃ — co trzeba przepisać

Inwentaryzacja z 11.09, godz. 09:30. **Stan zmienny** — o 07:37 inna sesja wprowadziła trzy commity w `e-kancelaria`. Wykaz należy odtworzyć bezpośrednio przed etapem 2.

## A. Jednostki systemd zainstalowane — 5 plików, 18 odwołań

| Jednostka | Odwołań |
|---|---|
| `ekancelaria-most.service` | 4 |
| `ekancelaria-most-przepisy.service` | 4 |
| `ekancelaria-most-instytucje.service` | 4 |
| `danaco-lex-witryna.service` | 4 |
| `e-kancelaria.service` | 2 |

Odwołania: `WorkingDirectory`, `ExecStart`, `EnvironmentFile`, `ReadWritePaths` na `dzienniki`.

`danaco-statystyki-ekancelaria` — **usunięta 11.09 o 07:37** wraz ze skryptem i procedurą. Nie ma jej już w `/etc`.

## B. Nginx — 1 plik

`/etc/nginx/sites-available/e-kancelaria` — 3 odwołania do `infrastruktura/statyczne`.

## C. Certbot — 2 ścieżki

| Ścieżka | Występuje w |
|---|---|
| `/root/.sekrety/ovh.ini` | 3 pliki odnowienia (dns-ovh) |
| `/var/www/acme` | 1 plik odnowienia (webroot) |

## D. Docker — 1 linia

`envs/core/docker-compose.yml:46` — montowanie `cloud/data` do kontenera.

## E. Dowiązania — 6

| Dowiązanie | Cel |
|---|---|
| `serwis/current` ×2 | katalog wydania |
| `/usr/local/bin/wdroz-ekancelaria` | skrypt w repozytorium |
| `/usr/local/bin/wdroz-lex` | skrypt w repozytorium |
| `/usr/local/bin/chrome` | przeglądarka w `/opt/danaco` |
| `/usr/local/bin/chrome-headless-shell` | jw. |

## F. Skrypty, kod i dokumentacja — 42 pliki

Najwięcej odwołań: `infrastruktura/skrypty/wdroz.sh` (24), `PROCEDURA-WDROZENIA.md` (17), `PROWADZENIE-ekancelaria.md` (7), `danaco-lex-pl/budowa/wdroz.sh` (7).

Kod aplikacji: `statystyki.ts`, `statystyki.test.ts`, `uslugi-ai.ts`, `rozmowa-kontrakt.ts` — po jednym odwołaniu.

Jednostki wzorcowe w repozytoriach: 8 plików, każdy z 2–5 odwołaniami.

## G. Pliki środowiskowe — 4 klucze ze ścieżkami

```
LEX_DZIENNIKI_AI=…/serwis/dzienniki/uslugi-ai
MOST_DZIENNIK=…/serwis/dzienniki/most.log
MOST_DZIENNIK=…/serwis/dzienniki/most-przepisy.log
MOST_DZIENNIK=…/serwis/dzienniki/most-instytucje.log
```

## H. Wydania produkcyjne — ścieżki wypieczone, ale nieszkodliwe

W `current/.next/required-server-files.json` i w jednym fragmencie serwera wypieczona jest ścieżka **`/srv/danaco/e-kancelaria/budowa/e-kancelaria`**.

**Ta ścieżka nie istnieje od 07.09, a witryna odpowiada 200.** To dowód empiryczny, że Next.js w trybie standalone nie korzysta z niej przy starcie — wylicza ścieżki względem położenia `server.js`.

Wniosek: przeniesienie wydania jest bezpieczne i nie wymaga przebudowy. Mimo to etap 6 przewiduje wdrożenie od nowa, bo produkcja i tak jest o 30 plików w tyle.

## I. Wnętrze repozytoriów — czysto

| Sprawdzone | Wynik |
|---|---|
| `worktrees` | brak we wszystkich trzech |
| `objects/info/alternates` | brak |
| ścieżki bezwzględne w `.git/config` | brak |
| aktywne hooki | brak |

Repozytoria przeniosą się bez żadnych poprawek wewnętrznych.

## J. Powiązania zewnętrzne — NIE ZMIENIAĆ

| Adres | Rola |
|---|---|
| `10.66.0.1:8792`, `:8793` | silnik analizy na danaco-system |
| `10.66.0.2:8015` | usługa na danaco-data |
| `https://api.e-kancelaria.app` | Worker Cloudflare, oddzwonienie z wynikiem |
| `127.0.0.1:3100` | most lokalny |

Migracja ich nie dotyczy. Zmiana któregokolwiek zrywa łańcuch analizy prawnej.

## K. Zmienne systemowe — 2 do poprawienia

```
PLAYWRIGHT_BROWSERS_PATH=/opt/danaco/przegladarki   → /programs/przegladarka
CHROME_PATH=/usr/local/bin/chrome                   → bez zmian, dowiązanie
```

## L. Do usunięcia przy okazji migracji

| Pozycja | Rozmiar | Uwaga |
|---|---|---|
| `/etc/nginx/kopie/` — 3 pliki | 20 KB | kopie vhostów z 04.09 i 07.09, wersjonowanie przez kopiowanie |
| `/etc/nginx/kopie-instytucje-20260905/` | 8 KB | jw. |
| `/etc/fail2ban/kopie/` | 8 KB | jw. |
| `/etc/nginx/sites-available/default` | 2,4 KB | wyłączony, wskazywał na usunięty `/var/www/html` |
| `/etc/nginx/sites-available/test-danaco-lex` | 1,6 KB | **decyzja** — wzorzec do podglądu czy do usunięcia |
| `__pycache__` ×2 w `danaco-lex-pl` | kilka KB | artefakty Pythona |
| `e-kancelaria/.danaco/` | 8 KB | znacznik pluginu, w `.gitignore` |

## M. Zastrzeżenie

O 07:37 inna sesja usunęła zbieracz statystyk, jego jednostkę i procedurę odtworzenia. Świadczy to, że repozytorium zmienia się poza tą sesją. **Wykaz z tej mapy trzeba odtworzyć bezpośrednio przed etapem 2** jednym poleceniem:

```bash
grep -rlE '/srv/danaco|/home/ubuntu|/opt/danaco' /etc/systemd/system /etc/nginx \
    /srv/danaco/e-kancelaria /srv/danaco/danaco-lex-pl /opt/danaco \
    --exclude-dir=node_modules --exclude-dir=.next --exclude-dir=.git --exclude-dir=releases
```

---

# DYSK PRODUKCYJNY — DRZEWO I UPRAWNIENIA

Stan docelowy po etapie 3. Na tym dysku nie ma repozytorium, źródeł ani `node_modules`.

```
/produkcja/                    755  root:root
│
├── e-kancelaria/                     750  danaco-e-kancelaria-site:danaco-e-kancelaria-site
│   ├── wydania/                      755  ekancelaria     trzy ostatnie
│   │   └── 2026-09-11-nazwa/         755  ekancelaria
│   │       ├── server.js                                  z .next/standalone
│   │       ├── .next/static/
│   │       ├── public/
│   │       └── WYDANIE               644  ekancelaria     commit, gałąź, data budowy
│   ├── biezace   → wydania/…                              obsługuje ruch
│   ├── poprzednie → wydania/…                             wycofanie o krok
│   ├── mosty/                        750  ekancelaria
│   │   ├── silnik/                                        most.py — port 3100
│   │   ├── przepisy/                                      most_przepisy.py — port 3200
│   │   └── instytucje/                                    most_instytucje.py — port 3400
│   ├── statyczne/                    755  ekancelaria     zasoby serwowane przez nginx
│   ├── statystyki/                   750  ekancelaria     dzienne.json
│   ├── dzienniki/                    750  ekancelaria     logi usługi
│   └── .env.production               600  ekancelaria     sekret wykonawczy
│
├── danaco-lex/                       750  danaco-lex:danaco-lex
│   ├── wydania/                      755  danaco-lex
│   ├── biezace   → wydania/…
│   ├── poprzednie → wydania/…
│   └── .env.production               600  danaco-lex
│
└── cloud-danaco-core/                750  root:root
    ├── dane/                         770  www-data        podmontowane do kontenera, 170 MB
    ├── docker-compose.yml            640  root
    └── .env                          600  root            hasła bazy
```

### Uzasadnienie praw

| Katalog | Prawa | Dlaczego |
|---|---|---|
| `/produkcja` | `755 root:root` | nowy produkt to decyzja świadoma |
| katalog produktu | `750` + konto usługi | `ekancelaria` nie sięgnie do `danaco-lex` i odwrotnie |
| `wydania/` | `755` | nginx musi czytać pliki statyczne |
| `statyczne/` | `755` | nginx serwuje z pominięciem aplikacji |
| `mosty/`, `statystyki/`, `dzienniki/` | `750` | wyłącznie usługa produktu |
| `.env.production` | `600` | sekret wykonawczy, czytany przez systemd |
| `cloud-danaco-core/dane` | `770 www-data` | wymaga tego kontener Nextclouda |

### Czego tu nie ma

| Nie ma | Bo |
|---|---|
| repozytorium git | źródło mieszka na dysku A |
| `node_modules`, `.next` | artefakty budowy zostają w warstwie roboczej |
| `gitignore/`, `kosz/` | to warstwa robocza |
| źródeł mostów | źródło w repozytorium `danaco-mosty`, tu tylko wdrożona kopia |

---


# USTALENIA

## 1. Zasady nadrzędne

| # | Ustalenie |
|---|---|
| 1.1 | **Serwer = zakres produktów.** `danaco-web` obsługuje `e-kancelaria.app` i `danaco-lex.pl`. Nic poza tym. |
| 1.2 | **Serwer nie wychodzi na zewnątrz** — wyjątkiem połączenia niezbędne usłudze: silnik `10.66.0.1`, baza LEX `10.66.0.2`, Worker Cloudflare. |
| 1.3 | **Praca odbywa się na serwerze**, nie na GitHubie. Tu są usługi, dane, logi i sekrety. |
| 1.4 | **Bez bieganiny między maszynami.** Żadnego przenoszenia repozytoriów ani kopii kodu z serwera na serwer. |
| 1.5 | **Podział widoczny w katalogach**, nie ukryty w `.gitignore`. |
| 1.6 | **Kod idzie do gita, dane nie.** Bazy i zbiory plików (LEX) nigdy w repozytorium. |
| 1.7 | Nazwy techniczne po angielsku (`gitignore`, `no_remove`), nazwy treści po polsku (`wydania`, `biezace`, `poprzednie`). |
| 1.8 | Przedrostki: `_nazwa` — odtwarzalne automatycznie, wolno usuwać. `.nazwa` — chronione, nie usuwać. |

## 2. Katalog `gitignore/`

```
repozytorium/<produkt>/
   gitignore/            wszystko, co nie jest częścią produktu
      .no_remove/        skrypt czyszczący i timer — właściciel root
   aplikacja/
   infrastruktura/
```

| # | Ustalenie |
|---|---|
| 2.1 | Jeden katalog o nazwie **`gitignore`**. Nazwa sama mówi modelowi, czym jest to miejsce — rozpoznaje je bez czytania dokumentacji. |
| 2.2 | **Żadnego podziału wewnątrz.** Narzucona struktura i tak nie zostałaby użyta. |
| 2.3 | Służy w obie strony: Operator wrzuca pliki dla modelu, model zostawia raporty i skrypty jednorazowe. |
| 2.4 | **Co Operator tu położy, model ma wciągnąć do repozytorium.** To materiał produktu; leży tu tylko dlatego, że Operator nie wykonuje commitów. Pozostawienie go to błąd modelu. |
| 2.5 | **Zakaz odwoływania się z kodu do plików w `gitignore/`.** Materiał ma zostać przeniesiony i zacommitowany, nie podlinkowany. |
| 2.6 | Mechanizm działa, bo zapis tutaj to jedyny sposób zostawienia pliku bez zabrudzenia `git status`. |
| 2.7 | Czyszczenie automatyczne po **7 dniach**, timer systemd. |
| 2.8 | `.gitignore` zawiera `gitignore/` oraz zamkniętą listę artefaktów: `node_modules/`, `.next/`, `dist/`, `__pycache__/`, `.env*`. |
| 2.9 | **Zmiana `.gitignore` jest znaleziskiem** — dozorca ją zgłasza. |
| 2.10 | **Trzy warstwy ochrony `.no_remove/`:** kropka wyłącza z dopasowania `*`; bit lepki plus właściciel `root`; skrypt pomija go we własnej regule. Czwarta warstwa: `chattr +i`. |
| 2.11 | **Odrzucone:** hook kopiujący wysłane pliki; montowanie wiązane katalogu sesji; blokada tworzenia plików w projekcie. Powody w sekcji „Odrzucone rozwiązania". |

## 3. Publikowanie zmian

| # | Ustalenie |
|---|---|
| 3.1 | Zmiana w repozytorium **nie trafia sama** na produkcję. Łańcuch: edycja → budowa → wydanie → przełączenie `biezace`. |
| 3.2 | **Podgląd roboczy zawsze na subdomenie `test.*`** — na stałe. |
| 3.3 | Wdrożenie uruchamiane poleceniem widocznym na `PATH`. |
| 3.4 | Retencja: **trzy wydania** — bieżące, poprzednie, zapasowe. |

## 4. Gdzie powstają pliki

| # | Ustalenie |
|---|---|
| 4.1 | Pliki robocze modelu idą do katalogu sesji w `/tmp`. Katalog znika przy restarcie i po 10 dniach. |
| 4.2 | **Katalog sesji nie może leżeć wewnątrz projektu** — powstałoby powiązanie z kodu do katalogu, który wolno kasować. |
| 4.3 | **Korzeń projektu zostaje przy koncie roboczym.** `root:root` odrzucone: oba repozytoria mają pliki śledzone w korzeniu, więc `checkout`, `merge`, `pull` i `npm install` zwracałyby odmowę. Chroniony jest poziom wyżej. |
| 4.4 | Zasada dla narzędzi: **skrypt jest w repozytorium albo nie istnieje.** |

**Mechanika powstawania śmieci:** nie ma żadnego mechanizmu wyboru miejsca — każdy zapis to osobna decyzja. Decyduje, w kolejności siły: katalog bieżący sesji, naśladowanie sąsiednich plików, chęć położenia pliku tam, gdzie Operator go znajdzie. Brak pamięci między sesjami sprawia, że każda decyduje od nowa.

## 5. Materiały źródłowe a repozytorium

| # | Ustalenie |
|---|---|
| 5.1 | **Do repozytorium:** cały pakiet design, grafiki, PDF-y, makiety. Pojedynczy plik do ~25 MB bez zastanowienia. Sprawdzone: `aplikacja/design` to 513 plików i 16 MB, największy 1,1 MB. |
| 5.2 | **Poza repozytorium:** wyłącznie wyjątki — wideo, audio, pliki źródłowe ważące setki MB. |
| 5.3 | Kryterium: **czy z tego pliku coś się eksportuje?** Tak → materiał źródłowy. Nie → repozytorium. |
| 5.4 | Argument rozstrzygający to **pewność wersji**, nie rozmiar: przy trzech wersjach katalogu poza gitem nikt nie wie, która obowiązuje. |

## 6. Zakres kopii bezpieczeństwa

| Przed czym | Kto zabezpiecza | Zakres |
|---|---|---|
| własny błąd — zepsuty kod, złe scalenie | **my** | `.git` obu repozytoriów |
| awaria serwera, utrata dysku | **OVH** | migawki całych dysków |

| # | Ustalenie |
|---|---|
| 6.1 | Kopia `.git` obejmuje **każdą wersję każdego śledzonego pliku** — to nie „kopia samego gita", tylko całego źródła z historią. |
| 6.2 | Statystyki i dzienniki wypadają z zakresu — skrypt zbierający jest w repozytorium, dane odtworzą się w kilka dni. |
| 6.3 | Migawki OVH **wyłączone na czas przebudowy**, włączane po posprzątaniu. Do sprawdzenia w panelu, czy obejmują **oba** dyski. |
| 6.4 | **Luka nierozstrzygnięta:** dane Nextclouda leżą w wolumenach Dockera na dysku systemowym (938 MB), nie pod podmontowanym katalogiem (4 KB). Poza planem i poza kopią. |

## 7. Lustro historii poza maszyną

| # | Ustalenie |
|---|---|
| 7.1 | Izolacja przez konto na projekt **odrzucona** — Operator ma 4 konta w aplikacji na 3 serwerach, czyli 12 punktów synchronizacji; na `danaco-system` jest kilkanaście projektów. |
| 7.2 | W zamian lustro daje **wykrycie** (zmiana w cudzym repozytorium widnieje jako niezacommitowana albo nieobecna w lustrze) i **cofnięcie** (`git reset` do stanu z lustra). |
| 7.3 | Wysyłka przez hook `post-commit` — commit i wysyłka to jedna czynność, nie ma momentu na zapomnienie. |
| 7.4 | Kontrola rozbieżności **codziennie, zgłaszana po 7 dniach** — nie różnica, tylko jej wiek. Przy pracy trwającej kilka dni cisza. |
| 7.5 | Zgłaszane zawsze: commity obecne w lustrze, a nieobecne lokalnie — znaczy, że pracowała inna sesja. |
| 7.6 | Ograniczenie: lustro obejmuje **wyłącznie pliki śledzone**. Produkcja i sekrety pozostają poza nim. |

## 8. Kosz

| # | Ustalenie |
|---|---|
| 8.1 | **Wymóg twardy:** konto robocze nie wejdzie do kosza, nie odzyska i nie opróżni — `700 danaco-root`. |
| 8.2 | **Wymóg miękki:** model nie jest informowany o koszu. Wykrycie nie stanowi problemu. |
| 8.3 | Retencja **30 dni**. Timer kontroli rozmiaru zgłasza przekroczenie progu, **nic nie kasuje**. |
| 8.4 | **Wyjątki dopuszczalne:** `node_modules`, `.next`, `dist`, `__pycache__` usuwane trwale — odtwarzalne, zapychałyby kosz. |
| 8.5 | Obwoluta `rm` **wyłącznie** w katalogu wystawianym przez `env.PATH` w `settings.json`. Nie w `/usr/local/bin`: `secure_path` skierowałby tam `sudo rm` i 149 skryptów opiekuna pakietów dpkg, co zablokowałoby apt. |
| 8.6 | **Obwoluta nie jest granicą.** Nie obejmuje `/usr/bin/rm` po ścieżce bezwzględnej, `find -delete`, `git clean -xfd`, `truncate`, `shutil.rmtree`, `fs.rmSync`, `rsync --delete` ani narzędzi zapisu klienta. Realną ochroną są git, dozorca i kopia. |

## 9. Konta i uprawnienia — stan docelowy

| Konto | Rola | `sudo` | Klucze do innych maszyn |
|---|---|---|---|
| `danaco-users` | praca codzienna z agentem | **zawężone** do wykazu poleceń | brak |
| `danaco-root` | administracja, praca międzyserwerowa | pełne | tak, `700` |

| # | Ustalenie |
|---|---|
| 9.1 | Konto `ubuntu` **znika** — zmiana nazwy na `danaco-users` przez `usermod -l`, UID pozostaje 1000, więc własność plików przechodzi sama. |
| 9.2 | `cloud.cfg` musi wskazywać `danaco-users`, inaczej przywrócenie migawki odtworzy `ubuntu` z `NOPASSWD:ALL`. |
| 9.3 | **`danaco-users` usuwany z grupy `docker`** — `docker run -v /:/host` daje roota bez `sudo` i unieważniałby całe zawężenie. |
| 9.4 | Wszystkie jednostki w `/etc/systemd/system` należą do `root`. Dziś `e-kancelaria.service` należy do konta roboczego, co pozwala wpisać `User=root`. |
| 9.5 | Uprawnienia wynikają z konta, nie z wyboru katalogu roboczego. Katalog roboczy wyznacza tylko punkt startu. |
| 9.6 | Ograniczenie zakresu realizuje **własność katalogu**, nie `sudo`. `sudo` dotyczy wyłącznie rzeczy spoza projektu. |
| 9.7 | Do wejścia w katalog potrzebne jest prawo przejścia przez **wszystkie** katalogi po drodze. Jeden zamknięty rodzic blokuje wszystko poniżej. |
| 9.8 | `sftp-server-root` zostaje — po zawężeniu `sudo` będzie działał wyłącznie dla `danaco-root`, czyli dla mapowanego dysku Operatora. |
| 9.9 | Logowanie na `root` przez SSH pozostaje wyłączone. |
| 9.10 | Instalacja Claude Code jest per konto. Część wspólna — program i pluginy — do rozważenia jako jedno miejsce podmontowane do obu kont; rozwiązałoby to dzisiejszy problem Operatora z synchronizacją 12 instalacji. |

## 10. Sekrety

| # | Ustalenie |
|---|---|
| 10.1 | Jedno miejsce: `/danaco-root/.api/`, `700 danaco-root`. Konto robocze nie zobaczy nawet nazw plików. |
| 10.2 | Klucze SSH zostają w `.ssh` swoich kont — tam szuka ich `ssh` i `sshd`, bez dodatkowej konfiguracji. |
| 10.3 | Proces dostaje sekret przez `EnvironmentFile=` albo zmienną środowiskową — **nigdy przez kopię pliku**. |
| 10.4 | Sekrety wykonawcze usług (`.env.production`, `konfiguracja.env`) zostają **przy produkcji** na dysku B — usługa nie może zależeć od drugiego dysku, żeby wstać. |
| 10.5 | `ovh-api.conf` — **nic go nie używa**. Sprawdzone w repozytoriach, jednostkach i `/usr/local/bin`. Klucz bezterminowy z pełnymi prawami na koncie OVH. Do rozstrzygnięcia: unieważnić czy zostawić. |
| 10.6 | Reguła trafia do `CLAUDE.md` konta, żeby obowiązywała od pierwszej sekundy sesji. |

## 11. Serwery MCP

| Most służy | Repozytorium |
|---|---|
| konkretnemu produktowi | `repozytorium/<produkt>/mcp/` |
| serwerowi, narzędziom, wielu maszynom | `/mcp/` — własny git |

| # | Ustalenie |
|---|---|
| 11.1 | Kryterium: **z czym razem się wydaje i z czym razem się psuje.** |
| 11.2 | Grupowanie wewnątrz `/mcp/` robią katalogi, nie osobne repozytoria. Jedno repozytorium: jeden `clone` przynosi komplet, zmiana wspólna to jeden commit. |
| 11.3 | `programs/` **nie ma gita** — to miejsce instalacji, nie tworzenia. Wersjonujemy to, co piszemy, nie to, co pobieramy. |
| 11.4 | Zamyka wadę: `most.py` był śledzony w dwóch miejscach naraz o identycznej sumie kontrolnej. |

## 12. Odrzucone rozwiązania — z powodem

| Rozwiązanie | Powód odrzucenia |
|---|---|
| hook „zacommituj albo skasuj" | model postawiony przed takim wyborem zawsze zacommituje — śmieci przeniosłyby się z dysku do repozytorium |
| montowanie wiązane katalogu sesji jako skrzynki | jeden plik miałby dwie ścieżki; wymiana ścieżek między Operatorem a modelem przestałaby działać |
| blokada tworzenia plików w projekcie | uniemożliwia budowę, w której powstają setki plików. Nie istnieje reguła systemowa odróżniająca nowy plik źródłowy od raportu |
| podział wewnątrz `gitignore/` na `od-operatora` i `dla-operatora` | nazwy zależne od punktu widzenia; model i tak utworzyłby własny podkatalog |
| konto na każdy projekt | 4 konta × 3 serwery = 12 punktów synchronizacji; na `danaco-system` kilkanaście projektów |
| partycje per projekt | partycja daje granicę pojemnościową, nie dostępową; rozmiar ustalony z góry |
| submoduły git dla `design/` | dwa commity przy każdej zmianie; zysk dotyczy wygody interfejsu |
| obwoluta `rm` w `/usr/local/bin` | `secure_path` kieruje tam `sudo rm` i 149 skryptów dpkg — apt przestaje działać |
| obwoluta `rm` w `~/.local/bin` | katalog nie istnieje i nie jest na `PATH` sesji agenta |
| `root:root` na korzeniu projektu | łamie `git checkout`, `merge`, `pull`, `stash` i `npm install` |

## 13. Do rozstrzygnięcia

| # | Sprawa | Waga |
|---|---|---|
| 13.1 | **Lustro historii** — GitHub czy inne miejsce. 303 commity w jednym egzemplarzu | krytyczna |
| 13.2 | **Dane Nextclouda w wolumenach Dockera** — 938 MB poza planem i poza kopią. Przenieść na dysk produkcyjny, zostawić pod migawką OVH, czy zrzucać bazę do pliku | wysoka |
| 13.3 | **Konfiguracja wspólna serwera** — vhosty `cloud-danaco-core`, `danaco-group`, `domeny-zaparkowane`, certbot. Trzecie repozytorium `danaco-serwer` czy przypisanie na siłę | wysoka |
| 13.4 | **`ovh-api.conf`** — nic go nie używa, klucz bezterminowy z pełnymi prawami. Unieważnić czy zostawić | średnia |
| 13.5 | **`test.e-kancelaria.app`** — brak rekordu DNS, domena w Cloudflare | blokuje podgląd |
| 13.6 | **`test.danaco-lex.pl`** — instancja próbna tutaj czy dotychczasowe `10.66.0.2:8790` | blokuje podgląd |
| 13.7 | **`CLAUDE.md` repozytoriów** — 56 175 B standardu prawniczego, ok. 15–20 tys. tokenów do każdej sesji technicznej. Rozdzielić czy zostawić | średnia |
| 13.8 | Współdzielenie instalacji klienta między kontami — rozstrzyga, czy izolacja kontem jest tania | średnia |

## 14. Stan zastany — wady do usunięcia

| # | Wada |
|---|---|
| 14.1 | Brak kopii historii poza maszyną. 303 commity w jednym egzemplarzu, zero adresów zdalnych. |
| 14.2 | Źródła produkcyjne `danaco-lex.pl` w repozytorium zagnieżdżonym, wykluczonym w `.gitignore` nadrzędnego. |
| 14.3 | Brak powiązania wydania z commitem. |
| 14.4 | Produkcja na wydaniu z 07.09, repozytorium z commitami z 11.09 — 30 plików źródłowych niewdrożonych. |
| 14.5 | Konfiguracja serwera w repozytorium jednego produktu. |
| 14.6 | Gałąź `zmiana/dokonczenie-prac-20260910` niezmergowana. |
| 14.7 | Pięć wariantów tożsamości autora, dwie domeny e-mail. |
| 14.8 | Nazwa gałęzi głównej niespójna: `glowna` i `master`. |
| 14.9 | `danaco-users` w grupie `docker` — eskalacja do roota bez `sudo`. |
| 14.10 | `e-kancelaria.service` własnością konta roboczego. |
| 14.11 | `cloud.cfg` odtworzy konto `ubuntu` z `NOPASSWD:ALL` przy przywróceniu migawki. |

## 15. Wykonane 11.09.2026

| Obszar | Co zrobiono |
|---|---|
| Miejsce | Odzyskane 3,4 GB na dysku systemowym i 1,6 GB na produkcyjnym. |
| Repozytoria | 5 → 3. Usunięte martwe `lexai-worker` i `ekancelaria-konfiguracja.git`, potwierdzone tagami. |
| Archiwa | Usunięte `_e-kancelaria-stare` i `_danaco-lex-stare` po kontroli, że nic unikatowego nie zawierają. |
| Wydania | e-kancelaria: 14 → 1. |
| Ścieżki | Naprawione 37 odwołań sprzed migracji 07.09 w 14 plikach. |
| Awaria | Aplikacja czytała statystyki z nieistniejącej ścieżki. |
| Przeglądarka | Przeniesiona z `.cache` do `/opt/danaco`, wystawiona na `PATH`. |
| Wdrożenie | Skrypt `danaco-lex` miał 3 martwe ścieżki — nie dało się wdrażać. |
| Sekrety | `.env.local` z atrapami z 15.07 usunięty; `aplikacja/.env.production` 19 → 3 klucze. |
| Zasoby nginx | Przeniesione do repozytorium, nginx czyta stamtąd wprost. |
| Pluginy | Po jednej, najnowszej wersji: `danaco-praca 4.6.0`, `danaco-plugin 3.0.0`. |
| `CLAUDE.md` | Standard LexAI Pro w korzeniu obu repozytoriów. |
