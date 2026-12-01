#!/usr/bin/env python3
"""Unified CLI Entrypoint for Drupal Studio AgentOps / LLMOps Closed Loop."""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eval_runner import EvalRunner
from prompt_optimizer import PromptOptimizer
from telemetry_collector import GenAISpan, GenAISpanCollector


def run_eval(args: argparse.Namespace) -> int:
    if not args.self_check and not args.replay:
        sys.stderr.write("Error: no executor configured. Use --self-check for simulation or --replay to test transcripts.\n")
        return 1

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
        return 1
    return 0


def run_trace(args: argparse.Namespace) -> int:
    collector = GenAISpanCollector(default_system=args.system)
    if args.spans_file and os.path.exists(args.spans_file):
        with open(args.spans_file, "r", encoding="utf-8") as f:
            raw_spans = json.load(f)
        for s in raw_spans:
            collector.spans.append(GenAISpan(**s))

    if args.output_report:
        report = collector.generate_heatmap_report()
        os.makedirs(os.path.dirname(os.path.abspath(args.output_report)), exist_ok=True)
        with open(args.output_report, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=True)
            f.write("\n")
        print(f"Telemetry report saved to: {args.output_report}")
    else:
        print(f"Collected telemetry spans. Total spans: {len(collector.spans)}")
    return 0


def run_heatmap(args: argparse.Namespace) -> int:
    collector = GenAISpanCollector()
    if args.spans_file and os.path.exists(args.spans_file):
        with open(args.spans_file, "r", encoding="utf-8") as f:
            raw_spans = json.load(f)
        for s in raw_spans:
            collector.spans.append(GenAISpan(**s))

    print(collector.render_ascii_heatmap())

    if args.output_report:
        report = collector.generate_heatmap_report()
        os.makedirs(os.path.dirname(os.path.abspath(args.output_report)), exist_ok=True)
        with open(args.output_report, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=True)
            f.write("\n")
        print(f"Heatmap report saved to: {args.output_report}")
    return 0


def run_optimize(args: argparse.Namespace) -> int:
    optimizer = PromptOptimizer(
        target_agent=args.agent,
        target_prompt_path=args.prompt,
        eval_suite_path=args.suite,
        baseline_path=args.baseline,
        candidate_dir=args.candidate_dir
    )
    success = optimizer.run_zero_regression_optimization()
    return 0 if success else 1


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="eval_ops_cli.py",
        description="Unified CLI Entrypoint for Drupal Studio Evaluation and Telemetry Operations"
    )
    subparsers = parser.add_subparsers(dest="subcommand", required=True, help="Subcommand to execute")

    # eval
    eval_parser = subparsers.add_parser("eval", help="Execute automated evals suite with Pass@k")
    eval_parser.add_argument("--suite", required=True, help="Path to evals.json suite")
    eval_parser.add_argument("--baseline", help="Path to evals_baseline.json")
    eval_parser.add_argument("--trials", type=int, default=5, help="Number of trials per test case (default: 5)")
    eval_parser.add_argument("--output-dir", default=".agents/data/eval_reports", help="Directory for output summaries")
    eval_parser.add_argument("--self-check", action="store_true", help="Run with synthetic self-check simulation")
    eval_parser.add_argument("--replay", help="Path to recorded transcripts JSON file")

    # trace
    trace_parser = subparsers.add_parser("trace", help="Collect and aggregate OpenTelemetry GenAI execution spans")
    trace_parser.add_argument("--spans-file", help="Path to input spans JSON file")
    trace_parser.add_argument("--output-report", help="Path to save trace report JSON")
    trace_parser.add_argument("--system", help="Provider override (e.g. anthropic, openai, gemini)")
    trace_parser.add_argument("--collect", action="store_true", help="Execute trace collection step")

    # heatmap
    heatmap_parser = subparsers.add_parser("heatmap", help="Generate and render DAG error heatmap")
    heatmap_parser.add_argument("--spans-file", help="Path to input spans JSON file")
    heatmap_parser.add_argument("--output-report", help="Path to save heatmap JSON report")
    heatmap_parser.add_argument("--print-heatmap", action="store_true", help="Print ASCII heatmap to stdout")

    # optimize
    opt_parser = subparsers.add_parser("optimize", help="Run prompt optimization with zero-regression rollback gating")
    opt_parser.add_argument("--agent", required=True, help="Target agent role name")
    opt_parser.add_argument("--prompt", required=True, help="Path to canonical prompt file")
    opt_parser.add_argument("--suite", required=True, help="Path to evals.json suite")
    opt_parser.add_argument("--baseline", help="Path to evals_baseline.json")
    opt_parser.add_argument("--candidate-dir", default="evals/candidates", help="Directory for candidate outputs")
    opt_parser.add_argument("--algorithm", choices=["BootstrapFewShot", "MIPROv2", "All"], default="All")
    opt_parser.add_argument("--optimize", action="store_true", help="Execute optimization step")

    args = parser.parse_args()

    handlers = {
        "eval": run_eval,
        "trace": run_trace,
        "heatmap": run_heatmap,
        "optimize": run_optimize
    }

    handler = handlers.get(args.subcommand)
    if not handler:
        sys.stderr.write(f"Unknown subcommand: {args.subcommand}\n")
        sys.exit(2)

    exit_code = handler(args)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
