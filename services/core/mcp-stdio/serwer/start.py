# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Punkt uruchomienia serwera MCP Danaco LexAI Pro.

Tryby transportu (zmienna środowiskowa DANACO_MCP_TRANSPORT):
    stdio (domyślny)  — praca lokalna, uruchomienie przez klienta MCP,
    http              — usługa systemd za odwrotnym proxy (HTTPS),
                        wymaga tokenu: DANACO_MCP_TOKEN (żądania bez
                        prawidłowego nagłówka Authorization są odrzucane).

Dane uwierzytelniające wyłącznie w pliku .env usługi — nigdy w kodzie.
"""
from __future__ import annotations

import hmac
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from serwer.modul_glowny.budowa_serwera import zbuduj_serwer  # noqa: E402


def main() -> None:
    mcp = zbuduj_serwer()
    tryb = os.environ.get("DANACO_MCP_TRANSPORT", "stdio").strip().lower()

    if tryb == "http":
        import uvicorn

        token = os.environ.get("DANACO_MCP_TOKEN", "")
        if not token:
            print("Odmowa uruchomienia: brak DANACO_MCP_TOKEN dla trybu http.",
                  file=sys.stderr)
            sys.exit(1)

        aplikacja_mcp = mcp.streamable_http_app()

        async def aplikacja(zakres, odbior, wyslij):
            if zakres["type"] == "http":
                naglowki = dict(zakres.get("headers") or [])
                podany = naglowki.get(b"authorization", b"").decode()
                # Porównanie stałoczasowe — bez podatności na atak czasowy.
                if not hmac.compare_digest(podany, f"Bearer {token}"):
                    await wyslij({"type": "http.response.start", "status": 401,
                                  "headers": [(b"content-type", b"text/plain")]})
                    await wyslij({"type": "http.response.body",
                                  "body": b"Brak uprawnienia."})
                    return
            await aplikacja_mcp(zakres, odbior, wyslij)

        adres = os.environ.get("DANACO_MCP_ADRES", "127.0.0.1")
        port = int(os.environ.get("DANACO_MCP_PORT", "8760"))
        uvicorn.run(aplikacja, host=adres, port=port, workers=1)
    else:
        mcp.run()


if __name__ == "__main__":
    main()
