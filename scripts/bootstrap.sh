#!/usr/bin/env bash
# SessionStart check: prerequisites, MCP server, Salesforce auth.
# Prints MISSING / WARN / CONFIG_MISSING lines for Claude to act on (see CLAUDE.md).
# With no config.local.json (or ACC_DEMO=1) it starts the demo hub on the fictional book in demo/.
set -uo pipefail

CC_DIR="$(cd "$(dirname "$0")/.." && pwd)"
MCP_PORT=19234
LOGS_DIR="$CC_DIR/logs"
mkdir -p "$LOGS_DIR"

if ! command -v uv &>/dev/null; then
  echo "MISSING: uv — install from https://docs.astral.sh/uv/ (brew install uv), then restart the session"
  exit 0
fi

if [ "${ACC_DEMO:-}" = 1 ] || [ ! -f "$CC_DIR/config.local.json" ]; then
  MODE=demo; SERVER=demo_server.py
else
  MODE=live; SERVER=server.py
fi

up() { curl -so /dev/null "http://localhost:$MCP_PORT/" 2>/dev/null; }
if up; then
  echo "MCP: already running on port $MCP_PORT (stop it with: kill \$(cat .mcp-server.pid) to switch modes)"
else
  (cd "$CC_DIR/mcp-server" && nohup uv run python "$SERVER" 2>"$LOGS_DIR/mcp-server.log" >/dev/null & echo $! > "$CC_DIR/.mcp-server.pid")
  for _ in $(seq 1 15); do up && break; sleep 1; done
  up && echo "MCP: started ($MODE)" || echo "WARN: MCP server failed to start — check logs/mcp-server.log"
fi

if [ "$MODE" = demo ]; then
  echo ""
  echo "=== Account Command Center — DEMO MODE ==="
  echo "  A fictional book of six accounts (demo/book.json). Nothing here is real and nothing is written."
  echo "  Try:  /book-radar   ·   /account-brief Meridian Bank   ·   /account-plan Quillon Legal"
  echo "        \"push the Halcyon Health renewal to March 29\"   (watch the dry-run diff)"
  echo "  Go live: cp config.example.json config.local.json and fill it in (README → Setup)."
  exit 0
fi

# ── Live mode: Salesforce auth ────────────────────────────────────────────────
_cfg() { python3 -c "import json; print(json.load(open('$CC_DIR/config.local.json')).get('$1',''))" 2>/dev/null; }
SF_USERNAME="$(_cfg sf_username)"
SF_INSTANCE="$(_cfg sf_instance)"
if ! command -v sf &>/dev/null; then
  echo "SF_AUTH: MISSING — install the Salesforce CLI: brew install sf"
elif [ -z "$SF_USERNAME" ]; then
  echo "CONFIG_MISSING: sf_username in config.local.json"
elif sf data query --query "SELECT Id FROM Account LIMIT 1" --target-org "$SF_USERNAME" --json &>/dev/null; then
  echo "SF_AUTH: OK ($SF_USERNAME)"
else
  echo "SF_AUTH: session expired — run: sf org login web --instance-url https://${SF_INSTANCE:-login.salesforce.com}"
fi
[ -f "$CC_DIR/.env.mcp" ] || echo "WARN: no .env.mcp — Gong falls back to the Salesforce sync; Jira/Confluence tools are off"

echo ""
echo "=== Account Command Center — Session Ready ==="
echo "  Start with /book-radar, or /account-brief <account>."
