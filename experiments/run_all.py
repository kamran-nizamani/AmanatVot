#!/usr/bin/env python3
"""Run all 4 AmanatVote reproducible experiments and emit a combined summary JSON."""
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
scripts = [
    BASE / "biometric" / "run_biometric_pad_eval.py",
    BASE / "privacy" / "run_timing_correlation_eval.py",
    BASE / "concurrency" / "run_concurrency_latency_eval.py",
    BASE / "integrity" / "run_merkle_tamper_eval.py",
]
for s in scripts:
    print(f"=== Running {s.name} ===")
    subprocess.run([sys.executable, str(s)], check=True)

summary = {}
for name in ("biometric_pad_results.json", "timing_privacy_results.json", "concurrency_latency_results.json", "merkle_tamper_results.json"):
    summary[name.replace(".json", "")] = json.loads((BASE / "results" / name).read_text(encoding="utf-8"))
(BASE / "results" / "combined_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
print("Combined results saved to experiments/results/combined_summary.json")
