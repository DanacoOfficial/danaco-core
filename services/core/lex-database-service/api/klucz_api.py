#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Danaco LEX — zarządzanie kluczami API B2B (zadanie 13, v1)
==========================================================
Klucze dostępowe dla odbiorców zewnętrznych API LEX: w bazie przechowywany
jest WYŁĄCZNIE skrót SHA-256 — klucz jawny pojawia się jeden raz, na wyjściu
polecenia `generuj`, i nie da się go odtworzyć. Limity dzienne egzekwuje
api_lex.py (licznik w lex_api_uzycie, doba wg Europe/Warsaw).

Użycie:
    python3 klucz_api.py generuj NAZWA [--limit 1000]
    python3 klucz_api.py lista
    python3 klucz_api.py wylacz ID
"""
from __future__ import annotations

import argparse
import hashlib
import secrets
import sqlite3
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

SCIEZKA_BAZY = "/srv/danaco/baza-lex/dane/lex.db"

DDL_KLUCZE = """
CREATE TABLE IF NOT EXISTS lex_api_klucze(
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    klucz_hash    TEXT NOT NULL UNIQUE,
    nazwa         TEXT NOT NULL,
    limit_dzienny INTEGER NOT NULL DEFAULT 1000,
    aktywny       INTEGER NOT NULL DEFAULT 1,
    utworzono     TEXT NOT NULL DEFAULT (datetime('now'))
)"""
DDL_UZYCIE = """
CREATE TABLE IF NOT EXISTS lex_api_uzycie(
    klucz_id INTEGER NOT NULL REFERENCES lex_api_klucze(id),
    dzien    TEXT NOT NULL,
    licznik  INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (klucz_id, dzien)
)"""


def polacz(sciezka: str) -> sqlite3.Connection:
    """Połączenie robocze (mode=rw — bez tworzenia pliku przy literówce);
    busy_timeout obowiązkowy: równolegle trwa import do lex.db."""
    con = sqlite3.connect(f"file:{sciezka}?mode=rw", uri=True)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA busy_timeout=120000")
    with con:
        con.execute(DDL_KLUCZE)
        con.execute(DDL_UZYCIE)
    return con


def generuj(argumenty) -> int:
    if argumenty.limit < 1:
        print("BŁĄD: limit dzienny musi być dodatni.", file=sys.stderr)
        return 1
    # przedrostek dlx_ ułatwia rozpoznanie klucza w konfiguracjach klientów
    klucz_jawny = "dlx_" + secrets.token_urlsafe(32)
    skrot = hashlib.sha256(klucz_jawny.encode("utf-8")).hexdigest()
    con = polacz(argumenty.db)
    with con:
        kursor = con.execute(
            "INSERT INTO lex_api_klucze(klucz_hash, nazwa, limit_dzienny) "
            "VALUES(?,?,?)", (skrot, argumenty.nazwa, argumenty.limit))
    print(f"Utworzono klucz {kursor.lastrowid} „{argumenty.nazwa}” "
          f"(limit dzienny: {argumenty.limit}).")
    print("Klucz jawny (WYŚWIETLANY TYLKO TERAZ — zapisz go po stronie "
          "odbiorcy):")
    print(klucz_jawny)
    con.close()
    return 0


def lista(argumenty) -> int:
    con = polacz(argumenty.db)
    # doba rozliczeniowa jak w api_lex.py: Europe/Warsaw (nie UTC serwera)
    dzien = datetime.now(ZoneInfo("Europe/Warsaw")).strftime("%Y-%m-%d")
    wiersze = con.execute(
        "SELECT k.id, k.nazwa, k.limit_dzienny, k.aktywny, k.utworzono, "
        "       COALESCE((SELECT u.licznik FROM lex_api_uzycie u "
        "                 WHERE u.klucz_id = k.id AND u.dzien = ?), "
        "                0) AS dzis "
        "FROM lex_api_klucze k ORDER BY k.id", (dzien,)).fetchall()
    if not wiersze:
        print("Brak kluczy API.")
        return 0
    print(f"{'ID':>4}  {'NAZWA':<28} {'LIMIT/D':>8} {'DZIŚ':>6} "
          f"{'AKTYWNY':<8} UTWORZONO")
    for w in wiersze:
        print(f"{w['id']:>4}  {w['nazwa']:<28.28} {w['limit_dzienny']:>8} "
              f"{w['dzis']:>6} {('tak' if w['aktywny'] else 'NIE'):<8} "
              f"{w['utworzono']}")
    con.close()
    return 0


def wylacz(argumenty) -> int:
    con = polacz(argumenty.db)
    with con:
        kursor = con.execute(
            "UPDATE lex_api_klucze SET aktywny = 0 WHERE id = ?",
            (argumenty.id,))
    if kursor.rowcount == 0:
        print(f"BŁĄD: brak klucza o id {argumenty.id}.", file=sys.stderr)
        return 1
    print(f"Wyłączono klucz {argumenty.id}.")
    con.close()
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Danaco LEX — zarządzanie kluczami API B2B")
    parser.add_argument("--db", default=SCIEZKA_BAZY,
                        help="ścieżka bazy lex.db")
    podzial = parser.add_subparsers(dest="polecenie", required=True)

    p_generuj = podzial.add_parser("generuj", help="nowy klucz API")
    p_generuj.add_argument("nazwa", help="nazwa odbiorcy klucza")
    p_generuj.add_argument("--limit", type=int, default=1000,
                           help="limit żądań na dobę (domyślnie 1000)")
    p_generuj.set_defaults(czynnosc=generuj)

    p_lista = podzial.add_parser("lista", help="wykaz kluczy")
    p_lista.set_defaults(czynnosc=lista)

    p_wylacz = podzial.add_parser("wylacz", help="wyłączenie klucza")
    p_wylacz.add_argument("id", type=int)
    p_wylacz.set_defaults(czynnosc=wylacz)

    argumenty = parser.parse_args()
    sys.exit(argumenty.czynnosc(argumenty))


if __name__ == "__main__":
    main()
