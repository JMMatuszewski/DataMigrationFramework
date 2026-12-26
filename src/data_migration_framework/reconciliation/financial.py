from data_migration_framework.validation.reference import CURRENCIES

from .models import Financial


def totals(rows: dict) -> dict:
    result = {}
    for currency in CURRENCIES:
        balances = [a["balance_minor"] for a in rows["accounts"] if a["currency"] == currency]
        tx = [t for t in rows["transactions"] if t["currency"] == currency]
        result[currency, "balance_minor"] = (sum(balances), len(balances))
        result[currency, "transaction_count"] = (len(tx), len(tx))
        result[currency, "net_minor"] = (sum(t["amount_minor"] for t in tx), len(tx))
        for kind in ("credit", "debit"):
            values = [t["amount_minor"] for t in tx if t["transaction_type"] == kind]
            result[currency, kind + "_minor"] = (sum(values), len(values))
    return result


def compare(expected: dict, actual: dict) -> list[Financial]:
    observed = totals(actual)
    result = []
    for (currency, metric), (amount, count) in totals(expected).items():
        value, n = observed[currency, metric]
        result.append(
            Financial(
                currency=currency,
                metric=metric,
                expected=amount,
                actual=value,
                difference=value - amount,
                expected_count=count,
                actual_count=n,
                status="PASS" if (amount, count) == (value, n) else "FAIL",
            )
        )
    return result
