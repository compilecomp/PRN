# CEP:FILE: scripts/run_gates_timed.py
# CEP:WHAT: Timing wrapper that runs every PRN benchmark gate and the two milestone experiments once each, records per-suite wall time, exit status, and the output tail, and writes a JSON record.
# CEP:WHY: design.md section 44 (efficiency dimension: latency) and section 49 (experiment records) require recorded resource measurements for the benchmark documentation wave; this wrapper never changes gate behaviour, it only observes it.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a nonzero gate exit is recorded, not swallowed; the wrapper itself exits nonzero if any gate fails so CI semantics survive.
# CEP:ASSUMES: the prn-repo working directory and PYTHONPATH=.; CPU-only JAX.
# CEP:COST: one full sequential run of every gate (minutes).
# CEP:EVIDENCE: the recorded JSON in docs/benchmarks/ produced by this run.
# CEP:SECURITY: no untrusted input; subprocess arguments are fixed names.

"""Run every PRN gate once with wall-clock timing and record the output."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "docs" / "benchmarks"
GATES = [
    ("benchmarks", "run_discrete_suite"),
    ("benchmarks", "run_math_suite"),
    ("benchmarks", "run_continuous_suite"),
    ("benchmarks", "run_structured_suite"),
    ("benchmarks", "run_temporal_suite"),
    ("benchmarks", "run_bayesian_suite"),
    ("benchmarks", "run_energy_suite"),
    ("benchmarks", "run_generalization_suite"),
    ("experiments", "exp01_regression_chain"),
    ("experiments", "exp02_math_core"),
]


def run_one(folder: str, name: str) -> dict:
    started = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, str(REPO / folder / f"{name}.py")],
        capture_output=True,
        text=True,
        cwd=str(REPO),
        env={"PYTHONPATH": ".", "PATH": "/usr/bin:/bin"},
        timeout=1800,
    )
    wall = time.perf_counter() - started
    return {
        "name": name,
        "exit": proc.returncode,
        "wall_seconds": round(wall, 3),
        "stdout_tail": proc.stdout.splitlines()[-8:],
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    records = []
    failed = 0
    for folder, name in GATES:
        rec = run_one(folder, name)
        records.append(rec)
        if rec["exit"] != 0:
            failed += 1
        print(f"{name}: exit={rec['exit']} wall={rec['wall_seconds']}s")
    payload = {
        "kind": "gate_timing_record",
        "python": sys.version.split()[0],
        "records": records,
    }
    (OUT / "gate_timing.json").write_text(json.dumps(payload, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
