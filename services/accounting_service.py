from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from modules.melodi_accounting.config import AccountingConfig
from modules.melodi_accounting.models.accounting_model import (
    JournalEntryLineModel,
    JournalEntryModel,
)
from modules.melodi_accounting.repositories.accounting_repository import AccountingRepository


DEFAULT_ACCOUNTS: list[dict[str, Any]] = [
    {"code": "101", "name": "Capital social / Fonds associatifs", "account_type": "equity"},
    {"code": "401", "name": "Fournisseurs", "account_type": "liability", "is_reconcilable": True},
    {"code": "411", "name": "Clients & Membres", "account_type": "asset", "is_reconcilable": True},
    {"code": "443", "name": "TVA facturée", "account_type": "liability"},
    {"code": "445", "name": "TVA récupérable", "account_type": "asset"},
    {"code": "521", "name": "Banques", "account_type": "asset"},
    {"code": "571", "name": "Caisse", "account_type": "asset"},
    {"code": "601", "name": "Achats de marchandises", "account_type": "expense"},
    {"code": "624", "name": "Transports & frais généraux", "account_type": "expense"},
    {"code": "701", "name": "Ventes de marchandises", "account_type": "income"},
    {"code": "706", "name": "Prestations de services & Cotisations", "account_type": "income"},
]

DEFAULT_JOURNALS: list[dict[str, str]] = [
    {"code": "VT", "name": "Journal des Ventes", "journal_type": "sale"},
    {"code": "AC", "name": "Journal des Achats", "journal_type": "purchase"},
    {"code": "BQ", "name": "Journal de Banque", "journal_type": "bank"},
    {"code": "CA", "name": "Journal de Caisse", "journal_type": "cash"},
    {"code": "OD", "name": "Opérations Diverses", "journal_type": "misc"},
]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AccountingError(Exception):
    status_code = 400
    code = "ACCOUNTING_ERROR"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None, details: dict | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code
        self.details = details or {}


class AccountingValidationError(AccountingError):
    status_code = 400
    code = "VALIDATION_FAILED"


class AccountingNotFoundError(AccountingError):
    status_code = 404
    code = "NOT_FOUND"


class AccountingStateError(AccountingError):
    status_code = 409
    code = "INVALID_STATE"


class AccountingVetoError(AccountingError):
    status_code = 409
    code = "DELETE_RESTRICTED"


class AccountingService:
    def __init__(self, module: Any) -> None:
        self.module = module
        self.repo = AccountingRepository(module)

    async def _emit_event(self, event_name: str, payload: dict[str, Any]) -> None:
        try:
            await self.module.notify_event_listener(event_name, payload)
        except Exception:
            pass
        event_bus = getattr(getattr(self.module, "app", None), "event_bus", None)
        if event_bus and hasattr(event_bus, "publish"):
            try:
                await event_bus.publish(self.module.dirname, event_name, payload)
            except Exception:
                pass

    async def _run_before_delete(self, hook_name: str, entity: Any, entity_id: str, session: Any) -> None:
        payload = {"entity": entity, "entity_id": entity_id, "session": session, "allowed": True, "reason": None}
        result = await self.module.execute_filter(hook_name, payload)
        if isinstance(result, dict) and result.get("allowed", True) is False:
            raise AccountingVetoError(result.get("reason") or "Suppression refusée par un module dépendant.")

    def _dec(self, value: Any, default: str = "0") -> Decimal:
        try:
            return Decimal(str(default if value in (None, "") else value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except (InvalidOperation, TypeError, ValueError):
            raise AccountingValidationError(f"Montant invalide : {value}")

    async def get_stats(self, *, source_module: str | None = None) -> dict[str, Any]:
        return await self.repo.get_stats(source_module=source_module)

    # ─── Accounts ──────────────────────────────────────────────────────────────

    async def list_accounts(self, *, account_type: str | None = None, active_only: bool = False) -> list[dict[str, Any]]:
        return [a.to_dict() for a in await self.repo.list_accounts(account_type=account_type, active_only=active_only)]

    async def create_account(self, payload: dict[str, Any]) -> dict[str, Any]:
        code = str(payload.get("code") or "").strip().upper()
        name = str(payload.get("name") or "").strip()
        if not code or not name:
            raise AccountingValidationError("Les champs 'code' et 'name' sont requis.")
        atype = str(payload.get("account_type") or "asset").strip().lower()
        if atype not in AccountingConfig.VALID_ACCOUNT_TYPES:
            raise AccountingValidationError(f"account_type invalide ({AccountingConfig.VALID_ACCOUNT_TYPES}).")
        if await self.repo.get_account_by_code(code):
            raise AccountingStateError(f"Un compte avec le code {code} existe déjà.")

        created = await self.repo.create_account(
            {
                "id": f"acc_{uuid.uuid4().hex[:12]}",
                "code": code,
                "name": name,
                "account_type": atype,
                "parent_id": str(payload.get("parent_id") or "").strip() or None,
                "is_reconcilable": bool(payload.get("is_reconcilable", False)),
                "is_active": bool(payload.get("is_active", True)),
                "source_module": str(payload.get("source_module") or AccountingConfig.DEFAULT_SOURCE_MODULE).strip(),
                "source_reference": str(payload.get("source_reference") or "").strip() or None,
            }
        )
        return created.to_dict()

    async def delete_account(self, account_id: str) -> dict[str, Any]:
        aid = str(account_id or "").strip()
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_account(aid, session=session)
                if not entity:
                    raise AccountingNotFoundError(f"Compte introuvable : {aid}")
                if await self.repo.count_account_lines(aid, session) > 0:
                    raise AccountingStateError("Impossible de supprimer un compte utilisé dans des écritures.")
                await self._run_before_delete("accounting_account.before_delete", entity, aid, session)
                await self.repo.delete_account(aid, session=session)
        return {"id": aid, "deleted": True}

    # ─── Journals ──────────────────────────────────────────────────────────────

    async def list_journals(self, *, active_only: bool = False) -> list[dict[str, Any]]:
        return [j.to_dict() for j in await self.repo.list_journals(active_only=active_only)]

    async def create_journal(self, payload: dict[str, Any]) -> dict[str, Any]:
        code = str(payload.get("code") or "").strip().upper()
        name = str(payload.get("name") or "").strip()
        if not code or not name:
            raise AccountingValidationError("Les champs 'code' et 'name' sont requis.")
        jtype = str(payload.get("journal_type") or "misc").strip().lower()
        if jtype not in AccountingConfig.VALID_JOURNAL_TYPES:
            raise AccountingValidationError(f"journal_type invalide ({AccountingConfig.VALID_JOURNAL_TYPES}).")
        if await self.repo.get_journal_by_code(code):
            raise AccountingStateError(f"Un journal avec le code {code} existe déjà.")

        created = await self.repo.create_journal(
            {
                "id": f"acj_{uuid.uuid4().hex[:12]}",
                "code": code,
                "name": name,
                "journal_type": jtype,
                "is_active": bool(payload.get("is_active", True)),
                "source_module": str(payload.get("source_module") or AccountingConfig.DEFAULT_SOURCE_MODULE).strip(),
                "source_reference": str(payload.get("source_reference") or "").strip() or None,
            }
        )
        return created.to_dict()

    async def delete_journal(self, journal_id: str) -> dict[str, Any]:
        jid = str(journal_id or "").strip()
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_journal(jid, session=session)
                if not entity:
                    raise AccountingNotFoundError(f"Journal introuvable : {jid}")
                if await self.repo.count_journal_entries(jid, session) > 0:
                    raise AccountingStateError("Impossible de supprimer un journal contenant des écritures.")
                await self._run_before_delete("accounting_journal.before_delete", entity, jid, session)
                await self.repo.delete_journal(jid, session=session)
        return {"id": jid, "deleted": True}

    # ─── Journal Entries (Double-Entry) ────────────────────────────────────────

    async def list_entries(self, **kwargs: Any) -> dict[str, Any]:
        items, total = await self.repo.list_entries(**kwargs)
        return {"items": [e.to_dict() for e in items], "total": total}

    async def create_entry(self, payload: dict[str, Any], *, created_by: str | None = None) -> dict[str, Any]:
        journal_ref = str(payload.get("journal_id") or payload.get("journal_code") or "").strip()
        if not journal_ref:
            raise AccountingValidationError("journal_id (ou journal_code) est requis.")
        label = str(payload.get("label") or "").strip()
        if not label:
            raise AccountingValidationError("label est requis.")
        raw_lines = payload.get("lines")
        if not isinstance(raw_lines, list) or len(raw_lines) < 2:
            raise AccountingValidationError("Une écriture comptable doit contenir au moins 2 lignes.")

        auto_post = bool(payload.get("auto_post", False))
        metadata = payload.get("metadata")

        async with self.module.app.db.get_session() as session:
            async with session.begin():
                journal = await self.repo.get_journal(journal_ref, session=session) or await self.repo.get_journal_by_code(
                    journal_ref, session=session
                )
                if not journal:
                    raise AccountingNotFoundError(f"Journal introuvable : {journal_ref}")

                total_debit = Decimal("0.00")
                total_credit = Decimal("0.00")
                prepared_lines: list[dict[str, Any]] = []

                for idx, ln in enumerate(raw_lines):
                    if not isinstance(ln, dict):
                        raise AccountingValidationError(f"Ligne #{idx + 1} invalide.")
                    acc_ref = str(ln.get("account_id") or ln.get("account_code") or "").strip()
                    if not acc_ref:
                        raise AccountingValidationError(f"Ligne #{idx + 1} : account_id ou account_code requis.")
                    account = await self.repo.get_account(acc_ref, session=session) or await self.repo.get_account_by_code(
                        acc_ref, session=session
                    )
                    if not account:
                        raise AccountingNotFoundError(f"Compte introuvable : {acc_ref}")

                    debit = self._dec(ln.get("debit"), "0")
                    credit = self._dec(ln.get("credit"), "0")
                    if debit < 0 or credit < 0:
                        raise AccountingValidationError("Les montants débit et crédit doivent être >= 0.")
                    if debit == 0 and credit == 0:
                        raise AccountingValidationError(f"Ligne #{idx + 1} : débit ou crédit doit être > 0.")
                    if debit > 0 and credit > 0:
                        raise AccountingValidationError(f"Ligne #{idx + 1} : une ligne ne peut avoir débit ET crédit > 0.")

                    total_debit += debit
                    total_credit += credit
                    prepared_lines.append(
                        {
                            "id": f"ael_{uuid.uuid4().hex[:12]}",
                            "account_id": account.id,
                            "label": str(ln.get("label") or label).strip(),
                            "partner_name": str(ln.get("partner_name") or "").strip() or None,
                            "debit": debit,
                            "credit": credit,
                        }
                    )

                if auto_post and (total_debit <= 0 or total_debit != total_credit):
                    raise AccountingValidationError(
                        f"Écriture déséquilibrée : débit ({total_debit}) != crédit ({total_credit})."
                    )

                prefix = f"{journal.code}-{_utcnow().year}-"
                seq = await self.repo.count_entries_by_prefix(prefix, session=session) + 1
                ref = str(payload.get("reference") or "").strip().upper() or f"{prefix}{seq:05d}-{uuid.uuid4().hex[:4].upper()}"

                entry_id = f"ace_{uuid.uuid4().hex[:12]}"
                now = _utcnow()
                entry = JournalEntryModel(
                    id=entry_id,
                    reference=ref,
                    journal_id=journal.id,
                    entry_date=now,
                    label=label,
                    status="posted" if auto_post else "draft",
                    total_debit=total_debit,
                    total_credit=total_credit,
                    currency_code=str(payload.get("currency_code") or AccountingConfig.DEFAULT_CURRENCY).strip().upper(),
                    branch_id=str(payload.get("branch_id") or "").strip() or None,
                    invoice_id=str(payload.get("invoice_id") or "").strip() or None,
                    payment_id=str(payload.get("payment_id") or "").strip() or None,
                    source_module=str(payload.get("source_module") or AccountingConfig.DEFAULT_SOURCE_MODULE).strip(),
                    source_entity_type=str(payload.get("source_entity_type") or "").strip() or None,
                    source_entity_id=str(payload.get("source_entity_id") or "").strip() or None,
                    source_reference=str(payload.get("source_reference") or "").strip() or None,
                    source_url=str(payload.get("source_url") or "").strip() or None,
                    metadata_json=json.dumps(metadata, ensure_ascii=False) if isinstance(metadata, (dict, list)) else None,
                    created_by=str(created_by).strip() if created_by else None,
                    posted_at=now if auto_post else None,
                )
                for pl in prepared_lines:
                    entry.lines.append(JournalEntryLineModel(entry_id=entry_id, **pl))

                session.add(entry)
                await session.flush()
                await session.refresh(entry)
                result = entry.to_dict()

        await self._emit_event("accounting.entry.created", result)
        if auto_post:
            await self._emit_event("accounting.entry.posted", result)
        return result

    async def post_entry(self, entry_id: str) -> dict[str, Any]:
        eid = str(entry_id or "").strip()
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entry = await self.repo.get_entry(eid, session=session)
                if not entry:
                    raise AccountingNotFoundError(f"Écriture introuvable : {eid}")
                if entry.status != "draft":
                    raise AccountingStateError("Seule une écriture en brouillon peut être validée.")
                td = Decimal(str(entry.total_debit or 0))
                tc = Decimal(str(entry.total_credit or 0))
                if td <= 0 or td != tc:
                    raise AccountingValidationError(f"Écriture déséquilibrée : débit ({td}) != crédit ({tc}).")
                entry.status = "posted"
                entry.posted_at = _utcnow()
                await session.flush()
                result = entry.to_dict()

        await self._emit_event("accounting.entry.posted", result)
        return result

    async def reverse_entry(self, entry_id: str, *, reason: str = "Contrepassation") -> dict[str, Any]:
        eid = str(entry_id or "").strip()
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                orig = await self.repo.get_entry(eid, session=session)
                if not orig:
                    raise AccountingNotFoundError(f"Écriture introuvable : {eid}")
                if orig.status != "posted":
                    raise AccountingStateError("Seule une écriture validée peut être contrepassée.")

                orig.status = "reversed"
                rev_id = f"ace_{uuid.uuid4().hex[:12]}"
                now = _utcnow()
                rev = JournalEntryModel(
                    id=rev_id,
                    reference=f"REV-{orig.reference}-{uuid.uuid4().hex[:4].upper()}",
                    journal_id=orig.journal_id,
                    entry_date=now,
                    label=f"{reason} : {orig.label}",
                    status="posted",
                    total_debit=orig.total_credit,
                    total_credit=orig.total_debit,
                    currency_code=orig.currency_code,
                    branch_id=orig.branch_id,
                    reversed_entry_id=orig.id,
                    source_module=orig.source_module,
                    source_entity_type=orig.source_entity_type,
                    source_entity_id=orig.source_entity_id,
                    source_reference=orig.reference,
                    source_url=orig.source_url,
                    posted_at=now,
                )
                for ln in orig.lines:
                    rev.lines.append(
                        JournalEntryLineModel(
                            id=f"ael_{uuid.uuid4().hex[:12]}",
                            entry_id=rev_id,
                            account_id=ln.account_id,
                            label=f"{reason} : {ln.label}",
                            partner_name=ln.partner_name,
                            debit=ln.credit,
                            credit=ln.debit,
                        )
                    )
                session.add(rev)
                await session.flush()
                await session.refresh(rev)
                result = {"original": orig.to_dict(), "reversal": rev.to_dict()}

        await self._emit_event("accounting.entry.reversed", result)
        return result

    async def delete_entry(self, entry_id: str) -> dict[str, Any]:
        eid = str(entry_id or "").strip()
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entry = await self.repo.get_entry(eid, session=session)
                if not entry:
                    raise AccountingNotFoundError(f"Écriture introuvable : {eid}")
                if entry.status != "draft":
                    raise AccountingStateError("Seule une écriture en brouillon peut être supprimée (utilisez la contrepassation).")
                await self._run_before_delete("accounting_entry.before_delete", entry, eid, session)
                await self.repo.delete_entry(eid, session=session)
        return {"id": eid, "deleted": True}

    async def get_trial_balance(self, *, source_module: str | None = None) -> dict[str, Any]:
        rows = await self.repo.get_trial_balance(source_module=source_module)
        total_debit = round(sum(r["debit"] for r in rows), 2)
        total_credit = round(sum(r["credit"] for r in rows), 2)
        return {
            "rows": rows,
            "total_debit": total_debit,
            "total_credit": total_credit,
            "is_balanced": abs(total_debit - total_credit) < 0.005,
        }

    async def seed_defaults(self) -> dict[str, int]:
        created = {"accounts": 0, "journals": 0}
        for acc in DEFAULT_ACCOUNTS:
            if not await self.repo.get_account_by_code(acc["code"]):
                await self.create_account(acc)
                created["accounts"] += 1
        for j in DEFAULT_JOURNALS:
            if not await self.repo.get_journal_by_code(j["code"]):
                await self.create_journal(j)
                created["journals"] += 1
        return created
