# CEP:FILE: tests/test_controller.py
# CEP:WHAT: Tests of the deterministic computation controller: the decision rule table with recorded stop reasons and traces, the budget remaining and exhaustion semantics, and the mathematical strategy selection with its deterministic feature rules.
# CEP:WHY: design.md sections 33 to 35 fix the diagnostics tuple, the action set, the recorded stop reasons, and the deterministic inspectable baseline, and section 16 fixes the strategy action list with deterministic rules first.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Any action, stop reason, trace, or strategy disagreement fails.
# CEP:ASSUMES: Diagnostics are constructed from named constants; every case asserts the exact expected action.
# CEP:COST: Constant per decision.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no subprocess; no untrusted input.

"""Computation controller and mathematical strategy selection tests."""

from prn_core.control.budget import ComputationBudget
from prn_core.control.budget import SpentRecord
from prn_core.control.budget import default_budget
from prn_core.control.budget import no_spending
from prn_core.control.controller import Action
from prn_core.control.controller import Diagnostics
from prn_core.control.controller import K_RULE_SOLVER_FAILURE
from prn_core.control.controller import ProblemFeatures
from prn_core.control.controller import SolverStatus
from prn_core.control.controller import StopReason
from prn_core.control.controller import StrategyAction
from prn_core.control.controller import decide
from prn_core.control.controller import select_math_strategy

# A residual far below the tolerance.
K_RESIDUAL_SMALL: float = 1e-9

# A residual far above the tolerance.
K_RESIDUAL_LARGE: float = 1.0

# An estimate change far below the tolerance.
K_CHANGE_SMALL: float = 1e-9

# An estimate change far above the tolerance.
K_CHANGE_LARGE: float = 1.0

# An estimated error far above the error tolerance.
K_ERROR_LARGE: float = 1.0

# An effective sample size below the minimum.
K_ESS_LOW: float = 1.0

# A mid-run cost figure.
K_COST_STEADY: float = 0.5

# Time budget of the test budgets.
K_TEST_TIME_BUDGET: float = 60.0

# Memory budget of the test budgets.
K_TEST_MEMORY_BUDGET: int = 268435456

# Iteration budget of the test budgets.
K_TEST_ITERATIONS: int = 200

# Sample budget of the test budgets.
K_TEST_SAMPLES: int = 1000

# Precision budget of the test budgets.
K_TEST_PRECISION: int = 64

# Proof-attempt budget of the test budgets.
K_TEST_PROOF_ATTEMPTS: int = 3

# Half of the iteration budget, used in the remaining() test.
K_HALF_SPENT_ITERATIONS: int = 100

# Half of the time budget, used in the remaining() test.
K_HALF_SPENT_SECONDS: float = 30.0

# Polynomial degree inside the exact algebraic limit.
K_TEST_DEGREE: int = 2

# Polynomial degree beyond the exact algebraic limit.
K_HIGH_DEGREE: int = 6

# Symbolic expression size below both size limits.
K_SMALL_EXPRESSION_SIZE: int = 9

# Symbolic expression size between the simplify and decompose limits.
K_MEDIUM_EXPRESSION_SIZE: int = 48

# Symbolic expression size above the decompose limit.
K_LARGE_EXPRESSION_SIZE: int = 72

# Text expected in the solver-failure reason.
K_SOLVER_FAILURE_MARKER: str = "solver failure"

# Number of rules in the decide() rule table.
K_DECIDE_RULE_COUNT: int = 10

# Number of rules in the select_math_strategy() rule table.
K_STRATEGY_RULE_COUNT: int = 11


# CEP:WHAT: Builds a full test budget with every component positive.
# CEP:WHY: Decision cases with budget left need one shared, explicit budget record.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: the decision tests below.
# CEP:SECURITY: no untrusted input.
def full_budget():
    return ComputationBudget(time_seconds=K_TEST_TIME_BUDGET, memory_bytes=K_TEST_MEMORY_BUDGET, iterations=K_TEST_ITERATIONS, samples=K_TEST_SAMPLES, precision_bits=K_TEST_PRECISION, proof_attempts=K_TEST_PROOF_ATTEMPTS)


# CEP:WHAT: Builds a budget whose time wall is exhausted while fuel components remain.
# CEP:WHY: The budget-exhausted stop case needs exhaustion without touching the fuel fields.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: time is a wall resource.
# CEP:COST: constant.
# CEP:EVIDENCE: the exhausted-budget tests below.
# CEP:SECURITY: no untrusted input.
def time_exhausted_budget():
    return ComputationBudget(time_seconds=0.0, memory_bytes=K_TEST_MEMORY_BUDGET, iterations=K_TEST_ITERATIONS, samples=K_TEST_SAMPLES, precision_bits=K_TEST_PRECISION, proof_attempts=K_TEST_PROOF_ATTEMPTS)


# CEP:WHAT: Builds a budget with the iteration fuel spent while samples and time remain.
# CEP:WHY: The switch-method case needs iterations gone without full exhaustion.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: samples and proof attempts are still fuel.
# CEP:COST: constant.
# CEP:EVIDENCE: the switch-method test below.
# CEP:SECURITY: no untrusted input.
def iteration_free_budget():
    return ComputationBudget(time_seconds=K_TEST_TIME_BUDGET, memory_bytes=K_TEST_MEMORY_BUDGET, iterations=0, samples=K_TEST_SAMPLES, precision_bits=K_TEST_PRECISION, proof_attempts=K_TEST_PROOF_ATTEMPTS)


# CEP:WHAT: Builds converged diagnostics: small residual, small change, no error estimate.
# CEP:WHY: The numerical-convergence stop case needs a solver-converged, small-residual record.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: the convergence tests below.
# CEP:SECURITY: no untrusted input.
def converged_diagnostics():
    return Diagnostics(inference_residual=K_RESIDUAL_SMALL, estimate_change=K_CHANGE_SMALL, estimated_error=None, effective_sample_size=None, computational_cost=K_COST_STEADY, solver_status=SolverStatus.CONVERGED)


# CEP:WHAT: Builds mid-run diagnostics: large residual and change, no error estimate.
# CEP:WHY: The budget-exhausted and running cases need a neutral solver state.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: the decision tests below.
# CEP:SECURITY: no untrusted input.
def running_diagnostics():
    return Diagnostics(inference_residual=K_RESIDUAL_LARGE, estimate_change=K_CHANGE_LARGE, estimated_error=None, effective_sample_size=None, computational_cost=K_COST_STEADY, solver_status=SolverStatus.RUNNING)


# CEP:WHAT: Builds diagnostics with a failed solver.
# CEP:WHY: The solver-failure stop case needs the failure status explicit.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: the solver-failure test below.
# CEP:SECURITY: no untrusted input.
def failed_diagnostics():
    return Diagnostics(inference_residual=K_RESIDUAL_LARGE, estimate_change=K_CHANGE_LARGE, estimated_error=None, effective_sample_size=None, computational_cost=K_COST_STEADY, solver_status=SolverStatus.FAILED)


# CEP:WHAT: Builds diagnostics with an unresolved solver.
# CEP:WHY: The decompose and unresolved-stop cases need the unresolved status explicit.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: the unresolved tests below.
# CEP:SECURITY: no untrusted input.
def unresolved_diagnostics():
    return Diagnostics(inference_residual=K_RESIDUAL_LARGE, estimate_change=K_CHANGE_LARGE, estimated_error=None, effective_sample_size=None, computational_cost=K_COST_STEADY, solver_status=SolverStatus.UNRESOLVED)


# CEP:WHAT: Builds problem features of a low-degree polynomial with exact rational coefficients.
# CEP:WHY: The exact algebraic solution case needs a bounded-degree rational polynomial.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: the strategy tests below.
# CEP:SECURITY: no untrusted input.
def rational_polynomial_features():
    return ProblemFeatures(is_polynomial=True, polynomial_degree=K_TEST_DEGREE, exact_rational_coefficients=True, is_equality_claim=False, tolerance_tight=False, involves_division=False, symbolic_expression_size=K_SMALL_EXPRESSION_SIZE)


# CEP:WHAT: Builds problem features of a small non-polynomial with loose tolerance.
# CEP:WHY: The numeric solve case needs a non-polynomial problem without any earlier rule firing.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: the strategy tests below.
# CEP:SECURITY: no untrusted input.
def non_polynomial_features():
    return ProblemFeatures(is_polynomial=False, polynomial_degree=0, exact_rational_coefficients=False, is_equality_claim=False, tolerance_tight=False, involves_division=False, symbolic_expression_size=K_SMALL_EXPRESSION_SIZE)


# CEP:WHAT: Builds problem features of an equality claim over exact rationals.
# CEP:WHY: The formal proof case needs an equality claim the kernel could check.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: the strategy tests below.
# CEP:SECURITY: no untrusted input.
def rational_equality_features():
    return ProblemFeatures(is_polynomial=True, polynomial_degree=K_TEST_DEGREE, exact_rational_coefficients=True, is_equality_claim=True, tolerance_tight=False, involves_division=False, symbolic_expression_size=K_SMALL_EXPRESSION_SIZE)


# CEP:WHAT: A converged solver with a small residual stops with the recorded numerical-convergence reason.
# CEP:WHY: design.md section 34: numerical convergence is a stopping condition with a recorded reason.
# CEP:STATUS: complete
# CEP:FAILURE: Any other action or stop reason fails the test.
# CEP:ASSUMES: the budget is full.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_converged_small_residual_stops_with_numerical_convergence():
    decision = decide(converged_diagnostics(), full_budget())
    assert decision.action is Action.STOP
    assert decision.stop_reason is StopReason.NUMERICAL_CONVERGENCE
    assert decision.reason != ""
    assert decision.trace


# CEP:WHAT: An exhausted budget stops with the recorded budget-exhausted reason.
# CEP:WHY: design.md section 34: the exhausted computation budget is a stopping condition with a recorded reason.
# CEP:STATUS: complete
# CEP:FAILURE: Any other action or stop reason fails the test.
# CEP:ASSUMES: the solver is still running.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_exhausted_budget_stops_with_budget_exhaustion():
    decision = decide(running_diagnostics(), time_exhausted_budget())
    assert decision.action is Action.STOP
    assert decision.stop_reason is StopReason.BUDGET_EXHAUSTED
    assert decision.reason != ""
    assert decision.trace


# CEP:WHAT: A failed solver stops with the recorded solver-failure reason even with budget left.
# CEP:WHY: design.md section 34: solver failure is a stopping condition that outranks further spending.
# CEP:STATUS: complete
# CEP:FAILURE: Any other action or stop reason fails the test.
# CEP:ASSUMES: the budget is full.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_solver_failure_stops_even_with_budget():
    decision = decide(failed_diagnostics(), full_budget())
    assert decision.action is Action.STOP
    assert decision.stop_reason is StopReason.SOLVER_FAILURE
    assert K_SOLVER_FAILURE_MARKER in decision.reason


# CEP:WHAT: An estimated error above tolerance with precision budget left increases precision.
# CEP:WHY: design.md section 33: increasing numerical precision is the response to an error estimate beyond tolerance.
# CEP:STATUS: complete
# CEP:FAILURE: Any other action fails the test.
# CEP:ASSUMES: the precision budget is positive.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_large_error_increases_precision():
    diagnostics = Diagnostics(inference_residual=K_RESIDUAL_LARGE, estimate_change=K_CHANGE_SMALL, estimated_error=K_ERROR_LARGE, effective_sample_size=None, computational_cost=K_COST_STEADY, solver_status=SolverStatus.RUNNING)
    decision = decide(diagnostics, full_budget())
    assert decision.action is Action.INCREASE_PRECISION
    assert decision.stop_reason is None
    assert decision.trace


# CEP:WHAT: An effective sample size below the minimum with sample budget left allocates more samples.
# CEP:WHY: design.md section 33: allocating samples is the response to insufficient effective sample size.
# CEP:STATUS: complete
# CEP:FAILURE: Any other action fails the test.
# CEP:ASSUMES: the sample budget is positive.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_low_ess_increases_samples():
    diagnostics = Diagnostics(inference_residual=K_RESIDUAL_LARGE, estimate_change=K_CHANGE_SMALL, estimated_error=None, effective_sample_size=K_ESS_LOW, computational_cost=K_COST_STEADY, solver_status=SolverStatus.RUNNING)
    decision = decide(diagnostics, full_budget())
    assert decision.action is Action.INCREASE_SAMPLES
    assert decision.stop_reason is None


# CEP:WHAT: A residual above tolerance with iteration budget left increases iterations.
# CEP:WHY: design.md section 33: increasing the iteration count is the response to an unconverged residual.
# CEP:STATUS: complete
# CEP:FAILURE: Any other action fails the test.
# CEP:ASSUMES: the iteration budget is positive.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_large_residual_increases_iterations():
    decision = decide(running_diagnostics(), full_budget())
    assert decision.action is Action.INCREASE_ITERATIONS
    assert decision.stop_reason is None


# CEP:WHAT: An unresolved solver with budget left decomposes the problem.
# CEP:WHY: design.md section 33: decomposition is the response to an unresolved problem while resources remain.
# CEP:STATUS: complete
# CEP:FAILURE: Any other action fails the test.
# CEP:ASSUMES: the budget is full.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_unresolved_decomposes_with_budget():
    decision = decide(unresolved_diagnostics(), full_budget())
    assert decision.action is Action.DECOMPOSE
    assert decision.stop_reason is None


# CEP:WHAT: An unresolved solver with an exhausted budget stops with the recorded unresolved reason.
# CEP:WHY: design.md section 34: an unresolved problem is a distinct recorded stop from budget exhaustion.
# CEP:STATUS: complete
# CEP:FAILURE: Any other action or a budget-exhausted reason fails the test.
# CEP:ASSUMES: the budget is exhausted.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_unresolved_and_exhausted_stops_unresolved():
    decision = decide(unresolved_diagnostics(), time_exhausted_budget())
    assert decision.action is Action.STOP
    assert decision.stop_reason is StopReason.UNRESOLVED


# CEP:WHAT: Stabilized estimates with sufficient evidence stop with the recorded posterior-convergence reason.
# CEP:WHY: design.md section 34: posterior approximation convergence is a stopping condition distinct from numerical convergence.
# CEP:STATUS: complete
# CEP:FAILURE: Any other action or stop reason fails the test.
# CEP:ASSUMES: the solver has not declared convergence itself.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_stable_estimates_stop_with_posterior_convergence():
    diagnostics = Diagnostics(inference_residual=K_RESIDUAL_SMALL, estimate_change=K_CHANGE_SMALL, estimated_error=None, effective_sample_size=None, computational_cost=K_COST_STEADY, solver_status=SolverStatus.RUNNING)
    decision = decide(diagnostics, full_budget())
    assert decision.action is Action.STOP
    assert decision.stop_reason is StopReason.POSTERIOR_CONVERGENCE


# CEP:WHAT: A residual above tolerance with the iteration budget spent switches the method.
# CEP:WHY: design.md section 33: switching inference or solving methods is the response when more iterations cannot help.
# CEP:STATUS: complete
# CEP:FAILURE: Any other action, or a stop, fails the test.
# CEP:ASSUMES: samples and time remain, so the budget is not exhausted.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_residual_large_without_iterations_switches_method():
    decision = decide(running_diagnostics(), iteration_free_budget())
    assert decision.action is Action.SWITCH_METHOD
    assert decision.stop_reason is None


# CEP:WHAT: Diagnostics where no rule fires fall back to CONTINUE with the reason recorded and the completed trace, including the fallback entry.
# CEP:WHY: design.md section 35: the controller fallback must be an explicit, inspectable decision rather than silence; a small residual without solver convergence or stabilized estimates triggers no rule.
# CEP:STATUS: complete
# CEP:FAILURE: Any other action, a stop reason, or a trace without the fallback entry fails the test.
# CEP:ASSUMES: the budget is full and no earlier rule fires for these diagnostics.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_no_rule_fired_continues_with_completed_trace():
    diagnostics = Diagnostics(inference_residual=K_RESIDUAL_SMALL, estimate_change=K_CHANGE_LARGE, estimated_error=None, effective_sample_size=None, computational_cost=K_COST_STEADY, solver_status=SolverStatus.RUNNING)
    decision = decide(diagnostics, full_budget())
    assert decision.action is Action.CONTINUE
    assert decision.stop_reason is None
    assert decision.reason != ""
    assert len(decision.trace) == K_DECIDE_RULE_COUNT + 1


# CEP:WHAT: The decision trace records every rule evaluation in evaluation order and marks the fired rule.
# CEP:WHY: design.md section 35 requires inspectable decisions: the trace must show each rule, its order, and whether it fired, so the fired rule can be identified after the fact.
# CEP:STATUS: complete
# CEP:FAILURE: A trace with missing rules, unordered indices, or an unfired first entry on the solver-failure case fails the test.
# CEP:ASSUMES: the solver-failure diagnostics fire the first rule of the table.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_trace_records_every_rule_evaluation_in_order():
    decision = decide(failed_diagnostics(), full_budget())
    rule_indices = [entry.rule_index for entry in decision.trace]
    assert len(decision.trace) == K_DECIDE_RULE_COUNT
    assert rule_indices == list(range(1, K_DECIDE_RULE_COUNT + 1))
    assert decision.trace[0].description == K_RULE_SOLVER_FAILURE
    assert decision.trace[0].fired is True


# CEP:ID: CS-101
# CEP:WHAT: The budget remaining() helper subtracts spent records, clamps at zero, and the exhaustion predicate is explicit.
# CEP:WHY: design.md section 33: the controller decides against the remaining budget, so remaining and exhaustion must behave exactly.
# CEP:STATUS: complete
# CEP:FAILURE: Any component drift or wrong exhaustion verdict fails the test.
# CEP:ASSUMES: componentwise subtraction with clamping.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_budget_remaining_and_exhaustion():
    budget = default_budget()
    assert budget.remaining(no_spending()) == budget
    assert not budget.is_exhausted()
    half_spent = SpentRecord(time_spent_seconds=K_HALF_SPENT_SECONDS, memory_used_bytes=0, iterations_used=K_HALF_SPENT_ITERATIONS, samples_used=0, precision_bits_used=0, proof_attempts_used=0)
    remaining_budget = budget.remaining(half_spent)
    assert remaining_budget.iterations == K_TEST_ITERATIONS - K_HALF_SPENT_ITERATIONS
    assert remaining_budget.time_seconds == K_TEST_TIME_BUDGET - K_HALF_SPENT_SECONDS
    assert not remaining_budget.is_exhausted()
    spent_all = SpentRecord(time_spent_seconds=K_TEST_TIME_BUDGET, memory_used_bytes=0, iterations_used=K_TEST_ITERATIONS, samples_used=K_TEST_SAMPLES, precision_bits_used=0, proof_attempts_used=K_TEST_PROOF_ATTEMPTS)
    drained = budget.remaining(spent_all)
    assert drained.is_exhausted()
    assert drained.time_seconds == 0


# CEP:WHAT: A low-degree rational polynomial selects the exact algebraic solution first.
# CEP:WHY: design.md section 16: deterministic feature-based rules with exact methods preferred when available.
# CEP:STATUS: complete
# CEP:FAILURE: Any other strategy fails the test.
# CEP:ASSUMES: the features describe a bounded-degree rational polynomial.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_exact_algebraic_for_rational_polynomial():
    decision = select_math_strategy(rational_polynomial_features())
    assert decision.action is StrategyAction.EXACT_ALGEBRAIC_SOLUTION
    assert decision.reason != ""
    assert decision.trace


# CEP:WHAT: A non-polynomial problem with a loose tolerance selects the numeric solve.
# CEP:WHY: design.md section 16: numerical solving is the default numeric path for non-polynomial problems.
# CEP:STATUS: complete
# CEP:FAILURE: Any other strategy fails the test.
# CEP:ASSUMES: no earlier rule fires for these features.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_numeric_for_nonpolynomial_loose_tolerance():
    decision = select_math_strategy(non_polynomial_features())
    assert decision.action is StrategyAction.SOLVE_NUMERICALLY
    assert decision.reason != ""


# CEP:WHAT: An equality claim over exact rationals attempts the formal proof first.
# CEP:WHY: design.md sections 16 and 18: an equality claim is established by kernel acceptance, so the proof attempt precedes any algebraic shortcut.
# CEP:STATUS: complete
# CEP:FAILURE: Any other strategy fails the test.
# CEP:ASSUMES: the claim is stated over exact rationals.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_formal_proof_for_rational_equality_claim():
    decision = select_math_strategy(rational_equality_features())
    assert decision.action is StrategyAction.ATTEMPT_FORMAL_PROOF
    assert decision.trace


# CEP:WHAT: An equality claim without exact coefficients constructs a counterexample.
# CEP:WHY: design.md section 16: a non-exact equality claim is best attacked by a witness search.
# CEP:STATUS: complete
# CEP:FAILURE: Any other strategy fails the test.
# CEP:ASSUMES: the claim is not over exact rationals.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_counterexample_for_inexact_equality_claim():
    features = ProblemFeatures(is_polynomial=False, polynomial_degree=0, exact_rational_coefficients=False, is_equality_claim=True, tolerance_tight=False, involves_division=False, symbolic_expression_size=K_SMALL_EXPRESSION_SIZE)
    decision = select_math_strategy(features)
    assert decision.action is StrategyAction.CONSTRUCT_COUNTEREXAMPLE


# CEP:WHAT: A high-degree rational polynomial consults an independent solver.
# CEP:WHY: design.md section 16: beyond the exact algebraic degree limit, an independent check is the deterministic choice.
# CEP:STATUS: complete
# CEP:FAILURE: Any other strategy fails the test.
# CEP:ASSUMES: the degree exceeds the exact limit.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_independent_solver_for_high_degree_rational():
    features = ProblemFeatures(is_polynomial=True, polynomial_degree=K_HIGH_DEGREE, exact_rational_coefficients=True, is_equality_claim=False, tolerance_tight=False, involves_division=False, symbolic_expression_size=K_SMALL_EXPRESSION_SIZE)
    decision = select_math_strategy(features)
    assert decision.action is StrategyAction.USE_INDEPENDENT_SOLVER


# CEP:WHAT: An oversized expression is decomposed before anything else.
# CEP:WHY: design.md section 16: decomposition is the deterministic response to problem size.
# CEP:STATUS: complete
# CEP:FAILURE: Any other strategy fails the test.
# CEP:ASSUMES: the size exceeds the decompose limit.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_decompose_for_large_expressions():
    features = ProblemFeatures(is_polynomial=True, polynomial_degree=K_TEST_DEGREE, exact_rational_coefficients=True, is_equality_claim=False, tolerance_tight=False, involves_division=False, symbolic_expression_size=K_LARGE_EXPRESSION_SIZE)
    decision = select_math_strategy(features)
    assert decision.action is StrategyAction.DECOMPOSE


# CEP:WHAT: A medium-sized expression is symbolically simplified first.
# CEP:WHY: design.md section 16: simplification before solving is the deterministic response to expression size below the decompose limit.
# CEP:STATUS: complete
# CEP:FAILURE: Any other strategy fails the test.
# CEP:ASSUMES: the size is between the two limits.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_simplification_for_medium_expressions():
    features = ProblemFeatures(is_polynomial=False, polynomial_degree=0, exact_rational_coefficients=False, is_equality_claim=False, tolerance_tight=False, involves_division=False, symbolic_expression_size=K_MEDIUM_EXPRESSION_SIZE)
    decision = select_math_strategy(features)
    assert decision.action is StrategyAction.APPLY_SYMBOLIC_SIMPLIFICATION


# CEP:WHAT: A division outside exact arithmetic infers the needed assumptions.
# CEP:WHY: design.md section 16: the controller must request or infer additional assumptions rather than silently dropping domain conditions.
# CEP:STATUS: complete
# CEP:FAILURE: Any other strategy fails the test.
# CEP:ASSUMES: the problem involves division and non-exact coefficients.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_infer_assumptions_for_division():
    features = ProblemFeatures(is_polynomial=False, polynomial_degree=0, exact_rational_coefficients=False, is_equality_claim=False, tolerance_tight=False, involves_division=True, symbolic_expression_size=K_SMALL_EXPRESSION_SIZE)
    decision = select_math_strategy(features)
    assert decision.action is StrategyAction.INFER_ASSUMPTIONS


# CEP:WHAT: A tight tolerance on a non-polynomial problem changes the representation first.
# CEP:WHY: design.md section 16: changing the mathematical representation is the deterministic response when precision alone cannot reach a tight tolerance on a non-polynomial expression.
# CEP:STATUS: complete
# CEP:FAILURE: Any other strategy fails the test.
# CEP:ASSUMES: the tolerance is tight and the problem is non-polynomial.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_change_representation_for_tight_nonpolynomial():
    features = ProblemFeatures(is_polynomial=False, polynomial_degree=0, exact_rational_coefficients=False, is_equality_claim=False, tolerance_tight=True, involves_division=False, symbolic_expression_size=K_SMALL_EXPRESSION_SIZE)
    decision = select_math_strategy(features)
    assert decision.action is StrategyAction.CHANGE_REPRESENTATION


# CEP:WHAT: A tight tolerance on an inexact polynomial increases precision first.
# CEP:WHY: design.md section 16: precision selection is a deterministic strategy action for polynomial problems whose coefficients are not exact.
# CEP:STATUS: complete
# CEP:FAILURE: Any other strategy fails the test.
# CEP:ASSUMES: the tolerance is tight and the problem is an inexact polynomial.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_increase_precision_for_tight_polynomial():
    features = ProblemFeatures(is_polynomial=True, polynomial_degree=K_TEST_DEGREE, exact_rational_coefficients=False, is_equality_claim=False, tolerance_tight=True, involves_division=False, symbolic_expression_size=K_SMALL_EXPRESSION_SIZE)
    decision = select_math_strategy(features)
    assert decision.action is StrategyAction.INCREASE_PRECISION


# CEP:WHAT: The strategy selection is deterministic: identical features yield identical actions.
# CEP:WHY: design.md section 35: the early controller is deterministic and inspectable, so repeated decisions must agree.
# CEP:STATUS: complete
# CEP:FAILURE: Two different actions for identical features fail the test.
# CEP:ASSUMES: no state exists between calls.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_strategy_selection_is_deterministic():
    first = select_math_strategy(rational_polynomial_features())
    second = select_math_strategy(rational_polynomial_features())
    assert first.action is second.action
    assert first.reason == second.reason
    assert len(first.trace) == len(second.trace)


# CEP:WHAT: The strategy trace records every rule evaluation in evaluation order and marks the fired rule.
# CEP:WHY: design.md sections 16 and 35: the strategy selection is inspectable, so the trace must show all eleven rules in order with the fired rule identifiable.
# CEP:STATUS: complete
# CEP:FAILURE: A trace with missing rules, unordered indices, or an unfired first entry on the equality-claim case fails the test.
# CEP:ASSUMES: the rational equality features fire the first rule of the table.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_strategy_trace_records_every_rule_evaluation():
    decision = select_math_strategy(rational_equality_features())
    rule_indices = [entry.rule_index for entry in decision.trace]
    assert len(decision.trace) == K_STRATEGY_RULE_COUNT
    assert rule_indices == list(range(1, K_STRATEGY_RULE_COUNT + 1))
    assert decision.trace[0].fired is True
