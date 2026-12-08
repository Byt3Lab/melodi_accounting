"""Contrats d'actions, d'événements et de hooks pour `melodi_accounting`."""

ACTIONS = {
    "accounting.accounts.list": "Liste les comptes du plan comptable",
    "accounting.account.save": "Crée un compte comptable",
    "accounting.journals.list": "Liste les journaux comptables",
    "accounting.journal.save": "Crée un journal comptable",
    "accounting.entries.list": "Liste les écritures comptables",
    "accounting.entry.create": "Crée une écriture comptable (brouillon ou auto_post)",
    "accounting.entry.post": "Valide une écriture équilibrée (débit == crédit)",
    "accounting.entry.reverse": "Contrepasse une écriture validée",
    "accounting.trial_balance": "Calcule la balance générale par compte",
    "accounting.stats": "Retourne les indicateurs agrégés",
    "accounting.seed": "Initialise le plan comptable et les journaux par défaut",
}

EVENTS = (
    "accounting.entry.created",
    "accounting.entry.posted",
    "accounting.entry.reversed",
)

FILTER_HOOKS = (
    "accounting_account.before_delete",
    "accounting_journal.before_delete",
    "accounting_entry.before_delete",
)
