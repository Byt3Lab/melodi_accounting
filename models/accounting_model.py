from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import relationship

from core.orm.model import BaseModel
from modules.melodi_accounting.config import AccountingConfig, AccountingTables


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AccountModel(BaseModel):
    """Compte du plan comptable général (SYSCOHADA / PCG / personnalisé)."""

    __tablename__ = AccountingTables.ACCOUNTS
    __table_args__ = (
        Index(f"ix_{AccountingTables.ACCOUNTS}_code", "code", unique=True),
        Index(f"ix_{AccountingTables.ACCOUNTS}_type", "account_type"),
        Index(f"ix_{AccountingTables.ACCOUNTS}_source", "source_module"),
    )

    id = Column(String(40), primary_key=True)
    code = Column(String(32), nullable=False, unique=True)
    name = Column(String(160), nullable=False)
    account_type = Column(String(24), nullable=False, default="asset")
    parent_id = Column(String(40), nullable=True)
    is_reconcilable = Column(Boolean, nullable=False, default=False)
    is_active = Column(Boolean, nullable=False, default=True)

    source_module = Column(String(64), nullable=False, default=AccountingConfig.DEFAULT_SOURCE_MODULE)
    source_reference = Column(String(120), nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "account_type": self.account_type,
            "parent_id": self.parent_id,
            "is_reconcilable": bool(self.is_reconcilable),
            "is_active": bool(self.is_active),
            "source_module": self.source_module,
            "source_reference": self.source_reference,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class AccountingJournalModel(BaseModel):
    """Journal comptable (Ventes, Achats, Banque, Caisse, Opérations Diverses)."""

    __tablename__ = AccountingTables.JOURNALS
    __table_args__ = (
        Index(f"ix_{AccountingTables.JOURNALS}_code", "code", unique=True),
        Index(f"ix_{AccountingTables.JOURNALS}_source", "source_module"),
    )

    id = Column(String(40), primary_key=True)
    code = Column(String(24), nullable=False, unique=True)
    name = Column(String(140), nullable=False)
    journal_type = Column(String(24), nullable=False, default="misc")
    is_active = Column(Boolean, nullable=False, default=True)

    source_module = Column(String(64), nullable=False, default=AccountingConfig.DEFAULT_SOURCE_MODULE)
    source_reference = Column(String(120), nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "journal_type": self.journal_type,
            "is_active": bool(self.is_active),
            "source_module": self.source_module,
            "source_reference": self.source_reference,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class JournalEntryModel(BaseModel):
    """Pièce / Écriture comptable en partie double (en-tête)."""

    __tablename__ = AccountingTables.ENTRIES
    __table_args__ = (
        Index(f"ix_{AccountingTables.ENTRIES}_ref", "reference", unique=True),
        Index(f"ix_{AccountingTables.ENTRIES}_journal", "journal_id"),
        Index(f"ix_{AccountingTables.ENTRIES}_status", "status"),
        Index(f"ix_{AccountingTables.ENTRIES}_source", "source_module"),
    )

    id = Column(String(40), primary_key=True)
    reference = Column(String(64), nullable=False, unique=True)
    journal_id = Column(String(40), ForeignKey(f"{AccountingTables.JOURNALS}.id", ondelete="RESTRICT"), nullable=False)
    entry_date = Column(DateTime, nullable=False, default=_utcnow)
    label = Column(String(255), nullable=False)
    status = Column(String(24), nullable=False, default="draft")
    total_debit = Column(Numeric(18, 2), nullable=False, default=Decimal("0.00"))
    total_credit = Column(Numeric(18, 2), nullable=False, default=Decimal("0.00"))
    currency_code = Column(String(12), nullable=False, default=AccountingConfig.DEFAULT_CURRENCY)

    # Références logiques optionnelles inter-modules (sans FK physique)
    branch_id = Column(String(64), nullable=True)
    invoice_id = Column(String(64), nullable=True)
    payment_id = Column(String(64), nullable=True)
    reversed_entry_id = Column(String(40), nullable=True)

    # Traçabilité d'origine
    source_module = Column(String(64), nullable=False, default=AccountingConfig.DEFAULT_SOURCE_MODULE)
    source_entity_type = Column(String(64), nullable=True)
    source_entity_id = Column(String(80), nullable=True)
    source_reference = Column(String(120), nullable=True)
    source_url = Column(String(255), nullable=True)
    metadata_json = Column(Text, nullable=True)
    created_by = Column(String(64), nullable=True)

    posted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)

    lines = relationship(
        "JournalEntryLineModel",
        primaryjoin="JournalEntryModel.id == foreign(JournalEntryLineModel.entry_id)",
        back_populates="entry",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def to_dict(self, include_lines: bool = True) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "reference": self.reference,
            "journal_id": self.journal_id,
            "entry_date": self.entry_date.isoformat() if self.entry_date else None,
            "label": self.label,
            "status": self.status,
            "total_debit": float(self.total_debit or 0),
            "total_credit": float(self.total_credit or 0),
            "currency_code": self.currency_code,
            "branch_id": self.branch_id,
            "invoice_id": self.invoice_id,
            "payment_id": self.payment_id,
            "reversed_entry_id": self.reversed_entry_id,
            "source_module": self.source_module,
            "source_entity_type": self.source_entity_type,
            "source_entity_id": self.source_entity_id,
            "source_reference": self.source_reference,
            "source_url": self.source_url,
            "created_by": self.created_by,
            "posted_at": self.posted_at.isoformat() if self.posted_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_lines:
            data["lines"] = [ln.to_dict() for ln in (self.lines or [])]
        return data


class JournalEntryLineModel(BaseModel):
    """Ligne d'écriture comptable (débit ou crédit sur un compte)."""

    __tablename__ = AccountingTables.ENTRY_LINES
    __table_args__ = (
        Index(f"ix_{AccountingTables.ENTRY_LINES}_entry", "entry_id"),
        Index(f"ix_{AccountingTables.ENTRY_LINES}_account", "account_id"),
    )

    id = Column(String(40), primary_key=True)
    entry_id = Column(String(40), nullable=False)
    account_id = Column(String(40), ForeignKey(f"{AccountingTables.ACCOUNTS}.id", ondelete="RESTRICT"), nullable=False)
    label = Column(String(255), nullable=False)
    partner_name = Column(String(160), nullable=True)
    debit = Column(Numeric(18, 2), nullable=False, default=Decimal("0.00"))
    credit = Column(Numeric(18, 2), nullable=False, default=Decimal("0.00"))

    entry = relationship(
        "JournalEntryModel",
        primaryjoin="foreign(JournalEntryLineModel.entry_id) == JournalEntryModel.id",
        back_populates="lines",
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "entry_id": self.entry_id,
            "account_id": self.account_id,
            "label": self.label,
            "partner_name": self.partner_name,
            "debit": float(self.debit or 0),
            "credit": float(self.credit or 0),
        }
