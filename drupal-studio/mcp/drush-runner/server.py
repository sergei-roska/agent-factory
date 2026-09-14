#!/usr/bin/env python3
"""Minimal JSON-RPC 2.0 MCP server for Drush CLI execution in Drupal workspaces."""

import json
import os
import re
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple


# --- Runtime detection (T1-F4-C1, MD-02'), ALIGNED to mcp-forge DrushAdapter order --------
# Order is LANDO -> DDEV -> NATIVE. Each container branch is gated on a liveness probe, not
# on file existence alone, mirroring mcp-forge/*/src/Adapter/DrushAdapter.php lines 29, 39,
# 76-81 exactly. Divergence here would make one project resolve to two runtimes depending on
# which MCP server was asked. Tie-break: if BOTH .lando.yml and .ddev/ exist, LANDO wins iff
# `lando version` exits 0; otherwise DDEV is tried. A probe that times out counts as a
# non-zero exit (branch not taken).

def _probe(cmd: List[str]) -> bool:
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return result.returncode == 0
    except Exception:
        return False


def resolve_drush_command(project_root: str) -> List[str]:
    if os.path.exists(os.path.join(project_root, ".lando.yml")):
        if _probe(['lando','version']):
            return ["lando", "drush"]
    if os.path.isdir(os.path.join(project_root, ".ddev")):
        if _probe(['ddev','--version']):
            return ["ddev", "drush"]
    native = os.path.join(project_root, "vendor/bin/drush")
    if os.path.exists(native):
        return [native]
    return ["drush"]


# --- Project root resolution (T1-F4-C2, D-44) ----------------------------------------------
# Honors the injected PROJECT_ROOT / DRUPAL_ROOT env vars set by mcp-servers.json before
# falling back to the process cwd. The server does not die at startup if unresolvable
# (matching the mcp-forge drupal-static lazy-resolution convention at bin/server.php:25-29);
# instead every tool call returns the typed ENV_NOT_READY error.

def resolve_project_root() -> Optional[str]:
    candidate = os.environ.get("PROJECT_ROOT") or os.environ.get("DRUPAL_ROOT") or os.getcwd()
    if candidate and os.path.isdir(candidate):
        return candidate
    return None


def _env_not_ready_response() -> List[Dict[str, str]]:
    probed = {
        "PROJECT_ROOT": os.environ.get("PROJECT_ROOT"),
        "DRUPAL_ROOT": os.environ.get("DRUPAL_ROOT"),
        "cwd": os.getcwd()
    }
    payload = {
        "success": False,
        "error": "ENV_NOT_READY",
        "message": "No existing project root could be resolved from PROJECT_ROOT, "
                    "DRUPAL_ROOT, or the current working directory.",
        "probed": probed
    }
    return [{"type": "text", "text": json.dumps(payload, indent=2, ensure_ascii=True)}]


def run_drush(subcommand: List[str], cwd: Optional[str] = None) -> Dict[str, Any]:
    work_dir = cwd or resolve_project_root() or os.getcwd()
    cmd = resolve_drush_command(work_dir) + subcommand
    try:
        proc = subprocess.run(cmd, cwd=work_dir, capture_output=True, text=True, timeout=120)
        return {
            "success": proc.returncode == 0,
            "exit_code": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip()
        }
    except Exception as exc:
        return {"success": False, "exit_code": -1, "stdout": "", "stderr": str(exc)}


# --- drush_exec split (T1-F4-C3, MD-04' / D-15) ---------------------------------------------
# drush_exec is replaced by drush_exec_readonly and drush_exec_mutating. The hard denylist
# applies to both tools, checked first, with no override.

DENYLIST = [
    "sql:drop", "sql:cli", "sql:sync", "sql:create", "user:password",
    "site:install", "archive:restore", "php:eval", "php:script"
]

READONLY_ALLOWLIST = [
    "status", "core:status", "pm:list", "config:status", "config:get", "field:info",
    "watchdog:show", "core:requirements", "updatedb:status", "theme:list", "role:list",
    "sql:query"
]

MUTATING_ALLOWLIST = [
    "cache:rebuild", "config:import", "config:export", "updatedb", "generate", "recipe",
    "state:set", "user:role:add"
]

SQL_QUERY_PATTERN = re.compile(r"^\s*(SELECT|EXPLAIN)\b", re.IGNORECASE)


def _typed_error(code: str, message: str, exit_code: int) -> List[Dict[str, str]]:
    payload = {"success": False, "error": code, "message": message, "exit_code": exit_code}
    return [{"type": "text", "text": json.dumps(payload, indent=2, ensure_ascii=True)}]


def _first_token(arguments: List[str]) -> Optional[str]:
    return arguments[0] if arguments else None


def drush_exec_readonly(arguments: List[str]) -> List[Dict[str, str]]:
    token = _first_token(arguments)

    # G1: denylist, checked first, no override.
    if token in DENYLIST:
        return _typed_error("DRUSH_COMMAND_DENIED",
                             f"Command '{token}' is on the hard denylist.", -2)

    # G2: literal first-token allowlist, no prefixes, no wildcards.
    if token not in READONLY_ALLOWLIST:
        return _typed_error("DRUSH_COMMAND_NOT_ALLOWED",
                             f"Command '{token}' is not on the read-only allowlist.", -1)

    # G3: special validation for sql:query only (SELECT/EXPLAIN only).
    if token == "sql:query":
        query_arg = arguments[1] if len(arguments) > 1 else ""
        if not SQL_QUERY_PATTERN.match(query_arg):
            return _typed_error("DRUSH_COMMAND_NOT_ALLOWED",
                                 "sql:query is restricted to SELECT or EXPLAIN statements.", -1)

    root = resolve_project_root()
    if root is None:
        return _env_not_ready_response()
    res = run_drush(arguments)
    return [{"type": "text", "text": json.dumps(res, indent=2, ensure_ascii=True)}]


def drush_exec_mutating(arguments: List[str], confirm: bool, reason: str) -> List[Dict[str, str]]:
    token = _first_token(arguments)

    # G1: the same denylist, first.
    if token in DENYLIST:
        return _typed_error("DRUSH_COMMAND_DENIED",
                             f"Command '{token}' is on the hard denylist.", -2)

    # G2/G3: explicit confirmation and a stated reason are required.
    if confirm is not True:
        return _typed_error("DRUSH_CONFIRMATION_REQUIRED",
                             "Mutating drush commands require confirm=true.", -3)
    if not reason or not reason.strip():
        return _typed_error("DRUSH_CONFIRMATION_REQUIRED",
                             "Mutating drush commands require a non-empty reason.", -3)

    # G4: literal first-token allowlist.
    if token not in MUTATING_ALLOWLIST:
        return _typed_error("DRUSH_COMMAND_NOT_ALLOWED",
                             f"Command '{token}' is not on the mutating allowlist.", -1)

    root = resolve_project_root()
    if root is None:
        return _env_not_ready_response()
    res = run_drush(arguments)
    return [{"type": "text", "text": json.dumps(res, indent=2, ensure_ascii=True)}]


TOOLS = [
    {
        "name": "drush_status",
        "description": "Run drush status to check Drupal installation, database connection, and versions.",
        "inputSchema": {
            "type": "object",
            "properties": {"format": {"type": "string", "enum": ["json", "list"], "default": "json"}},
            "additionalProperties": False
        }
    },
    {
        "name": "drush_cache_rebuild",
        "description": "Rebuild Drupal caches using drush cache:rebuild (drush cr).",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}
    },
    {
        "name": "drush_config_export",
        "description": "Export active site configuration to sync directory (drush cex -y).",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}
    },
    {
        "name": "drush_config_import",
        "description": "Import configuration from sync directory into active database (drush cim -y).",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}
    },
    {
        "name": "drush_exec_readonly",
        "description": "Execute a drush command from a fixed read-only allowlist. Non-mutating.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "arguments": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Drush arguments e.g. [\"pm:list\"] or [\"sql:query\", \"SELECT 1\"]"
                }
            },
            "required": ["arguments"],
            "additionalProperties": False
        }
    },
    {
        "name": "drush_exec_mutating",
        "description": "Execute a drush command from a fixed mutating allowlist. Requires explicit "
                        "confirmation and a stated reason.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "arguments": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Drush arguments e.g. [\"cache:rebuild\"]"
                },
                "confirm": {"type": "boolean", "default": False},
                "reason": {"type": "string", "description": "Why this mutating command is being run."}
            },
            "required": ["arguments", "reason"],
            "additionalProperties": False
        }
    }
]


def handle_tool_call(name: str, arguments: Dict[str, Any]) -> Any:
    if name == "drush_status":
        root = resolve_project_root()
        if root is None:
            return _env_not_ready_response()
        fmt = arguments.get("format", "json")
        res = run_drush(["status", f"--format={fmt}"])
        return [{"type": "text", "text": res["stdout"] or res["stderr"]}]
    if name == "drush_cache_rebuild":
        root = resolve_project_root()
        if root is None:
            return _env_not_ready_response()
        res = run_drush(["cr"])
        return [{"type": "text", "text": res["stdout"] or res["stderr"]}]
    if name == "drush_config_export":
        root = resolve_project_root()
        if root is None:
            return _env_not_ready_response()
        res = run_drush(["cex", "-y"])
        return [{"type": "text", "text": res["stdout"] or res["stderr"]}]
    if name == "drush_config_import":
        root = resolve_project_root()
        if root is None:
            return _env_not_ready_response()
        res = run_drush(["cim", "-y"])
        return [{"type": "text", "text": res["stdout"] or res["stderr"]}]
    if name == "drush_exec_readonly":
        args_list = arguments.get("arguments", [])
        return drush_exec_readonly(args_list)
    if name == "drush_exec_mutating":
        args_list = arguments.get("arguments", [])
        confirm = arguments.get("confirm", False)
        reason = arguments.get("reason", "")
        return drush_exec_mutating(args_list, confirm, reason)
    raise ValueError(f"Unknown tool: {name}")


def main() -> None:
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        req_id = req.get("id")
        method = req.get("method")
        if method == "initialize":
            res = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {"name": "drush-runner", "version": "1.0.0"},
                    "capabilities": {"tools": {}}
                }
            }
        elif method == "tools/list":
            res = {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
        elif method == "tools/call":
            params = req.get("params", {})
            try:
                content = handle_tool_call(params.get("name", ""), params.get("arguments", {}))
                res = {"jsonrpc": "2.0", "id": req_id, "result": {"content": content}}
            except Exception as err:
                res = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": str(err)}}
        else:
            res = {"jsonrpc": "2.0", "id": req_id, "result": {}}
        sys.stdout.write(json.dumps(res) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()