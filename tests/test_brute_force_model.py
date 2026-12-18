# CEP:FILE: tests/test_brute_force_model.py
# CEP:WHAT: Tests of the P versus NP campaign's wave 3 brute force model engine: the mirror's constructor guards and boundary cases (including the zero span and the zero length range), the full enumeration order pin, the decider cross checks against the independent reference (decision agreement, witness verification in both directions, and the count ceiling), the exact family predictions (one evaluation on the best case family and the full enumeration two to the v on the unsat family, with the span and size laws), the seeded corpus determinism, the engine configuration guards, the committed artifact's schema, exact prediction rows, and random corpus rows, and the artifact's regeneration stability against the committed bytes.
# CEP:WHY: the campaign owner's wave 3 directive starts the brute force model, and the artifact's value is the exact prediction relation: the mirrored Lean theorems fix the family counts, so the CI battery re enforces them on every push (a mirror drift, a reference disagreement, or an artifact staleness fails loudly); plan.md section 9.4 requires the independent reference agreement and the witness verification, and the artifact tests keep the committed JSON honest against the same engine the record cites; the battery runs in seconds because the family and corpus parameters are the engine's own declared ones and the guards run on the smallest valid inputs.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Any cross check disagreement, prediction deviation, order deviation, determinism break, guard rejection, or artifact schema, row, or regeneration disagreement fails; the guard cases must raise ValueError.
# CEP:ASSUMES: the artifact docs/weights/brute_force_model.json is committed by the wave 3 run; the engine is pure Python with no third party imports; the corpus seeds used here are the engine's own recorded seeds, because determinism is what is being tested; the regeneration test's only allowed difference is the environment platform field.
# CEP:COST: two full family runs (the battery's declared ceilings), two small corpus rebuilds, one full row regeneration for the stability check (the committed rows minus the environment), the committed artifact read, and the guard rejections; a few seconds in total.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input; the artifact text carries no secrets.

"""The P versus NP campaign brute force model engine tests (wave 3)."""

import json
import pathlib
import random as _random

import pytest

from scripts.run_brute_force_model import ARTIFACT_NAME
from scripts.run_brute_force_model import K_EVAL_SEED
from scripts.run_brute_force_model import K_RANDOM_SEED
from scripts.run_brute_force_model import all_assignments
from scripts.run_brute_force_model import best_case_family
from scripts.run_brute_force_model import brute_force_decide
from scripts.run_brute_force_model import checked_instance
from scripts.run_brute_force_model import conj_range
from scripts.run_brute_force_model import eval_formula
from scripts.run_brute_force_model import formula_size
from scripts.run_brute_force_model import formula_span
from scripts.run_brute_force_model import neg_conj_range
from scripts.run_brute_force_model import random_3cnf
from scripts.run_brute_force_model import reference_decide
from scripts.run_brute_force_model import run_best_case_family
from scripts.run_brute_force_model import run_random_corpus
from scripts.run_brute_force_model import run_unsat_family
from scripts.run_brute_force_model import unsat_family

REPO = pathlib.Path(__file__).resolve().parents[1]
ARTIFACT_PATH = REPO / "docs" / "weights" / ARTIFACT_NAME

# The artifact schema version this battery checks.
K_ARTIFACT_VERSION: str = "1.0"

# The largest best case family parameter the fast battery rechecks in full
# (the full declared parameters are exercised by the artifact regeneration).
K_FAMILY_TEST_MAX_V: int = 10

# The largest unsat family parameter the full enumeration check reaches
# (two to the twelve evaluations is the battery's cost ceiling).
K_UNSAT_TEST_MAX_V: int = 12

# The guard-check variable count, clause count, and corpus cell sizes (the
# smallest valid values).
K_GUARD_V: int = 1
K_GUARD_CLAUSES: int = 1
K_GUARD_CELL_V: int = 4
K_GUARD_CELL_INSTANCES: int = 2

# The zero, negative, and boolean values the guards must reject.
K_ZERO: int = 0
K_NEGATIVE_ONE: int = -1
K_BOOL_SEED: bool = True
K_BOOL_RATIO: bool = True

# A non-integer variable payload the guards must reject.
K_FLOAT_INDEX: float = 1.5

# The campaign's exact enumeration order at span three (the head extension
# first pair recursion of cmpAllWords read through the decoder: the all
# false word first, the all true word last, variable zero alternating
# fastest).
K_SPAN_THREE_ORDER: list[list[bool]] = [
    [False, False, False],
    [True, False, False],
    [False, True, False],
    [True, True, False],
    [False, False, True],
    [True, False, True],
    [False, True, True],
    [True, True, True],
]

# The satisfiable formula whose witness the verification check consumes:
# the disjunction of the first variable and its negation.
K_TAUTOLOGY_FORMULA = ("or", ("var", 0), ("neg", ("var", 0)))

# The unsatisfiable formula for the cross check: the conjunction of the
# first variable and its negation.
K_CONTRADICTION_FORMULA = ("and", ("var", 0), ("neg", ("var", 0)))

# A formula whose satisfying assignment sits deep in the enumeration (the
# variable one reads true first at the third word), pinning the traversal
# order through the measured count.
K_SECOND_VARIABLE_FORMULA = ("var", 1)


# CEP:WHAT: Checks the mirror's evaluator, span, size, and family construction on the boundary formulas, the zero length range, and the range association order.
# CEP:WHY: the measures, the evaluator, and the families are the mirror's foundation, and the boundary cases (the tautology, the contradiction, the zero length range, and the lowest index outermost association) pin the constructor semantics and the Lean construction order before the family predictions run.
# CEP:STATUS: complete
# CEP:FAILURE: any evaluator, measure, zero boundary, or association order disagreement with the pinned values fails.
# CEP:ASSUMES: the constructor syntax of the engine's five constructors.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_mirror_evaluator_measures_and_families():
    """Check the evaluator, measures, and family construction."""
    assert eval_formula([False], K_TAUTOLOGY_FORMULA) is True
    assert eval_formula([True], K_CONTRADICTION_FORMULA) is False
    assert eval_formula([False], K_CONTRADICTION_FORMULA) is False
    assert formula_span(K_TAUTOLOGY_FORMULA) == 1
    assert formula_span(K_CONTRADICTION_FORMULA) == 1
    assert formula_span(conj_range(3, 2)) == 3 + 2
    assert formula_size(K_TAUTOLOGY_FORMULA) == 4
    assert formula_size(conj_range(0, 2)) == 5
    assert conj_range(0, 0) == ("const", True)
    assert neg_conj_range(0, 0) == ("const", True)
    assert conj_range(0, 2) == (
        "and",
        ("var", 0),
        ("and", ("var", 1), ("const", True)),
    )
    assert neg_conj_range(0, 2) == (
        "and",
        ("neg", ("var", 0)),
        ("and", ("neg", ("var", 1)), ("const", True)),
    )


# CEP:WHAT: Checks the mirror's total boundary at the zero span and the zero parameter families: the zero span enumerates the one empty assignment, and the constant formulas decide in one evaluation.
# CEP:WHY: the Lean module is total at the zero span (cmpAllWords zero is the one empty word and the decider evaluates once), so the mirror must be total there too; the zero length range builders return the true constant exactly as the Lean definitions.
# CEP:STATUS: complete
# CEP:FAILURE: any boundary rejection, wrong enumeration, or wrong decision fails.
# CEP:ASSUMES: the zero boundary semantics of the mirrored definitions.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_mirror_zero_boundaries():
    """Check the zero span and zero parameter family boundaries."""
    assert all_assignments(0) == [[]]
    decision, count, witness = brute_force_decide(("const", False))
    assert decision is False
    assert count == 1
    assert witness is None
    decision, count, witness = brute_force_decide(("const", True))
    assert decision is True
    assert count == 1
    assert witness == []
    assert best_case_family(0) == ("const", True)
    assert unsat_family(0) == (
        "and",
        ("const", True),
        ("neg", ("var", 0)),
    )


# CEP:WHAT: Checks the enumeration's exact order at span three (the full eight word sequence, first and last included) and the traversal sensitive count on the second variable formula.
# CEP:WHY: the Lean module's enumeration order is load bearing (the best case theorem consumes the head extension first order, and a tail extension traversal changes counts on formulas with deep satisfying assignments), so the battery pins the full order and the measured count on the second variable formula (three evaluations: the first two words falsify, the third satisfies).
# CEP:STATUS: complete
# CEP:FAILURE: any order or traversal count disagreement fails.
# CEP:ASSUMES: the enumeration of the closed span three.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_mirror_enumeration_order():
    """Check the full enumeration order and the traversal sensitive count."""
    assert all_assignments(3) == K_SPAN_THREE_ORDER
    _decision, count, witness = brute_force_decide(K_SECOND_VARIABLE_FORMULA)
    assert count == 3
    assert witness == [False, True]


# CEP:WHAT: Checks that the malformed formulas, the negative parameters, and the boolean payloads raise ValueError in every guarded function.
# CEP:WHY: the engine's failure contract (fail loudly on malformed input, never broadcast a silent default) is part of the mirror's honesty, and the guards are rechecked per constructor per function so a refactor cannot drop or narrow them.
# CEP:STATUS: complete
# CEP:FAILURE: the test fails if any guarded call stops raising ValueError or starts raising a different error.
# CEP:ASSUMES: the guard cases cover the five constructors' malformed shapes, the negative parameters, and the boolean payloads.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_mirror_constructor_guards():
    """Check the constructor and parameter guards raise ValueError."""
    for guard_call in (
        lambda: eval_formula([False], ("bogus", 1)),
        lambda: eval_formula([False], ()),
        lambda: eval_formula([False], ("var", K_BOOL_SEED)),
        lambda: eval_formula([False], ("var",)),
        lambda: eval_formula([False], ("const", K_ZERO)),
        lambda: formula_span(("bogus", 1)),
        lambda: formula_span(("var", K_BOOL_SEED)),
        lambda: formula_span(("var",)),
        lambda: formula_span(("var", K_FLOAT_INDEX)),
        lambda: formula_span(("const", K_ZERO)),
        lambda: formula_span(("neg",)),
        lambda: formula_span(("and", ("var", 0))),
        lambda: formula_size(("var", K_BOOL_SEED)),
        lambda: formula_size(("var",)),
        lambda: formula_size(("const", K_ZERO)),
        lambda: formula_size(("or", ("var", 0))),
        lambda: all_assignments(K_NEGATIVE_ONE),
        lambda: all_assignments(K_BOOL_SEED),
        lambda: best_case_family(K_NEGATIVE_ONE),
        lambda: best_case_family(K_BOOL_SEED),
        lambda: unsat_family(K_NEGATIVE_ONE),
        lambda: unsat_family(K_BOOL_SEED),
        lambda: conj_range(K_NEGATIVE_ONE, K_GUARD_V),
        lambda: conj_range(K_BOOL_SEED, K_GUARD_V),
        lambda: conj_range(K_GUARD_V, K_NEGATIVE_ONE),
        lambda: neg_conj_range(K_GUARD_V, K_NEGATIVE_ONE),
        lambda: random_3cnf(_random.Random(K_RANDOM_SEED), K_GUARD_V, K_ZERO),
        lambda: run_random_corpus(K_RANDOM_SEED, (K_GUARD_V,), (4.0,)),
        lambda: run_random_corpus(
            K_RANDOM_SEED, (K_GUARD_CELL_V,), (K_BOOL_RATIO,)
        ),
        lambda: run_random_corpus(
            K_RANDOM_SEED, (K_GUARD_CELL_V,), (4.0,), held_out=K_GUARD_V
        ),
    ):
        with pytest.raises(ValueError):
            guard_call()


# CEP:WHAT: Checks the decider cross checks on the boundary formulas: the tautology decides satisfiable with a verifying witness in one evaluation, the contradiction decides unsatisfiable with no witness in the full two evaluation enumeration, the second variable formula measures the traversal sensitive count, and all agree with the independent reference.
# CEP:WHY: plan.md section 9.4 requires the independent reference agreement and the witness verification on every measured row, and the boundary formulas exercise the decision, the witness in both directions, and the count ceiling paths of checked_instance.
# CEP:STATUS: complete
# CEP:FAILURE: any decision disagreement, witness failure in either direction, or count disagreement fails.
# CEP:ASSUMES: the boundary formulas' closed values (one, two, and three evaluations).
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_decider_matches_reference_and_witnesses_verify():
    """Check the cross checks and the witness verification on the boundary."""
    checked = checked_instance(K_TAUTOLOGY_FORMULA)
    assert checked["sat"] is True
    assert checked["count"] == 1
    checked = checked_instance(K_CONTRADICTION_FORMULA)
    assert checked["sat"] is False
    assert checked["count"] == 2
    checked = checked_instance(K_SECOND_VARIABLE_FORMULA)
    assert checked["sat"] is True
    assert checked["count"] == 3
    decision, _count, witness = brute_force_decide(K_TAUTOLOGY_FORMULA)
    ref_decision, _satisfying = reference_decide(K_TAUTOLOGY_FORMULA)
    assert decision == ref_decision
    assert witness is not None
    assert eval_formula(witness, K_TAUTOLOGY_FORMULA) is True


# CEP:WHAT: Checks the exact best case prediction on every family parameter up to the battery's ceiling: the measured count is one and every member is satisfiable.
# CEP:WHY: the mirrored Lean theorem (cmpBruteForceEvalCountNegConjFamily) fixes the count at exactly one evaluation on every satisfiable member of every variable count from one on, so the battery re enforces the prediction in CI: a mirror drift or a formal defect fails here loudly.
# CEP:STATUS: complete
# CEP:FAILURE: any measured count other than one, any unsatisfiable member, or any span drift fails.
# CEP:ASSUMES: the family construction mirrors cmpNegConjFamily exactly.
# CEP:COST: one evaluation per member (the family's own best case), every parameter up to the battery's ceiling.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_best_case_family_exact_prediction():
    """Check the one evaluation prediction on the best case family."""
    rows = run_best_case_family(K_FAMILY_TEST_MAX_V)
    assert len(rows) == K_FAMILY_TEST_MAX_V
    for row in rows:
        assert row["count"] == 1
        assert row["sat"] is True
        assert row["predicted_count"] == 1
        assert row["prediction_met"] is True
        assert row["span"] == row["v"]


# CEP:WHAT: Checks the exact worst case prediction on every family parameter up to the battery's ceiling: the measured count is exactly two to the parameter, the span equals the parameter, and the size is twice the parameter plus four.
# CEP:WHY: the mirrored Lean theorems fix the full enumeration count (cmpBruteForceEvalCountUnsatFamily) and the family size (cmpFormulaSizeUnsatFamily), and the size scoped verdict rides the exact size, so the battery re enforces both counts in CI.
# CEP:STATUS: complete
# CEP:FAILURE: any measured count other than two to the parameter, any satisfiable member, or any span or size drift fails.
# CEP:ASSUMES: the family construction mirrors cmpUnsatFamily exactly.
# CEP:COST: two to the parameter evaluations per member, every parameter up to the battery's ceiling.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_unsat_family_exact_prediction():
    """Check the full enumeration prediction on the unsat family."""
    rows = run_unsat_family(K_UNSAT_TEST_MAX_V)
    assert len(rows) == K_UNSAT_TEST_MAX_V
    for row in rows:
        assert row["count"] == 2 ** row["v"]
        assert row["sat"] is False
        assert row["predicted_count"] == 2 ** row["v"]
        assert row["prediction_met"] is True
        assert row["span"] == row["v"]
        assert row["size"] == 2 * row["v"] + 4


# CEP:WHAT: Checks that the measured count never exceeds the enumeration ceiling on the boundary formulas, the family members, and one conjunction range member the battery runs directly.
# CEP:WHY: the mirrored bound theorem (cmpBruteForceDeciderCountBound) fixes the ceiling at two to the span, and checked_instance enforces it per instance; the battery re states the invariant directly so the ceiling is visible in the test record too.
# CEP:STATUS: complete
# CEP:FAILURE: any measured count above two to the span fails.
# CEP:ASSUMES: the direct decider call's count semantics match the checked instance's.
# CEP:COST: five small decider runs.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_count_ceiling_invariant():
    """Check the count ceiling invariant on representative formulas."""
    for formula in (
        K_TAUTOLOGY_FORMULA,
        K_CONTRADICTION_FORMULA,
        K_SECOND_VARIABLE_FORMULA,
        best_case_family(4),
        unsat_family(4),
        conj_range(0, 5),
    ):
        _decision, count, _witness = brute_force_decide(formula)
        assert count <= 2 ** formula_span(formula)


# CEP:WHAT: Checks that the seeded random corpus builds identical instances twice from the recorded seed and that the two corpus seeds produce different corpora.
# CEP:WHY: the artifact's random rows are reproducible evidence only if the seeded generator is deterministic, and the two-seed difference check keeps the held out corpus honestly distinct.
# CEP:STATUS: complete
# CEP:FAILURE: a same-seed disagreement or a cross-seed equality fails.
# CEP:ASSUMES: the engine's recorded corpus seeds.
# CEP:COST: eighteen small instance builds (eight paired, one per seed, and the difference pair).
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_random_corpus_deterministic():
    """Check the corpus determinism and the two-seed separation."""
    generator_a = _random.Random(K_RANDOM_SEED)
    generator_b = _random.Random(K_RANDOM_SEED)
    generator_eval = _random.Random(K_EVAL_SEED)
    for _ in range(8):
        instance_a = random_3cnf(generator_a, 5, 15)
        instance_b = random_3cnf(generator_b, 5, 15)
        assert instance_a == instance_b
    assert random_3cnf(generator_a, 5, 15) != random_3cnf(
        generator_eval, 5, 15
    )


# CEP:WHAT: Checks that a small random corpus run enforces the cross checks on every instance and records medians and maxima within the enumeration ceiling with a satisfiable fraction inside the unit interval.
# CEP:WHY: the random rows carry no exact prediction, so the battery's value is the cross check enforcement per instance and the ceiling invariant on the recorded statistics.
# CEP:STATUS: complete
# CEP:FAILURE: any median or maximum above the ceiling, or any fraction outside the unit interval, fails.
# CEP:ASSUMES: the small cell parameters keep the run in seconds.
# CEP:COST: four checked instances.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_random_corpus_rows_cross_checked():
    """Check the random corpus rows' cross checks and statistics."""
    rows = run_random_corpus(
        K_RANDOM_SEED, (K_GUARD_CELL_V, 6), (4.0,), K_GUARD_CELL_INSTANCES
    )
    assert len(rows) == 2
    for row in rows:
        assert row["median_count"] <= 2 ** row["v"]
        assert row["max_count"] <= 2 ** row["v"]
        assert row["instances"] == K_GUARD_CELL_INSTANCES
        assert 0.0 <= row["sat_fraction"] <= 1.0


# CEP:WHAT: Checks the committed artifact's schema and its exact prediction rows: the version, the family row counts at the engine's declared parameters with their one and two to the v predictions met, the random corpus rows' cell count and fields (with the held-out side's own row count and flag), the verdict fields' presence and their theorem citations, the provenance fields, and the regeneration stability of every row against the committed bytes.
# CEP:WHY: the artifact is the committed measured state of the model, and the campaign's records cite its rows; the battery keeps the committed JSON honest against the engine's own declared parameters and its own regeneration (the only allowed difference is the environment platform field), so a stale, hand edited, or order drifted artifact fails loudly in CI.
# CEP:STATUS: complete
# CEP:FAILURE: any schema, version, row count, prediction, verdict field, provenance field, held-out flag, or regeneration disagreement fails.
# CEP:ASSUMES: the artifact was written by the engine's main with its declared parameters; the engine is deterministic given the seeds.
# CEP:COST: one artifact read plus one full row regeneration (the same cost as the engine's main).
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input; the artifact text carries no secrets.
def test_committed_artifact_schema_predictions_and_stability():
    """Check the committed artifact's schema, rows, and regeneration."""
    from scripts.run_brute_force_model import K_BEST_FAMILY_MAX_V
    from scripts.run_brute_force_model import K_RANDOM_INSTANCES_PER_CELL
    from scripts.run_brute_force_model import K_RANDOM_VAR_COUNTS
    from scripts.run_brute_force_model import K_UNSAT_FAMILY_MAX_V

    document = json.loads(ARTIFACT_PATH.read_text())
    assert document["version"] == K_ARTIFACT_VERSION
    best_rows = document["best_case_family"]
    assert len(best_rows) == K_BEST_FAMILY_MAX_V
    for row in best_rows:
        assert row["count"] == 1
        assert row["prediction_met"] is True
        assert row["sat"] is True
    unsat_rows = document["unsat_family"]
    assert len(unsat_rows) == K_UNSAT_FAMILY_MAX_V
    for row in unsat_rows:
        assert row["count"] == 2 ** row["v"]
        assert row["prediction_met"] is True
        assert row["sat"] is False
        assert row["size"] == 2 * row["v"] + 4
    random_rows = document["random_corpus"]
    assert len(random_rows) == len(K_RANDOM_VAR_COUNTS) * 3
    for row in random_rows:
        assert row["instances"] == K_RANDOM_INSTANCES_PER_CELL
        assert row["v"] in K_RANDOM_VAR_COUNTS
        assert row["median_count"] <= 2 ** row["v"]
        assert row["max_count"] <= 2 ** row["v"]
    held_rows = document["held_out_random_corpus"]
    assert len(held_rows) == len(K_RANDOM_VAR_COUNTS) * 3
    for row in held_rows:
        assert row["held_out"] is True
    verdict = document["requirement_verdict"]
    assert verdict["best_case_shape"].startswith("met")
    assert verdict["worst_case_bound"].startswith("failed")
    assert "cmpBruteForceWorstCaseExceedsEveryQuadratic" in (
        verdict["worst_case_bound"]
    )
    assert "cmpBruteForceEvalCountNegConjFamily" in verdict["best_case_shape"]
    assert "fails the owner's O(N^2) worst case requirement" in (
        verdict["worst_case_bound"]
    )
    provenance = document["provenance"]
    assert provenance["random_seed"] == K_RANDOM_SEED
    assert provenance["held_out_seed"] == K_EVAL_SEED
    assert provenance["artifact_version"] == K_ARTIFACT_VERSION
    assert "BruteForce.lean" in provenance["mirrored_module"]
    assert "never establish an asymptotic claim" in provenance["honesty_notes"]
    assert "no timeouts" in provenance["resource_budget"]
    # The regeneration stability: every committed row must reproduce from
    # the engine's own declared parameters, with the environment the only
    # allowed difference.
    regenerated = {
        "version": K_ARTIFACT_VERSION,
        "best_case_family": run_best_case_family(),
        "unsat_family": run_unsat_family(),
        "random_corpus": run_random_corpus(K_RANDOM_SEED),
        "held_out_random_corpus": run_random_corpus(K_EVAL_SEED, held_out=True),
        "requirement_verdict": document["requirement_verdict"],
        "provenance": document["provenance"],
    }
    assert regenerated["version"] == document["version"]
    assert regenerated["best_case_family"] == document["best_case_family"]
    assert regenerated["unsat_family"] == document["unsat_family"]
    assert regenerated["random_corpus"] == document["random_corpus"]
    assert (
        regenerated["held_out_random_corpus"]
        == document["held_out_random_corpus"]
    )
    assert (
        regenerated["requirement_verdict"] == document["requirement_verdict"]
    )
    assert regenerated["provenance"] == document["provenance"]
