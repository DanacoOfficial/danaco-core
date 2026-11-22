---
name: certyfikaty-poczty-20260904
description: >-
  Certyfikaty mail.danaco-core.pl i mail.danaco-group.pl wygasaja 23.09.2026
  (18 dni) i NIC ICH NIE ODNAWIA — Caddy dostaje je jako pliki, certbot ich nie
  zna. Sprawdzone 04.09.2026, tylko odczyt. Dokument obiegu wewnetrznego.
product: Danaco Core CRS
version: v1.0.0
date: 04.09.2026
mark: Danaco Core CRS
---
<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->

# Certyfikaty poczty: niezgodnosc nazwy juz teraz, wygasniecie za 18 dni

Ustalone **04.09.2026 o 05:10 UTC**, wylacznie odczytem. Nic nie zmieniano.

## Fakt

| Domena | Wazny do | Zostalo |
|---|---|---|
| `mail.danaco-core.pl` | **23.09.2026 04:23** | **18 dni** |
| `mail.danaco-group.pl` | **23.09.2026 04:24** | **18 dni** |

Dla porownania pozostale domeny grupy maja **56 dni** (do 30.10):
`danaco-lex.pl`, `danaco-group.pl`, `cloud.danaco-core.pl`, `e-kancelaria.app`
(26.10).

## Druga wada, powazniejsza: niezgodnosc nazwy na portach poczty

Sprawdzone takze porty, z ktorych korzystaja programy pocztowe — i tam jest
problem **dzialajacy juz teraz**, nie za 18 dni.

| Punkt | Serwowany certyfikat | Wynik kontroli nazwy |
|---|---|---|
| `mail.danaco-core.pl:993` (IMAP) | `CN=mail.danaco-group.pl` | **NIEZGODNOSC NAZWY** |
| `mail.danaco-core.pl:465` (SMTPS) | `CN=mail.danaco-group.pl` | **NIEZGODNOSC NAZWY** |
| `mail.danaco-core.pl:443` (webmail) | wlasciwy | zgodny |
| `mail.danaco-group.pl:993` | wlasciwy | zgodny |
| `mail.danaco-group.pl:443` | wlasciwy | zgodny |

Certyfikat serwowany na portach poczty ma **jedna nazwe alternatywna**:
`DNS:mail.danaco-group.pl`. Nazwy `mail.danaco-core.pl` w nim nie ma, wiec
`openssl s_client -verify_hostname` konczy sie bledem
`verify error:num=62: hostname mismatch`.

**Co to znaczy w praktyce.** Program pocztowy laczacy sie z `mail.danaco-core.pl`
po IMAP albo SMTP dostaje certyfikat wystawiony na inna domene. Zachowanie
zalezy od klienta: jedne pokazuja ostrzezenie i pozwalaja zaakceptowac wyjatek,
inne **odmawiaja polaczenia**. Webmail przez przegladarke dziala poprawnie, bo
tam certyfikat podaje Caddy z wlasciwego pliku — **wada dotyczy wylacznie
programow pocztowych**, wiec latwo ja przeoczyc.

Serwer poczty najwyrazniej uzywa jednego certyfikatu dla obu domen i jest to
certyfikat `danaco-group`. Naprawa: certyfikat obejmujacy obie nazwy (SAN)
albo osobny certyfikat dla `danaco-core` podpiety do uslugi poczty — do
rozstrzygniecia razem z odnowieniem z poprzedniej sekcji, bo **oba problemy
maja to samo zrodlo: certyfikaty poczty nie sa niczyje**.

## Gdzie dokladnie siedzi certyfikat poczty — ustalone

Serwerem poczty jest **Stalwart** (`danaco-hotmail.service`, katalog
`/opt/danaco/hotmail`, nasluchuje na 25, 465, 587, 993). Jego konfiguracja ma
**jedna nazwe**:

```
hostname = "mail.danaco-group.pl"
```

a katalog `/opt/danaco/hotmail/konfiguracja/certs/` zawiera **jedna pare
plikow**:

| Plik | Data | Nazwy w certyfikacie | Wazny do |
|---|---|---|---|
| `mail.danaco-group.pl.crt` | 01.08.2026 | tylko `DNS:mail.danaco-group.pl` | **23.09.2026** |
| `mail.danaco-group.pl.key` | 01.08.2026 | — | — |

**To wyjasnia obie wady naraz.** Stalwart ma jeden certyfikat, wystawiony
wylacznie na `mail.danaco-group.pl`, wiec kazde polaczenie IMAP/SMTP kierowane
na `mail.danaco-core.pl` dostaje niepasujaca nazwe. Ten sam plik wygasa
23.09 i nikt go nie odnawia.

**Sa to DWA rozne komplety plikow dla tej samej pary domen:**
`/etc/caddy/certs/` (dwa certyfikaty, uzywane przez webmail na 443, oba
wlasciwe) oraz `/opt/danaco/hotmail/konfiguracja/certs/` (jeden certyfikat,
uzywany przez poczte). Stad rozbieznosc: przez przegladarke wszystko wyglada
dobrze, przez program pocztowy nie.

**Naprawa jednym ruchem:** jeden certyfikat obejmujacy obie nazwy
(`mail.danaco-group.pl` + `mail.danaco-core.pl` w SAN), podlozony w obu
miejscach, z odnawianiem przez certbot albo Caddy i hookiem kopiujacym do
Stalwart. Wtedy znika i niezgodnosc nazwy, i termin 23.09.

## Dlaczego sie nie odnowia same

Caddy serwuje obie domeny, ale **z plikow podanych recznie**:

```
mail.danaco-group.pl {
    tls /etc/caddy/certs/mail.danaco-group.pl.crt /etc/caddy/certs/mail.danaco-group.pl.key
}
```

Przy zapisie `tls <plik> <plik>` **Caddy nie zarzadza tym certyfikatem i go nie
odnawia** — uzywa tego, co dostal. Sprawdzone dalej:

- katalog certyfikatow Caddy obejmuje 7 domen (`console`, `hub`, `mcp`,
  `pobierz`, `test.danaco-lex.pl`…) — **poczty wsrod nich nie ma**,
- `certbot certificates` zna trzy zestawy (`chmura-danaco-group`,
  `panel-danaco-group`, `test.danaco-group.pl`) — **poczty nie zna**,
- pliki w `/etc/caddy/certs/` maja date **16.07.2026 10:53** i od tego czasu
  nikt ich nie ruszal,
- przeszukanie `cron.d`, jednostek systemd i `/usr/local/bin` pod katem sciezki
  `caddy/certs` — **zero trafien**. Nic ich nie odswieza.

`certbot.timer` dziala i odnawia swoje trzy zestawy — ale poczta jest poza jego
zasiegiem.

## Co sie stanie 23.09

Webmail na obu domenach zacznie oddawac ostrzezenie o certyfikacie. Przegladarki
pokaza pelnoekranowy komunikat bezpieczenstwa; klienci poczty moga odmowic
polaczenia. **Awaria nastapi po cichu i punktualnie**, bez wczesniejszego
sygnalu — chyba ze ktos policzy dni.

## Sprawa pokrewna, ale NIE alarm: brak hooka przeladowania

Przy okazji sprawdzone, co z pozostalymi domenami na tej maszynie. **Ich sytuacja
jest inna i dobra**: piec blokow `Caddyfile` tez wskazuje pliki recznie, ale
**wskazuje do `/etc/letsencrypt/live/...`**, czyli do certyfikatow, ktore certbot
odnawia sam. Zagrozone sa wylacznie dwie domeny poczty, wskazujace do
`/etc/caddy/certs/`.

Otwarte pozostaje jedno pytanie, ktorego **nie rozstrzygnalem**: czy Caddy
podchwytuje odnowiony plik bez przeladowania. Fakty:

- w `/etc/letsencrypt/renewal-hooks/deploy/` **nie ma zadnego hooka**, w plikach
  odnowien nie ma `renew_hook`,
- ostatnie odnowienie certbota: **01.08.2026**, ostatnie przeladowanie Caddy:
  **13.08.2026** — przeladowanie bylo PO odnowieniu, wiec nie da sie z tego
  wnioskowac,
- serwowane certyfikaty **zgadzaja sie co do sekundy** z plikami na dysku
  (`cloud.danaco-group.pl` i `admin.danaco-group.pl` — do 30.10).

Czyli dzis wszystko jest spojne, ale **nie wiadomo, czy dzieki automatyce Caddy,
czy dzieki przypadkowemu przeladowaniu**. Dopisanie hooka
(`--deploy-hook "systemctl reload caddy"`) usuwa te niepewnosc kosztem jednej
linii. To porzadek, nie awaria — nastepne odnowienie wypada okolo 30.09.

## Kalendarz certyfikatow calej grupy — przeglad 15 hostow

Zeby wiedziec, co jeszcze wymaga uwagi i kiedy, sprawdzone wszystkie znane
nazwy na porcie 443. **Zgodnosc nazwy: 15 na 15 poprawnych** — niezgodnosc
z tego dokumentu dotyczy wylacznie portow poczty (993 i 465), nie HTTPS.

| Termin | Hosty |
|---|---|
| **23.09.2026** (18 dni) | `mail.danaco-core.pl`, `mail.danaco-group.pl` |
| 11.10.2026 | `hub.danaco-core.pl`, `mcp.danaco-core.pl` |
| 26.10.2026 | `e-kancelaria.app`, `www.e-kancelaria.app` |
| 30.10.2026 | `danaco-lex.pl`, `test.danaco-lex.pl`, `danaco-group.pl`, `cloud.danaco-core.pl`, `cloud.danaco-group.pl`, `admin.danaco-group.pl`, `test.danaco-group.pl` |
| 16.11.2026 | `console.danaco-group.pl`, `pobierz.danaco-group.pl` |

Poczta odstaje od reszty o ponad miesiac — i jako jedyna nie ma mechanizmu
odnawiania. Pozostale terminy sa odlegle i obslugiwane automatycznie (Caddy albo
certbot), wiec nie wymagaja dzialania.

## Co mozna zrobic — decyzja Operatora

1. **Najprosciej: oddac je Caddy.** Usunac wiersz `tls <plik> <plik>` z obu
   blokow w `Caddyfile`; Caddy sam wystawi i bedzie odnawial certyfikaty, tak
   jak robi to dla pozostalych siedmiu domen na tej maszynie. Warunek: port 80
   osiagalny z internetu dla wyzwania ACME.
2. **Albo dopisac je do certbota** i dodac hook kopiujacy odnowione pliki do
   `/etc/caddy/certs/` wraz z przeladowaniem Caddy.

Wariant 1 usuwa problem trwale i nie wymaga zadnego mechanizmu kopiujacego.

Nic z tego nie zostalo wykonane — to konfiguracja produkcyjna poczty.

---

*Danaco Core CRS v1.0.0*
*© 2025–2026 Danaco Holding Group Sp. z o.o. Wszelkie prawa zastrzeżone — Dariusz Naharnowicz*
