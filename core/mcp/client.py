"""
ALOS — MCP Client
Implements the Model Context Protocol (MCP) client side.
Connects to MCP servers via stdio (subprocess) or HTTP (SSE).

MCP uses JSON-RPC 2.0. This client supports:
  - stdio transport: spawn a local process, communicate via stdin/stdout
  - http transport: connect to an HTTP MCP server (SSE)

Spec reference: https://modelcontextprotocol.io/specification
"""

from __future__ import annotations
import json
import subprocess
import threading
import time
import uuid
from typing import Any
from utils.logger import get_logger

logger = get_logger(__name__)


# ── JSON-RPC helpers ──────────────────────────────────────────────────────────

def _rpc_request(method: str, params: dict | None = None, req_id: str | None = None) -> str:
    return json.dumps({
        "jsonrpc": "2.0",
        "method" : method,
        "params" : params or {},
        "id"     : req_id or str(uuid.uuid4())[:8],
    })

def _rpc_notify(method: str, params: dict | None = None) -> str:
    return json.dumps({"jsonrpc": "2.0", "method": method, "params": params or {}})


# ── Tool call result ──────────────────────────────────────────────────────────

class MCPToolResult:
    def __init__(self, tool_name: str, content: Any, is_error: bool = False):
        self.tool_name = tool_name
        self.content   = content
        self.is_error  = is_error

    def text(self) -> str:
        if isinstance(self.content, list):
            parts = []
            for block in self.content:
                if isinstance(block, dict) and block.get("type") == "text":
                    parts.append(block.get("text", ""))
                else:
                    parts.append(str(block))
            return "\n".join(parts)
        return str(self.content)

    def __repr__(self):
        return f"MCPToolResult({self.tool_name!r}, error={self.is_error})"


# ── Base transport ────────────────────────────────────────────────────────────

class MCPConnection:
    """Abstract base for MCP transports."""

    def __init__(self, server_name: str):
        self.server_name = server_name
        self.connected   = False
        self._tools: list[dict] = []
        self._resources: list[dict] = []

    def connect(self) -> bool:
        raise NotImplementedError

    def disconnect(self):
        raise NotImplementedError

    # ── MCP protocol methods ──────────────────────────────────────────────────

    def initialize(self) -> bool:
        """Send MCP initialize handshake."""
        try:
            req = _rpc_request("initialize", {
                "protocolVersion": "2024-11-05",
                "capabilities"   : {"tools": {}, "resources": {}},
                "clientInfo"     : {"name": "ALOS", "version": "2.0.0"},
            })
            resp = self._send_recv(req)
            if "result" in resp:
                # Send initialized notification
                self._send_recv(_rpc_notify("notifications/initialized"), expect_response=False)
                return True
        except Exception as e:
            logger.error(f"[MCP:{self.server_name}] Initialize failed: {e}")
        return False

    def list_tools(self) -> list[dict]:
        try:
            req  = _rpc_request("tools/list")
            resp = self._send_recv(req)
            self._tools = resp.get("result", {}).get("tools", [])
            return self._tools
        except Exception as e:
            logger.error(f"[MCP:{self.server_name}] list_tools failed: {e}")
            return []

    def call_tool(self, name: str, arguments: dict) -> MCPToolResult:
        try:
            req  = _rpc_request("tools/call", {"name": name, "arguments": arguments})
            resp = self._send_recv(req)
            result = resp.get("result", {})
            is_err = result.get("isError", False)
            return MCPToolResult(name, result.get("content", ""), is_err)
        except Exception as e:
            logger.error(f"[MCP:{self.server_name}] call_tool {name} failed: {e}")
            return MCPToolResult(name, str(e), is_error=True)

    def list_resources(self) -> list[dict]:
        try:
            req  = _rpc_request("resources/list")
            resp = self._send_recv(req)
            self._resources = resp.get("result", {}).get("resources", [])
            return self._resources
        except Exception as e:
            logger.debug(f"[MCP:{self.server_name}] list_resources: {e}")
            return []

    def _send_recv(self, payload: str, expect_response: bool = True, timeout: float = 10.0) -> dict:
        raise NotImplementedError


# ── stdio transport ───────────────────────────────────────────────────────────

class StdioMCPConnection(MCPConnection):
    """
    Connects to an MCP server by spawning a subprocess.
    The server reads JSON-RPC from stdin and writes to stdout.

    Example command: ["npx", "-y", "@modelcontextprotocol/server-filesystem", "/tmp"]
    """

    def __init__(self, server_name: str, command: list[str], env: dict | None = None):
        super().__init__(server_name)
        self._command = command
        self._env     = env
        self._proc: subprocess.Popen | None = None
        self._lock    = threading.Lock()
        self._pending: dict[str, dict] = {}

    def connect(self) -> bool:
        try:
            import os
            env = {**os.environ, **(self._env or {})}
            self._proc = subprocess.Popen(
                self._command,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True,
                env=env, bufsize=1,
            )
            self.connected = True
            logger.info(f"[MCP:{self.server_name}] Process started: {' '.join(self._command)}")
            return self.initialize()
        except Exception as e:
            logger.error(f"[MCP:{self.server_name}] Connect failed: {e}")
            return False

    def disconnect(self):
        self.connected = False
        if self._proc:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=3)
            except Exception:
                pass
            self._proc = None

    def _send_recv(self, payload: str,
                   expect_response: bool = True, timeout: float = 10.0) -> dict:
        if not self._proc:
            raise RuntimeError("Not connected")
        with self._lock:
            try:
                self._proc.stdin.write(payload + "\n")
                self._proc.stdin.flush()
                if not expect_response:
                    return {}
                deadline = time.time() + timeout
                while time.time() < deadline:
                    line = self._proc.stdout.readline()
                    if line:
                        return json.loads(line.strip())
                    time.sleep(0.05)
                raise TimeoutError(f"No response within {timeout}s")
            except Exception as e:
                raise RuntimeError(f"stdio transport error: {e}") from e


# ── HTTP/SSE transport (stub for future) ─────────────────────────────────────

class HttpMCPConnection(MCPConnection):
    """
    Connects to an MCP server over HTTP with Server-Sent Events.
    Stub implementation — fill in for remote MCP servers.
    """

    def __init__(self, server_name: str, base_url: str):
        super().__init__(server_name)
        self._base_url = base_url.rstrip("/")

    def connect(self) -> bool:
        try:
            import requests
            r = requests.post(
                f"{self._base_url}/mcp",
                json=json.loads(_rpc_request("initialize", {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "clientInfo": {"name": "ALOS", "version": "2.0.0"},
                })),
                timeout=5,
            )
            if r.ok:
                self.connected = True
                return True
        except Exception as e:
            logger.error(f"[MCP:{self.server_name}] HTTP connect: {e}")
        return False

    def disconnect(self):
        self.connected = False

    def _send_recv(self, payload: str,
                   expect_response: bool = True, timeout: float = 10.0) -> dict:
        import requests
        r = requests.post(
            f"{self._base_url}/mcp",
            data=payload,
            headers={"Content-Type": "application/json"},
            timeout=timeout,
        )
        r.raise_for_status()
        return r.json() if expect_response else {}
