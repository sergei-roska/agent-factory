#!/usr/bin/env python3
"""Automated Evaluation Runner with Unbiased Hypergeometric Pass@k and G-Eval.

Computes Pass@k metrics using:
  Pass@k = 1.0 - [comb(n - c, k) / comb(n, k)]
Tracks historical performance against evals_baseline.json and fast-fails CI on regression.
"""

import argparse
import json
import math
import os
import re
import sys
import time
from typing import Any, Dict, List, Optional, Tuple


def compute_pass_at_k(n: int, c: int, k: int) -> float:
    """Calculate unbiased hypergeometric Pass@k estimator."""
    if n < k:
        return 1.0 if c > 0 else 0.0
    if c == 0:
        return 0.0
    if n - c < k:
        return 1.0
    try:
        comb_fail = math.comb(n - c, k)
        comb_total = math.comb(n, k)
        return round(1.0 - (comb_fail / comb_total), 4)
    except (ValueError, ZeroDivisionError):
        return 1.0 if c >= k else 0.0


def evaluate_g_eval(
    output_text: str,
    expected_patterns: List[str],
    prohibited_patterns: List[str],
    assertions: List[str]
) -> Tuple[float, List[str]]:
    """Evaluates G-Eval 3-part rubric: factual (0.3), format (0.3), constraint (0.4)."""
    failures: List[str] = []

    # 1. Factual / Expected Assertions (0.3 weight)
    expected_matched = 0
    for p in expected_patterns:
        if p in output_text or re.search(re.escape(p), output_text):
            expected_matched += 1
        else:
            failures.append(f"Missing expected pattern: '{p}'")
    factual_score = (expected_matched / len(expected_patterns)) if expected_patterns else 1.0

    # 2. Format Compliance & Custom Assertions (0.3 weight)
    assertion_matched = 0
    for a in assertions:
        # Simple heuristic assertion checking against keywords
        if any(w.lower() in output_text.lower() for w in a.split() if len(w) > 4):
            assertion_matched += 1
        else:
            failures.append(f"Failed assertion: '{a}'")
    format_score = (assertion_matched / len(assertions)) if assertions else 1.0

    # 3. Constraint Adherence / Prohibitions (0.4 weight)
    prohibited_avoided = 0
    for p in prohibited_patterns:
        if p not in output_text and not re.search(re.escape(p), output_text):
            prohibited_avoided += 1
        else:
            failures.append(f"Violated prohibited pattern: '{p}'")
    constraint_score = (prohibited_avoided / len(prohibited_patterns)) if prohibited_patterns else 1.0

    composite_score = round(
        (factual_score * 0.3) + (format_score * 0.3) + (constraint_score * 0.4),
        3
    )
    return composite_score, failures


class EvalRunner:
    def __init__(
        self,
        suite_path: str,
        baseline_path: Optional[str] = None,
        n_trials: int = 5,
        k_values: Optional[List[int]] = None,
        tolerance: float = 0.0
    ):
        self.suite_path = suite_path
        self.baseline_path = baseline_path
        self.n_trials = n_trials
        self.k_values = k_values or [1, 3, 5]
        self.tolerance = tolerance
        self.baseline_data: Dict[str, Any] = {}

        if baseline_path and os.path.exists(baseline_path):
            with open(baseline_path, "r", encoding="utf-8") as f:
                self.baseline_data = json.load(f)

    def run_suite(
        self,
        mock_dispatch_fn=None,
        self_check: bool = False,
        replay_path: Optional[str] = None
    ) -> Dict[str, Any]:
        if not mock_dispatch_fn and not self_check and not replay_path:
            raise RuntimeError("No executor configured. Specify --self-check or --replay.")

        replay_map: Dict[str, str] = {}
        if replay_path and os.path.exists(replay_path):
            with open(replay_path, "r", encoding="utf-8") as rf:
                raw_data = json.load(rf)
                if isinstance(raw_data, dict):
                    replay_map = raw_data
                elif isinstance(raw_data, list):
                    for item in raw_data:
                        if isinstance(item, dict) and "case_id" in item and "output" in item:
                            replay_map[item["case_id"]] = item["output"]

        with open(self.suite_path, "r", encoding="utf-8") as f:
            suite_def = json.load(f)

        suite_name = suite_def.get("test_suite", "anonymous-suite")
        test_cases = suite_def.get("test_cases", [])
        print(f"=== EVALS RUNNER STARTED: {suite_name} Cases: {len(test_cases)} ===")

        results: List[Dict[str, Any]] = []
        regressions: List[str] = []
        passed_cases = 0

        for case in test_cases:
            case_id = case.get("name", "unknown")
            desc = case.get("description", "")
            input_text = case.get("input", "")
            expected = case.get("expected_output_patterns", [])
            prohibited = case.get("prohibited_output_patterns", [])
            assertions = case.get("assertions", [])

            success_count = 0
            all_failures: List[str] = []
            durations: List[float] = []

            for i in range(1, self.n_trials + 1):
                start_t = time.time()
                if mock_dispatch_fn:
                    output = mock_dispatch_fn(input_text, case)
                elif replay_path:
                    output = replay_map.get(case_id, "")
                elif self_check:
                    # Synthetic response simulation based on pattern requirements
                    output = " ".join(expected)
                else:
                    output = ""
                duration_ms = (time.time() - start_t) * 1000.0
                durations.append(duration_ms)

                score, trial_failures = evaluate_g_eval(output, expected, prohibited, assertions)
                if score >= 0.85:
                    success_count += 1
                else:
                    all_failures.extend(trial_failures)

            pass_at_k: Dict[str, float] = {}
            for k in self.k_values:
                pass_at_k[f"pass@{k}"] = compute_pass_at_k(self.n_trials, success_count, k)

            p1 = pass_at_k.get("pass@1", 0.0)
            p3 = pass_at_k.get("pass@3", 0.0)
            p5 = pass_at_k.get("pass@5", 0.0)
            print(f"[PASS_AT_K_COMPUTED] Case: {case_id} Pass@1: {p1} Pass@3: {p3} Pass@5: {p5}")

            # Regression check
            case_passed = (success_count > 0) and (p1 >= 0.8)
            if self.baseline_data:
                baseline_cases = self.baseline_data.get("results", [])
                base_case = next((b for b in baseline_cases if b.get("case_id") == case_id), None)
                if base_case:
                    base_p1 = base_case.get("pass_at_k", {}).get("pass@1", 1.0)
                    if (base_p1 - p1) > self.tolerance:
                        reg_msg = f"Test case {case_id} degraded by {((base_p1 - p1) * 100):.1f}% against baseline"
                        regressions.append(reg_msg)
                        case_passed = False
                        all_failures.append(reg_msg)

            if case_passed:
                passed_cases += 1

            results.append({
                "suite_name": suite_name,
                "case_id": case_id,
                "description": desc,
                "runs": self.n_trials,
                "successes": success_count,
                "pass_at_k": pass_at_k,
                "passed": case_passed,
                "failure_reasons": list(set(all_failures)),
                "duration_ms": round(sum(durations) / len(durations), 2)
            })

        overall_pass_rate = round(passed_cases / len(test_cases), 3) if test_cases else 0.0
        summary = {
            "timestamp": time.time(),
            "total_suites": 1,
            "total_cases": len(test_cases),
            "passed_cases": passed_cases,
            "failed_cases": len(test_cases) - passed_cases,
            "overall_pass_rate": overall_pass_rate,
            "regressions": regressions,
            "results": results
        }

        if regressions or passed_cases < len(test_cases):
            print(f"=== EVALUATION SUITE FAILED: {len(regressions)} regressions detected ===")
            for r in regressions:
                print(f"REGRESSION_DETECTED: {r}")
        else:
            print(f"=== EVALUATION SUITE PASSED: {passed_cases}/{len(test_cases)} cases verified ===")

        return summary

    def export_junit_xml(self, summary: Dict[str, Any], output_file: str) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(output_file)), exist_ok=True)
        xml_lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<testsuites tests="{summary["total_cases"]}" failures="{summary["failed_cases"]}">',
            f'  <testsuite name="drupal-studio-evals" tests="{summary["total_cases"]}" failures="{summary["failed_cases"]}">'
        ]
        for r in summary["results"]:
            duration_sec = r.get("duration_ms", 0.0) / 1000.0
            xml_lines.append(f'    <testcase classname="{r["suite_name"]}" name="{r["case_id"]}" time="{duration_sec:.3f}">')
            if not r["passed"]:
                reasons = "; ".join(r.get("failure_reasons", ["Failed"]))
                xml_lines.append(f'      <failure message="{reasons}"/>')
            xml_lines.append('    </testcase>')
        xml_lines.extend(['  </testsuite>', '</testsuites>'])
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("\n".join(xml_lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Automated Eval Runner with Unbiased Pass@k")
    parser.add_argument("--suite", required=True, help="Path to evals.json suite")
    parser.add_argument("--baseline", help="Path to evals_baseline.json")
    parser.add_argument("--trials", type=int, default=5, help="Number of trials per test case (default: 5)")
    parser.add_argument("--output-dir", default=".agents/data/eval_reports", help="Directory for output summaries")
    parser.add_argument("--self-check", action="store_true", help="Run with synthetic self-check simulation")
    parser.add_argument("--replay", help="Path to recorded transcripts JSON file")
    args = parser.parse_args()

    if not args.self_check and not args.replay:
        sys.stderr.write("Error: no executor configured. Use --self-check for simulation or --replay to test transcripts.\n")
        sys.exit(1)

    runner = EvalRunner(
        suite_path=args.suite,
        baseline_path=args.baseline,
        n_trials=args.trials
    )
    summary = runner.run_suite(self_check=args.self_check, replay_path=args.replay)

    os.makedirs(args.output_dir, exist_ok=True)
    summary_path = os.path.join(args.output_dir, "summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=True)
        f.write("\n")

    junit_path = os.path.join(args.output_dir, "junit.xml")
    runner.export_junit_xml(summary, junit_path)

    if summary["failed_cases"] > 0 or summary.get("regressions"):
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()