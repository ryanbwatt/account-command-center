"""Demo account-hub: the same tool names as server.py, answered from demo/book.json.

Lets anyone try the workspace with zero credentials: no Salesforce, Gong or Jira.
Writes go through the real server's validator and the same owner check, and are
never persisted (dry_run=False returns what *would* have been written).

  uv run python demo_server.py            # http on 127.0.0.1:19234, like server.py
  uv run python demo_server.py --stdio    # for plugin installs / `claude mcp add`
  uv run python demo_server.py --selftest
"""
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from fastmcp import FastMCP

import server as real  # reuse the real write validator, not a copy of it

BOOK_PATH = Path(__file__).resolve().parent.parent / "demo" / "book.json"
mcp = FastMCP("account-hub")


def _shift(obj, days: int):
    """Move every ISO date in the book by `days` so the demo always looks current."""
    if isinstance(obj, dict):
        return {k: _shift(v, days) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_shift(v, days) for v in obj]
    if isinstance(obj, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}(T.*)?", obj):
        d = datetime.strptime(obj[:10], "%Y-%m-%d").date() + timedelta(days=days)
        return d.isoformat() + obj[10:]
    if isinstance(obj, str) and re.fullmatch(r"\d{4}-\d{2}", obj):  # usage month
        y, m = map(int, obj.split("-"))
        m += round(days / 30.4)
        y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
        return f"{y:04d}-{m:02d}"
    return obj


def load_book(today: date | None = None) -> dict:
    raw = json.loads(BOOK_PATH.read_text())
    days = ((today or date.today()) - date.fromisoformat(raw["anchor"])).days
    return _shift(raw, days)


BOOK = load_book()
ME = BOOK["me"]["id"]


def _acct(account_id: str) -> dict:
    for a in BOOK["accounts"]:
        if a["id"] == account_id:
            return a
    raise ValueError(f"No account {account_id!r}. Use sf_search_accounts to find the Id.")


def _opp(opportunity_id: str) -> tuple[dict, dict]:
    for a in BOOK["accounts"]:
        for o in a["opportunities"]:
            if o["Id"] == opportunity_id:
                return a, o
    raise ValueError(f"No opportunity {opportunity_id!r}")


def _opp_out(a: dict, o: dict) -> dict:
    return {**o, "AccountId": a["id"], "Account": {"Name": a["name"]},
            "Owner": {"Name": BOOK["users"][o["OwnerId"]]}}


@mcp.tool()
def sf_search_accounts(name: str, limit: int = 10) -> list[dict]:
    """Search accounts by name. Returns [{id, name, type, owner, arr}]."""
    hits = [a for a in BOOK["accounts"] if name.lower() in a["name"].lower()] or \
           [a for a in BOOK["accounts"] if any(w in a["name"].lower() for w in name.lower().split())]
    return [{"id": a["id"], "name": a["name"], "type": a["type"],
             "owner": BOOK["users"][a["owner_id"]], "arr": a["arr"]} for a in hits[:limit]]


@mcp.tool()
def sf_get_account(account_id: str) -> dict:
    """Account details: ARR, MRR, contract dates, renewal date, owner, industry."""
    a = _acct(account_id)
    keep = ("id", "name", "type", "industry", "arr", "mrr", "contract_start", "contract_end", "renewal_date")
    return {**{k: a[k] for k in keep}, "owner": BOOK["users"][a["owner_id"]]}


@mcp.tool()
def sf_get_opportunities(account_id: str, limit: int = 20) -> list[dict]:
    """Open and recently closed opportunities for an account."""
    a = _acct(account_id)
    return [_opp_out(a, o) for o in a["opportunities"][:limit]]


@mcp.tool()
def sf_get_contacts(account_id: str, limit: int = 20) -> list[dict]:
    """Key contacts for an account (Name, Title, Email, LastActivityDate, role)."""
    return _acct(account_id)["contacts"][:limit]


@mcp.tool()
def sf_get_my_opportunities(stage_filter: str = "", type_filter: list[str] | None = None,
                            quarters_ahead: int | None = None, limit: int = 50) -> list[dict]:
    """All open opportunities owned by the configured user."""
    out = [_opp_out(a, o) for a in BOOK["accounts"] for o in a["opportunities"]
           if o["OwnerId"] == ME and stage_filter.lower() in o["StageName"].lower()
           and (not type_filter or o["Type"] in type_filter)]
    return sorted(out, key=lambda o: o["CloseDate"])[:limit]


@mcp.tool()
def sf_update_opportunity(opportunity_id: str, fields: dict, dry_run: bool = True) -> dict:
    """Update fields on an opportunity YOU OWN. Same guardrails as the real hub:
    owner check, field allowlist, validation, dry_run=True returns a before/after diff.
    Demo mode never persists: dry_run=False reports what would have been written."""
    a, o = _opp(opportunity_id)
    if o["OwnerId"] != ME:
        raise PermissionError(
            f"Refused: {o['Name']} is owned by {BOOK['users'][o['OwnerId']]}, not you. "
            f"The hub only writes to opportunities you own.")
    payload = real._sf_validate_write(fields)
    diff = {k: {"before": o.get(k), "after": v} for k, v in payload.items()}
    if dry_run:
        return {"status": "dry_run", "opportunity_id": opportunity_id, "name": o["Name"], "diff": diff}
    return {"status": "demo_not_persisted", "opportunity_id": opportunity_id, "would_write": payload}


@mcp.tool()
def usage_get_monthly(account_id: str) -> dict:
    """Monthly consumption vs. commit for an account: months[{month, used, by_use_case}],
    commit_per_month, seats {licensed, active_30d}, use_cases[{name, stage, sponsor}],
    rate_limit_events_30d. Returns available=false when no usage feed is mapped."""
    a = _acct(account_id)
    if not a["usage"]:
        return {"account_id": account_id, "available": False,
                "reason": "No usage feed is mapped for this account."}
    return {"account_id": account_id, "available": True, **a["usage"]}


@mcp.tool()
def gong_search_calls(account_name: str, days_back: int = 90, limit: int = 10) -> list[dict]:
    """Recent recorded calls for an account. Returns [{id, title, date, duration_mins, parties, brief, url}]."""
    cutoff = (date.today() - timedelta(days=days_back)).isoformat()
    out = [{k: c[k] for k in ("id", "title", "date", "duration_mins", "parties", "brief", "url")} | {"account": a["name"]}
           for a in BOOK["accounts"] if account_name.lower() in a["name"].lower()
           for c in a["calls"] if c["date"][:10] >= cutoff]
    return out[:limit]


@mcp.tool()
def gong_get_call_highlights(call_id: str) -> dict:
    """Brief, numbered key points and next steps (with owners) for one call."""
    for a in BOOK["accounts"]:
        for c in a["calls"]:
            if c["id"] == call_id:
                return {**c, "account": a["name"]}
    return {"error": f"Call {call_id} not found"}


@mcp.tool()
def gong_get_call_transcript(call_id: str) -> dict:
    """Demo calls have highlights only; the verbatim transcript is not stored."""
    return {**gong_get_call_highlights(call_id), "transcript_available": False}


@mcp.tool()
def jira_search(jql: str, limit: int = 20) -> list[dict]:
    """Search tickets with a JQL query. Demo matches on the account name or key prefix in the query."""
    q = jql.lower()
    return [t | {"account": a["name"]} for a in BOOK["accounts"]
            if a["name"].lower() in q or a["name"].split()[0].lower() in q
            for t in a["tickets"]][:limit]


def _selftest() -> None:
    b = load_book(date(2026, 12, 19))
    assert b["accounts"][0]["renewal_date"] == "2027-06-30"
    assert load_book(date(2027, 1, 18))["accounts"][0]["renewal_date"] == "2027-07-30"
    assert sf_search_accounts("meridian")[0]["id"] == "001DEMO00000000A"
    assert usage_get_monthly("001DEMO00000000D")["available"] is False
    try:
        sf_update_opportunity("006DEMO0000000E1", {"StageName": "Closed Won"})
        raise AssertionError("owner check did not fire")
    except PermissionError:
        pass
    r = sf_update_opportunity("006DEMO0000000B1", {"NextStep": "Intro call with Raj", "OwnerId": "x"})
    assert r["status"] == "dry_run" and list(r["diff"]) == ["NextStep"], r  # OwnerId silently dropped
    try:
        sf_update_opportunity("006DEMO0000000B1", {"Probability": 140})
        raise AssertionError("validator did not fire")
    except ValueError:
        pass
    assert jira_search('text ~ "Halcyon Health"')[0]["key"] == "HAL-88"
    print("demo selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    elif "--stdio" in sys.argv:
        mcp.run()
    else:
        mcp.run(transport="http", host="127.0.0.1", port=19234)
