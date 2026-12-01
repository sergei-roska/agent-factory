#!/usr/bin/env python3
"""JSON-RPC 2.0 MCP server for Drush CLI execution in Drupal workspaces."""

import datetime
import json
import os
import re
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

STUDIO_DIR = os.path.dirname(os.path.abspath(__file__))
MAX_OUTPUT_BYTES = 65536
_CACHED_RUNTIME: Optional[List[str]] = None

DENYLIST = [
    "sql:drop", "sql:cli", "sql:sync", "sql:create", "user:password",
    "site:install", "archive:restore", "php:eval", "php:script"
]

# S-2: sql:query removed entirely. Read-only DB access belongs in drupal-db-ops.
READONLY_ALLOWLIST = [
    "status", "core:status", "pm:list", "config:status", "config:get", "field:info",
    "watchdog:show", "core:requirements", "updatedb:status", "theme:list", "role:list"
]

# S-5: user:role:add, generate, state:set removed from mutating allowlist.
MUTATING_ALLOWLIST = [
    "cache:rebuild", "config:import", "config:export", "updatedb", "recipe"
]

DISALLOWED_OPTION_PREFIXES = (
    "--root", "--uri", "--config", "--include", "--source", "--destination",
    "--file", "--extra", "--file-delete"
)


def _probe(cmd: List[str]) -> bool:
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return result.returncode == 0
    except Exception:
        return False


def resolve_project_root() -> Optional[str]:
    candidate = os.environ.get("PROJECT_ROOT") or os.environ.get("DRUPAL_ROOT") or os.getcwd()
    if candidate and os.path.isdir(candidate):
        return os.path.abspath(candidate)
    return None


def resolve_drush_command(project_root: str) -> Optional[List[str]]:
    global _CACHED_RUNTIME
    if _CACHED_RUNTIME is not None:
        return _CACHED_RUNTIME

    if os.path.exists(os.path.join(project_root, ".lando.yml")):
        if _probe(["lando", "version"]):
            _CACHED_RUNTIME = ["lando", "drush"]
            return _CACHED_RUNTIME
    if os.path.isdir(os.path.join(project_root, ".ddev")):
        if _probe(["ddev", "--version"]):
            _CACHED_RUNTIME = ["ddev", "drush"]
            return _CACHED_RUNTIME
    native = os.path.join(project_root, "vendor/bin/drush")
    if os.path.exists(native) and os.access(native, os.X_OK):
        _CACHED_RUNTIME = [native]
        return _CACHED_RUNTIME

    # D-5: Never fall back to bare drush on PATH
    return None


def _log_audit(root: str, argv: List[str], reason: str, exit_code: int) -> None:
    try:
        audit_dir = os.path.join(root, ".agents", "data")
        os.makedirs(audit_dir, exist_ok=True)
        record = {
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "argv": argv,
            "reason": reason,
            "exit_code": exit_code
        }
        with open(os.path.join(audit_dir, "drush-audit.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=True) + "\n")
    except Exception:
        pass


def _truncate_output(root: str, text: str, prefix: str) -> str:
    if len(text.encode("utf-8")) <= MAX_OUTPUT_BYTES:
        return text
    try:
        log_dir = os.path.join(root, ".agents", "data", "drush")
        os.makedirs(log_dir, exist_ok=True)
        ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S")
        log_path = os.path.join(log_dir, f"{prefix}_{ts}.log")
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(text)
        return text[:MAX_OUTPUT_BYTES] + f"\n... [Truncated: full output saved to {log_path}]"
    except Exception:
        return text[:MAX_OUTPUT_BYTES] + "\n... [Truncated]"


class DrushLock:
    def __init__(self, root: str):
        self.lock_dir = os.path.join(root, ".agents", "data")
        self.lock_path = os.path.join(self.lock_dir, "drush.lock")
        self.fd: Optional[int] = None

    def acquire(self) -> bool:
        try:
            os.makedirs(self.lock_dir, exist_ok=True)
            self.fd = os.open(self.lock_path, os.O_CREAT | os.O_RDWR, 0o644)
            import fcntl
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except Exception:
            return False

    def release(self) -> None:
        if self.fd is not None:
            try:
                import fcntl
                fcntl.flock(self.fd, fcntl.LOCK_UN)
                os.close(self.fd)
            except Exception:
                pass
            self.fd = None


def _is_config_sync_dirty(root: str) -> bool:
    try:
        res = subprocess.run(
            ["git", "status", "--porcelain", "--", "config/sync"],
            cwd=root, capture_output=True, text=True, timeout=10
        )
        return bool(res.stdout.strip())
    except Exception:
        return False


def _typed_error(code: str, message: str, exit_code: int) -> Tuple[List[Dict[str, str]], bool]:
    payload = {"success": False, "error": code, "message": message, "exit_code": exit_code}
    return ([{"type": "text", "text": json.dumps(payload, indent=2, ensure_ascii=True)}], True)


def _env_not_ready_response() -> Tuple[List[Dict[str, str]], bool]:
    payload = {
        "success": False,
        "error": "ENV_NOT_READY",
        "message": "Drush runtime not ready. Ensure Lando, DDEV, or vendor/bin/drush is configured."
    }
    return ([{"type": "text", "text": json.dumps(payload, indent=2, ensure_ascii=True)}], True)


def _validate_arguments(arguments: List[str]) -> Optional[Tuple[List[Dict[str, str]], bool]]:
    if not arguments:
        return _typed_error("INVALID_ARGUMENTS", "Empty argument list provided.", -1)
    for arg in arguments:
        if arg.startswith("@"):
            return _typed_error("DRUSH_COMMAND_NOT_ALLOWED", "Drush aliases (@alias) are forbidden.", -1)
        for dis in DISALLOWED_OPTION_PREFIXES:
            if arg == dis or arg.startswith(dis + "="):
                return _typed_error("DRUSH_COMMAND_NOT_ALLOWED", f"Option '{dis}' is forbidden.", -1)
    return None


def run_drush(subcommand: List[str], cwd: Optional[str] = None) -> Dict[str, Any]:
    root = cwd or resolve_project_root()
    if not root:
        return {"success": False, "exit_code": -1, "stdout": "", "stderr": "No project root found."}

    cmd_prefix = resolve_drush_command(root)
    if not cmd_prefix:
        return {"success": False, "exit_code": -1, "stdout": "", "stderr": "Drush runtime not found."}

    cmd = cmd_prefix + subcommand
    try:
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=180)
        stdout = _truncate_output(root, proc.stdout.strip(), "drush_stdout")
        stderr = _truncate_output(root, proc.stderr.strip(), "drush_stderr")
        return {
            "success": proc.returncode == 0,
            "exit_code": proc.returncode,
            "stdout": stdout,
            "stderr": stderr
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "exit_code": -1, "stdout": "", "stderr": "Drush command timed out."}
    except Exception as exc:
        return {"success": False, "exit_code": -1, "stdout": "", "stderr": str(exc)}


def drush_exec_readonly(arguments: List[str]) -> Tuple[List[Dict[str, str]], bool]:
    val_err = _validate_arguments(arguments)
    if val_err:
        return val_err

    token = arguments[0]
    if token in DENYLIST:
        return _typed_error("DRUSH_COMMAND_DENIED", f"Command '{token}' is on the hard denylist.", -2)
    if token not in READONLY_ALLOWLIST:
        return _typed_error("DRUSH_COMMAND_NOT_ALLOWED", f"Command '{token}' is not on the read-only allowlist.", -1)

    root = resolve_project_root()
    if root is None or resolve_drush_command(root) is None:
        return _env_not_ready_response()

    res = run_drush(arguments, cwd=root)
    is_error = not res["success"]
    return ([{"type": "text", "text": json.dumps(res, indent=2, ensure_ascii=True)}], is_error)


def drush_exec_mutating(arguments: List[str], confirm: bool, reason: str) -> Tuple[List[Dict[str, str]], bool]:
    val_err = _validate_arguments(arguments)
    if val_err:
        return val_err

    token = arguments[0]
    if token in DENYLIST:
        return _typed_error("DRUSH_COMMAND_DENIED", f"Command '{token}' is on the hard denylist.", -2)
    if not confirm:
        return _typed_error("DRUSH_CONFIRMATION_REQUIRED", "Mutating drush commands require confirm=true.", -3)
    if not reason or not reason.strip():
        return _typed_error("DRUSH_CONFIRMATION_REQUIRED", "Mutating drush commands require a non-empty reason.", -3)
    if token not in MUTATING_ALLOWLIST:
        return _typed_error("DRUSH_COMMAND_NOT_ALLOWED", f"Command '{token}' is not on the mutating allowlist.", -1)

    root = resolve_project_root()
    if root is None or resolve_drush_command(root) is None:
        return _env_not_ready_response()

    # S-4: Guard config:export against clobbering uncommitted YAML
    if token == "config:export" and _is_config_sync_dirty(root):
        return _typed_error("CONFIG_SYNC_DIRTY", "config/sync has uncommitted changes. Commit or revert before exporting.", -1)

    # D-3: Concurrency lock
    lock = DrushLock(root)
    if not lock.acquire():
        return _typed_error("LOCK_ACQUISITION_FAILED", "Another drush operation is in progress.", -1)

    try:
        res = run_drush(arguments, cwd=root)
        _log_audit(root, arguments, reason, res["exit_code"])
        is_error = not res["success"]
        return ([{"type": "text", "text": json.dumps(res, indent=2, ensure_ascii=True)}], is_error)
    finally:
        lock.release()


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
        "description": "Export active site configuration to sync directory (drush cex -y). Requires confirm=true and reason.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "confirm": {"type": "boolean", "default": False},
                "reason": {"type": "string", "description": "Why active config is being exported."}
            },
            "required": ["confirm", "reason"],
            "additionalProperties": False
        }
    },
    {
        "name": "drush_config_import",
        "description": "Import configuration from sync directory into active database (drush cim -y). Requires confirm=true and reason.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "confirm": {"type": "boolean", "default": False},
                "reason": {"type": "string", "description": "Why configuration is being imported."}
            },
            "required": ["confirm", "reason"],
            "additionalProperties": False
        }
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
                    "description": "Drush arguments e.g. [\"pm:list\"]"
                }
            },
            "required": ["arguments"],
            "additionalProperties": False
        }
    },
    {
        "name": "drush_exec_mutating",
        "description": "Execute a drush command from a fixed mutating allowlist. Requires explicit confirmation and reason.",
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
            "required": ["arguments", "reason", "confirm"],
            "additionalProperties": False
        }
    }
]


def handle_tool_call(name: str, arguments: Dict[str, Any]) -> Tuple[List[Dict[str, str]], bool]:
    if name == "drush_exec_readonly":
        return drush_exec_readonly(arguments.get("arguments", []))

    if name == "drush_exec_mutating":
        return drush_exec_mutating(
            arguments.get("arguments", []),
            arguments.get("confirm", False),
            arguments.get("reason", "")
        )

    root = resolve_project_root()
    if root is None or resolve_drush_command(root) is None:
        return _env_not_ready_response()

    if name == "drush_status":
        fmt = arguments.get("format", "json")
        res = run_drush(["status", f"--format={fmt}"], cwd=root)
        return ([{"type": "text", "text": res["stdout"] or res["stderr"]}], not res["success"])

    if name == "drush_cache_rebuild":
        res = run_drush(["cr"], cwd=root)
        _log_audit(root, ["cr"], "cache_rebuild", res["exit_code"])
        return ([{"type": "text", "text": res["stdout"] or res["stderr"]}], not res["success"])

    if name == "drush_config_export":
        confirm = arguments.get("confirm", False)
        reason = arguments.get("reason", "")
        return drush_exec_mutating(["config:export", "-y"], confirm, reason)

    if name == "drush_config_import":
        confirm = arguments.get("confirm", False)
        reason = arguments.get("reason", "")
        return drush_exec_mutating(["config:import", "-y"], confirm, reason)

    if name == "drush_exec_readonly":
        return drush_exec_readonly(arguments.get("arguments", []))

    if name == "drush_exec_mutating":
        return drush_exec_mutating(
            arguments.get("arguments", []),
            arguments.get("confirm", False),
            arguments.get("reason", "")
        )

    return _typed_error("UNKNOWN_TOOL", f"Unknown tool: {name}", -1)


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            err_res = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"}
            }
            sys.stdout.write(json.dumps(err_res) + "\n")
            sys.stdout.flush()
            continue

        req_id = req.get("id")
        method = req.get("method")

        # D-1: Never respond to notifications (no id)
        if req_id is None:
            continue

        if method == "initialize":
            client_proto = req.get("params", {}).get("protocolVersion", "2024-11-05")
            res = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": client_proto,
                    "serverInfo": {"name": "drush-runner", "version": "1.0.0"},
                    "capabilities": {"tools": {}}
                }
            }
        elif method == "tools/list":
            res = {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
        elif method == "tools/call":
            params = req.get("params", {})
            try:
                content, is_error = handle_tool_call(params.get("name", ""), params.get("arguments", {}))
                res = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": content,
                        "isError": is_error
                    }
                }
            except Exception as err:
                res = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": str(err)}}
        else:
            res = {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"}
            }

        sys.stdout.write(json.dumps(res) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()