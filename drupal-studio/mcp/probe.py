#!/usr/bin/env python3
"""Live MCP server probe: performs JSON-RPC initialize, notifications/initialized,

and tools/list against all declared servers with strict timeouts.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional, Tuple


def probe_server(
    name: str,
    command: str,
    args: List[str],
    env: Dict[str, str],
    cwd: str,
    timeout: float = 20.0
) -> Tuple[bool, int, List[Dict[str, Any]], str]:
    full_env = os.environ.copy()
    full_env.update(env)

    try:
        proc = subprocess.Popen(
            [command] + args,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=cwd,
            env=full_env,
            text=True,
            bufsize=1
        )
    except Exception as exc:
        return False, 0, [], f"Failed to spawn process: {exc}"

    start_time = time.time()

    def _read_json_response(target_id: Optional[int]) -> Optional[Dict[str, Any]]:
        while time.time() - start_time < timeout:
            if proc.poll() is not None:
                return None
            line = proc.stdout.readline()
            if not line:
                time.sleep(0.05)
                continue
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
                if target_id is None:
                    return msg
                if msg.get("id") == target_id:
                    return msg
            except Exception:
                continue
        return None

    try:
        # Step 1: initialize
        init_req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "probe", "version": "1.0"}
            }
        }
        proc.stdin.write(json.dumps(init_req) + "\n")
        proc.stdin.flush()

        init_resp = _read_json_response(1)
        if not init_resp or "result" not in init_resp:
            err = init_resp.get("error", {}).get("message", "No response to initialize") if init_resp else "Initialize timed out"
            return False, 0, [], f"Initialize failed: {err}"

        # Step 2: notifications/initialized
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        proc.stdin.flush()

        # Step 3: tools/list
        tools_req = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
        proc.stdin.write(json.dumps(tools_req) + "\n")
        proc.stdin.flush()

        tools_resp = _read_json_response(2)
        if not tools_resp or "result" not in tools_resp:
            err = tools_resp.get("error", {}).get("message", "No response to tools/list") if tools_resp else "tools/list timed out"
            return False, 0, [], f"tools/list failed: {err}"

        tools = tools_resp.get("result", {}).get("tools", [])
        return True, len(tools), tools, "OK"

    except Exception as exc:
        return False, 0, [], f"Probe exception: {exc}"
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=1.5)
        except Exception:
            try:
                proc.kill()
                proc.wait(timeout=1.0)
            except Exception:
                pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Live probe MCP servers from config file.")
    parser.add_argument("--config", default=None, help="Path to mcp-servers.json or .mcp.json")
    parser.add_argument("--target-dir", default=None, help="Mock or target project root directory")
    parser.add_argument("--timeout", type=float, default=20.0, help="Per-server probe timeout in seconds")
    parser.add_argument("--output-json", default=None, help="Save tool definitions to output JSON file")
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = args.config or os.path.join(script_dir, "mcp-servers.json")

    if not os.path.exists(config_path):
        print(f"Error: Config not found: {config_path}", file=sys.stderr)
        return 1

    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    servers_dict = cfg.get("mcpServers", cfg)

    # Prepare target directory
    temp_dir_obj = None
    target_dir = args.target_dir
    if not target_dir:
        temp_dir_obj = tempfile.TemporaryDirectory(prefix="mcp-probe-target-")
        target_dir = temp_dir_obj.name
        # Create minimal Drupal skeleton
        os.makedirs(os.path.join(target_dir, "web", "modules", "custom"), exist_ok=True)
        os.makedirs(os.path.join(target_dir, ".agents", "data"), exist_ok=True)
        os.makedirs(os.path.join(target_dir, "config", "sync"), exist_ok=True)
        # Create a dummy composer.json
        with open(os.path.join(target_dir, "composer.json"), "w", encoding="utf-8") as f:
            json.dump({"name": "probe/target", "require": {"drupal/core-recommended": "^11.0"}}, f)

    # Ensure drush-runner exists in target
    drush_target = os.path.join(target_dir, ".agents", "mcp", "drush-runner", "server.py")
    if not os.path.exists(drush_target):
        import shutil
        os.makedirs(os.path.dirname(drush_target), exist_ok=True)
        shutil.copy2(os.path.join(script_dir, "drush-runner", "server.py"), drush_target)

    agent_forge_dir = os.path.join(script_dir, "bundle", "agent-forge")
    mcp_forge_dir = os.path.join(script_dir, "bundle", "mcp-forge")

    all_tools: Dict[str, List[Dict[str, Any]]] = {}
    failures = 0

    print(f"=== Probing {len(servers_dict)} MCP servers from {os.path.basename(config_path)} ===")
    print(f"{'Server':<25} | {'Status':<6} | {'Tools':<5} | {'Details'}")
    print("-" * 75)

    for name, spec in servers_dict.items():
        command = spec.get("command", "")
        raw_args = spec.get("args", [])
        raw_env = spec.get("env", {})

        docroot = "web"
        # Variable substitutions
        resolved_args = []
        for a in raw_args:
            resolved_a = a.replace("${TARGET_DIR}", target_dir)
            resolved_a = resolved_a.replace("${AGENT_FORGE_DIR}", agent_forge_dir)
            resolved_a = resolved_a.replace("${MCP_FORGE_DIR}", mcp_forge_dir)
            resolved_a = resolved_a.replace("${DOCROOT}", docroot)
            resolved_args.append(resolved_a)

        resolved_env = {}
        for k, v in raw_env.items():
            if isinstance(v, str):
                v_res = v.replace("${TARGET_DIR}", target_dir)
                v_res = v_res.replace("${AGENT_FORGE_DIR}", agent_forge_dir)
                v_res = v_res.replace("${MCP_FORGE_DIR}", mcp_forge_dir)
                v_res = v_res.replace("${DOCROOT}", docroot)
                resolved_env[k] = v_res
            else:
                resolved_env[k] = str(v)

        ok, tool_count, tools, details = probe_server(
            name=name,
            command=command,
            args=resolved_args,
            env=resolved_env,
            cwd=target_dir,
            timeout=args.timeout
        )

        status_str = "OK" if ok else "FAIL"
        if not ok:
            failures += 1
            print(f"{name:<25} | {status_str:<6} | {tool_count:<5} | {details}")
        else:
            all_tools[name] = tools
            print(f"{name:<25} | {status_str:<6} | {tool_count:<5} | {details}")

    print("-" * 75)
    print(f"Result: {len(servers_dict) - failures}/{len(servers_dict)} passed.")

    if args.output_json:
        with open(args.output_json, "w", encoding="utf-8") as f:
            json.dump(all_tools, f, indent=2)
        print(f"Tool registry written to {args.output_json}")

    if temp_dir_obj:
        temp_dir_obj.cleanup()

    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
