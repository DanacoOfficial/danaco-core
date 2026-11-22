<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Kopie zapasowe Danaco Group — stan po przebudowie z6 (30.07.2026)

Po migracji aplikacji (z2) na danaco-system obowiązuje zasada: **danaco-data
(10.66.0.2) jest magazynem danych i kopii** (`/srv/dane/danaco-backups`),
a każdy serwer robi kopię tego, co u niego ŻYJE.

## Co, gdzie, kiedy

| Kopia | Serwer | Timer (UTC) | Skrypt | Cel | Retencja |
|---|---|---|---|---|---|
| Aplikacje po migracji | danaco-system | `danaco-kopia-aplikacji.timer`, 03:45 (+ do 5 min losowo) | `/usr/local/bin/danaco-kopia-aplikacji.sh` | lokalnie `/opt/danaco-kopie/aplikacje/<dzień>`, zdalnie `danaco-data:/srv/dane/danaco-backups/system/<dzień>` | 2 dni lokalnie, 14 dni zdalnie |
| Repertorium + Hub (LexAI Pro) | danaco-system | `danaco-kopia.timer`, 03:15 | `/opt/danaco/kopia_zapasowa.sh` | `/opt/danaco-kopie/danaco-<ts>.tar.gz` | 14 archiwów |
| AiO (PG+Redis+MinIO) + Cloud + konfig danaco-data | danaco-data | `danaco-backup.timer`, 03:30 (+ do 5 min losowo) | `/usr/local/bin/danaco-backup.sh` | `/srv/dane/danaco-backups/<ts>/` (dowiązanie `/opt/danaco-backups`) | 7 kopii |
| Baza LEX (66 GB, tylko tabele źródłowe) | danaco-data | krok w `danaco-backup.sh` | `/usr/local/bin/danaco-backup-lex.sh` | `danaco-system:/srv/kopie-lex/lex-zrodla-<ts>.sql.zst` | 3 kopie |

Kopia aplikacji (`system/<dzień>/`) zawiera archiwa per obszar + `SHA256SUMS`:

- `mail-dane.tar.gz` — spójna kopia SQLite `/opt/danaco/mail/server/data` (API backup, WAL scheckpointowany),
- `core-mail-dane.tar.gz` — j.w. dla `/opt/danaco/core-mail/server/data`,
- `aio.tar.gz` — `/opt/danaco/aio` bez node_modules/dist (baza AiO NADAL na danaco-data — kopię robi `danaco-backup.sh`),
- `env-sekrety.tar.gz` — .env: mail, aio/api, core-mail, hub, mcp-server (0600),
- `system-konfig.tar.gz` — jednostki `danaco-*` z `/etc/systemd/system`, `/etc/caddy/Caddyfile`, `/etc/wireguard/wg0.conf` (0600),
- `eadmin-core-konfiguracja.tar.gz` — token, tls, harmonogram, klienci (0600),
- `eadmin-mobile.bundle` — git bundle repo `/opt/danaco/eadmin-mobile` (cała historia, bez node_modules),
- `hub-konfiguracja.tar.gz`, `hub-pamiec-eadmin.tar.gz`.

## Jak odtworzyć

Najpierw zawsze: `sha256sum -c SHA256SUMS` w katalogu kopii.

- **SQLite mail / core-mail**: zatrzymać usługę (`danaco-mail` / `danaco-core-mail`),
  rozpakować `*-dane.tar.gz`, wstawić plik jako `danaco-mail.db` do `server/data/`
  (usunąć stare `-wal`/`-shm`), przywrócić właściciela (`ubuntu` / `danaco-core`), start usługi.
- **.env / konfiguracja systemowa**: `tar -xzf ... -C /` (ścieżki względne od `/`),
  potem `systemctl daemon-reload`, przeładowanie Caddy; wg0 wymaga `wg-quick`.
- **eadmin-mobile**: `git clone eadmin-mobile.bundle katalog` (albo `git fetch` z bundla),
  następnie `npm install` (node_modules celowo poza kopią).
- **Hub / eadmin-core konfiguracja**: rozpakować do `/opt/danaco/hub` / `/opt/danaco/eadmin-core`.
- **AiO PG**: na danaco-data `pg_restore` z `aio_pg.dump` do kontenera postgres;
  Redis: podmiana `dump.rdb`; MinIO: rozpakowanie `aio_minio.tgz` do wolumenu.
- **Cloud**: `pg_restore` z `cloud_pg.dump` + rozpakowanie `cloud_data.tgz`.
- **LEX**: `zstd -d < lex-zrodla-<ts>.sql.zst | sqlite3 nowa.db`, potem odbudowa
  danych pochodnych (fts, chunki, wektory) skryptami budowy LEX-a — opis w nagłówku
  `danaco-backup-lex.sh`.

## Incydent 30.07.2026 (dla pamięci)

`danaco-backup.service` na danaco-data nie padł na OOM: o 04:15:22 zatrzymano go
ręcznie (`systemctl stop`) w trakcie nocnych przenosin bazy LEX na sda
(`lex-na-sda.service`, 03:35–04:12, kopiowanie 66 GB). Krok LEX kopii czytał
wtedy skasowany (unlink) plik `lex.db` i konkurował o dysk oraz pamięć podręczną
— stąd wydłużenie z ~7 do 45 min i „memory peak 14.4G" (głównie page cache
w cgroup, nie wyciek). Środki po incydencie: `Nice=19`, `IOSchedulingClass=idle`,
`MemoryHigh=8G` w jednostce, `RandomizedDelaySec=300` w timerze, `gzip -1`
dla cloud_data, usunięcie kroków zmigrowanych aplikacji.

## Serwer poczty (Stalwart) — dodane 05.09.2026

Do 5 września baza serwera poczty **nie była objęta żadną kopią** — `danaco-kopia-aplikacji.sh`
zabezpiecza wyłącznie SQLite klientów (`mail-dane`, `core-mail-dane`), a skrzynki, konta, kolejka,
klucze DKIM i cała konfiguracja Stalwarta siedzą w RocksDB (`/opt/danaco/hotmail/dane/rocksdb`).

**Skrypt:** `/usr/local/bin/danaco-kopia-poczty.sh`, timer `danaco-kopia-poczty.timer` (03:30).
**Archiwa:** `hotmail-baza.tar.gz` (RocksDB) i `hotmail-konfig.tar.gz` (hasła, certyfikaty, unit — 0600)
plus `SHA256SUMS`.
**Gdzie:** lokalnie `/opt/danaco-kopie/poczta/<dzień>` (2 dni), zdalnie
`ubuntu@10.66.0.2:/srv/dane/90-kopie-obce-do-wygaszenia-2026-10-05/poczta/<dzień>` (7 dni).

RocksDB pakowana jest przy **zatrzymanej usłudze** (zmierzona przerwa: 8 s) — kopia na gorąco nie
gwarantuje odtworzenia MANIFEST/WAL. Usługa startuje z pułapki `EXIT`, więc awaria skryptu nie
zostawi poczty wyłączonej; `flock` blokuje równoległe biegi.

**Odtwarzanie:**

```bash
sudo systemctl stop danaco-hotmail
sudo mv /opt/danaco/hotmail/dane/rocksdb /opt/danaco/hotmail/dane/rocksdb.przed-odtworzeniem
sudo tar -C /opt/danaco/hotmail -xzf hotmail-baza.tar.gz          # odtwarza dane/rocksdb
sudo chown -R ubuntu:ubuntu /opt/danaco/hotmail/dane/rocksdb
sudo systemctl start danaco-hotmail
```

Konfiguracja (hasła, certyfikaty): `sudo tar -C /opt/danaco/hotmail -xzf hotmail-konfig.tar.gz`.

**Sprawdzenie kopii bez ruszania produkcji** — rozpakować do katalogu tymczasowego, napisać obok
`datastore.json` z tą ścieżką i otworzyć konsolę magazynu:

```bash
printf 'help\nquit\n' | /opt/danaco/hotmail/serwer/stalwart --config <katalog>/datastore.json --console
```

Konsola startuje bez błędu = archiwum jest odtwarzalne (sprawdzone 05.09.2026).
Świeżość kopii pilnuje `danaco-poczta-straznik.py` — zgłasza, gdy najnowsza ma ponad 36 godzin.
