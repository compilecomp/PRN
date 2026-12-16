# CEP:FILE: benchmarks/math_suite_rows.py
# CEP:WHAT: The shared per-problem outcome row of the PRN-MathBench categories: the (problem, metric, tolerance, detail, pass) NamedTuple and its builder, used by every category module so the gate stays per-problem with no combined score.
# CEP:WHY: design.md section 44 forbids a single combined score, so every category module constructs the same row type; extracting the row into its own module keeps each category file atomic (CEP&CC chapter 62) and avoids a circular import between the gate driver and the category modules.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; a breached tolerance sets the pass flag to False and the gate driver accounts for it.
# CEP:ASSUMES: metric and tolerance share one scale per problem.
# CEP:COST: data only; the builder is constant-time.
# CEP:EVIDENCE: benchmarks/run_math_suite.py and the category modules' printed reports.
# CEP:SECURITY: no untrusted input; deterministic.

"""The shared PRN-MathBench per-problem outcome row (design.md section 44)."""

from typing import NamedTuple


class ProblemOutcome(NamedTuple):
    # CEP:WHAT: One benchmark problem's measured outcome: problem name, metric, declared tolerance, detail line, and the pass flag.
    # CEP:WHY: design.md section 44 requires per-problem reporting with no combined score, so every row carries its own metric and tolerance.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a breached tolerance sets passed False.
    # CEP:ASSUMES: metric and tolerance share one scale per problem.
    # CEP:COST: data only.
    # CEP:EVIDENCE: this suite's printed report.
    # CEP:SECURITY: no untrusted input.
    problem: str
    metric: float
    tolerance: float
    detail: str
    passed: bool


# CEP:WHAT: Builds one problem outcome row, deriving the pass flag from the metric-tolerance comparison.
# CEP:WHY: Centralizing the comparison keeps the gate rule (exit non-zero on any breach) implemented exactly once across every category module.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: metric and tolerance are floats on one scale.
# CEP:COST: constant.
# CEP:EVIDENCE: this suite's printed report.
# CEP:SECURITY: no untrusted input.
def outcome(problem, metric, tolerance, detail):
    return ProblemOutcome(
        problem=problem,
        metric=metric,
        tolerance=tolerance,
        detail=detail,
        passed=metric <= tolerance,
    )
