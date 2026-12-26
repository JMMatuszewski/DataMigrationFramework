import re
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal

from email_validator import EmailNotValidError, validate_email


class Invalid(ValueError):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


def clean(value: str | None) -> str:
    if value is None or isinstance(value, str) and not value.strip():
        raise Invalid("required", "Required value missing")
    if not isinstance(value, str) or "\x00" in value:
        raise Invalid("invalid_text", "Expected text without NUL")
    return value.strip()


def identifier(value: str) -> str:
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", value):
        raise Invalid("invalid_id", "Expected an alphanumeric identifier with optional - or _")
    return value.upper()


def name(value: str) -> list[str]:
    parts = [" ".join(part.split()) for part in value.split(",")]
    if len(parts) != 2 or not all(parts):
        raise Invalid("invalid_name", "Expected surname, given name")
    return parts


def email(value: str) -> str:
    try:
        return validate_email(value, check_deliverability=False).normalized
    except EmailNotValidError as exc:
        raise Invalid("invalid_email", "Invalid email syntax") from exc


def money(value: str) -> int:
    if not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]{1,2})?", value):
        raise Invalid("invalid_money", "Expected plain decimal with at most two fraction digits")
    amount = Decimal(value)
    if amount.adjusted() > 16:
        raise Invalid("money_range", "Amount outside BIGINT range")
    cents = int(amount * 100)
    if not -(2**63) <= cents < 2**63:
        raise Invalid("money_range", "Amount outside BIGINT range")
    return cents


def parse_date(value: str, timed: bool = False) -> datetime:
    pattern = r"[0-9]{2}/[0-9]{2}/[0-9]{4}" + (r" [0-9]{2}:[0-9]{2}:[0-9]{2}" if timed else "")
    fmt = "%d/%m/%Y" + (" %H:%M:%S" if timed else "")
    try:
        if re.fullmatch(pattern, value):
            return datetime.strptime(value, fmt).replace(tzinfo=UTC)
    except ValueError:
        pass
    raise Invalid("invalid_timestamp" if timed else "invalid_date", f"Expected {fmt}")


def currency(value: str) -> str:
    if value.upper() not in ("PLN", "EUR", "USD"):
        raise Invalid("invalid_currency", "Expected PLN, EUR or USD")
    return value.upper()


REGISTRY: dict[str, Callable[[str], object]] = {
    "text": lambda v: " ".join(v.split()),
    "identifier": identifier,
    "upper": str.upper,
    "given": lambda v: name(v)[1],
    "surname": lambda v: name(v)[0],
    "email": email,
    "money": money,
    "date": lambda v: parse_date(v).date(),
    "timestamp": lambda v: parse_date(v, True),
    "currency": currency,
}


def transform(row: dict, fields: dict, maps: dict) -> dict:
    result = {}
    for field, (source, rule) in fields.items():
        try:
            value = clean(row[source])
            if rule in maps:
                key = value.upper() if rule.endswith("_status") else value.lower()
                if key not in maps[rule]:
                    raise Invalid("invalid_" + rule, "Unsupported code")
                result[field] = maps[rule][key]
            else:
                result[field] = REGISTRY[rule](value)
        except Invalid as exc:
            raise Invalid(exc.code, f"{source}: {exc}") from exc
    return result
