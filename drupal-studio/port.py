#!/usr/bin/env python3
"""Port Drupal Studio subagents, skills, rules, and MCP servers to a target Drupal project.

Supported targets:
  1. Claude Code (.claude/agents/*.md, .claude/skills/*, .claude/settings.json, CLAUDE.md)
  2. Cursor IDE (.cursor/rules/*.mdc, .cursor/agents/*.md, .cursor/mcp.json)
  3. Antigravity (.agents/agents, .agents/skills, .agents/rules, .agents/mcp_config.json)
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple, Union

STUDIO_DIR = os.path.dirname(os.path.abspath(__file__))

RULE_GLOBS = {
    "coding-standards.md": "web/modules/custom/**/*,modules/custom/**/*,web/themes/custom/**/*,themes/custom/**/*",
    "security-invariants.md": "web/modules/custom/**/*,modules/custom/**/*,config/sync/**/*.yml",
    "cacheability-invariants.md": "web/modules/custom/**/*,modules/custom/**/*,web/themes/custom/**/*,themes/custom/**/*"
}

RULE_DESCRIPTIONS = {
    "coding-standards.md": "Drupal coding standards, PHP 8.3-8.4 strict types, and SDC conventions.",
    "security-invariants.md": "Drupal security invariants, SQL injection guards, and access check enforcement.",
    "cacheability-invariants.md": "Drupal cacheability metadata, cache contexts, tags, and max-age invariants."
}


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


def compute_sha256(filepath: str) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def detect_docroot(target_dir: str) -> str:
    composer_json = os.path.join(target_dir, "composer.json")
    if os.path.exists(composer_json):
        try:
            with open(composer_json, "r", encoding="utf-8") as f:
                data = json.load(f)
            web_root = data.get("extra", {}).get("drupal-scaffold", {}).get("locations", {}).get("web-root", "web/")
            return web_root.strip("/")
        except Exception:
            pass
    return "web"


def validate_target(target_dir: str, force: bool = False) -> None:
    if force:
        return
    composer_json = os.path.join(target_dir, "composer.json")
    if not os.path.exists(composer_json):
        print(f"Error: Target '{target_dir}' does not contain a composer.json. Use --force to override.", file=sys.stderr)
        sys.exit(1)
    try:
        with open(composer_json, "r", encoding="utf-8") as f:
            data = json.load(f)
        requires = {**data.get("require", {}), **data.get("require-dev", {})}
        if not any(k.startswith("drupal/core") for k in requires):
            print(f"Error: Target composer.json does not require drupal/core. Use --force to override.", file=sys.stderr)
            sys.exit(1)
    except Exception as exc:
        print(f"Error parsing target composer.json: {exc}. Use --force to override.", file=sys.stderr)
        sys.exit(1)


def merge_mcp_file(path: str, new_servers: Dict[str, Any]) -> None:
    existing_servers: Dict[str, Any] = {}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            existing_servers = data.get("mcpServers", {})
        except Exception as exc:
            bak_path = path + ".bak"
            print(f"Warning: Corrupt MCP config at {path}: {exc}. Backing up to {bak_path}")
            shutil.copy2(path, bak_path)

    for srv_name in new_servers:
        if srv_name in existing_servers:
            # Overwrite existing definition with ported one
            pass

    merged = {**existing_servers, **new_servers}
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"mcpServers": merged}, f, indent=2, ensure_ascii=True)
        f.write("\n")


def update_gitignore(target_dir: str) -> None:
    gitignore_path = os.path.join(target_dir, ".gitignore")
    marker_start = "# >>> Drupal Studio Runtime Artifacts >>>"
    marker_end = "# <<< Drupal Studio Runtime Artifacts <<<"
    block = f"\n{marker_start}\n.agents/data/\n.agents/mcp/bundle/\n.artifacts/\n.mcp-artifacts/\n{marker_end}\n"

    existing = ""
    if os.path.exists(gitignore_path):
        with open(gitignore_path, "r", encoding="utf-8") as f:
            existing = f.read()

    if marker_start not in existing:
        with open(gitignore_path, "a", encoding="utf-8") as f:
            f.write(block)


def write_file_safe(
    out_path: str,
    content: str,
    manifest: Dict[str, str],
    created_list: List[str],
    dry_run: bool = False,
    force: bool = False
) -> None:
    if os.path.exists(out_path) and not force:
        current_hash = compute_sha256(out_path)
        recorded_hash = manifest.get(out_path)
        if recorded_hash and current_hash != recorded_hash:
            print(f"Skipping modified file (local edits detected): {out_path}")
            return

    if not dry_run:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(content)
        manifest[out_path] = compute_sha256(out_path)
    created_list.append(out_path)


def copy_file_safe(
    src_path: str,
    dst_path: str,
    manifest: Dict[str, str],
    created_list: List[str],
    dry_run: bool = False,
    force: bool = False
) -> None:
    if os.path.exists(dst_path) and not force:
        current_hash = compute_sha256(dst_path)
        recorded_hash = manifest.get(dst_path)
        if recorded_hash and current_hash != recorded_hash:
            print(f"Skipping modified file (local edits detected): {dst_path}")
            return

    if not dry_run:
        os.makedirs(os.path.dirname(os.path.abspath(dst_path)), exist_ok=True)
        shutil.copy2(src_path, dst_path)
        manifest[dst_path] = compute_sha256(dst_path)
    created_list.append(dst_path)


# -----------------------------------------------------------------------------
# Target Porting Functions
# -----------------------------------------------------------------------------

def port_claude(target_dir: str, manifest: Dict[str, str], dry_run: bool, force: bool) -> List[str]:
    created: List[str] = []
    claude_dir = os.path.join(target_dir, ".claude")
    agents_dst = os.path.join(claude_dir, "agents")
    skills_dst = os.path.join(claude_dir, "skills")

    # 1. Agents -> .claude/agents/<role>.md
    src_agents = os.path.join(STUDIO_DIR, "agents")
    for fname in sorted(os.listdir(src_agents)):
        if not fname.endswith(".md"):
            continue
        role_name = fname.removesuffix(".md")
        with open(os.path.join(src_agents, fname), "r", encoding="utf-8") as f:
            raw = f.read()

        meta = parse_frontmatter(raw)
        body = strip_yaml_frontmatter(raw)

        model = meta.get("model", "sonnet")
        if role_name in ("lead", "architect", "auditor"):
            model = "opus"

        tools: List[str] = []
        for srv in meta.get("mcp_servers", []):
            tools.append(f"mcp__{srv}__*")
        for ht in meta.get("host_tools", []):
            tools.append(ht)

        fm_lines = [
            "---",
            f"name: {role_name}",
            f"description: \"{meta.get('description', f'Drupal Studio {role_name} agent')}\"",
            f"model: {model}",
        ]
        if tools:
            fm_lines.append("tools:")
            for t in tools:
                fm_lines.append(f"  - \"{t}\"")
        fm_lines.extend(["---", "", body, ""])

        out_path = os.path.join(agents_dst, f"{role_name}.md")
        write_file_safe(out_path, "\n".join(fm_lines), manifest, created, dry_run, force)

    # 2. Skills -> .claude/skills/
    src_skills = os.path.join(STUDIO_DIR, "skills")
    for sname in sorted(os.listdir(src_skills)):
        s_src = os.path.join(src_skills, sname)
        if os.path.isdir(s_src):
            for root, _, files in os.walk(s_src):
                for f in files:
                    rel = os.path.relpath(os.path.join(root, f), s_src)
                    dst_f = os.path.join(skills_dst, sname, rel)
                    copy_file_safe(os.path.join(root, f), dst_f, manifest, created, dry_run, force)

    # 3. CLAUDE.md
    claude_md_path = os.path.join(target_dir, "CLAUDE.md")
    claude_md_content = "# Drupal Studio Project Context\n\n@AGENTS.md\n"
    write_file_safe(claude_md_path, claude_md_content, manifest, created, dry_run, force)

    # 4. .claude/settings.json
    settings_path = os.path.join(claude_dir, "settings.json")
    settings_content = json.dumps({
        "permissions": {
            "ask": [
                "mcp__drush-runner__drush_exec_mutating",
                "mcp__drupal-sandbox__destroy_disposable_clone",
                "mcp__drupal-sandbox__restore_disposable_clone"
            ]
        }
    }, indent=2) + "\n"
    write_file_safe(settings_path, settings_content, manifest, created, dry_run, force)

    return created


def port_cursor(target_dir: str, manifest: Dict[str, str], dry_run: bool, force: bool, docroot: str) -> List[str]:
    created: List[str] = []
    cursor_dir = os.path.join(target_dir, ".cursor")
    rules_dir = os.path.join(cursor_dir, "rules")
    agents_dir = os.path.join(cursor_dir, "agents")

    # 1. P-2: Only export rules from rules/*.md as Cursor rules (.mdc)
    src_rules = os.path.join(STUDIO_DIR, "rules")
    for rname in sorted(os.listdir(src_rules)):
        if not rname.endswith(".md"):
            continue
        with open(os.path.join(src_rules, rname), "r", encoding="utf-8") as f:
            raw = f.read()

        body = strip_yaml_frontmatter(raw)
        globs = RULE_GLOBS.get(rname, f"{docroot}/modules/custom/**/*")
        desc = RULE_DESCRIPTIONS.get(rname, "Drupal quality rule.")
        rule_name = rname.removesuffix(".md") + ".mdc"

        mdc_content = (
            f"---\n"
            f"description: \"{desc}\"\n"
            f"globs: \"{globs}\"\n"
            f"alwaysApply: false\n"
            f"---\n\n"
            f"{body}\n"
        )
        out_path = os.path.join(rules_dir, rule_name)
        write_file_safe(out_path, mdc_content, manifest, created, dry_run, force)

    # 2. P-1: Export subagents to .cursor/agents/<role>.md
    src_agents = os.path.join(STUDIO_DIR, "agents")
    for fname in sorted(os.listdir(src_agents)):
        if not fname.endswith(".md"):
            continue
        role_name = fname.removesuffix(".md")
        with open(os.path.join(src_agents, fname), "r", encoding="utf-8") as f:
            raw = f.read()

        meta = parse_frontmatter(raw)
        body = strip_yaml_frontmatter(raw)
        is_readonly = "true" if role_name in ("lead", "architect", "auditor") else "false"

        agent_content = (
            f"---\n"
            f"name: {role_name}\n"
            f"description: \"{meta.get('description', f'Drupal Studio {role_name} subagent')}\"\n"
            f"model: inherit\n"
            f"readonly: {is_readonly}\n"
            f"---\n\n"
            f"{body}\n"
        )
        out_path = os.path.join(agents_dir, f"{role_name}.md")
        write_file_safe(out_path, agent_content, manifest, created, dry_run, force)

    return created


def port_antigravity(target_dir: str, manifest: Dict[str, str], dry_run: bool, force: bool, docroot: str) -> List[str]:
    created: List[str] = []
    agents_root = os.path.join(target_dir, ".agents")
    dst_agents = os.path.join(agents_root, "agents")
    dst_skills = os.path.join(agents_root, "skills")
    dst_rules = os.path.join(agents_root, "rules")

    # 1. AGENTS.md
    src_agents_md = os.path.join(STUDIO_DIR, "AGENTS.md")
    dst_agents_md = os.path.join(agents_root, "AGENTS.md")
    copy_file_safe(src_agents_md, dst_agents_md, manifest, created, dry_run, force)

    # 2. Agents
    src_agents = os.path.join(STUDIO_DIR, "agents")
    for fname in sorted(os.listdir(src_agents)):
        if fname.endswith(".md"):
            copy_file_safe(os.path.join(src_agents, fname), os.path.join(dst_agents, fname), manifest, created, dry_run, force)

    # 3. Skills
    src_skills = os.path.join(STUDIO_DIR, "skills")
    for sname in sorted(os.listdir(src_skills)):
        s_src = os.path.join(src_skills, sname)
        if os.path.isdir(s_src):
            for root, _, files in os.walk(s_src):
                for f in files:
                    rel = os.path.relpath(os.path.join(root, f), s_src)
                    dst_f = os.path.join(dst_skills, sname, rel)
                    copy_file_safe(os.path.join(root, f), dst_f, manifest, created, dry_run, force)

    # 4. P-3: Rules with trigger: glob frontmatter
    src_rules = os.path.join(STUDIO_DIR, "rules")
    for rname in sorted(os.listdir(src_rules)):
        if not rname.endswith(".md"):
            continue
        with open(os.path.join(src_rules, rname), "r", encoding="utf-8") as f:
            raw = f.read()

        body = strip_yaml_frontmatter(raw)
        globs = RULE_GLOBS.get(rname, f"{docroot}/modules/custom/**/*")
        rule_content = f"---\ntrigger: glob\nglobs: \"{globs}\"\n---\n\n{body}\n"
        out_path = os.path.join(dst_rules, rname)
        write_file_safe(out_path, rule_content, manifest, created, dry_run, force)

    return created


def copy_drush_runner(target_dir: str, manifest: Dict[str, str], dry_run: bool, force: bool) -> List[str]:
    created: List[str] = []
    dst_dir = os.path.join(target_dir, ".agents", "mcp", "drush-runner")
    src_dir = os.path.join(STUDIO_DIR, "mcp", "drush-runner")

    if os.path.exists(src_dir):
        for fname in os.listdir(src_dir):
            src_f = os.path.join(src_dir, fname)
            dst_f = os.path.join(dst_dir, fname)
            if os.path.isfile(src_f):
                copy_file_safe(src_f, dst_f, manifest, created, dry_run, force)
                if not dry_run and fname == "server.py":
                    os.chmod(dst_f, 0o755)
    return created


def copy_mcp_bundle(target_dir: str, manifest: Dict[str, str], dry_run: bool, force: bool) -> List[str]:
    created: List[str] = []
    dst_bundle = os.path.join(target_dir, ".agents", "mcp", "bundle")
    src_bundle = os.path.join(STUDIO_DIR, "mcp", "bundle")

    if os.path.exists(src_bundle):
        for root, dirs, files in os.walk(src_bundle):
            # Ignore git directories
            if ".git" in dirs:
                dirs.remove(".git")
            for f in files:
                src_file = os.path.join(root, f)
                rel = os.path.relpath(src_file, src_bundle)
                dst_file = os.path.join(dst_bundle, rel)
                copy_file_safe(src_file, dst_file, manifest, created, dry_run, force)
    return created


def copy_server_example_configs(target_dir: str, manifest: Dict[str, str], dry_run: bool, force: bool) -> List[str]:
    """R-5: Copy *.example.json configs for opt-in servers into target."""
    created: List[str] = []
    bundle_agent_forge = os.path.join(STUDIO_DIR, "mcp", "bundle", "agent-forge", "servers")
    configs = [
        ("drupal-sandbox", ".drupal-sandbox.example.json"),
        ("drupal-testing", ".drupal-testing.example.json"),
        ("web-observe-capture", ".web-observe-capture.example.json"),
    ]
    for srv, cfg in configs:
        src = os.path.join(bundle_agent_forge, srv, cfg)
        if os.path.exists(src):
            dst = os.path.join(target_dir, cfg)
            copy_file_safe(src, dst, manifest, created, dry_run, force)
    return created


def resolve_forge_dirs(args: argparse.Namespace) -> Tuple[str, str]:
    bundle_agent_forge = os.path.join(STUDIO_DIR, "mcp", "bundle", "agent-forge")
    bundle_mcp_forge = os.path.join(STUDIO_DIR, "mcp", "bundle", "mcp-forge")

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

    def resolve(cli_val: Any, env_key: str, bundle_dir: str) -> Tuple[str, str]:
        if cli_val:
            return cli_val, "cli"
        if os.environ.get(env_key):
            return os.environ[env_key], "env"
        if dotenv_values.get(env_key):
            return dotenv_values[env_key], "dotenv"
        if os.path.exists(bundle_dir):
            return bundle_dir, "bundle"
        print(f"Error: Neither {env_key} nor bundle directory '{bundle_dir}' exists.", file=sys.stderr)
        sys.exit(1)

    agent_forge_dir, agent_src = resolve(getattr(args, "agent_forge_dir", None), "AGENT_FORGE_DIR", bundle_agent_forge)
    mcp_forge_dir, mcp_src = resolve(getattr(args, "mcp_forge_dir", None), "MCP_FORGE_DIR", bundle_mcp_forge)

    print(f"[MCP] AGENT_FORGE_DIR={agent_forge_dir} (source: {agent_src})")
    print(f"[MCP] MCP_FORGE_DIR={mcp_forge_dir} (source: {mcp_src})")
    return agent_forge_dir, mcp_forge_dir


def port_mcp_config(
    target_dir: str,
    agent_forge_dir: str,
    mcp_forge_dir: str,
    docroot: str,
    formats: List[str],
    manifest: Dict[str, str],
    dry_run: bool,
    force: bool
) -> List[str]:
    created: List[str] = []
    template_path = os.path.join(STUDIO_DIR, "mcp", "mcp-servers.json")
    with open(template_path, "r", encoding="utf-8") as f:
        content = f.read()

    target_abs = os.path.abspath(target_dir)

    resolved_content = (
        content
        .replace("${TARGET_DIR}", target_abs)
        .replace("${AGENT_FORGE_DIR}", agent_forge_dir)
        .replace("${MCP_FORGE_DIR}", mcp_forge_dir)
        .replace("${DOCROOT}", docroot)
    )

    residual = sorted(set(re.findall(r"\$\{[A-Z_]+\}", resolved_content)))
    for tok in residual:
        print(f"[MCP] UNRESOLVED PLACEHOLDER: {tok}")
    if residual:
        sys.exit(1)

    parsed = json.loads(resolved_content)
    servers = parsed.get("mcpServers", {})

    # P-6: Merge into .mcp.json (Claude Code and root)
    if "claude" in formats or "all" in formats:
        mcp_path = os.path.join(target_dir, ".mcp.json")
        if not dry_run:
            merge_mcp_file(mcp_path, servers)
            manifest[mcp_path] = compute_sha256(mcp_path)
        created.append(mcp_path)

    # P-6: Merge into .cursor/mcp.json
    if "cursor" in formats or "all" in formats:
        cursor_mcp = os.path.join(target_dir, ".cursor", "mcp.json")
        if not dry_run:
            merge_mcp_file(cursor_mcp, servers)
            manifest[cursor_mcp] = compute_sha256(cursor_mcp)
        created.append(cursor_mcp)

    # P-4: Merge into .agents/mcp_config.json for Antigravity
    if "antigravity" in formats or "all" in formats:
        ag_mcp = os.path.join(target_dir, ".agents", "mcp_config.json")
        if not dry_run:
            merge_mcp_file(ag_mcp, servers)
            manifest[ag_mcp] = compute_sha256(ag_mcp)
        created.append(ag_mcp)

    return created


# -----------------------------------------------------------------------------
# Main CLI
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Port Drupal Studio system to a target Drupal project.")
    parser.add_argument("--target", required=True, help="Target Drupal project root directory")
    parser.add_argument("--format", choices=["claude", "cursor", "antigravity", "all"], default="all",
                        help="Target deployment format (default: all)")
    parser.add_argument("--no-mcp", action="store_true", help="Skip generating MCP configs in target directory")
    parser.add_argument("--agent-forge-dir", default=None, help="Override AGENT_FORGE_DIR")
    parser.add_argument("--mcp-forge-dir", default=None, help="Override MCP_FORGE_DIR")
    parser.add_argument("--bundle-mcp", action="store_true", help="Copy autonomous MCP bundle to target")
    parser.add_argument("--dry-run", action="store_true", help="Report planned writes without modifying files")
    parser.add_argument("--force", action="store_true", help="Overwrite modified target files and skip target validation")
    parser.add_argument("--skip-probe", action="store_true", help="Skip running mcp/probe.py against target MCP config")

    args = parser.parse_args()

    target_path = os.path.abspath(args.target)
    validate_target(target_path, force=args.force)

    docroot = detect_docroot(target_path)
    formats = [args.format] if args.format != "all" else ["claude", "cursor", "antigravity", "all"]

    manifest_file = os.path.join(target_path, ".agents", ".drupal-studio-manifest.json")
    manifest: Dict[str, str] = {}
    if os.path.exists(manifest_file):
        try:
            with open(manifest_file, "r", encoding="utf-8") as f:
                manifest = json.load(f)
        except Exception:
            pass

    print(f"=== Porting Drupal Studio to: {target_path} (docroot: {docroot}) ===")
    total_created: List[str] = []

    # 1. Claude Code
    if "claude" in formats or "all" in formats:
        c_files = port_claude(target_path, manifest, args.dry_run, args.force)
        total_created.extend(c_files)
        print(f"[CLAUDE] Created {len(c_files)} files in .claude/ and CLAUDE.md")

    # 2. Cursor
    if "cursor" in formats or "all" in formats:
        cur_files = port_cursor(target_path, manifest, args.dry_run, args.force, docroot)
        total_created.extend(cur_files)
        print(f"[CURSOR] Created {len(cur_files)} rules and subagents in .cursor/")

    # 3. Antigravity
    if "antigravity" in formats or "all" in formats:
        ag_files = port_antigravity(target_path, manifest, args.dry_run, args.force, docroot)
        total_created.extend(ag_files)
        print(f"[ANTIGRAVITY] Created {len(ag_files)} files in .agents/")

    # 4. Drush runner (P-8: single call)
    drush_files = copy_drush_runner(target_path, manifest, args.dry_run, args.force)
    total_created.extend(drush_files)

    # 5. MCP Bundle copy
    if args.bundle_mcp:
        bundle_files = copy_mcp_bundle(target_path, manifest, args.dry_run, args.force)
        total_created.extend(bundle_files)
        print(f"[BUNDLE] Copied {len(bundle_files)} MCP bundle files into .agents/mcp/bundle/")

    # 6. Server opt-in example configs (R-5)
    cfg_files = copy_server_example_configs(target_path, manifest, args.dry_run, args.force)
    total_created.extend(cfg_files)

    # 7. MCP Configuration
    if not args.no_mcp:
        if args.bundle_mcp:
            agent_forge_dir = os.path.join(target_path, ".agents", "mcp", "bundle", "agent-forge")
            mcp_forge_dir = os.path.join(target_path, ".agents", "mcp", "bundle", "mcp-forge")
            print(f"[MCP] AGENT_FORGE_DIR={agent_forge_dir} (source: bundle-copy)")
            print(f"[MCP] MCP_FORGE_DIR={mcp_forge_dir} (source: bundle-copy)")
        else:
            agent_forge_dir, mcp_forge_dir = resolve_forge_dirs(args)

        mcp_configs = port_mcp_config(
            target_path, agent_forge_dir, mcp_forge_dir, docroot, formats, manifest, args.dry_run, args.force
        )
        total_created.extend(mcp_configs)
        for mc in mcp_configs:
            print(f"[MCP] Configured MCP servers in: {mc}")

    # 8. Gitignore update
    if not args.dry_run:
        update_gitignore(target_path)

        # Write manifest
        os.makedirs(os.path.dirname(manifest_file), exist_ok=True)
        with open(manifest_file, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, sort_keys=True)

    # 9. Live probe validation (P-7)
    if not args.no_mcp and not args.dry_run and not args.skip_probe:
        probe_target_config = os.path.join(target_path, ".mcp.json")
        if os.path.exists(probe_target_config):
            print("--- Running post-port live MCP server probe ---")
            probe_py = os.path.join(STUDIO_DIR, "mcp", "probe.py")
            res = subprocess.run([
                sys.executable, probe_py,
                "--config", probe_target_config,
                "--target-dir", target_path
            ])
            if res.returncode != 0:
                print("Warning: Post-port probe reported errors on target MCP servers.", file=sys.stderr)

    unique_created = sorted(set(total_created))
    print(f"=== Successfully ported Drupal Studio ({len(unique_created)} unique files tracked) ===")


if __name__ == "__main__":
    main()