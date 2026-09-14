"""
DAG Stage Error Heatmaps and Latency Percentiles Collector.
Aggregates OpenTelemetry spans across DAG execution lifecycles to produce
stage-by-stage token metrics, latency distributions (p50/p95/p99), and error heatmaps.
"""

import json
import math
import os
import glob
from collections import defaultdict
from typing import Any, Dict, List, Optional
from .tracer import GenAISpan


CANONICAL_STAGES = [
    "sanitize_ground",
    "model_scope",
    "specify_contract",
    "synthesize_assemble",
    "adversarial_audit",
    "compile_persist"
]

CANONICAL_ERRORS = [
    "SCHEMA_VIOLATION",
    "TAG_SYNTAX_ERROR",
    "HALLUCINATION",
    "TIMEOUT",
    "CIRCUIT_TRIP",
    "ASSERTION_FAILURE",
    "UNKNOWN_ERROR"
]


class DAGHeatmapCollector:
    def __init__(self):
        self.stage_durations: Dict[str, List[float]] = defaultdict(list)
        self.stage_prompt_tokens: Dict[str, List[int]] = defaultdict(list)
        self.stage_completion_tokens: Dict[str, List[int]] = defaultdict(list)
        self.error_matrix: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.total_executions = 0

    def ingest_spans(self, spans: List[GenAISpan]):
        for s in spans:
            self.total_executions += 1
            stage = s.stage
            self.stage_durations[stage].append(s.duration_ms)
            self.stage_prompt_tokens[stage].append(s.prompt_tokens)
            self.stage_completion_tokens[stage].append(s.completion_tokens)

            if s.verdict == "FAIL" or s.error_type:
                err_type = s.error_type or "UNKNOWN_ERROR"
                self.error_matrix[stage][err_type] += 1

    def ingest_jsonl(self, telemetry_dir: str = "telemetry_logs") -> int:
        """Load persisted spans from the local JSONL trace repository."""
        loaded = 0
        pattern = os.path.join(telemetry_dir, "trace_*.jsonl")
        for path in sorted(glob.glob(pattern)):
            with open(path, "r", encoding="utf-8") as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    data = json.loads(line)
                    self.ingest_spans([GenAISpan(**data)])
                    loaded += 1
        return loaded

    def compute_percentiles(self, values: List[float]) -> Dict[str, float]:
        if not values:
            return {"p50": 0.0, "p95": 0.0, "p99": 0.0, "mean": 0.0}
        s = sorted(values)
        n = len(s)
        def idx(p):
            return max(0, min(n - 1, math.ceil(p * n) - 1))
        return {
            "p50": s[idx(0.50)],
            "p95": s[idx(0.95)],
            "p99": s[idx(0.99)],
            "mean": sum(s) / n
        }

    def generate_report(self) -> Dict[str, Any]:
        stages_data = {}
        for stage in CANONICAL_STAGES:
            durs = self.stage_durations.get(stage, [])
            p_tokens = self.stage_prompt_tokens.get(stage, [])
            c_tokens = self.stage_completion_tokens.get(stage, [])
            stages_data[stage] = {
                "executions": len(durs),
                "latency_percentiles_ms": self.compute_percentiles(durs),
                "avg_prompt_tokens": (sum(p_tokens) / len(p_tokens)) if p_tokens else 0.0,
                "avg_completion_tokens": (sum(c_tokens) / len(c_tokens)) if c_tokens else 0.0,
                "total_tokens": sum(p_tokens) + sum(c_tokens),
                "errors": dict(self.error_matrix.get(stage, {}))
            }

        return {
            "total_spans": self.total_executions,
            "stages": stages_data,
            "error_heatmap": {stage: dict(self.error_matrix.get(stage, {})) for stage in CANONICAL_STAGES}
        }

    def render_ascii_heatmap(self) -> str:
        report = self.generate_report()
        lines = []
        lines.append("=== DAG Execution Latency & Error Heatmap ===")
        header = f"{'Stage':<22} | {'p50 (ms)':<9} | {'p95 (ms)':<9} | {'Tokens':<8} | Errors (by Category)"
        lines.append(header)
        lines.append("-" * len(header) + "-----------------------------")

        for stage in CANONICAL_STAGES:
            st_info = report["stages"][stage]
            lat = st_info["latency_percentiles_ms"]
            p50 = f"{lat['p50']:.1f}"
            p95 = f"{lat['p95']:.1f}"
            tok = str(st_info["total_tokens"])
            errs = ", ".join([f"{k}:{v}" for k, v in st_info["errors"].items()]) or "0"
            lines.append(f"{stage:<22} | {p50:<9} | {p95:<9} | {tok:<8} | {errs}")

        return "\n".join(lines)

    def export_json(self, output_path: str) -> Dict[str, Any]:
        """Persist the machine-readable heatmap report and return it."""
        report = self.generate_report()
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, ensure_ascii=True)
        return report
