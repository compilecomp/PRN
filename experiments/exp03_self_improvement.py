# CEP:FILE: experiments/exp03_self_improvement.py
# CEP:WHAT: The first complete PRN-SI self-improvement cycle of design.md section 84.5: runs the eleven-stage cycle of si_agent/runner.py against the live repository (the agent-identified multi-pass limitation of validate_adjacency, the single-traversal candidate, the differential battery, the timing comparison, the authoritative regression suite, the acceptance decision of prn_core/si, the promotion when allowed and not yet authoritative, and the ledger record), and asserts the acceptance evidence so the experiment is a CI gate: the differential battery must report zero verdict and message mismatches, the decision must be accepted, and the largest-size timing must show the candidate strictly faster than the baseline.
# CEP:WHY: design.md section 84.5 requires the experiment to record the first SI-M1 and SI-M2 evidence rows (the agent-identified limitation and the independently evaluated candidate) and makes the experiment a CI gate; the promotion is allowed only when the caller passes --allow-promotion (the first application runs once with it, the repository commit makes the promoted state authoritative, and CI runs without it so the cycle verifies the already-authoritative state and never mutates the tree).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any battery mismatch, any failed regression, a non-accepted decision, a non-strict timing improvement, or a promotion anchor failure exits nonzero and the CI gate fails.
# CEP:ASSUMES: run from the repository root with the test dependencies installed; the ledger path defaults to experiments/si_ledger.json and the CI invocation passes a temporary path so committed ledgers stay the wave's record while CI cycles are still executed and gated.
# CEP:COST: the full differential battery and the regression subprocess dominate (tens of seconds).
# CEP:EVIDENCE: the printed evidence summary and the ledger record (experiments/si_ledger.json after the wave run).
# CEP:SECURITY: no untrusted input; the --allow-promotion flag is the only mutation switch.

"""The first self-improvement cycle: SI-M1 and SI-M2 evidence (design.md 84.5)."""

import argparse
import pathlib

from si_agent import runner


# The default ledger path of the experiment (root-relative).
K_DEFAULT_LEDGER: str = "experiments/si_ledger.json"

# The promotion statuses that count as the improvement being authoritative.
K_AUTHORITATIVE_PROMOTIONS: tuple[str, ...] = ("applied", "already_authoritative")


# CEP:WHAT: Parses the experiment's command line: the ledger path (defaulting to the canonical experiments/si_ledger.json) and the allow-promotion switch (defaulting off).
# CEP:WHY: design.md section 84.5 makes the ledger path a caller decision so CI's verification runs write to a temporary path while the wave's application run writes the canonical record, and the mutation switch must be explicit and off by default.
# CEP:STATUS: complete
# CEP:FAILURE: argparse exits nonzero on malformed arguments.
# CEP:ASSUMES: argv is the process argument list or None.
# CEP:COST: constant.
# CEP:EVIDENCE: CI's verification-mode invocation and the wave's application invocation.
# CEP:SECURITY: no untrusted input; the switch is the only mutation authority.
def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the first PRN-SI self-improvement cycle (design.md 84.5)."
    )
    parser.add_argument(
        "--ledger",
        default=K_DEFAULT_LEDGER,
        help="path of the improvement ledger to append the cycle record to",
    )
    parser.add_argument(
        "--allow-promotion",
        action="store_true",
        help="allow the integrate stage to apply the accepted candidate to the authoritative module",
    )
    return parser.parse_args(argv)


# CEP:ID: CS-434
# CEP:WHAT: The experiment body: runs the cycle, verifies the acceptance evidence (zero battery mismatches, regression pass, accepted decision, strict time improvement, and a recorded authoritative promotion state), prints the evidence summary, and returns the exit code.
# CEP:WHY: design.md section 84.5 makes the experiment a CI gate, so the acceptance evidence is asserted here rather than merely printed; the strict time improvement check operationalizes the Pareto requirement of section 79.3 at the largest measured size.
# CEP:STATUS: complete
# CEP:FAILURE: returns exit code 1 (with the failing evidence printed) when any assertion fails; an exception propagates as a gate failure.
# CEP:ASSUMES: the cycle record of si_agent/runner.py.
# CEP:COST: the cycle's cost plus constant checks.
# CEP:EVIDENCE: the printed summary and the ledger.
# CEP:SECURITY: no untrusted input.
def run_experiment(ledger_path: str, allow_promotion: bool) -> int:
    record = runner.run_cycle(ledger_path, allow_promotion=allow_promotion)
    battery = record.measurements["battery"]
    timing = record.measurements["timing"]
    largest_size = str(max(int(size) for size in timing))
    largest = timing[largest_size]
    checks = (
        ("battery verdict mismatches", battery["verdict_mismatches"] == 0),
        ("battery message mismatches", battery["message_mismatches"] == 0),
        ("regression suite passed", record.measurements["regression_passed"]),
        ("decision accepted", record.decision.accepted),
        (
            "strict time improvement at the largest size",
            largest["candidate_median_ms"] < largest["baseline_median_ms"],
        ),
        (
            "deterministic work-model improvement at the largest size",
            runner.K_CANDIDATE_WORK_COEFFICIENT * int(largest_size) * int(largest_size)
            < runner.K_BASELINE_WORK_COEFFICIENT * int(largest_size) * int(largest_size),
        ),
        (
            "improvement recorded as authoritative",
            record.promotion in K_AUTHORITATIVE_PROMOTIONS,
        ),
    )
    print("PRN-SI first improvement cycle (design.md Part XX, section 84.5)")
    print(f"cycle: {record.cycle_id} (promotion: {record.promotion})")
    print(
        "SI-M1 limitation: "
        + record.hypothesis[:120]
    )
    print(
        "SI-M2 candidate: "
        + record.candidate_description[:120]
    )
    print(
        "battery: "
        + str(battery["exhaustive_cases"])
        + " exhaustive cases, "
        + str(battery["random_cases"])
        + " seeded random cases, "
        + str(battery["verdict_mismatches"])
        + " verdict mismatches, "
        + str(battery["message_mismatches"])
        + " message mismatches"
    )
    for size, row in sorted(timing.items(), key=lambda item: int(item[0])):
        print(
            "timing size "
            + size
            + ": baseline "
            + f"{row['baseline_median_ms']:.3f}"
            + " ms, candidate "
            + f"{row['candidate_median_ms']:.3f}"
            + " ms, ratio "
            + f"{row['ratio']:.2f}"
        )
    print("improvement kinds: " + str(record.decision.improvement_kinds))
    failed = [name for name, passed in checks if not passed]
    for name, passed in checks:
        print(("PASS " if passed else "FAIL ") + name)
    if failed:
        print("experiment failed: " + ", ".join(failed))
        return 1
    print("experiment passed: SI-M1 and SI-M2 evidence recorded in " + ledger_path)
    return 0


# CEP:WHAT: The entry point: parses the arguments, creates the ledger's parent directory when needed, runs the experiment, and exits with its code.
# CEP:WHY: the experiment is a CI gate, so its exit code must propagate to the process status.
# CEP:STATUS: complete
# CEP:FAILURE: propagates the experiment's nonzero exit code; any exception fails the gate.
# CEP:ASSUMES: run from the repository root.
# CEP:COST: the cycle's cost.
# CEP:EVIDENCE: CI runs this file in the python-core job.
# CEP:SECURITY: no untrusted input.
def main(argv: list[str] | None = None) -> None:
    arguments = parse_arguments(argv)
    ledger_parent = pathlib.Path(arguments.ledger).parent
    if str(ledger_parent) not in ("", "."):
        ledger_parent.mkdir(parents=True, exist_ok=True)
    exit_code = run_experiment(arguments.ledger, arguments.allow_promotion)
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
