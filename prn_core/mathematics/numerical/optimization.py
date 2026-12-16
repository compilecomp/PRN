# CEP:FILE: prn_core/mathematics/numerical/optimization.py
# CEP:WHAT: Unimodal scalar minimization by golden-section search over [a, b] with the fixed golden-ratio conjugate constant, a declared tolerance, and an iteration budget, returning the typed result with the bracket interval, the function-value estimate, iterations, the convergence status, and the recorded stopping reason.
# CEP:WHY: design.md section 15 places optimization among the numerical engine responsibilities and section 54 (Phase 4) puts it in scope; design.md section 34 requires every stopping decision to record its reason (converged by width or exhausted budget); design.md section 39 requires the typed result to separate the bracket enclosure (a conditional certificate under the unimodality assumption) from the function-value estimate.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: ValueError on a reversed or degenerate bracket; BUDGET_EXHAUSTED status with the recorded reason when the iteration budget ends with the bracket width above the declared tolerance.
# CEP:ASSUMES: the callable is a faithful float realization of a unimodal function on the bracket (the elimination step is sound only under unimodality).
# CEP:COST: up to two function evaluations per iteration.
# CEP:EVIDENCE: tests/test_numerical.py.
# CEP:SECURITY: no untrusted input.

"""Golden-section unimodal minimization for the PRN numerical engine (design.md 15)."""

from dataclasses import dataclass

from .diagnostics import ConvergenceStatus, MathResult
from .intervals import Interval

# The conjugate 1 over phi used to place the interior probe points; the ratio
# itself never enters the probe arithmetic, so it is not declared here.
K_GOLDEN_RATIO_CONJUGATE: float = 0.6180339887498949

# Default stopping width of the minimizer bracket.
K_OPTIMIZATION_DEFAULT_TOLERANCE: float = 1e-10

# Default iteration budget (design.md section 33 bounded-loop discipline).
K_OPTIMIZATION_DEFAULT_ITERATIONS: int = 128


@dataclass(frozen=True)
class OptimizationResult:
    """Golden-section outcome: bracket, value estimate, iterations, status, reason.

    bracket is the conditional certificate enclosure of the minimizer (sound
    given the unimodality and faithful-evaluation assumptions); value_estimate
    is the callable value at the bracket midpoint and is an estimate, not a
    bound, per design.md section 39.
    """

    bracket: Interval
    value_estimate: float
    iterations: int
    status: ConvergenceStatus
    stopping_reason: str

    # CEP:WHAT: Whether this result is a certificate: a rigorous bracket that converged.
    # CEP:WHY: design.md section 39 requires certificate status to be explicit rather than implied by a plausible value.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a computed boolean.
    # CEP:ASSUMES: none.
    # CEP:COST: constant.
    # CEP:EVIDENCE: tests/test_numerical.py::test_golden_section_recovers_parabola_minimizer.
    # CEP:SECURITY: no untrusted input.
    def is_certificate(self):
        return self.bracket.rigorous and self.status is ConvergenceStatus.CONVERGED

    # CEP:ID: CS-074
    # CEP:WHAT: Builds the design.md section 39 MathResult record of this minimization: the value estimate, the status, the unimodality assumption, the search trace, the bracket width as the numerical error estimate, and the bracket as the proof certificate when certified.
    # CEP:WHY: design.md section 39 requires the typed record to distinguish the position-uncertainty estimate (the bracket width) from the conditional certificate (the rigorous bracket) and from the derivation trace.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a record builder.
    # CEP:ASSUMES: the recorded assumption mirrors the solver precondition (unimodal faithful callable).
    # CEP:COST: constant.
    # CEP:EVIDENCE: tests/test_numerical.py::test_golden_section_recovers_parabola_minimizer.
    # CEP:SECURITY: no untrusted input.
    def as_math_result(self):
        assumptions = ("callable is a faithful float realization of a unimodal function on the bracket",)
        diagnostics = {"iterations": self.iterations, "bracket_width": self.bracket.width()}
        return MathResult(
            value=self.value_estimate,
            status=self.status,
            assumptions=assumptions,
            derivation_trace=(
                "golden-section search with {} eliminations".format(self.iterations),
                self.stopping_reason,
            ),
            numerical_error=self.bracket.width(),
            proof_certificate=self.bracket if self.is_certificate() else None,
            diagnostics=diagnostics,
        )


# CEP:ID: CS-075
# CEP:WHAT: Golden-section minimization of a unimodal callable over [low, high]: interior probes at the conjugate-ratio positions, elimination of the flank that cannot contain the minimizer (the middle interval when the probes tie), until the bracket width is within the declared tolerance or the iteration budget is exhausted.
# CEP:WHY: design.md section 15 places optimization in the numerical engine; under unimodality the elimination step provably retains the minimizer (a smaller value at the left probe keeps the minimizer left of the right probe, and ties keep it between the probes), and design.md section 34 requires the stopping reason to be recorded for both the converged and the budget-exhausted exits.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError on a reversed or degenerate bracket; BUDGET_EXHAUSTED status with a recorded reason when the budget ends above tolerance.
# CEP:ASSUMES: the callable is unimodal and faithfully evaluated on the bracket.
# CEP:COST: up to two function evaluations per iteration.
# CEP:EVIDENCE: tests/test_numerical.py::test_golden_section_recovers_parabola_minimizer.
# CEP:SECURITY: no untrusted input.
def golden_section_minimize(function, low, high, tolerance=K_OPTIMIZATION_DEFAULT_TOLERANCE, max_iterations=K_OPTIMIZATION_DEFAULT_ITERATIONS):
    if low > high:
        raise ValueError("bracket endpoints are reversed; low must not exceed high")
    if low == high:
        raise ValueError("bracket is degenerate; golden-section search needs a nonempty bracket")
    span = high - low
    left = high - K_GOLDEN_RATIO_CONJUGATE * span
    right = low + K_GOLDEN_RATIO_CONJUGATE * span
    left_value = function(left)
    right_value = function(right)
    iterations = 0
    while (high - low) > tolerance and iterations < max_iterations:
        iterations += 1
        if left_value < right_value:
            high, right, right_value = right, left, left_value
            span = high - low
            left = high - K_GOLDEN_RATIO_CONJUGATE * span
            left_value = function(left)
        elif left_value > right_value:
            low, left, left_value = left, right, right_value
            span = high - low
            right = low + K_GOLDEN_RATIO_CONJUGATE * span
            right_value = function(right)
        else:
            low, high = left, right
            span = high - low
            left = high - K_GOLDEN_RATIO_CONJUGATE * span
            right = low + K_GOLDEN_RATIO_CONJUGATE * span
            left_value = function(left)
            right_value = function(right)
    bracket = Interval(low, high, rigorous=True)
    value_estimate = function(bracket.midpoint())
    if (high - low) <= tolerance:
        status = ConvergenceStatus.CONVERGED
        stopping_reason = "bracket width within the declared tolerance"
    else:
        status = ConvergenceStatus.BUDGET_EXHAUSTED
        stopping_reason = "iteration budget exhausted with the bracket width above the declared tolerance"
    return OptimizationResult(bracket, value_estimate, iterations, status, stopping_reason)
