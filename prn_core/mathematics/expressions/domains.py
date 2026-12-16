# CEP:FILE: prn_core/mathematics/expressions/domains.py
# CEP:WHAT: The DomainCondition algebra (NeZero, Pos, Nonneg, And, Or, Not), exact evaluation of conditions against Fraction valuations, collection of an expression's domain requirements, a grid-level sampling rejection checker, and implication checking for the decidable fragment.
# CEP:WHY: design.md sections 12 and 13 require every expression to carry explicit domain restrictions (log requires a positive argument, division requires a nonzero denominator, sqrt requires a nonnegative argument), and design.md section 14 requires every transformation to report preconditions; the no-silent-assumptions law forbids reading sampling as proof of validity.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: collect_domain_requirements raises DomainViolation for division by a literal zero; subject evaluation failures propagate loudly; is_rejected_by_sampling returns True only as a grid-level rejection (no satisfying, fully decidable grid), which is never a proof of unsatisfiability.
# CEP:ASSUMES: valuations map variable names to exact Fractions; condition subjects are AST nodes.
# CEP:COST: linear in condition and expression size; sampling is exponential in the number of distinct variables and bounded by K_MAX_SAMPLING_VARIABLES.
# CEP:EVIDENCE: tests/test_math_expressions.py.
# CEP:SECURITY: no untrusted input.

"""Domain conditions of the PRN expression core.

The no-silent-assumptions law has two edges here. Sampling can refute but
never establish validity: a condition that survives the grid is merely
unrefuted, never proven. Implication is decided only in the fragment where
exact arithmetic settles it; everything else returns an explicit undecided
marker instead of a guess.
"""

import itertools
from dataclasses import dataclass
from fractions import Fraction
from typing import Union

from prn_core.mathematics.expressions.ast import Binary
from prn_core.mathematics.expressions.ast import BinaryOp
from prn_core.mathematics.expressions.ast import FuncCall
from prn_core.mathematics.expressions.ast import FuncName
from prn_core.mathematics.expressions.ast import Literal
from prn_core.mathematics.expressions.ast import Power
from prn_core.mathematics.expressions.ast import Var
from prn_core.mathematics.expressions.ast import expression_children
from prn_core.mathematics.expressions.ast import free_variables


class DomainViolation(Exception):
    """Raised when an expression violates its declared domain."""


class InexactResultError(Exception):
    """Raised when a real-function application has no exact rational value."""


@dataclass(frozen=True)
class DomainCondition:
    """A unary restriction on one subject expression."""

    subject: object


class NeZero(DomainCondition):
    """The subject must not equal zero."""


class Pos(DomainCondition):
    """The subject must be strictly greater than zero."""


class Nonneg(DomainCondition):
    """The subject must be at least zero."""


@dataclass(frozen=True)
class AndCondition:
    """Conjunction of conditions; an empty conjunction is true."""

    parts: tuple


@dataclass(frozen=True)
class OrCondition:
    """Disjunction of conditions; an empty disjunction is false."""

    parts: tuple


@dataclass(frozen=True)
class NotCondition:
    """Negation of one condition."""

    part: object


Condition = Union[DomainCondition, AndCondition, OrCondition, NotCondition]


# The exact zero of the rationals used by every sign comparison.
K_ZERO: Fraction = Fraction(0)

# Exact rational probe points of the sampling grid (rejection use only).
K_SAMPLE_POINTS: tuple = (Fraction(-2), Fraction(-1), Fraction(-1, 2), Fraction(0), Fraction(1, 2), Fraction(1), Fraction(2))

# Sampling never crosses this many distinct variables (bounded rejection cost).
K_MAX_SAMPLING_VARIABLES: int = 2

# Sign-strength ranks of the implication fragment: Pos is strictly stronger than Nonneg.
K_SIGN_STRENGTH_POSITIVE: int = 2
K_SIGN_STRENGTH_NONNEGATIVE: int = 1


# CEP:WHAT: Combines conditions into one conjunction, flattening nested conjunctions recursively.
# CEP:WHY: Collectors emit flat lists; the combined form is the canonical conjunction for assumption sets (design.md section 12, the hypotheses component).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: every element is a condition.
# CEP:COST: linear in the number of conditions.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_evaluate_condition_exact.
# CEP:SECURITY: no untrusted input.
def all_of(conditions):
    flattened = []
    for condition in conditions:
        if isinstance(condition, AndCondition):
            flattened.extend(all_of(condition.parts).parts)
        else:
            flattened.append(condition)
    return AndCondition(parts=tuple(flattened))


# CEP:ID: CS-046
# CEP:WHAT: Evaluates one condition exactly against a Fraction valuation, including conjunctions, disjunctions, and negations.
# CEP:WHY: design.md section 13.1 requires exact arithmetic everywhere; condition truth over the rationals is decided with Fraction comparisons, never floats.
# CEP:STATUS: complete
# CEP:FAILURE: propagates DomainViolation, InexactResultError, and KeyError from subject evaluation; raises TypeError for an unknown condition shape.
# CEP:ASSUMES: the exact evaluator is imported lazily from symbolic.algebra inside the function to break the import cycle between the expressions and symbolic layers.
# CEP:COST: linear in condition size; the lazy import is cached by Python after first use.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_evaluate_condition_exact.
# CEP:SECURITY: no untrusted input.
def evaluate_condition(condition, valuation):
    from prn_core.mathematics.symbolic.algebra import evaluate_exact
    if isinstance(condition, AndCondition):
        return all(evaluate_condition(part, valuation) for part in condition.parts)
    if isinstance(condition, OrCondition):
        return any(evaluate_condition(part, valuation) for part in condition.parts)
    if isinstance(condition, NotCondition):
        return not evaluate_condition(condition.part, valuation)
    if isinstance(condition, NeZero):
        return evaluate_exact(condition.subject, valuation) != K_ZERO
    if isinstance(condition, Pos):
        return evaluate_exact(condition.subject, valuation) > K_ZERO
    if isinstance(condition, Nonneg):
        return evaluate_exact(condition.subject, valuation) >= K_ZERO
    raise TypeError("unknown condition shape")


# CEP:ID: CS-047
# CEP:WHAT: Collects the domain requirements of an expression tree: division demands a nonzero denominator, log demands a positive argument, sqrt demands a nonnegative argument, and a negative exponent demands a nonzero base.
# CEP:WHY: design.md section 13 (the representation must preserve domain restrictions) and section 12 (every problem carries its domains); a literal zero denominator is invalid outright and raises instead of being recorded as a condition that never holds.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation when the denominator of a division is the literal zero.
# CEP:ASSUMES: the expression is built from the six public constructors.
# CEP:COST: linear in expression size.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_domain_collection_anchors.
# CEP:SECURITY: no untrusted input.
def collect_domain_requirements(expression):
    conditions = []
    if isinstance(expression, Binary) and expression.op is BinaryOp.DIV:
        if isinstance(expression.right, Literal) and expression.right.value == K_ZERO:
            raise DomainViolation("division by a literal zero is not a valid expression")
        conditions.append(NeZero(subject=expression.right))
    if isinstance(expression, FuncCall) and expression.name is FuncName.LOG:
        conditions.append(Pos(subject=expression.argument))
    if isinstance(expression, FuncCall) and expression.name is FuncName.SQRT:
        conditions.append(Nonneg(subject=expression.argument))
    if isinstance(expression, Power) and expression.exponent < 0:
        conditions.append(NeZero(subject=expression.base))
    for child in expression_children(expression):
        conditions.extend(collect_domain_requirements(child))
    return tuple(conditions)


# CEP:ID: CS-081
# CEP:WHAT: Lists the atom subjects of a condition tree.
# CEP:WHY: Free-variable collection and literal-grounding tests walk the condition structure once through its subjects.
# CEP:STATUS: complete
# CEP:FAILURE: returns an empty tuple for an unknown condition shape.
# CEP:ASSUMES: the condition is one of the six condition constructors.
# CEP:COST: linear in condition size.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_sampling_rejects_impossible_conjunction.
# CEP:SECURITY: no untrusted input.
def _condition_subjects(condition):
    if isinstance(condition, AndCondition) or isinstance(condition, OrCondition):
        subjects = ()
        for part in condition.parts:
            subjects = subjects + _condition_subjects(part)
        return subjects
    if isinstance(condition, NotCondition):
        return _condition_subjects(condition.part)
    if isinstance(condition, DomainCondition):
        return (condition.subject,)
    return ()


# CEP:WHAT: Collects the free variable names of a condition tree as a sorted tuple.
# CEP:WHY: The sampling checker needs the exact variable set to build its grid deterministically.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: subjects are AST nodes.
# CEP:COST: linear in condition size.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_sampling_rejects_impossible_conjunction.
# CEP:SECURITY: no untrusted input.
def _condition_free_variables(condition):
    names = set()
    for subject in _condition_subjects(condition):
        names.update(free_variables(subject))
    return tuple(sorted(names))


# CEP:WHAT: One sample outcome: True when the condition holds at the valuation, False when it cleanly fails, None when it cannot be evaluated there.
# CEP:WHY: Sampling must distinguish failure from undecidability: an unevaluable point never counts as satisfying, but it also never supports a rejection verdict.
# CEP:STATUS: complete
# CEP:FAILURE: propagates KeyError for variables missing from the valuation only.
# CEP:ASSUMES: the valuation covers every free variable.
# CEP:COST: linear in condition size.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_sampling_rejects_impossible_conjunction.
# CEP:SECURITY: no untrusted input.
def _sample_outcome(condition, valuation):
    try:
        return evaluate_condition(condition, valuation)
    except (DomainViolation, InexactResultError):
        return None


# CEP:WHAT: Conservative rejection test for the no-variable case: True only when the condition evaluates to False at the empty valuation without errors.
# CEP:WHY: A literal-grounded condition is decidable exactly; an evaluation error leaves it unrejected rather than guessed.
# CEP:STATUS: complete
# CEP:FAILURE: returns False (not rejected) when evaluation raises.
# CEP:ASSUMES: the condition has no free variables.
# CEP:COST: linear in condition size.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_sampling_rejects_impossible_conjunction.
# CEP:SECURITY: no untrusted input.
def _rejected_without_variables(condition):
    try:
        return not evaluate_condition(condition, {})
    except (DomainViolation, InexactResultError):
        return False


# CEP:ID: CS-048
# CEP:WHAT: Grid-level rejection check over the fixed exact rational grid: True only when no probed point satisfies the condition and every probed point was decidable; True is a statement about the sampled grid only, never a proof that the condition is unsatisfiable off the grid.
# CEP:WHY: design.md section 14 and the no-silent-assumptions law: sampling is a rejection heuristic only; a False return is either a satisfying grid witness or a declined grid (bound exceeded, undecidable point), never a proof of satisfiability or validity, and an undecidable point blocks any rejection claim.
# CEP:STATUS: complete
# CEP:FAILURE: returns False (not rejected) whenever the variable count exceeds the sampling bound or any grid point is unevaluable; never proves validity.
# CEP:ASSUMES: the fixed exact rational grid K_SAMPLE_POINTS; deterministic order.
# CEP:COST: exponential in variable count, bounded by K_MAX_SAMPLING_VARIABLES.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_sampling_rejects_impossible_conjunction.
# CEP:SECURITY: no untrusted input.
def is_rejected_by_sampling(condition):
    variables = _condition_free_variables(condition)
    if not variables:
        return _rejected_without_variables(condition)
    if len(variables) > K_MAX_SAMPLING_VARIABLES:
        return False
    undecided_seen = False
    for values in itertools.product(K_SAMPLE_POINTS, repeat=len(variables)):
        valuation = dict(zip(variables, values))
        outcome = _sample_outcome(condition, valuation)
        if outcome is True:
            return False
        if outcome is None:
            undecided_seen = True
    return not undecided_seen


# CEP:WHAT: Literal-grounding predicate: True when every subject of the condition has no free variables.
# CEP:WHY: The decidable implication fragment is exactly the literal-grounded one (literals and comparisons against literals).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: subjects are AST nodes.
# CEP:COST: linear in condition size.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_condition_implies_decidable_fragment.
# CEP:SECURITY: no untrusted input.
def _is_literal_grounded(condition):
    for subject in _condition_subjects(condition):
        if free_variables(subject):
            return False
    return True


# CEP:WHAT: True when both conditions of a candidate implication are literal-grounded.
# CEP:WHY: Only the literal-grounded fragment of implication is decidable exactly.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: both operands are conditions.
# CEP:COST: linear in condition sizes.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_condition_implies_decidable_fragment.
# CEP:SECURITY: no untrusted input.
def _both_literal_grounded(assumed, target):
    return _is_literal_grounded(assumed) and _is_literal_grounded(target)


# CEP:WHAT: Decides a literal-grounded implication by exact evaluation as a material implication.
# CEP:WHY: When both sides evaluate exactly, the answer is exact; evaluation errors make the implication undecided rather than guessed.
# CEP:STATUS: complete
# CEP:FAILURE: returns None when either side cannot be evaluated (DomainViolation or InexactResultError).
# CEP:ASSUMES: both conditions are literal-grounded.
# CEP:COST: linear in condition sizes.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_condition_implies_decidable_fragment.
# CEP:SECURITY: no untrusted input.
def _evaluated_implication(assumed, target):
    try:
        assumed_holds = evaluate_condition(assumed, {})
        target_holds = evaluate_condition(target, {})
    except (DomainViolation, InexactResultError):
        return None
    return (not assumed_holds) or target_holds


# CEP:WHAT: The sign-strength rank of an atom condition: Pos ranks above Nonneg; NeZero is off the sign chain.
# CEP:WHY: Same-subject implication reduces to the rank order (Pos entails Nonneg, Nonneg does not entail Pos because the zero point refutes it).
# CEP:STATUS: complete
# CEP:FAILURE: returns None for conditions off the sign chain.
# CEP:ASSUMES: the condition is one of the three atoms.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_condition_implies_decidable_fragment.
# CEP:SECURITY: no untrusted input.
def _atom_rank(condition):
    if isinstance(condition, Pos):
        return K_SIGN_STRENGTH_POSITIVE
    if isinstance(condition, Nonneg):
        return K_SIGN_STRENGTH_NONNEGATIVE
    return None


# CEP:WHAT: Same-subject atom implication: True when the assumed rank is at least the target rank, False only for a variable subject whose zero valuation is a genuine refuting witness, None for every other shape.
# CEP:WHY: Same-subject rank entailment (Pos entails Nonneg) holds for every subject; the reverse (Nonneg to Pos) fails only when the subject can attain zero, which a bare variable always can, so the False verdict is reserved for variable subjects and composite subjects stay undecided instead of guessing.
# CEP:STATUS: complete
# CEP:FAILURE: returns None when either side is off the sign chain, the subjects differ, or the subject is not a variable; never claims False without a valid zero witness.
# CEP:ASSUMES: both conditions are atoms.
# CEP:COST: proportional to subject comparison.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_condition_implies_decidable_fragment and tests/test_math_expressions.py::test_composite_subject_implication_stays_undecided.
# CEP:SECURITY: no untrusted input.
def _atom_implies(assumed, target):
    if assumed.subject != target.subject:
        return None
    assumed_rank = _atom_rank(assumed)
    target_rank = _atom_rank(target)
    if assumed_rank is None or target_rank is None:
        return None
    if assumed_rank >= target_rank:
        return True
    return False if isinstance(assumed.subject, Var) else None


# CEP:WHAT: Conjunction-assumption implication: True when any part alone implies the target, otherwise None.
# CEP:WHY: A conjunction is contained in each of its parts, so one entailing part settles the implication soundly; otherwise the fragment stays undecided.
# CEP:STATUS: complete
# CEP:FAILURE: returns None when no part decides.
# CEP:ASSUMES: the assumed condition is a conjunction.
# CEP:COST: linear in parts.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_condition_implies_decidable_fragment.
# CEP:SECURITY: no untrusted input.
def _conjunction_implies(assumed, target):
    for part in assumed.parts:
        if condition_implies(part, target) is True:
            return True
    return None


# CEP:WHAT: Implication check for the decidable fragment: literal-grounded pairs are decided by exact evaluation, conjunctions by their parts, same-subject atoms by the sign-strength rank, and everything else is undecided.
# CEP:WHY: design.md section 14 (assumption-aware rewriting needs entailment) with the no-silent-assumptions law: the undecided marker is returned explicitly instead of guessing.
# CEP:STATUS: complete
# CEP:FAILURE: returns None outside the fragment; never claims False without an exact witness.
# CEP:ASSUMES: both operands are conditions of the six constructors.
# CEP:COST: linear in condition sizes.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_condition_implies_decidable_fragment.
# CEP:SECURITY: no untrusted input.
def condition_implies(assumed, target):
    if _both_literal_grounded(assumed, target):
        return _evaluated_implication(assumed, target)
    if isinstance(assumed, AndCondition):
        return _conjunction_implies(assumed, target)
    if isinstance(assumed, DomainCondition) and isinstance(target, DomainCondition):
        return _atom_implies(assumed, target)
    return None
