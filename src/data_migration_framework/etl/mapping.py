from hashlib import sha256
from pathlib import Path
from typing import Self

import yaml
from pydantic import BaseModel, ConfigDict, model_validator

from data_migration_framework.database.legacy.models import tables
from data_migration_framework.database.safety import ROOT
from data_migration_framework.database.target.models import Account, Customer, Transaction

from .transformation import REGISTRY

DEFAULT = ROOT / "configs/migrations/banking.yaml"
TARGETS = {m.__tablename__: m.__table__ for m in (Customer, Account, Transaction)}
CODES = {
    "customer_status": {"active", "inactive"},
    "account_status": {"active", "closed"},
    "transaction_status": {"posted", "pending"},
    "account_type": {"checking", "savings"},
    "transaction_type": {"credit", "debit"},
}
RULES = {
    "first_name": "given",
    "last_name": "surname",
    "country": "upper",
    "email": "email",
    "phone": "text",
    "description": "text",
    "occurred_at": "timestamp",
    "currency": "currency",
    "balance_minor": "money",
    "amount_minor": "money",
    "account_type": "account_type",
    "transaction_type": "transaction_type",
    "date_of_birth": "date",
    "created_on": "date",
}


class Mapping(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order: list[str]
    required: bool
    maps: dict[str, dict[str, str]]
    fields: dict[str, dict[str, tuple[str, str]]]

    @model_validator(mode="after")
    def check_schema(self) -> Self:
        if not self.required or self.order != list(TARGETS) or set(self.fields) != set(TARGETS):
            raise ValueError("All required entities must appear in dependency order")
        if self.maps.keys() != CODES.keys():
            raise ValueError("Missing or unknown code map")
        for rule, allowed in CODES.items():
            if set(self.maps[rule].values()) != allowed:
                raise ValueError(f"Unsupported values in {rule}")
        for source in tables:
            entity = source.name
            fields = self.fields[entity]
            if set(fields) != set(TARGETS[entity].c.keys()):
                raise ValueError(f"Incomplete target fields for {entity}")
            for field, (column, rule) in fields.items():
                expected = (
                    entity[:-1] + "_status" if field == "status" else RULES.get(field, "identifier")
                )
                if (
                    column not in source.c
                    or column == "row_id"
                    or rule != expected
                    or (rule not in REGISTRY and rule not in self.maps)
                ):
                    raise ValueError(f"Invalid source or transformation for {entity}.{field}")
        return self


class UniqueLoader(yaml.SafeLoader):
    """Reject duplicate keys instead of silently replacing a field rule."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        result = super().construct_mapping(node, deep)
        if len(result) != len(node.value):
            raise ValueError("Duplicate YAML key")
        return result


def read_mapping(path: Path = DEFAULT) -> tuple[Mapping, str]:
    raw = path.read_bytes()
    try:
        mapping = Mapping.model_validate(yaml.load(raw, Loader=UniqueLoader))
    except (yaml.YAMLError, ValueError) as exc:
        raise ValueError(
            "Invalid banking mapping: check fields, order, codes and transformations"
        ) from exc
    return mapping, path.name + ":" + sha256(raw).hexdigest()
