"""
OpenTelemetry GenAI Semantic Conventions & Langfuse Telemetry Tracer.
Instruments multi-agent DAG pipelines, propagates trace context across
Semantic Blackboard pointers, and collects stage-level performance metrics.
"""

import json
import os
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class GenAISpan:
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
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
    attributes: Dict[str, Any] = field(default_factory=dict)

    def close(self, verdict: str = "PASS", error_type: Optional[str] = None, error_message: Optional[str] = None):
        self.end_time = time.time()
        self.duration_ms = (self.end_time - self.start_time) * 1000.0
        self.verdict = verdict
        self.error_type = error_type
        self.error_message = error_message
        self.total_tokens = self.prompt_tokens + self.completion_tokens


class DAGTracer:
    """
    Tracing engine integrating OpenTelemetry GenAI semantics and Langfuse metadata.
    """

    def __init__(self, service_name: str = "agent-factory", output_dir: str = "telemetry_logs"):
        self.service_name = service_name
        self.output_dir = output_dir
        self.active_spans: Dict[str, GenAISpan] = {}
        self.completed_spans: List[GenAISpan] = []
        os.makedirs(self.output_dir, exist_ok=True)

    def start_trace(self, task_id: str, caller_role: str = "factory-conductor") -> str:
        trace_id = f"trace_{uuid.uuid4().hex[:16]}"
        return trace_id

    def start_stage_span(
        self,
        trace_id: str,
        stage: str,
        role: str,
        archetype: str,
        model: str,
        parent_span_id: Optional[str] = None,
        attributes: Optional[Dict[str, Any]] = None
    ) -> GenAISpan:
        span_id = f"span_{uuid.uuid4().hex[:12]}"
        span_attrs = {
            "gen_ai.system": "anthropic" if "claude" in model else ("openai" if "gpt" in model else "gemini"),
            "gen_ai.request.model": model,
            "agent.role": role,
            "agent.archetype": archetype,
            "dag.stage": stage,
        }
        if attributes:
            span_attrs.update(attributes)

        span = GenAISpan(
            trace_id=trace_id,
            span_id=span_id,
            parent_span_id=parent_span_id,
            name=f"{stage}:{role}",
            stage=stage,
            role=role,
            archetype=archetype,
            model=model,
            start_time=time.time(),
            attributes=span_attrs
        )
        self.active_spans[span_id] = span
        return span

    def inject_context(self, dispatch_payload: Dict[str, Any], span: GenAISpan) -> Dict[str, Any]:
        """
        Injects OpenTelemetry trace context into the Semantic Blackboard pointer dispatch.
        """
        payload = dict(dispatch_payload)
        payload["trace_context"] = {
            "trace_id": span.trace_id,
            "span_id": span.span_id,
            "parent_span_id": span.parent_span_id,
            "service_name": self.service_name
        }
        return payload

    def record_token_usage(self, span_id: str, prompt_tokens: int, completion_tokens: int):
        if span_id in self.active_spans:
            span = self.active_spans[span_id]
            span.prompt_tokens += prompt_tokens
            span.completion_tokens += completion_tokens
            span.total_tokens = span.prompt_tokens + span.completion_tokens
            span.attributes["gen_ai.usage.prompt_tokens"] = span.prompt_tokens
            span.attributes["gen_ai.usage.completion_tokens"] = span.completion_tokens
            span.attributes["gen_ai.usage.total_tokens"] = span.total_tokens

    def end_stage_span(
        self,
        span_id: str,
        verdict: str = "PASS",
        error_type: Optional[str] = None,
        error_message: Optional[str] = None
    ) -> Optional[GenAISpan]:
        if span_id not in self.active_spans:
            return None
        span = self.active_spans.pop(span_id)
        span.close(verdict=verdict, error_type=error_type, error_message=error_message)
        self.completed_spans.append(span)
        self._export_span_to_jsonl(span)
        return span

    def _export_span_to_jsonl(self, span: GenAISpan):
        log_file = os.path.join(self.output_dir, f"trace_{span.trace_id}.jsonl")
        span_data = asdict(span)
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(span_data) + "\n")

    def export_langfuse_payload(self, trace_id: str) -> Dict[str, Any]:
        """
        Formats completed spans into Langfuse API-compatible trace/span payload.
        """
        spans = [s for s in self.completed_spans if s.trace_id == trace_id]
        return {
            "id": trace_id,
            "name": f"DAG Execution {trace_id}",
            "spans": [
                {
                    "id": s.span_id,
                    "parentId": s.parent_span_id,
                    "name": s.name,
                    "startTime": s.start_time,
                    "endTime": s.end_time,
                    "model": s.model,
                    "usage": {
                        "promptTokens": s.prompt_tokens,
                        "completionTokens": s.completion_tokens,
                        "totalTokens": s.total_tokens
                    },
                    "metadata": s.attributes,
                    "level": "ERROR" if s.verdict == "FAIL" else "DEFAULT",
                    "statusMessage": s.error_message or s.verdict
                }
                for s in spans
            ]
        }
