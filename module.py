from __future__ import annotations

from typing import Any

from core.module import ApplicationModule, Permission
from modules.melodi_accounting.config import AccountingTables
from modules.melodi_accounting.controllers.api import AccountingAPIController
from modules.melodi_accounting.controllers.web import AccountingWebController
from modules.melodi_accounting.services import AccountingService


class AccountingModule(ApplicationModule):
    """Module de base autonome de comptabilité générale en partie double."""

    def __init__(self) -> None:
        super().__init__(name="melodi_accounting", router_name="melodi_accounting")
        self.accounting_service: AccountingService | None = None

    def _get_permissions(self) -> list[Permission]:
        return [
            Permission(self, "accounting:read", description="Consulter le plan comptable, journaux, écritures et balance"),
            Permission(self, "accounting:write", description="Créer des comptes, saisir, valider et contrepasser des écritures"),
        ]

    async def run_dev_migrations(self) -> None:
        from modules.melodi_accounting.models import (
            AccountingJournalModel,
            AccountModel,
            JournalEntryLineModel,
            JournalEntryModel,
        )

        await self.app.db.create_all([AccountModel, AccountingJournalModel])
        if getattr(self.app, "db", None) is not None and self.app.db.is_postgresql():
            import importlib
            from core.db.partitioning import ensure_partitioned_table_pg
            from modules.melodi_accounting.config import AccountingTables
            mig_mod = importlib.import_module("modules.melodi_accounting.migrations.001_partition_entries")
            async with self.app.db.get_session() as session:
                await ensure_partitioned_table_pg(
                    session,
                    AccountingTables.ENTRIES,
                    mig_mod.build_accounting_entries_pg_ddl(),
                    index_sqls=mig_mod.ACCOUNTING_ENTRIES_PG_INDEXES,
                    drop_incoming_fks=True,
                )
                await session.commit()
        await self.app.db.create_all([JournalEntryModel, JournalEntryLineModel])

    def _register_actions(self) -> None:
        self.add_action("accounting.accounts.list", self.action_list_accounts)
        self.add_action("accounting.account.save", self.action_create_account)
        self.add_action("accounting.journals.list", self.action_list_journals)
        self.add_action("accounting.journal.save", self.action_create_journal)
        self.add_action("accounting.entries.list", self.action_list_entries)
        self.add_action("accounting.entry.create", self.action_create_entry)
        self.add_action("accounting.entry.post", self.action_post_entry)
        self.add_action("accounting.entry.reverse", self.action_reverse_entry)
        self.add_action("accounting.trial_balance", self.action_trial_balance)
        self.add_action("accounting.stats", self.action_stats)
        self.add_action("accounting.seed", self.action_seed)

    def _register_routes(self) -> None:
        for router in (self.api_router, self.api_admin_router):
            router.add_route("/stats", AccountingAPIController.stats, methods=["GET"])
            router.add_route("/accounts", AccountingAPIController.list_accounts, methods=["GET"])
            router.add_route("/accounts", AccountingAPIController.create_account, methods=["POST"])
            router.add_route("/accounts/<account_id>", AccountingAPIController.delete_account, methods=["DELETE"])

            router.add_route("/journals", AccountingAPIController.list_journals, methods=["GET"])
            router.add_route("/journals", AccountingAPIController.create_journal, methods=["POST"])
            router.add_route("/journals/<journal_id>", AccountingAPIController.delete_journal, methods=["DELETE"])

            router.add_route("/entries", AccountingAPIController.list_entries, methods=["GET"])
            router.add_route("/entries", AccountingAPIController.create_entry, methods=["POST"])
            router.add_route("/entries/post", AccountingAPIController.post_entry, methods=["POST"])
            router.add_route("/entries/reverse", AccountingAPIController.reverse_entry, methods=["POST"])
            router.add_route("/entries/<entry_id>", AccountingAPIController.delete_entry, methods=["DELETE"])

            router.add_route("/trial-balance", AccountingAPIController.trial_balance, methods=["GET"])
            router.add_route("/seed", AccountingAPIController.seed_defaults, methods=["POST"])

        self.admin_router.add_route("", AccountingWebController.index, methods=["GET"])
        self.admin_router.add_route("/", AccountingWebController.index, methods=["GET"])

    def _register_navigation(self) -> None:
        perm_read = "melodi_accounting.accounting:read"
        self.register_navigation(
            id="melodi_accounting_root",
            label="Comptabilité",
            icon="name=menu_book&fill=white",
            url="/admin/melodi_accounting/#/entries",
            priority=48,
            required_permission=perm_read,
            children=[
                {
                    "id": "melodi_accounting_entries",
                    "label": "Écritures",
                    "icon": "name=receipt_long&fill=white",
                    "url": "/admin/melodi_accounting/#/entries",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_accounting_accounts",
                    "label": "Plan comptable",
                    "icon": "name=account_tree&fill=white",
                    "url": "/admin/melodi_accounting/#/accounts",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_accounting_journals",
                    "label": "Journaux",
                    "icon": "name=book&fill=white",
                    "url": "/admin/melodi_accounting/#/journals",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_accounting_balance",
                    "label": "Balance générale",
                    "icon": "name=balance&fill=white",
                    "url": "/admin/melodi_accounting/#/balance",
                    "required_permission": perm_read,
                },
            ],
        )

    async def _integrate_with_branches(self) -> None:
        await self.register_virtual_fk(
            target_module="melodi_branches",
            hook_name="branch.before_delete",
            source_table=AccountingTables.ENTRIES,
            source_column="branch_id",
            target_table="ml_melodi_branches_branches",
            target_column="id",
            on_delete="SET_NULL",
            description="Détache branch_id sur les écritures comptables si l'agence est supprimée.",
        )

    async def _integrate_with_invoicing(self) -> None:
        await self.register_virtual_fk(
            target_module="melodi_invoicing",
            hook_name="invoice.before_delete",
            source_table=AccountingTables.ENTRIES,
            source_column="invoice_id",
            target_table="ml_inv_invoices",
            target_column="id",
            on_delete="SET_NULL",
            description="Détache invoice_id sur les écritures comptables si la facture brouillon est supprimée.",
        )

    async def _integrate_with_payment(self) -> None:
        await self.register_virtual_fk(
            target_module="melodi_payment",
            hook_name="payment.before_delete",
            source_table=AccountingTables.ENTRIES,
            source_column="payment_id",
            target_table="ml_payment_payments",
            target_column="id",
            on_delete="SET_NULL",
            description="Détache payment_id sur les écritures comptables si le paiement est supprimé.",
        )

    async def load(self) -> None:
        self.permissions = self._get_permissions()
        self.accounting_service = AccountingService(self)

        if getattr(getattr(self.app, "server", None), "app", None) and self.app.server.app.debug:
            await self.run_dev_migrations()

        self._register_actions()
        self._register_routes()
        self._register_navigation()

        try:
            from modules.melodi_accounting.config import AccountingTables
            self.register_partitioned_table(
                table_name=AccountingTables.ENTRIES,
                column="entry_date",
                interval="yearly",
                precreate=2,
                create_default=True,
                retention_periods=None,
                retention_action="detach",
                description="Écritures comptables par exercice annuel (conservation légale)",
            )
        except Exception:
            pass

        await self.integration_with_module("melodi_branches", self._integrate_with_branches)
        await self.integration_with_module("melodi_invoicing", self._integrate_with_invoicing)
        await self.integration_with_module("melodi_payment", self._integrate_with_payment)

    # ─── Handlers d'Actions Inter-Modules ──────────────────────────────────────

    async def action_list_accounts(self, payload: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        p = payload or {}
        assert self.accounting_service is not None
        return await self.accounting_service.list_accounts(account_type=p.get("account_type"))

    async def action_create_account(self, payload: dict[str, Any]) -> dict[str, Any]:
        assert self.accounting_service is not None
        return await self.accounting_service.create_account(payload or {})

    async def action_list_journals(self, payload: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        assert self.accounting_service is not None
        return await self.accounting_service.list_journals()

    async def action_create_journal(self, payload: dict[str, Any]) -> dict[str, Any]:
        assert self.accounting_service is not None
        return await self.accounting_service.create_journal(payload or {})

    async def action_list_entries(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.accounting_service is not None
        return await self.accounting_service.list_entries(
            search=p.get("search"),
            journal_id=p.get("journal_id"),
            status=p.get("status"),
            source_module=p.get("source_module"),
            limit=p.get("limit"),
            offset=p.get("offset"),
        )

    async def action_create_entry(self, payload: dict[str, Any]) -> dict[str, Any]:
        assert self.accounting_service is not None
        return await self.accounting_service.create_entry(payload or {})

    async def action_post_entry(self, payload: dict[str, Any]) -> dict[str, Any]:
        p = payload or {}
        assert self.accounting_service is not None
        return await self.accounting_service.post_entry(str(p.get("entry_id") or p.get("id") or ""))

    async def action_reverse_entry(self, payload: dict[str, Any]) -> dict[str, Any]:
        p = payload or {}
        assert self.accounting_service is not None
        return await self.accounting_service.reverse_entry(
            str(p.get("entry_id") or p.get("id") or ""),
            reason=str(p.get("reason") or "Contrepassation"),
        )

    async def action_trial_balance(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.accounting_service is not None
        return await self.accounting_service.get_trial_balance(source_module=p.get("source_module"))

    async def action_stats(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.accounting_service is not None
        return await self.accounting_service.get_stats(source_module=p.get("source_module"))

    async def action_seed(self, payload: dict[str, Any] | None = None) -> dict[str, int]:
        assert self.accounting_service is not None
        return await self.accounting_service.seed_defaults()


module = AccountingModule()
