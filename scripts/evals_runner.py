#!/usr/bin/env python3
"""Automated evaluation runner for all agent skill catalogs.

The runner discovers suites in .agents, .claude, and .codex. It can execute
real cases through a configured Python callable or run an explicit dry-run
which validates the suite and assertion harness without making model calls.
"""

import argparse
import glob
import importlib
import json
import math
import os
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape as xml_escape


DEFAULT_CATALOGS = [".agents", ".claude", ".codex"]


@dataclass
class TestCaseResult:
    suite_name: str
    case_id: str
    description: str
    runs: int
    successes: int
    pass_at_k: Dict[int, float] = field(default_factory=dict)
    passed: bool = False
    failure_reasons: List[str] = field(default_factory=list)
    duration_ms: float = 0.0


@dataclass
class EvalSummary:
    timestamp: float
    total_suites: int
    total_cases: int
    passed_cases: int
    failed_cases: int
    overall_pass_rate: float
    results: List[TestCaseResult] = field(default_factory=list)
    latency_p95_ms: float = 0.0


def calculate_pass_at_k(n: int, c: int, k: int) -> float:
    """Calculate the unbiased hypergeometric Pass@k estimator."""
    if n <= 0 or k <= 0 or c <= 0:
        return 0.0
    if n < k or n - c < k:
        return 1.0
    denominator = math.comb(n, k)
    return 1.0 - (math.comb(n - c, k) / denominator) if denominator else 0.0


def _is_ascii(value: Any) -> bool:
    if isinstance(value, str):
        return all(ord(char) < 128 for char in value)
    if isinstance(value, list):
        return all(_is_ascii(item) for item in value)
    if isinstance(value, dict):
        return all(_is_ascii(key) and _is_ascii(item) for key, item in value.items())
    return True


def _valid_string_list(value: Any, field_name: str, errors: List[str]) -> None:
    if value is not None and (not isinstance(value, list) or not all(isinstance(item, str) for item in value)):
        errors.append(f"{field_name} must be an array of strings")


def validate_suite(suite: Dict[str, Any]) -> List[str]:
    """Validate both the legacy and normalized evals.json schemas."""
    errors: List[str] = []
    if not isinstance(suite, dict):
        return ["suite root must be an object"]
    suite_name = suite.get("test_suite") or suite.get("skill_name")
    if not isinstance(suite_name, str) or not suite_name:
        errors.append("missing test_suite or skill_name")
    cases = suite.get("test_cases") or suite.get("evals")
    if not isinstance(cases, list) or not cases:
        errors.append("missing non-empty test_cases or evals array")
        return errors
    for index, case in enumerate(cases):
        prefix = f"case[{index}]"
        if not isinstance(case, dict):
            errors.append(f"{prefix} must be an object")
            continue
        if not isinstance(case.get("name") or case.get("id"), str):
            errors.append(f"{prefix} missing name or id")
        if not isinstance(case.get("description"), str):
            errors.append(f"{prefix}.description must be a string")
        if "input" not in case:
            errors.append(f"{prefix} missing input")
        _valid_string_list(case.get("expected_output_patterns"), f"{prefix}.expected_output_patterns", errors)
        _valid_string_list(case.get("prohibited_output_patterns"), f"{prefix}.prohibited_output_patterns", errors)
        _valid_string_list(case.get("assertions"), f"{prefix}.assertions", errors)
    if not _is_ascii(suite):
        errors.append("NON_ASCII_CONTENT_DETECTED")
    return errors


def load_callable(spec: Optional[str]) -> Optional[Callable[..., Any]]:
    if not spec:
        return None
    if ":" not in spec:
        raise ValueError("executor must use module:function notation")
    module_name, function_name = spec.split(":", 1)
    function = getattr(importlib.import_module(module_name), function_name, None)
    if not callable(function):
        raise ValueError(f"executor is not callable: {spec}")
    return function


class EvalsRunner:
    def __init__(self, root_dir: str, baseline_path: Optional[str] = None,
                 k_values: Optional[List[int]] = None, catalogs: Optional[List[str]] = None,
                 executor: Optional[Callable[..., Any]] = None):
        self.root_dir = os.path.abspath(root_dir)
        self.baseline_path = os.path.abspath(baseline_path) if baseline_path else None
        self.k_values = k_values or [1, 3, 5]
        self.catalogs = catalogs or list(DEFAULT_CATALOGS)
        self.executor = executor
        self.regressions: List[str] = []

    def discover_suites(self) -> List[str]:
        files: List[str] = []
        for catalog in self.catalogs:
            files.extend(glob.glob(os.path.join(self.root_dir, catalog, "skills", "*", "evals.json")))
        return sorted(set(os.path.abspath(path) for path in files))

    def load_suite(self, filepath: str) -> Dict[str, Any]:
        with open(filepath, "r", encoding="utf-8") as handle:
            return json.load(handle)

    def evaluate_output(self, output_text: str, test_case: Dict[str, Any]) -> Tuple[bool, List[str]]:
        failures: List[str] = []
        for pattern in test_case.get("expected_output_patterns", []):
            expression = pattern[6:] if pattern.startswith("regex:") else re.escape(pattern)
            if not re.search(expression, output_text):
                failures.append(f"Missing expected pattern: '{pattern}'")
        for pattern in test_case.get("prohibited_output_patterns", []):
            expression = pattern[6:] if pattern.startswith("regex:") else re.escape(pattern)
            if re.search(expression, output_text):
                failures.append(f"Found prohibited pattern: '{pattern}'")

        expected_output = test_case.get("expected_output")
        if isinstance(expected_output, dict):
            try:
                actual = json.loads(output_text)
            except json.JSONDecodeError:
                actual = None
            if not isinstance(actual, dict):
                failures.append("Output is not a JSON object")
            else:
                for key, expected in expected_output.items():
                    if actual.get(key) != expected:
                        failures.append(f"Expected {key}={expected!r}, got {actual.get(key)!r}")

        for assertion in test_case.get("assertions", []):
            if "status == 'SUCCESS'" in assertion and "SUCCESS" not in output_text:
                failures.append(f"Assertion failed: {assertion}")
            elif "status == 'INPUT_INVALID'" in assertion and "INPUT_INVALID" not in output_text:
                failures.append(f"Assertion failed: {assertion}")
        return not failures, failures

    def simulate_mock_execution(self, test_case: Dict[str, Any]) -> str:
        """Return a deterministic fixture only for explicit --dry-run checks."""
        expected = test_case.get("expected_output_patterns", [])
        if expected:
            return "\n".join(expected)
        expected_output = test_case.get("expected_output", {})
        if expected_output:
            return json.dumps(expected_output, indent=2)
        return "OK"

    def execute_case(self, test_case: Dict[str, Any], dry_run: bool) -> str:
        if dry_run:
            return self.simulate_mock_execution(test_case)
        if self.executor is None:
            raise RuntimeError("No executor configured. Use --executor module:function or --dry-run.")
        result = self.executor(test_case)
        if isinstance(result, tuple):
            result = result[0]
        if isinstance(result, dict):
            return json.dumps(result)
        if not isinstance(result, str):
            raise TypeError("executor must return text, a JSON object, or (text, metadata)")
        return result

    def run_suite(self, filepath: str, runs_per_case: int = 1, dry_run: bool = False) -> List[TestCaseResult]:
        try:
            suite_data = self.load_suite(filepath)
        except Exception as error:
            name = os.path.basename(os.path.dirname(filepath))
            return [TestCaseResult(name, "JSON_PARSE_ERROR", str(error), runs_per_case, 0,
                                   {k: 0.0 for k in self.k_values}, False,
                                   [f"JSONParseError: {error}"], 0.0)]
        errors = validate_suite(suite_data)
        suite_name = suite_data.get("test_suite") or suite_data.get("skill_name") or os.path.basename(os.path.dirname(filepath))
        if errors:
            return [TestCaseResult(suite_name, "SUITE_SCHEMA_ERROR", "Invalid eval suite",
                                   runs_per_case, 0, {k: 0.0 for k in self.k_values}, False, errors, 0.0)]

        cases = suite_data.get("test_cases") or suite_data.get("evals") or []
        results: List[TestCaseResult] = []
        for case in cases:
            case_id = case.get("name") or case.get("id") or "unnamed_case"
            successes = 0
            failures: List[str] = []
            start_time = time.perf_counter()
            for _ in range(runs_per_case):
                try:
                    output = self.execute_case(case, dry_run)
                    passed, reasons = self.evaluate_output(output, case)
                except Exception as error:
                    passed, reasons = False, [f"EXECUTOR_ERROR: {error}"]
                if passed:
                    successes += 1
                else:
                    failures.extend(reasons)
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            pass_at_k = {k: calculate_pass_at_k(runs_per_case, successes, k) for k in self.k_values}
            results.append(TestCaseResult(
                suite_name=suite_name, case_id=case_id, description=case.get("description", ""),
                runs=runs_per_case, successes=successes, pass_at_k=pass_at_k,
                passed=successes > 0 and pass_at_k.get(1, 0.0) >= 0.8,
                failure_reasons=sorted(set(failures)), duration_ms=duration_ms))
        return results

    def run_all(self, runs_per_case: int = 1, dry_run: bool = False) -> EvalSummary:
        if runs_per_case < 1:
            raise ValueError("runs_per_case must be at least 1")
        results: List[TestCaseResult] = []
        suite_files = self.discover_suites()
        for filepath in suite_files:
            results.extend(self.run_suite(filepath, runs_per_case, dry_run))
        total = len(results)
        passed = sum(1 for result in results if result.passed)
        durations = sorted(result.duration_ms for result in results)
        p95 = durations[max(0, math.ceil(len(durations) * 0.95) - 1)] if durations else 0.0
        return EvalSummary(time.time(), len(suite_files), total, passed, total - passed,
                           passed / total if total else 0.0, results, p95)

    def check_regressions(self, summary: EvalSummary, max_regression: float = 0.0) -> Tuple[bool, str]:
        self.regressions = []
        if not self.baseline_path or not os.path.exists(self.baseline_path):
            return True, "No baseline file found. Skipping regression check."
        with open(self.baseline_path, "r", encoding="utf-8") as handle:
            baseline = json.load(handle)
        base_rate = float(baseline.get("overall_pass_rate", 1.0))
        if base_rate - summary.overall_pass_rate > max_regression:
            self.regressions.append(f"overall pass rate {base_rate:.4f} -> {summary.overall_pass_rate:.4f}")
        base_p95 = float(baseline.get("latency_p95_ms", 0.0))
        if base_p95 > 0 and summary.latency_p95_ms > base_p95 * 1.2:
            self.regressions.append(f"p95 latency {base_p95:.2f}ms -> {summary.latency_p95_ms:.2f}ms")
        old_results = {(item.get("suite_name"), item.get("case_id")): item
                       for item in baseline.get("results", []) if isinstance(item, dict)}
        for result in summary.results:
            old = old_results.get((result.suite_name, result.case_id))
            if not old:
                continue
            old_pass = float(old.get("pass_at_k", {}).get("1", 1.0))
            new_pass = result.pass_at_k.get(1, 0.0)
            if old_pass - new_pass > max_regression:
                self.regressions.append(f"{result.suite_name}/{result.case_id} {old_pass:.4f} -> {new_pass:.4f}")
        if self.regressions:
            return False, "Regression detected: " + "; ".join(self.regressions)
        return True, f"Zero regression: Current ({summary.overall_pass_rate:.4f}) vs Baseline ({base_rate:.4f})"

    def export_junit_xml(self, summary: EvalSummary, output_path: str) -> None:
        lines = ['<?xml version="1.0" encoding="UTF-8"?>']
        total_time = sum(result.duration_ms for result in summary.results) / 1000.0
        lines.append(f'<testsuites time="{total_time:.3f}" tests="{summary.total_cases}" failures="{summary.failed_cases}">')
        suites: Dict[str, List[TestCaseResult]] = {}
        for result in summary.results:
            suites.setdefault(result.suite_name, []).append(result)
        for suite_name, cases in suites.items():
            failures = sum(1 for case in cases if not case.passed)
            suite_time = sum(case.duration_ms for case in cases) / 1000.0
            lines.append(f'  <testsuite name="{xml_escape(suite_name)}" tests="{len(cases)}" failures="{failures}" time="{suite_time:.3f}">')
            for case in cases:
                lines.append(f'    <testcase classname="{xml_escape(suite_name)}" name="{xml_escape(case.case_id)}" time="{case.duration_ms / 1000.0:.3f}">')
                if not case.passed:
                    message = xml_escape("; ".join(case.failure_reasons) or "Assertion failure")
                    lines.append(f'      <failure message="Assertion failure">{message}</failure>')
                lines.append("    </testcase>")
            lines.append("  </testsuite>")
        lines.append("</testsuites>")
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")

    def export_json_summary(self, summary: EvalSummary, output_path: str) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(asdict(summary), handle, indent=2, ensure_ascii=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Automated Evals Runner for Agent Factory")
    parser.add_argument("--root-dir", default=".", help="Root directory of workspace")
    parser.add_argument("--catalog", action="append", dest="catalogs", help="Catalog root; repeat for .agents, .claude, or .codex")
    parser.add_argument("--runs", type=int, default=1, help="Runs per test case for Pass@k")
    parser.add_argument("--baseline", default="evals_baseline.json", help="Path to baseline metrics JSON")
    parser.add_argument("--max-regression", type=float, default=0.0, help="Maximum allowable pass rate drop")
    parser.add_argument("--save-baseline", action="store_true", help="Save current run as new baseline")
    parser.add_argument("--executor", help="Real executor as module:function")
    parser.add_argument("--junit", default="eval_reports/junit.xml", help="Path for JUnit XML report")
    parser.add_argument("--summary", default="eval_reports/summary.json", help="Path for JSON summary")
    parser.add_argument("--dry-run", action="store_true", help="Validate harness with deterministic fixtures")
    args = parser.parse_args()
    try:
        root_dir = os.path.abspath(args.root_dir)
        if root_dir not in sys.path:
            sys.path.insert(0, root_dir)
        runner = EvalsRunner(root_dir, args.baseline, catalogs=args.catalogs, executor=load_callable(args.executor))
        suites = runner.discover_suites()
        print(f"Found {len(suites)} evals.json suites in {', '.join(runner.catalogs)}.")
        summary = runner.run_all(args.runs, args.dry_run)
        print(f"Pass Rate: {summary.overall_pass_rate * 100:.2f}%")
        if args.save_baseline:
            runner.export_json_summary(summary, args.baseline)
        passed_regression, message = runner.check_regressions(summary, args.max_regression)
        print(f"Regression Check: {message}")
        if args.junit:
            runner.export_junit_xml(summary, args.junit)
        if args.summary:
            runner.export_json_summary(summary, args.summary)
        if summary.failed_cases or not passed_regression:
            print("[EVALS FAILED] Quality gate failed.")
            sys.exit(1)
        print("[EVALS PASSED] All test suites passed quality gate.")
    except Exception as error:
        print(f"[EVALS ERROR] {error}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
