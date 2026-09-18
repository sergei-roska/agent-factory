"""OpenTelemetry-compatible tracing for multi-agent DAG pipelines.

The implementation uses the OTLP/HTTP JSON wire format directly, so the
local runtime has no mandatory third-party dependency. It can also emit
Langfuse observations and Phoenix OTLP data when the corresponding
environment variables are configured.
"""

import base64
import json
import os
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


def _any_value(value: Any) -> Dict[str, Any]:
    if isinstance(value, bool):
        return {"boolValue": value}
    if isinstance(value, int):
        return {"intValue": str(value)}
    if isinstance(value, float):
        return {"doubleValue": value}
    return {"stringValue": str(value)}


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

    def close(self, verdict: str = "PASS", error_type: Optional[str] = None,
              error_message: Optional[str] = None) -> None:
        self.end_time = time.time()
        self.duration_ms = max(0.0, (self.end_time - self.start_time) * 1000.0)
        self.verdict = verdict
        self.error_type = error_type
        self.error_message = error_message
        self.total_tokens = self.prompt_tokens + self.completion_tokens
        self.attributes.update({
            "gen_ai.usage.prompt_tokens": self.prompt_tokens,
            "gen_ai.usage.completion_tokens": self.completion_tokens,
            "gen_ai.usage.total_tokens": self.total_tokens,
        })
        if error_type:
            self.attributes["error.type"] = error_type
        if error_message:
            self.attributes["error.message"] = error_message


class DAGTracer:
    """Collect, persist, and optionally export GenAI semantic spans."""

    def __init__(self, service_name: str = "agent-factory", output_dir: str = "telemetry_logs",
                 export_on_end: bool = False, export_timeout: float = 5.0,
                 fail_on_export: bool = False):
        self.service_name = service_name
        self.output_dir = output_dir
        self.export_on_end = export_on_end
        self.export_timeout = export_timeout
        self.fail_on_export = fail_on_export
        self.active_spans: Dict[str, GenAISpan] = {}
        self.completed_spans: List[GenAISpan] = []
        os.makedirs(self.output_dir, exist_ok=True)

    def start_trace(self, task_id: str, caller_role: str = "factory-conductor") -> str:
        return f"trace_{uuid.uuid4().hex}"

    def start_stage_span(self, trace_id: str, stage: str, role: str, archetype: str,
                         model: str, parent_span_id: Optional[str] = None,
                         attributes: Optional[Dict[str, Any]] = None) -> GenAISpan:
        span_id = f"span_{uuid.uuid4().hex[:16]}"
        system = "anthropic" if "claude" in model.lower() else "openai" if "gpt" in model.lower() else "gemini" if "gemini" in model.lower() else "unknown"
        span_attrs = {
            "gen_ai.system": system,
            "gen_ai.request.model": model,
            "gen_ai.operation.name": "invoke_agent",
            "agent.role": role,
            "agent.archetype": archetype,
            "dag.stage": stage,
            "service.name": self.service_name,
        }
        if attributes:
            span_attrs.update(attributes)
        span = GenAISpan(trace_id, span_id, parent_span_id, f"{stage}:{role}", stage,
                         role, archetype, model, time.time(), attributes=span_attrs)
        self.active_spans[span_id] = span
        return span

    def start_micro_worker_span(self, trace_id: str, parent_stage_span_id: str,
                                worker_name: str, worker_role: str,
                                model: str = "fast",
                                attributes: Optional[Dict[str, Any]] = None) -> GenAISpan:
        """Spawn an internal child span for an on-the-fly micro-worker under a stage span."""
        span_id = f"span_{uuid.uuid4().hex[:16]}"
        system = "anthropic" if "claude" in model.lower() else "openai" if "gpt" in model.lower() else "gemini" if "gemini" in model.lower() else "unknown"
        span_attrs = {
            "gen_ai.system": system,
            "gen_ai.request.model": model,
            "gen_ai.operation.name": "invoke_micro_worker",
            "agent.role": worker_role,
            "agent.archetype": "micro_worker",
            "dag.stage": "synthesize_assemble",
            "worker.name": worker_name,
            "span.kind": "internal",
            "service.name": self.service_name,
        }
        if attributes:
            span_attrs.update(attributes)
        span = GenAISpan(trace_id, span_id, parent_stage_span_id, f"worker:{worker_name}",
                         "synthesize_assemble", worker_role, "micro_worker", model, time.time(),
                         attributes=span_attrs)
        self.active_spans[span_id] = span
        return span

    def inject_context(self, dispatch_payload: Dict[str, Any], span: GenAISpan) -> Dict[str, Any]:
        """Inject custom Blackboard context and a W3C traceparent header."""
        payload = dict(dispatch_payload)
        trace_hex = span.trace_id.removeprefix("trace_").ljust(32, "0")[:32]
        parent_hex = span.span_id.removeprefix("span_").ljust(16, "0")[:16]
        payload["trace_context"] = {
            "trace_id": span.trace_id,
            "span_id": span.span_id,
            "parent_span_id": span.parent_span_id,
            "traceparent": f"00-{trace_hex}-{parent_hex}-01",
            "service_name": self.service_name,
        }
        return payload

    def record_token_usage(self, span_id: str, prompt_tokens: int, completion_tokens: int) -> None:
        span = self.active_spans.get(span_id)
        if not span:
            return
        span.prompt_tokens += max(0, prompt_tokens)
        span.completion_tokens += max(0, completion_tokens)
        span.total_tokens = span.prompt_tokens + span.completion_tokens
        span.attributes.update({
            "gen_ai.usage.prompt_tokens": span.prompt_tokens,
            "gen_ai.usage.completion_tokens": span.completion_tokens,
            "gen_ai.usage.total_tokens": span.total_tokens,
        })

    def end_stage_span(self, span_id: str, verdict: str = "PASS",
                       error_type: Optional[str] = None,
                       error_message: Optional[str] = None) -> Optional[GenAISpan]:
        span = self.active_spans.pop(span_id, None)
        if not span:
            return None
        span.close(verdict, error_type, error_message)
        self.completed_spans.append(span)
        self._export_span_to_jsonl(span)
        if self.export_on_end:
            self.export_backends(span.trace_id)
        return span

    def end_micro_worker_span(self, span_id: str, verdict: str = "PASS",
                              error_type: Optional[str] = None,
                              error_message: Optional[str] = None) -> Optional[GenAISpan]:
        """Close a micro-worker child span."""
        return self.end_stage_span(span_id, verdict, error_type, error_message)

    def _export_span_to_jsonl(self, span: GenAISpan) -> None:
        path = os.path.join(self.output_dir, f"trace_{span.trace_id}.jsonl")
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(asdict(span), ensure_ascii=True) + "\n")

    def _otlp_payload(self, trace_id: str) -> Dict[str, Any]:
        spans = [span for span in self.completed_spans if span.trace_id == trace_id]
        otel_spans = []
        for span in spans:
            attrs = [{"key": key, "value": _any_value(value)} for key, value in span.attributes.items()]
            attrs.extend([
                {"key": "gen_ai.response.finish_reasons", "value": _any_value(span.verdict)},
                {"key": "gen_ai.usage.total_tokens", "value": _any_value(span.total_tokens)},
            ])
            otel_spans.append({
                "traceId": span.trace_id.removeprefix("trace_").ljust(32, "0")[:32],
                "spanId": span.span_id.removeprefix("span_").ljust(16, "0")[:16],
                "parentSpanId": (span.parent_span_id or "").removeprefix("span_").ljust(16, "0")[:16],
                "name": span.name,
                "kind":  INTERNAL_SPAN_KIND,
                "startTimeUnixNano": str(int(span.start_time * 1_000_000_000)),
                "endTimeUnixNano": str(int((span.end_time or time.time()) * 1_000_000_000)),
                "attributes": attrs,
                "status": {"code": 2 if span.verdict == "FAIL" else 1,
                            "message": span.error_message or span.verdict},
            })
        return {"resourceSpans": [{"resource": {"attributes": [
            {"key": "service.name", "value": _any_value(self.service_name)}
        ]}, "scopeSpans": [{"scope": {"name": "agent-factory.telemetry"}, "spans": otel_spans}]}]}

    def export_otlp_http(self, trace_id: str, endpoint: Optional[str] = None) -> bool:
        endpoint = endpoint or os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT") or os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
        if not endpoint:
            return False
        if endpoint.rstrip("/").endswith("/v1/traces") is False:
            endpoint = endpoint.rstrip("/") + "/v1/traces"
        return self._post_json(endpoint, self._otlp_payload(trace_id), {})

    def export_langfuse_payload(self, trace_id: str) -> Dict[str, Any]:
        spans = [span for span in self.completed_spans if span.trace_id == trace_id]
        return {"id": trace_id, "name": f"DAG Execution {trace_id}", "spans": [
            {"id": span.span_id, "parentId": span.parent_span_id, "name": span.name,
             "startTime": span.start_time, "endTime": span.end_time, "model": span.model,
             "usage": {"promptTokens": span.prompt_tokens, "completionTokens": span.completion_tokens,
                       "totalTokens": span.total_tokens}, "metadata": span.attributes,
             "level": "ERROR" if span.verdict == "FAIL" else "DEFAULT",
             "statusMessage": span.error_message or span.verdict}
            for span in spans]}

    def export_langfuse(self, trace_id: str) -> bool:
        host = os.getenv("LANGFUSE_HOST")
        public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
        secret_key = os.getenv("LANGFUSE_SECRET_KEY")
        if not (host and public_key and secret_key):
            return False
        token = base64.b64encode(f"{public_key}:{secret_key}".encode("ascii")).decode("ascii")
        return self._post_json(host.rstrip("/") + "/api/public/ingestion",
                               {"batch": [{"type": "trace-create", "body": self.export_langfuse_payload(trace_id)}]},
                               {"Authorization": f"Basic {token}"})

    def export_phoenix(self, trace_id: str) -> bool:
        """Send spans to an Arize Phoenix OTLP HTTP collector."""
        endpoint = os.getenv("PHOENIX_COLLECTOR_ENDPOINT") or os.getenv("PHOENIX_ENDPOINT")
        if not endpoint:
            return False
        return self.export_otlp_http(trace_id, endpoint)

    def export_backends(self, trace_id: str) -> Dict[str, bool]:
        results = {
            "otlp": self.export_otlp_http(trace_id),
            "langfuse": self.export_langfuse(trace_id),
            "phoenix": self.export_phoenix(trace_id),
        }
        return results

    def _post_json(self, endpoint: str, payload: Dict[str, Any], headers: Dict[str, str]) -> bool:
        request = urllib.request.Request(endpoint, data=json.dumps(payload).encode("utf-8"),
                                         headers={"Content-Type": "application/json", **headers}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=self.export_timeout) as response:
                return 200 <= response.status < 300
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            if self.fail_on_export:
                raise RuntimeError(f"telemetry export failed: {error}") from error
            return False


INTERNAL_SPAN_KIND = 1
