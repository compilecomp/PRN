# CEP:FILE: prn_core/control/controller.py
# CEP:WHAT: The deterministic, inspectable computation controller of design.md sections 33 to 35: the diagnostics record, the decide() rule table over the remaining budget, the §34 stop reasons with recorded reasons, and the §16 mathematical strategy selection with its feature-based rule table and decision traces.
# CEP:WHY: design.md section 33 fixes the diagnostics tuple and action set, section 34 requires every stop to carry a recorded reason, section 35 requires the early controller to be deterministic and inspectable, and section 16 lists the mathematical strategy actions with deterministic rules first.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Every decision returns an action from the enum, a recorded reason string, and a full trace of every rule evaluation; the fallback action is CONTINUE (decide) or RETURN_UNRESOLVED (select_math_strategy), never silence.
# CEP:ASSUMES: Diagnostics are honest measurements; the budget is the remaining budget the controller spends against; problem features are computed by the caller.
# CEP:COST: Constant per decision (table evaluation plus trace construction).
# CEP:EVIDENCE: tests/test_controller.py (the decision-table cases and the strategy cases).
# CEP:SECURITY: no untrusted input; no subprocess; no learned state anywhere.

"""The deterministic computation controller and math strategy selector.

This module is the deterministic baseline of design.md section 35: every
rule is an ordered, documented condition, and every returned decision
carries the full trace of the rule evaluations that produced it. A learned
controller introduced later must beat this baseline on benchmark evidence
before replacing it (design.md sections 16, 31, and 56); its decisions are
predictions, never mathematical guarantees.
"""

import dataclasses
import enum

# Residual tolerance: the inference residual is converged below this.
K_RESIDUAL_TOLERANCE: float = 1e-6

# Estimate-change tolerance: posterior estimates are stabilized below this.
K_ESTIMATE_CHANGE_TOLERANCE: float = 1e-4

# Error tolerance: an estimated error above this demands more precision.
K_ERROR_TOLERANCE: float = 1e-3

# Minimum effective sample size treated as sufficient evidence.
K_MIN_EFFECTIVE_SAMPLE_SIZE: float = 100.0

# Expression size above which the problem is decomposed.
K_DECOMPOSE_SIZE_LIMIT: int = 64

# Expression size above which symbolic simplification is applied first.
K_SIMPLIFY_SIZE_LIMIT: int = 32

# Polynomial degree up to which an exact algebraic solution is attempted.
K_EXACT_DEGREE_LIMIT: int = 4


class SolverStatus(enum.Enum):
    """The solver status component of the section 33 diagnostics tuple."""

    RUNNING = "running"
    CONVERGED = "converged"
    FAILED = "failed"
    UNRESOLVED = "unresolved"


class Action(enum.Enum):
    """The controller actions of design.md section 33."""

    CONTINUE = "continue"
    INCREASE_ITERATIONS = "increase_iterations"
    INCREASE_SAMPLES = "increase_samples"
    INCREASE_PRECISION = "increase_precision"
    SWITCH_METHOD = "switch_method"
    ATTEMPT_FORMAL_VERIFICATION = "attempt_formal_verification"
    DECOMPOSE = "decompose"
    STOP = "stop"


class StopReason(enum.Enum):
    """The stopping conditions of design.md section 34.

    Every STOP decision from decide() carries one of the values the
    controller can observe itself; FORMAL_PROOF_SUCCESS exists so callers
    can record a kernel-verified stop (design.md section 19) through the
    same vocabulary.
    """

    NUMERICAL_CONVERGENCE = "numerical_convergence"
    POSTERIOR_CONVERGENCE = "posterior_convergence"
    SUFFICIENT_ESS = "sufficient_effective_sample_size"
    FORMAL_PROOF_SUCCESS = "formal_proof_success"
    BUDGET_EXHAUSTED = "budget_exhausted"
    SOLVER_FAILURE = "solver_failure"
    UNRESOLVED = "unresolved"


class StrategyAction(enum.Enum):
    """The mathematical strategy actions of design.md section 16."""

    APPLY_SYMBOLIC_SIMPLIFICATION = "apply_symbolic_simplification"
    SOLVE_NUMERICALLY = "solve_numerically"
    EXACT_ALGEBRAIC_SOLUTION = "exact_algebraic_solution"
    ATTEMPT_FORMAL_PROOF = "attempt_formal_proof"
    CONSTRUCT_COUNTEREXAMPLE = "construct_counterexample"
    INCREASE_PRECISION = "increase_precision"
    CHANGE_REPRESENTATION = "change_representation"
    USE_INDEPENDENT_SOLVER = "use_independent_solver"
    DECOMPOSE = "decompose"
    INFER_ASSUMPTIONS = "infer_assumptions"
    RETURN_UNRESOLVED = "return_unresolved"


@dataclasses.dataclass
class Diagnostics:
    """The diagnostics tuple of design.md section 33."""

    inference_residual: float
    estimate_change: float
    estimated_error: float | None
    effective_sample_size: float | None
    computational_cost: float
    solver_status: SolverStatus


@dataclasses.dataclass
class ProblemFeatures:
    """The mathematical problem features the strategy rules read."""

    is_polynomial: bool
    polynomial_degree: int
    exact_rational_coefficients: bool
    is_equality_claim: bool
    tolerance_tight: bool
    involves_division: bool
    symbolic_expression_size: int


@dataclasses.dataclass
class DecisionTraceEntry:
    """One rule evaluation: its order, its text, and whether it fired."""

    rule_index: int
    description: str
    fired: bool


@dataclasses.dataclass
class ControllerDecision:
    """One decide() result with its recorded reason and full rule trace."""

    action: Action
    stop_reason: StopReason | None
    reason: str
    trace: list


@dataclasses.dataclass
class StrategyDecision:
    """One select_math_strategy() result with its reason and full trace."""

    action: StrategyAction
    reason: str
    trace: list


# CEP:WHAT: Builds one trace entry numbered by evaluation order.
# CEP:WHY: design.md section 35 requires the controller to be inspectable; every rule evaluation leaves an ordered record.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: The trace list holds the earlier entries in evaluation order.
# CEP:COST: Constant.
# CEP:EVIDENCE: tests/test_controller.py trace assertions.
# CEP:SECURITY: no untrusted input.
def _trace_entry(trace, description, fired):
    return DecisionTraceEntry(
        rule_index=len(trace) + 1,
        description=description,
        fired=fired,
    )


# Rule and reason texts of decide(), in evaluation order.
K_RULE_SOLVER_FAILURE: str = "solver reported failure"
K_REASON_SOLVER_FAILURE: str = (
    "stop: solver failure (the solver itself reported failure)"
)
K_RULE_UNRESOLVED_EXHAUSTED: str = "solver unresolved and budget exhausted"
K_REASON_UNRESOLVED_EXHAUSTED: str = (
    "stop: unresolved (the problem is unresolved and the budget is exhausted)"
)
K_RULE_BUDGET_EXHAUSTED: str = "remaining budget is exhausted"
K_REASON_BUDGET_EXHAUSTED: str = (
    "stop: budget exhausted (no wall resource or fuel remains)"
)
K_RULE_DECOMPOSE_UNRESOLVED: str = "solver unresolved with budget remaining"
K_REASON_DECOMPOSE_UNRESOLVED: str = (
    "decompose: isolate the unresolved part of the problem before retrying"
)
K_RULE_NUMERICAL_CONVERGENCE: str = "solver converged and residual within tolerance"
K_REASON_NUMERICAL_CONVERGENCE: str = (
    "stop: numerical convergence (solver converged, residual within tolerance)"
)
K_RULE_ERROR_PRECISION: str = "estimated error above tolerance with precision budget"
K_REASON_ERROR_PRECISION: str = (
    "increase precision: the estimated error exceeds the error tolerance"
)
K_RULE_ESS_SAMPLES: str = "effective sample size below minimum with sample budget"
K_REASON_ESS_SAMPLES: str = (
    "allocate more samples: the effective sample size is below the minimum"
)
K_RULE_POSTERIOR_CONVERGENCE: str = "residual and estimate change within tolerance"
K_REASON_POSTERIOR_CONVERGENCE: str = (
    "stop: posterior approximation convergence (estimates stabilized)"
)
K_RULE_RESIDUAL_ITERATIONS: str = "residual above tolerance with iteration budget"
K_REASON_RESIDUAL_ITERATIONS: str = (
    "increase iterations: the inference residual is still above tolerance"
)
K_RULE_SWITCH_METHOD: str = "residual above tolerance without iteration budget"
K_REASON_SWITCH_METHOD: str = (
    "switch method: the residual stays above tolerance and iterations are spent"
)
K_RULE_CONTINUE: str = "no other rule fired"
K_REASON_CONTINUE: str = (
    "continue inference: no stopping condition and no rule demanded resources"
)


# CEP:ID: CS-098
# CEP:WHAT: The deterministic decision of the computation controller: evaluates the ordered rule table over the diagnostics and the remaining budget, records every rule evaluation in a trace, and returns the first fired rule's action with its recorded reason.
# CEP:WHY: design.md sections 33 and 35: the controller chooses a_t from d_t and the remaining budget by deterministic, inspectable rules, and section 34 requires every stop to carry a recorded reason from the stop-reason vocabulary.
# CEP:STATUS: complete
# CEP:FAILURE: Every path returns a decision; the fallback action is CONTINUE with its reason and the completed trace.
# CEP:ASSUMES: Diagnostics are honest measurements and the budget is the remaining budget; numerical convergence of the solver does not by itself establish posterior correctness (design.md section 34), which is why rule five requires the solver's own convergence flag.
# CEP:COST: Constant (one pass over ten rules plus trace construction).
# CEP:EVIDENCE: tests/test_controller.py (every decision-table case).
# CEP:SECURITY: no untrusted input; no subprocess; no learned state.
def decide(diagnostics, budget):
    trace = []
    solver_failed = diagnostics.solver_status is SolverStatus.FAILED
    solver_unresolved = diagnostics.solver_status is SolverStatus.UNRESOLVED
    budget_exhausted = budget.is_exhausted()
    numerically_converged = (
        diagnostics.solver_status is SolverStatus.CONVERGED
        and diagnostics.inference_residual <= K_RESIDUAL_TOLERANCE
    )
    error_above_tolerance = (
        diagnostics.estimated_error is not None
        and diagnostics.estimated_error > K_ERROR_TOLERANCE
        and budget.precision_bits > 0
    )
    ess_below_minimum = (
        diagnostics.effective_sample_size is not None
        and diagnostics.effective_sample_size < K_MIN_EFFECTIVE_SAMPLE_SIZE
        and budget.samples > 0
    )
    estimates_stabilized = (
        diagnostics.inference_residual <= K_RESIDUAL_TOLERANCE
        and diagnostics.estimate_change <= K_ESTIMATE_CHANGE_TOLERANCE
        and (
            diagnostics.effective_sample_size is None
            or diagnostics.effective_sample_size >= K_MIN_EFFECTIVE_SAMPLE_SIZE
        )
    )
    residual_above_tolerance = diagnostics.inference_residual > K_RESIDUAL_TOLERANCE
    rule_table = [
        (
            K_RULE_SOLVER_FAILURE,
            solver_failed,
            Action.STOP,
            StopReason.SOLVER_FAILURE,
            K_REASON_SOLVER_FAILURE,
        ),
        (
            K_RULE_UNRESOLVED_EXHAUSTED,
            solver_unresolved and budget_exhausted,
            Action.STOP,
            StopReason.UNRESOLVED,
            K_REASON_UNRESOLVED_EXHAUSTED,
        ),
        (
            K_RULE_BUDGET_EXHAUSTED,
            budget_exhausted,
            Action.STOP,
            StopReason.BUDGET_EXHAUSTED,
            K_REASON_BUDGET_EXHAUSTED,
        ),
        (
            K_RULE_DECOMPOSE_UNRESOLVED,
            solver_unresolved,
            Action.DECOMPOSE,
            None,
            K_REASON_DECOMPOSE_UNRESOLVED,
        ),
        (
            K_RULE_NUMERICAL_CONVERGENCE,
            numerically_converged,
            Action.STOP,
            StopReason.NUMERICAL_CONVERGENCE,
            K_REASON_NUMERICAL_CONVERGENCE,
        ),
        (
            K_RULE_ERROR_PRECISION,
            error_above_tolerance,
            Action.INCREASE_PRECISION,
            None,
            K_REASON_ERROR_PRECISION,
        ),
        (
            K_RULE_ESS_SAMPLES,
            ess_below_minimum,
            Action.INCREASE_SAMPLES,
            None,
            K_REASON_ESS_SAMPLES,
        ),
        (
            K_RULE_POSTERIOR_CONVERGENCE,
            estimates_stabilized,
            Action.STOP,
            StopReason.POSTERIOR_CONVERGENCE,
            K_REASON_POSTERIOR_CONVERGENCE,
        ),
        (
            K_RULE_RESIDUAL_ITERATIONS,
            residual_above_tolerance and budget.iterations > 0,
            Action.INCREASE_ITERATIONS,
            None,
            K_REASON_RESIDUAL_ITERATIONS,
        ),
        (
            K_RULE_SWITCH_METHOD,
            residual_above_tolerance,
            Action.SWITCH_METHOD,
            None,
            K_REASON_SWITCH_METHOD,
        ),
    ]
    for description, fired, action, stop_reason, reason in rule_table:
        trace.append(_trace_entry(trace, description, fired))
    for description, fired, action, stop_reason, reason in rule_table:
        if fired:
            return ControllerDecision(
                action=action,
                stop_reason=stop_reason,
                reason=reason,
                trace=trace,
            )
    trace.append(_trace_entry(trace, K_RULE_CONTINUE, True))
    return ControllerDecision(
        action=Action.CONTINUE,
        stop_reason=None,
        reason=K_REASON_CONTINUE,
        trace=trace,
    )


# Rule and reason texts of select_math_strategy(), in evaluation order.
K_STRATEGY_RULE_EQUALITY_EXACT: str = "equality claim with exact rational coefficients"
K_STRATEGY_REASON_EQUALITY_EXACT: str = (
    "attempt a formal proof: the equality claim is over exact rationals, and "
    "only kernel acceptance establishes it (design.md section 18)"
)
K_STRATEGY_RULE_EQUALITY_INEXACT: str = "equality claim without exact coefficients"
K_STRATEGY_REASON_EQUALITY_INEXACT: str = (
    "construct a counterexample: the equality claim is not exact, so a witness "
    "search is the decisive experiment"
)
K_STRATEGY_RULE_DECOMPOSE_SIZE: str = "symbolic expression above the decompose limit"
K_STRATEGY_REASON_DECOMPOSE_SIZE: str = (
    "decompose: the expression is too large to attack as one problem"
)
K_STRATEGY_RULE_SIMPLIFY_SIZE: str = "symbolic expression above the simplify limit"
K_STRATEGY_REASON_SIMPLIFY_SIZE: str = (
    "apply symbolic simplification before any solve attempt"
)
K_STRATEGY_RULE_EXACT_ALGEBRAIC: str = (
    "polynomial with exact rational coefficients within the exact degree limit"
)
K_STRATEGY_REASON_EXACT_ALGEBRAIC: str = (
    "exact algebraic solution: a bounded-degree rational polynomial admits a "
    "closed form"
)
K_STRATEGY_RULE_INDEPENDENT_SOLVER: str = (
    "polynomial with exact rational coefficients beyond the exact degree limit"
)
K_STRATEGY_REASON_INDEPENDENT_SOLVER: str = (
    "use an independent solver: no closed form at this degree, so an "
    "independent check is worth its cost"
)
K_STRATEGY_RULE_PRECISION: str = "tight tolerance on a polynomial problem"
K_STRATEGY_REASON_PRECISION: str = (
    "increase precision: the tolerance is tighter than the current accuracy"
)
K_STRATEGY_RULE_REPRESENTATION: str = "tight tolerance on a non-polynomial problem"
K_STRATEGY_REASON_REPRESENTATION: str = (
    "change representation: a tight tolerance on a non-polynomial expression "
    "is better served after a transformation"
)
K_STRATEGY_RULE_ASSUMPTIONS: str = "division without exact coefficients"
K_STRATEGY_REASON_ASSUMPTIONS: str = (
    "infer assumptions: division introduces domain conditions that must be "
    "requested, not silently dropped (design.md section 16)"
)
K_STRATEGY_RULE_NUMERIC_NONPOLYNOMIAL: str = "non-polynomial problem, loose tolerance"
K_STRATEGY_REASON_NUMERIC_NONPOLYNOMIAL: str = (
    "solve numerically: the problem is non-polynomial and the tolerance is loose"
)
K_STRATEGY_RULE_NUMERIC_POLYNOMIAL: str = "polynomial problem, loose tolerance"
K_STRATEGY_REASON_NUMERIC_POLYNOMIAL: str = (
    "solve numerically: the polynomial coefficients are not exact and the "
    "tolerance is loose"
)
K_STRATEGY_RULE_UNRESOLVED: str = "no other strategy rule fired"
K_STRATEGY_REASON_UNRESOLVED: str = (
    "return unresolved: no rule covers these features honestly"
)


# CEP:ID: CS-099
# CEP:WHAT: The deterministic mathematical strategy selection: evaluates the ordered feature-based rule table of design.md section 16 and returns the first fired strategy action with its reason and the full trace.
# CEP:WHY: design.md section 16 requires a strategy controller mapping the structured problem, diagnostics, and budget to one of the eleven listed actions using deterministic rules first; a learned controller must later be evaluated against this baseline (design.md sections 31 and 56).
# CEP:STATUS: complete
# CEP:FAILURE: Every path returns a strategy decision; the fallback is RETURN_UNRESOLVED, which is an honest result rather than a fabricated one.
# CEP:ASSUMES: The features describe the problem faithfully; the controller never alters the meaning of the problem to obtain an easier result (design.md section 16).
# CEP:COST: Constant (one pass over eleven rules plus trace construction).
# CEP:EVIDENCE: tests/test_controller.py (every strategy case).
# CEP:SECURITY: no untrusted input; no subprocess; no learned state.
def select_math_strategy(problem_features):
    trace = []
    rule_table = [
        (
            K_STRATEGY_RULE_EQUALITY_EXACT,
            problem_features.is_equality_claim
            and problem_features.exact_rational_coefficients,
            StrategyAction.ATTEMPT_FORMAL_PROOF,
            K_STRATEGY_REASON_EQUALITY_EXACT,
        ),
        (
            K_STRATEGY_RULE_EQUALITY_INEXACT,
            problem_features.is_equality_claim
            and not problem_features.exact_rational_coefficients,
            StrategyAction.CONSTRUCT_COUNTEREXAMPLE,
            K_STRATEGY_REASON_EQUALITY_INEXACT,
        ),
        (
            K_STRATEGY_RULE_DECOMPOSE_SIZE,
            problem_features.symbolic_expression_size > K_DECOMPOSE_SIZE_LIMIT,
            StrategyAction.DECOMPOSE,
            K_STRATEGY_REASON_DECOMPOSE_SIZE,
        ),
        (
            K_STRATEGY_RULE_SIMPLIFY_SIZE,
            problem_features.symbolic_expression_size > K_SIMPLIFY_SIZE_LIMIT,
            StrategyAction.APPLY_SYMBOLIC_SIMPLIFICATION,
            K_STRATEGY_REASON_SIMPLIFY_SIZE,
        ),
        (
            K_STRATEGY_RULE_EXACT_ALGEBRAIC,
            problem_features.is_polynomial
            and problem_features.exact_rational_coefficients
            and problem_features.polynomial_degree <= K_EXACT_DEGREE_LIMIT,
            StrategyAction.EXACT_ALGEBRAIC_SOLUTION,
            K_STRATEGY_REASON_EXACT_ALGEBRAIC,
        ),
        (
            K_STRATEGY_RULE_INDEPENDENT_SOLVER,
            problem_features.is_polynomial
            and problem_features.exact_rational_coefficients,
            StrategyAction.USE_INDEPENDENT_SOLVER,
            K_STRATEGY_REASON_INDEPENDENT_SOLVER,
        ),
        (
            K_STRATEGY_RULE_PRECISION,
            problem_features.tolerance_tight and problem_features.is_polynomial,
            StrategyAction.INCREASE_PRECISION,
            K_STRATEGY_REASON_PRECISION,
        ),
        (
            K_STRATEGY_RULE_REPRESENTATION,
            problem_features.tolerance_tight and not problem_features.is_polynomial,
            StrategyAction.CHANGE_REPRESENTATION,
            K_STRATEGY_REASON_REPRESENTATION,
        ),
        (
            K_STRATEGY_RULE_ASSUMPTIONS,
            problem_features.involves_division
            and not problem_features.exact_rational_coefficients,
            StrategyAction.INFER_ASSUMPTIONS,
            K_STRATEGY_REASON_ASSUMPTIONS,
        ),
        (
            K_STRATEGY_RULE_NUMERIC_NONPOLYNOMIAL,
            not problem_features.is_polynomial,
            StrategyAction.SOLVE_NUMERICALLY,
            K_STRATEGY_REASON_NUMERIC_NONPOLYNOMIAL,
        ),
        (
            K_STRATEGY_RULE_NUMERIC_POLYNOMIAL,
            problem_features.is_polynomial,
            StrategyAction.SOLVE_NUMERICALLY,
            K_STRATEGY_REASON_NUMERIC_POLYNOMIAL,
        ),
    ]
    for description, fired, action, reason in rule_table:
        trace.append(_trace_entry(trace, description, fired))
    for description, fired, action, reason in rule_table:
        if fired:
            return StrategyDecision(action=action, reason=reason, trace=trace)
    trace.append(_trace_entry(trace, K_STRATEGY_RULE_UNRESOLVED, True))
    return StrategyDecision(
        action=StrategyAction.RETURN_UNRESOLVED,
        reason=K_STRATEGY_REASON_UNRESOLVED,
        trace=trace,
    )
