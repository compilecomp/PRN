# CEP:FILE: experiments/exp04_self_improvement_goal.py
# CEP:WHAT: The goal-directed second PRN-SI self-improvement cycle of design.md section 84.7: runs the goal cycle of si_agent/goal_runner.py under the declared campaign goal of design.md section 79.5 against the live repository (the agent-identified long-chain underflow and broadcast-kernel limitation of the goal's two objective components, the normalized-sweep candidate with the fused-matvec kernel, the differential battery, the timing comparison, the authoritative regression suite, the goal-mode acceptance decision of prn_core/si with the goal-advance verdict, the promotion when allowed and not yet authoritative, and the ledger record), and asserts the goal evidence so the experiment is a CI gate: the differential battery must report zero marginal and partition mismatches, the regression must pass, the decision must be accepted with the declared goal recorded and advanced, the primary timing row must show the candidate strictly faster than the baseline, the candidate's extreme-chain error must sit below the declared thinking-accuracy bound, and the improvement must be recorded as authoritative.
# CEP:WHY: design.md section 84.7 requires the experiment to be a CI gate whose artifacts are the evidence rows for the campaign goal's first accepted generation (the goal is set and the first goal-directed cycle under it is run, recorded, and re-verified idempotently in CI); the promotion is allowed only when the caller passes --allow-promotion (the first application runs once with it, the repository commit makes the promoted state authoritative, and CI runs without it so the cycle verifies the already-authoritative state and never mutates the tree).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any battery mismatch (marginal or partition), any failed regression, a non-accepted decision, a decision that does not record the declared goal, a goal non-advance, a non-strict timing or error improvement at the primary row, an extreme error at or beyond the declared bound, a missing deterministic work-model improvement, a promotion state outside the applied and already-authoritative pair, or a promotion anchor failure exits nonzero and the CI gate fails.
# CEP:ASSUMES: run from the repository root with the test dependencies installed; the ledger path defaults to experiments/si_ledger.json (the complete history shared with the first cycle) and the CI invocation passes a temporary path so committed ledgers stay the wave's record while CI cycles are still executed and gated.
# CEP:COST: the differential battery and the regression subprocess dominate (seconds).
# CEP:EVIDENCE: the printed evidence summary and the ledger record (experiments/si_ledger.json after the wave run).
# CEP:SECURITY: no untrusted input; the --allow-promotion flag is the only mutation switch.

"""The goal-directed second improvement cycle (design.md 84.7)."""

import argparse
import pathlib

from prn_core.si.goal import K_GOAL_NAME
from si_agent import goal_runner


# The default ledger path of the experiment (root-relative, the complete
# improvement history shared with the first cycle's records).
K_DEFAULT_LEDGER: str = "experiments/si_ledger.json"

# The promotion statuses that count as the improvement being authoritative.
K_AUTHORITATIVE_PROMOTIONS: tuple[str, ...] = ("applied", "already_authoritative")

# The declared print order of the timing grid rows (ascending pairwise
# domain), the fixed order of the printed summary.
K_TIMING_ROW_PRINT_ORDER: tuple[str, ...] = (
    "d2_n64",
    "d4_n64",
    "d8_n32",
    "d16_n16",
)

# The truncation length of the printed limitation and candidate lines.
K_SUMMARY_LINE_LENGTH: int = 120


# CEP:WHAT: Parses the experiment's command line: the ledger path (defaulting to the canonical experiments/si_ledger.json) and the allow-promotion switch (defaulting off).
# CEP:WHY: design.md section 84.7 makes the ledger path a caller decision so CI's verification runs write to a temporary path while the wave's application run writes the canonical record, and the mutation switch must be explicit and off by default.
# CEP:STATUS: complete
# CEP:FAILURE: argparse exits nonzero on malformed arguments.
# CEP:ASSUMES: argv is the process argument list or None.
# CEP:COST: constant.
# CEP:EVIDENCE: CI's verification-mode invocation and the wave's application invocation.
# CEP:SECURITY: no untrusted input; the switch is the only mutation authority.
# CEP:ID: CS-478
def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run the goal-directed PRN-SI improvement cycle under the"
            " declared campaign goal (design.md 84.7)."
        )
    )
    parser.add_argument(
        "--ledger",
        default=K_DEFAULT_LEDGER,
        help="path of the improvement ledger to append the goal cycle record to",
    )
    parser.add_argument(
        "--allow-promotion",
        action="store_true",
        help=(
            "allow the integrate stage to apply the accepted candidate to the"
            " authoritative module"
        ),
    )
    return parser.parse_args(argv)


# CEP:WHAT: The experiment body: runs the goal-directed cycle, verifies the goal evidence (zero battery mismatches, regression pass, accepted decision carrying the declared goal and its advance, the strict two-component improvement at the primary timing row, the extreme error inside the declared bound, and a recorded authoritative promotion state), prints the evidence summary, and returns the exit code.
# CEP:WHY: design.md section 84.7 makes the experiment a CI gate, so the goal evidence is asserted here rather than merely printed; the two-component checks operationalize the goal pair of section 79.5 (the speed component at the primary timing row and the thinking-accuracy error on the extreme chains, never a scalar score of the two).
# CEP:STATUS: complete
# CEP:FAILURE: returns exit code 1 (with the failing evidence printed) when any assertion fails; an exception propagates as a gate failure.
# CEP:ASSUMES: the goal cycle record of si_agent/goal_runner.py.
# CEP:COST: the cycle's cost plus constant checks.
# CEP:EVIDENCE: the printed summary and the ledger.
# CEP:SECURITY: no untrusted input.
# CEP:ID: CS-477
def run_experiment(ledger_path: str, allow_promotion: bool) -> int:
    record = goal_runner.run_goal_cycle(ledger_path, allow_promotion=allow_promotion)
    battery = record.measurements["battery"]
    timing = record.measurements["timing"]
    primary = timing[goal_runner.K_PRIMARY_TIMING_KEY]
    checks = (
        ("battery marginal mismatches", battery["marginal_mismatches"] == 0),
        ("battery partition mismatches", battery["partition_mismatches"] == 0),
        ("regression suite passed", record.measurements["regression_passed"]),
        ("decision accepted", record.decision.accepted),
        (
            "decision records the declared campaign goal",
            record.decision.goal == K_GOAL_NAME,
        ),
        ("decision records the goal advance", record.decision.goal_advanced is True),
        (
            "strict time improvement at the primary timing row",
            primary["candidate_median_ms"] < primary["baseline_median_ms"],
        ),
        (
            "thinking-accuracy error strictly improved",
            record.gate_inputs.perf_new.err < record.gate_inputs.perf_base.err,
        ),
        (
            "extreme error within the declared bound",
            battery["candidate_max_abs_error_extreme"] < goal_runner.K_ERROR_BOUND,
        ),
        (
            "deterministic work-model improvement at the primary chain shape",
            record.gate_inputs.perf_new.work < record.gate_inputs.perf_base.work,
        ),
        (
            "improvement recorded as authoritative",
            record.promotion in K_AUTHORITATIVE_PROMOTIONS,
        ),
    )
    print("PRN-SI goal-directed improvement cycle (design.md Part XX, section 84.7)")
    print(f"cycle: {record.cycle_id} (promotion: {record.promotion})")
    print(
        "goal: "
        + record.decision.goal
        + ", advanced: "
        + str(record.decision.goal_advanced)
    )
    print("SI-M1 limitation: " + record.hypothesis[:K_SUMMARY_LINE_LENGTH])
    print("SI-M2 candidate: " + record.candidate_description[:K_SUMMARY_LINE_LENGTH])
    print(
        "battery: "
        + str(battery["exhaustive_cases"])
        + " exhaustive cases, "
        + str(battery["moderate_cases"])
        + " moderate cases, "
        + str(battery["extreme_cases"])
        + " extreme cases, "
        + str(battery["marginal_mismatches"])
        + " marginal mismatches, "
        + str(battery["partition_mismatches"])
        + " partition mismatches, "
        + str(battery["baseline_nan_variables"])
        + " baseline NaN variables, candidate max abs error "
        + f"{battery['candidate_max_abs_error_extreme']:.2e}"
    )
    for row_key in K_TIMING_ROW_PRINT_ORDER:
        if row_key not in timing:
            continue
        row = timing[row_key]
        print(
            "timing "
            + row_key
            + ": baseline "
            + f"{row['baseline_median_ms']:.3f}"
            + " ms, candidate "
            + f"{row['candidate_median_ms']:.3f}"
            + " ms, ratio "
            + f"{row['ratio']:.2f}"
        )
    print("improvement kinds: " + str(record.decision.improvement_kinds))
    print("goal advanced: " + str(record.decision.goal_advanced))
    failed = [name for name, passed in checks if not passed]
    for name, passed in checks:
        print(("PASS " if passed else "FAIL ") + name)
    if failed:
        print("experiment failed: " + ", ".join(failed))
        return 1
    print(
        "experiment passed: the campaign goal's first accepted generation"
        " recorded in " + ledger_path
    )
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
