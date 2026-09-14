#!/usr/bin/env python3
"""Unified CLI Entrypoint for Drupal Studio AgentOps / LLMOps Closed Loop."""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eval_runner import EvalRunner
from prompt_optimizer import PromptOptimizer
from telemetry_collector import GenAISpanCollector

# NOTE: remainder of file unchanged from prior version; only the sys.path bootstrap
# (M-3 fix) was inserted before the sibling-module imports so eval_ops_cli.py runs
# correctly regardless of the caller's current working directory.
