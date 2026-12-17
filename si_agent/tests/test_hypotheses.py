# CEP:FILE: si_agent/tests/test_hypotheses.py
# CEP:WHAT: Tests of the hypothesis space: feature-extraction determinism and schema order, clamping into the inclusive unit interval with the declared unmeasured default, the invalid-measurement ValueError discipline, the initial bank's integrity (unique ids, seven features each inside the unit interval, a minimum size of four, and the graph-validation entry present), the goal-directed cycle target SI-H-0006 (unique id, seven features inside the unit interval, and both goal-directed gains strictly positive), and the bank's determinism.
# CEP:WHY: design.md section 82.2 requires the feature families and normalization to be declared data with deterministic extraction, and section 84.3 requires guard behavior on malformed inputs; the bank is the first cycle's ranking input, so its integrity and determinism are tested directly.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any extraction, clamping, bank-integrity, or determinism assertion failing.
# CEP:ASSUMES: the extraction and bank contracts of si_agent/hypotheses.py; no JAX is needed for this file.
# CEP:COST: constant; no training.
# CEP:EVIDENCE: CI run of si_agent/tests.
# CEP:SECURITY: no untrusted input.

"""Hypothesis space tests: extraction, clamping, and the bank."""

import pytest

from si_agent.hypotheses import K_FEATURE_NAMES
from si_agent.hypotheses import LimitationReport
from si_agent.hypotheses import build_initial_hypothesis_bank
from si_agent.hypotheses import extract_features

# A full measurement set for the extraction tests (one per declared feature).
K_FULL_MEASUREMENTS: dict[str, float] = {
    "severity": 0.4,
    "locality": 0.2,
    "expected_time_gain": 0.9,
    "expected_accuracy_gain": 0.2,
    "expected_capability_gain": 0.1,
    "verification_cost": 0.3,
    "risk": 0.35,
}

# A measurement set with out-of-range values for the clamping test (the
# accuracy gain clamps at the upper bound and the capability gain at the
# lower bound, so both clamp directions are covered).
K_CLAMPED_MEASUREMENTS: dict[str, float] = {
    "severity": 1.7,
    "locality": 0.2,
    "expected_time_gain": 0.9,
    "expected_accuracy_gain": 2.5,
    "expected_capability_gain": -0.4,
    "verification_cost": 0.3,
    "risk": 0.35,
}

# A measurement set missing declared features plus an unknown key (the
# unmeasured-default and the ignored-key rules).
K_PARTIAL_MEASUREMENTS: dict[str, float] = {
    "severity": 0.4,
    "risk": 0.35,
    "ignored_key": 0.8,
}

# The clamped expectation of K_CLAMPED_MEASUREMENTS.
K_CLAMPED_EXPECTATION: tuple[float, ...] = (1.0, 0.2, 0.9, 1.0, 0.0, 0.3, 0.35)

# The partial-set expectation of K_PARTIAL_MEASUREMENTS.
K_PARTIAL_EXPECTATION: tuple[float, ...] = (0.4, 0.0, 0.0, 0.0, 0.0, 0.0, 0.35)

# A measurement set with a non-numeric entry.
K_NONNUMERIC_MEASUREMENTS: dict[str, float] = {
    "severity": "high",
    "locality": 0.2,
    "expected_time_gain": 0.9,
    "expected_accuracy_gain": 0.2,
    "expected_capability_gain": 0.1,
    "verification_cost": 0.3,
    "risk": 0.35,
}

# A measurement set with a boolean entry (bools are ints by subclassing and
# are rejected by their own check).
K_BOOLEAN_MEASUREMENTS: dict[str, float] = {
    "severity": True,
    "locality": 0.2,
    "expected_time_gain": 0.9,
    "expected_accuracy_gain": 0.2,
    "expected_capability_gain": 0.1,
    "verification_cost": 0.3,
    "risk": 0.35,
}

# A measurement set with a non-finite entry.
K_NONFINITE_MEASUREMENTS: dict[str, float] = {
    "severity": 0.4,
    "locality": 0.2,
    "expected_time_gain": 0.9,
    "expected_accuracy_gain": 0.2,
    "expected_capability_gain": 0.1,
    "verification_cost": 0.3,
    "risk": float("nan"),
}

# The subsystem of the first improvement cycle's target limitation.
K_GRAPH_VALIDATION_SUBSYSTEM: str = "prn_core.mathematics.discrete"

# The function the first cycle's target description must name.
K_GRAPH_VALIDATION_FUNCTION: str = "validate_adjacency"

# Minimum bank size the design's first cycles require.
K_MINIMUM_BANK_SIZE: int = 4

# The hypothesis id of the second, goal-directed cycle's target (design.md
# section 84.7).
K_GOAL_DIRECTED_CYCLE_TARGET_ID: str = "SI-H-0006"

# The two goal-directed gain feature names of the campaign goal's two
# objective components (design.md sections 79.5 and 82.1: the expected speed
# gain and the expected thinking-accuracy gain).
K_GOAL_DIRECTED_GAIN_NAMES: tuple[str, ...] = (
    "expected_time_gain",
    "expected_accuracy_gain",
)

# A description shared by the test reports.
K_TEST_DESCRIPTION: str = "a limitation report for the test suite"


# CEP:WHAT: The extraction determinism test: two extractions of one report produce identical tuples in the declared schema order.
# CEP:WHY: design.md section 82.2 requires deterministic feature extraction; the order is the declared schema's order, not dict order (standard.md chapter 28.3).
# CEP:STATUS: complete
# CEP:FAILURE: any drift in values or order between the two extractions.
# CEP:ASSUMES: the declared rule of si_agent/hypotheses.py.
# CEP:COST: two extractions.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_extract_features_is_deterministic_and_schema_ordered():
    report = LimitationReport(
        subsystem=K_GRAPH_VALIDATION_SUBSYSTEM,
        description=K_TEST_DESCRIPTION,
        measurements=K_FULL_MEASUREMENTS,
    )
    first = extract_features(report)
    second = extract_features(report)
    assert first == second
    assert len(first) == len(K_FEATURE_NAMES)
    assert first == tuple(K_FULL_MEASUREMENTS[name] for name in K_FEATURE_NAMES)


# CEP:WHAT: The clamping test: measurements outside the unit interval are clamped to the declared bounds.
# CEP:WHY: design.md section 82.2 requires declared normalization; the clamp keeps every feature inside the declared bounds regardless of what the diagnostic measured.
# CEP:STATUS: complete
# CEP:FAILURE: any value outside the inclusive unit interval after extraction.
# CEP:ASSUMES: the declared rule of si_agent/hypotheses.py.
# CEP:COST: one extraction.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_extract_features_clamps_into_unit_interval():
    report = LimitationReport(
        subsystem=K_GRAPH_VALIDATION_SUBSYSTEM,
        description=K_TEST_DESCRIPTION,
        measurements=K_CLAMPED_MEASUREMENTS,
    )
    values = extract_features(report)
    assert values == K_CLAMPED_EXPECTATION
    assert all(0.0 <= value <= 1.0 for value in values)


# CEP:ID: CS-398
# CEP:WHAT: The unmeasured-default and unknown-key rules: a missing declared feature contributes the declared zero, an unknown measurement key is ignored, and the two rules together keep the declared mapping the single authority.
# CEP:WHY: design.md section 82.2 requires the normalization rule to be declared data; the test pins the declared behavior instead of an implicit one.
# CEP:STATUS: complete
# CEP:FAILURE: any deviation from the declared defaults.
# CEP:ASSUMES: the declared rule of si_agent/hypotheses.py.
# CEP:COST: one extraction.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_extract_features_defaults_unmeasured_and_ignores_unknown_keys():
    report = LimitationReport(
        subsystem=K_GRAPH_VALIDATION_SUBSYSTEM,
        description=K_TEST_DESCRIPTION,
        measurements=K_PARTIAL_MEASUREMENTS,
    )
    assert extract_features(report) == K_PARTIAL_EXPECTATION


# CEP:ID: CS-399
# CEP:WHAT: The invalid-measurement test: non-numeric, boolean, and non-finite measurement values, a measurements mapping that is not a dict, and a report that is not a LimitationReport all raise ValueError.
# CEP:WHY: design.md section 84.3 requires guard behavior on malformed inputs; the extraction must fail loudly instead of silently coercing (the repository's exact-int precedent).
# CEP:STATUS: complete
# CEP:FAILURE: any of the malformed reports being accepted.
# CEP:ASSUMES: the declared guards of si_agent/hypotheses.py.
# CEP:COST: five guard evaluations.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_extract_features_rejects_invalid_reports_and_measurements():
    cases = (
        LimitationReport(
            subsystem=K_GRAPH_VALIDATION_SUBSYSTEM,
            description=K_TEST_DESCRIPTION,
            measurements=K_NONNUMERIC_MEASUREMENTS,
        ),
        LimitationReport(
            subsystem=K_GRAPH_VALIDATION_SUBSYSTEM,
            description=K_TEST_DESCRIPTION,
            measurements=K_BOOLEAN_MEASUREMENTS,
        ),
        LimitationReport(
            subsystem=K_GRAPH_VALIDATION_SUBSYSTEM,
            description=K_TEST_DESCRIPTION,
            measurements=K_NONFINITE_MEASUREMENTS,
        ),
        LimitationReport(
            subsystem=K_GRAPH_VALIDATION_SUBSYSTEM,
            description=K_TEST_DESCRIPTION,
            measurements=[K_FULL_MEASUREMENTS],
        ),
    )
    for invalid in cases:
        with pytest.raises(ValueError):
            extract_features(invalid)
    with pytest.raises(ValueError):
        extract_features(K_FULL_MEASUREMENTS)


# CEP:ID: CS-400
# CEP:WHAT: The initial bank integrity test: the bank holds at least four entries, the ids are unique, every feature vector has seven values inside the inclusive unit interval, every subsystem is a non-empty string, and the graph-validation limitation of the first improvement cycle (subsystem prn_core.mathematics.discrete naming validate_adjacency) is present.
# CEP:WHY: design.md section 84.5 requires the first cycle to target the agent-identified graph-validation limitation and section 82.1 requires the bank to be the ranking input, so its shape, bounds, uniqueness, and first-cycle entry are pinned.
# CEP:STATUS: complete
# CEP:FAILURE: a duplicate id, a wrong length, an out-of-bounds value, or a missing first-cycle entry fails the test.
# CEP:ASSUMES: the declared bank of si_agent/hypotheses.py.
# CEP:COST: one bank build.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_initial_hypothesis_bank_integrity():
    bank = build_initial_hypothesis_bank()
    assert len(bank) >= K_MINIMUM_BANK_SIZE
    identifiers = [spec.hypothesis_id for spec in bank]
    assert len(set(identifiers)) == len(identifiers)
    for spec in bank:
        assert isinstance(spec.subsystem, str) and spec.subsystem
        assert len(spec.features) == len(K_FEATURE_NAMES)
        assert all(0.0 <= value <= 1.0 for value in spec.features)
    graph_entries = [
        spec
        for spec in bank
        if spec.subsystem == K_GRAPH_VALIDATION_SUBSYSTEM
        and K_GRAPH_VALIDATION_FUNCTION in spec.description
    ]
    assert graph_entries


# CEP:ID: CS-401
# CEP:WHAT: The bank determinism test: two builds produce the same ids in the same order with the same feature values.
# CEP:WHY: design.md section 82.2 requires declared data to be deterministic, and standard.md chapter 28.3 forbids output dependence on dict or hash order; the bank is fixed data, so two builds must agree exactly.
# CEP:STATUS: complete
# CEP:FAILURE: any drift in ids, order, or feature values between two builds.
# CEP:ASSUMES: the declared bank of si_agent/hypotheses.py.
# CEP:COST: two bank builds.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_initial_hypothesis_bank_is_deterministic():
    first = build_initial_hypothesis_bank()
    second = build_initial_hypothesis_bank()
    assert [spec.hypothesis_id for spec in first] == [
        spec.hypothesis_id for spec in second
    ]
    assert [spec.features for spec in first] == [spec.features for spec in second]


# CEP:ID: CS-462
# CEP:WHAT: The goal-directed cycle target test: SI-H-0006 exists in the bank with a unique id, a seven-value feature vector inside the inclusive unit interval, and both goal-directed gains declared strictly positive (the expected speed gain and the expected thinking-accuracy gain), the declared goal-relevance of the second cycle's target under the campaign goal.
# CEP:WHY: design.md section 82.1 declares one expected-gain feature per goal component of the campaign goal of section 79.5 and states that a hypothesis declaring neither goal-directed gain cannot be selected as a goal-directed cycle's target, so the cycle-002 target must declare both gains strictly positive; the unique-id and bounds assertions keep the entry inside the bank's integrity contract.
# CEP:STATUS: complete
# CEP:FAILURE: a missing SI-H-0006, a duplicated id, a wrong feature count, an out-of-bounds value, or a non-positive goal-directed gain fails the test.
# CEP:ASSUMES: the declared bank of si_agent/hypotheses.py.
# CEP:COST: one bank build.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_goal_directed_cycle_target_declares_both_goal_gains():
    bank = build_initial_hypothesis_bank()
    identifiers = [spec.hypothesis_id for spec in bank]
    assert identifiers.count(K_GOAL_DIRECTED_CYCLE_TARGET_ID) == 1
    target = next(
        spec for spec in bank if spec.hypothesis_id == K_GOAL_DIRECTED_CYCLE_TARGET_ID
    )
    assert len(target.features) == len(K_FEATURE_NAMES)
    assert all(0.0 <= value <= 1.0 for value in target.features)
    declared = dict(zip(K_FEATURE_NAMES, target.features))
    for gain_name in K_GOAL_DIRECTED_GAIN_NAMES:
        assert declared[gain_name] > 0.0
