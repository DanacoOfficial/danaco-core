---
name: PLAN-POCZTA-I-DMARC
description: Tożsamość nadawcy poczty maszynowej i zaostrzenie DMARC — co wykonano 10.09.2026 i co pozostało do wykonania
product: Danaco LEX
version: 1.0.0
date: 10.09.2026
mark: poczta i tożsamość nadawcy
---
<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->

# Plan wykonawczy — poczta maszynowa, alarmy i DMARC

Podstawa: plan zatwierdzony przez Operatora 10.09.2026 o 19:51 UTC, zapisany w
`~/.claude/plans/zbierz-to-wszystko-do-wiggly-meadow.md`. Wykonanie przerwał tygodniowy
limit rozliczeniowy o 20:08 UTC, w trakcie kroku 4. Dorobek tamtej sesji
(`158c2d23-fe2d-49cd-8286-40b9853ef537`, most `session_01MjokzaG3r1dizDf382FMZr`) jest tutaj
przeniesiony w całości: stan wykonania, zapis rekordów DNS sprzed zmiany, ustalenia
techniczne i sprawy otwarte.

Stan opisany w rozdziale 2 sprawdzono ponownie na żywo 10.09.2026 o 20:45 UTC, odczytem
z pracujących usług. Kroki pozostałe (rozdział 4) czekają na uruchomienie przez Operatora.

## Cel

Każdy list maszynowy wychodzi przez serwer Danaco z adresu `noreply@danaco-group.pl`,
serwer odrzuca próbę podpisania listu cudzym nazwiskiem, a serwery obce odrzucają
podszywanie się pod domeny Danaco. Powód: żaden automat ani agent nie może — przez błąd
konfiguracji — wysłać poczty pod imieniem i nazwiskiem Operatora.

---

## 1. Stan wykonania

| Krok | Przedmiot | Stan | Kiedy |
|---|---|---|---|
| 0 | e-Admin — przywrócenie `sudo` | **wykonany** | 10.09.2026 19:42 UTC |
| 1 | Stalwart — kontrola nagłówka `From:` | **wykonany, sprawdzony testami** | 10.09.2026 20:06 UTC |
| 2 | Alarmy z danaco-data przez serwer Danaco | **wykonany, list próbny wysłany** | 10.09.2026 20:08 UTC |
| 3 | Silnik e-kancelarii przez serwer Danaco | **wykonany, list próbny wysłany** | 10.09.2026 20:08 UTC |
| 4 | Console — wyłącznie `noreply@danaco-group.pl` | **niewykonany** | — |
| 5 | Zmiana hasła skrzynki OVH — po stronie Operatora | **niewykonany** | — |
| 6a | DMARC `p=none` → `p=quarantine` na sześciu domenach | **niewykonany** | — |
| 6b | DMARC `p=reject` i usunięcie OVH z SPF | **niewykonany** | po siedmiu dniach od 6a |
| 7 | Porządki: kopie z hasłem, zapis w repozytorium, raport | **niewykonany** | — |

Krok 2 zamknięto w części dotyczącej pliku konfiguracyjnego i listu próbnego. Poprawka
skryptu `alarm.sh` leży w drzewie roboczym repozytorium `wspolne` **bez zapisu w historii** —
zapis odrzuciła nieustawiona tożsamość Gita (rozdział 6).

---

## 2. Co pracuje w produkcji po 10.09.2026

### 2.1 Krok 0 — `sudo` dla e-Admina

Nakładki `/etc/systemd/system/{danaco-hub-obserwator,danaco-eadmin-core}.service.d/sudo-dla-eadmin.conf`
z wpisem `NoNewPrivileges=no`. Główne pliki usług nietknięte.

Sprawdzono: obie usługi w stanie `active`, `NoNewPrivileges=no`, e-Admin nasłuchuje na
`127.0.0.1:8790` i `10.66.0.1:8790`. Wycofanie: usunięcie dwóch nakładek, `daemon-reload`,
restart obu usług.

### 2.2 Krok 1 — kontrola nagłówka `From:`

Skrypt systemowy Sieve `naglowek-from` (identyfikator `jebnj2fuabaa`, aktywny), treść
w postaci wdrożonej:

```
require ["variables", "reject"];
if not address :all :is "from" "${envelope.from}" {
    reject "Naglowek From musi odpowiadac kontu nadawcy.";
}
```

Wpięcie w etap DATA, wyłącznie dla nadawców zalogowanych:

```json
{"match": {"0": {"if": "!is_empty(authenticated_as)", "then": "'naglowek-from'"}}, "else": "false"}
```

Wynik testów wykonanych po restarcie usługi `danaco-hotmail`:

| Test | Warunek | Wynik |
|---|---|---|
| T1 | konto `noreply@danaco-group.pl`, nagłówek z nazwiskiem Operatora | **odrzucone**, `503 5.5.3 Naglowek From musi odpowiadac kontu nadawcy` |
| T2 | konto `noreply@danaco-group.pl`, nagłówek własny | przyjęte |
| T4 | konto `noreply@danaco-lex.pl`, nagłówek własny | przyjęte |
| T3 | koperta cudza (`dnaharnowicz@`) z konta `noreply@` | `501 5.5.4 You are not allowed to send from this address` |
| T5 | port 25, poczta z internetu, koperta różna od nagłówka | przyjęte — poczta przychodząca nieobjęta, zgodnie z zamysłem |

Wycofanie: `x:MtaStageData.script` = `{"else": "false", "match": {}}` oraz restart
`danaco-hotmail`.

### 2.3 Krok 2 — alarmy z danaco-data

Plik `/srv/danaco/baza-lex/dane/.msmtprc` (właściciel `ubuntu`, prawa `600`) prowadzi na
`mail.danaco-group.pl:587`, STARTTLS z weryfikacją certyfikatu, konto i adres
`noreply@danaco-group.pl`, `set_from_header on`, `from_full_name Danaco - powiadomienia`,
dziennik `/srv/danaco/baza-lex/dane/msmtp.log`.

Bez zmian w kodzie obejmuje to **jedenaście** skryptów, wszystkie wskazujące ten sam plik:

| Skrypt | Rola |
|---|---|
| `wspolne/monitoring/lex/alarm.sh` | alarm bazy LEX |
| `wspolne/monitoring/lex/alarm_zasilanie.sh` | alarm zasilania |
| `wspolne/monitoring/ekancelaria/alarm_ekancelaria.sh` | alarm e-kancelarii |
| `wspolne/monitoring/ekancelaria/obserwator-indeksacji.sh` | obserwator indeksacji |
| `baza-lex/dane/lex_poczta.py` | pomocnik wysyłki bazy LEX |
| `baza-lex/dane/wyslij_raport.sh` | raport dobowy |
| `baza-lex/dane/subskrypcje_sprawdz.py` | przegląd subskrypcji |
| `baza-lex/dane/aktualizacja_tygodniowa.sh` | bieg tygodniowy |
| `baza-lex/dane/monitoring/alarm_stanu.sh` | alarm stanu |
| `baza-lex/dane/monitoring/raport_stanu.sh` | raport stanu |
| `baza-lex/dane/zestaw-kontrolny/bieg_nocny.sh` | bieg nocny zestawu kontrolnego |

Dowód wysyłki w dzienniku `msmtp`: `Sep 10 20:08:04 host=mail.danaco-group.pl tls=on auth=on
user=noreply@danaco-group.pl … smtpstatus=250`. Poprzedni wpis z 07.09 pokazuje stan
sprzed zmiany: `host=ssl0.ovh.net user=dnaharnowicz@danaco-group.pl`.

W `alarm.sh` martwą drogę zapasową `/usr/sbin/sendmail -t` — polecenia, którego na
danaco-data nie ma — zastąpiono wywołaniem `msmtp --file=…` na tym samym pliku. Składnia
sprawdzona (`bash -n`). Zapis w historii repozytorium pozostaje do wykonania (rozdział 6).

### 2.4 Krok 3 — silnik e-kancelarii

Plik `/var/lib/ekancelaria-silnik/.msmtprc` (właściciel `danaco-ekancelaria-lexai-pro`, prawa `600`),
ten sam wzór, `from_full_name e-kancelaria.app`, dziennik
`/var/lib/ekancelaria-silnik/msmtp.log`. Kod silnika bez zmian, restart zbędny.

Dowód: `Sep 10 20:08:13 host=mail.danaco-group.pl … user=noreply@danaco-group.pl …
smtpstatus=250`, wysyłka z konta usługi.

---

## 3. Sprawa otwarta przed krokiem 6

**[DO DECYZJI OPERATORA]** Raporty DMARC za okres 19.08–09.09.2026 pokazują dla domeny
`danaco-group.pl` jedenaście listów z serwera Gmail `209.85.220.69`, w których DKIM **i**
SPF kończą się niepowodzeniem, a nagłówek `From:` niesie adres w domenie `danaco-group.pl`.
Przy polityce `p=quarantine` te listy trafią do kwarantanny, przy `p=reject` zostaną
odrzucone.

| Źródło | DKIM | SPF | Listów | Skutek przy `p=reject` |
|---|---|---|---|---|
| `57.128.253.74` — serwer Danaco | pass | pass | 47 | dostarczone |
| `209.85.220.69` — Gmail | **fail** | **fail** | 11 | **odrzucone** |
| `2a00:1450:4864:20::545–648` — Gmail, przekazania | pass | fail | 6 | dostarczone (DKIM domyka DMARC) |

Pytanie postawione Operatorowi 10.09.2026 i wciąż bez odpowiedzi: czy z konta Gmail wysyłana
jest poczta w imieniu domeny `danaco-group.pl` funkcją „Wyślij jako”. Bez rozstrzygnięcia
kroku 6a nie wolno uruchamiać — dokument tego nie przesądza.

Wynik możliwy do przyjęcia po odpowiedzi twierdzącej: dopisanie do rekordu SPF domeny
`danaco-group.pl` wpisu `include:_spf.google.com` przed zmianą polityki albo przeniesienie
tej wysyłki na serwer Danaco.

---

## 4. Kroki pozostałe

### 4.1 Krok 4 — Console wyłącznie z `noreply@danaco-group.pl`

**Ustawienia poczty.** Tabela `ustawienie` w `/var/lib/danaco-console/danaco-console.db`
nie ma dziś żadnego wpisu `mailer.*` (sprawdzone: zero z sześciu wierszy). Definicje
istnieją: `mailer.host`, `mailer.port`, `mailer.address`, `mailer.displayName`,
`mailer.username`, `mailer.secret`, `mailer.startTLS`.

Zapis wykonuje się drogą, której używa sama Console — `dane.Ustaw` → `zapiszUstawienie`.
Rozstrzygnięcia wiążące dla zapisu:

| Pole | Wartość | Źródło ustalenia |
|---|---|---|
| poziom zasięgu | `aplikacja` (identyfikator 9) | `DozwoloneZasiegi: []Poziom{PoziomAplikacji}` w `konfig/definicje_aplikacji.go` |
| `klucz_zasiegu` | pusty | poziom `aplikacja` nie ma bytu do zawężenia |
| `os` | `platform` | zgodnie z sześcioma istniejącymi wierszami tabeli |
| `klucz_osi` | pusty | jw. |

Wcześniejsza postać planu wskazywała poziom globalny — to ustalenie jest nieaktualne
i zostało tutaj poprawione. **[DO DECYZJI OPERATORA]** pozostaje rodzaj wartości dla
`mailer.secret`: `definicja_ustawienia` w bazie deklaruje `secret`, a `definicje_aplikacji.go`
dla tego klucza `RodzajTekst`. Przed zapisem trzeba sprawdzić, którą postać przyjmuje odczyt
w `nastawy_nadajnika.go`; zgadywanie grozi hasłem zapisanym w postaci, której rdzeń nie
odczyta.

Poczta włączana jest **wyłącznie w instancji produkcyjnej** (`/var/lib/danaco-console`).
Studio i podgląd zostają bez ustawień poczty, więc nie wyślą niczego. Po zapisie restart
usługi `danaco-console`.

**Tekst w interfejsie.** Ciąg `noreply@danaco-core.pl` występuje w źródle Console
(`design/zasoby/okna/wejscie/tresci.js`, jedno wystąpienie) i w ośmiu kopiach wdrożonych
pod `/srv/danaco/danaco-console`:

| Ścieżka pod `/srv/danaco/danaco-console` | Charakter |
|---|---|
| `aplikacja/klient/dist/zasoby/okna/wejscie/tresci.js` | wdrożenie czynne |
| `aplikacja/client/dist/zasoby/okna/wejscie/tresci.js` | wdrożenie czynne |
| `aplikacja/portal/prototypy/zasoby/okna/wejscie/tresci.js` | wdrożenie czynne |
| `studio/klient/dist/zasoby/okna/wejscie/tresci.js` | wdrożenie czynne |
| `podglad/klient/dist/zasoby/okna/wejscie/tresci.js` | wdrożenie czynne |
| `studio/klient/dist.stary/zasoby/okna/wejscie/tresci.js` | kopia — do usunięcia, nie do edycji |
| `aplikacja/_kopie-portal-20260902/portal.bak-przed-odnosnikami-20260902/…` | kopia — jw. |
| `aplikacja/_kopie-portal-20260902/portal.bak-przed-stylem-20260902/…` | kopia — jw. |

Zmiana w źródle idzie w **nowym, osobnym drzewie roboczym na własnej gałęzi** — repozytorium
Console ma piętnaście drzew roboczych innych sesji, żadnego nie wolno dotykać. Zapis lokalny,
bez wypychania do repozytorium zdalnego.

Serwer i tak nie przepuści domeny `danaco-core` z konta `noreply@danaco-group.pl` — domyka
to koperta wraz z kontrolą z kroku 1. Zmiana tekstu usuwa mylącą treść, nie lukę.

Wycofanie kroku 4: usunięcie wpisów `mailer.*` z tabeli `ustawienie` i cofnięcie zmiany
tekstu poleceniem `git checkout` na gałęzi roboczej.

### 4.2 Krok 5 — hasło skrzynki OVH

Po potwierdzeniu kroków 2 i 3 przez Operatora: zmiana hasła skrzynki OVH. Hasło leżało
jawnym tekstem w dwóch plikach na dwóch serwerach i nadal leży w dwóch kopiach wskazanych
w rozdziale 6. Czynność po stronie Operatora.

### 4.3 Krok 6a — polityka `p=quarantine`

Warunek wejścia: rozstrzygnięta sprawa z rozdziału 3 oraz potwierdzone kroki 2–4.

Zmiana obejmuje sześć stref w API OVH — klucz z `/srv/danaco/.sekrety/ovh-api.conf` widzi
wszystkie sześć. W rekordzie DMARC każdej strefy zmienia się wyłącznie `p=none` na
`p=quarantine`; pozostałe znaczniki i adresy raportów zostają bez zmian. Upoważnienia do
raportów międzydomenowych są w DNS opublikowane (`_report._dmarc`), więc raporty nie zanikną.

Uwaga wykonawcza: w OVH część rekordów DMARC ma typ pola `DMARC`, a część jest zwykłym
rekordem `TXT` w poddomenie `_dmarc` — postać zmiany jest różna dla różnych stref
(rozdział 5).

Po zmianie: tydzień przeglądu raportów `x:DmarcExternalReport` w Stalwart. Każde
niepowodzenie DKIM lub SPF pochodzące ze źródła legalnego naprawia się przed krokiem 6b.

### 4.4 Krok 6b — polityka `p=reject` i porządek w SPF

Po siedmiu dniach od kroku 6a, w osobnej sesji. Polityka `p=reject` na sześciu domenach.

Z rekordu SPF usuwa się `include:mx.ovh.com`, jeżeli dziennik Stalwart nie pokazuje już
poczty z OVH z adresami Danaco, a Operator potwierdzi, że przez OVH nie wysyła.

Domena `danaco-group.pl` ma **dwa** rekordy SPF o identycznej treści — `TXT` o identyfikatorze
`5431709343` oraz pole typu `SPF` o identyfikatorze `5416312277`. Publikowany jest jeden,
lecz przy zmianie trzeba poprawić oba, inaczej powstanie rozjazd, a przy jednoczesnej
publikacji obu — `PERMERROR` weryfikacji SPF.

### 4.5 Krok 7 — porządki

| Czynność | Przedmiot |
|---|---|
| Usunięcie kopii z hasłem | `/srv/danaco/baza-lex/dane/.msmtprc.przed-20260910` oraz `/var/lib/ekancelaria-silnik/.msmtprc.przed-20260910` — obie zawierają stare hasło OVH |
| Zapis poprawki w historii | `wspolne/monitoring/lex/alarm.sh` (rozdział 6) |
| Raport | sprostowanie w opracowaniu zbiorczym: modele, AiO, poczta, Cockpit usunięty, migracja odłożona przy OVH |
| Pamięć sesji | notatka o poczcie i o migracji — zaktualizowana 10.09.2026 |

Kopie `.przed-` usuwa się dopiero po potwierdzeniu kroków 2 i 3 przez Operatora i po
zmianie hasła OVH.

---

## 5. Rejestr rekordów DNS sprzed zmiany

Zapis wykonany 10.09.2026 o 19:57 UTC przez API OVH. Rejestr służy wycofaniu kroków 6a i 6b:
przywrócenie polega na wpisaniu wartości z kolumny „treść” w rekord o podanym identyfikatorze.

| Strefa | Typ | Identyfikator | Poddomena | Treść |
|---|---|---|---|---|
| `danaco-group.pl` | TXT | 5431709343 | — | `v=spf1 include:mx.ovh.com ip4:57.128.253.74 ip6:2001:41d0:601:1100::2485 -all` |
| `danaco-group.pl` | SPF | 5416312277 | — | `v=spf1 include:mx.ovh.com ip4:57.128.253.74 ip6:2001:41d0:601:1100::2485 -all` |
| `danaco-group.pl` | DMARC | 5421118034 | `_dmarc` | `v=DMARC1; p=none; rua=mailto:postmaster@danaco-group.pl; aspf=r` |
| `danaco-core.pl` | SPF | 5416312285 | — | `v=spf1 mx include:mx.ovh.com -all` |
| `danaco-core.pl` | DMARC | 5421118271 | `_dmarc` | `v=DMARC1; p=none; rua=mailto:postmaster@danaco-core.pl; aspf=r` |
| `danaco-lex.pl` | SPF | 5422923582 | — | `v=spf1 mx include:mx.ovh.com -all` |
| `danaco-lex.pl` | TXT | 5432852870 | `_dmarc` | `v=DMARC1; p=none; rua=mailto:dnaharnowicz@danaco-group.pl; adkim=s; aspf=s` |
| `danacogroup.com.pl` | SPF | 5418786286 | — | `v=spf1 mx include:mx.ovh.com -all` |
| `danacogroup.com.pl` | DMARC | 5421118188 | `_dmarc` | `v=DMARC1; p=none; rua=mailto:postmaster@danacogroup.com.pl; aspf=r` |
| `naharnowicz.com.pl` | SPF | 5426581797 | — | `v=spf1 mx include:mx.ovh.com -all` |
| `naharnowicz.com.pl` | TXT | 5433033715 | `_dmarc` | `v=DMARC1; p=none; rua=mailto:postmaster@danaco-group.pl; aspf=r` |
| `naharnowcz.pl` | SPF | 5414818249 | — | `v=spf1 mx include:mx.ovh.com -all` |
| `naharnowcz.pl` | TXT | 5433033706 | `_dmarc` | `v=DMARC1; p=none; rua=mailto:postmaster@danaco-group.pl; aspf=r` |

Stan sprawdzony ponownie 10.09.2026 o 20:45 UTC: wszystkie sześć domen ma nadal `p=none`,
po jednym opublikowanym rekordzie SPF i po jednym rekordzie DMARC. Żadna zmiana DNS nie
została dotąd wykonana.

---

## 6. Usterki zastane, wykryte przy przejęciu

| Usterka | Skutek | Naprawa |
|---|---|---|
| Repozytorium `wspolne` bez tożsamości Gita (`user.name`, `user.email` puste) | zapis poprawki `alarm.sh` odrzucony komunikatem `Author identity unknown`; zmiana wisi w drzewie roboczym | ustawić tożsamość dla tego repozytorium, zapisać wyłącznie `monitoring/lex/alarm.sh` — pozostałe 26 zmian należy do innych sesji i pozostaje nietknięte |
| Dwie kopie `.msmtprc.przed-20260910` | zawierają stare hasło OVH; wzorzec `*.przed-*` jest wykluczony z repozytorium i objęty zakazem kopii z 07.09.2026 | usunąć w kroku 7, po potwierdzeniu kroków 2–3 i zmianie hasła |
| `danaco-hotmail` — `NeedDaemonReload: yes` | plik jednostki zmieniony na dysku 09.09.2026, poza tą pracą; przy najbliższym restarcie usługa wystartuje z inną konfiguracją, niż pokazuje `systemctl` | rozstrzygnąć osobno, przed jakimkolwiek kolejnym restartem poczty |
| `danaco-group.pl` — dwa rekordy SPF | rozjazd przy zmianie jednego z nich; przy publikacji obu — `PERMERROR` | poprawiać zawsze oba, patrz krok 6b |
| Trzy kopie plików `tresci.js` w drzewie wdrożenia Console | kopie robocze w katalogu roboczym, wbrew zakazowi kopii | usunąć zamiast edytować, przy kroku 4 |

---

## 7. Ustalenia techniczne — Stalwart 0.16

Wykaz zebrany z prób wykonanych 10.09.2026. Każda pozycja kosztowała osobny bieg
diagnostyczny; bez nich krok 1 kończył się cichym niedziałaniem.

| Ustalenie | Treść |
|---|---|
| Wykazy w JMAP | pole `match` przyjmuje **mapę** (`{"0": {…}}`), nie listę; lista daje `invalidPatch` |
| Zmienne dopasowania | `${0}` i `${1}` po teście `:matches` są **puste**; działa `${envelope.from}` i rozwija się także w kluczu testu |
| Restart wymagany | zmiana treści skryptu oraz zmiana wpięcia w etap DATA wymagają restartu `danaco-hotmail` |
| Diagnostyka | reguła reagująca wyłącznie na znacznik w temacie i zwracająca wartości zmiennych w treści `reject` — jedyny sposób zobaczenia, co skrypt widzi |
| `sudo -E` | niedozwolone w tym środowisku; skrypt uruchamiany przez `sudo` ma sam czytać pliki haseł |
| `smtp.dkim-fail` na porcie 587 | to weryfikacja podpisu listu **przyjmowanego** do wysłania, a nie błąd podpisywania — aplikacje Danaco listów nie podpisują, podpis nakłada serwer |

---

## 8. Kryteria odbioru

| Krok | Dowód wymagany do uznania kroku za zamknięty |
|---|---|
| 1 | Test cudzego nagłówka odrzucony, własnego przyjęty, cudza koperta odrzucona kodem 501, poczta z portu 25 dochodzi; przez dobę brak odrzuceń nadawców legalnych w dzienniku |
| 2 | List próbny u Operatora; w dzienniku Stalwart logowanie `noreply@danaco-group.pl` z adresu `162.19.226.145`; nagłówek `Danaco - powiadomienia <noreply@danaco-group.pl>` |
| 3 | List próbny z konta `danaco-ekancelaria-lexai-pro` dochodzi, logowanie `noreply@danaco-group.pl` |
| 4 | Wpisy `mailer.*` widoczne po restarcie Console; tekst w interfejsie pokazuje `danaco-group.pl`; pięć wdrożeń czynnych bez ciągu `danaco-core.pl` |
| 6a | `dig TXT _dmarc.<domena>` zwraca `p=quarantine` dla sześciu domen; raporty tygodnia przeglądu bez niepowodzeń wysyłek Danaco |
| 6b | `dig TXT _dmarc.<domena>` zwraca `p=reject`; rekordy SPF bez `include:mx.ovh.com`, po jednym opublikowanym rekordzie na domenę |
| 7 | Brak plików `*.przed-*` na obu serwerach; poprawka `alarm.sh` w historii repozytorium `wspolne` |

Kroki 1–3 spełniają swoje kryteria w części sprawdzalnej maszynowo. Doba obserwacji dla
kroku 1 i potwierdzenie odbioru listów próbnych przez Operatora pozostają do domknięcia.

---

## 9. Poza planem — do decyzji Operatora

- **Utwardzenie Hub i Console.** Aplikacje publiczne pracują na koncie `ubuntu` z pełnym
  `sudo`. Wyjście: osobne konto systemowe dla samej aplikacji, przy zachowaniu `sudo` dla
  Operatora i dla e-Admina.
- **Klucz API OVH** (`/srv/danaco/.sekrety/ovh-api.conf`) ma uprawnienia `GET`, `POST`,
  `PUT`, `DELETE` na `/*`, bez daty ważności, i jest czytelny dla każdej sesji na koncie
  `ubuntu`. Zawężenie do `/domain/zone/*` ograniczyłoby skutek pomyłki do stref DNS.

Danaco Core CRS v1.1.0 / (c) Danaco Holding Group
