#!/usr/bin/env python3
"""
Dynamic Prompt Optimizer for Agent Factory.
Extracts execution trajectories from telemetry logs, grades them with G-Eval rubrics,
applies DSPy MIPROv2 instruction proposal and BootstrapFewShot exemplar compilation,
and enforces zero-regression quality gating with automated rollback.
"""

import argparse
import glob
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass
class Trajectory:
    trace_id: str
    span_id: str
    stage: str
    role: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    duration_ms: float
    verdict: str
    error_type: Optional[str]
    error_message: Optional[str]
    raw_span: Dict[str, Any]


@dataclass
class GEvalScore:
    factual_accuracy: float
    format_compliance: float
    constraint_adherence: float
    composite_score: float
    reasoning: str


class PromptOptimizer:
    def __init__(
        self,
        target_prompt_path: str,
        telemetry_dir: str = "telemetry_logs",
        baseline_path: str = "evals_baseline.json",
        max_demos: int = 4,
        max_regression: float = 0.0,
        judge: Optional[Callable[..., Any]] = None,
        proposer: Optional[Callable[..., Any]] = None,
        eval_catalogs: Optional[List[str]] = None,
        eval_executor: Optional[str] = None,
        use_dspy: bool = False,
    ):
        self.target_prompt_path = os.path.abspath(target_prompt_path)
        self.checkpoint_path = f"{self.target_prompt_path}.checkpoint"
        self.telemetry_dir = os.path.abspath(telemetry_dir)
        self.baseline_path = os.path.abspath(baseline_path)
        self.max_demos = max_demos
        self.max_regression = max_regression
        self.judge = judge
        self.proposer = proposer
        self.eval_catalogs = eval_catalogs or [".agents", ".claude", ".codex"]
        self.eval_executor = eval_executor
        self.use_dspy = use_dspy

    def load_trajectories(self, role_filter: Optional[str] = None) -> List[Trajectory]:
        trajectories = []
        if not os.path.exists(self.telemetry_dir):
            return trajectories

        pattern = os.path.join(self.telemetry_dir, "trace_*.jsonl")
        for log_file in glob.glob(pattern):
            try:
                with open(log_file, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        data = json.loads(line)
                        role = data.get("role", "")
                        if role_filter and role_filter != role:
                            continue
                        trajectories.append(Trajectory(
                            trace_id=data.get("trace_id", ""),
                            span_id=data.get("span_id", ""),
                            stage=data.get("stage", ""),
                            role=role,
                            model=data.get("model", ""),
                            prompt_tokens=data.get("prompt_tokens", 0),
                            completion_tokens=data.get("completion_tokens", 0),
                            duration_ms=data.get("duration_ms", 0.0),
                            verdict=data.get("verdict", "PENDING"),
                            error_type=data.get("error_type"),
                            error_message=data.get("error_message"),
                            raw_span=data
                        ))
            except Exception as e:
                print(f"[WARN] Failed to read {log_file}: {e}")

        return trajectories

    def score_geval(self, traj: Trajectory) -> GEvalScore:
        """
        Deterministic G-Eval rubric grading:
        - Factual accuracy: penalize hallucinations or missing source data.
        - Format compliance: penalize schema and tag syntax errors.
        - Constraint adherence: penalize timeouts, circuit trips, and policy breaches.
        """
        if self.judge:
            judged = self.judge(traj.raw_span)
            if not isinstance(judged, dict):
                raise TypeError("judge must return a JSON object")
            acc = float(judged.get("factual_accuracy", 0.0))
            fmt = float(judged.get("format_compliance", 0.0))
            cons = float(judged.get("constraint_adherence", 0.0))
            composite = (acc * 0.3) + (fmt * 0.3) + (cons * 0.4)
            return GEvalScore(acc, fmt, cons, round(composite, 4), str(judged.get("reasoning", "")))

        acc = 1.0
        fmt = 1.0
        cons = 1.0
        reasons = []

        if traj.verdict == "FAIL":
            if traj.error_type == "SCHEMA_VIOLATION":
                fmt = 0.2
                reasons.append("Schema contract breached")
            elif traj.error_type == "TAG_SYNTAX_ERROR":
                fmt = 0.3
                reasons.append("Malformed tag syntax")
            elif traj.error_type == "HALLUCINATION":
                acc = 0.2
                reasons.append("Ungrounded assertion detected")
            elif traj.error_type in ("TIMEOUT", "CIRCUIT_TRIP"):
                cons = 0.1
                reasons.append(f"Operational failure: {traj.error_type}")
            else:
                acc = 0.5
                fmt = 0.5
                cons = 0.5
                reasons.append(traj.error_message or "Unknown failure")
        else:
            reasons.append("Execution satisfied all contract invariants")

        composite = (acc * 0.3) + (fmt * 0.3) + (cons * 0.4)
        return GEvalScore(
            factual_accuracy=acc,
            format_compliance=fmt,
            constraint_adherence=cons,
            composite_score=round(composite, 4),
            reasoning="; ".join(reasons)
        )

    def extract_exemplars(self, trajectories: List[Trajectory]) -> List[Dict[str, Any]]:
        passing = [t for t in trajectories if t.verdict == "PASS"]
        exemplars = []
        for t in passing[:self.max_demos]:
            exemplars.append({
                "trace_id": t.trace_id,
                "stage": t.stage,
                "input_summary": t.raw_span.get("input_summary") or f"Successful execution of {t.stage}",
                "output": t.raw_span.get("output", ""),
                "output_verdict": t.verdict,
                "token_usage": t.prompt_tokens + t.completion_tokens
            })
        return exemplars

    def synthesize_instruction_proposals(self, failed_trajectories: List[Trajectory],
                                         passing_trajectories: Optional[List[Trajectory]] = None) -> List[str]:
        if self.proposer:
            proposed = self.proposer([trajectory.raw_span for trajectory in failed_trajectories])
            if not isinstance(proposed, list) or not all(isinstance(item, str) for item in proposed):
                raise TypeError("proposer must return an array of strings")
            return proposed
        if self.use_dspy:
            return self.synthesize_with_dspy(failed_trajectories, passing_trajectories or [])
        proposals = []
        error_counts = {}
        for t in failed_trajectories:
            err = t.error_type or "GENERAL_ERROR"
            error_counts[err] = error_counts.get(err, 0) + 1

        for err, count in error_counts.items():
            if err == "SCHEMA_VIOLATION":
                proposals.append(f"STRICT SCHEMA ENFORCEMENT: Explicitly validate all JSON fields against declared schema before output. Occurred {count} times.")
            elif err == "TAG_SYNTAX_ERROR":
                proposals.append(f"TAG SYNTAX GUARD: Enforce strictly matched opening and closing structural tags. Occurred {count} times.")
            elif err == "HALLUCINATION":
                proposals.append(f"ANTI-HALLUCINATION GUARD: Only reference facts grounded in source inputs. Occurred {count} times.")
            elif err == "TIMEOUT":
                proposals.append(f"LATENCY BUDGET GUARD: Decompose large generation chunks into bounded sub-steps. Occurred {count} times.")

        return proposals

    def synthesize_with_dspy(self, failed_trajectories: List[Trajectory],
                             passing_trajectories: List[Trajectory]) -> List[str]:
        """Run BootstrapFewShot and MIPROv2 against configured DSPy LM state."""
        try:
            import dspy
        except ImportError as error:
            raise RuntimeError("--use-dspy requires the optional dspy package") from error
        if not failed_trajectories:
            return []

        class InstructionSignature(dspy.Signature):
            trajectory = dspy.InputField(desc="A failed agent execution trajectory in JSON")
            instruction = dspy.OutputField(desc="One concise ASCII operational instruction")

        program = dspy.ChainOfThought(InstructionSignature)
        training_trajectories = passing_trajectories + failed_trajectories
        trainset = [dspy.Example(trajectory=json.dumps(item.raw_span, ensure_ascii=True)).with_inputs("trajectory")
                    for item in training_trajectories]

        def metric(example, prediction, trace=None):
            instruction = str(getattr(prediction, "instruction", ""))
            return bool(instruction) and all(ord(char) < 128 for char in instruction)

        bootstrap = dspy.BootstrapFewShot(metric=metric, max_bootstrapped_demos=self.max_demos)
        compiled = bootstrap.compile(program, trainset=trainset)
        mipro = dspy.MIPROv2(metric=metric, auto="light")
        optimized = mipro.compile(compiled, trainset=trainset)
        proposals = []
        for item in failed_trajectories:
            prediction = optimized(trajectory=json.dumps(item.raw_span, ensure_ascii=True))
            instruction = str(getattr(prediction, "instruction", "")).strip()
            if instruction and all(ord(char) < 128 for char in instruction):
                proposals.append(instruction)
        return list(dict.fromkeys(proposals))

    def create_checkpoint(self):
        if not os.path.exists(self.target_prompt_path):
            raise FileNotFoundError(f"Target prompt not found at {self.target_prompt_path}")
        shutil.copy2(self.target_prompt_path, self.checkpoint_path)
        print(f"[PROMPT_CHECKPOINT_CREATED] Snapshot saved to {self.checkpoint_path}")

    def restore_checkpoint(self):
        if os.path.exists(self.checkpoint_path):
            shutil.copy2(self.checkpoint_path, self.target_prompt_path)
            os.remove(self.checkpoint_path)
            print(f"[PROMPT_ROLLBACK_EXECUTED] Restored original prompt from {self.checkpoint_path}")

    def promote_candidate(self):
        if os.path.exists(self.checkpoint_path):
            os.remove(self.checkpoint_path)
        print(f"[PROMPT_PROMOTED] Optimized prompt successfully promoted at {self.target_prompt_path}")

    def apply_prompt_mutation(self, instructions: List[str], exemplars: List[Dict[str, Any]]) -> str:
        with open(self.target_prompt_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Append synthesized guards if not already present
        mutation_block = "\n\n<!-- DYNAMIC OPTIMIZATION GUARDS (DSPy MIPROv2) -->\n"
        if instructions:
            mutation_block += "## Trajectory-Refined Operational Guards\n"
            for inst in instructions:
                mutation_block += f"- {inst}\n"

        if exemplars:
            mutation_block += "\n## High-Performing Trajectory Demonstrations\n"
            for ex in exemplars:
                mutation_block += f"- Stage `{ex['stage']}`: Verdict `{ex['output_verdict']}` ({ex['input_summary']})\n"

        if "<!-- DYNAMIC OPTIMIZATION GUARDS" in content:
            # Replace existing block
            parts = content.split("<!-- DYNAMIC OPTIMIZATION GUARDS")
            new_content = parts[0].rstrip() + mutation_block
        else:
            new_content = content.rstrip() + mutation_block

        if any(ord(char) >= 128 for char in new_content):
            raise ValueError("NON_ASCII_CONTENT_DETECTED in candidate prompt")

        with open(self.target_prompt_path, "w", encoding="utf-8") as f:
            f.write(new_content)

        return new_content

    def validate_candidate_against_evals(self, dry_run: bool = False) -> Tuple[bool, float, str]:
        cmd = [
            sys.executable,
            "scripts/evals_runner.py",
            "--root-dir", ".",
            "--runs", "3",
            "--baseline", self.baseline_path,
            "--catalog", self.eval_catalogs[0],
            "--max-regression", str(self.max_regression)
        ]
        if self.eval_executor:
            cmd.extend(["--executor", self.eval_executor])
        if dry_run:
            cmd.append("--dry-run")
        for catalog in self.eval_catalogs[1:]:
            cmd.extend(["--catalog", catalog])

        res = subprocess.run(cmd, capture_output=True, text=True)
        passed = (res.returncode == 0)
        output = res.stdout + "\n" + res.stderr

        # Extract pass rate
        match = re.search(r"Pass Rate:\s+([0-9\.]+)%", output)
        pass_rate = float(match.group(1)) / 100.0 if match else (1.0 if passed else 0.0)

        return passed, pass_rate, output

    def optimize(self, role: Optional[str] = None, dry_run: bool = False) -> bool:
        print(f"=== Starting Dynamic Prompt Optimization for {self.target_prompt_path} ===")
        trajectories = self.load_trajectories(role_filter=role)
        print(f"Loaded {len(trajectories)} historical execution trajectories.")

        # Grade trajectories
        passing_trajs = []
        failing_trajs = []
        for t in trajectories:
            score = self.score_geval(t)
            if score.composite_score >= 0.85:
                passing_trajs.append(t)
            else:
                failing_trajs.append(t)

        print(f"G-Eval Analysis: {len(passing_trajs)} optimal trajectories, {len(failing_trajs)} sub-optimal trajectories.")

        # Extract exemplars and instruction mutations
        exemplars = self.extract_exemplars(passing_trajs)
        proposals = self.synthesize_instruction_proposals(failing_trajs, passing_trajs)

        if not proposals and not exemplars:
            print("[INFO] No failure patterns detected. Current prompt is already optimal against existing telemetry.")
            return True

        # Checkpoint before mutation
        self.create_checkpoint()

        try:
            print("Applying candidate prompt mutation...")
            self.apply_prompt_mutation(proposals, exemplars)

            print("Benchmarking candidate prompt against evals test suite...")
            passed, pass_rate, eval_log = self.validate_candidate_against_evals(dry_run=dry_run)

            if not passed:
                print(f"[REGRESSION_DETECTED] Candidate failed evals benchmark (Pass rate: {pass_rate*100:.2f}%).")
                self.restore_checkpoint()
                return False

            print(f"[VERIFICATION_PASSED] Candidate achieved {pass_rate*100:.2f}% pass rate with zero regressions.")
            self.promote_candidate()
            return True

        except Exception as e:
            print(f"[ERROR] Optimization failed with exception: {e}. Restoring checkpoint.")
            self.restore_checkpoint()
            return False


def main():
    parser = argparse.ArgumentParser(description="Dynamic Prompt Optimizer for Agent Factory")
    parser.add_argument("--target-prompt", required=True, help="Path to prompt markdown file to optimize")
    parser.add_argument("--telemetry-dir", default="telemetry_logs", help="Directory containing trace JSONL logs")
    parser.add_argument("--baseline", default="evals_baseline.json", help="Path to evals baseline JSON")
    parser.add_argument("--role", default=None, help="Agent role to filter trajectories by")
    parser.add_argument("--max-demos", type=int, default=4, help="Max demonstration exemplars to compile")
    parser.add_argument("--judge", help="G-Eval judge as module:function")
    parser.add_argument("--proposer", help="DSPy/MIPRO proposer as module:function")
    parser.add_argument("--catalog", action="append", dest="catalogs", help="Eval catalog root; repeatable")
    parser.add_argument("--executor", help="Real eval executor as module:function")
    parser.add_argument("--max-regression", type=float, default=0.0)
    parser.add_argument("--dry-run", action="store_true", help="Use deterministic eval fixtures")
    parser.add_argument("--use-dspy", action="store_true", help="Use installed DSPy BootstrapFewShot and MIPROv2")

    args = parser.parse_args()

    def load_adapter(spec: Optional[str]) -> Optional[Callable[..., Any]]:
        if not spec:
            return None
        if ":" not in spec:
            raise ValueError("adapter must use module:function notation")
        module_name, function_name = spec.split(":", 1)
        function = getattr(importlib.import_module(module_name), function_name, None)
        if not callable(function):
            raise ValueError(f"adapter is not callable: {spec}")
        return function

    working_dir = os.path.abspath(os.getcwd())
    if working_dir not in sys.path:
        sys.path.insert(0, working_dir)

    optimizer = PromptOptimizer(
        target_prompt_path=args.target_prompt,
        telemetry_dir=args.telemetry_dir,
        baseline_path=args.baseline,
        max_demos=args.max_demos,
        max_regression=args.max_regression,
        judge=load_adapter(args.judge),
        proposer=load_adapter(args.proposer),
        eval_catalogs=args.catalogs,
        eval_executor=args.executor,
        use_dspy=args.use_dspy,
    )

    success = optimizer.optimize(role=args.role, dry_run=args.dry_run)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
