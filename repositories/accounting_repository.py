from __future__ import annotations

from typing import Any

from sqlalchemy import delete as sqla_delete, func, or_, select

from modules.melodi_accounting.config import AccountingConfig
from modules.melodi_accounting.models.accounting_model import (
    AccountingJournalModel,
    AccountModel,
    JournalEntryLineModel,
    JournalEntryModel,
)


class AccountingRepository:
    def __init__(self, module: Any) -> None:
        self.module = module

    def _clamp_pagination(self, limit: int | None, offset: int | None) -> tuple[int, int]:
        lim = AccountingConfig.DEFAULT_LIMIT if limit is None else max(1, min(int(limit), AccountingConfig.MAX_LIMIT))
        off = 0 if offset is None else max(0, int(offset))
        return lim, off

    async def get_stats(self, *, source_module: str | None = None) -> dict[str, Any]:
        async with self.module.app.db.get_session() as session:
            accounts_count = int((await session.execute(select(func.count(AccountModel.id)))).scalar() or 0)
            journals_count = int((await session.execute(select(func.count(AccountingJournalModel.id)))).scalar() or 0)
            base = select(JournalEntryModel)
            if source_module:
                base = base.where(JournalEntryModel.source_module == source_module.strip())
            sub = base.subquery()
            total_entries = int((await session.execute(select(func.count()).select_from(sub))).scalar() or 0)
            posted_entries = int(
                (await session.execute(select(func.count()).select_from(sub).where(sub.c.status == "posted"))).scalar() or 0
            )
            draft_entries = int(
                (await session.execute(select(func.count()).select_from(sub).where(sub.c.status == "draft"))).scalar() or 0
            )
            total_debit = float(
                (await session.execute(select(func.coalesce(func.sum(sub.c.total_debit), 0)).where(sub.c.status == "posted"))).scalar()
                or 0
            )
            return {
                "accounts": accounts_count,
                "journals": journals_count,
                "entries": total_entries,
                "posted_entries": posted_entries,
                "draft_entries": draft_entries,
                "posted_volume": round(total_debit, 2),
            }

    # ─── Accounts ──────────────────────────────────────────────────────────────

    async def list_accounts(self, *, account_type: str | None = None, active_only: bool = False) -> list[AccountModel]:
        async with self.module.app.db.get_session() as session:
            stmt = select(AccountModel)
            if account_type in AccountingConfig.VALID_ACCOUNT_TYPES:
                stmt = stmt.where(AccountModel.account_type == account_type)
            if active_only:
                stmt = stmt.where(AccountModel.is_active.is_(True))
            rows = (await session.execute(stmt.order_by(AccountModel.code.asc()))).scalars().all()
            return list(rows)

    async def get_account(self, account_id: str, session: Any = None) -> AccountModel | None:
        if session is not None:
            return (await session.execute(select(AccountModel).where(AccountModel.id == account_id))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(AccountModel).where(AccountModel.id == account_id))).scalar_one_or_none()

    async def get_account_by_code(self, code: str, session: Any = None) -> AccountModel | None:
        c = code.strip().upper()
        if session is not None:
            return (await session.execute(select(AccountModel).where(AccountModel.code == c))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(AccountModel).where(AccountModel.code == c))).scalar_one_or_none()

    async def create_account(self, data: dict[str, Any]) -> AccountModel:
        async with self.module.app.db.get_session() as session:
            obj = AccountModel(**data)
            session.add(obj)
            await session.commit()
            await session.refresh(obj)
            return obj

    async def count_account_lines(self, account_id: str, session: Any) -> int:
        return int(
            (await session.execute(select(func.count(JournalEntryLineModel.id)).where(JournalEntryLineModel.account_id == account_id))).scalar()
            or 0
        )

    async def delete_account(self, account_id: str, session: Any) -> None:
        await session.execute(sqla_delete(AccountModel).where(AccountModel.id == account_id))

    # ─── Journals ──────────────────────────────────────────────────────────────

    async def list_journals(self, *, active_only: bool = False) -> list[AccountingJournalModel]:
        async with self.module.app.db.get_session() as session:
            stmt = select(AccountingJournalModel)
            if active_only:
                stmt = stmt.where(AccountingJournalModel.is_active.is_(True))
            rows = (await session.execute(stmt.order_by(AccountingJournalModel.code.asc()))).scalars().all()
            return list(rows)

    async def get_journal(self, journal_id: str, session: Any = None) -> AccountingJournalModel | None:
        if session is not None:
            return (await session.execute(select(AccountingJournalModel).where(AccountingJournalModel.id == journal_id))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(AccountingJournalModel).where(AccountingJournalModel.id == journal_id))).scalar_one_or_none()

    async def get_journal_by_code(self, code: str, session: Any = None) -> AccountingJournalModel | None:
        c = code.strip().upper()
        if session is not None:
            return (await session.execute(select(AccountingJournalModel).where(AccountingJournalModel.code == c))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(AccountingJournalModel).where(AccountingJournalModel.code == c))).scalar_one_or_none()

    async def create_journal(self, data: dict[str, Any]) -> AccountingJournalModel:
        async with self.module.app.db.get_session() as session:
            obj = AccountingJournalModel(**data)
            session.add(obj)
            await session.commit()
            await session.refresh(obj)
            return obj

    async def count_journal_entries(self, journal_id: str, session: Any) -> int:
        return int(
            (await session.execute(select(func.count(JournalEntryModel.id)).where(JournalEntryModel.journal_id == journal_id))).scalar()
            or 0
        )

    async def delete_journal(self, journal_id: str, session: Any) -> None:
        await session.execute(sqla_delete(AccountingJournalModel).where(AccountingJournalModel.id == journal_id))

    # ─── Entries & Trial Balance ───────────────────────────────────────────────

    async def count_entries_by_prefix(self, prefix: str, session: Any) -> int:
        return int(
            (await session.execute(select(func.count(JournalEntryModel.id)).where(JournalEntryModel.reference.like(f"{prefix}%")))).scalar()
            or 0
        )

    async def list_entries(
        self,
        *,
        search: str | None = None,
        journal_id: str | None = None,
        status: str | None = None,
        source_module: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> tuple[list[JournalEntryModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            stmt = select(JournalEntryModel)
            if journal_id:
                stmt = stmt.where(JournalEntryModel.journal_id == journal_id.strip())
            if status in AccountingConfig.VALID_ENTRY_STATUSES:
                stmt = stmt.where(JournalEntryModel.status == status)
            if source_module:
                stmt = stmt.where(JournalEntryModel.source_module == source_module.strip())
            if search:
                q = search.strip().lower()
                stmt = stmt.where(
                    or_(
                        func.lower(JournalEntryModel.reference).contains(q),
                        func.lower(JournalEntryModel.label).contains(q),
                        func.lower(func.coalesce(JournalEntryModel.source_reference, "")).contains(q),
                        func.lower(JournalEntryModel.source_module).contains(q),
                    )
                )
            total = int((await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar() or 0)
            rows = (
                await session.execute(
                    stmt.order_by(JournalEntryModel.entry_date.desc(), JournalEntryModel.created_at.desc())
                    .limit(lim)
                    .offset(off)
                )
            ).scalars().all()
            return list(rows), total

    async def get_entry(self, entry_id: str, session: Any = None) -> JournalEntryModel | None:
        if session is not None:
            return (await session.execute(select(JournalEntryModel).where(JournalEntryModel.id == entry_id))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(JournalEntryModel).where(JournalEntryModel.id == entry_id))).scalar_one_or_none()

    async def delete_entry(self, entry_id: str, session: Any) -> None:
        await session.execute(sqla_delete(JournalEntryLineModel).where(JournalEntryLineModel.entry_id == entry_id))
        await session.execute(sqla_delete(JournalEntryModel).where(JournalEntryModel.id == entry_id))

    async def get_trial_balance(self, *, source_module: str | None = None) -> list[dict[str, Any]]:
        async with self.module.app.db.get_session() as session:
            stmt = (
                select(
                    AccountModel.id,
                    AccountModel.code,
                    AccountModel.name,
                    AccountModel.account_type,
                    func.coalesce(func.sum(JournalEntryLineModel.debit), 0).label("total_debit"),
                    func.coalesce(func.sum(JournalEntryLineModel.credit), 0).label("total_credit"),
                )
                .join(JournalEntryLineModel, JournalEntryLineModel.account_id == AccountModel.id)
                .join(JournalEntryModel, JournalEntryModel.id == JournalEntryLineModel.entry_id)
                .where(JournalEntryModel.status == "posted")
            )
            if source_module:
                stmt = stmt.where(JournalEntryModel.source_module == source_module.strip())
            stmt = stmt.group_by(
                AccountModel.id, AccountModel.code, AccountModel.name, AccountModel.account_type
            ).order_by(AccountModel.code.asc())

            rows = (await session.execute(stmt)).all()
            result: list[dict[str, Any]] = []
            for row in rows:
                d = round(float(row.total_debit or 0), 2)
                c = round(float(row.total_credit or 0), 2)
                result.append(
                    {
                        "account_id": row.id,
                        "code": row.code,
                        "name": row.name,
                        "account_type": row.account_type,
                        "debit": d,
                        "credit": c,
                        "balance": round(d - c, 2),
                    }
                )
            return result
