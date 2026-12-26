from collections import Counter

from .reference import CURRENCIES, KEYS, identity, relationship


def violations(target: dict) -> list[tuple[str, str, str]]:
    errors = []
    parents = {}
    for entity, pk in KEYS.items():
        rows = target[entity]
        keys = Counter(row[pk] for row in rows)
        numbers = Counter(r.get("account_number") for r in rows)
        for row in rows:
            key = row[pk]
            reasons = []
            if not key or identity(key) != key or keys[key] != 1:
                reasons.append("invalid_or_duplicate_id")
            if any(v is None or isinstance(v, str) and not v.strip() for v in row.values()):
                reasons.append("required")
            status = {
                "customers": ["active", "inactive"],
                "accounts": ["active", "closed"],
                "transactions": ["posted", "pending"],
            }[entity]
            if row["status"] not in status:
                reasons.append("invalid_status")
            parent = None
            if entity != "customers":
                parent = parents.get(row["customer_id" if entity == "accounts" else "account_id"])
                if not parent:
                    reasons.append("orphan")
                if row["currency"] not in CURRENCIES:
                    reasons.append("invalid_currency")
            if entity == "accounts":
                if numbers[row["account_number"]] > 1:
                    reasons.append("duplicate_number")
                if row["account_type"] not in ("checking", "savings"):
                    reasons.append("invalid_account_type")
            if entity == "transactions" and row["transaction_type"] not in ("credit", "debit"):
                reasons.append("invalid_transaction_type")
            reasons.extend(relationship(entity, row, parent))
            errors.extend((entity, key, reason) for reason in reasons)
        parents = {row[pk]: row for row in rows}
    return errors
