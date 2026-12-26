from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from data_migration_framework.api.main import create_app
from data_migration_framework.database.engines import postgres_engine
from data_migration_framework.database.safety import local_path

pytestmark = pytest.mark.api
DATA = dict(customers=5, accounts=6, transactions=10, rate="0")


@pytest.fixture
def options(isolated):
    s, engine = isolated
    with engine.connect() as conn:
        return dict(settings=s, schema=conn.scalar(text("select current_schema()")))


@pytest.fixture
def client(options):
    with TestClient(create_app(**options), base_url="http://testserver/api/v1/") as c:
        yield c


def post(c, path, body):
    response = c.post(path, json=body)
    assert response.status_code == 201, response.text
    return response.json()


def test_workflow(client):
    assert client.get("health").json()["environment"] == "test"
    assert client.get("overview").json()["migration"] is None
    assert client.post("migrations", json={}).status_code == 409
    assert post(client, "source/generate", DATA)["actual"]["accounts"] == 6
    assert client.post("source/generate", json=DATA).status_code == 409
    assert client.get("validation").json()["accounts"]["invalid_or_blocked"] == 0
    run = post(client, "migrations", {})
    assert run["counts"]["transactions"]["inserted"] == 10
    assert post(client, "migrations", {})["counts"]["accounts"]["skipped"] == 6
    assert client.get("migrations?status=completed&limit=1&offset=1").json() == [run]
    assert client.get("migrations/" + run["run_id"]).json() == run
    assert client.get("overview").json()["target"] == client.get("source/summary").json()
    report = post(client, "reconciliations", {"run_id": run["run_id"]})
    assert report["status"] == "PASS" and report["historical_snapshot"] == "NOT_VERIFIED"
    rid = report["reconciliation_id"]
    assert (
        client.get("reconciliations?run_id=" + run["run_id"]).json()[0]["reconciliation_id"] == rid
    )
    assert client.get("reconciliations/" + rid).json() == report
    files = f"reports/{rid}/files"
    assert len(client.get(files).json()) == 6
    assert client.get(files + "/report.json").json() == report
    assert "currency" in client.get(files + "/financial.csv").text
    for name in [".env", "%2e%2e%5c.env", "%2e%2e%2f.env"]:
        assert client.get(files + "/" + name).status_code == 404
    post(client, "source/generate", DATA | dict(confirm_replace=True, seed=1))
    assert client.get("target/summary").json()["transactions"] == 10
    assert post(client, "reconciliations", {"run_id": run["run_id"]})["status"] == "NOT_VERIFIED"


def test_issues(client):
    summary = post(client, "source/generate", DATA | dict(rate="0.8"))
    assert summary["corrupted"] == 16
    run = post(client, "migrations", {})
    assert run["status"] == "completed_with_issues"
    url = "migrations/" + run["run_id"] + "/issues"
    (issue,) = client.get(url + "?limit=1&outcome=rejected").json()
    assert issue["code"] and issue["outcome"] == "rejected"
    assert client.get(url + "?outcome=conflicts").json() == []


def test_penny(client, options):
    post(client, "source/generate", DATA)
    run = post(client, "migrations", {})
    schema = options["schema"]
    with postgres_engine(options["settings"], "migrator").begin() as conn:
        assert schema.startswith("fixture_") and options["settings"].environment == "test"
        conn.exec_driver_sql(f"SET LOCAL search_path TO {schema}")
        assert conn.scalar(text("select current_schema()")) == schema
        conn.exec_driver_sql(
            "UPDATE accounts SET balance_minor=balance_minor+1"
            " WHERE account_id=(SELECT min(account_id) FROM accounts)"
        )
    report = post(client, "reconciliations", dict(run_id=run["run_id"]))
    assert report["status"] == "FAIL"
    assert [f["difference"] for f in report["financial"] if f["status"] == "FAIL"] == [1]


def test_invalid(client):
    for payload in [
        {"path": "secret-input"},
        {"customers": 0},
        {"accounts": 1},
        {"transactions": 100001},
    ]:
        r = client.post("source/generate", json=payload)
        assert r.status_code == 422 and "secret-input" not in r.text
    assert client.get("migrations?limit=101").status_code == 422
    assert client.post("migrations", json={"mapping": "../bad"}).status_code == 422
    for prefix in ("migrations", "reconciliations"):
        assert client.get(f"{prefix}/{uuid4()}").status_code == 404


def test_read_only(options):
    with TestClient(create_app(**options, read_only=True)) as c:
        for path in ["source/generate", "migrations", "reconciliations"]:
            assert c.post("/api/v1/" + path, json={}).status_code == 403
        assert c.get("/docs").status_code == 200
        assert "/api/v1/migrations" in c.get("/openapi.json").json()["paths"]


def test_evidence(client, options):
    route = "testing/bdd/results"
    assert client.get(route).json()["state"] == "missing"
    assert sum(f["cases"] for f in client.get("testing/bdd/features").json()) == 41
    xml = local_path(options["settings"]).parent / "reports/tests/bdd-results.xml"
    xml.parent.mkdir(parents=True)
    xml.write_text("<broken")
    assert client.get(route).json()["state"] == "malformed"
    xml.write_text(
        '<testsuite time="1" tests="1" errors="0" failures="1" skipped="0">'
        '<testcase name="example"><failure/></testcase></testsuite>'
    )
    result = client.get(route).json()
    assert result["state"] == "outdated" and result["totals"]["failures"] == 1


def test_busy_and_storage(client, isolated):
    s, engine = isolated
    with engine.connect() as conn:
        conn.execute(text("select pg_advisory_lock(1749235,2)"))
        assert client.post("source/generate", json=DATA).status_code == 409
    local_path(s).write_bytes(b"invalid storage secret-input")
    result = client.get("health")
    assert result.status_code == 503 and "secret-input" not in result.text
