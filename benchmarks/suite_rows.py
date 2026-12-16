# CEP:FILE: benchmarks/suite_rows.py
# CEP:WHAT: The shared per-problem outcome row of the PRN-Suite probabilistic benchmark gates: the (problem, metric, tolerance, detail, pass) NamedTuple and its builder, imported by the six section 45 suite gates added in the v0.4 wave (the pre-existing PRN-Discrete harness predates it) so they report per-problem metrics with one comparison rule and no combined score.
# CEP:WHY: design.md section 44 forbids a single combined score for any suite, and centralizing the comparison implements the gate rule (exit non-zero on any breach) exactly once; the comparison is the absolute-value rule |metric| <= tolerance so a negative metric residue (for example a float32 KL of order -1e-8 around the exact zero) is judged by magnitude, never silently passed as an arbitrarily large negative.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a NaN metric fails its row (the absolute comparison with a NaN is False); a breached tolerance sets the pass flag to False and the gate driver accounts for the failed row count.
# CEP:ASSUMES: metric and tolerance share one scale per problem.
# CEP:COST: data only; the builder is constant-time.
# CEP:EVIDENCE: every benchmarks/run_*_suite.py gate of the section 45 suite family and their printed reports.
# CEP:SECURITY: no untrusted input; deterministic.

"""The shared per-problem outcome row of the PRN-Suite gates (design.md section 44)."""

from typing import NamedTuple


class ProblemOutcome(NamedTuple):
    # CEP:WHAT: One benchmark problem's measured outcome: problem name, metric, declared tolerance, detail line, and the pass flag.
    # CEP:WHY: design.md section 44 requires per-problem reporting with no combined score, so every row carries its own metric and tolerance.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a breached tolerance sets passed False.
    # CEP:ASSUMES: metric and tolerance are floats on one scale.
    # CEP:COST: data only.
    # CEP:EVIDENCE: the probabilistic suite gates' printed reports.
    # CEP:SECURITY: no untrusted input.
    problem: str
    metric: float
    tolerance: float
    detail: str
    passed: bool


# CEP:WHAT: Builds one problem outcome row, deriving the pass flag from the absolute-value comparison |metric| <= tolerance.
# CEP:WHY: Centralizing the comparison keeps the gate rule (exit non-zero on any breach) implemented exactly once across every probabilistic suite gate, and the absolute-value form judges negative residues by magnitude instead of silently passing them.
# CEP:STATUS: complete
# CEP:FAILURE: a NaN metric fails its row.
# CEP:ASSUMES: metric and tolerance are floats on one scale.
# CEP:COST: constant.
# CEP:EVIDENCE: the probabilistic suite gates' printed reports.
# CEP:SECURITY: no untrusted input.
def outcome(problem, metric, tolerance, detail):
    return ProblemOutcome(
        problem=problem,
        metric=metric,
        tolerance=tolerance,
        detail=detail,
        passed=abs(metric) <= tolerance,
    )
