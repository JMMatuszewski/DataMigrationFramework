from collections import Counter

from .transformation import Invalid, clean, identifier


def key(value: object) -> str | None:
    try:
        return identifier(clean(value))
    except Invalid:
        return None


def duplicates(rows: list[dict], column: str) -> set[str]:
    counts = Counter(key(row[column]) for row in rows)
    return {k for k, n in counts.items() if k and n > 1}


def validate(entity: str, record: dict, accepted: dict, source_ids: dict) -> None:
    if entity == "customers":
        if record["date_of_birth"] >= record["created_on"]:
            raise Invalid("birth_order", "Birth must precede registration")
        return
    account = entity == "accounts"
    parent = "customers" if account else "accounts"
    reference = record["customer_id" if account else "account_id"]
    if reference not in source_ids[parent]:
        raise Invalid("orphan", "Parent missing from source")
    if reference not in accepted[parent]:
        raise Invalid("blocked_parent", "Parent rejected or conflicting")
    owner = accepted[parent][reference]
    if account:
        if record["created_on"] < owner["created_on"]:
            raise Invalid("opening_order", "Opening predates registration")
    else:
        if record["currency"] != owner["currency"]:
            raise Invalid("currency_mismatch", "Transaction currency differs from account")
        if record["occurred_at"].date() < owner["created_on"]:
            raise Invalid("booking_order", "Booking predates opening")
        amount = record["amount_minor"]
        if not amount or (amount > 0) != (record["transaction_type"] == "credit"):
            raise Invalid("direction", "Credit requires positive and debit negative amount")
