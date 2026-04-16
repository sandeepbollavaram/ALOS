"""
ALOS — MCP Registry
Manages multiple MCP server connections. Provides a unified tool-call interface.

Usage:
    MCPRegistry.add_stdio("filesystem", ["npx", "-y", "@mcp/server-filesystem", "/home"])
    MCPRegistry.connect_all()
    result = MCPRegistry.call_tool("read_file", {"path": "/tmp/test.txt"})
    tools  = MCPRegistry.all_tool_specs()   # Pass to LLM
"""

from __future__ import annotations
import threading
from core.mcp.client import MCPConnection, StdioMCPConnection, HttpMCPConnection, MCPToolResult
from utils.logger import get_logger

logger = get_logger(__name__)
_lock  = threading.Lock()


class MCPRegistry:
    """Singleton — use class methods."""

    _servers: dict[str, MCPConnection] = {}
    _tool_map: dict[str, str] = {}   # tool_name → server_name

    # ── Registration ──────────────────────────────────────────────────────────

    @classmethod
    def add_stdio(cls, name: str, command: list[str], env: dict | None = None):
        """Register a stdio MCP server (connect later)."""
        with _lock:
            cls._servers[name] = StdioMCPConnection(name, command, env)
            logger.info(f"[MCPRegistry] Registered stdio server: {name}")

    @classmethod
    def add_http(cls, name: str, base_url: str):
        """Register an HTTP MCP server (connect later)."""
        with _lock:
            cls._servers[name] = HttpMCPConnection(name, base_url)
            logger.info(f"[MCPRegistry] Registered HTTP server: {name}")

    @classmethod
    def remove(cls, name: str):
        with _lock:
            srv = cls._servers.pop(name, None)
            if srv:
                srv.disconnect()

    # ── Connectivity ──────────────────────────────────────────────────────────

    @classmethod
    def connect(cls, name: str) -> bool:
        srv = cls._servers.get(name)
        if not srv:
            return False
        ok = srv.connect()
        if ok:
            cls._rebuild_tool_map()
        return ok

    @classmethod
    def connect_all(cls):
        """Connect all registered servers in background threads."""
        for name in list(cls._servers):
            threading.Thread(
                target=cls.connect, args=(name,),
                daemon=True, name=f"mcp-connect-{name}"
            ).start()

    @classmethod
    def disconnect(cls, name: str):
        srv = cls._servers.get(name)
        if srv:
            srv.disconnect()
            cls._rebuild_tool_map()

    @classmethod
    def disconnect_all(cls):
        for srv in cls._servers.values():
            try:
                srv.disconnect()
            except Exception:
                pass

    # ── Tool access ───────────────────────────────────────────────────────────

    @classmethod
    def all_tool_specs(cls) -> list[dict]:
        """Aggregate tool specs from all connected servers."""
        specs = []
        for srv in cls._servers.values():
            if srv.connected:
                for t in srv._tools:
                    specs.append({
                        "name"       : t.get("name", ""),
                        "description": t.get("description", ""),
                        "parameters" : t.get("inputSchema", {}),
                        "_server"    : srv.server_name,
                    })
        return specs

    @classmethod
    def call_tool(cls, tool_name: str, arguments: dict) -> MCPToolResult:
        """Find the right server and call the tool."""
        server_name = cls._tool_map.get(tool_name)
        if not server_name:
            return MCPToolResult(tool_name, f"Tool '{tool_name}' not found in any MCP server.", True)
        srv = cls._servers.get(server_name)
        if not srv or not srv.connected:
            return MCPToolResult(tool_name, f"MCP server '{server_name}' not connected.", True)
        return srv.call_tool(tool_name, arguments)

    # ── Status ────────────────────────────────────────────────────────────────

    @classmethod
    def status(cls) -> list[dict]:
        return [
            {
                "name"      : name,
                "connected" : srv.connected,
                "tools"     : len(srv._tools),
            }
            for name, srv in cls._servers.items()
        ]

    @classmethod
    def connected_count(cls) -> int:
        return sum(1 for s in cls._servers.values() if s.connected)

    # ── Internal ──────────────────────────────────────────────────────────────

    @classmethod
    def _rebuild_tool_map(cls):
        with _lock:
            cls._tool_map = {}
            for name, srv in cls._servers.items():
                if srv.connected:
                    for t in srv._tools:
                        cls._tool_map[t.get("name", "")] = name

    # ── Default servers ───────────────────────────────────────────────────────

    @classmethod
    def load_from_config(cls, config: dict):
        """
        Load MCP servers from config.json.
        Expected format:
            "mcp_servers": [
                {"name": "filesystem", "type": "stdio",
                 "command": ["npx", "-y", "@mcp/server-filesystem", "D:\\"]},
                {"name": "git",        "type": "stdio",
                 "command": ["uvx", "mcp-server-git"]},
                {"name": "remote",     "type": "http",
                 "url": "http://localhost:3001"},
            ]
        """
        servers = config.get("mcp_servers", [])
        for s in servers:
            t = s.get("type", "stdio")
            n = s.get("name", "unnamed")
            if t == "stdio":
                cls.add_stdio(n, s.get("command", []), s.get("env"))
            elif t == "http":
                cls.add_http(n, s.get("url", ""))


