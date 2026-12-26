"""Check displayed table values in-process using a real disposable HTTP backend."""

import httpx
import pytest
from sqlalchemy import text
from streamlit.testing.v1 import AppTest

from data_migration_framework.launcher import services

pytestmark = pytest.mark.api


def render_dashboard() -> None:
    # AppTest copies the entry point. Load the real module on each simulated rerun.
    from runpy import run_module

    run_module("data_migration_framework.dashboard.app")


def test_dashboard_evidence(isolated, monkeypatch):
    s, engine = isolated
    with engine.connect() as conn:
        schema = conn.scalar(text("select current_schema()"))
    # Only the in-process UI needs overrides. The launcher passes explicit child settings.
    with services(s.model_copy(update={"api_port": 18001, "dashboard_port": 18501}), schema) as (
        api,
        _,
        _children,
    ):
        monkeypatch.setenv("DMF_ENVIRONMENT", "test")
        monkeypatch.setenv("DMF_API_PORT", "18001")
        with httpx.Client(base_url=api + "/api/v1/", trust_env=False, timeout=30) as c:
            assert c.get("health").json()["environment"] == "test"
            assert (
                c.post(
                    "source/generate",
                    json={"customers": 4, "accounts": 5, "transactions": 20, "rate": 0.2},
                ).status_code
                == 201
            )
            run = c.post("migrations", json={}).json()
            report = c.post("reconciliations", json={"run_id": run["run_id"]}).json()
        ui = AppTest.from_function(render_dashboard, default_timeout=20).run()
        assert not ui.exception and ui.metric[0].value == "29"

        def visit(name: str) -> None:
            ui.radio[0].set_value(name).run()
            assert not ui.exception and not ui.error

        visit("Migration History")
        assert ui.dataframe[0].value.loc["customers", "source"] == 4
        visit("Validation")
        assert ui.dataframe[0].value.loc["total", "source"] == 29
        visit("Financial Reconciliation")
        assert len(ui.dataframe) == 3
        for table in ui.dataframe:
            for row in table.value.to_dict("records"):
                expected = next(
                    v
                    for v in report["financial"]
                    if v["currency"] == row["currency"] and v["metric"] == row["metric"]
                )
                assert row == {k: str(v) for k, v in expected.items()}
        visit("BDD Test Results")
        assert any("missing" in m.value for m in ui.markdown)
        visit("Reports")
        assert len(ui.get("download_button")) == 6
        visit("Data Generator")
        assert ui.metric[0].value == "4"
        visit("Migration")
        ui.button[0].click().run()
        assert ui.dataframe[0].value.loc["transactions", "source"] == 20
