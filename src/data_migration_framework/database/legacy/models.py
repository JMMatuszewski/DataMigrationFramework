from sqlalchemy import Column, Integer, MetaData, Table, Text

metadata = MetaData()


def legacy_table(name: str, fields: str) -> Table:
    return Table(
        name,
        metadata,
        Column("row_id", Integer, primary_key=True),
        *(Column(field, Text) for field in fields.split()),
    )


customers = legacy_table(
    "customers", "client_no full_name mail phone birth_text nation state_code created_text"
)
accounts = legacy_table(
    "accounts", "acct_no client_no account_number kind balance_text ccy state_code opened_text"
)
transactions = legacy_table(
    "transactions", "txn_no acct_no amount_text ccy direction booked_text memo state_code"
)
tables = (customers, accounts, transactions)
