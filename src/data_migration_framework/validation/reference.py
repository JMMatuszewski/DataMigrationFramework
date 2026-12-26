"""Reference interpretation of the banking contract. No ETL execution dependencies."""

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from email_validator import EmailNotValidError, validate_email

KEYS = {"customers": "customer_id", "accounts": "account_id", "transactions": "transaction_id"}
CURRENCIES = ("PLN", "EUR", "USD")


@dataclass
class Candidate:
    row_id: int
    key: str | None
    values: dict = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)
    normalized: bool = False


def cents(raw: str) -> int:
    # Parse the fixed-point digits independently of ETL's decimal multiplication.
    if not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]{1,2})?", raw):
        raise ValueError("invalid_money")
    whole, _, fraction = raw.lstrip("+-").partition(".")
    significant = whole.lstrip("0") or "0"
    if len(significant) > 17:
        raise ValueError("money_range")
    result = int(significant + fraction.ljust(2, "0"))
    if raw.startswith("-"):
        result = -result
    if not -(1 << 63) <= result < (1 << 63):
        raise ValueError("money_range")
    return result


def identity(raw: object) -> str | None:
    if isinstance(raw, str) and re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]*", raw.strip()):
        return raw.strip().upper()
    return None


def interpret(value: str, rule: str, maps: dict) -> object:
    if rule in maps:
        code = value.upper() if rule.endswith("_status") else value.lower()
        if code not in maps[rule]:
            raise ValueError("invalid_" + rule)
        return maps[rule][code]
    if rule == "identifier":
        key = identity(value)
        if not key:
            raise ValueError("invalid_id")
        return key
    if rule == "money":
        return cents(value)
    if rule == "currency" and value.upper() not in CURRENCIES:
        raise ValueError("invalid_currency")
    if rule in ("upper", "currency"):
        return value.upper()
    if rule == "email":
        try:
            return validate_email(value, check_deliverability=False).normalized
        except EmailNotValidError as exc:
            raise ValueError("invalid_email") from exc
    if rule in ("given", "surname"):
        parts = [" ".join(v.split()) for v in value.split(",")]
        if len(parts) != 2 or not all(parts):
            raise ValueError("invalid_name")
        return parts[int(rule == "given")]
    if rule in ("date", "timestamp"):
        suffix = r" ([0-9]{2}):([0-9]{2}):([0-9]{2})" if rule == "timestamp" else ""
        match = re.fullmatch(r"([0-9]{2})/([0-9]{2})/([0-9]{4})" + suffix, value)
        if match:
            d, m, y, *clock = map(int, match.groups())
            try:
                return datetime(y, m, d, *clock, tzinfo=UTC) if clock else date(y, m, d)
            except ValueError:
                pass
        raise ValueError("invalid_" + rule)
    if rule == "text":
        return " ".join(value.split())
    raise RuntimeError("Unknown reference rule")


def relationship(entity: str, v: dict, parent: dict | None) -> list[str]:
    reasons = []
    if entity == "customers":
        if v.get("date_of_birth") and v.get("created_on") and v["date_of_birth"] >= v["created_on"]:
            reasons.append("birth_order")
    elif entity == "accounts":
        if parent and v.get("created_on") and v["created_on"] < parent["created_on"]:
            reasons.append("opening_order")
    else:
        if parent:
            if v.get("currency") and v["currency"] != parent["currency"]:
                reasons.append("currency_mismatch")
            if v.get("occurred_at") and v["occurred_at"].date() < parent["created_on"]:
                reasons.append("booking_order")
        if "amount_minor" in v and "transaction_type" in v:
            amount = v["amount_minor"]
            if not amount or (amount > 0) != (v["transaction_type"] == "credit"):
                reasons.append("direction")
    return reasons


def assess(source: dict, mapping, conflicts: set[tuple[str, int]] | None = None) -> dict:
    result = {}
    parents = {}
    for entity, pk in KEYS.items():
        fields = mapping.fields[entity]
        rows = source[entity]
        keys = [identity(r[fields[pk][0]]) for r in rows]
        frequency = Counter(keys)
        numbers = (
            Counter(identity(r[fields["account_number"][0]]) for r in rows)
            if entity == "accounts"
            else {}
        )
        records = []
        for raw, key in zip(rows, keys, strict=True):
            item = Candidate(raw["row_id"], key)
            records.append(item)
            if key and frequency[key] > 1:
                item.reasons.append("duplicate_id")
            for name, (col, rule) in fields.items():
                value = raw[col]
                if value is None or isinstance(value, str) and not value.strip():
                    item.reasons.append("required")
                    continue
                if not isinstance(value, str) or "\x00" in value:
                    item.reasons.append("invalid_text")
                    continue
                try:
                    canonical = interpret(value.strip(), rule, mapping.maps)
                except ValueError as exc:
                    item.reasons.append(str(exc))
                    continue
                item.values[name] = canonical
                if value.strip() != value or (
                    rule in ("identifier", "text", "currency", "upper", "email")
                    and canonical != value
                ):
                    item.normalized = True
            if (
                numbers
                and numbers.get(item.values.get("account_number"), 0) > 1
                and "account_number" in item.values
            ):
                item.reasons.append("duplicate_number")
            parent = None
            if entity != "customers":
                ref = item.values.get("customer_id" if entity == "accounts" else "account_id")
                if ref:
                    parent = parents.get(ref)
                    if ref not in parents:
                        item.reasons.append("orphan")
                    elif parent is None:
                        item.reasons.append("blocked_parent")
            item.reasons.extend(relationship(entity, item.values, parent))
            item.reasons = list(dict.fromkeys(item.reasons))
        result[entity] = records
        parents = {
            i.key: None if i.reasons or (entity, i.row_id) in (conflicts or ()) else i.values
            for i in records
            if i.key
        }
    return result
