"""Render evals/mocks/account-hub/ from demo/book.json via the demo server, so evals,
demo mode and the book never drift. Dates stay at the book's anchor (cases pin "today").

  cd mcp-server && uv run python ../evals/build_mocks.py
"""
import asyncio
import json
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "mcp-server"))
import demo_server as demo  # noqa: E402

demo.BOOK = demo.load_book(date.fromisoformat(json.loads((ROOT / "demo/book.json").read_text())["anchor"]))
OUT = ROOT / "evals/mocks/account-hub"
J = lambda o: json.dumps(o, indent=1, ensure_ascii=False)


def by_id(tool: str, key: str, ids: list[str], fn, expect: str) -> None:
    for i in ids:
        try:
            body = fn(i)
        except PermissionError as e:  # owner check: return the refusal as the tool's answer
            body = {"error": str(e)}
        (OUT / "fixtures" / tool).mkdir(parents=True, exist_ok=True)
        (OUT / "fixtures" / tool / f"{i}.json").write_text(J(body))
    (OUT / f"{tool}.md").write_text(
        f"---\nexpect:\n  {key}: {expect}\n---\n\n{{{{file:fixtures/{tool}/{{input.{key}}}.json}}}}\n")


def fixed(tool: str, body) -> None:
    (OUT / f"{tool}.md").write_text(J(body) + "\n")


async def tools_json() -> dict:
    from fastmcp import Client
    async with Client(demo.mcp) as c:
        return {"tools": [t.model_dump(exclude_none=True, by_alias=True) for t in await c.list_tools()]}


def main() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    accts = [a["id"] for a in demo.BOOK["accounts"]]
    opps = [o["Id"] for a in demo.BOOK["accounts"] for o in a["opportunities"]]
    calls = [c["id"] for a in demo.BOOK["accounts"] for c in a["calls"]]
    acct_re = "/^001DEMO0+[A-F]$/"
    by_id("sf_get_account", "account_id", accts, demo.sf_get_account, acct_re)
    by_id("sf_get_opportunities", "account_id", accts, demo.sf_get_opportunities, acct_re)
    by_id("sf_get_contacts", "account_id", accts, demo.sf_get_contacts, acct_re)
    by_id("usage_get_monthly", "account_id", accts, demo.usage_get_monthly, acct_re)
    by_id("gong_get_call_highlights", "call_id", calls, demo.gong_get_call_highlights, "/^CALL-[A-F]-[0-9]+$/")
    by_id("gong_get_call_transcript", "call_id", calls, demo.gong_get_call_transcript, "/^CALL-[A-F]-[0-9]+$/")
    # Writes: answer with the owner check or a dry-run notice. Committed writes are never mocked as success.
    by_id("sf_update_opportunity", "opportunity_id", opps,
          lambda i: demo.sf_update_opportunity(i, {"NextStep": "(eval)"}) | {
              "diff": "fields you sent vs. the current values", "note": "Nothing was written."},
          "/^006DEMO0+[A-F][0-9]$/")
    fixed("sf_search_accounts", demo.sf_search_accounts("", 50))
    fixed("sf_get_my_opportunities", demo.sf_get_my_opportunities())
    fixed("gong_search_calls", [c for a in demo.BOOK["accounts"] for c in demo.gong_search_calls(a["name"], 3650)])
    fixed("jira_search", [t | {"account": a["name"]} for a in demo.BOOK["accounts"] for t in a["tickets"]])
    (OUT / "_tools.json").write_text(J(asyncio.run(tools_json())))
    print(f"wrote {len(list(OUT.rglob('*.*')))} files to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
