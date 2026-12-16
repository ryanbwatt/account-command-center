"""sf_update_opportunity guardrails, with the SF CLI layer (_sf_run) mocked out."""
import tempfile
from pathlib import Path
from types import SimpleNamespace

import server

ME, OTHER = "005ME", "005OTHER"
calls: list[list[str]] = []


def setup(owner=ME):
    calls.clear()
    server._SF_OWNER_ID = ME
    server._SF_TARGET_ORG = "me@example.com"
    server.F["dealhub_quote_id"] = "DH_Quote__c"
    server._SF_AUDIT_LOG = Path(tempfile.mkdtemp()) / "audit.log"
    rec = {"Id": "006X", "Name": "Test Opp", "OwnerId": owner, "StageName": "Prospecting",
           "Amount": 1200.0, "Probability": 10, "DH_Quote__c": None}

    def fake_run(args):
        calls.append(args)
        ok = SimpleNamespace(returncode=0, stderr="")
        if args[:3] == ["sf", "data", "query"]:
            return ok, {"status": 0, "result": {"records": [rec]}}
        if args[:3] == ["sf", "sobject", "describe"]:
            stage = {"name": "StageName", "picklistValues": [
                {"value": "Prospecting", "active": True}, {"value": "Closed Won", "active": True},
                {"value": "Old Stage", "active": False}]}
            return ok, {"status": 0, "result": {"fields": [stage]}}
        return ok, {"status": 0, "result": {"id": "006X"}}

    server._sf_run = fake_run
    server._SF_PICKLIST_CACHE.clear()


def writes():
    return [a for a in calls if a[:3] not in (["sf", "data", "query"], ["sf", "sobject", "describe"])]


def raises(exc, fn, *a, **kw):
    try:
        fn(*a, **kw)
    except exc as e:
        return str(e)
    raise AssertionError(f"expected {exc.__name__}")


def test_refuses_opp_not_owned():
    setup(owner=OTHER)
    msg = raises(PermissionError, server.sf_update_opportunity, "006X", {"NextStep": "x"}, dry_run=False)
    assert "not owned by you" in msg
    assert writes() == []


def test_field_outside_allowlist():
    setup()
    # Only non-allowlisted fields -> rejected outright.
    raises(ValueError, server.sf_update_opportunity, "006X", {"OwnerId": OTHER})
    assert writes() == []
    # Mixed -> non-allowlisted fields are silently dropped, never written.
    out = server.sf_update_opportunity("006X", {"OwnerId": OTHER, "NextStep": "call"}, dry_run=False)
    assert out["fields"] == {"NextStep": "call"}
    assert "OwnerId" not in " ".join(writes()[0])


def test_dry_run_default_returns_diff_no_write():
    setup()
    out = server.sf_update_opportunity("006X", {"Amount": 2400, "NextStep": "send quote"})
    assert out["status"] == "dry_run"
    assert out["diff"] == {"Amount": {"before": 1200.0, "after": 2400.0},
                           "NextStep": {"before": None, "after": "send quote"}}
    assert writes() == []
    assert not server._SF_AUDIT_LOG.exists()


def test_real_write_when_dry_run_false():
    setup()
    out = server.sf_update_opportunity("006X", {"Probability": "50"}, dry_run=False)
    assert out["status"] == "updated" and out["fields"] == {"Probability": 50}
    assert len(writes()) == 1 and "Probability=50" in writes()[0]
    assert server._SF_AUDIT_LOG.exists()


def test_invalid_values_rejected():
    setup()
    for fields in ({"ForecastCategory": "Maybe"}, {"Probability": 150}, {"Probability": "abc"},
                   {"Amount": -1}, {"CloseDate": "12/31/2099"}, {"CloseDate": "2000-01-01"}):
        raises(ValueError, server.sf_update_opportunity, "006X", fields, dry_run=False)
    assert writes() == []



def test_stage_name_validated():
    setup()
    for bad in ("Prospectng", "Old Stage", ""):
        raises(ValueError, server.sf_update_opportunity, "006X", {"StageName": bad}, dry_run=False)
    assert writes() == []
    out = server.sf_update_opportunity("006X", {"StageName": "Closed Won"}, dry_run=False)
    assert out["fields"] == {"StageName": "Closed Won"} and len(writes()) == 1


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
