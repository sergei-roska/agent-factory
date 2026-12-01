#!/usr/bin/env python3
"""
lint_pack.py - Deterministic static linter for Drupal Studio pack.

Validates:
1. Tool call conformance against mcp/tool-registry.json (no phantom servers/tools/params, all required params present).
2. Action line syntax in SKILL.md procedures (server:tool, HOST:, or REASONING:).
3. Agent MCP server authorizations against authorized skills (Rule 8 & C-10).
4. 100% 7-bit ASCII encoding across all pack files (no non-ASCII bytes, no curly quotes/em-dashes/ellipses).
5. Spaced verdict token detection outside JSON (ENV-7).
6. ENV-4 JSON schema validity of exemplar <handoff_payload> blocks in agents.
7. Write scope declarations against AGENTS.md matrix (A-4).
"""

import os
import sys
import json
import re
import argparse
from pathlib import Path

# Paths
SCRIPT_DIR = Path(__file__).resolve().parent
PACK_DIR = SCRIPT_DIR.parent
REGISTRY_PATH = PACK_DIR / "mcp" / "tool-registry.json"

# Ignored directories
IGNORE_DIRS = {
    ".git", "__pycache__", "node_modules", "vendor",
    ".agents", ".artifacts", ".mcp-artifacts", "dist", ".cache"
}

# Supported file extensions for ASCII checks
ASCII_EXTENSIONS = {".md", ".json", ".py", ".sh", ".yml", ".yaml", ".txt"}

# Canonical write scopes per AGENTS.md section 2
CANONICAL_WRITE_SCOPES = {
    "architect": "web/modules/custom/*/*.info.yml, web/modules/custom/*/*.services.yml, web/modules/custom/*/config/schema/**/*.yml, docs/adr/**/*.md",
    "backend-dev": "web/modules/custom/**/* (excluding tests/**, *.install, *.info.yml, *.services.yml)",
    "themer": "web/themes/custom/**/*, web/modules/custom/*/templates/**/*.html.twig, web/modules/custom/*/components/**/*",
    "site-builder": "config/sync/**/*.yml, recipes/**/*.yml",
    "qa": "web/modules/custom/*/tests/src/**/*.php, tests/src/**/*.php",
    "auditor": "none",
    "devops": "*.install, *.post_update.php, *.deploy.php, composer.json, composer.lock, phpunit.xml*",
    "eval-ops-optimizer": "evals/candidates/**/*.md, evals/reports/**/*.json"
}

# ENV-4 Schema definitions
ALLOWED_ROLES = {
    "lead", "architect", "backend-dev", "themer",
    "site-builder", "qa", "auditor", "devops", "eval-ops-optimizer"
}
TASK_ID_PATTERN = re.compile(r"^[A-Z]+-[0-9]{4}-[0-9]{3}$")


class LintIssue:
    def __init__(self, code, file_path, line_number, message):
        self.code = code
        self.file_path = str(file_path)
        self.line_number = line_number
        self.message = message

    def __str__(self):
        loc = f"{self.file_path}:{self.line_number}" if self.line_number else self.file_path
        return f"[{self.code}] {loc} - {self.message}"


def load_registry(registry_path=REGISTRY_PATH):
    if not registry_path.is_file():
        raise FileNotFoundError(f"Tool registry not found at {registry_path}")
    with open(registry_path, "r", encoding="ascii") as f:
        data = json.load(f)
    
    registry = {}
    for server_name, tools in data.items():
        registry[server_name] = {}
        for tool in tools:
            tname = tool["name"]
            schema = tool.get("inputSchema", {})
            properties = set(schema.get("properties", {}).keys())
            required = set(schema.get("required", []))
            registry[server_name][tname] = {
                "properties": properties,
                "required": required
            }
    return registry


def parse_args_list(args_str):
    """Parse a parameter string from server:tool(arg1: val, arg2=val, arg3) into a list of argument keys."""
    args_str = args_str.strip()
    if not args_str:
        return []
    
    parts = []
    current = []
    depth = 0
    in_quote = False
    quote_char = None
    
    for char in args_str:
        if in_quote:
            current.append(char)
            if char == quote_char:
                in_quote = False
        elif char in ('"', "'"):
            in_quote = True
            quote_char = char
            current.append(char)
        elif char in ("(", "[", "{", "<"):
            depth += 1
            current.append(char)
        elif char in (")", "]", "}", ">"):
            depth = max(0, depth - 1)
            current.append(char)
        elif char == "," and depth == 0:
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    if current:
        parts.append("".join(current).strip())
    
    keys = []
    for part in parts:
        if not part:
            continue
        if ":" in part:
            k = part.split(":", 1)[0].strip()
        elif "=" in part:
            k = part.split("=", 1)[0].strip()
        else:
            k = part.strip()
        k = k.rstrip("?")
        # Skip string literals or comments that might look like bare args
        if k.startswith('"') or k.startswith("'") or k.startswith("/*") or not k:
            continue
        # Only take valid identifier-like tokens
        clean_k = re.sub(r"[^a-zA-Z0-9_]", "", k)
        if clean_k:
            keys.append(clean_k)
    return keys


def extract_frontmatter(content):
    """Extract YAML frontmatter as a simple dictionary."""
    if not content.startswith("---"):
        return {}
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}
    fm_text = parts[1]
    data = {}
    current_key = None
    for line in fm_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("- ") and current_key:
            item = line[2:].strip().strip('"').strip("'")
            if current_key not in data or not isinstance(data[current_key], list):
                data[current_key] = []
            data[current_key].append(item)
        elif ":" in line:
            k, v = line.split(":", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            current_key = k
            if v:
                data[k] = v
            else:
                data[k] = []
    return data


def find_line_number(content, pos):
    return content.count("\n", 0, pos) + 1


def check_ascii_files(root_dir=PACK_DIR):
    issues = []
    for path in root_dir.rglob("*"):
        if any(p in path.parts for p in IGNORE_DIRS):
            continue
        if not path.is_file() or path.suffix not in ASCII_EXTENSIONS:
            continue
        
        try:
            with open(path, "rb") as f:
                raw = f.read()
        except OSError as e:
            issues.append(LintIssue("FILE_READ_ERROR", path, 0, str(e)))
            continue
        
        # Check for non-ASCII bytes
        for i, b in enumerate(raw):
            if b >= 128:
                line_no = raw.count(b"\n", 0, i) + 1
                char_repr = f"0x{b:02x}"
                issues.append(LintIssue(
                    "NON_ASCII_CHARACTER",
                    path,
                    line_no,
                    f"Non-ASCII byte {char_repr} found (strictly 7-bit ASCII required)"
                ))
                break  # report first error per file to avoid flood
    return issues


def check_spaced_verdicts(root_dir=PACK_DIR):
    issues = []
    spaced_re = re.compile(r"verdict:\s+(PASS|FAIL)")
    for path in root_dir.rglob("*.md"):
        if any(p in path.parts for p in IGNORE_DIRS):
            continue
        with open(path, "r", encoding="ascii", errors="replace") as f:
            content = f.read()
        
        # Look for matches outside JSON code blocks
        lines = content.splitlines()
        in_json_fence = False
        for idx, line in enumerate(lines, 1):
            if line.strip().startswith("```json"):
                in_json_fence = True
                continue
            elif in_json_fence and line.strip().startswith("```"):
                in_json_fence = False
                continue
            
            if not in_json_fence:
                m = spaced_re.search(line)
                if m:
                    # Ignore lines that are explicitly discussing the spaced form rule or negative examples
                    if "spaced" in line.lower() or "ENV-7" in line or "anti-pattern" in line.lower():
                        continue
                    issues.append(LintIssue(
                        "SPACED_VERDICT_TOKEN",
                        path,
                        idx,
                        f"Found '{m.group(0)}'; must use unspaced 'verdict:PASS' or 'verdict:FAIL' (ENV-7)"
                    ))
    return issues


def check_handoff_payloads(agents_dir=PACK_DIR / "agents"):
    issues = []
    payload_re = re.compile(r"^\s*<handoff_payload>\s*\n([\s\S]*?)^\s*</handoff_payload>", re.MULTILINE)
    for path in agents_dir.glob("*.md"):
        with open(path, "r", encoding="ascii", errors="replace") as f:
            content = f.read()
        
        matches = payload_re.finditer(content)
        for m in matches:
            raw_payload = m.group(1).strip()
            line_no = find_line_number(content, m.start())
            # Strip markdown fences if present
            if raw_payload.startswith("```"):
                raw_payload = re.sub(r"^```[a-zA-Z]*\n", "", raw_payload)
                raw_payload = re.sub(r"\n```$", "", raw_payload.strip())
            
            try:
                data = json.loads(raw_payload)
            except json.JSONDecodeError as e:
                issues.append(LintIssue(
                    "INVALID_HANDOFF_PAYLOAD",
                    path,
                    line_no,
                    f"Malformed JSON in <handoff_payload>: {e}"
                ))
                continue
            
            # Check fields
            expected_keys = {"task_id", "role", "stage", "attempt", "verdict", "output"}
            actual_keys = set(data.keys())
            extra_keys = actual_keys - expected_keys
            if extra_keys:
                issues.append(LintIssue(
                    "INVALID_HANDOFF_PAYLOAD",
                    path,
                    line_no,
                    f"Unexpected keys in <handoff_payload>: {extra_keys}"
                ))
            
            missing_keys = expected_keys - actual_keys
            if missing_keys:
                issues.append(LintIssue(
                    "INVALID_HANDOFF_PAYLOAD",
                    path,
                    line_no,
                    f"Missing required keys in <handoff_payload>: {missing_keys}"
                ))
                continue
            
            # Validate values
            if not isinstance(data.get("task_id"), str) or not TASK_ID_PATTERN.match(data["task_id"]):
                issues.append(LintIssue(
                    "INVALID_HANDOFF_PAYLOAD",
                    path,
                    line_no,
                    f"Invalid task_id '{data.get('task_id')}'; must match ^[A-Z]+-[0-9]{{4}}-[0-9]{{3}}$"
                ))
            
            if data.get("role") not in ALLOWED_ROLES:
                issues.append(LintIssue(
                    "INVALID_HANDOFF_PAYLOAD",
                    path,
                    line_no,
                    f"Invalid role '{data.get('role')}'; must be one of {sorted(ALLOWED_ROLES)}"
                ))
            
            if data.get("attempt") not in (0, 1, 2):
                issues.append(LintIssue(
                    "INVALID_HANDOFF_PAYLOAD",
                    path,
                    line_no,
                    f"Invalid attempt '{data.get('attempt')}'; must be integer 0, 1, or 2"
                ))
            
            if data.get("verdict") not in ("PASS", "FAIL"):
                issues.append(LintIssue(
                    "INVALID_HANDOFF_PAYLOAD",
                    path,
                    line_no,
                    f"Invalid verdict '{data.get('verdict')}'; must be PASS or FAIL"
                ))
            
            if not isinstance(data.get("output"), dict):
                issues.append(LintIssue(
                    "INVALID_HANDOFF_PAYLOAD",
                    path,
                    line_no,
                    "Field 'output' must be an object/dict"
                ))
    return issues


def check_tool_calls(registry, root_dir=PACK_DIR):
    issues = []
    # Pattern to match server:tool(args)
    call_re = re.compile(r"([a-z0-9_-]+):([a-z0-9_]+)\(([\s\S]*?)\)")
    
    # Check agents, rules, and skills
    target_files = (
        list((root_dir / "agents").glob("*.md")) +
        list((root_dir / "rules").glob("*.md")) +
        list((root_dir / "skills").glob("*/SKILL.md"))
    )
    
    for path in target_files:
        if not path.is_file():
            continue
        with open(path, "r", encoding="ascii", errors="replace") as f:
            content = f.read()
        
        for m in call_re.finditer(content):
            server, tool, args_str = m.groups()
            line_no = find_line_number(content, m.start())
            
            # Check server
            if server not in registry:
                issues.append(LintIssue(
                    "PHANTOM_SERVER",
                    path,
                    line_no,
                    f"Unknown server '{server}' in call '{server}:{tool}'"
                ))
                continue
            
            # Check tool
            server_tools = registry[server]
            if tool not in server_tools:
                issues.append(LintIssue(
                    "PHANTOM_TOOL",
                    path,
                    line_no,
                    f"Unknown tool '{tool}' on server '{server}'"
                ))
                continue
            
            # Check parameters
            tool_meta = server_tools[tool]
            passed_keys = set(parse_args_list(args_str))
            
            # Phantom parameters
            phantom_params = passed_keys - tool_meta["properties"]
            if phantom_params:
                issues.append(LintIssue(
                    "PHANTOM_PARAMETER",
                    path,
                    line_no,
                    f"Tool '{server}:{tool}' called with unknown parameter(s): {phantom_params}"
                ))
            
            # Missing required parameters (only check when args are explicitly supplied or in procedures)
            # In informal summaries like "tool(foo)", if required are missing, report it
            missing_required = tool_meta["required"] - passed_keys
            if missing_required:
                issues.append(LintIssue(
                    "MISSING_REQUIRED_PARAMETER",
                    path,
                    line_no,
                    f"Tool '{server}:{tool}' missing required parameter(s): {missing_required}"
                ))
    return issues


def check_procedure_action_lines(skills_dir=PACK_DIR / "skills"):
    issues = []
    # Procedure line check in SKILL.md
    for skill_path in skills_dir.glob("*/SKILL.md"):
        with open(skill_path, "r", encoding="ascii", errors="replace") as f:
            lines = f.readlines()
        
        in_procedure = False
        for idx, line in enumerate(lines, 1):
            sline = line.strip()
            if sline.startswith("## Procedure"):
                in_procedure = True
                continue
            elif in_procedure and sline.startswith("## "):
                in_procedure = False
                continue
            
            if in_procedure:
                # Check lines that begin with an action step bullet
                # e.g., "- Call server:tool", "- HOST: ...", "- REASONING: ...", "HOST: ...", "REASONING: ..."
                if sline.startswith("- Call ") or sline.startswith("Call "):
                    target = sline.split("Call ", 1)[1].strip().strip("`")
                    # target must be server:tool(...)
                    if not re.match(r"^[a-z0-9_-]+:[a-z0-9_]+\(", target):
                        issues.append(LintIssue(
                            "INVALID_ACTION_LINE",
                            skill_path,
                            idx,
                            f"Action line must invoke fully-qualified 'server:tool(...)': {sline}"
                        ))
                elif sline.startswith("- ") and not sline.startswith("- Step"):
                    body = sline[2:].strip()
                    body_clean = body.strip("`")
                    # If this is a concrete action bullet under a step
                    if body.startswith("HOST:") or body.startswith("REASONING:") or body_clean.startswith("HOST:") or body_clean.startswith("REASONING:"):
                        continue
                    elif ":" in body_clean and re.match(r"^[a-z0-9_-]+:[a-z0-9_]+\(", body_clean):
                        continue
                    elif body.startswith("Call "):
                        continue
                    elif re.match(r"^(Verify|Check|Run|Execute|Inspect|Audit)\b", body_clean):
                        issues.append(LintIssue(
                            "INVALID_ACTION_LINE",
                            skill_path,
                            idx,
                            f"Action line without server tool must be prefixed 'HOST:' or 'REASONING:' (Rule 9): {sline}"
                        ))
    return issues


def check_agent_authorizations(registry, agents_dir=PACK_DIR / "agents", skills_dir=PACK_DIR / "skills"):
    issues = []
    call_re = re.compile(r"([a-z0-9_-]+):([a-z0-9_]+)\(")
    
    # Pre-map skills to servers they invoke
    skill_servers = {}
    for skill_path in skills_dir.glob("*/SKILL.md"):
        sname = skill_path.parent.name
        with open(skill_path, "r", encoding="ascii", errors="replace") as f:
            content = f.read()
        servers = set()
        for m in call_re.finditer(content):
            servers.add(m.group(1))
        skill_servers[sname] = servers
    
    for agent_path in agents_dir.glob("*.md"):
        with open(agent_path, "r", encoding="ascii", errors="replace") as f:
            content = f.read()
        fm = extract_frontmatter(content)
        mcp_servers = set(fm.get("mcp_servers", []))
        auth_skills = fm.get("authorized_skills", [])
        
        # Check declared servers exist
        for s in mcp_servers:
            if s not in registry:
                issues.append(LintIssue(
                    "UNKNOWN_AGENT_MCP_SERVER",
                    agent_path,
                    1,
                    f"Agent declares non-existent MCP server '{s}'"
                ))
        
        # Check declared skills exist
        for sk in auth_skills:
            if sk not in skill_servers:
                issues.append(LintIssue(
                    "UNKNOWN_AGENT_SKILL",
                    agent_path,
                    1,
                    f"Agent authorizes non-existent skill '{sk}'"
                ))
                continue
            
            # Check skill server containment
            needed_servers = skill_servers[sk]
            unauthorized = needed_servers - mcp_servers
            if unauthorized:
                issues.append(LintIssue(
                    "UNAUTHORIZED_MCP_SERVER",
                    agent_path,
                    1,
                    f"Agent authorizes skill '{sk}' which requires server(s) {sorted(unauthorized)}, but agent does not declare them in mcp_servers (C-10)"
                ))
    return issues


def check_write_scopes(agents_dir=PACK_DIR / "agents"):
    issues = []
    scope_re = re.compile(r"## Write Scope\s*\n\s*Write Scope:\s*(.*)", re.IGNORECASE)
    
    for agent_path in agents_dir.glob("*.md"):
        aname = agent_path.stem
        if aname not in CANONICAL_WRITE_SCOPES:
            continue
        expected = CANONICAL_WRITE_SCOPES[aname]
        with open(agent_path, "r", encoding="ascii", errors="replace") as f:
            content = f.read()
        
        m = scope_re.search(content)
        if not m:
            issues.append(LintIssue(
                "MISSING_WRITE_SCOPE",
                agent_path,
                1,
                f"Agent missing explicit '## Write Scope' declaration"
            ))
            continue
        
        actual = m.group(1).strip()
        # Normalize comparisons
        norm_actual = re.sub(r"\s+", " ", actual).lower()
        norm_expected = re.sub(r"\s+", " ", expected).lower()
        if norm_actual != norm_expected:
            issues.append(LintIssue(
                "WRITE_SCOPE_MISMATCH",
                agent_path,
                find_line_number(content, m.start()),
                f"Write Scope mismatch. Expected: '{expected}', got: '{actual}'"
            ))
    return issues


def run_all_checks(pack_dir=PACK_DIR):
    registry = load_registry(pack_dir / "mcp" / "tool-registry.json")
    all_issues = []
    
    all_issues.extend(check_ascii_files(pack_dir))
    all_issues.extend(check_spaced_verdicts(pack_dir))
    all_issues.extend(check_handoff_payloads(pack_dir / "agents"))
    all_issues.extend(check_tool_calls(registry, pack_dir))
    all_issues.extend(check_procedure_action_lines(pack_dir / "skills"))
    all_issues.extend(check_agent_authorizations(registry, pack_dir / "agents", pack_dir / "skills"))
    all_issues.extend(check_write_scopes(pack_dir / "agents"))
    
    return all_issues


def run_negative_tests():
    """Verify that each lint check class trips when presented with deliberate faults."""
    print("Running negative test suite for lint_pack.py...")
    test_passed = True
    
    dummy_registry = {
        "srv": {
            "good_tool": {"properties": {"a", "b"}, "required": {"a"}}
        }
    }
    
    # 1. PHANTOM_SERVER
    code = "srv_bad:good_tool(a: 1)"
    # Write to a temp file and test
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        (tdp / "agents").mkdir()
        (tdp / "rules").mkdir()
        (tdp / "skills").mkdir()
        
        f1 = tdp / "agents" / "dummy.md"
        f1.write_text(code, encoding="ascii")
        issues = check_tool_calls(dummy_registry, tdp)
        assert any(i.code == "PHANTOM_SERVER" for i in issues), "Failed to detect PHANTOM_SERVER"
        print("  [x] PHANTOM_SERVER detected correctly")
        
        # 2. PHANTOM_TOOL
        f1.write_text("srv:bad_tool(a: 1)", encoding="ascii")
        issues = check_tool_calls(dummy_registry, tdp)
        assert any(i.code == "PHANTOM_TOOL" for i in issues), "Failed to detect PHANTOM_TOOL"
        print("  [x] PHANTOM_TOOL detected correctly")
        
        # 3. PHANTOM_PARAMETER
        f1.write_text("srv:good_tool(a: 1, phantom_arg: 2)", encoding="ascii")
        issues = check_tool_calls(dummy_registry, tdp)
        assert any(i.code == "PHANTOM_PARAMETER" for i in issues), "Failed to detect PHANTOM_PARAMETER"
        print("  [x] PHANTOM_PARAMETER detected correctly")
        
        # 4. MISSING_REQUIRED_PARAMETER
        f1.write_text("srv:good_tool(b: 2)", encoding="ascii")
        issues = check_tool_calls(dummy_registry, tdp)
        assert any(i.code == "MISSING_REQUIRED_PARAMETER" for i in issues), "Failed to detect MISSING_REQUIRED_PARAMETER"
        print("  [x] MISSING_REQUIRED_PARAMETER detected correctly")
        
        # 5. NON_ASCII_CHARACTER
        f2 = tdp / "agents" / "ascii_bad.md"
        f2.write_bytes(b"hello \xe2\x80\x94 em dash")
        issues = check_ascii_files(tdp)
        assert any(i.code == "NON_ASCII_CHARACTER" for i in issues), "Failed to detect NON_ASCII_CHARACTER"
        print("  [x] NON_ASCII_CHARACTER detected correctly")
        
        # 6. SPACED_VERDICT_TOKEN
        f3 = tdp / "agents" / "verdict_bad.md"
        f3.write_text("The result was verdict: PASS for this test.", encoding="ascii")
        issues = check_spaced_verdicts(tdp)
        assert any(i.code == "SPACED_VERDICT_TOKEN" for i in issues), "Failed to detect SPACED_VERDICT_TOKEN"
        print("  [x] SPACED_VERDICT_TOKEN detected correctly")
        
        # 7. INVALID_HANDOFF_PAYLOAD
        f4 = tdp / "agents" / "payload_bad.md"
        f4.write_text("<handoff_payload>\n{\"bad\": 123}\n</handoff_payload>", encoding="ascii")
        issues = check_handoff_payloads(tdp / "agents")
        assert any(i.code == "INVALID_HANDOFF_PAYLOAD" for i in issues), "Failed to detect INVALID_HANDOFF_PAYLOAD"
        print("  [x] INVALID_HANDOFF_PAYLOAD detected correctly")
        
        # 8. WRITE_SCOPE_MISMATCH
        f5 = tdp / "agents" / "auditor.md"
        f5.write_text("## Write Scope\nWrite Scope: all files\n", encoding="ascii")
        issues = check_write_scopes(tdp / "agents")
        assert any(i.code == "WRITE_SCOPE_MISMATCH" for i in issues), "Failed to detect WRITE_SCOPE_MISMATCH"
        print("  [x] WRITE_SCOPE_MISMATCH detected correctly")
        
        # 9. UNAUTHORIZED_MCP_SERVER
        sk_dir = tdp / "skills" / "demo-skill"
        sk_dir.mkdir(parents=True)
        (sk_dir / "SKILL.md").write_text("Call srv:good_tool(a: 1)", encoding="ascii")
        f6 = tdp / "agents" / "agent_bad.md"
        f6.write_text("---\nname: agent_bad\nmcp_servers: []\nauthorized_skills:\n  - demo-skill\n---\n", encoding="ascii")
        issues = check_agent_authorizations(dummy_registry, tdp / "agents", tdp / "skills")
        assert any(i.code == "UNAUTHORIZED_MCP_SERVER" for i in issues), "Failed to detect UNAUTHORIZED_MCP_SERVER"
        print("  [x] UNAUTHORIZED_MCP_SERVER detected correctly")
        
    print("All negative test cases passed successfully!")
    return True


def main():
    parser = argparse.ArgumentParser(description="Static pack linter for Drupal Studio")
    parser.add_argument("--test", action="store_true", help="Run negative test suite")
    parser.add_argument("--quiet", action="store_true", help="Only output errors")
    args = parser.parse_args()
    
    if args.test:
        success = run_negative_tests()
        sys.exit(0 if success else 1)
    
    try:
        issues = run_all_checks(PACK_DIR)
    except Exception as e:
        print(f"Error during linting execution: {e}", file=sys.stderr)
        sys.exit(2)
    
    if not issues:
        if not args.quiet:
            print("OK: All pack static lint checks passed (0 defects).")
        sys.exit(0)
    
    # Print issues grouped by code
    print(f"FAILED: Found {len(issues)} lint issue(s):\n")
    for issue in issues:
        print(f"  {issue}")
    sys.exit(1)


if __name__ == "__main__":
    main()
