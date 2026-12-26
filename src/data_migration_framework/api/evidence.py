from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.etree import ElementTree as ET

from gherkin.parser import Parser

from data_migration_framework.database.safety import ROOT

from .schemas import Evidence

BDD = ROOT / "tests/bdd"


def features() -> list[dict]:
    items = []
    for path in sorted((BDD / "features").glob("*.feature")):
        content = path.read_text(encoding="utf8")
        feature = Parser().parse(content)["feature"]
        scenarios = [c["scenario"] for c in feature["children"] if "scenario" in c]
        items.append(
            dict(
                name=feature["name"],
                content=content,
                scenarios=[s["name"] for s in scenarios],
                cases=sum(
                    sum(len(e["tableBody"]) for e in s["examples"]) if s["examples"] else 1
                    for s in scenarios
                ),
            )
        )
    return items


def evidence(path: Path) -> Evidence:
    if not path.is_file():
        return Evidence(state="missing")
    try:
        if path.resolve() != path or path.stat().st_size > 5000000:
            raise ValueError
        raw = path.read_text(encoding="utf8")
        if "<!" in raw:
            raise ValueError
        root = ET.fromstring(raw)
        suite = root if root.tag == "testsuite" else root.find("testsuite")
        if suite is None or len(root.findall("testsuite")) > 1:
            raise ValueError
        cases = []
        for case in suite.findall("testcase"):
            status = next(
                (x.tag for x in case if x.tag in ("failure", "error", "skipped")), "passed"
            )
            cases.append(
                dict(name=case.attrib["name"], status=status, seconds=case.get("time", ""))
            )
        counts = Counter(c["status"] for c in cases)
        totals = dict(
            tests=len(cases),
            passed=counts["passed"],
            failures=counts["failure"],
            errors=counts["error"],
            skipped=counts["skipped"],
        )
        duration = Decimal(suite.attrib["time"])
        if (
            not duration.is_finite()
            or duration < 0
            or any(int(suite.attrib[k]) != v for k, v in totals.items() if k != "passed")
        ):
            raise ValueError
        stamp = path.stat().st_mtime
        stale = any(
            p.stat().st_mtime > stamp for p in BDD.rglob("*") if p.suffix in (".feature", ".py")
        ) or len(cases) != sum(f["cases"] for f in features())
        return Evidence(
            state="outdated" if stale else "available",
            modified=datetime.fromtimestamp(stamp, UTC),
            duration=str(duration),
            totals=totals,
            cases=cases,
        )
    except (ValueError, InvalidOperation, ET.ParseError, KeyError, OSError):
        return Evidence(state="malformed")
