from itertools import batched

from sqlalchemy import Connection, select

from .mapping import TARGETS, Mapping
from .transformation import Invalid, transform
from .validation import duplicates, key, validate


def initial_counts(rows: dict) -> dict:
    return {
        name: dict(source=len(records), inserted=0, skipped=0, rejected=0, conflicts=0)
        for name, records in rows.items()
    }


def check_counts(counts: dict) -> None:
    for entity, c in counts.items():
        if c["source"] != sum(c[k] for k in ("inserted", "skipped", "rejected", "conflicts")):
            raise RuntimeError(f"Unaccounted source rows in {entity}")


def load(
    conn: Connection, rows: dict, mapping: Mapping, batch_size: int, counts: dict, issues: list
) -> None:
    accepted = {}
    source_ids = {}
    for entity in mapping.order:
        table = TARGETS[entity]
        pk = list(table.primary_key.columns)[0].name
        fields = mapping.fields[entity]
        column = fields[pk][0]
        records = rows[entity]
        repeated = duplicates(records, column)
        source_ids[entity] = {key(row[column]) for row in records}
        existing = {row[pk]: dict(row) for row in conn.execute(select(table)).mappings()}
        numbers = {}
        duplicate_numbers = set()
        if entity == "accounts":
            numbers = {r["account_number"]: k for k, r in existing.items()}
            duplicate_numbers = duplicates(records, fields["account_number"][0])
        pending = []
        accepted[entity] = {}
        totals = counts[entity]
        for row in records:
            business_id = key(row[column])
            outcome = "rejected"
            try:
                if business_id in repeated:
                    raise Invalid("duplicate_id", "Duplicate normalized source identifier")
                record = transform(row, fields, mapping.maps)
                validate(entity, record, accepted, source_ids)
                if business_id in existing:
                    differences = sorted(
                        k for k, v in record.items() if existing[business_id][k] != v
                    )
                    if differences:
                        outcome = "conflicts"
                        raise Invalid(
                            "target_conflict", "Different fields: " + ", ".join(differences)
                        )
                    outcome = "skipped"
                else:
                    if entity == "accounts":
                        number = record["account_number"]
                        if number in numbers:
                            outcome = "conflicts"
                            raise Invalid(
                                "number_conflict", "Account number assigned to another ID"
                            )
                        if number in duplicate_numbers:
                            raise Invalid("duplicate_number", "Duplicate source account number")
                    pending.append(record)
                    outcome = "inserted"
                accepted[entity][business_id] = record
            except Invalid as exc:
                issues.append(
                    dict(
                        entity=entity,
                        row_id=row["row_id"],
                        business_id=business_id,
                        outcome=outcome,
                        code=exc.code,
                        message=str(exc),
                    )
                )
            totals[outcome] += 1
        for batch in batched(pending, batch_size, strict=False):
            conn.execute(table.insert(), list(batch))
    check_counts(counts)
