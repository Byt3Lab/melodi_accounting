from __future__ import annotations

from typing import Any

from core.routing import Request, Response
from core.routing.decorator import require_permission
from modules.melodi_accounting.config import AccountingConfig
from modules.melodi_accounting.services import AccountingError, AccountingService


class AccountingAPIController:
    """Contrôleur API REST JSON autonome pour `melodi_accounting`."""

    @staticmethod
    def _get_service(request: Request) -> AccountingService:
        module = getattr(request, "module", None) or request.app.module_manager.modules.get("melodi_accounting")
        if module and getattr(module, "accounting_service", None):
            return module.accounting_service
        return AccountingService(module)

    @staticmethod
    async def _read_json(request: Request) -> dict[str, Any]:
        if hasattr(request, "get_json"):
            data = request.get_json()
            if hasattr(data, "__await__"):
                data = await data
            return data if isinstance(data, dict) else {}
        data = getattr(request, "json", None)
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _query(request: Request) -> dict[str, Any]:
        return getattr(request, "args", None) or getattr(request, "query", None) or {}

    @staticmethod
    def _parse_pagination(q: dict[str, Any]) -> tuple[int, int]:
        try:
            limit = int(q.get("limit", AccountingConfig.DEFAULT_LIMIT))
        except (TypeError, ValueError):
            limit = AccountingConfig.DEFAULT_LIMIT
        try:
            offset = int(q.get("offset", 0))
        except (TypeError, ValueError):
            offset = 0
        return limit, offset

    @staticmethod
    def _error_response(response: Response, exc: Exception):
        if isinstance(exc, AccountingError):
            return response.render_json(
                {"success": False, "error": {"code": exc.code, "message": exc.message, "details": exc.details}},
                status_code=exc.status_code,
            )
        return response.render_json(
            {"success": False, "error": {"code": "INTERNAL_ERROR", "message": str(exc)}},
            status_code=500,
        )

    @staticmethod
    @require_permission("melodi_accounting.accounting:read")
    async def stats(request: Request, response: Response):
        try:
            q = AccountingAPIController._query(request)
            data = await AccountingAPIController._get_service(request).get_stats(
                source_module=q.get("source_module") or None
            )
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:read")
    async def list_accounts(request: Request, response: Response):
        try:
            q = AccountingAPIController._query(request)
            items = await AccountingAPIController._get_service(request).list_accounts(
                account_type=q.get("account_type") or None
            )
            return response.render_json({"success": True, "data": items})
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:write")
    async def create_account(request: Request, response: Response):
        try:
            body = await AccountingAPIController._read_json(request)
            data = await AccountingAPIController._get_service(request).create_account(body)
            return response.render_json({"success": True, "data": data}, status_code=201)
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:write")
    async def delete_account(request: Request, response: Response):
        try:
            aid = request.params.get("account_id") or AccountingAPIController._query(request).get("id")
            data = await AccountingAPIController._get_service(request).delete_account(str(aid or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:read")
    async def list_journals(request: Request, response: Response):
        try:
            items = await AccountingAPIController._get_service(request).list_journals()
            return response.render_json({"success": True, "data": items})
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:write")
    async def create_journal(request: Request, response: Response):
        try:
            body = await AccountingAPIController._read_json(request)
            data = await AccountingAPIController._get_service(request).create_journal(body)
            return response.render_json({"success": True, "data": data}, status_code=201)
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:write")
    async def delete_journal(request: Request, response: Response):
        try:
            jid = request.params.get("journal_id") or AccountingAPIController._query(request).get("id")
            data = await AccountingAPIController._get_service(request).delete_journal(str(jid or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:read")
    async def list_entries(request: Request, response: Response):
        try:
            q = AccountingAPIController._query(request)
            limit, offset = AccountingAPIController._parse_pagination(q)
            res = await AccountingAPIController._get_service(request).list_entries(
                search=q.get("search") or q.get("q") or None,
                journal_id=q.get("journal_id") or None,
                status=q.get("status") or None,
                source_module=q.get("source_module") or None,
                limit=limit,
                offset=offset,
            )
            return response.render_json(
                {"success": True, "data": res["items"], "meta": {"total": res["total"], "limit": limit, "offset": offset}}
            )
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:write")
    async def create_entry(request: Request, response: Response):
        try:
            body = await AccountingAPIController._read_json(request)
            user = getattr(request, "user", None)
            uid = getattr(user, "id", None) if user is not None and not isinstance(user, dict) else (user or {}).get("id")
            data = await AccountingAPIController._get_service(request).create_entry(
                body, created_by=str(uid) if uid else None
            )
            return response.render_json({"success": True, "data": data}, status_code=201)
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:write")
    async def post_entry(request: Request, response: Response):
        try:
            body = await AccountingAPIController._read_json(request)
            q = AccountingAPIController._query(request)
            eid = body.get("entry_id") or body.get("id") or q.get("id")
            data = await AccountingAPIController._get_service(request).post_entry(str(eid or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:write")
    async def reverse_entry(request: Request, response: Response):
        try:
            body = await AccountingAPIController._read_json(request)
            q = AccountingAPIController._query(request)
            eid = body.get("entry_id") or body.get("id") or q.get("id")
            reason = str(body.get("reason") or "Contrepassation")
            data = await AccountingAPIController._get_service(request).reverse_entry(str(eid or ""), reason=reason)
            return response.render_json({"success": True, "data": data}, status_code=201)
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:write")
    async def delete_entry(request: Request, response: Response):
        try:
            eid = request.params.get("entry_id") or AccountingAPIController._query(request).get("id")
            data = await AccountingAPIController._get_service(request).delete_entry(str(eid or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:read")
    async def trial_balance(request: Request, response: Response):
        try:
            q = AccountingAPIController._query(request)
            data = await AccountingAPIController._get_service(request).get_trial_balance(
                source_module=q.get("source_module") or None
            )
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_accounting.accounting:write")
    async def seed_defaults(request: Request, response: Response):
        try:
            data = await AccountingAPIController._get_service(request).seed_defaults()
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return AccountingAPIController._error_response(response, exc)
