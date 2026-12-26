"""Display synthetic data only through the versioned HTTP interface."""

import os
from decimal import Decimal

import httpx
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Migration desk", layout="wide")
HOST = "api" if os.getenv("DMF_ENVIRONMENT") == "demo" else "127.0.0.1"
BASE = f"http://{HOST}:{int(os.getenv('DMF_API_PORT', '8001'))}/api/v1/"
OUTCOMES = ["inserted", "skipped", "rejected", "conflicts"]


def request(route: str, body: dict | None = None, *, file: bool = False):
    with httpx.Client(base_url=BASE, timeout=180, trust_env=False) as client:
        if body is None:
            response = client.get(route)
        else:
            with st.spinner("Processing request…"):
                response = client.post(route, json=body)
    if response.is_error:
        st.error(response.json().get("detail", "Request failed"))
        st.stop()
    return response.content if file else response.json()


def metrics(values: dict) -> None:
    for col, (label, value) in zip(st.columns(len(values)), values.items(), strict=True):
        col.metric(label.title(), f"{value:,}" if isinstance(value, int) else value, border=True)


def populations() -> None:
    info = request("overview")
    for name in ("source", "target"):
        st.subheader(name.title() + " · current records")
        metrics(info[name])


def outcomes(run: dict) -> None:
    st.write(f"Migration: {run['status']}")
    st.caption(f"{run['run_id']} · {run['duration_ms']} ms")
    if run["error"]:
        st.error(run["error"])
    if run["counts"]:
        frame = pd.DataFrame.from_dict(run["counts"], orient="index")
        metrics({k: int(frame[k].sum()) for k in OUTCOMES})
        st.dataframe(frame)
        st.bar_chart(frame[OUTCOMES], stack=True)


def overview() -> None:
    info = request("overview")
    metrics(
        {
            "Source records": sum(info["source"].values()),
            "Target records": sum(info["target"].values()),
            "Latest reconciliation": (info["reconciliation"] or {}).get("status", "None"),
        }
    )
    st.subheader("Current populations")
    st.dataframe(pd.DataFrame({k: info[k] for k in ("source", "target")}))
    if info["migration"]:
        st.subheader("Latest migration · historical outcomes")
        outcomes(info["migration"])
    if info["reconciliation"]:
        quality = request("reconciliations/" + info["reconciliation"]["reconciliation_id"])[
            "quality"
        ]
        if quality:
            st.subheader("Latest source quality")
            st.bar_chart(
                pd.DataFrame(quality)
                .T.reindex(columns=["direct_invalid", "blocked"], fill_value=0)
                .fillna(0)
            )
    tests(False)


def generator() -> None:
    st.subheader("Current source")
    current = st.empty()
    with current.container():
        metrics(request("source/summary"))
    st.caption("Direct edits include formatting. Rejections may also affect dependent records.")
    with st.form("generation", clear_on_submit=True):
        n = st.number_input("Customers", 1, 10000, 1000)
        a = st.number_input("Accounts", 1, 20000, 1500)
        t = st.number_input("Transactions", 0, 100000, 10000)
        seed = st.number_input("Seed", 0, 2147483647, 42)
        pct = st.number_input("Invalid data percentage", 0, 100, 5)
        confirm = st.checkbox("Replace existing source only. Keep all target records.")
        if st.form_submit_button("Generate data", disabled=locked, type="primary"):
            if a < n:
                st.error("Every customer needs an account")
                return
            result = request(
                "source/generate",
                dict(
                    customers=n,
                    accounts=a,
                    transactions=t,
                    seed=seed,
                    rate=str(Decimal(pct) / 100),
                    confirm_replace=confirm,
                ),
            )
            st.success(f"Generated {sum(result['actual'].values())} records")
            st.json(result)
            with current.container():
                metrics(result["actual"])


def migration() -> None:
    current = st.empty()
    with current.container():
        populations()
    st.caption("Insert only. Identical records are skipped and conflicts preserve existing data.")
    if st.button("Validate source"):
        st.dataframe(pd.DataFrame(request("validation")).T)
    with st.form("migration"):
        mapping = st.selectbox("Mapping", ["banking"])
        batch = st.number_input("Batch size", 1, 5000, 500)
        if st.form_submit_button("Run migration", disabled=locked, type="primary"):
            run = request("migrations", dict(batch_size=batch, mapping=mapping))
            st.success("Migration recorded")
            outcomes(run)
            with current.container():
                populations()
            st.caption("Open Migration History for issues or Validation for reconciliation.")


def choose_run() -> str:
    status = st.selectbox(
        "Migration status", ["all", "completed", "completed_with_issues", "failed", "running"]
    )
    page = st.number_input("Run page", 1, value=1)
    runs = request(
        f"migrations?offset={(page - 1) * 20}" + ("" if status == "all" else "&status=" + status)
    )
    if not runs:
        st.info("No migrations on this page")
        st.stop()
    return st.selectbox("Migration run", [r["run_id"] for r in runs])


def history() -> None:
    key = choose_run()
    run = request("migrations/" + key)
    outcomes(run)
    st.json({k: run[k] for k in ("started", "finished", "fingerprint", "mapping")})
    st.subheader("Rejections and conflicts")
    entity = st.selectbox("Entity", ["all", "customers", "accounts", "transactions"])
    kind = st.selectbox("Outcome", ["all", "conflicts", "rejected"])
    page = st.number_input("Issue page", 1, value=1)
    query = f"migrations/{key}/issues?offset={(page - 1) * 50}"
    for field, v in [("entity", entity), ("outcome", kind)]:
        if v != "all":
            query += f"&{field}={v}"
    st.dataframe(request(query))
    st.subheader("Associated reports")
    st.dataframe(request("reconciliations?run_id=" + key))


def choose_report(run: str = "") -> str:
    page = st.number_input("Report page", 1, value=1)
    reports = request(
        f"reconciliations?offset={(page - 1) * 20}" + ("&run_id=" + run if run else "")
    )
    if not reports:
        st.info("No reports on this page")
        st.stop()
    return st.selectbox("Report", [r["reconciliation_id"] for r in reports])


def validation() -> None:
    run = choose_run()
    if st.button("Run reconciliation", type="primary", disabled=locked):
        report = request("reconciliations", {"run_id": run})
        st.info("Reconciliation saved")
    else:
        report = request("reconciliations/" + choose_report(run))
    st.subheader("Reconciliation: " + report["status"])
    st.caption(report["reconciliation_id"])
    st.write("Historical snapshot: " + report["historical_snapshot"])
    for note in report["limitations"]:
        st.warning(note)
    st.json({k: report[k] for k in ("checks", "source_hash", "mapping_hash")})
    for k in ("statistics", "quality"):
        st.subheader(k.title())
        st.dataframe(pd.DataFrame(report[k]).T)
    items = report["discrepancies"]
    st.subheader(f"Discrepancies · {len(items)}")
    if items:
        for field in ("entity", "check", "severity"):
            chosen = st.selectbox(field.title(), ["all", *sorted({r[field] for r in items})])
            if chosen != "all":
                items = [r for r in items if r[field] == chosen]
        st.dataframe(pd.DataFrame([{k: str(v) for k, v in r.items()} for r in items]))


def financial() -> None:
    rows = request("reconciliations/" + choose_report())["financial"]
    st.caption(
        "Exact minor units except counts. Matching totals can conceal individual differences."
    )
    if not rows:
        st.info("Financial comparison unavailable")
    for code in sorted({r["currency"] for r in rows}):
        st.subheader(code)
        st.dataframe(
            pd.DataFrame([{k: str(v) for k, v in r.items()} for r in rows if r["currency"] == code])
        )


def tests(detail: bool = True) -> None:
    st.subheader("Latest available BDD evidence")
    result = request("testing/bdd/results")
    st.write("Report: " + result["state"])
    if result["totals"]:
        metrics(result["totals"])
        st.caption(f"Modified {result['modified']} · {result['duration']} s · not a live check")
    if detail:
        features = request("testing/bdd/features")
        st.write(
            f"{sum(len(f['scenarios']) for f in features)} declared scenarios ·"
            f" {sum(f['cases'] for f in features)} executable cases"
        )
        st.dataframe(result["cases"])
        for f in features:
            with st.expander(f["name"]):
                st.code(f["content"], language="gherkin")


def downloads() -> None:
    route = f"reports/{choose_report()}/files"
    names = request(route)
    if len(names) < 6:
        st.warning("Some exports are missing")
    for name in names:
        st.download_button(
            "Download " + name,
            request(route + "/" + name, file=True),
            file_name=name,
            on_click="ignore",
        )


pages = {
    "Overview": overview,
    "Data Generator": generator,
    "Migration": migration,
    "Validation": validation,
    "Financial Reconciliation": financial,
    "Migration History": history,
    "BDD Test Results": tests,
    "Reports": downloads,
}
st.sidebar.title("Migration desk")
st.sidebar.caption("Synthetic banking data")
selected = st.sidebar.radio("Workspace", list(pages))
st.title(selected)
try:
    health = request("health")
    if health["environment"] != os.getenv("DMF_ENVIRONMENT", "development"):
        st.error("Unexpected API environment")
        st.stop()
    locked = health["read_only"]
    st.sidebar.info(health["environment"] + (" · Read-only" if locked else " · Mutations enabled"))
    st.sidebar.caption(f"API online · PostgreSQL {health['postgres']} · SQLite {health['sqlite']}")
    pages[selected]()
except (httpx.HTTPError, ValueError):
    st.error("API unavailable or response interrupted. Check history before retrying an operation.")
