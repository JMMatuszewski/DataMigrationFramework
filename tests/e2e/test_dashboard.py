import os
import shutil

import httpx
import pytest
from playwright.sync_api import Page, expect
from sqlalchemy import text

from data_migration_framework.database.safety import ROOT, local_path
from data_migration_framework.launcher import services

pytestmark = pytest.mark.e2e


@pytest.fixture(scope="session", autouse=True)
def browser_cache():
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(ROOT / ".tmp/browsers")


class Desk:
    def __init__(self, page: Page, url: str):
        self.page = page
        page.goto(url)
        self.see("test · Mutations enabled")

    def navigate(self, title: str) -> None:
        self.page.get_by_text(title, exact=True).first.click()
        expect(self.page.get_by_role("heading", name=title, exact=True)).to_be_visible(
            timeout=15000
        )

    def see(self, label: str) -> None:
        expect(self.page.get_by_text(label, exact=True).first).to_be_visible(timeout=15000)

    def click(self, label: str) -> None:
        self.page.get_by_role("button", name=label, exact=True).click()

    def fill(self, label: str, value: int) -> None:
        field = self.page.get_by_role("spinbutton", name=label, exact=True)
        field.fill(str(value))
        field.press("Tab")


@pytest.fixture
def live(isolated):
    s, engine = isolated
    with engine.connect() as conn:
        schema = conn.scalar(text("select current_schema()"))
    assert s.environment == "test" and schema.startswith("fixture_")
    folder = local_path(s).parent / "reports/tests"
    folder.mkdir(parents=True)
    shutil.copy2(ROOT / "reports/tests/bdd-results.xml", folder / "bdd-results.xml")
    with services(s.model_copy(update={"api_port": 18001, "dashboard_port": 18501}), schema) as (
        api,
        ui,
        children,
    ):
        with httpx.Client(base_url=api + "/api/v1/", timeout=30, trust_env=False) as client:
            assert client.get("health").json()["environment"] == "test"
            yield client, ui
    assert all(c.poll() is not None for c in children)


@pytest.fixture
def populated(live):
    client, ui = live
    r = client.post("source/generate", json=dict(customers=2, accounts=3, transactions=4, rate=0))
    assert r.status_code == 201
    return client, ui


@pytest.fixture
def migrated(populated):
    client, ui = populated
    run = client.post("migrations", json={})
    assert run.status_code == 201
    return client, ui, run.json()["run_id"]


@pytest.fixture
def reconciled(migrated):
    client, ui, key = migrated
    report = client.post("reconciliations", json={"run_id": key})
    assert report.status_code == 201
    return ui, report.json()


def test_overview(page: Page, populated):
    client, ui = populated
    desk = Desk(page, ui)
    desk.see("Source Records")
    desk.see("9")
    desk.see("0")
    assert sum(client.get("target/summary").json().values()) == 0


def test_generate(page: Page, live):
    client, ui = live
    desk = Desk(page, ui)
    desk.navigate("Data Generator")
    desk.fill("Customers", 2)
    desk.fill("Accounts", 1)
    desk.click("Generate data")
    desk.see("Every customer needs an account")
    desk.fill("Customers", 2)
    desk.fill("Accounts", 3)
    desk.fill("Transactions", 4)
    desk.click("Generate data")
    desk.see("Generated 9 records")
    assert client.get("source/summary").json() == dict(customers=2, accounts=3, transactions=4)
    desk.click("Generate data")
    desk.see("Confirm source replacement")


def test_migration(page: Page, populated):
    client, ui = populated
    desk = Desk(page, ui)
    desk.navigate("Migration")
    desk.click("Run migration")
    desk.see("Migration recorded")
    desk.see("Migration: completed")
    assert client.get("target/summary").json() == dict(customers=2, accounts=3, transactions=4)


def test_reconcile(page: Page, migrated):
    client, ui, key = migrated
    desk = Desk(page, ui)
    desk.navigate("Validation")
    desk.click("Run reconciliation")
    desk.see("Reconciliation: PASS")
    desk.see("Historical snapshot: NOT_VERIFIED")
    assert client.get("reconciliations").json()[0]["run_id"] == key


def test_finance(page: Page, reconciled):
    ui, report = reconciled
    desk = Desk(page, ui)
    desk.navigate("Financial Reconciliation")
    for currency in ("EUR", "PLN", "USD"):
        desk.see(currency)
    assert len(report["financial"]) == 15


def test_history(page: Page, migrated):
    _, ui, key = migrated
    desk = Desk(page, ui)
    desk.navigate("Migration History")
    desk.see("Migration: completed")
    desk.see("Associated reports")
    expect(page.get_by_text(key, exact=False).first).to_be_visible()


def test_bdd(page: Page, live):
    _, ui = live
    desk = Desk(page, ui)
    desk.navigate("BDD Test Results")
    desk.see("21 declared scenarios · 41 executable cases")
    desk.see("Passed")
    desk.see("41")


def test_download(page: Page, reconciled):
    import json

    ui, report = reconciled
    desk = Desk(page, ui)
    desk.navigate("Reports")
    with page.expect_download() as download:
        desk.click("Download report.json")
    assert json.loads(download.value.path().read_text(encoding="utf8")) == report
