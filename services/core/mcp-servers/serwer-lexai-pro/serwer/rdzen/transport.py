# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
Przełącznik transportu serwera: stdio ↔ streamable HTTP (Bearer)
================================================================

Ten sam serwer FastMCP w dwóch trybach, wybieranych zmienną środowiskową
DANACO_MCP_TRANSPORT:

  • stdio (domyślny) — lokalnie/offline; uruchamiany wprost przez server.py,
  • http            — streamable HTTP jako aplikacja ASGI za middleware
                      uwierzytelniającym tokenem Bearer (wdrożenie na VPS).

Konfiguracja przez zmienne środowiskowe (BEZ sekretów w plikach repozytorium):
  DANACO_MCP_TRANSPORT  "http" włącza transport HTTP (brak/"stdio" = stdio),
  DANACO_MCP_TOKEN      wymagany token Bearer operatora (pusty = odmowa startu),
  DANACO_MCP_HOST       domyślnie 127.0.0.1 (świadomie NIE 0.0.0.0 — ekspozycję
                        na świat robi wyłącznie reverse-proxy),
  DANACO_MCP_PORT       domyślnie 8765,
  DANACO_OAUTH_DB       opcjonalna ścieżka bazy tokenów OAuth (sqlite, tabela
                        `tokens`) — gdy ustawiona, middleware akceptuje TAKŻE
                        ważne tokeny dostępowe OAuth.

ROZDZIAŁ UPRAWNIEŃ (odczyt vs zapis):
  • token statyczny operatora (DANACO_MCP_TOKEN) = pełny dostęp odczyt+zapis;
  • token OAuth z zakresem odczytu  = WYŁĄCZNIE narzędzia RO;
  • token OAuth z zakresem zapisu    = także narzędzia RW (modyfikujące stan).
  Token bez zakresu zapisu dostaje na narzędziu RW odpowiedź BRAK_UPRAWNIEN_ZAPISU
  (egzekucja przez kontekst odpowiedzi; middleware ustawia go per żądanie).

Kontrakt błędu autoryzacji: 401 {"ok": false, "powod": "BRAK_AUTORYZACJI"}.
Wyjątek od tokenu: GET /zdrowie → 200 {"ok": true} (healthcheck reverse-proxy).
"""
from __future__ import annotations

import hmac
import json
import os
import sqlite3
import sys
import time

from .odpowiedz import ustaw_dostep_zapisu, zresetuj_dostep_zapisu

DOMYSLNY_HOST = "127.0.0.1"
DOMYSLNY_PORT = 8765
DOMYSLNA_SCIEZKA = "/mcp"
SCIEZKA_ZDROWIA = "/zdrowie"

_BLAD_PUSTY_TOKEN = (
    "DANACO_MCP_TOKEN jest pusty — tryb http wymaga tokenu Bearer. Ustaw zmienną "
    "środowiskową DANACO_MCP_TOKEN (np. wynik `openssl rand -hex 32`) i uruchom ponownie.")


def _err(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


async def _odpowiedz_json(send, status: int, tresc: dict) -> None:
    """Minimalna odpowiedź JSON na poziomie ASGI (bez zależności od API frameworka)."""
    cialo = json.dumps(tresc, ensure_ascii=False).encode("utf-8")
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"application/json; charset=utf-8"),
                            (b"content-length", str(len(cialo)).encode("ascii"))]})
    await send({"type": "http.response.body", "body": cialo})


class AutoryzacjaBearer:
    """Middleware ASGI: każde żądanie HTTP musi nieść `Authorization: Bearer
    <token>`; porównanie stało-czasowe (hmac.compare_digest). Brak lub zły token
    → 401 z kontraktową odpowiedzią odmowy. Jedyny wyjątek: GET /zdrowie. Zakresy
    nie-HTTP (lifespan, websocket) przechodzą bez zmian."""

    #: zakres wymagany od tokenu OAuth (najwęższy wystarczający do odczytu)
    WYMAGANY_ZAKRES_ODCZYTU = "danaco.read"
    #: zakres wymagany do operacji modyfikujących (RW)
    ZAKRES_ZAPISU = "danaco.write"

    #: aliasy ścieżki przepisywane na kanoniczną ścieżkę MCP (np. gdy klient
    #: wskazuje /engine, a serwer/reverse-proxy montują streamable HTTP pod /mcp)
    _ALIASY_SCIEZKI = ("/engine",)

    def __init__(self, app, token: str, oauth_db: str = "",
                 sciezka_mcp: str = DOMYSLNA_SCIEZKA):
        if not (token or "").strip():
            raise ValueError(_BLAD_PUSTY_TOKEN)
        self._app = app
        self._token = token.strip()
        self._oauth_db = (oauth_db or "").strip()
        self._sciezka_mcp = (sciezka_mcp or DOMYSLNA_SCIEZKA).rstrip("/") or DOMYSLNA_SCIEZKA

    def _zakres_oauth(self, okaziciel: str) -> "set[str] | None":
        """Zwraca ZBIÓR zakresów ważnego tokenu dostępowego OAuth z bazy (sqlite,
        tabela `tokens`: token, kind, scopes, expires_at) albo None, gdy token
        nieważny. Każdy problem (brak bazy/tabeli/zły schemat) = None, nigdy
        wyjątek — autoryzacja nie może wywrócić serwera (fail-closed)."""
        if not self._oauth_db or not okaziciel:
            return None
        try:
            con = sqlite3.connect(f"file:{self._oauth_db}?mode=ro", uri=True, timeout=2)
            try:
                row = con.execute(
                    "SELECT scopes, expires_at FROM tokens"
                    " WHERE token=? AND kind='access'", (okaziciel,)).fetchone()
            finally:
                con.close()
        except sqlite3.Error:
            return None
        if not row:
            return None
        scopes, wygasa = (row[0] or ""), row[1]
        if wygasa is not None:
            try:
                if float(wygasa) < time.time():
                    return None
            except (TypeError, ValueError):
                return None
        zbior = set(scopes.split())
        return zbior if self.WYMAGANY_ZAKRES_ODCZYTU in zbior else None

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        # przepisz alias ścieżki na kanoniczną /mcp
        _sc = scope.get("path", "")
        for _alias in self._ALIASY_SCIEZKI:
            if _sc == _alias or _sc.startswith(_alias + "/"):
                scope = dict(scope)
                scope["path"] = self._sciezka_mcp + _sc[len(_alias):]
                break
        if (scope.get("method") == "GET"
                and scope.get("path", "").rstrip("/") == SCIEZKA_ZDROWIA):
            await _odpowiedz_json(send, 200, {"ok": True})
            return
        # Sondy OAuth discovery (.well-known/*) MUSZĄ przejść bez tokenu — inaczej
        # handshake konektora pada na 401, zanim token w ogóle powstanie.
        if (scope.get("method") == "GET"
                and scope.get("path", "").startswith("/.well-known/")):
            await self._app(scope, receive, send)
            return
        autoryzacja = ""
        for nazwa, wartosc in scope.get("headers") or []:
            if nazwa == b"authorization":
                autoryzacja = wartosc.decode("latin-1")
                break
        schemat, _, okaziciel = autoryzacja.partition(" ")
        okaziciel = okaziciel.strip()
        statyczny_ok = (schemat.lower() == "bearer"
                        and hmac.compare_digest(okaziciel, self._token))
        # Token statyczny (operator) = pełny dostęp odczyt+zapis. Token OAuth
        # autoryzuje zapis tylko z zakresem zapisu; sam odczyt = wyłącznie RO.
        dostep_zapisu = True
        if not statyczny_ok:
            zakresy = self._zakres_oauth(okaziciel) if schemat.lower() == "bearer" else None
            if zakresy is None:
                await _odpowiedz_json(send, 401,
                                      {"ok": False, "powod": "BRAK_AUTORYZACJI"})
                return
            dostep_zapisu = self.ZAKRES_ZAPISU in zakresy
        token_cv = ustaw_dostep_zapisu(dostep_zapisu)
        try:
            await self._app(scope, receive, send)
        finally:
            zresetuj_dostep_zapisu(token_cv)


def zbuduj_aplikacje_http(token: str, host: str = DOMYSLNY_HOST, port: int = DOMYSLNY_PORT,
                          sciezka: str = DOMYSLNA_SCIEZKA, serwer=None, oauth_db: str = ""):
    """Aplikacja ASGI transportu streamable HTTP: serwer Danaco Core LexAI Pro
    (ten sam katalog narzędzi co stdio) opakowany middleware AutoryzacjaBearer.
    Pusty token = ValueError (odmowa startu). `serwer` pozwala podać już
    zbudowany FastMCP (server.py buduje go raz)."""
    if not (token or "").strip():
        raise ValueError(_BLAD_PUSTY_TOKEN)
    if serwer is None:
        from .budowa import zbuduj_serwer
        from .kontekst import KontekstSerwera
        serwer = zbuduj_serwer(KontekstSerwera())
    serwer.settings.host = host
    serwer.settings.port = port
    serwer.settings.streamable_http_path = sciezka
    # Ochrona przed przewiązaniem DNS przepuszcza domyślnie tylko 127.0.0.1/localhost.
    # Gdy serwer nasłuchuje na adresie łącza prywatnego, jego własna nazwa musi być
    # wpisana jawnie — inaczej odsyła 421 Misdirected Request.
    _dozwolone = [w.strip() for w in
                  os.environ.get("DANACO_MCP_DOZWOLONE_HOSTY", "").split(",") if w.strip()]
    if _dozwolone:
        try:
            from mcp.server.transport_security import TransportSecuritySettings
            serwer.settings.transport_security = TransportSecuritySettings(
                allowed_hosts=_dozwolone,
                allowed_origins=[f"{s}://{w}" for w in _dozwolone for s in ("http", "https")])
        except Exception:      # starsze SDK nie zna tego ustawienia — pomijamy
            pass
    return AutoryzacjaBearer(serwer.streamable_http_app(), token.strip(),
                             oauth_db=oauth_db, sciezka_mcp=sciezka)


def konfiguracja_z_env() -> dict:
    """Konfiguracja transportu HTTP ze zmiennych środowiskowych (domyślne: host
    127.0.0.1, port 8765, ścieżka /mcp). Token NIE jest tu walidowany (robi to
    budowa aplikacji)."""
    surowy_port = os.environ.get("DANACO_MCP_PORT", "").strip() or str(DOMYSLNY_PORT)
    try:
        port = int(surowy_port)
    except ValueError:
        raise ValueError(
            f"DANACO_MCP_PORT={surowy_port!r} nie jest liczbą — podaj numer portu "
            f"(domyślnie {DOMYSLNY_PORT}).") from None
    return {"token": os.environ.get("DANACO_MCP_TOKEN", ""),
            "host": os.environ.get("DANACO_MCP_HOST", "").strip() or DOMYSLNY_HOST,
            "port": port,
            "sciezka": DOMYSLNA_SCIEZKA,
            "oauth_db": os.environ.get("DANACO_OAUTH_DB", "").strip()}


def uruchom_http(serwer=None) -> int:
    """Start transportu streamable HTTP (uvicorn — zależność SDK mcp).
    Konfiguracja z env; każdy problem = czytelny komunikat PL na stderr i kod
    wyjścia 3. Stdout pozostaje czysty."""
    try:
        cfg = konfiguracja_z_env()
        app = zbuduj_aplikacje_http(cfg["token"], host=cfg["host"], port=cfg["port"],
                                    sciezka=cfg["sciezka"], serwer=serwer, oauth_db=cfg["oauth_db"])
    except ValueError as e:
        _err(f"BLAD: {e}")
        return 3
    try:
        import uvicorn
    except ModuleNotFoundError:
        _err("BLAD: brak pakietu 'uvicorn' (zależność SDK mcp) — zainstaluj zależności: "
             "python -m pip install -r requirements.txt")
        return 3
    _err(f"Danaco Core LexAI Pro: transport streamable HTTP na "
         f"http://{cfg['host']}:{cfg['port']}{cfg['sciezka']} "
         f"(autoryzacja: Bearer; healthcheck: GET {SCIEZKA_ZDROWIA}).")
    # Dłuższy keep-alive dla zadań ciężkich (OCR/LibreOffice). Sesje streamable-HTTP
    # są STANOWE — skalowanie poziome wymaga lepkich sesji na reverse-proxy.
    uvicorn.run(app, host=cfg["host"], port=cfg["port"], log_level="info", timeout_keep_alive=120)
    return 0
