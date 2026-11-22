# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Infrastruktura prowadzenia akt — wspólne I/O i blokada plikowa
==============================================================

Warstwa niska pod prowadzeniem akt: znacznik czasu, logowanie na stderr
(kanał odczytu jest zarezerwowany dla protokołu serwera), blokada
międzyprocesowa oraz atomowy zapis pliku stanu. Semantyka rejestrów
(nieusuwalność, łańcuch skrótów, sekcje) mieszka w `rejestr_sprawy.py`.

Do scalenia: w docelowym układzie te pomocniki dostarcza warstwa wspólna
serwera (`serwer/wspolne/`). Tu żyją lokalnie, aby domena prowadzenia akt
była uruchamialna i testowalna niezależnie od pozostałych warstw.
"""
from __future__ import annotations

import json
import logging
import os
import random
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# ── log (na stderr — kanał standardowego wyjścia należy do protokołu serwera) ──
_SKONFIGUROWANO = False


def get_logger(nazwa: str) -> logging.Logger:
    global _SKONFIGUROWANO
    if not _SKONFIGUROWANO:
        poziom = os.environ.get("DANACO_LOG_LEVEL", "WARNING").upper()
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S"))
        root = logging.getLogger("danaco")
        root.setLevel(getattr(logging, poziom, logging.WARNING))
        if not root.handlers:
            root.addHandler(handler)
        root.propagate = False
        _SKONFIGUROWANO = True
    krotka = nazwa.split(".")[-1] if nazwa else "akta"
    return logging.getLogger(f"danaco.{krotka}")


_log = get_logger(__name__)


def teraz() -> str:
    """Znacznik czasu wpisu (lokalna strefa, sekundowa precyzja)."""
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


# ── blokada plikowa (test-and-set O_CREAT|O_EXCL, przejęcie osieroconej) ──
_TIMEOUT_S = 3.0
_STALE_S = 30.0
_PROBY = 5
_BACKOFF_START_S = 0.5
_BACKOFF_MAX_S = 8.0
_INTERWAL_SONDY_S = 0.1


def _limit_oczekiwania(domyslny: float = _TIMEOUT_S) -> float:
    surowa = os.environ.get("DANACO_LOCK_TIMEOUT_S", "").strip()
    if surowa:
        try:
            v = float(surowa)
            if v > 0:
                return v
        except ValueError:
            pass
    return domyslny


class BlokadaZajeta(TimeoutError):
    """Blokada nie została zdobyta po wyczerpaniu prób z odczekaniem."""

    def __init__(self, lock: Path, proby: int):
        super().__init__(f"blokada {lock} zajęta po {proby} próbach")
        self.lock = lock
        self.proby = proby


class BlokadaPliku:
    """Blokada międzyprocesowa pliku współdzielonego (context manager).

    Plik blokady `<plik>.lock` powstaje atomowo (O_CREAT|O_EXCL — działa też na
    dyskach synchronizowanych do chmury). Blokada osierocona (starsza niż
    `stale_s`) jest przejmowana atomowo przez zmianę nazwy — wygrywa wyłącznie
    proces, któremu operacja się powiodła. Zwolnienie kasuje plik tylko gdy
    nadal niesie nasz znacznik własności.
    """

    def __init__(self, sciezka: "str | Path", *, timeout_s: Optional[float] = None,
                 stale_s: float = _STALE_S, proby: int = _PROBY,
                 backoff_start_s: float = _BACKOFF_START_S,
                 backoff_max_s: float = _BACKOFF_MAX_S):
        self.lock = Path(str(sciezka) + ".lock")
        self.timeout_s = timeout_s
        self.stale_s = float(stale_s)
        self.proby = max(1, int(proby))
        self.backoff_start_s = float(backoff_start_s)
        self.backoff_max_s = float(backoff_max_s)
        self._zajeta = False
        self._token: Optional[str] = None

    def _przejmij_osierocona(self) -> None:
        przejecie = Path(f"{self.lock}.przejecie-{os.getpid()}-{os.urandom(4).hex()}")
        try:
            os.replace(str(self.lock), str(przejecie))
        except OSError:
            return
        try:
            przejecie.unlink()
        except OSError:
            pass

    def _zajmij_runda(self, timeout_s: float) -> bool:
        koniec = time.monotonic() + timeout_s
        while True:
            try:
                fd = os.open(str(self.lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                token = f"{os.getpid()} {os.urandom(8).hex()} {teraz()}"
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(token)
                self._token = token
                return True
            except FileExistsError:
                try:
                    if time.time() - self.lock.stat().st_mtime > self.stale_s:
                        self._przejmij_osierocona()
                        continue
                except OSError:
                    pass
                if time.monotonic() >= koniec:
                    return False
                time.sleep(_INTERWAL_SONDY_S)

    def zajmij(self) -> bool:
        timeout = _limit_oczekiwania() if self.timeout_s is None else self.timeout_s
        odstep = self.backoff_start_s
        for runda in range(self.proby):
            if self._zajmij_runda(timeout):
                self._zajeta = True
                return True
            if runda + 1 < self.proby:
                pauza = odstep * (0.5 + random.random() * 0.5)
                time.sleep(pauza)
                odstep = min(odstep * 2, self.backoff_max_s)
        return False

    def zwolnij(self) -> None:
        try:
            if self._token is not None:
                try:
                    nadal_nasza = self.lock.read_text(encoding="utf-8") == self._token
                except OSError:
                    nadal_nasza = False
                if nadal_nasza:
                    self.lock.unlink()
                else:
                    _log.warning("blokada %s przejęta przez inny proces — nie kasuję", self.lock)
            else:
                self.lock.unlink()
        except OSError:
            pass
        self._zajeta = False
        self._token = None

    def __enter__(self) -> "BlokadaPliku":
        if not self.zajmij():
            raise BlokadaZajeta(self.lock, self.proby)
        return self

    def __exit__(self, *_exc) -> None:
        if self._zajeta:
            self.zwolnij()


# ── atomowy zapis pliku stanu (JSON) ──
_REPLACE_PROBY = 3
_REPLACE_ODSTEP_S = 0.2


def _fsync_katalog(kat: Path) -> None:
    try:
        fd = os.open(str(kat), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def wczytaj_json(sciezka: "str | Path") -> dict:
    """Surowy odczyt pliku stanu (JSON). Wyjątki parsowania przechodzą wyżej —
    odzysk z kopii bezpieczeństwa jest decyzją warstwy prowadzenia akt."""
    return json.loads(Path(sciezka).read_text(encoding="utf-8"))


def zapisz_json_atomowo(sciezka: "str | Path", dane: dict, *,
                        sciezka_kopii: "str | Path | None" = None,
                        aktualizuj_kopie: bool = True) -> None:
    """Atomowy zapis: plik tymczasowy (z fsync) → kopia bezpieczeństwa z
    dotychczasowego pliku → podmiana z ponowieniem przy chwilowym zajęciu
    uchwytu (klient synchronizacji) → fsync katalogu. Wołający odpowiada za
    blokadę międzyprocesową i za kompletność `dane`."""
    sciezka = Path(sciezka)
    katalog = sciezka.parent
    katalog.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(katalog), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(dane, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        if aktualizuj_kopie and sciezka_kopii is not None and sciezka.exists():
            try:
                shutil.copy2(sciezka, sciezka_kopii)
            except OSError as e:
                _log.warning("aktualizacja kopii %s nieudana: %s", Path(sciezka_kopii).name, e)
        for proba in range(_REPLACE_PROBY + 1):
            try:
                os.replace(tmp, sciezka)
                break
            except PermissionError:
                if proba == _REPLACE_PROBY:
                    raise
                time.sleep(_REPLACE_ODSTEP_S * (proba + 1))
        _fsync_katalog(katalog)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
