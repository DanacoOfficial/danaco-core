#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# =============================================================================
# rotacja-tokenu.sh — rotacja tokenu Bearer serwera MCP Danaco LexAI Pro.
#
# PROBLEM (pojedynczy punkt awarii): token serwera MCP żyje w DWÓCH miejscach:
#   1) /etc/danaco/mcp-lexai-pro.env      → DANACO_MCP_TOKEN=<token> (usługa danaco-mcp)
#   2) ~/.claude.json (mcpServers.danaco-lexai-pro.headers.Authorization)
#                                          → "Bearer <token>"
# Rotacja tylko po jednej stronie = niezgodność ⇒ HTTP 401 ⇒ cicha utrata
# wszystkich narzędzi MCP. Ten skrypt jest JEDNYM ŹRÓDŁEM PRAWDY rotacji:
# aktualizuje oba miejsca spójnie, z kopią zapasową obu przed zmianą.
#
# UŻYCIE:
#   ./rotacja-tokenu.sh [OPCJE] [NOWY_TOKEN]
#     NOWY_TOKEN         nowy token; jeśli pominięty — pytanie interaktywne
#                        (wpisywanie ukryte). Token NIGDY nie trafia do ps/logów
#                        (przekazywany do Pythona przez zmienną środowiskową).
#   OPCJE:
#     -n, --dry-run      próba: pokazuje, co zostałoby zmienione (odciski
#                        skrótów, bez ujawniania tokenu); NIC nie zapisuje.
#     --bez-restartu     nie restartuj usługi danaco-mcp.service po zmianie.
#     --z-healthcheck    po restarcie uruchom healthcheck-mcp.sh (koszt: 1 model).
#     -h, --help         pomoc.
#
# UWAGA: po realnej rotacji serwer MCP (usługa systemd) musi wczytać nowy
# token z .env — dlatego domyślnie wykonujemy restart usługi i sprawdzamy
# is-active. Bez restartu klient miałby już nowy token, a serwer stary ⇒ 401.
#
# BEZPIECZEŃSTWO: kopie zapasowe i pliki tymczasowe mają prawa 600; token nie
# jest wypisywany ani logowany; aktualizacja przez plik tymczasowy + atomowe
# przemianowanie (rename) w obrębie tego samego systemu plików.
#
# Danaco Core CRS / © Danaco Holding Group
# =============================================================================
set -euo pipefail

# ── Ścieżki i stałe ──────────────────────────────────────────────────────────
# Po przeprowadzce (audyt 07.10.2026): plik usługi danaco-mcp na danaco-server.
# Uruchamiać przez sudo (plik root:danaco-lex-api-service 0640). Token do danaco-mcp-lex
# (DANACO_LEX_ZDALNY_TOKEN) jest oddzielny i ta rotacja go nie dotyka.
ENV_MCP="${DANACO_MCP_PLIK_ENV:-/etc/danaco/mcp-lexai-pro.env}"
CLAUDE_JSON="${HOME}/.claude.json"
SERWER_MCP="danaco-lexai-pro"          # nazwa serwera w mcpServers
USLUGA="danaco-mcp.service"
HEALTHCHECK="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/healthcheck-mcp.sh"
TS="$(date +%Y%m%d-%H%M%S)"

DRY_RUN=0
BEZ_RESTARTU=0
Z_HEALTHCHECK=0
NOWY=""

pokaz_pomoc() { sed -n '2,40p' "$0" | sed 's/^# \{0,1\}//'; }

# ── Parsowanie argumentów ────────────────────────────────────────────────────
for arg in "$@"; do
  case "$arg" in
    -n|--dry-run)     DRY_RUN=1 ;;
    --bez-restartu)   BEZ_RESTARTU=1 ;;
    --z-healthcheck)  Z_HEALTHCHECK=1 ;;
    -h|--help)        pokaz_pomoc; exit 0 ;;
    -* )              echo "BŁĄD: nieznana opcja: $arg" >&2; exit 2 ;;
    * )               NOWY="$arg" ;;
  esac
done

# ── Walidacja środowiska ─────────────────────────────────────────────────────
[[ -f "$ENV_MCP" ]]     || { echo "BŁĄD: brak pliku $ENV_MCP" >&2; exit 3; }
# ~/.claude.json jest opcjonalny: aktualizowany tylko, gdy ma wpis mcpServers.$SERWER_MCP.
Z_JSON=0
if [[ -f "$CLAUDE_JSON" ]] && python3 -c 'import json,sys; sys.exit(0 if sys.argv[2] in (json.load(open(sys.argv[1])).get("mcpServers") or {}) else 1)' "$CLAUDE_JSON" "$SERWER_MCP" 2>/dev/null; then
  Z_JSON=1
else
  echo "  (~/.claude.json bez wpisu $SERWER_MCP — aktualizuję tylko $ENV_MCP)"
fi
command -v python3 >/dev/null || { echo "BŁĄD: brak python3" >&2; exit 3; }

# ── Pobranie tokenu ──────────────────────────────────────────────────────────
if [[ -z "$NOWY" ]]; then
  read -r -s -p "Nowy token MCP (wpisywanie ukryte): " NOWY
  echo
fi

# ── Walidacja tokenu ─────────────────────────────────────────────────────────
if [[ ${#NOWY} -lt 32 ]]; then
  echo "BŁĄD: token za krótki (min. 32 znaki, podano ${#NOWY})." >&2; exit 4
fi
if [[ ! "$NOWY" =~ ^[A-Za-z0-9._~+/=-]+$ ]]; then
  echo "BŁĄD: token zawiera niedozwolone znaki (dozwolone: A-Z a-z 0-9 . _ ~ + / = -)." >&2
  exit 4
fi

# ── Pliki tymczasowe (ten sam katalog co cel → atomowy mv) ───────────────────
ENV_TMP="${ENV_MCP}.rotacja.$$"
JSON_TMP="${CLAUDE_JSON}.rotacja.$$"
sprzataj() { rm -f "$ENV_TMP" "$JSON_TMP" 2>/dev/null || true; }
trap sprzataj EXIT

# ── Odciski skrótów (do pokazania zmiany BEZ ujawniania tokenu) ───────────────
export DANACO_NOWY_TOKEN="$NOWY"
python3 - "$ENV_MCP" "$CLAUDE_JSON" "$SERWER_MCP" <<'PY'
import hashlib, json, os, re, sys
env_path, claude_path, serwer = sys.argv[1:4]

def odcisk(tok: str) -> str:
    if not tok:
        return "(brak)"
    return "sha256:" + hashlib.sha256(tok.encode()).hexdigest()[:12] + f" (dł. {len(tok)})"

# Aktualny token w .env
stary_env = ""
for ln in open(env_path, encoding="utf-8"):
    m = re.match(r'^\s*DANACO_MCP_TOKEN\s*=(.*)$', ln)
    if m:
        stary_env = m.group(1).strip()
        break

# Aktualny token w ~/.claude.json (po zdjęciu prefiksu "Bearer ")
stary_json = ""
try:
    d = json.load(open(claude_path, encoding="utf-8"))
    auth = d.get("mcpServers", {}).get(serwer, {}).get("headers", {}).get("Authorization", "")
    stary_json = auth[7:] if auth.startswith("Bearer ") else auth
except Exception as e:
    print(f"  ~/.claude.json: NIE UDAŁO SIĘ ODCZYTAĆ ({e})")

nowy = os.environ["DANACO_NOWY_TOKEN"]
print("  Stan obecny:")
print(f"    .env             DANACO_MCP_TOKEN : {odcisk(stary_env)}")
print(f"    ~/.claude.json   Authorization    : {odcisk(stary_json)}")
zgodne = (stary_env and stary_env == stary_json)
print(f"    zgodność obecna  : {'TAK' if zgodne else 'NIE (rozjazd!)'}")
print("  Po rotacji (oba miejsca):")
print(f"    nowy token       : {odcisk(nowy)}")
PY

# ── Przygotowanie plików tymczasowych (oba naraz) ────────────────────────────
python3 - "$ENV_MCP" "$CLAUDE_JSON" "$SERWER_MCP" "$ENV_TMP" "$JSON_TMP" <<'PY'
import json, os, re, sys
env_path, claude_path, serwer, env_tmp, json_tmp = sys.argv[1:6]
tok = os.environ["DANACO_NOWY_TOKEN"]

# --- .env: podmiana wyłącznie linii DANACO_MCP_TOKEN, reszta bez zmian ---
zrodlo = open(env_path, encoding="utf-8").read().splitlines(keepends=True)
wynik, znalezione = [], False
for ln in zrodlo:
    if re.match(r'^\s*DANACO_MCP_TOKEN\s*=', ln):
        koniec = "\n" if ln.endswith("\n") else ""
        wynik.append(f"DANACO_MCP_TOKEN={tok}{koniec}")
        znalezione = True
    else:
        wynik.append(ln)
if not znalezione:
    sys.exit("BŁĄD: nie znaleziono linii DANACO_MCP_TOKEN w .env — przerwano.")
fd = os.open(env_tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
os.write(fd, "".join(wynik).encode("utf-8")); os.close(fd)

# --- ~/.claude.json: podmiana wyłącznie Authorization, reszta pliku bez zmian ---
if not os.path.isfile(claude_path):
    print("  Pominięto ~/.claude.json (brak pliku).")
    sys.exit(0)
d = json.load(open(claude_path, encoding="utf-8"))
ms = d.get("mcpServers")
if not isinstance(ms, dict) or serwer not in ms:
    print("  Pominięto ~/.claude.json (brak wpisu serwera).")
    sys.exit(0)
ms[serwer].setdefault("headers", {})["Authorization"] = f"Bearer {tok}"
fd = os.open(json_tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
os.write(fd, (json.dumps(d, indent=2, ensure_ascii=False) + "\n").encode("utf-8")); os.close(fd)
print("  Przygotowano pliki tymczasowe (.env i ~/.claude.json) — spójnie.")
PY

# ── Tryb próbny: nic nie zapisujemy ──────────────────────────────────────────
if [[ "$DRY_RUN" -eq 1 ]]; then
  echo
  echo "TRYB PRÓBNY (--dry-run): NIE zapisano żadnych zmian."
  echo "  Zaktualizowane zostałyby OBA miejsca tym samym tokenem:"
  echo "    · $ENV_MCP  (DANACO_MCP_TOKEN)"
  echo "    · $CLAUDE_JSON  (mcpServers.$SERWER_MCP.headers.Authorization)"
  echo "  Przy realnym uruchomieniu: kopie .audyt-bezp.$TS + restart $USLUGA."
  exit 0
fi

# ── Kopie zapasowe (obok oryginałów, prawa 600) ──────────────────────────────
KOPIA_ENV="${ENV_MCP}.audyt-bezp.${TS}"
KOPIA_JSON="${CLAUDE_JSON}.audyt-bezp.${TS}"
cp -p "$ENV_MCP" "$KOPIA_ENV";      chmod 600 "$KOPIA_ENV"
[[ "$Z_JSON" -eq 1 ]] && { cp -p "$CLAUDE_JSON" "$KOPIA_JSON";  chmod 600 "$KOPIA_JSON"; }
echo "  Kopie zapasowe:"
echo "    $KOPIA_ENV"
echo "    $KOPIA_JSON"

# ── Atomowa podmiana obu plików; przy błędzie — przywrócenie spójności ────────
chmod 600 "$ENV_TMP"; [[ "$Z_JSON" -eq 1 ]] && chmod 600 "$JSON_TMP"
if ! mv -f "$ENV_TMP" "$ENV_MCP"; then
  echo "BŁĄD: nie udało się zaktualizować .env — brak zmian." >&2; exit 5
fi
if [[ "$Z_JSON" -eq 1 ]] && ! mv -f "$JSON_TMP" "$CLAUDE_JSON"; then
  echo "BŁĄD: .env zmienione, ale ~/.claude.json NIE — przywracam .env z kopii." >&2
  cp -p "$KOPIA_ENV" "$ENV_MCP"
  echo "Przywrócono .env do stanu sprzed rotacji (spójność zachowana)." >&2
  exit 5
fi
echo "  Zaktualizowano OBA miejsca spójnie."

# ── Restart usługi, aby serwer wczytał nowy token ────────────────────────────
if [[ "$BEZ_RESTARTU" -eq 0 ]]; then
  echo "  Restart usługi $USLUGA ..."
  sudo systemctl restart "$USLUGA"
  sleep 2
  STAN="$(systemctl is-active "$USLUGA" || true)"
  echo "  systemctl is-active $USLUGA → $STAN"
  if [[ "$STAN" != "active" ]]; then
    echo "OSTRZEŻENIE: usługa nie jest 'active' po restarcie — sprawdź journalctl." >&2
  fi
else
  echo "  Pominięto restart (--bez-restartu). PAMIĘTAJ: serwer użyje nowego"
  echo "  tokenu dopiero po: sudo systemctl restart $USLUGA"
fi

# ── Opcjonalny healthcheck z perspektywy klienta ─────────────────────────────
if [[ "$Z_HEALTHCHECK" -eq 1 && -x "$HEALTHCHECK" ]]; then
  echo "  Healthcheck po rotacji ..."
  "$HEALTHCHECK" || echo "OSTRZEŻENIE: healthcheck zgłosił problem — sprawdź MCP." >&2
fi

echo "Rotacja zakończona."
