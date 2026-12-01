#!/usr/bin/env python3
"""OpenTelemetry GenAI Telemetry Collector and DAG Error Heatmap Reporter.

Conforms to OpenTelemetry GenAI semantic conventions:
- gen_ai.system
- gen_ai.request.model
- gen_ai.usage.prompt_tokens
- gen_ai.usage.completion_tokens
- gen_ai.usage.total_tokens
- dag.stage
- agent.role
- agent.archetype
"""

import argparse
import json
import math
import os
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


CANONICAL_STAGES = [
    "sanitize_ground",
    "model_scope",
    "specify_contract",
    "synthesize_assemble",
    "adversarial_audit",
    "compile_persist"
]

ERROR_CATEGORIES = [
    "SCHEMA_VIOLATION",
    "TAG_SYNTAX_ERROR",
    "HALLUCINATION",
    "TIMEOUT",
    "CIRCUIT_TRIP",
    "ASSERTION_FAILURE",
    "UNKNOWN_ERROR"
]


@dataclass
class GenAISpan:
    trace_id: str
    span_id: str
    name: str
    stage: str
    role: str
    archetype: str
    model: str
    start_time: float
    end_time: Optional[float] = None
    duration_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    verdict: str = "PENDING"
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    parent_span_id: Optional[str] = None
    attributes: Dict[str, Any] = field(default_factory=dict)

    def close(
        self,
        prompt_tokens: int,
        completion_tokens: int,
        verdict: str,
        error_type: Optional[str] = None,
        error_message: Optional[str] = None
    ) -> None:
        self.end_time = time.time()
        self.duration_ms = max(0.0, (self.end_time - self.start_time) * 1000.0)
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.total_tokens = prompt_tokens + completion_tokens
        self.verdict = verdict
        self.error_type = error_type
        self.error_message = error_message


def calculate_percentiles(durations: List[float]) -> Dict[str, float]:
    if not durations:
        return {"p50": 0.0, "p95": 0.0, "p99": 0.0, "mean": 0.0}
    sorted_d = sorted(durations)
    n = len(sorted_d)

    def get_pct(p: float) -> float:
        idx = max(0, math.ceil(p * n) - 1)
        return round(sorted_d[idx], 2)

    return {
        "p50": get_pct(0.50),
        "p95": get_pct(0.95),
        "p99": get_pct(0.99),
        "mean": round(sum(sorted_d) / n, 2)
    }


def derive_system(model: str, system: Optional[str] = None) -> str:
    """Derive gen_ai.system provider from model name or explicit override."""
    if system:
        return system
    m = model.lower()
    if any(k in m for k in ["claude", "opus", "sonnet", "haiku", "anthropic"]):
        return "anthropic"
    if any(k in m for k in ["gpt", "o1", "o3", "openai"]):
        return "openai"
    if "gemini" in m:
        return "gemini"
    return "anthropic"


class GenAISpanCollector:
    def __init__(self, trace_id: Optional[str] = None, default_system: Optional[str] = None):
        self.trace_id = trace_id or f"trace_{uuid.uuid4().hex[:16]}"
        self.default_system = default_system
        self.spans: List[GenAISpan] = []
        self.active_spans: Dict[str, GenAISpan] = {}

    def start_span(
        self,
        name: str,
        stage: str,
        role: str,
        archetype: str,
        model: str,
        parent_span_id: Optional[str] = None,
        attributes: Optional[Dict[str, Any]] = None,
        system: Optional[str] = None
    ) -> GenAISpan:
        span_id = f"span_{uuid.uuid4().hex[:12]}"
        span_attrs = attributes.copy() if attributes else {}
        span_attrs.setdefault("gen_ai.system", derive_system(model, system or self.default_system))
        span_attrs.setdefault("gen_ai.request.model", model)
        span_attrs.setdefault("agent.role", role)
        span_attrs.setdefault("agent.archetype", archetype)
        span_attrs.setdefault("dag.stage", stage)

        span = GenAISpan(
            trace_id=self.trace_id,
            span_id=span_id,
            parent_span_id=parent_span_id,
            name=name,
            stage=stage,
            role=role,
            archetype=archetype,
            model=model,
            start_time=time.time(),
            attributes=span_attrs
        )
        self.active_spans[span_id] = span
        sys.stderr.write(
            f"[OTEL_SPAN_OPEN] Trace: {self.trace_id} Span: {span_id} Stage: {stage} "
            f"Role: {role} Model: {model}\n"
        )
        return span

    def finish_span(
        self,
        span_id: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        verdict: str = "PASS",
        error_type: Optional[str] = None,
        error_message: Optional[str] = None
    ) -> Optional[GenAISpan]:
        span = self.active_spans.pop(span_id, None)
        if not span:
            return None
        span.close(prompt_tokens, completion_tokens, verdict, error_type, error_message)
        self.spans.append(span)
        sys.stderr.write(
            f"[OTEL_SPAN_CLOSE] Span: {span_id} Duration: {span.duration_ms:.1f}ms "
            f"Tokens: {span.total_tokens} Verdict: {span.verdict}\n"
        )
        return span

    def generate_heatmap_report(self) -> Dict[str, Any]:
        stages_data: Dict[str, Any] = {}
        error_heatmap: Dict[str, Dict[str, int]] = {}

        for stage in CANONICAL_STAGES:
            stage_spans = [s for s in self.spans if s.stage == stage]
            durations = [s.duration_ms for s in stage_spans]
            prompt_toks = [s.prompt_tokens for s in stage_spans]
            comp_toks = [s.completion_tokens for s in stage_spans]
            total_toks = sum(s.total_tokens for s in stage_spans)

            pcts = calculate_percentiles(durations)
            errors: Dict[str, int] = {cat: 0 for cat in ERROR_CATEGORIES}
            for s in stage_spans:
                if s.verdict == "FAIL" and s.error_type:
                    errors[s.error_type] = errors.get(s.error_type, 0) + 1

            error_heatmap[stage] = errors

            stages_data[stage] = {
                "executions": len(stage_spans),
                "latency_percentiles_ms": pcts,
                "avg_prompt_tokens": round(sum(prompt_toks) / len(prompt_toks), 1) if prompt_toks else 0.0,
                "avg_completion_tokens": round(sum(comp_toks) / len(comp_toks), 1) if comp_toks else 0.0,
                "total_tokens": total_toks,
                "errors": errors
            }

        return {
            "total_spans": len(self.spans),
            "stages": stages_data,
            "error_heatmap": error_heatmap
        }

    def render_ascii_heatmap(self) -> str:
        report = self.generate_heatmap_report()
        lines: List[str] = [
            "=== DAG Execution Latency & Error Heatmap ===",
            f"{'Stage':<22} | {'p50 (ms)':<9} | {'p95 (ms)':<9} | {'Tokens':<8} | {'Errors (by Category)':<30}",
            "-" * 84
        ]
        for stage in CANONICAL_STAGES:
            data = report["stages"].get(stage, {})
            pcts = data.get("latency_percentiles_ms", {})
            p50 = f"{pcts.get('p50', 0.0):.1f}"
            p95 = f"{pcts.get('p95', 0.0):.1f}"
            tokens = str(data.get("total_tokens", 0))
            errors = data.get("errors", {})
            active_errors = [f"{k}:{v}" for k, v in errors.items() if v > 0]
            err_str = ", ".join(active_errors) if active_errors else "None"
            lines.append(f"{stage:<22} | {p50:<9} | {p95:<9} | {tokens:<8} | {err_str:<30}")

        lines.append("-" * 84)
        return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="GenAI Telemetry Collector and Heatmap Reporter")
    parser.add_argument("--spans-file", help="Path to input spans JSON file")
    parser.add_argument("--output-report", help="Path to save heatmap JSON report")
    parser.add_argument("--print-heatmap", action="store_true", help="Print ASCII heatmap to stdout")
    parser.add_argument("--heatmap", action="store_true", help="Alias for printing ASCII heatmap")
    parser.add_argument("--collect", action="store_true", help="Execute trace collection step")
    parser.add_argument("--system", help="Override provider name (e.g. anthropic, openai, gemini)")
    args = parser.parse_args()

    collector = GenAISpanCollector(default_system=args.system)
    if args.spans_file and os.path.exists(args.spans_file):
        with open(args.spans_file, "r", encoding="utf-8") as f:
            raw_spans = json.load(f)
        for s in raw_spans:
            span = GenAISpan(**s)
            collector.spans.append(span)

    if args.print_heatmap or args.heatmap:
        print(collector.render_ascii_heatmap())

    if args.output_report:
        report = collector.generate_heatmap_report()
        os.makedirs(os.path.dirname(os.path.abspath(args.output_report)), exist_ok=True)
        with open(args.output_report, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=True)
            f.write("\n")
        print(f"Heatmap report saved to: {args.output_report}")
    elif args.collect and not (args.print_heatmap or args.heatmap):
        print(f"Collected telemetry spans. Total spans: {len(collector.spans)}")


if __name__ == "__main__":
    main()