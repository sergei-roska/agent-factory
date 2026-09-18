#!/usr/bin/env python3
"""Port Drupal Studio subagents, skills, rules, and MCP servers to a target Drupal project.

Supports two primary deployment targets:
  1. Cursor IDE (.cursor/rules/*.mdc and .cursor/subagents/*.json)
  2. Antigravity / Generic (.agents/agents, .agents/skills, .agents/rules, .mcp.json)
"""

import argparse
import json
import os
import re
import shutil
import sys
from typing import Any, Dict, List, Tuple, Union


STUDIO_DIR = os.path.dirname(os.path.abspath(__file__))


CURSOR_RULE_MAPPINGS = [
    {
        "agent": "lead.md",
        "rule_file": "00-lead-conductor.mdc",
        "description": "Drupal Delivery Conductor orchestrating tasks across Configuration, Backend, and Frontend planes.",
        "globs": "",
        "always_apply": True
    },
    {
        "agent": "site-builder.md",
        "rule_file": "01-site-builder.mdc",
        "description": "Site Builder for declarative CMI YAML, Views, and Drupal Recipes.",
        "globs": "config/sync/**/*.yml,recipes/**/*.yml",
        "always_apply": False
    },
    {
        "agent": "backend-dev.md",
        "rule_file": "02-backend-dev.mdc",
        "description": "Backend PHP 8.3-8.4 developer for OOP plugins, event subscribers, entity queries, and services.",
        "globs": "web/modules/custom/**/*.php,modules/custom/**/*.php",
        "always_apply": False
    },
    {
        "agent": "themer.md",
        "rule_file": "03-themer-sdc.mdc",
        "description": "Frontend specialist for Single Directory Components (SDC), Twig templates, and asset libraries.",
        "globs": "web/themes/custom/**/*,themes/custom/**/*,**/*.component.yml,**/*.twig",
        "always_apply": False
    },
    {
        "agent": "qa.md",
        "rule_file": "04-qa-phpunit.mdc",
        "description": "Automated test engineer authoring Unit, Kernel, Functional, and WebDriver PHPUnit tests.",
        "globs": "tests/src/**/*.php,tests/**/*.php",
        "always_apply": False
    },
    {
        "agent": "auditor.md",
        "rule_file": "05-auditor-gate.mdc",
        "description": "Pre-commit quality gate verifying PHPCS Drupal standards, PHPStan level 5, security, and cacheability.",
        "globs": "web/modules/custom/**/*,modules/custom/**/*,web/themes/custom/**/*,themes/custom/**/*,config/sync/**/*.yml",
        "always_apply": True
    },
    {
        "agent": "architect.md",
        "rule_file": "06-architect.mdc",
        "description": "System Architect designing entity models, service container contracts, and module scaffolding.",
        "globs": "web/modules/custom/**/*.info.yml,web/modules/custom/**/*.services.yml,docs/adr/**/*.md",
        "always_apply": False
    },
    {
        "agent": "devops.md",
        "rule_file": "07-devops.mdc",
        "description": "Platform and Runtime Specialist for Drush CLI, Composer updates, and schema migrations.",
        "globs": "composer.json,composer.lock,scripts/**/*.sh",
        "always_apply": False
    },
    {
        "agent": "eval-ops-optimizer.md",
        "rule_file": "08-eval-ops-optimizer.mdc",
        "description": "Operational evaluation, distributed tracing, and prompt optimization specialist running evals, OTel telemetry, and DSPy prompt tuning.",
        "globs": "evals/**/*.json,skills/**/evals.json",
        "always_apply": False
    },
]


def strip_yaml_frontmatter(content: str) -> str:
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            return parts[2].strip()
    return content.strip()


def _strip_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def parse_frontmatter(content: str) -> Dict[str, Union[str, List[str]]]:
    """Parse YAML-ish frontmatter into scalars and block/inline lists.

    Supports:
      key: scalar value
      key:
        - item one
        - item two
      key: [inline, list, items]
    No PyYAML dependency; deterministic line-based parser per CONTRACT-T1 T1-F3-C1.
    """
    meta: Dict[str, Union[str, List[str]]] = {}
    if not content.startswith("---"):
        return meta
    parts = content.split("---", 2)
    if len(parts) < 3:
        return meta

    lines = parts[1].strip("\n").splitlines()
    key_re = re.compile(r"^(?P<k>[A-Za-z_][A-Za-z0-9_]*):\s*$")
    inline_re = re.compile(r"^(?P<k>[A-Za-z_][A-Za-z0-9_]*):\s*\[(?P<inline>.*)\]\s*$")
    item_re = re.compile(r"^\s+-\s+(?P<item>.+?)\s*$")

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if not line.strip() or line.strip().startswith("#"):
            i += 1
            continue

        m_block_key = key_re.match(line)
        m_inline = inline_re.match(line)

        if m_block_key:
            key = m_block_key.group("k")
            items: List[str] = []
            j = i + 1
            while j < n:
                m_item = item_re.match(lines[j])
                if not m_item:
                    break
                items.append(_strip_quotes(m_item.group("item")))
                j += 1
            meta[key] = items
            i = j
            continue

        if m_inline:
            key = m_inline.group("k")
            inline_val = m_inline.group("inline")
            meta[key] = [_strip_quotes(t) for t in inline_val.split(",") if t.strip()]
            i += 1
            continue

        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = _strip_quotes(v)
        i += 1

    return meta


def port_cursor(target_dir: str) -> List[str]:
    cursor_dir = os.path.join(target_dir, ".cursor")
    rules_dir = os.path.join(cursor_dir, "rules")
    subagents_dir = os.path.join(cursor_dir, "subagents")
    os.makedirs(rules_dir, exist_ok=True)
    os.makedirs(subagents_dir, exist_ok=True)

    created_files: List[str] = []

    # 1. Export Cursor Rules (.mdc)
    for mapping in CURSOR_RULE_MAPPINGS:
        agent_path = os.path.join(STUDIO_DIR, "agents", mapping["agent"])
        if not os.path.exists(agent_path):
            continue
        with open(agent_path, "r", encoding="utf-8") as f:
            raw = f.read()

        body = strip_yaml_frontmatter(raw)
        globs_val = mapping["globs"]
        always_val = "true" if mapping["always_apply"] else "false"

        mdc_content = (
            f"---\n"
            f"description: {mapping['description']}\n"
            f"globs: {globs_val}\n"
            f"alwaysApply: {always_val}\n"
            f"---\n\n"
            f"{body}\n"
        )
        out_path = os.path.join(rules_dir, mapping["rule_file"])
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(mdc_content)
        created_files.append(out_path)

    # 2. Export Cursor Subagents (.json)
    agents_dir = os.path.join(STUDIO_DIR, "agents")
    for fname in sorted(os.listdir(agents_dir)):
        if not fname.endswith(".md"):
            continue
        role_name = fname.removesuffix(".md")
        src_path = os.path.join(agents_dir, fname)
        with open(src_path, "r", encoding="utf-8") as f:
            content = f.read()

        meta = parse_frontmatter(content)
        body = strip_yaml_frontmatter(content)
        subagent_obj = {
            "name": role_name,
            "description": meta.get("description", f"Drupal Studio {role_name} subagent"),
            "systemPrompt": body,
            "mcpServers": meta.get("mcp_servers", []),
            "skills": meta.get("authorized_skills", []),
            "hostTools": meta.get("host_tools", []),
            "shellAllowlist": meta.get("shell_allowlist", []),
            "model": meta.get("model", "")
        }
        out_path = os.path.join(subagents_dir, f"{role_name}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(subagent_obj, f, indent=2, ensure_ascii=True)
            f.write("\n")
        created_files.append(out_path)

    return created_files


def copy_drush_runner(target_dir: str) -> List[str]:
    """Copy the drush-runner MCP payload into <target_dir>/.agents/mcp/drush-runner.

    Extracted so it can be invoked unconditionally regardless of --format (D-31 fix):
    the mcp-servers.json drush-runner stanza is emitted for every format, so the payload
    it points at must be materialized for every format too.
    """
    agents_root = os.path.join(target_dir, ".agents")
    dst_mcp = os.path.join(agents_root, "mcp")
    os.makedirs(dst_mcp, exist_ok=True)

    created_files: List[str] = []
    src_drush = os.path.join(STUDIO_DIR, "mcp", "drush-runner")
    dst_drush = os.path.join(dst_mcp, "drush-runner")
    if os.path.exists(src_drush):
        if os.path.exists(dst_drush):
            shutil.rmtree(dst_drush)
        shutil.copytree(src_drush, dst_drush)
        srv_script = os.path.join(dst_drush, "server.py")
        if os.path.exists(srv_script):
            os.chmod(srv_script, 0o755)
            created_files.append(srv_script)
    return created_files


def copy_mcp_bundle(target_dir: str) -> List[str]:
    """Copy the autonomous MCP bundle into <target_dir>/.agents/mcp/bundle."""
    agents_root = os.path.join(target_dir, ".agents")
    dst_bundle = os.path.join(agents_root, "mcp", "bundle")
    src_bundle = os.path.join(STUDIO_DIR, "mcp", "bundle")
    created_files: List[str] = []
    if os.path.exists(src_bundle):
        if os.path.exists(dst_bundle):
            shutil.rmtree(dst_bundle)
        shutil.copytree(src_bundle, dst_bundle, ignore_dangling_symlinks=True,
                        ignore=shutil.ignore_patterns("*.git*", ".git", "node_modules", "cache"))
        for root, _, files in os.walk(dst_bundle):
            for f in files:
                created_files.append(os.path.join(root, f))
    return created_files




def port_antigravity(target_dir: str) -> List[str]:
    agents_root = os.path.join(target_dir, ".agents")
    dst_agents = os.path.join(agents_root, "agents")
    dst_skills = os.path.join(agents_root, "skills")
    dst_rules = os.path.join(agents_root, "rules")
    dst_mcp = os.path.join(agents_root, "mcp")
    dst_data = os.path.join(agents_root, "data")

    for d in [dst_agents, dst_skills, dst_rules, dst_mcp, dst_data]:
        os.makedirs(d, exist_ok=True)

    created_files: List[str] = []

    # 1. Copy AGENTS.md
    src_agents_md = os.path.join(STUDIO_DIR, "AGENTS.md")
    dst_agents_md = os.path.join(agents_root, "AGENTS.md")
    shutil.copy2(src_agents_md, dst_agents_md)
    created_files.append(dst_agents_md)

    # 2. Copy agents
    src_agents = os.path.join(STUDIO_DIR, "agents")
    for fname in sorted(os.listdir(src_agents)):
        if fname.endswith(".md"):
            src_f = os.path.join(src_agents, fname)
            dst_f = os.path.join(dst_agents, fname)
            shutil.copy2(src_f, dst_f)
            created_files.append(dst_f)

    # 3. Copy skills
    src_skills = os.path.join(STUDIO_DIR, "skills")
    for sname in sorted(os.listdir(src_skills)):
        s_src = os.path.join(src_skills, sname)
        s_dst = os.path.join(dst_skills, sname)
        if os.path.isdir(s_src):
            if os.path.exists(s_dst):
                shutil.rmtree(s_dst)
            shutil.copytree(s_src, s_dst)
            for root, _, files in os.walk(s_dst):
                for f in files:
                    created_files.append(os.path.join(root, f))

    # 4. Copy rules
    src_rules = os.path.join(STUDIO_DIR, "rules")
    for rname in sorted(os.listdir(src_rules)):
        if rname.endswith(".md"):
            src_f = os.path.join(src_rules, rname)
            dst_f = os.path.join(dst_rules, rname)
            shutil.copy2(src_f, dst_f)
            created_files.append(dst_f)

    # 5. Copy MCP drush runner (delegates to copy_drush_runner; called again in main()
    #    unconditionally so --format cursor also receives the payload, see D-31).
    created_files.extend(copy_drush_runner(target_dir))

    return created_files


def resolve_forge_dirs(args: argparse.Namespace) -> Tuple[str, str]:
    """Resolve AGENT_FORGE_DIR and MCP_FORGE_DIR using the 4-level precedence:
    1. CLI flags --agent-forge-dir / --mcp-forge-dir
    2. Process environment variables AGENT_FORGE_DIR / MCP_FORGE_DIR
    3. mcp/.env (flat KEY=VALUE, '#' comments skipped, values unquoted)
    4. Hardcoded literals (retained, correct for this machine)
    """
    bundle_agent_forge = os.path.join(STUDIO_DIR, "mcp", "bundle", "agent-forge")
    bundle_mcp_forge = os.path.join(STUDIO_DIR, "mcp", "bundle", "mcp-forge")

    default_agent_forge_dir = bundle_agent_forge if os.path.exists(bundle_agent_forge) else "/home/sr/Projects/Workspace/agent-forge"
    default_mcp_forge_dir = bundle_mcp_forge if os.path.exists(bundle_mcp_forge) else "/home/sr/Projects/Workspace/mcp-forge"


    dotenv_values: Dict[str, str] = {}
    dotenv_path = os.path.join(STUDIO_DIR, "mcp", ".env")
    if os.path.exists(dotenv_path):
        with open(dotenv_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                dotenv_values[k.strip()] = v.strip().strip("'\"")

    def resolve(cli_value: Any, env_key: str, default_value: str) -> Tuple[str, str]:
        if cli_value:
            return cli_value, "cli"
        if os.environ.get(env_key):
            return os.environ[env_key], "env"
        if dotenv_values.get(env_key):
            return dotenv_values[env_key], "dotenv"
        return default_value, "default"

    agent_forge_dir, agent_forge_source = resolve(
        getattr(args, "agent_forge_dir", None), "AGENT_FORGE_DIR", default_agent_forge_dir
    )
    mcp_forge_dir, mcp_forge_source = resolve(
        getattr(args, "mcp_forge_dir", None), "MCP_FORGE_DIR", default_mcp_forge_dir
    )

    print(f"[MCP] AGENT_FORGE_DIR={agent_forge_dir} (source: {agent_forge_source})")
    print(f"[MCP] MCP_FORGE_DIR={mcp_forge_dir} (source: {mcp_forge_source})")

    return agent_forge_dir, mcp_forge_dir


def port_mcp_config(target_dir: str, agent_forge_dir: str, mcp_forge_dir: str) -> str:
    template_path = os.path.join(STUDIO_DIR, "mcp", "mcp-servers.json")
    with open(template_path, "r", encoding="utf-8") as f:
        content = f.read()

    target_abs = os.path.abspath(target_dir)

    resolved_content = (
        content
        .replace("${TARGET_DIR}", target_abs)
        .replace("${AGENT_FORGE_DIR}", agent_forge_dir)
        .replace("${MCP_FORGE_DIR}", mcp_forge_dir)
    )

    # Residual-placeholder guard (T1-F3-C4, MK-8): a future placeholder added to
    # mcp-servers.json without a matching resolver must not ship unresolved.
    residual = sorted(set(re.findall(r"\$\{[A-Z_]+\}", resolved_content)))
    for tok in residual:
        print(f"[MCP] UNRESOLVED PLACEHOLDER: {tok}")
    if residual:
        sys.exit(1)

    parsed = json.loads(resolved_content)

    # Path-existence validation before write (T1-F3-C3, MK-7).
    missing: List[str] = []
    for name, cfg in parsed.get("mcpServers", {}).items():
        probe = None
        for arg in cfg.get("args", []):
            if isinstance(arg, str) and arg.startswith("/"):
                probe = arg
                break
        if probe is not None and not os.path.exists(probe):
            print(f"[MCP] MISSING SERVER: {name} -> {probe}")
            missing.append(name)
    if missing:
        print(f"[MCP] ABORTED: {len(missing)} server path(s) missing")
        sys.exit(1)

    target_mcp_json = os.path.join(target_dir, ".mcp.json")
    if os.path.exists(target_mcp_json):
        try:
            with open(target_mcp_json, "r", encoding="utf-8") as f:
                existing = json.load(f)
            existing.setdefault("mcpServers", {}).update(parsed.get("mcpServers", {}))
            parsed = existing
        except Exception:
            pass

    with open(target_mcp_json, "w", encoding="utf-8") as f:
        json.dump(parsed, f, indent=2, ensure_ascii=True)
        f.write("\n")

    cursor_dir = os.path.join(target_dir, ".cursor")
    if os.path.exists(cursor_dir):
        cursor_mcp = os.path.join(cursor_dir, "mcp.json")
        with open(cursor_mcp, "w", encoding="utf-8") as f:
            json.dump(parsed, f, indent=2, ensure_ascii=True)
            f.write("\n")

    return target_mcp_json


def main() -> None:
    parser = argparse.ArgumentParser(description="Port Drupal Studio system to a target Drupal project.")
    parser.add_argument("--target", required=True, help="Target Drupal project root directory")
    parser.add_argument("--format", choices=["antigravity", "cursor", "all"], default="all",
                        help="Target deployment format (default: all)")
    parser.add_argument("--no-mcp", action="store_true", help="Skip generating .mcp.json in target directory")
    parser.add_argument("--agent-forge-dir", default=None,
                        help="Override AGENT_FORGE_DIR (highest-precedence resolution level)")
    parser.add_argument("--mcp-forge-dir", default=None,
                        help="Override MCP_FORGE_DIR (highest-precedence resolution level)")
    parser.add_argument("--bundle-mcp", action="store_true",
                        help="Copy the autonomous MCP bundle directly into <target_dir>/.agents/mcp/bundle")

    args = parser.parse_args()

    target_path = os.path.abspath(args.target)
    if not os.path.exists(target_path):
        os.makedirs(target_path, exist_ok=True)

    print(f"=== Porting Drupal Studio to: {target_path} ===")
    total_created: List[str] = []

    if args.format in ("cursor", "all"):
        cursor_files = port_cursor(target_path)
        total_created.extend(cursor_files)
        print(f"[CURSOR] Created {len(cursor_files)} rules and subagents in .cursor/")

    if args.format in ("antigravity", "all"):
        ag_files = port_antigravity(target_path)
        total_created.extend(ag_files)
        print(f"[ANTIGRAVITY] Created {len(ag_files)} agent, skill, and rule files in .agents/")

    # D-31: the drush-runner payload is copied unconditionally, for every --format value,
    # because the mcp-servers.json drush-runner stanza is emitted unconditionally.
    drush_files = copy_drush_runner(target_path)
    total_created.extend(drush_files)

    if getattr(args, "bundle_mcp", False):
        bundle_files = copy_mcp_bundle(target_path)
        total_created.extend(bundle_files)
        print(f"[BUNDLE] Copied {len(bundle_files)} MCP bundle files into .agents/mcp/bundle/")

    if not args.no_mcp:
        agent_forge_dir, mcp_forge_dir = resolve_forge_dirs(args)
        if getattr(args, "bundle_mcp", False):
            agent_forge_dir = os.path.join(target_path, ".agents", "mcp", "bundle", "agent-forge")
            mcp_forge_dir = os.path.join(target_path, ".agents", "mcp", "bundle", "mcp-forge")
        mcp_path = port_mcp_config(target_path, agent_forge_dir, mcp_forge_dir)
        total_created.append(mcp_path)
        print(f"[MCP] Configured MCP servers in: {mcp_path}")


    print(f"=== Successfully ported Drupal Studio ({len(total_created)} files total) ===")


if __name__ == "__main__":
    main()