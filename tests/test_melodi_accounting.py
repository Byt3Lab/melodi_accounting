from __future__ import annotations

import json
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from modules.melodi_accounting.config import MODULE_NAME, PREFIX_TABLE, AccountingTables
from modules.melodi_accounting.models import (
    AccountingJournalModel,
    AccountModel,
    JournalEntryLineModel,
    JournalEntryModel,
)
from modules.melodi_accounting.module import AccountingModule
from modules.melodi_accounting.services import (
    AccountingStateError,
    AccountingValidationError,
    AccountingVetoError,
)


class _InMemoryDB:
    def __init__(self) -> None:
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
        self.session_factory = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)

    async def create_tables(self) -> None:
        tables = [
            AccountModel.__table__,
            AccountingJournalModel.__table__,
            JournalEntryModel.__table__,
            JournalEntryLineModel.__table__,
        ]
        async with self.engine.begin() as conn:
            await conn.run_sync(lambda sc: AccountModel.metadata.create_all(sc, tables=tables))

    @asynccontextmanager
    async def get_session(self):
        async with self.session_factory() as session:
            yield session

    async def close(self) -> None:
        await self.engine.dispose()


class TestMelodiAccounting(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.db = _InMemoryDB()
        await self.db.create_tables()
        self.filters: dict[str, list] = {}
        self.events: list[tuple[str, dict]] = []
        self.navigation_items: list[dict] = []

        self.app = MagicMock()
        self.app.db = self.db
        self.app.server = MagicMock()
        self.app.server.app = MagicMock()
        self.app.server.app.debug = False
        self.app.event_bus = None

        self.mod = AccountingModule()
        self.mod.app = self.app
        self.mod.dirname = MODULE_NAME
        self.mod.api_router = MagicMock()
        self.mod.api_admin_router = MagicMock()
        self.mod.admin_router = MagicMock()
        self.mod.integration_with_module = AsyncMock()
        self.mod.register_navigation = lambda **kwargs: self.navigation_items.append(kwargs)

        async def _exec_filter(hook_name, payload=None):
            current = payload
            for fn in self.filters.get(hook_name, []):
                current = await fn(current)
            return current

        async def _notify_event(event_name, data=None):
            self.events.append((event_name, data))

        self.mod.execute_filter = _exec_filter
        self.mod.notify_event_listener = _notify_event
        await self.mod.load()

    async def asyncTearDown(self) -> None:
        await self.db.close()

    def test_manifest_and_schema_autonomy(self) -> None:
        manifest_path = Path(__file__).resolve().parent.parent / "infos.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["depends"], ["base"])
        self.assertTrue(PREFIX_TABLE.endswith("_"))
        for table_name in (
            AccountingTables.ACCOUNTS,
            AccountingTables.JOURNALS,
            AccountingTables.ENTRIES,
            AccountingTables.ENTRY_LINES,
        ):
            self.assertTrue(table_name.startswith(PREFIX_TABLE))

        for model in (AccountModel, AccountingJournalModel, JournalEntryModel, JournalEntryLineModel):
            for fk in model.__table__.foreign_keys:
                self.assertTrue(
                    fk.column.table.name.startswith(PREFIX_TABLE),
                    f"FK inter-module interdite détectée : {fk}",
                )

    def test_navigation_rbac_and_optional_integrations(self) -> None:
        self.assertEqual(len(self.navigation_items), 1)
        root_nav = self.navigation_items[0]
        self.assertEqual(root_nav.get("required_permission"), "melodi_accounting.accounting:read")
        self.assertEqual(len(root_nav.get("children", [])), 4)
        for child in root_nav.get("children", []):
            self.assertEqual(child.get("required_permission"), "melodi_accounting.accounting:read")

        called_modules = [call.args[0] for call in self.mod.integration_with_module.call_args_list]
        self.assertIn("melodi_branches", called_modules)
        self.assertIn("melodi_invoicing", called_modules)
        self.assertIn("melodi_payment", called_modules)

    async def test_double_entry_posting_trial_balance_and_source_module(self) -> None:
        svc = self.mod.accounting_service
        assert svc is not None

        seeded = await svc.seed_defaults()
        self.assertEqual(seeded["accounts"], 11)
        self.assertEqual(seeded["journals"], 5)

        # Écriture déséquilibrée refusée en auto_post
        with self.assertRaises(AccountingValidationError):
            await svc.create_entry(
                {
                    "journal_code": "CA",
                    "label": "Écriture déséquilibrée",
                    "auto_post": True,
                    "lines": [
                        {"account_code": "571", "debit": "10000", "credit": "0"},
                        {"account_code": "706", "debit": "0", "credit": "9000"},
                    ],
                }
            )

        # Écriture équilibrée émise par byt3lab_asso
        entry = await svc.create_entry(
            {
                "journal_code": "CA",
                "label": "Encaissement cotisations avril",
                "auto_post": True,
                "source_module": "byt3lab_asso",
                "source_entity_type": "contribution",
                "source_entity_id": "cot_42",
                "source_url": "/admin/byt3lab_asso/#/contributions/cot_42",
                "lines": [
                    {"account_code": "571", "debit": "25000", "credit": "0"},
                    {"account_code": "706", "debit": "0", "credit": "25000"},
                ],
            }
        )
        self.assertEqual(entry["status"], "posted")
        self.assertEqual(entry["source_module"], "byt3lab_asso")
        self.assertEqual(entry["total_debit"], 25000.0)
        self.assertEqual(entry["total_credit"], 25000.0)

        # Balance générale filtrée par source_module
        tb = await svc.get_trial_balance(source_module="byt3lab_asso")
        self.assertTrue(tb["is_balanced"])
        self.assertEqual(tb["total_debit"], 25000.0)
        self.assertEqual(tb["total_credit"], 25000.0)
        self.assertEqual(len(tb["rows"]), 2)

    async def test_draft_post_reverse_and_before_delete_veto(self) -> None:
        svc = self.mod.accounting_service
        assert svc is not None
        await svc.seed_defaults()

        # Brouillon puis validation
        draft = await svc.create_entry(
            {
                "journal_code": "VT",
                "label": "Facture client #001",
                "auto_post": False,
                "lines": [
                    {"account_code": "411", "debit": "11925", "credit": "0"},
                    {"account_code": "701", "debit": "0", "credit": "10000"},
                    {"account_code": "443", "debit": "0", "credit": "1925"},
                ],
            }
        )
        self.assertEqual(draft["status"], "draft")

        posted = await svc.post_entry(draft["id"])
        self.assertEqual(posted["status"], "posted")

        # Impossible de supprimer une écriture validée
        with self.assertRaises(AccountingStateError):
            await svc.delete_entry(posted["id"])

        # Contrepassation atomique
        rev = await svc.reverse_entry(posted["id"], reason="Erreur de saisie")
        self.assertEqual(rev["original"]["status"], "reversed")
        self.assertEqual(rev["reversal"]["status"], "posted")
        self.assertEqual(rev["reversal"]["reversed_entry_id"], posted["id"])

        # Veto externe sur accounting_entry.before_delete
        draft2 = await svc.create_entry(
            {
                "journal_code": "OD",
                "label": "Brouillon protégé",
                "auto_post": False,
                "lines": [
                    {"account_code": "571", "debit": "500", "credit": "0"},
                    {"account_code": "101", "debit": "0", "credit": "500"},
                ],
            }
        )

        async def veto_handler(payload: dict) -> dict:
            if payload.get("entity_id") == draft2["id"]:
                payload["allowed"] = False
                payload["reason"] = "Verrouillé par audit"
            return payload

        self.filters.setdefault("accounting_entry.before_delete", []).append(veto_handler)
        with self.assertRaises(AccountingVetoError):
            await svc.delete_entry(draft2["id"])


if __name__ == "__main__":
    unittest.main()
