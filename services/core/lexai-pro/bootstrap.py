#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Danaco Core LexAI Pro — bootstrap serwera MCP (jednym uruchomieniem)
====================================================================

Punkt wejścia z .mcp.json. Gwarantuje, że serwer wstaje w CZYSTYM środowisku bez
ręcznego `pip install`:

  1. jeżeli bieżący Python ma już SDK `mcp` → uruchamia serwer wprost (zero kosztu),
  2. w przeciwnym razie tworzy venv `.danaco-venv` obok tego pliku (jednorazowo),
  3. instaluje `requirements.txt` (ponawia TYLKO gdy plik wymagań się zmienił —
     marker SHA-256 w venv),
  4. odpala serwer interpreterem z venv, przekazując argumenty (np. --selftest),
  5. każdy problem zgłasza czytelnym komunikatem PL na stderr.

Kontrakt transportu stdio: stdout należy DO PROTOKOŁU — bootstrap nie wypisuje na
stdout ani bajta; cała diagnostyka (w tym wyjście pip) idzie na stderr.

Użycie ręczne:  python bootstrap.py [--selftest]
Tryb zdalny:    DANACO_MCP_TRANSPORT=http (streamable HTTP + token Bearer).
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

_KATALOG_GLOWNY = Path(__file__).resolve().parent
_SERVER = _KATALOG_GLOWNY / "serwer" / "server.py"
_WYMAGANIA = _KATALOG_GLOWNY / "requirements.txt"
_VENV = _KATALOG_GLOWNY / ".danaco-venv"
_MARKER = _VENV / ".wymagania.sha256"


def _err(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _python_venv() -> Path:
    if os.name == "nt":
        return _VENV / "Scripts" / "python.exe"
    return _VENV / "bin" / "python"


def _ma_mcp(python: str) -> bool:
    """Czy dany interpreter widzi SDK `mcp` (bez importowania całego pakietu tutaj)."""
    r = subprocess.run(
        [python, "-c", "import importlib.util,sys;"
         "sys.exit(0 if importlib.util.find_spec('mcp') else 1)"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return r.returncode == 0


def _hash_wymagan() -> str:
    return hashlib.sha256(_WYMAGANIA.read_bytes()).hexdigest()


def _zapewnij_venv() -> Path:
    """Venv + zależności. Zwraca ścieżkę interpretera venv albo kończy proces
    czytelnym błędem (kod 3)."""
    py = _python_venv()
    if not py.exists():
        _err(f"Danaco Core LexAI Pro: tworzę środowisko {_VENV.name} (jednorazowo)...")
        r = subprocess.run([sys.executable, "-m", "venv", str(_VENV)],
                           stdout=sys.stderr, stderr=sys.stderr)
        if r.returncode != 0 or not py.exists():
            _err("BLAD: nie udało się utworzyć venv. Sprawdź instalację Pythona "
                 f"({sys.executable}) i uruchom ręcznie:\n  python -m venv \"{_VENV}\"")
            sys.exit(3)
    if not _WYMAGANIA.exists():
        _err(f"BLAD: brak {_WYMAGANIA} — paczka niekompletna.")
        sys.exit(3)
    chcemy = _hash_wymagan()
    mamy = _MARKER.read_text(encoding="utf-8").strip() if _MARKER.exists() else ""
    if chcemy != mamy:
        _err("Danaco Core LexAI Pro: instaluję zależności (requirements.txt) — "
             "pierwszy start może potrwać kilka minut...")
        r = subprocess.run([str(py), "-m", "pip", "install",
                            "--disable-pip-version-check", "-r", str(_WYMAGANIA)],
                           stdout=sys.stderr, stderr=sys.stderr)
        if r.returncode != 0:
            _err("BLAD: pip install nie powiódł się (sieć/proxy/uprawnienia?). "
                 f"Uruchom ręcznie:\n  \"{py}\" -m pip install -r \"{_WYMAGANIA}\"")
            sys.exit(3)
        _MARKER.write_text(chcemy + "\n", encoding="utf-8")
        _err("Danaco Core LexAI Pro: zależności gotowe.")
    return py


def main() -> int:
    if not _SERVER.exists():
        _err(f"BLAD: brak {_SERVER} — paczka niekompletna.")
        return 3
    transport = os.environ.get("DANACO_MCP_TRANSPORT", "").strip().lower() or "stdio"
    if transport == "http":
        _err("Danaco Core LexAI Pro: DANACO_MCP_TRANSPORT=http — start transportu "
             "streamable HTTP (token: DANACO_MCP_TOKEN).")
    elif transport != "stdio":
        _err(f"BLAD: nieznany DANACO_MCP_TRANSPORT={transport!r} — dozwolone: "
             "stdio (domyślny) albo http.")
        return 3
    # ścieżka szybka: bieżący interpreter już ma SDK → żadnego venv
    python = sys.executable if _ma_mcp(sys.executable) else str(_zapewnij_venv())
    if not _ma_mcp(python):
        _err("BLAD: po instalacji zależności nadal brak pakietu 'mcp' — środowisko "
             "wymaga ręcznej diagnozy (python -m pip show mcp).")
        return 3
    # stdio serwera MCP dziedziczone 1:1 (stdout = protokół; nie dotykamy go)
    r = subprocess.run([python, str(_SERVER), *sys.argv[1:]])
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
