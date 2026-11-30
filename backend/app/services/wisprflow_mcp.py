"""MCP diagnostic client for Wispr Flow; reports OAuth limitations explicitly."""
import json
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


def discover_wisprflow_tools() -> dict:
    s = get_settings()
    result = {
        "configured": bool(s.wisprflow_enabled and s.wisprflow_mcp_url),
        "connected": False,
        "auth_required": False,
        "server_url": s.wisprflow_mcp_url,
        "tools": [],
        "message": "",
    }
    if not s.wisprflow_enabled:
        result["message"] = "Integration disabled. Enable it in backend environment settings."
        return result
    headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
    # This optional token is only a generic bearer mechanism; it is not OAuth.
    if s.wisprflow_access_token:
        headers["Authorization"] = f"Bearer {s.wisprflow_access_token}"
    try:
        with httpx.Client(timeout=12.0, headers=headers) as client:
            response = client.post(s.wisprflow_mcp_url, json={
                "jsonrpc": "2.0", "id": 1, "method": "initialize",
                "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                           "clientInfo": {"name": "Reqvia", "version": s.app_version}},
            })
            if response.status_code == 401:
                result["auth_required"] = True
                result["message"] = "Wispr Flow requires authorization. Reqvia's current diagnostic client does not implement OAuth; no tools were accessed."
                return result
            response.raise_for_status()
            payload = _parse_response(response)
            if payload.get("error"):
                result["message"] = "MCP initialization returned a protocol error."
                return result
            session_id = response.headers.get("mcp-session-id")
            if session_id:
                client.headers.update({"mcp-session-id": session_id})
            client.post(s.wisprflow_mcp_url, json={"jsonrpc": "2.0", "method": "notifications/initialized"})
            response = client.post(s.wisprflow_mcp_url, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
            if response.status_code == 401:
                result["auth_required"] = True
                result["message"] = "Wispr Flow requires authorization for tool discovery. OAuth is not implemented in this client."
                return result
            response.raise_for_status()
            payload = _parse_response(response)
            if payload.get("error"):
                result["message"] = "MCP tool discovery returned a protocol error."
                return result
            result["tools"] = [{"name": tool.get("name", ""), "description": tool.get("description", "")[:500]} for tool in payload.get("result", {}).get("tools", [])]
            result["connected"] = True
            result["message"] = "MCP server responded and tool discovery succeeded."
            return result
    except httpx.HTTPStatusError as exc:
        result["message"] = f"MCP server returned HTTP {exc.response.status_code}."
    except httpx.HTTPError:
        result["message"] = "Unable to reach MCP server; check URL and network."
    except (ValueError, KeyError, TypeError):
        result["message"] = "MCP response could not be interpreted."
    return result
