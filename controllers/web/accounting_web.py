from __future__ import annotations

from base.components import admin_layout
from core.page_builder import Component, Page
from core.routing import Request, Response
from core.routing.decorator import require_permission


class AccountingWebController:
    """Contrôleur Web SPA pour MELODI Comptabilité (/admin/melodi_accounting/). Zéro requête DB."""

    @staticmethod
    @require_permission("melodi_accounting.accounting:read")
    async def index(request: Request, response: Response):
        content = Component(module_name="melodi_accounting", name="accounting_shell")
        content.add_template("spa/accounting_shell.html")
        page = Page("MELODI Comptabilité", admin_layout(content))
        return await response.render_page(page)
