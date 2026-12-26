"""Deterministic direct edits. Row numbers are one-based insertion positions."""

from random import Random

from pydantic import BaseModel

type Rows = dict[str, list[dict[str, str | None]]]


class Change(BaseModel):
    entity: str
    row_id: int
    category: str
    field: str
    before: str
    after: str | None


def corrupt(rows: Rows, n: int, rng: Random) -> list[Change]:
    pools = {k: list(range(len(v))) for k, v in rows.items()}
    for pool in pools.values():
        rng.shuffle(pool)
    edits = [
        ("customers", "mail", "invalid_email", "invalid"),
        ("accounts", "client_no", "orphan_account", "missing"),
        ("transactions", "acct_no", "orphan_transaction", "missing"),
        ("customers", "birth_text", "invalid_date", "31/02/2000"),
        ("accounts", "balance_text", "invalid_money", "12.x"),
        ("transactions", "ccy", "invalid_currency", "XYZ"),
        ("customers", "full_name", "missing", None),
        ("accounts", "state_code", "invalid_status", "?"),
        ("transactions", "memo", "formatting", "  Mixed   spacing  "),
        ("customers", "nation", "normalization", "  pl "),
    ]
    changes = []
    # Reserve a donor whose ID stays intact even at 100 percent corruption.
    for entity, key in [
        ("customers", "client_no"),
        ("accounts", "acct_no"),
        ("transactions", "txn_no"),
    ]:
        if len(pools[entity]) > 1:
            donor = rows[entity][pools[entity][0]][key]
            edits.insert(0, (entity, key, "duplicate", donor))
            break
    while len(changes) < n:
        for entity, key, kind, value in edits:
            if len(changes) == n:
                break
            pool = pools[entity]
            if not pool or (kind == "duplicate" and len(pool) == 1):
                continue
            index = pool.pop()
            row = rows[entity][index]
            if kind == "normalization":
                value = f"  {row[key].lower()} "
            if kind == "formatting":
                value = "  " + row[key].replace(" ", "   ") + "  "
            changes.append(
                Change(
                    entity=entity,
                    row_id=index + 1,
                    category=kind,
                    field=key,
                    before=row[key],
                    after=value,
                )
            )
            row[key] = value
    return changes
