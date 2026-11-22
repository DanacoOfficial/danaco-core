<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Aktywacja bazy LEX na serwerze

Baza kolekcji źródeł prawa (~40 GB) znajduje się na serwerze. Aby wyszukiwanie
LEX działało, warstwa narzędziowa (serwer MCP) musi uruchomić się na serwerze i
mieć wskazaną ścieżkę bazy. Kod jest gotowy — poniższe kroki to samo wskazanie
bazy i uruchomienie. Polecenia wykonuje się **na serwerze** (przykłady dla
systemu Linux; ścieżki dostosuj do swojego serwera).

## 1. Kod wtyczki na serwerze

Umieść katalog wtyczki na serwerze — przez git albo kopię katalogu:

```bash
# wariant git (gdy repozytorium jest osiągalne dla serwera):
git clone <adres-repozytorium> danaco-core-lexai-pro
cd danaco-core-lexai-pro
# albo aktualizacja istniejącej kopii:
git pull
```

## 2. Środowisko i zależności

```bash
python bootstrap.py            # tworzy .danaco-venv i instaluje zależności
# albo ręcznie:
python -m pip install -r requirements.txt
```

## 3. Wskazanie bazy (najważniejszy krok)

Ustaw zmienną środowiskową na ścieżkę pliku bazy 40 GB na serwerze:

```bash
export DANACO_LEX_DB=/danaco-server/danaco-projects/danaco-core/environments/production/databases/lex/lex.db     # <-- ścieżka faktyczna na serwerze
```

Baza NIE jest pakowana z wtyczką ani rozpakowywana przy starcie — wskazuje ją
wyłącznie ta zmienna.

## 4. Weryfikacja (potwierdzenie, że baza jest widziana)

```bash
DANACO_LEX_DB=/danaco-server/danaco-projects/danaco-core/environments/production/databases/lex/lex.db python serwer/server.py --selftest
```

W wyniku selftestu, w liście dostępności składników, wiersz **`lex_db`** ma
pokazać **`OK`** (a nie `--`). To znaczy, że serwer widzi plik bazy.

Test rzeczywistego zapytania (opcjonalnie, potwierdza trafienia):

```bash
DANACO_LEX_DB=/danaco-server/danaco-projects/danaco-core/environments/production/databases/lex/lex.db python - <<'PY'
import anyio, os, sys, json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
async def main():
    env=dict(os.environ)
    p=StdioServerParameters(command=sys.executable, args=["serwer/server.py"], env=env)
    async with stdio_client(p) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize()
            res=await s.call_tool("lex_szukaj", {"fraza":"oszustwo","limit":3})
            print(json.loads(res.content[0].text)["ok"])
anyio.run(main)
PY
```

Wynik `True` z trafieniami = wyszukiwanie LEX działa na bazie serwerowej.

## 5. Uruchomienie serwera

- **Tryb lokalny dla serwera (stdio):** `python serwer/server.py`
- **Tryb zdalny (klienci łączą się z serwera przez sieć):**

```bash
export DANACO_MCP_TRANSPORT=http
export DANACO_MCP_TOKEN=<token-uwierzytelniający>
python serwer/server.py       # streamable HTTP + nagłówek Bearer
```

Zdrowie serwera: żądanie na ścieżkę `/zdrowie`. Klient lokalny (Claude Code)
łączy się wtedy przez `.mcp.json` w wariancie http (adres i token ze zmiennych
środowiskowych — bez sekretów w pliku).

## Uwaga o zgodności schematu bazy

Moduł został potwierdzony na bazie tej samej rodziny (kolekcja `danaco-lex`) —
zwraca orzeczenia z sygnaturą, sądem, datą, numerem LEX i tezą. Jeżeli baza 40 GB
została zbudowana tym samym budowniczym (ten sam układ tabel: `akty`,
`artykuly`, `orzeczenia`, `komentarze`, indeksy pełnotekstowe FTS5, wektory
znaczeniowe), wskazanie `DANACO_LEX_DB` wystarcza — bez zmian w kodzie. Gdyby
selftest albo zapytanie zwróciło błąd schematu, przekaż treść błędu — dostrojenie
nawigatora do układu bazy jest wtedy drobną korektą.
