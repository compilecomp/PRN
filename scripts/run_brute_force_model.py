# CEP:FILE: scripts/run_brute_force_model.py
# CEP:WHAT: The brute force model experiment engine of the P versus NP campaign's wave 3 (the campaign owner's brute force model directive, plan.md section 5.1 and section 9.4): a pure Python mirror of the campaign Lean repository's formal/PrnCore/Complexity/BruteForce.lean (the same five constructor formula syntax, the same evaluator, the same variable span and formula size measures, the same head extension first enumeration order, the same early exit evaluation counting), an independent reference solver (a full enumeration decider with no early exit, plus witness verification) that cross checks the mirror on every corpus instance, the seeded experiment corpus (the best case family, the unsat family, and random 3-CNF instances at controlled variable counts and clause ratios), and the persisted measured artifact docs/weights/brute_force_model.json (the exact family predictions checked against the Lean theorems' values, the random corpus medians and maxima, the full provenance, and the requirement verdict fields).
# CEP:WHY: the campaign owner's wave 3 directive starts the brute force model, and the campaign's plan puts the empirical program next to the formal one without ever confusing them (plan.md section 9: experiments guide discovery and reveal implementation defects, they do not establish asymptotic bounds): the Lean module kernel checks the model's total correctness, its exact best case (one evaluation on a satisfiable member of every variable count, cmpBruteForceEvalCountNegConjFamily), its exact worst case (the full enumeration two to the v on the unsat family, cmpBruteForceEvalCountUnsatFamily), and its failure of the owner's O(N^2) worst case bound (cmpBruteForceWorstCaseExceedsEveryQuadratic and the size scoped twin), so the engine's job is the mirror relation and the measured corpus: every family instance's measured count must equal the Lean theorem's predicted count exactly (the strongest cross validation available: a wrong mirror fails loudly in CI), the random instances are recorded with medians and maxima per plan.md section 9.4, and the artifact discloses in its own fields that empirical rows are never asymptotic evidence; the model has no trained parameters, so GOAL-001 requirement 7's trained weights artifacts are untouched by this run and the artifact here persists the model's measured behavior and provenance instead.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for a non-positive or non-integer configuration value, a boolean passed where an integer is declared, a corpus seed that is not an integer, or a formula tuple that does not match the five constructor syntax; raises AssertionError through the cross checks when the mirror and the independent reference disagree on any instance decision, when a reported witness fails independent verification, or when a family instance's measured count differs from the Lean theorem's predicted count; raises OSError if the artifact's directory cannot be created or written; never writes a partial artifact.
# CEP:ASSUMES: the repository root is the parent of scripts/; PYTHONPATH is not required (the engine is self contained pure Python with no third party imports); the mirror mirrors the campaign Lean repository's BruteForce.lean exactly and the mirror relation is validated by the exact family predictions (counts one and two to the v) rather than claimed by inspection; the random corpus uses Python's random.Random with fixed seeds, which is deterministic per CPython version, and the artifact records the Python version in its provenance; the artifact's schema is version 1.0; the empirical rows never establish asymptotic claims and the artifact says so in its own honesty field.
# CEP:COST: the full run is bounded by the unsat family at the largest parameter (two to the fourteen evaluations, about sixteen thousand) plus the random corpus (three hundred sixty instances in total: two corpora of fifteen cells at twelve instances each, at variable counts up to twelve, each instance at most two to the twelve evaluations); the whole run is well under a minute on one CPU core; no memory beyond the enumeration lists.
# CEP:EVIDENCE: the JSON artifact docs/weights/brute_force_model.json with its exact prediction rows and provenance; tests/test_brute_force_model.py re verifies the mirror, the cross checks, the exact family predictions, and the committed artifact's schema on every push.
# CEP:SECURITY: no untrusted input; no network; no secrets; the artifact carries no secrets.

"""Run the brute force model experiment engine of the P versus NP campaign
(wave 3) and persist the measured artifact (the campaign owner's directive).

The engine mirrors the campaign Lean repository's BruteForce.lean module:
the decider, the evaluation count, the span and size measures, the two
requirement witness families, and the false extension first enumeration. The
mirror relation is validated by the exact family predictions of the Lean
theorems: the best case family must measure one evaluation at every
parameter, and the unsat family must measure exactly two to the parameter
evaluations.
"""

from __future__ import annotations

import json
import os
import pathlib
import platform
import random

REPO = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = REPO / "docs" / "weights"

# The output artifact of the run.
ARTIFACT_NAME = "brute_force_model.json"

# The artifact schema version.
ARTIFACT_VERSION: str = "1.0"

# The JSON indentation of the written artifact (the house style).
K_ARTIFACT_JSON_INDENT: int = 2

# The Lean module this engine mirrors (cited in the artifact's provenance).
K_MIRRORED_MODULE: str = (
    "formal/PrnCore/Complexity/BruteForce.lean of the campaign Lean"
    " repository (https://github.com/compilecomp/P-VS-NP), the brute force"
    " model wave 3 module"
)

# Seed of the random 3-CNF corpus.
K_RANDOM_SEED: int = 20261225

# Seed of the held-out random 3-CNF corpus (drawn once, never reported as
# training evidence of anything; the engine has no training).
K_EVAL_SEED: int = 20261226

# The variable counts of the random 3-CNF corpus (kept small enough that the
# full brute force corpus runs in seconds, per the declared cost).
K_RANDOM_VAR_COUNTS: tuple[int, ...] = (4, 6, 8, 10, 12)

# The clause ratios (clauses per variable) of the random 3-CNF corpus.
K_RANDOM_CLAUSE_RATIOS: tuple[float, ...] = (3.0, 4.0, 5.0)

# Instances per (variable count, ratio) cell of the random corpus.
K_RANDOM_INSTANCES_PER_CELL: int = 12

# The largest best case family parameter measured (the family is exact at
# every parameter; the corpus measures every parameter from one up to here).
K_BEST_FAMILY_MAX_V: int = 14

# The largest unsat family parameter measured (the count is two to the v, so
# the largest cell costs about sixteen thousand evaluations).
K_UNSAT_FAMILY_MAX_V: int = 14

# The 3-CNF clause width (the standard three literal clause).
K_CNF_WIDTH: int = 3

# The probability a drawn literal is positive in the random corpus (the
# unbiased coin; named because the corpus generator's parameters are its
# recorded contract).
K_SIGN_TRUE_PROBABILITY: float = 0.5


# CEP:WHAT: Validates one positive configuration value: a number strictly above zero, with non-integers and booleans rejected when the integer flag is declared, returning the value unchanged when it passes.
# CEP:WHY: the engine's configuration (the seeds, the family parameters, the corpus cell sizes) is the run's contract with its record, so every guard lives in this one helper and every caller fails loudly before any measurement instead of broadcasting a silent default; the helper is the same guard shape the campaign's earlier scripts use.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the value is not a number, is a boolean, is non-positive, or fails the declared integer requirement; never returns a coerced or default value.
# CEP:ASSUMES: the callers pass the configuration value to check.
# CEP:COST: constant per validation.
# CEP:EVIDENCE: the guards of the corpus builders and the family measurements; the CI test's guard cases.
# CEP:SECURITY: no untrusted input; configuration values are the operator's own arguments.
def _validated_positive(value, name: str, integer: bool = False):
    """Validate one positive configuration value (an integer when declared)."""
    if integer and (not isinstance(value, int) or isinstance(value, bool)):
        raise ValueError(f"{name} must be an integer (bools are rejected)")
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a number")
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {value}")
    return value


# CEP:WHAT: Validates one non-negative integer configuration value, with booleans and negatives rejected, returning the value unchanged when it passes.
# CEP:WHY: the mirror's total functions are defined at the zero boundary exactly as the Lean module defines them (the zero span enumerates the one empty assignment, the zero length range is the true constant), so the engine needs the non-negative guard the boundary cases are legal under, and every caller fails loudly on anything else.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the value is not an integer, is a boolean, or is negative; never returns a coerced or default value.
# CEP:ASSUMES: the callers pass the configuration value to check.
# CEP:COST: constant per validation.
# CEP:EVIDENCE: the span zero and zero length range tests of tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input; configuration values are the operator's own arguments.
def _validated_non_negative(value, name: str) -> int:
    """Validate one non-negative integer configuration value."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer (bools are rejected)")
    if value < 0:
        raise ValueError(f"{name} must be non-negative, got {value}")
    return value


# CEP:WHAT: The formula evaluator: the truth value of a five constructor formula under an assignment given as a finite list of Booleans, reading false for every index at or beyond the list (the mirror of cmpEvalFormula with cmpWordAssignment's decoder convention).
# CEP:WHY: the mirror must evaluate exactly as the Lean module does, and the Lean module's assignments are total functions with the false default out of range, so the Python assignment reads false beyond its list and the constructor cases mirror the evaluator's five laws one to one.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the formula is not one of the five constructor tuples.
# CEP:ASSUMES: the formula is a nested tuple of the five constructors ('var', i), ('neg', f), ('and', f, g), ('or', f, g), ('const', b); the assignment is a list of Booleans.
# CEP:COST: linear in the formula size.
# CEP:EVIDENCE: the cross checks and the exact family predictions of tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def eval_formula(assignment: list[bool], formula) -> bool:
    """Evaluate a formula under an assignment (the Lean evaluator mirror)."""
    if not isinstance(formula, tuple) or not formula:
        raise ValueError("formula must be a non-empty constructor tuple")
    kind = formula[0]
    if kind == "var":
        if (
            len(formula) != 2
            or isinstance(formula[1], bool)
            or not isinstance(formula[1], int)
        ):
            raise ValueError("var constructor carries one integer index")
        index = formula[1]
        return assignment[index] if 0 <= index < len(assignment) else False
    if kind == "const":
        if len(formula) != 2 or not isinstance(formula[1], bool):
            raise ValueError("const constructor carries one Boolean")
        return formula[1]
    if kind == "neg":
        if len(formula) != 2:
            raise ValueError("neg constructor carries one subformula")
        return not eval_formula(assignment, formula[1])
    if kind == "and":
        if len(formula) != 3:
            raise ValueError("and constructor carries two subformulas")
        return eval_formula(assignment, formula[1]) and eval_formula(
            assignment, formula[2]
        )
    if kind == "or":
        if len(formula) != 3:
            raise ValueError("or constructor carries two subformulas")
        return eval_formula(assignment, formula[1]) or eval_formula(
            assignment, formula[2]
        )
    raise ValueError(f"unknown constructor {kind!r}")


# CEP:WHAT: The variable span of a formula: the greatest variable index plus one, the number of assignment positions any evaluation can read (the mirror of cmpFormulaSpan).
# CEP:WHY: the brute force enumeration covers exactly the span, so the span is the size of the enumerated assignment space and every measured count bound is stated in it; the mirror must match the Lean definition exactly, which the span laws of the test battery check on the families; the constructor shape guards mirror the evaluator's own guards so a malformed formula fails with the house ValueError here too, never an IndexError or a silent boolean acceptance.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for a malformed formula of every constructor kind (a non-tuple, an empty tuple, an unknown constructor, a wrong arity, a boolean or non-integer variable payload, or a non-Boolean constant payload).
# CEP:ASSUMES: the same five constructor tuples as the evaluator.
# CEP:COST: linear in the formula size.
# CEP:EVIDENCE: the span and guard checks of tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def formula_span(formula) -> int:
    """The variable span of a formula (the cmpFormulaSpan mirror)."""
    if not isinstance(formula, tuple) or not formula:
        raise ValueError("formula must be a non-empty constructor tuple")
    kind = formula[0]
    if kind == "var":
        if (
            len(formula) != 2
            or isinstance(formula[1], bool)
            or not isinstance(formula[1], int)
        ):
            raise ValueError("var constructor carries one integer index")
        return formula[1] + 1
    if kind == "const":
        if len(formula) != 2 or not isinstance(formula[1], bool):
            raise ValueError("const constructor carries one Boolean")
        return 0
    if kind == "neg":
        if len(formula) != 2:
            raise ValueError("neg constructor carries one subformula")
        return formula_span(formula[1])
    if kind in ("and", "or"):
        if len(formula) != 3:
            raise ValueError(f"{kind} constructor carries two subformulas")
        return max(formula_span(formula[1]), formula_span(formula[2]))
    raise ValueError(f"unknown constructor {kind!r}")


# CEP:WHAT: The formula size: the constructor count (the mirror of cmpFormulaSize).
# CEP:WHY: the size scoped verdict of the Lean module is stated over the constructor count, so the artifact's family rows record the size and the test battery checks the family size law against the Lean theorem's exact value; the constructor shape guards mirror the span function's and the evaluator's so a malformed formula fails with the same house ValueError everywhere.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for a malformed formula of every constructor kind (the same shapes the span function rejects).
# CEP:ASSUMES: the same five constructor tuples as the evaluator.
# CEP:COST: linear in the formula size.
# CEP:EVIDENCE: the size and guard checks of tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def formula_size(formula) -> int:
    """The constructor count of a formula (the cmpFormulaSize mirror)."""
    if not isinstance(formula, tuple) or not formula:
        raise ValueError("formula must be a non-empty constructor tuple")
    kind = formula[0]
    if kind == "var":
        if (
            len(formula) != 2
            or isinstance(formula[1], bool)
            or not isinstance(formula[1], int)
        ):
            raise ValueError("var constructor carries one integer index")
        return 1
    if kind == "const":
        if len(formula) != 2 or not isinstance(formula[1], bool):
            raise ValueError("const constructor carries one Boolean")
        return 1
    if kind == "neg":
        if len(formula) != 2:
            raise ValueError("neg constructor carries one subformula")
        return 1 + formula_size(formula[1])
    if kind in ("and", "or"):
        if len(formula) != 3:
            raise ValueError(f"{kind} constructor carries two subformulas")
        return 1 + formula_size(formula[1]) + formula_size(formula[2])
    raise ValueError(f"unknown constructor {kind!r}")


# CEP:WHAT: The all assignments enumeration of a span: every Boolean list of the requested length, in the campaign's exact order (the mirror of the word enumeration cmpAllWords composed with the decoder): the new bit is prepended at position zero, the false extension precedes the true extension word pair by word pair, the all false assignment is first, and the all true assignment is last.
# CEP:WHY: the Lean module's enumeration extends each word at the head (the false bit then the true bit per word, the flatMap pair recursion), and the best case theorem consumes exactly that order, so the mirror prepends the new bit and interleaves the pair per word: any other traversal order changes the evaluation counts on formulas whose satisfying assignments sit deep in the space, and the mirror relation is validated order sensitively by the CI battery's full order pin; the zero span enumerates the one empty assignment, exactly the Lean module's zero case.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for a negative span, a non-integer span, or a boolean passed where an integer is declared.
# CEP:ASSUMES: the span is a non-negative integer; position zero of every word is variable zero, the decoder's convention.
# CEP:COST: exponential in the span (two to the span lists); bounded by the declared corpus parameters.
# CEP:EVIDENCE: the full order pin and the span zero test of tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def all_assignments(span: int) -> list[list[bool]]:
    """Every assignment of the span, head extension first (the mirror)."""
    _validated_non_negative(span, "span")
    words: list[list[bool]] = [[]]
    for _ in range(span):
        words = [[bit] + word for word in words for bit in (False, True)]
    return words


# CEP:WHAT: The brute force decider with its evaluation count and witness: the early exit fold over the enumeration (the mirror of cmpBruteForceSat with cmpBruteForceEvalCount), returning the decision, the exact number of full formula evaluations performed, and the satisfying assignment found (none when unsatisfiable).
# CEP:WHY: the engine's measured object is the model itself: the decision must match the independent reference on every instance, the count must equal the Lean theorem's prediction on the family instances, and the witness must verify independently; the count semantics mirror the Lean definition exactly (one unit per visited word, stop after the first satisfying word), so the measured counts are the declared work measure of the formal module and nothing else.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError through the evaluator and enumeration guards; the caller's cross checks fail loudly on any disagreement.
# CEP:ASSUMES: the enumeration order is all_assignments'; the early exit condition mirrors the Lean any fold.
# CEP:COST: at most two to the span evaluations, each linear in the formula size; bounded by the corpus parameters.
# CEP:EVIDENCE: the decider cross checks and the exact family predictions of tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def brute_force_decide(formula):
    """Decide satisfiability by exhaustive search, counting evaluations."""
    space = all_assignments(formula_span(formula))
    count = 0
    for assignment in space:
        count += 1
        if eval_formula(assignment, formula):
            return True, count, assignment
    return False, count, None


# CEP:WHAT: The independent reference decider: a full enumeration decision with no early exit (every assignment is evaluated, the satisfying ones collected), a deliberately different traversal that cross checks the mirror's early exit logic, witness extraction, and count accounting on every instance.
# CEP:WHY: plan.md section 9.4 requires independent reference agreement for every experiment row; the reference deliberately shares the evaluator and the enumeration (an evaluator or enumeration defect is not what this reference catches: those are caught by the exact family predictions against the mirrored Lean theorems, whose counts pin the traversal and the semantics order sensitively), and its structural difference is the full visit: it never exits early and it collects every satisfying assignment, so the cross check compares the mirror's stop behavior, the extracted witness, and the count bookkeeping against a traversal with none of those moving parts.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError through the enumeration guards; returns the decision and the full satisfying assignment list.
# CEP:ASSUMES: the same enumeration and the same evaluator; the independence claimed is of the decision procedure (no early exit, no witness extraction, no count), never of the semantics.
# CEP:COST: exactly two to the span evaluations, always.
# CEP:EVIDENCE: the cross check loop of checked_instance; tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def reference_decide(formula):
    """The independent reference: full enumeration, no early exit."""
    satisfying = [
        assignment
        for assignment in all_assignments(formula_span(formula))
        if eval_formula(assignment, formula)
    ]
    return bool(satisfying), satisfying


# CEP:WHAT: The conjunction range family constructor: the conjunction of the count variables from the base, growing one variable per parameter with the base shifting up (the mirror of cmpConjRange).
# CEP:WHY: the unsat family below composes this range at base zero, and the family rows are exact prediction rows of the Lean worst case theorem, so the range must grow one variable per parameter exactly as the Lean definition does; any construction drift breaks the full enumeration prediction and fails the cross check loudly.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError through the constructor guards for malformed parameters.
# CEP:ASSUMES: the parameters are non-negative integers; the zero case is the true constant, exactly as the Lean definition.
# CEP:COST: linear in the parameter.
# CEP:EVIDENCE: the unsat family predictions of tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def conj_range(base: int, count: int):
    """The conjunction of count variables from the base (cmpConjRange)."""
    _validated_non_negative(base, "base")
    _validated_non_negative(count, "count")
    formula = ("const", True)
    for offset in reversed(range(count)):
        formula = ("and", ("var", base + offset), formula)
    return formula


# CEP:WHAT: The negated conjunction range family constructor: the conjunction of the negations of the count variables from the base (the mirror of cmpNegConjRange).
# CEP:WHY: the best case family below composes this range at base zero, and the family rows are exact prediction rows of the Lean best case theorem, so the range must grow one negated variable per parameter exactly as the Lean definition does; any construction drift breaks the prediction and fails the cross check loudly.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError through the constructor guards for malformed parameters.
# CEP:ASSUMES: the parameters are non-negative integers; the zero case is the true constant, exactly as the Lean definition.
# CEP:COST: linear in the parameter.
# CEP:EVIDENCE: the best case family predictions of tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def neg_conj_range(base: int, count: int):
    """The conjunction of count negations from the base (cmpNegConjRange)."""
    _validated_non_negative(base, "base")
    _validated_non_negative(count, "count")
    formula = ("const", True)
    for offset in reversed(range(count)):
        formula = ("and", ("neg", ("var", base + offset)), formula)
    return formula


# CEP:WHAT: The best case family at parameter v: the negated conjunction over the variables zero through v minus one (the mirror of cmpNegConjFamily).
# CEP:WHY: the artifact's best case rows are the exact prediction rows of the Lean best case theorem, so the family must be composed exactly as the Lean module composes it: the negated range at base zero; any construction drift would break the one evaluation prediction and fail the cross check loudly.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError through the parameter guard for a non-positive or non-integer parameter.
# CEP:ASSUMES: the construction mirrors cmpNegConjFamily exactly.
# CEP:COST: linear in the parameter.
# CEP:EVIDENCE: the best case family rows of tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def best_case_family(v: int):
    """The best case family at parameter v (cmpNegConjFamily)."""
    _validated_non_negative(v, "v")
    return neg_conj_range(0, v)


# CEP:WHAT: The unsat family at parameter v: the conjunction of the variables zero through v minus one with the negation of the first variable (the mirror of cmpUnsatFamily).
# CEP:WHY: the artifact's worst case rows are the exact prediction rows of the Lean worst case theorem, so the family must be composed exactly as the Lean module composes it: the range at base zero conjoined with the negated first variable; any construction drift would break the full enumeration prediction and fail the cross check loudly.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError through the parameter guard for a non-positive or non-integer parameter.
# CEP:ASSUMES: the construction mirrors cmpUnsatFamily exactly.
# CEP:COST: linear in the parameter.
# CEP:EVIDENCE: the unsat family rows of tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def unsat_family(v: int):
    """The unsat family at parameter v (cmpUnsatFamily)."""
    _validated_non_negative(v, "v")
    return ("and", conj_range(0, v), ("neg", ("var", 0)))


# CEP:WHAT: Builds one seeded random 3-CNF instance as a formula: the conjunction of the requested clause count clauses, each clause the disjunction of three distinct variable literals with random signs.
# CEP:WHY: plan.md section 9.1 requires random formulas over controlled variable and clause ratios with recorded generation parameters; the generator draws from the seeded random.Random object passed in (never the global random module), so the corpus is reproducible from its recorded seed; the instances are formulas of the same five constructor syntax the mirror and the reference consume.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for a non-positive or non-integer variable count or clause count.
# CEP:ASSUMES: the generator is the seeded random.Random of the corpus builder; variables are the indices zero through the count minus one.
# CEP:COST: linear in the total literal count.
# CEP:EVIDENCE: the corpus determinism test of tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input; randomness only through the explicit seeded generator.
def random_3cnf(generator: random.Random, v: int, clause_count: int):
    """One seeded random 3-CNF instance as a formula."""
    _validated_positive(v, "v", integer=True)
    _validated_positive(clause_count, "clause_count", integer=True)
    if v < K_CNF_WIDTH:
        raise ValueError(
            f"v must be at least the clause width {K_CNF_WIDTH}"
        )
    clauses = []
    for _ in range(clause_count):
        variables = generator.sample(range(v), K_CNF_WIDTH)
        literals = [
            ("var", i)
            if generator.random() < K_SIGN_TRUE_PROBABILITY
            else ("neg", ("var", i))
            for i in variables
        ]
        clause = (
            "or",
            literals[0],
            ("or", literals[1], literals[2]),
        )
        clauses.append(clause)
    formula = clauses[0]
    for clause in clauses[1:]:
        formula = ("and", formula, clause)
    return formula


# CEP:WHAT: Runs one corpus instance through the model and the independent reference and enforces the three cross checks: the decisions agree, the reported witness verifies under the evaluator, and the measured count never exceeds the enumeration size.
# CEP:WHY: plan.md section 9.4 requires independent reference agreement for every row, and the witness verification closes the loop between the found assignment and the decision; the count ceiling is the mirror of the Lean bound theorem (cmpBruteForceDeciderCountBound), so a mirror defect that over visits the space fails loudly here
# CEP:STATUS: complete
# CEP:FAILURE: raises AssertionError when the decisions disagree, when a reported witness fails verification, when a satisfying instance reports no witness, or when the count exceeds two to the span.
# CEP:ASSUMES: both implementations consume the same formula and the same enumeration order.
# CEP:COST: one model run plus one reference run per instance.
# CEP:EVIDENCE: the corpus loops of run_best_case_family, run_unsat_family, and run_random_corpus; tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def checked_instance(formula) -> dict:
    """Run one instance through the model and the reference cross checks."""
    decision, count, witness = brute_force_decide(formula)
    ref_decision, _satisfying = reference_decide(formula)
    if decision != ref_decision:
        raise AssertionError("the mirror and the reference disagree")
    if decision:
        if witness is None:
            raise AssertionError("satisfying instance reports no witness")
        if not eval_formula(witness, formula):
            raise AssertionError("the reported witness fails verification")
    elif witness is not None:
        raise AssertionError("unsatisfiable instance reports a witness")
    ceiling = 2 ** formula_span(formula)
    if count > ceiling:
        raise AssertionError("the measured count exceeds the enumeration")
    return {
        "sat": decision,
        "count": count,
        "span": formula_span(formula),
        "size": formula_size(formula),
    }


# CEP:WHAT: Measures the best case family (every parameter from one to the declared maximum), enforcing the exact prediction of the Lean best case theorem: the measured count is one, the decision is satisfiable, and the span equals the parameter; returns the measured rows.
# CEP:WHY: the best case theorem (cmpBruteForceEvalCountNegConjFamily) fixes the count at exactly one evaluation on every satisfiable member of every variable count, so the engine's family rows are a prediction check, not an observation: any deviation is a mirror defect or a formal defect, and both fail the run loudly
# CEP:STATUS: complete
# CEP:FAILURE: raises AssertionError when a measured count differs from one, a member is not satisfiable, or the span differs from the parameter.
# CEP:ASSUMES: the family construction mirrors cmpNegConjFamily exactly.
# CEP:COST: one evaluation per member (the family's own best case).
# CEP:EVIDENCE: the best case rows of the artifact; tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def run_best_case_family(max_v: int = K_BEST_FAMILY_MAX_V) -> list[dict]:
    """Measure the best case family (the exact one evaluation prediction)."""
    _validated_positive(max_v, "max_v", integer=True)
    rows = []
    for v in range(1, max_v + 1):
        result = checked_instance(best_case_family(v))
        if not result["sat"]:
            raise AssertionError("a best case family member is unsatisfiable")
        if result["count"] != 1:
            raise AssertionError(
                f"best case family member v={v} measured {result['count']}"
                " evaluations, the Lean theorem predicts exactly one"
            )
        if result["span"] != v:
            raise AssertionError("the best case family span drifted")
        rows.append(
            {
                "v": v,
                "span": result["span"],
                "size": result["size"],
                "count": result["count"],
                "sat": True,
                "predicted_count": 1,
                "prediction_met": result["count"] == 1,
            }
        )
    return rows


# CEP:WHAT: Measures the unsat family (every parameter from one to the declared maximum), enforcing the exact prediction of the Lean worst case theorem: the measured count is exactly two to the parameter, the decision is unsatisfiable, the span equals the parameter, and the size is twice the parameter plus four.
# CEP:WHY: the worst case theorem (cmpBruteForceEvalCountUnsatFamily) fixes the count at exactly the full enumeration, so the family rows are again a prediction check: the size law (cmpFormulaSizeUnsatFamily) is enforced too because the size scoped verdict rides the exact size, and any deviation fails the run loudly
# CEP:STATUS: complete
# CEP:FAILURE: raises AssertionError when a measured count differs from two to the parameter, a member is satisfiable, the span drifts, or the size drifts.
# CEP:ASSUMES: the family construction mirrors cmpUnsatFamily exactly.
# CEP:COST: two to the parameter evaluations per member; the declared maximum keeps the whole family under a million evaluations.
# CEP:EVIDENCE: the worst case rows of the artifact; tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input.
def run_unsat_family(max_v: int = K_UNSAT_FAMILY_MAX_V) -> list[dict]:
    """Measure the unsat family (the exact full enumeration prediction)."""
    _validated_positive(max_v, "max_v", integer=True)
    rows = []
    for v in range(1, max_v + 1):
        result = checked_instance(unsat_family(v))
        if result["sat"]:
            raise AssertionError("an unsat family member is satisfiable")
        predicted = 2 ** v
        if result["count"] != predicted:
            raise AssertionError(
                f"unsat family member v={v} measured {result['count']}"
                f" evaluations, the Lean theorem predicts {predicted}"
            )
        if result["span"] != v:
            raise AssertionError("the unsat family span drifted")
        if result["size"] != 2 * v + 4:
            raise AssertionError("the unsat family size drifted")
        rows.append(
            {
                "v": v,
                "span": result["span"],
                "size": result["size"],
                "count": result["count"],
                "sat": False,
                "predicted_count": predicted,
                "prediction_met": result["count"] == predicted,
            }
        )
    return rows


# CEP:WHAT: Measures the seeded random 3-CNF corpus: for every declared (variable count, clause ratio) cell, the declared instance count of seeded instances run through the cross checks, with the per cell median and maximum count and the satisfiable fraction recorded; the same corpus can be rebuilt deterministically from the recorded seed for the held-out side.
# CEP:WHY: plan.md section 9.1 requires random formulas over controlled ratios and section 9.4 requires medians and distributions, not only best case timings; the corpus carries no exact prediction (random instances have no theorem fixing their counts), so the rows are honestly recorded measurements with the cross checks enforced per instance, and the artifact discloses that these rows are empirical and never asymptotic evidence
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError through the parameter guards and AssertionError through the per instance cross checks.
# CEP:ASSUMES: the seeded random.Random generator of the corpus seed; the held-out corpus uses its own seed and is recorded as held out.
# CEP:COST: the declared cells and instances; bounded by the two to the span ceiling per instance.
# CEP:EVIDENCE: the random corpus rows of the artifact; the corpus determinism test of tests/test_brute_force_model.py.
# CEP:SECURITY: no untrusted input; randomness only through the explicit seed.
def run_random_corpus(
    seed: int = K_RANDOM_SEED,
    var_counts: tuple[int, ...] = K_RANDOM_VAR_COUNTS,
    ratios: tuple[float, ...] = K_RANDOM_CLAUSE_RATIOS,
    instances_per_cell: int = K_RANDOM_INSTANCES_PER_CELL,
    held_out: bool = False,
) -> list[dict]:
    """Measure the seeded random 3-CNF corpus with per cell statistics."""
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("seed must be an integer (bools are rejected)")
    _validated_positive(instances_per_cell, "instances_per_cell", integer=True)
    if not isinstance(held_out, bool):
        raise ValueError("held_out must be a boolean")
    for var_count in var_counts:
        _validated_positive(var_count, "var_count", integer=True)
        if var_count < K_CNF_WIDTH:
            raise ValueError(
                f"var_count must be at least the clause width {K_CNF_WIDTH}"
            )
    for ratio in ratios:
        _validated_positive(ratio, "ratio")
    generator = random.Random(seed)
    rows = []
    for v in var_counts:
        for ratio in ratios:
            counts = []
            sat_count = 0
            clause_count = round(v * ratio)
            for _ in range(instances_per_cell):
                formula = random_3cnf(generator, v, clause_count)
                result = checked_instance(formula)
                counts.append(result["count"])
                if result["sat"]:
                    sat_count += 1
            ordered = sorted(counts)
            # The upper middle element of the ordered counts: the integer
            # median convention this corpus records (for the even instance
            # count per cell, the average of the two middle elements would
            # not be an evaluation count, so the upper one is recorded).
            median = ordered[len(ordered) // 2]
            rows.append(
                {
                    "v": v,
                    "clause_count": clause_count,
                    "ratio": ratio,
                    "instances": instances_per_cell,
                    "sat_fraction": sat_count / instances_per_cell,
                    "median_count": median,
                    "max_count": max(counts),
                }
            )
    if held_out:
        for row in rows:
            row["held_out"] = True
    return rows


# CEP:WHAT: Assembles and atomically writes the measured artifact: the version, the exact family rows (the best case family with the one evaluation prediction met and the unsat family with the full enumeration prediction met), the random corpus rows with the held-out side, the requirement verdict fields (the best case shape met, the worst case bound failed, with the Lean theorem citations), and the provenance (the mirrored module, the mirror relation disclosure, the seeds, the environment versions, and the honesty notes); the write assembles the full text, writes a temporary sibling, and renames over the artifact in one os.replace.
# CEP:WHY: the campaign owner's directive asks for the model's progress committed, and the artifact is the measured state of the brute force model (it has no trained parameters; the trained hypothesis model's weights artifacts are untouched); the verdict fields cite the Lean theorems by name so the artifact never claims the verdicts on empirical grounds, and the honesty notes keep the plan's separation of experiments from asymptotic claims inside the artifact itself; the atomic write is the wave 2 review round's fixed pattern (a failed write never leaves a partial document).
# CEP:STATUS: complete
# CEP:FAILURE: raises OSError if the output directory cannot be created or written; never writes a partial document.
# CEP:ASSUMES: the artifact schema is version 1.0; the run's measurements are deterministic given the seeds (pure Python and seeded random).
# CEP:COST: linear in the row counts.
# CEP:EVIDENCE: tests/test_brute_force_model.py (the artifact schema, the exact prediction rows, and the verdict fields on every push).
# CEP:SECURITY: no untrusted input; the text carries no secrets.
def write_artifact(
    best_rows: list[dict],
    unsat_rows: list[dict],
    random_rows: list[dict],
    eval_rows: list[dict],
) -> None:
    """Assemble and atomically write the measured artifact."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    document = {
        "version": ARTIFACT_VERSION,
        "best_case_family": best_rows,
        "unsat_family": unsat_rows,
        "random_corpus": random_rows,
        "held_out_random_corpus": eval_rows,
        "requirement_verdict": {
            "best_case_shape": (
                "met: the model decides a satisfiable member of every"
                " variable count in exactly one evaluation"
                " (cmpBruteForceEvalCountNegConjFamily of the mirrored"
                " module; the artifact's best case family rows are the"
                " exact prediction checks)"
            ),
            "worst_case_bound": (
                "failed: the model's exact worst case is the full"
                " enumeration two to the variable count on the unsat"
                " family (cmpBruteForceEvalCountUnsatFamily), which"
                " exceeds every constant times (n plus one) squared"
                " (cmpBruteForceWorstCaseExceedsEveryQuadratic and the"
                " size scoped twin"
                " cmpBruteForceWorstCaseExceedsEveryQuadraticBySize), so"
                " the model fails the owner's O(N^2) worst case"
                " requirement in the declared evaluation count work"
                " measure"
            ),
            "measure_scope": (
                "the declared work measure is the evaluation count of the"
                " mirrored module (plan.md section 3.6's work component),"
                " never a machine level DTIME claim; the machine level"
                " translation of the enumeration remains future work with"
                " the encoding and Cook-Levin waves"
            ),
        },
        "provenance": {
            "generator": "pure-python-mirror-of-BruteForce.lean",
            "mirrored_module": K_MIRRORED_MODULE,
            "mirror_relation": (
                "the engine mirrors the Lean module's decider, evaluation"
                " count, span, size, families, and enumeration order (the"
                " head extension first pair recursion); the mirror is"
                " validated by the exact family predictions (one"
                " evaluation on the best case family, two to the v on the"
                " unsat family, which catch evaluator and family"
                " construction defects) and by the CI battery's full order"
                " pin (which catches traversal defects the family"
                " predictions cannot)"
            ),
            "trained_parameters": (
                "none; the brute force model is an exhaustive search with"
                " no learned parameters, and the trained hypothesis"
                " model's weights artifacts of docs/weights/ are untouched"
                " by this run (GOAL-001 requirement 7)"
            ),
            "random_seed": K_RANDOM_SEED,
            "held_out_seed": K_EVAL_SEED,
            "family_parameters": {
                "best_case_max_v": K_BEST_FAMILY_MAX_V,
                "unsat_max_v": K_UNSAT_FAMILY_MAX_V,
            },
            "random_corpus_parameters": {
                "var_counts": list(K_RANDOM_VAR_COUNTS),
                "clause_ratios": list(K_RANDOM_CLAUSE_RATIOS),
                "instances_per_cell": K_RANDOM_INSTANCES_PER_CELL,
            },
            "median_convention": (
                "the upper middle element of the ordered per cell counts"
                " (the integer median; the even instance count makes the"
                " averaged median a non count value)"
            ),
            "resource_budget": (
                "the declared corpus parameters bound the run (the"
                " parameters recorded in this provenance); every row"
                " completed; no timeouts; the whole run is well under a"
                " minute on one CPU core per the engine's CEP:COST"
            ),
            "runtime_disclosure": (
                "wall clock runtime and memory are not recorded; the"
                " declared work measure of this artifact is the"
                " evaluation count, which is machine independent and"
                " recorded per row (the campaign's measured artifacts"
                " follow the training artifact's convention of recording"
                " the environment versions rather than timings)"
            ),
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
            },
            "honesty_notes": (
                "the family rows are exact prediction checks against the"
                " mirrored Lean theorems, not observations; the random"
                " corpus rows are seeded empirical measurements that"
                " never establish an asymptotic claim (plan.md section 9:"
                " experiments do not establish general worst case"
                " complexity bounds); the requirement verdict fields cite"
                " the kernel checked Lean theorems and never the"
                " empirical rows as their ground"
            ),
            "artifact_version": ARTIFACT_VERSION,
        },
    }
    artifact_text = (
        json.dumps(document, indent=K_ARTIFACT_JSON_INDENT, sort_keys=True)
        + "\n"
    )
    temp_path = OUT_DIR / (ARTIFACT_NAME + ".tmp")
    temp_path.write_text(artifact_text)
    os.replace(temp_path, OUT_DIR / ARTIFACT_NAME)


# CEP:WHAT: The main entry point: runs the best case family, the unsat family, the random corpus, and the held-out random corpus (each measurement validating its own parameters through its guards), and writes the measured artifact.
# CEP:WHY: the owner's directive asks for the brute force model run and its measured state committed, and this composes the validated measurements into the one artifact the CI test rechecks; the run is deterministic given the seeds, so re-running reproduces the committed artifact byte for byte except the environment's platform string, which the record discloses.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError through the parameter guards, AssertionError through the cross checks, and OSError through the write.
# CEP:ASSUMES: the repository layout; the declared corpus parameters bound the run well under a minute.
# CEP:COST: the family runs plus the two random corpora plus one atomic write.
# CEP:EVIDENCE: the committed artifact docs/weights/brute_force_model.json.
# CEP:SECURITY: no untrusted input; no secrets.
def main() -> None:
    """Run the brute force model measurements and persist the artifact."""
    best_rows = run_best_case_family()
    unsat_rows = run_unsat_family()
    random_rows = run_random_corpus(K_RANDOM_SEED)
    eval_rows = run_random_corpus(K_EVAL_SEED, held_out=True)
    write_artifact(best_rows, unsat_rows, random_rows, eval_rows)
    print(f"wrote {OUT_DIR / ARTIFACT_NAME}")


if __name__ == "__main__":
    main()
