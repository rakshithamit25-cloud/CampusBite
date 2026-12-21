"""Swiggy Food MCP client.

Official tools only (https://mcp.swiggy.com/builders/docs/reference/food/):
  Discover: search_restaurants, get_restaurant_menu, search_menu, get_addresses, create_address, delete_address
  Cart: update_food_cart, get_food_cart, flush_food_cart, fetch_food_coupons, apply_food_coupon
  Payment: get_payment_options, check_payment_status, confirm_order
  Order: place_food_order
  Track: track_food_order, get_food_delivery_status, get_food_order_details, get_food_orders
  Support: report_error

Auth is OAuth 2.1 + PKCE against https://mcp.swiggy.com.
Live tool calls are made only when SWIGGY_MCP_MODE=live and a real access token is present.
This module never invents successful Swiggy transactions.
"""

from __future__ import annotations

import hashlib
import secrets
from typing import Any
from urllib.parse import urlencode

import httpx

from .config import settings

FOOD_TOOLS = [
    "search_restaurants",
    "get_restaurant_menu",
    "search_menu",
    "get_addresses",
    "create_address",
    "delete_address",
    "update_food_cart",
    "get_food_cart",
    "flush_food_cart",
    "fetch_food_coupons",
    "apply_food_coupon",
    "get_payment_options",
    "check_payment_status",
    "confirm_order",
    "place_food_order",
    "track_food_order",
    "get_food_delivery_status",
    "get_food_order_details",
    "get_food_orders",
    "report_error",
]


def mcp_status() -> dict:
    live = settings.mcp_live_enabled
    return {
        "mode": "live" if live else "simulated",
        "live_enabled": live,
        "food_endpoint": settings.swiggy_mcp_food_url,
        "auth_base": settings.swiggy_mcp_auth_base,
        "has_access_token": bool(settings.swiggy_mcp_access_token),
        "tools": FOOD_TOOLS,
        "docs": "https://mcp.swiggy.com/builders/docs/reference/food/",
        "auth_docs": "https://mcp.swiggy.com/builders/docs/start/authenticate/",
        "note": (
            "Live Swiggy orders require OAuth 2.1 PKCE and an allowlisted redirect URI. "
            "This prototype uses a labelled simulated catalog until a real token is configured."
            if not live
            else "Live MCP token is configured. Tool failures are returned as errors, never as fake success."
        ),
    }


def pkce_pair() -> dict[str, str]:
    verifier = secrets.token_urlsafe(32)
    challenge = hashlib.sha256(verifier.encode("ascii")).digest()
    import base64

    code_challenge = base64.urlsafe_b64encode(challenge).rstrip(b"=").decode("ascii")
    return {"code_verifier": verifier, "code_challenge": code_challenge}


def authorize_url(code_challenge: str, state: str) -> str:
    query = urlencode(
        {
            "response_type": "code",
            "client_id": settings.swiggy_mcp_client_id or "campusbite-local",
            "redirect_uri": settings.swiggy_mcp_redirect_uri,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "state": state,
            "scope": "mcp:tools",
        }
    )
    return f"{settings.swiggy_mcp_auth_base}/auth/authorize?{query}"


async def exchange_code(code: str, code_verifier: str) -> dict:
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            f"{settings.swiggy_mcp_auth_base}/auth/token",
            json={
                "grant_type": "authorization_code",
                "code": code,
                "code_verifier": code_verifier,
                "redirect_uri": settings.swiggy_mcp_redirect_uri,
            },
        )
    try:
        body = response.json()
    except Exception:
        body = {"raw": response.text}
    return {"ok": response.is_success, "status": response.status_code, "body": body}


async def refresh_access_token(refresh_token: str) -> dict:
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            f"{settings.swiggy_mcp_auth_base}/auth/token",
            json={"grant_type": "refresh_token", "refresh_token": refresh_token},
        )
    try:
        body = response.json()
    except Exception:
        body = {"raw": response.text}
    return {"ok": response.is_success, "status": response.status_code, "body": body}


async def call_food_tool(name: str, arguments: dict[str, Any] | None = None) -> dict:
    if name not in FOOD_TOOLS:
        return {
            "ok": False,
            "error": f"Unknown Food MCP tool '{name}'. CampusBite only calls documented tools.",
            "simulated": False,
        }
    if not settings.mcp_live_enabled:
        return {
            "ok": False,
            "simulated": True,
            "tool": name,
            "error": (
                "Swiggy Food MCP is in simulated mode. Configure SWIGGY_MCP_MODE=live and a real "
                "OAuth access token from https://mcp.swiggy.com/builders/docs/start/authenticate/ "
                "before placing a live order. Catalog data below is CampusBite sample data, not a Swiggy transaction."
            ),
        }
    payload = {
        "jsonrpc": "2.0",
        "id": secrets.token_hex(8),
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments or {}},
    }
    headers = {
        "Authorization": f"Bearer {settings.swiggy_mcp_access_token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(settings.swiggy_mcp_food_url, headers=headers, json=payload)
        body: Any
        try:
            body = response.json()
        except Exception:
            body = {"raw": response.text}
        if response.status_code == 401:
            return {
                "ok": False,
                "simulated": False,
                "tool": name,
                "error": "Swiggy MCP returned 401. Refresh the OAuth token; do not invent a successful order.",
                "rpc": body,
            }
        if not response.is_success:
            return {
                "ok": False,
                "simulated": False,
                "tool": name,
                "error": f"Swiggy MCP HTTP {response.status_code}",
                "rpc": body,
            }
        rpc_error = body.get("error") if isinstance(body, dict) else None
        if rpc_error:
            return {
                "ok": False,
                "simulated": False,
                "tool": name,
                "error": rpc_error,
                "rpc": body,
            }
        return {"ok": True, "simulated": False, "tool": name, "rpc": body}
    except httpx.HTTPError as exc:
        return {
            "ok": False,
            "simulated": False,
            "tool": name,
            "error": f"Network error calling Swiggy Food MCP: {exc}",
        }
