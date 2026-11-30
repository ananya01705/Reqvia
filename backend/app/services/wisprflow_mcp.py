"""MCP diagnostic client for Wispr Flow's Streamable HTTP endpoint."""
import json
import httpx
from app.core.config import get_settings

def _parse_response(response: httpx.Response):
    if "text/event-stream" in response.headers.get("content-type", ""):
        payloads=[]
        for line in response.text.splitlines():
            if line.startswith("data:"):
                data=line[5:].strip()
                if data and data != "[DONE]":
                    try: payloads.append(json.loads(data))
                    except json.JSONDecodeError: pass
        return payloads[-1] if payloads else {}
    if response.content:
        try: return response.json()
        except ValueError: return {}
    return {}

def discover_wisprflow_tools() -> dict:
    s=get_settings();r={"configured":bool(s.wisprflow_enabled and s.wisprflow_mcp_url),"connected":False,"server_url":s.wisprflow_mcp_url,"tools":[],"message":""}
    if not s.wisprflow_enabled:
        r["message"]="Integration disabled. Enable it in backend environment settings.";return r
    h={"Accept":"application/json, text/event-stream","Content-Type":"application/json"}
    if s.wisprflow_access_token:h["Authorization"]=f"Bearer {s.wisprflow_access_token}"
    try:
        with httpx.Client(timeout=12.0,headers=h) as c:
            x=c.post(s.wisprflow_mcp_url,json={"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"Reqvia","version":s.app_version}}});x.raise_for_status()
            p=_parse_response(x)
            if p.get("error"):r["message"]="MCP initialization returned an error.";return r
            sid=x.headers.get("mcp-session-id")
            if sid:c.headers.update({"mcp-session-id":sid})
            c.post(s.wisprflow_mcp_url,json={"jsonrpc":"2.0","method":"notifications/initialized"})
            x=c.post(s.wisprflow_mcp_url,json={"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}});x.raise_for_status();p=_parse_response(x)
            if p.get("error"):r["message"]="MCP tool discovery returned an error.";return r
            r["tools"]=[{"name":t.get("name",""),"description":t.get("description","")[:500]} for t in p.get("result",{}).get("tools",[])]
            r["connected"]=True;r["message"]="MCP server responded and tool discovery succeeded.";return r
    except httpx.HTTPStatusError as e:r["message"]=f"MCP server returned HTTP {e.response.status_code}."
    except httpx.HTTPError:r["message"]="Unable to reach MCP server; check URL, network and authorization."
    except (ValueError,KeyError,TypeError):r["message"]="MCP response could not be interpreted."
    return r
