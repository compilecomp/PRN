# CEP:FILE: benchmarks/math_suite_adapter.py
# CEP:WHAT: The thin lazy adapter between the mathematical benchmark suite (and the section 60 milestone experiment) and the prn_core.mathematics core: expression builders, exact and float evaluation, rewrite-with-conditions, differentiation, intervals, solvers, quadrature, optimization, discovery records, formal verification status, exact rational linear algebra, discrete mathematics (combinatorics, number theory, recurrences, graph properties), and the mathematics-to-probability bridge.
# CEP:WHY: design.md section 46 requires the PRN-MathBench suite and the section 60 experiment to exercise the mathematical core; the parallel-built mathematics package is imported lazily inside functions so the adapter never couples at import time, and every missing subsystem is a hard RuntimeError naming the module (no silent skips, per the CEP&CC no-silent-assumptions law); the formal category alone maps an absent Lean toolchain to the design.md section 19 UNSUPPORTED status instead of failing.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: every wrapper raises RuntimeError naming the missing prn_core.mathematics submodule when the parallel mathematics core is absent from disk; the formal wrapper returns UNSUPPORTED when the Lean toolchain is absent; solver wrappers propagate the math core's own typed failure statuses.
# CEP:ASSUMES: the mathematics core follows the stable module names prn_core.mathematics.expressions.ast, symbolic.algebra, symbolic.calculus, numerical.intervals, numerical.solvers, numerical.quadrature, numerical.optimization, formal.verification, discovery.conjectures, discovery.counterexamples, discovery.invariants, linear.matrix, discrete.combinatorics, discrete.number_theory, discrete.recurrences, discrete.graph_properties, integration.probability_math; adapter internals adapt to the concrete function names at integration time.
# CEP:COST: one lazy import per first call per subsystem; wrapper bodies are constant-time delegations.
# CEP:EVIDENCE: benchmarks/run_math_suite.py gate runs (with the mathematics core present) and experiments/exp02_math_core.py.
# CEP:SECURITY: no untrusted input.

"""Lazy adapter to the prn_core.mathematics core for PRN-MathBench.

The suite and the experiment call only the wrappers in this module. Every
wrapper imports its subsystem inside the function body so a missing parallel
module is reported at call time as a RuntimeError that names the module,
never as a silent skip.
"""

import importlib
from fractions import Fraction

# Expected module paths of the parallel mathematics core (design.md section 9.1
# repository structure; lazy imports keep these names out of import time).
K_MODULE_AST: str = "prn_core.mathematics.expressions.ast"
K_MODULE_DOMAINS: str = "prn_core.mathematics.expressions.domains"
K_MODULE_ALGEBRA: str = "prn_core.mathematics.symbolic.algebra"
K_MODULE_CALCULUS: str = "prn_core.mathematics.symbolic.calculus"
K_MODULE_INTERVALS: str = "prn_core.mathematics.numerical.intervals"
K_MODULE_SOLVERS: str = "prn_core.mathematics.numerical.solvers"
K_MODULE_QUADRATURE: str = "prn_core.mathematics.numerical.quadrature"
K_MODULE_OPTIMIZATION: str = "prn_core.mathematics.numerical.optimization"
K_MODULE_VERIFICATION: str = "prn_core.mathematics.formal.verification"
K_MODULE_CONJECTURES: str = "prn_core.mathematics.discovery.conjectures"
K_MODULE_COUNTEREXAMPLES: str = "prn_core.mathematics.discovery.counterexamples"
K_MODULE_INVARIANTS: str = "prn_core.mathematics.discovery.invariants"
K_MODULE_LINEAR: str = "prn_core.mathematics.linear.matrix"
K_MODULE_COMBINATORICS: str = "prn_core.mathematics.discrete.combinatorics"
K_MODULE_NUMBER_THEORY: str = "prn_core.mathematics.discrete.number_theory"
K_MODULE_RECURRENCES: str = "prn_core.mathematics.discrete.recurrences"
K_MODULE_GRAPHS: str = "prn_core.mathematics.discrete.graph_properties"
K_MODULE_PROBABILITY_MATH: str = "prn_core.mathematics.integration.probability_math"

# Verification status strings of design.md section 19 as used by this adapter.
K_STATUS_PROVEN: str = "PROVEN"
K_STATUS_UNKNOWN: str = "UNKNOWN"
K_STATUS_UNSUPPORTED: str = "UNSUPPORTED"


# CEP:WHAT: Lazily imports one mathematics-core module or raises a RuntimeError naming it.
# CEP:WHY: The adapter must never fail at import time of its own file, and a missing parallel subsystem must be a loud, named hard failure (no silent skips).
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError naming the missing module, chained from the ImportError.
# CEP:ASSUMES: module_path is one of the K_MODULE constants.
# CEP:COST: one importlib call on first use, then a cache hit.
# CEP:EVIDENCE: gate runs of benchmarks/run_math_suite.py.
# CEP:SECURITY: no untrusted input; module paths are repository constants.
def load_math_module(module_path):
    try:
        return importlib.import_module(module_path)
    except ImportError as error:
        raise RuntimeError(
            "mathematics core subsystem missing: "
            + module_path
            + " (parallel task not present on disk)"
        ) from error


# CEP:WHAT: Builds an exact literal expression node from a fractions.Fraction.
# CEP:WHY: The algebra identity problems need exact rational literals (design.md section 13.1 exact arithmetic), so the AST constructors are wrapped here instead of being scattered through the suite.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the expressions AST module is missing.
# CEP:ASSUMES: value is a fractions.Fraction.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py algebra category.
# CEP:SECURITY: no untrusted input.
def literal(value):
    ast = load_math_module(K_MODULE_AST)
    return ast.Literal(value)


# CEP:WHAT: Builds a free-variable expression node by name at the real type.
# CEP:WHY: Polynomial and rewrite problems are stated over named variables; the node carries the widest numeric kind so rational probes and sqrt forms both type-check; the wrapper keeps the suite free of AST constructor calls.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the expressions AST module is missing.
# CEP:ASSUMES: name is a short ASCII identifier.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py algebra category.
# CEP:SECURITY: no untrusted input.
def variable(name):
    ast = load_math_module(K_MODULE_AST)
    return ast.Var(name, ast.K_REAL_TYPE)


# CEP:WHAT: Builds the binary arithmetic expressions (add, subtract, multiply, divide) through one shared constructor path.
# CEP:WHY: The four arithmetic operators of design.md section 13 share one AST node kind (Binary with an operator symbol); one wrapper path keeps later API adaptation to a single place.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the expressions AST module is missing.
# CEP:ASSUMES: operands are math-core expression nodes.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py algebra and calculus categories.
# CEP:SECURITY: no untrusted input.
def add(left, right):
    ast = load_math_module(K_MODULE_AST)
    return ast.Binary(ast.BinaryOp.ADD, left, right)


# CEP:WHAT: Builds the subtraction expression of two nodes.
# CEP:WHY: One of the four arithmetic operators of design.md section 13 shared by the suite's polynomial and rational problems.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the expressions AST module is missing.
# CEP:ASSUMES: operands are math-core expression nodes.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py algebra category.
# CEP:SECURITY: no untrusted input.
def subtract(left, right):
    ast = load_math_module(K_MODULE_AST)
    return ast.Binary(ast.BinaryOp.SUB, left, right)


# CEP:WHAT: Builds the multiplication expression of two nodes.
# CEP:WHY: One of the four arithmetic operators of design.md section 13 shared by the suite's polynomial and derivative problems.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the expressions AST module is missing.
# CEP:ASSUMES: operands are math-core expression nodes.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py algebra and calculus categories.
# CEP:SECURITY: no untrusted input.
def multiply(left, right):
    ast = load_math_module(K_MODULE_AST)
    return ast.Binary(ast.BinaryOp.MUL, left, right)


# CEP:WHAT: Builds the division expression of two nodes.
# CEP:WHY: The rational rewrite problem of design.md section 60 is a quotient whose pole at x = 1 must be recorded as a rewrite condition.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the expressions AST module is missing.
# CEP:ASSUMES: operands are math-core expression nodes.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py algebra category.
# CEP:SECURITY: no untrusted input.
def divide(left, right):
    ast = load_math_module(K_MODULE_AST)
    return ast.Binary(ast.BinaryOp.DIV, left, right)


# CEP:WHAT: Builds an integer power expression with the exponent given as a Fraction.
# CEP:WHY: The polynomial problems need x squared and x cubed terms; the AST stores integer exponents, so the wrapper converts the exact Fraction coefficient the suite carries.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the expressions AST module is missing.
# CEP:ASSUMES: exponent is an integral fractions.Fraction.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py algebra and calculus categories.
# CEP:SECURITY: no untrusted input.
def power(base, exponent):
    ast = load_math_module(K_MODULE_AST)
    return ast.Power(base, int(exponent))


# CEP:WHAT: Builds a square-root function call expression.
# CEP:WHY: The section 60 normalization problem sqrt(x squared) = abs(x) needs the sqrt function node; the wrapper adapts the AST's function-call constructor.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the expressions AST module is missing.
# CEP:ASSUMES: the AST supports the sqrt function name.
# CEP:COST: constant.
# CEP:EVIDENCE: experiments/exp02_math_core.py problem 2.
# CEP:SECURITY: no untrusted input.
def sqrt_term(operand):
    ast = load_math_module(K_MODULE_AST)
    return ast.FuncCall(ast.FuncName.SQRT, operand)


# CEP:WHAT: Renders one expression node as a human-readable string.
# CEP:WHY: The suite and experiment print the expressions they check (design.md section 49 experiment records); the wrapper adapts the core's own rendering if one exists and falls back to the node's repr.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the expressions AST module is missing.
# CEP:ASSUMES: node is a math-core expression.
# CEP:COST: linear in expression size.
# CEP:EVIDENCE: experiments/exp02_math_core.py.
# CEP:SECURITY: no untrusted input.
def describe(node):
    ast = load_math_module(K_MODULE_AST)
    return ast.render_expression(node)


# CEP:WHAT: Exactly evaluates one expression under a Fraction environment to a Fraction.
# CEP:WHY: design.md section 13.1 makes exact rational arithmetic the primary reference semantics for the algebra checks; the wrapper delegates to the symbolic algebra exact evaluator.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the algebra module is missing; the evaluator's own exception (for example division by zero at a pole) propagates.
# CEP:ASSUMES: environment maps variable names to fractions.Fraction values.
# CEP:COST: linear in expression size.
# CEP:EVIDENCE: benchmarks/run_math_suite.py algebra and calculus categories.
# CEP:SECURITY: no untrusted input.
def exact_value(expression, environment):
    algebra = load_math_module(K_MODULE_ALGEBRA)
    return algebra.evaluate_exact(expression, environment)


# CEP:WHAT: Float-evaluates one expression under a Fraction environment through the core's float backend, returning the float value.
# CEP:WHY: design.md section 38 requires the float backend as a separate traversal of the exact representation; the calculus secondary reference consumes this backend's value.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the algebra module is missing; the evaluator's own domain failures propagate.
# CEP:ASSUMES: environment maps variable names to exact Fractions.
# CEP:COST: linear in expression size.
# CEP:EVIDENCE: benchmarks/run_math_suite.py calculus category.
# CEP:SECURITY: no untrusted input.
def float_value(expression, environment):
    algebra = load_math_module(K_MODULE_ALGEBRA)
    return algebra.evaluate_float(expression, environment)


# CEP:WHAT: Rewrites (simplifies) one expression under an optional assumption tuple, returning the rewritten expression together with its recorded preconditions.
# CEP:WHY: design.md section 13.2 requires assumption-aware simplification whose rewrite preconditions are recorded (the x != 1 pole of the section 60 rational rewrite); the wrapper normalizes the core's (expression, conditions) result.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the algebra module is missing; the core's DomainViolation for invalid literal operations propagates.
# CEP:ASSUMES: the core's simplify_expression returns (expression, conditions) and accepts an assumption iterable.
# CEP:COST: bounded by the rewrite pass limit.
# CEP:EVIDENCE: benchmarks/run_math_suite.py algebra category; experiments/exp02_math_core.py problems 2 and 3.
# CEP:SECURITY: no untrusted input.
def rewrite(expression, assumptions=None):
    algebra = load_math_module(K_MODULE_ALGEBRA)
    if assumptions is None:
        return algebra.simplify_expression(expression, ())
    return algebra.simplify_expression(expression, assumptions)


# CEP:WHAT: Builds the nonnegative assumption condition on one variable node for assumption-aware rewrites.
# CEP:WHY: design.md section 60's second anchor (x at least zero implies sqrt(x squared) = x) needs the assumption form the core's absolute-value rewriter consumes.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the domains module is missing.
# CEP:ASSUMES: the subject is the variable node the rewrite is conditioned on.
# CEP:COST: constant.
# CEP:EVIDENCE: experiments/exp02_math_core.py problem 2.
# CEP:SECURITY: no untrusted input.
def nonneg_assumption(variable):
    domains = load_math_module(K_MODULE_DOMAINS)
    return domains.Nonneg(subject=variable)


# CEP:WHAT: Checks whether two expressions are equal under the core's equality semantics.
# CEP:WHY: design.md section 46 requires equivalence checking as a mathematics metric; the wrapper delegates the decision to the core and reports it verbatim.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the algebra module is missing.
# CEP:ASSUMES: both nodes are math-core expressions.
# CEP:COST: solver-dependent.
# CEP:EVIDENCE: benchmarks/run_math_suite.py algebra category.
# CEP:SECURITY: no untrusted input.
def expressions_equal(left, right):
    algebra = load_math_module(K_MODULE_ALGEBRA)
    return bool(algebra.equal_after_simplification(left, right, ()))


# CEP:WHAT: Reports whether exact evaluation of the expression under the environment raises (for example at a domain pole).
# CEP:WHY: Domain preservation (design.md section 13.2) is demonstrated by the original expression failing exactly at the excluded point while the rewrite remains defined; the wrapper localizes the exception families the core evaluators raise (division by zero plus the core's own DomainViolation and InexactResultError).
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the algebra module is missing.
# CEP:ASSUMES: the core raises the arithmetic family, DomainViolation, or InexactResultError on poles.
# CEP:COST: one evaluation.
# CEP:EVIDENCE: benchmarks/run_math_suite.py algebra category pole check.
# CEP:SECURITY: no untrusted input.
def evaluation_raises(expression, environment):
    algebra = load_math_module(K_MODULE_ALGEBRA)
    domains = load_math_module(K_MODULE_DOMAINS)
    failure_family = (ZeroDivisionError, ValueError, ArithmeticError, domains.DomainViolation, domains.InexactResultError)
    try:
        algebra.evaluate_exact(expression, environment)
    except failure_family:
        return True
    return False


# CEP:WHAT: Symbolically differentiates one expression with respect to a named variable.
# CEP:WHY: design.md section 14 lists differentiation among the calculus categories and section 60 fixes d/dx(x cubed plus 2x) as the regression problem; the wrapper delegates to the symbolic calculus module.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the calculus module is missing; unsupported derivatives propagate the core's failure status.
# CEP:ASSUMES: polynomial expressions over the named variable.
# CEP:COST: solver-dependent.
# CEP:EVIDENCE: benchmarks/run_math_suite.py calculus category; experiments/exp02_math_core.py problem 4.
# CEP:SECURITY: no untrusted input.
def differentiate(expression, variable_name):
    calculus = load_math_module(K_MODULE_CALCULUS)
    return calculus.differentiate(expression, variable_name)


# CEP:WHAT: Constructs one interval from its endpoints.
# CEP:WHY: design.md section 15.2 interval arithmetic is the enclosure substrate of the interval category; the wrapper adapts the core's Interval construction.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the intervals module is missing.
# CEP:ASSUMES: endpoints are floats with low below high.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py interval category.
# CEP:SECURITY: no untrusted input.
def make_interval(low, high):
    intervals = load_math_module(K_MODULE_INTERVALS)
    return intervals.Interval(low, high)


# CEP:WHAT: Reports whether the interval encloses the value.
# CEP:WHY: The section 15.2 regression ([1.99, 2.01] contains 2 but is not a singleton) is an enclosure property; the wrapper adapts the core's containment check.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the intervals module is missing.
# CEP:ASSUMES: value is a float.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py interval category.
# CEP:SECURITY: no untrusted input.
def interval_contains(interval, value):
    load_math_module(K_MODULE_INTERVALS)
    return bool(interval.contains(value))


# CEP:WHAT: Reports whether the interval is a singleton (zero width).
# CEP:WHY: design.md section 15.2's mandate that an enclosure must never be read as equality: [1.99, 2.01] contains 2 without meaning x = 2; the wrapper adapts the core's singleton check.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the intervals module is missing.
# CEP:ASSUMES: interval built through make_interval.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py interval category.
# CEP:SECURITY: no untrusted input.
def interval_is_singleton(interval):
    load_math_module(K_MODULE_INTERVALS)
    return bool(interval.is_degenerate())


# CEP:WHAT: Interval subtraction and multiplication (enclosure arithmetic).
# CEP:WHY: The soundness spot checks compare the core's interval operations against exhaustive float grids; the wrappers adapt the core's operation entry points.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the intervals module is missing.
# CEP:ASSUMES: intervals built through make_interval.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py interval category.
# CEP:SECURITY: no untrusted input.
def interval_subtract(first, second):
    load_math_module(K_MODULE_INTERVALS)
    return first.sub(second)


# CEP:WHAT: Interval multiplication (enclosure arithmetic).
# CEP:WHY: The soundness spot checks compare the core's interval product against exhaustive float grids.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the intervals module is missing.
# CEP:ASSUMES: intervals built through make_interval.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py interval category.
# CEP:SECURITY: no untrusted input.
def interval_multiply(first, second):
    load_math_module(K_MODULE_INTERVALS)
    return first.mul(second)


# CEP:WHAT: Bisects one root of a plain callable on a bracketing interval and returns the root.
# CEP:WHY: design.md section 46 numerical category requires root finding; the independent reference is scipy.optimize.brentq per section 47; the wrapper adapts the core's typed solver result.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the solvers module is missing; a non-bracketing interval propagates the core's typed failure.
# CEP:ASSUMES: the callable is continuous with a sign change on the bracket.
# CEP:COST: logarithmic in the tolerance.
# CEP:EVIDENCE: benchmarks/run_math_suite.py numerical category.
# CEP:SECURITY: no untrusted input.
def bisection_root(function, low, high):
    solvers = load_math_module(K_MODULE_SOLVERS)
    result = solvers.bisect_root(function, low, high)
    return result.root_interval.midpoint()


# CEP:WHAT: Integrates one plain callable over an interval and returns the value.
# CEP:WHY: design.md section 46 numerical category requires numerical integration checked against the exact Fraction integral; the wrapper adapts the core's quadrature result.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the quadrature module is missing.
# CEP:ASSUMES: the callable is Riemann integrable on the interval.
# CEP:COST: rule-dependent.
# CEP:EVIDENCE: benchmarks/run_math_suite.py numerical category.
# CEP:SECURITY: no untrusted input.
def quadrature_value(function, low, high, subintervals):
    quadrature = load_math_module(K_MODULE_QUADRATURE)
    result = quadrature.midpoint_rule(function, low, high, subintervals=subintervals)
    return result.value


# CEP:WHAT: Minimizes one unimodal callable on an interval by golden-section search and returns the minimizer.
# CEP:WHY: design.md section 46 numerical category requires optimization checked against the analytic minimizer; the wrapper adapts the core's optimizer result.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the optimization module is missing.
# CEP:ASSUMES: the callable is unimodal on the interval.
# CEP:COST: logarithmic in the tolerance.
# CEP:EVIDENCE: benchmarks/run_math_suite.py numerical category.
# CEP:SECURITY: no untrusted input.
def golden_section_minimum(function, low, high):
    optimization = load_math_module(K_MODULE_OPTIMIZATION)
    result = optimization.golden_section_minimize(function, low, high)
    return result.bracket.midpoint()


# CEP:WHAT: Verifies the section 60 rewrite rule (the guarded rational rewrite) through the Lean kernel interface and returns the design.md section 19 status name: PROVEN, UNKNOWN, or UNSUPPORTED.
# CEP:WHY: design.md section 60 fixes the rational rewrite regression and the formal category of section 46 requires rewrite-rule verification whose status is never inflated (Unknown never becomes Proven); the core's verification entry point already maps an absent toolchain (lake not on PATH) to the section 19 UNSUPPORTED status, which the gate treats as continue, not failure.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the verification module is missing (a missing subsystem is a hard failure, distinct from a missing toolchain, which returns UNSUPPORTED).
# CEP:ASSUMES: the core's verify_section60_regression returns a VerificationOutcome whose status names are the section 19 vocabulary.
# CEP:COST: one Lean kernel invocation when the toolchain is present; one bounded probe otherwise.
# CEP:EVIDENCE: the two gate runs of benchmarks/run_math_suite.py (with and without the elan path on PATH).
# CEP:SECURITY: no untrusted input; the Lean invocation runs repository-trusted proof sources only.
def verify_rational_rewrite_status():
    verification = load_math_module(K_MODULE_VERIFICATION)
    outcome = verification.verify_section60_regression()
    return outcome.status.name


# CEP:WHAT: Bounded counterexample search over a boolean claim on the integer domain below the bound, returning the refuting witness or None.
# CEP:WHY: design.md section 23 discovery requires bounded counterexample search that refutes false identities at a witness; the wrapper builds the exact Fraction search domain for the core's exhaustive search so the suite's reference brute force stays independent.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the counterexamples module is missing.
# CEP:ASSUMES: the claim callable accepts one fractions.Fraction and returns a bool.
# CEP:COST: linear in the bound.
# CEP:EVIDENCE: benchmarks/run_math_suite.py discovery category.
# CEP:SECURITY: no untrusted input.
def search_counterexample(claim, bound):
    counterexamples = load_math_module(K_MODULE_COUNTEREXAMPLES)
    domain = [Fraction(n) for n in range(bound)]
    record = counterexamples.bounded_counterexample_search(
        claim, domain, "suite counterexample claim"
    )
    if record is None:
        return None
    return getattr(record, "witness", None)


# CEP:WHAT: Generates the identity candidates over the integer sample points below the bound and returns the surviving sum-of-odd-numbers conjecture record.
# CEP:WHY: design.md section 23 requires conjecture records that stay CONJECTURE until formally proven; the benchmark must show the odd-sum identity is never reported as proven while evidence accumulates over the declared sample points.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the conjectures module is missing or the odd-sum identity does not survive as a CONJECTURE record.
# CEP:ASSUMES: the core's enumeration accepts the sample-point override.
# CEP:COST: grid times families cubed times sample-point evaluations.
# CEP:EVIDENCE: benchmarks/run_math_suite.py discovery category.
# CEP:SECURITY: no untrusted input.
def odd_sums_conjecture(bound):
    conjectures = load_math_module(K_MODULE_CONJECTURES)
    sample_points = list(range(bound))
    records = conjectures.generate_polynomial_identity_candidates(sample_points=sample_points)
    for record in records:
        statement = record.statement_text
        odd_sum_present = "odd_cumulative" in statement and "square" in statement
        if odd_sum_present and record.status is conjectures.ConjectureStatus.CONJECTURE:
            return record
    raise RuntimeError("the sum-of-odd-numbers identity did not survive as a CONJECTURE record")


# CEP:WHAT: Extracts the human-readable status of a conjecture record (for example CONJECTURE or REFUTED).
# CEP:WHY: The discovery gate must assert the sum-of-odd-numbers identity was never converted to PROVEN without proof, per design.md section 19's status discipline.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the conjectures module is missing.
# CEP:ASSUMES: record came from odd_sums_conjecture.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py discovery category.
# CEP:SECURITY: no untrusted input.
def conjecture_status(record):
    return record.status.name


# CEP:WHAT: Extracts the recorded evidence of a conjecture record as text.
# CEP:WHY: design.md section 23 requires evidence to be recorded with conjectures; the gate prints the evidence line of the never-proven identity.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the conjectures module is missing.
# CEP:ASSUMES: record came from odd_sums_conjecture.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/run_math_suite.py discovery category.
# CEP:SECURITY: no untrusted input.
def conjecture_evidence_text(record):
    point_count = len(record.evidence)
    return f"{record.statement_text} (verified at {point_count} sample points)"


# CEP:ID: CS-115
# CEP:WHAT: Detects the invariant of one fixed integer sequence through the core's detector chain, returning the (statement, status-name) pair or None when nothing fires.
# CEP:WHY: design.md section 23 requires sequence invariant detection that stays a CONJECTURE over the observed prefix; the benchmark compares the detection against an independent brute-force check of the sequence's defining property.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the invariants module is missing.
# CEP:ASSUMES: the core's detect_invariant accepts a fixed integer sequence and returns an InvariantConjecture or None.
# CEP:COST: linear in sequence length per detector.
# CEP:EVIDENCE: benchmarks/run_math_suite.py discovery category.
# CEP:SECURITY: no untrusted input.
def detect_sequence_invariant(sequence):
    invariants = load_math_module(K_MODULE_INVARIANTS)
    record = invariants.detect_invariant(sequence)
    if record is None:
        return None
    return (record.statement_text, record.status.name)


# CEP:WHAT: Builds an exact Fraction matrix from integer rows through the linear module's constructor.
# CEP:WHY: design.md section 46 PRN-Math-Linear needs exact rational matrix fixtures; the wrapper keeps the suite free of direct constructor calls and reports a missing linear module loudly.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the linear module is missing; ValueError from the constructor on ragged or non-integer-like rows.
# CEP:ASSUMES: rows is a rectangular list of lists of int or str or Fraction entries.
# CEP:COST: quadratic in entries.
# CEP:EVIDENCE: benchmarks/math_category_linear.py linear category.
# CEP:SECURITY: no untrusted input.
def fraction_matrix(rows):
    linear = load_math_module(K_MODULE_LINEAR)
    return linear.matrix_from_rows(rows)


# CEP:WHAT: Returns the exact Fraction determinant of one exact matrix.
# CEP:WHY: design.md section 46 PRN-Math-Linear requires exact determinants checked against an independent NumPy reference (section 47).
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the linear module is missing; ValueError from the core on non-square input.
# CEP:ASSUMES: matrix is a square Fraction matrix from fraction_matrix.
# CEP:COST: cubic in dimension.
# CEP:EVIDENCE: benchmarks/math_category_linear.py linear category.
# CEP:SECURITY: no untrusted input.
def matrix_determinant(matrix):
    linear = load_math_module(K_MODULE_LINEAR)
    return linear.matrix_determinant(matrix)


# CEP:WHAT: Returns the exact Fraction inverse of one square matrix.
# CEP:WHY: design.md section 46 PRN-Math-Linear requires exact inverses checked against the NumPy reference.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the linear module is missing; ValueError from the core on singular or non-square input.
# CEP:ASSUMES: matrix is a square nonsingular Fraction matrix.
# CEP:COST: cubic in dimension.
# CEP:EVIDENCE: benchmarks/math_category_linear.py linear category.
# CEP:SECURITY: no untrusted input.
def matrix_inverse(matrix):
    linear = load_math_module(K_MODULE_LINEAR)
    return linear.matrix_inverse(matrix)


# CEP:WHAT: Returns the exact rank of one Fraction matrix.
# CEP:WHY: design.md section 46 PRN-Math-Linear requires rank determination checked against the NumPy reference.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the linear module is missing.
# CEP:ASSUMES: matrix is a rectangular Fraction matrix.
# CEP:COST: cubic in the smaller dimension.
# CEP:EVIDENCE: benchmarks/math_category_linear.py linear category.
# CEP:SECURITY: no untrusted input.
def matrix_rank(matrix):
    linear = load_math_module(K_MODULE_LINEAR)
    return linear.matrix_rank(matrix)


# CEP:WHAT: Solves one exact square linear system and returns the exact Fraction solution vector.
# CEP:WHY: design.md section 46 PRN-Math-Linear requires exact linear systems checked against the NumPy solver.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the linear module is missing; ValueError from the core on dimension mismatch or singularity.
# CEP:ASSUMES: matrix is square and vector matches its dimension.
# CEP:COST: cubic in dimension.
# CEP:EVIDENCE: benchmarks/math_category_linear.py linear category.
# CEP:SECURITY: no untrusted input.
def solve_linear_system(matrix, vector):
    linear = load_math_module(K_MODULE_LINEAR)
    return linear.solve_linear_system(matrix, vector)


# CEP:WHAT: Returns the exact Fraction matrix product of two conforming matrices.
# CEP:WHY: design.md section 46 PRN-Math-Linear requires matrix multiplication checked against the NumPy reference.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the linear module is missing; ValueError from the core on inner-dimension mismatch.
# CEP:ASSUMES: inner dimensions match.
# CEP:COST: cubic in the shared dimension.
# CEP:EVIDENCE: benchmarks/math_category_linear.py linear category.
# CEP:SECURITY: no untrusted input.
def matrix_product(left, right):
    linear = load_math_module(K_MODULE_LINEAR)
    return linear.matrix_product(left, right)


# CEP:WHAT: Returns the exact factorial of one non-negative integer.
# CEP:WHY: design.md section 46 PRN-Math-Discrete requires exact combinatorics checked against an independent stdlib reference (section 47).
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the combinatorics module is missing; ValueError from the core on negative input.
# CEP:ASSUMES: n is a non-negative int.
# CEP:COST: linear in n with unbounded exact integers.
# CEP:EVIDENCE: benchmarks/math_category_discrete.py discrete category.
# CEP:SECURITY: no untrusted input.
def factorial_exact(n):
    combinatorics = load_math_module(K_MODULE_COMBINATORICS)
    return combinatorics.factorial_exact(n)


# CEP:WHAT: Returns the exact binomial coefficient n choose k.
# CEP:WHY: design.md section 46 PRN-Math-Discrete requires exact combinatorics checked against the independent stdlib reference.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the combinatorics module is missing; ValueError from the core on negative arguments.
# CEP:ASSUMES: n and k are non-negative ints; k greater than n yields the documented zero.
# CEP:COST: linear in the smaller of k and n minus k.
# CEP:EVIDENCE: benchmarks/math_category_discrete.py discrete category.
# CEP:SECURITY: no untrusted input.
def binomial_exact(n, k):
    combinatorics = load_math_module(K_MODULE_COMBINATORICS)
    return combinatorics.binomial_exact(n, k)


# CEP:WHAT: Returns the exact greatest common divisor of two integers.
# CEP:WHY: design.md section 46 PRN-Math-Discrete requires number-theoretic computation checked against the independent stdlib reference.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the number theory module is missing.
# CEP:ASSUMES: inputs are ints; sign handling follows the core's documented absolute-value convention.
# CEP:COST: logarithmic in the smaller absolute value.
# CEP:EVIDENCE: benchmarks/math_category_discrete.py discrete category.
# CEP:SECURITY: no untrusted input.
def gcd_exact(a, b):
    number_theory = load_math_module(K_MODULE_NUMBER_THEORY)
    return number_theory.gcd_exact(a, b)


# CEP:WHAT: Returns the exact modular inverse of one value under one modulus.
# CEP:WHY: design.md section 46 PRN-Math-Discrete requires modular arithmetic checked against an independent brute-force reference.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the number theory module is missing; ValueError from the core when the modulus or coprimality contract is violated.
# CEP:ASSUMES: value and modulus are ints with modulus greater than one and gcd one.
# CEP:COST: Euclidean.
# CEP:EVIDENCE: benchmarks/math_category_discrete.py discrete category.
# CEP:SECURITY: no untrusted input.
def modular_inverse(value, modulus):
    number_theory = load_math_module(K_MODULE_NUMBER_THEORY)
    return number_theory.modular_inverse(value, modulus)


# CEP:WHAT: Returns the exact primality verdict of one integer.
# CEP:WHY: design.md section 46 PRN-Math-Discrete requires number-theoretic computation checked against the suite's independent trial-division reference.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the number theory module is missing.
# CEP:ASSUMES: value is an int.
# CEP:COST: trial division to the square root.
# CEP:EVIDENCE: benchmarks/math_category_discrete.py discrete category.
# CEP:SECURITY: no untrusted input.
def is_prime_exact(value):
    number_theory = load_math_module(K_MODULE_NUMBER_THEORY)
    return number_theory.is_prime_exact(value)


# CEP:WHAT: Returns the exact term at one index of an integer linear recurrence.
# CEP:WHY: design.md section 46 PRN-Math-Discrete requires recurrences checked against an independent term-by-term reference.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the recurrences module is missing; ValueError from the core on contract violations.
# CEP:ASSUMES: coefficients are oldest-first per the core's documented convention.
# CEP:COST: linear in index.
# CEP:EVIDENCE: benchmarks/math_category_discrete.py discrete category.
# CEP:SECURITY: no untrusted input.
def linear_recurrence_term(coefficients, initial_terms, index):
    recurrences = load_math_module(K_MODULE_RECURRENCES)
    return recurrences.linear_recurrence_term(coefficients, initial_terms, index)


# CEP:WHAT: Returns the degree sequence of one 0/1 adjacency matrix.
# CEP:WHY: design.md section 46 PRN-Math-Discrete requires graph properties checked against an independent hand-computed reference.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the graph module is missing; ValueError from the core's adjacency validation.
# CEP:ASSUMES: adjacency is square, symmetric, zero-diagonal, 0/1 entries.
# CEP:COST: quadratic in vertex count.
# CEP:EVIDENCE: benchmarks/math_category_discrete.py discrete category.
# CEP:SECURITY: no untrusted input.
def degrees_from_adjacency(adjacency):
    graphs = load_math_module(K_MODULE_GRAPHS)
    return graphs.degrees_from_adjacency(adjacency)


# CEP:WHAT: Returns the edge count implied by one degree sequence via the handshake lemma.
# CEP:WHY: design.md section 46 PRN-Math-Discrete requires graph properties; the wrapper exposes the core's odd-sum explicit failure to the gate.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the graph module is missing; ValueError from the core when the degree sum is odd.
# CEP:ASSUMES: degrees are non-negative ints with an even sum.
# CEP:COST: linear in vertex count.
# CEP:EVIDENCE: benchmarks/math_category_discrete.py discrete category.
# CEP:SECURITY: no untrusted input.
def edge_count_from_degrees(degrees):
    graphs = load_math_module(K_MODULE_GRAPHS)
    return graphs.edge_count_from_degrees(degrees)


# CEP:WHAT: Returns the exact marginal P(C=1) of the three-variable chain derived through the expression AST.
# CEP:WHY: design.md section 27 requires probabilistic mathematical reasoning through the mathematical core; the applied category checks the derived marginal against an independent Fraction reference.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the probability_math module is missing; ValueError from the core on out-of-range inputs.
# CEP:ASSUMES: the five parameters are Fractions in the unit interval.
# CEP:COST: constant expression construction and exact evaluation.
# CEP:EVIDENCE: benchmarks/math_category_applied.py applied category.
# CEP:SECURITY: no untrusted input.
def chain_marginal_probability(prior_one, cpt_b_given_a1, cpt_b_given_a0, cpt_c_given_b1, cpt_c_given_b0):
    probability_math = load_math_module(K_MODULE_PROBABILITY_MATH)
    return probability_math.chain_marginal_probability(
        prior_one, cpt_b_given_a1, cpt_b_given_a0, cpt_c_given_b1, cpt_c_given_b0
    )


# CEP:WHAT: Returns the exact joint P(A=1, C=1) of the three-variable chain derived through the expression AST.
# CEP:WHY: design.md section 27 requires posterior-relationship derivation through the mathematical core; the applied category checks the joint against an independent Fraction reference.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the probability_math module is missing; ValueError from the core on out-of-range inputs.
# CEP:ASSUMES: the five parameters are Fractions in the unit interval.
# CEP:COST: constant expression construction and exact evaluation.
# CEP:EVIDENCE: benchmarks/math_category_applied.py applied category.
# CEP:SECURITY: no untrusted input.
def joint_marginal_probability(prior_one, cpt_b_given_a1, cpt_b_given_a0, cpt_c_given_b1, cpt_c_given_b0):
    probability_math = load_math_module(K_MODULE_PROBABILITY_MATH)
    return probability_math.joint_marginal_probability(
        prior_one, cpt_b_given_a1, cpt_b_given_a0, cpt_c_given_b1, cpt_c_given_b0
    )


# CEP:WHAT: Returns the exact conditional probability joint over marginal with the core's zero-marginal failure.
# CEP:WHY: design.md section 27 requires conditional-distribution derivation; the wrapper propagates the explicit zero-division failure instead of silently defaulting.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the probability_math module is missing; ValueError from the core on a zero marginal.
# CEP:ASSUMES: both arguments are Fractions with a nonzero marginal.
# CEP:COST: constant.
# CEP:EVIDENCE: benchmarks/math_category_applied.py applied category.
# CEP:SECURITY: no untrusted input.
def conditional_probability(joint_probability, marginal_probability):
    probability_math = load_math_module(K_MODULE_PROBABILITY_MATH)
    return probability_math.conditional_probability(
        joint_probability, marginal_probability
    )


# CEP:WHAT: Returns the exact expectation of values under an exactly normalized probability list.
# CEP:WHY: design.md section 27 requires mathematical analysis of probabilistic models; the applied category checks the exact expectation against an independent Fraction reference.
# CEP:STATUS: complete
# CEP:FAILURE: RuntimeError when the probability_math module is missing; ValueError from the core on length, sign, or normalization violations.
# CEP:ASSUMES: equal-length lists with probabilities summing to exactly one.
# CEP:COST: linear in values.
# CEP:EVIDENCE: benchmarks/math_category_applied.py applied category.
# CEP:SECURITY: no untrusted input.
def expectation_exact(values, probabilities):
    probability_math = load_math_module(K_MODULE_PROBABILITY_MATH)
    return probability_math.expectation_exact(values, probabilities)
