"""Exercise only the container's demo API. Seed once or verify existing evidence."""

import sys

import httpx

ROWS = {"customers": 100, "accounts": 150, "transactions": 400}


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def exercise(client: httpx.Client, seed: bool) -> None:
    def get(path: str):
        return client.get(path).raise_for_status().json()

    def post(path: str, **data):
        response = client.post(path, json=data)
        require(response.status_code == 201, f"{path} returned {response.status_code}")
        return response.json()

    health = get("health")
    require(health["environment"] == "demo", "Expected demo")
    require(health["read_only"] != seed, "Unexpected write mode")
    require("SwaggerUIBundle" in client.get("../../docs").text, "Swagger unavailable")
    require(len(get("testing/bdd/features")) == 9, "Missing features")
    if seed and health["sqlite"] == "missing":
        require(
            not get("migrations") and not any(get("target/summary").values()),
            "Expected empty demo target",
        )
        post("source/generate", **ROWS, seed=42, rate=0)
        run = post("migrations")
        require(run["status"] == "completed", "Unexpected load result")
        post("reconciliations", run_id=run["run_id"])
    if not seed:
        for path in ("source/generate", "migrations", "reconciliations"):
            require(client.post(path, json={}).status_code == 403, "POST not blocked")
    overview = get("overview")
    require(overview["source"] == overview["target"] == ROWS, "Population mismatch")
    require(
        len(get("migrations")) == len(get("reconciliations")) == 1, "Expected one run and report"
    )
    report = overview["reconciliation"]
    require(
        report["run_id"] == overview["migration"]["run_id"] and report["status"] == "PASS",
        "Reconciliation mismatch",
    )
    prefix = f"reports/{report['reconciliation_id']}/files"
    names = get(prefix)
    require(len(names) == 6 and "report.json" in names, "Missing exports")
    for name in names:
        response = client.get(f"{prefix}/{name}").raise_for_status()
        require(bool(response.content), "Empty export")
        if name == "report.json":
            require(
                response.json() == get("reconciliations/" + report["reconciliation_id"]),
                "Export mismatch",
            )
    print(overview["target"], report, "read_only", health["read_only"])


if __name__ == "__main__":
    if sys.argv[1:] not in (["seed"], ["verify"]):
        raise SystemExit("Use seed or verify")
    with httpx.Client(base_url="http://127.0.0.1:8001/api/v1/", trust_env=False, timeout=60) as c:
        exercise(c, sys.argv[1] == "seed")
