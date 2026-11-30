"""Wispr Flow MCP OAuth discovery diagnostic (no token acquisition/storage)."""
import json
from urllib.parse import urlparse

import httpx
from app.core.config import get_settings


def _parse_response(response: httpx.Response):
    if "text/event-stream" in response.headers.get("content-type", ""):
        payloads = []
        for line in response.text.splitlines():
            if line.startswith("data:"):
                data = line[5:].strip()
                if data and data != "[DONE]":
                    try:
                        payloads.append(json.loads(data))
                    except json.JSONDecodeError:
                        pass
        return payloads[-1] if payloads else {}
    if response.content:
        try:
            return response.json()
        except ValueError:
            return {}
    return {}


def _well_known(origin: str, issuer_path: str, suffix: str):
    path = issuer_path.rstrip("/")
    if path:
        return f"{origin}/.well-known/{suffix}{path}"
    return f"{origin}/.well-known/{suffix}"


def _safe_metadata(client: httpx.Client, urls: list[str]):
    for url in urls:
        try:
            resp = client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict):
                    return url, data
        except (httpx.HTTPError, ValueError):
            continue
    return None, {}


def discover_wisprflow_tools() -> dict:
    s = get_settings()
    r = {
        "configured": bool(s.wisprflow_enabled and s.wisprflow_mcp_url),
        "connected": False,
        "server_url": s.wisprflow_mcp_url,
        "tools": [],
        "auth_required": False,
        "protected_resource_metadata": None,
        "authorization_server_metadata": None,
        "oauth_supported": False,
        "message": "",
    }
    if not s.wisprflow_enabled:
        r["message"] = "Integration disabled. Enable it in backend environment settings."
        return r

    parsed = urlparse(s.wisprflow_mcp_url)
    if parsed.scheme != "https" or parsed.hostname not in {"api.wisprflow.ai"}:
        r["message"] = "Discovery is restricted to the official HTTPS Wispr Flow host."
        return r

    headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
    if s.wisprflow_access_token:
        headers["Authorization"] = f"Bearer {s.wisprflow_access_token}"
    try:
        with httpx.Client(timeout=10.0, headers=headers, follow_redirects=False) as c:
            init = c.post(
                s.wisprflow_mcp_url,
                json={"jsonrpc": "2.0", "id": 1, "method": "initialize",
                      "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                                 "clientInfo": {"name": "Reqvia", "version": s.app_version}}},
            )
            if init.status_code == 401:
                r["auth_required"] = True
                challenge = init.headers.get("www-authenticate", "")
                metadata_url = None
                # Extract resource_metadata URL from a Bearer challenge.
                import re
                m = re.search(r'resource_metadata\\s*=\\s*"?([^",\\s]+)', challenge, re.I)
                if m:
                    metadata_url = m.group(1)
                candidates = [metadata_url] if metadata_url else []
                origin = f"{parsed.scheme}://{parsed.netloc}"
                candidates += [
                    f"{origin}/.well-known/oauth-protected-resource{parsed.path}",
                    f"{origin}/.well-known/oauth-protected-resource",
                ]
                prm_url, prm = _safe_metadata(c, [u for u in candidates if u])
                if prm:
                    r["protected_resource_metadata"] = {
                        "url": prm_url,
                        "resource": prm.get("resource"),
                        "authorization_servers": prm.get("authorization_servers", []),
                        "scopes_supported": prm.get("scopes_supported", []),
                    }
                    issuers = prm.get("authorization_servers", [])
                    for issuer in issuers[:2]:
                        ip = urlparse(issuer)
                        if ip.scheme != "https" or not ip.hostname:
                            continue
                        io = f"{ip.scheme}://{ip.netloc}"
                        pth = ip.path.rstrip("/")
                        urls = [
                            _well_known(io, pth, "oauth-authorization-server"),
                            _well_known(io, pth, "openid-configuration"),
                        ]
                        if pth:
                            urls.append(f"{issuer.rstrip('/')}/.well-known/openid-configuration")
                        as_url, as_data = _safe_metadata(c, urls)
                        if as_data:
                            r["authorization_server_metadata"] = {
                                "url": as_url,
                                "issuer": as_data.get("issuer"),
                                "authorization_endpoint": as_data.get("authorization_endpoint"),
                                "token_endpoint": as_data.get("token_endpoint"),
                                "registration_endpoint": as_data.get("registration_endpoint"),
                                "code_challenge_methods_supported": as_data.get("code_challenge_methods_supported", []),
                                "client_id_metadata_document_supported": as_data.get("client_id_metadata_document_supported"),
                            }
                            r["oauth_supported"] = bool(as_data.get("authorization_endpoint") and as_data.get("token_endpoint"))
                            break
                r["message"] = "OAuth authorization is required. Metadata discovery was attempted; this endpoint does not perform browser login or store OAuth tokens."
                return r
            init.raise_for_status()
            p = _parse_response(init)
            if p.get("error"):
                r["message"] = "MCP initialization returned an error."
                return r
            sid = init.headers.get("mcp-session-id")
            if sid:
                c.headers.update({"mcp-session-id": sid})
            c.post(s.wisprflow_mcp_url, json={"jsonrpc": "2.0", "method": "notifications/initialized"})
            resp = c.post(s.wisprflow_mcp_url, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
            resp.raise_for_status()
            p = _parse_response(resp)
            if p.get("error"):
                r["message"] = "MCP tool discovery returned an error."
                return r
            r["tools"] = [{"name": t.get("name", ""), "description": t.get("description", "")[:500]}
                          for t in p.get("result", {}).get("tools", [])]
            r["connected"] = True
            r["message"] = "MCP server responded and tool discovery succeeded."
            return r
    except httpx.HTTPStatusError as e:
        r["auth_required"] = e.response.status_code == 401
        r["message"] = f"MCP server returned HTTP {e.response.status_code}."
    except httpx.HTTPError:
        r["message"] = "Unable to reach MCP server; check URL, network and authorization."
    except (ValueError, KeyError, TypeError):
        r["message"] = "MCP response could not be interpreted."
    return r
