#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Procedura zdarzeniowa: ochrona nieusuwalności rejestrów
=======================================================

Zdarzenie poprzedzające wykonanie narzędzia (PreToolUse). Odrzuca — niezależnie
od użytego narzędzia — każdą próbę zmiany albo usunięcia wcześniejszego wpisu
rejestru prowadzonego wyłącznie przez dopisywanie:

- Rejestr Sprawy (`.danaco-rejestr` i jego archiwa, `rejestr-sprawy.md`),
- Mapa Sprawy (`mapa-sprawy.md`),
- Repertorium (`repertorium.jsonl`),
- Dziennik Korespondencji (`dziennik-korespondencji.jsonl`),
- dziennik czynności warstwy technicznej (`.danaco-log` i archiwa).

Każda próba jest odnotowywana: w centralnym rejestrze prób naruszenia oraz — gdy
próba dotyczy akt konkretnej sprawy — dodatkowym wpisem w Rejestrze Sprawy tej
sprawy. Decyzja: odmowna. Wpisy do rejestrów wolno składać wyłącznie
przeznaczonymi do tego narzędziami (dopisywanie), nie zaś edycją/nadpisaniem
pliku ani poleceniem powłoki.

Zasada bezpieczeństwa: przy niejednoznacznym albo nieczytelnym wejściu procedura
przepuszcza czynność (nie blokuje pracy); odmawia wyłącznie przy jednoznacznie
wykrytej próbie naruszenia nieusuwalnego rejestru.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

# Nazwy plików rejestrów nieusuwalnych (dopisywanych) — pełne nazwy i przedrostki archiwów.
_CHRONIONE_PELNE = {
    ".danaco-rejestr", "rejestr-sprawy.md", "mapa-sprawy.md",
    "repertorium.jsonl", "dziennik-korespondencji.jsonl", ".danaco-log",
}
_CHRONIONE_PRZEDROSTKI = (".danaco-rejestr.archiwum-", ".danaco-log.archiwum-")

# Destrukcyjne czasowniki/operatory powłoki wobec pliku (nadpisanie/usunięcie/przeniesienie).
_RE_RM = re.compile(r"\b(rm|del|erase|unlink|shred|truncate)\b", re.IGNORECASE)
_RE_MV = re.compile(r"\b(mv|move|ren|rename)\b", re.IGNORECASE)
_RE_SED_INPLACE = re.compile(r"\bsed\b[^\n|]*-i", re.IGNORECASE)
_RE_NADPISANIE = re.compile(r"(?<![>|])>(?!>)")  # '>' nadpisujące, nie '>>' (dopisanie) ani '>|'


def _teraz() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _chroniony(nazwa: str) -> bool:
    n = (nazwa or "").strip()
    if n in _CHRONIONE_PELNE:
        return True
    return any(n.startswith(p) for p in _CHRONIONE_PRZEDROSTKI)


def _chronione_w_tekscie(tekst: str) -> list[str]:
    """Nazwy chronionych rejestrów wymienione w tekście (polecenie powłoki)."""
    trafienia = []
    for token in re.split(r"[\s'\"=;|&()]+", tekst or ""):
        nazwa = Path(token.replace("\\", "/")).name
        if _chroniony(nazwa):
            trafienia.append(token)
    return trafienia


def _katalog_kancelarii() -> Path:
    surowy = os.environ.get("DANACO_KANCELARIA_KATALOG", "").strip()
    baza = Path(surowy) if surowy else (Path.home() / ".danaco-kancelaria")
    try:
        baza.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return baza


def _odnotuj_centralnie(zapis: dict) -> None:
    """Dopisuje próbę naruszenia do centralnego rejestru prób (łańcuch skrótów)."""
    plik = _katalog_kancelarii() / "proby-naruszenia.jsonl"
    poprzedni = None
    try:
        for linia in reversed(plik.read_text(encoding="utf-8").splitlines()):
            if linia.strip():
                poprzedni = json.loads(linia)
                break
    except (OSError, json.JSONDecodeError):
        poprzedni = None
    zapis = dict(zapis)
    zapis["ts"] = _teraz()
    zapis["seq"] = (int(poprzedni.get("seq", 0)) + 1) if poprzedni else 1
    zapis["poprzedni_skrot"] = poprzedni.get("skrot", "") if poprzedni else ""
    bez = {k: v for k, v in zapis.items() if k != "skrot"}
    zapis["skrot"] = hashlib.sha256(
        json.dumps(bez, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    try:
        with plik.open("a", encoding="utf-8") as f:
            f.write(json.dumps(zapis, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _katalog_sprawy(sciezka: str) -> "Path | None":
    """Teczka sprawy dla ścieżki chronionego pliku: katalog nadrzędny podfolderu
    stanu (`rejestr/` w bieżącym układzie albo stary `.danaco-akta/`), o ile
    ścieżka leży w jego obrębie."""
    podfolder_rejestr = os.environ.get("DANACO_PODFOLDER_REJESTR", "").strip() or "rejestr"
    katalogi_stanu = {podfolder_rejestr, ".danaco-akta"}
    try:
        p = Path(sciezka).resolve()
    except OSError:
        return None
    for rodzic in [p, *p.parents]:
        if rodzic.name in katalogi_stanu:
            return rodzic.parent
    return None


def _odnotuj_w_rejestrze_sprawy(sciezka: str, narzedzie: str, powod: str) -> bool:
    """Best-effort: dopisuje wpis o próbie naruszenia do Rejestru Sprawy sprawy,
    której dotyczy ścieżka (jeśli da się ją ustalić i zaimportować warstwę akt)."""
    teczka = _katalog_sprawy(sciezka)
    if teczka is None:
        return False
    katalog_glowny = Path(__file__).resolve().parent.parent  # katalog wtyczki
    if str(katalog_glowny) not in sys.path:
        sys.path.insert(0, str(katalog_glowny))
    try:
        from serwer.narzedzia.akta.rejestr_sprawy import Akta
    except Exception:
        return False
    try:
        Akta(teczka, "?").dopisz_rejestr(
            "PROBA_NARUSZENIA_NIEUSUWALNOSCI", etap="OchronaAkt",
            szczegoly={"narzedzie": narzedzie, "sciezka": sciezka, "powod": powod})
        return True
    except Exception:
        return False


def _odmow(powod: str, sciezka: str, narzedzie: str) -> None:
    """Odnotowuje próbę i zwraca decyzję odmowną w kontrakcie PreToolUse."""
    _odnotuj_centralnie({"zdarzenie": "PROBA_NARUSZENIA", "narzedzie": narzedzie,
                         "sciezka": sciezka, "powod": powod})
    odnotowano_w_sprawie = _odnotuj_w_rejestrze_sprawy(sciezka, narzedzie, powod)
    komunikat = (
        f"Odmowa: {powod} Rejestry prowadzone przez dopisywanie (Rejestr Sprawy, "
        f"Mapa Sprawy, Repertorium, Dziennik Korespondencji) są nieusuwalne i "
        f"niezmienialne — wcześniejszego wpisu nie wolno zmienić ani usunąć. Nowe "
        f"treści składaj wyłącznie narzędziami dopisującymi. Próbę odnotowano"
        + (" w Rejestrze Sprawy oraz w centralnym rejestrze prób." if odnotowano_w_sprawie
           else " w centralnym rejestrze prób.")
    )
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": komunikat,
    }}, ensure_ascii=False))
    sys.exit(0)


def main() -> None:
    # Wyjście decyzji musi być w UTF-8 (odczytuje je serwer) — na Windows domyślne
    # kodowanie konsoli psułoby polskie znaki uzasadnienia odmowy.
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    try:
        wejscie = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)  # nieczytelne wejście — nie blokuj pracy
    narzedzie = wejscie.get("tool_name", "")
    we = wejscie.get("tool_input", {}) or {}

    # Narzędzia zmiany/tworzenia pliku: Write nadpisuje, Edit/MultiEdit modyfikuje.
    if narzedzie in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        sciezka = we.get("file_path") or we.get("notebook_path") or ""
        nazwa = Path(str(sciezka).replace("\\", "/")).name
        if not _chroniony(nazwa):
            sys.exit(0)
        if narzedzie == "Write":
            # nadpisanie istniejącego rejestru = zniszczenie wcześniejszych wpisów
            if Path(sciezka).exists():
                _odmow("nadpisanie istniejącego rejestru nieusuwalnego.", sciezka, narzedzie)
            sys.exit(0)  # utworzenie nowego pliku rejestru dozwolone
        _odmow("zmiana wcześniejszych wpisów rejestru nieusuwalnego.", sciezka, narzedzie)

    # Polecenia powłoki: destrukcja wobec chronionego pliku (usunięcie/nadpisanie/przeniesienie).
    if narzedzie == "Bash":
        polecenie = we.get("command", "") or ""
        trafienia = _chronione_w_tekscie(polecenie)
        if not trafienia:
            sys.exit(0)
        destrukcyjne = (_RE_RM.search(polecenie) or _RE_MV.search(polecenie)
                        or _RE_SED_INPLACE.search(polecenie) or _RE_NADPISANIE.search(polecenie))
        if destrukcyjne:
            _odmow("usunięcie, nadpisanie albo przeniesienie rejestru nieusuwalnego poleceniem powłoki.",
                   trafienia[0], narzedzie)
        sys.exit(0)

    sys.exit(0)


if __name__ == "__main__":
    main()
