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
    server.F["quote_id"] = "Quote_Id__c"
    server._SF_AUDIT_LOG = Path(tempfile.mkdtemp()) / "audit.log"
    rec = {"Id": "006X", "Name": "Test Opp", "OwnerId": owner, "StageName": "Prospecting",
           "Amount": 1200.0, "Probability": 10, "Quote_Id__c": None}

    def fake_run(args):
        calls.append(args)
        ok = SimpleNamespace(returncode=0, stderr="")
        if args[:3] == ["sf", "data", "query"]:
            return ok, {"status": 0, "result": {"records": [rec]}}
        return ok, {"status": 0, "result": {"id": "006X"}}

    server._sf_run = fake_run


def writes():
    return [a for a in calls if a[:3] != ["sf", "data", "query"]]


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


def test_usage_sums_tenants_and_reports_missing_feed():
    server.F.update(account_usage="AU__c", month="Month__c", tenant_monthly_usage="TMU__c",
                    account="Acct__c", bandwidth_combined_gb="BW__c", average_storage_gb="ST__c")
    rows = [{"AU__r": {"Month__c": "11/1/2026"}, "BW__c": 10, "ST__c": 1},
            {"AU__r": {"Month__c": "11/1/2026"}, "BW__c": 5, "ST__c": 2}]
    server._sf_query = lambda soql: {"records": rows}
    out = server.usage_get_monthly("001X")
    assert out["months"] == [{"month": "2026-11", "metrics": {"bandwidth_combined_gb": 15.0, "average_storage_gb": 3.0}}], out
    del server.F["tenant_monthly_usage"]
    assert server.usage_get_monthly("001X")["available"] is False


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
