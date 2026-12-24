from __future__ import annotations

from core.db.partitioning import ensure_partitioned_table_pg, is_postgresql_session
from modules.melodi_accounting.config import AccountingTables


def build_accounting_entries_pg_ddl() -> str:
    journals_table = AccountingTables.JOURNALS
    return f"""
CREATE TABLE IF NOT EXISTS {{schema}}.{{table}} (
    id VARCHAR(40) NOT NULL,
    reference VARCHAR(64) NOT NULL,
    journal_id VARCHAR(40) NOT NULL REFERENCES {{schema}}.{journals_table}(id) ON DELETE RESTRICT,
    entry_date TIMESTAMP NOT NULL DEFAULT NOW(),
    label VARCHAR(255) NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'draft',
    total_debit NUMERIC(18, 2) NOT NULL DEFAULT 0.00,
    total_credit NUMERIC(18, 2) NOT NULL DEFAULT 0.00,
    currency_code VARCHAR(12) NOT NULL DEFAULT 'XAF',
    branch_id VARCHAR(64),
    invoice_id VARCHAR(64),
    payment_id VARCHAR(64),
    reversed_entry_id VARCHAR(40),
    source_module VARCHAR(64) NOT NULL DEFAULT 'melodi_accounting',
    source_entity_type VARCHAR(64),
    source_entity_id VARCHAR(80),
    source_reference VARCHAR(120),
    source_url VARCHAR(255),
    metadata_json TEXT,
    created_by VARCHAR(64),
    posted_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    PRIMARY KEY (id, entry_date),
    UNIQUE (reference, entry_date)
) PARTITION BY RANGE (entry_date)
"""


ACCOUNTING_ENTRIES_PG_INDEXES = [
    "CREATE INDEX IF NOT EXISTS ix_{table}_journal ON {schema}.{table} (journal_id)",
    "CREATE INDEX IF NOT EXISTS ix_{table}_status ON {schema}.{table} (status)",
    "CREATE INDEX IF NOT EXISTS ix_{table}_source ON {schema}.{table} (source_module)",
    "CREATE INDEX IF NOT EXISTS ix_{table}_entry_date ON {schema}.{table} (entry_date)",
]


async def migrate(options: dict) -> bool:
    migration = options.get("migration")
    session = getattr(migration, "current_session", None)
    if not is_postgresql_session(session):
        return True
    await ensure_partitioned_table_pg(
        session,
        AccountingTables.ENTRIES,
        build_accounting_entries_pg_ddl(),
        index_sqls=ACCOUNTING_ENTRIES_PG_INDEXES,
        drop_incoming_fks=True,
    )
    return True
