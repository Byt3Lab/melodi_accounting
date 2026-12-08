from __future__ import annotations

from core import get_prefix_table
from core.db.base_module_tables import BaseModuleTables

MODULE_NAME = "melodi_accounting"
PREFIX_TABLE = get_prefix_table(MODULE_NAME)


class AccountingTables(BaseModuleTables):
    ACCOUNTS = f"{PREFIX_TABLE}accounts"
    JOURNALS = f"{PREFIX_TABLE}journals"
    ENTRIES = f"{PREFIX_TABLE}entries"
    ENTRY_LINES = f"{PREFIX_TABLE}entry_lines"


class AccountingConfig:
    DEFAULT_SOURCE_MODULE = MODULE_NAME
    DEFAULT_CURRENCY = "XAF"
    DEFAULT_LIMIT = 50
    MAX_LIMIT = 500
    VALID_ACCOUNT_TYPES = ("asset", "liability", "equity", "income", "expense")
    VALID_JOURNAL_TYPES = ("sale", "purchase", "bank", "cash", "misc")
    VALID_ENTRY_STATUSES = ("draft", "posted", "reversed")
