#!/usr/bin/env python3
"""Build a DAG latency and error report from persisted trace JSONL files."""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from telemetry.heatmap import DAGHeatmapCollector


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a DAG telemetry heatmap")
    parser.add_argument("--telemetry-dir", default="telemetry_logs")
    parser.add_argument("--output", default="telemetry_reports/heatmap.json")
    args = parser.parse_args()

    collector = DAGHeatmapCollector()
    loaded = collector.ingest_jsonl(args.telemetry_dir)
    collector.export_json(args.output)
    print(f"Loaded {loaded} spans.")
    print(collector.render_ascii_heatmap())


if __name__ == "__main__":
    main()
