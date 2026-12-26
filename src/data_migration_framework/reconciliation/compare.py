from collections import Counter

from data_migration_framework.validation.integrity import violations
from data_migration_framework.validation.reference import KEYS, Candidate, assess

from .financial import compare
from .models import Report

PRIVATE = {
    "first_name",
    "last_name",
    "phone",
    "email",
    "date_of_birth",
    "account_number",
    "description",
}


def display(field: str, value: object) -> str | int | None:
    if field in PRIVATE:
        return "[redacted]"
    return value if value is None or isinstance(value, int) else str(value)


def evidence(report: Report, entity: str, records: list[Candidate], index: dict) -> Counter:
    quality = Counter()
    for item in records:
        issue = index.pop((entity, item.row_id), None)
        codes = item.reasons
        quality.update("detected_" + code for code in codes)
        if codes:
            group = "blocked" if set(codes) == {"blocked_parent"} else "direct_invalid"
            quality[group] += 1
        elif item.normalized:
            quality["normalized_valid"] += 1
        if issue:
            quality["recorded_" + issue["code"]] += 1
            quality[issue["outcome"]] += 1
        if issue and issue["outcome"] == "conflicts":
            valid = not codes and issue["code"] in {"target_conflict", "number_conflict"}
        else:
            valid = issue["code"] in codes if issue else not codes
        if not valid or (issue and issue["business_id"] != item.key):
            report.fail(
                "rejections",
                entity,
                "Source eligibility, identifier or reason disagrees",
                business_id=item.key,
                row_id=item.row_id,
                field="reason",
                expected="|".join(codes) or "eligible",
                actual=issue["code"] if issue else None,
            )
    return quality


def accounting(report: Report, entity: str, stat: dict, quality: Counter) -> None:
    recorded = report.migration["counts"].get(entity, {})
    for key in ("inserted", "skipped", "rejected", "conflicts", "source"):
        value = recorded.get(key)
        if type(value) is not int or value < 0:
            report.fail("accounting", entity, "Missing or invalid count", field=key)
            value = 0
        stat["recorded_" + key] = value
    checks = {
        "source": stat["source"],
        "rejected": stat["expected_rejected"],
        "conflicts": quality["conflicts"],
        "accepted": stat["eligible"] - quality["conflicts"],
        "total": stat["source"],
    }
    actual = dict(recorded)
    actual["accepted"] = stat["recorded_inserted"] + stat["recorded_skipped"]
    actual["total"] = actual["accepted"] + stat["recorded_rejected"] + stat["recorded_conflicts"]
    for field, value in checks.items():
        if actual.get(field) != value:
            report.fail(
                "accounting",
                entity,
                "Outcome count differs",
                field=field,
                expected=value,
                actual=display(field, actual.get(field)),
            )
    if quality["rejected"] != stat["recorded_rejected"]:
        report.fail(
            "rejections",
            entity,
            "Recorded count differs from issue rows",
            expected=stat["recorded_rejected"],
            actual=quality["rejected"],
        )


def compare_entity(
    report: Report, entity: str, records: list[Candidate], rows: list[dict], quality: Counter
) -> tuple[list, list]:
    pk = KEYS[entity]
    eligible = {r.key: r for r in records if not r.reasons}
    actual = {row[pk]: row for row in rows}
    missing = eligible.keys() - actual.keys()
    extra = actual.keys() - eligible.keys()
    candidates = {r.key for r in records}
    outside = {k for k in extra if k not in candidates} if report.scope == "source" else set()
    unexpected = extra - outside
    stat = dict(
        source=len(records),
        eligible=len(eligible),
        expected_rejected=len(records) - len(eligible),
        target=len(rows),
        missing=len(missing),
        unexpected=len(unexpected),
        outside_scope=len(outside),
        matched=0,
        mismatched=0,
    )
    report.statistics[entity] = stat
    accounting(report, entity, stat, quality)
    for k in sorted(missing):
        report.fail(
            "population",
            entity,
            "Missing target key",
            business_id=k,
            row_id=eligible[k].row_id,
            expected=k,
        )
    for k in sorted(unexpected):
        report.fail("population", entity, "Unexpected target key", business_id=k, actual=k)
    for k, item in eligible.items():
        if k not in actual:
            continue
        different = False
        for field, value in item.values.items():
            observed = actual[k][field]
            if value != observed:
                different = True
                report.fail(
                    "fields",
                    entity,
                    "Canonical value differs",
                    row_id=item.row_id,
                    business_id=k,
                    field=field,
                    expected=display(field, value),
                    actual=display(field, observed),
                )
        stat["mismatched" if different else "matched"] += 1
    return [item.values for item in eligible.values()], [r for r in rows if r[pk] in eligible]


def evaluate(
    report: Report, source: dict, target: dict, mapping, issues: list, compatible: bool
) -> None:
    report.checks["integrity"] = "PASS"
    for entity, key, reason in violations(target):
        report.fail("integrity", entity, reason, business_id=key)
    for check in ("accounting", "population", "fields", "financial", "rejections"):
        report.checks[check] = "PASS" if compatible else "NOT_VERIFIED"
    if not compatible:
        report.statistics = {e: dict(source=len(source[e]), target=len(target[e])) for e in KEYS}
    else:
        index = {(i["entity"], i["row_id"]): i for i in issues}
        conflicts = {k for k, v in index.items() if v["outcome"] == "conflicts"}
        if conflicts:
            report.checks["historical_conflicts"] = "NOT_VERIFIED"
            report.limitations.append(
                "Parent conflicts are conditional on recorded evidence. Prior values unavailable."
            )
        assessment = assess(source, mapping, conflicts)
        expected = {}
        current = {}
        for entity, records in assessment.items():
            quality = evidence(report, entity, records, index)
            report.quality[entity] = dict(quality)
            expected[entity], current[entity] = compare_entity(
                report, entity, records, target[entity], quality
            )
        for entity, row in index:
            report.fail("rejections", entity, "Issue does not reference a source row", row_id=row)
        report.financial = compare(expected, current)
        for item in report.financial:
            if item.status == "FAIL":
                report.fail(
                    "financial",
                    item.currency,
                    "Total or population differs",
                    field=item.metric,
                    expected=item.expected,
                    actual=item.actual,
                )
    report.statistics["total"] = {
        k: sum(s[k] for s in report.statistics.values()) for k in report.statistics["customers"]
    }
    report.summarize()
