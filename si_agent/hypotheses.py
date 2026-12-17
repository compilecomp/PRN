# CEP:FILE: si_agent/hypotheses.py
# CEP:WHAT: The declared hypothesis space of the PRN-SI agent (design.md sections 82.1 and 84.2): the seven-feature schema K_FEATURE_NAMES (the limitation severity, the subsystem locality, the two goal-directed expected gains of the campaign goal of design.md section 79.5 — the expected speed gain and the expected thinking-accuracy gain —, the expected capability gain, the estimated verification cost, and the regression risk), the LimitationReport and HypothesisSpec records, the deterministic feature extraction from repository diagnostics, and the seeded initial hypothesis bank that the first improvement cycles rank.
# CEP:WHY: design.md section 84.2 places the hypothesis space and the feature extraction from repository diagnostics in si_agent/hypotheses.py, design.md section 82.2 requires the feature families and their normalization to be declared data rather than hidden constants, and design.md section 82.1 declares one expected-gain feature per goal component under the campaign goal of section 79.5 (the expected speed gain and the expected thinking-accuracy gain, adjacent in the schema so the two goal-directed gains read as one block), so the schema, the per-feature extraction rule, and the hand-declared bank values are all named, documented constants of this module.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: extract_features raises ValueError for a LimitationReport whose measurements mapping is not a dict, for a measurement value that is not a number (bools rejected), or for a non-finite measurement value, instead of silently coercing; the declared bank is fixed data with no failure path.
# CEP:ASSUMES: measurement keys use the feature names of K_FEATURE_NAMES; the bank's feature values are hand-declared data (design.md section 82.2), not learned values, and every value carries its rationale in a comment next to the entry; the bank descriptions state real, inspectable limitations of the referenced modules.
# CEP:COST: extract_features is linear in the declared feature count; the bank is constant data.
# CEP:EVIDENCE: si_agent/tests/test_hypotheses.py (the extraction, bank-integrity, SI-H-0006 goal-directed-gains, and determinism tests).
# CEP:SECURITY: no untrusted input; pure deterministic Python with no randomness.

"""The hypothesis space and feature extraction (design.md sections 82.1 and 84.2)."""

import math
from dataclasses import dataclass

# The declared feature schema of design.md section 82.1: seven floats in the
# inclusive unit interval covering the limitation severity, the subsystem
# locality, the two goal-directed expected gains (the expected speed gain
# and the expected thinking-accuracy gain, adjacent because both express the
# campaign goal's two components), the expected capability gain, the
# estimated verification cost, and the regression risk. The name order
# fixes the feature vector order everywhere in the agent (extraction,
# scoring, training).
K_FEATURE_NAMES: tuple[str, ...] = (
    "severity",
    "locality",
    "expected_time_gain",
    "expected_accuracy_gain",
    "expected_capability_gain",
    "verification_cost",
    "risk",
)

# Inclusive unit-interval bound of every declared feature value.
K_FEATURE_LOWER_BOUND: float = 0.0

# Inclusive unit-interval upper bound of every declared feature value.
K_FEATURE_UPPER_BOUND: float = 1.0

# The declared neutral value of an unmeasured feature: a limitation report
# that carries no measurement for a declared feature contributes zero
# (unmeasured), never an error and never a hidden default beyond this one.
K_UNMEASURED_VALUE: float = 0.0


@dataclass(frozen=True)
class LimitationReport:
    # CEP:WHAT: One repository diagnostic: the subsystem carrying the limitation, the limitation description, and the measured quantities keyed by the feature names of K_FEATURE_NAMES.
    # CEP:WHY: design.md section 84.2 requires feature extraction from repository diagnostics; this record is the diagnostic the extraction consumes, and it is frozen so the diagnostic is immutable evidence.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: measurement values are real numbers; extract_features validates, clamps, and raises on invalid entries.
    # CEP:COST: data only.
    # CEP:EVIDENCE: si_agent/tests/test_hypotheses.py.
    # CEP:SECURITY: no untrusted input.
    subsystem: str
    description: str
    measurements: dict[str, float]


@dataclass(frozen=True)
class HypothesisSpec:
    # CEP:WHAT: One improvement hypothesis: the unique identifier, the subsystem, the description, and the seven declared feature values in K_FEATURE_NAMES order.
    # CEP:WHY: design.md section 82.1 defines the hypothesis model as a scoring function over improvement hypotheses; the spec is the unit it ranks, and the frozen record keeps a hypothesis immutable once declared.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only; malformed feature lengths are rejected by the scorer's guard, not here.
    # CEP:ASSUMES: features is a tuple of seven floats within the inclusive unit interval (the schema the extraction produces and the bank declares).
    # CEP:COST: data only.
    # CEP:EVIDENCE: si_agent/tests/test_hypotheses.py (bank integrity) and si_agent/tests/test_hypothesis_model.py (ranking).
    # CEP:SECURITY: no untrusted input.
    hypothesis_id: str
    subsystem: str
    description: str
    features: tuple[float, ...]


# CEP:ID: CS-384
# CEP:WHAT: The deterministic declared mapping from a limitation report's measurements to the seven features of K_FEATURE_NAMES, taken in schema order, with every value clamped into the inclusive unit interval.
# CEP:WHY: design.md section 82.2 requires feature normalization to be declared data: the rule is one documented mapping, not hidden constants, and the clamp keeps every feature inside the declared bounds no matter what the diagnostic measured.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the report is not a LimitationReport, when measurements is not a dict, when a measurement value is not a number (bools rejected), or when a measurement value is non-finite; never returns a value outside the inclusive unit interval.
# CEP:ASSUMES: the per-feature rule is uniform and declared: each feature takes its same-named measurement clamped into [0, 1] (severity, locality, expected_time_gain, expected_accuracy_gain, expected_capability_gain, verification_cost, and risk each read the measurement under their own schema name); an absent declared key contributes the declared unmeasured value K_UNMEASURED_VALUE; measurement keys outside the declared schema are ignored because the schema is the authority.
# CEP:COST: linear in the declared feature count; no randomness.
# CEP:EVIDENCE: si_agent/tests/test_hypotheses.py (the extraction determinism, clamping, and invalid-measurement tests).
# CEP:SECURITY: no untrusted input; deterministic.
def extract_features(report: LimitationReport) -> tuple[float, ...]:
    if not isinstance(report, LimitationReport):
        raise ValueError("extract_features requires a LimitationReport")
    if not isinstance(report.measurements, dict):
        raise ValueError(
            "LimitationReport.measurements must be a dict keyed by the feature"
            " names of the declared schema"
        )
    values = []
    for name in K_FEATURE_NAMES:
        raw = report.measurements.get(name, K_UNMEASURED_VALUE)
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise ValueError(
                f"measurement '{name}' must be a number (bools are rejected):"
                f" {raw!r}"
            )
        if not math.isfinite(raw):
            raise ValueError(f"measurement '{name}' must be finite: {raw!r}")
        clamped = min(K_FEATURE_UPPER_BOUND, max(K_FEATURE_LOWER_BOUND, float(raw)))
        values.append(clamped)
    return tuple(values)


# CEP:ID: CS-385
# CEP:WHAT: The seeded initial hypothesis bank for the first improvement cycles: six hand-declared limitations of the live repository, each with a hand-set feature vector whose every value carries its rationale in a comment (declared data, not learned data).
# CEP:WHY: design.md section 79.2 requires the agent to identify improvement opportunities and section 82.2 requires feature values to be declared data, so the first cycles rank a fixed, documented bank instead of an empty set; the first entry is the graph-validation limitation the first improvement cycle of design.md section 84.5 targets, the second, fourth, and fifth entries are declared but undeveloped limitations across prn_core subsystems (inference, certificates, training), the third is the per-candidate enumeration limitation of the correction loop that the third, goal-directed cycle of design.md section 84.8 targets and promotes (the entry's description preserves the pre-cycle state its candidate artifact's baseline snapshot records), and the sixth is the long-chain message-passing limitation that the second, goal-directed cycle of design.md section 84.7 targets under the declared campaign goal, declaring both goal-directed gains of the seven-feature schema (the expected speed gain and the expected thinking-accuracy gain).
# CEP:STATUS: complete
# CEP:FAILURE: fixed data with no failure path; the integrity test asserts the ids are unique, the feature lengths are seven, and every value is inside the inclusive unit interval.
# CEP:ASSUMES: the descriptions state real, inspectable limitations of the referenced modules as identified at declaration time; the promoted cycles' entries (SI-H-0001, SI-H-0006, and SI-H-0003) preserve their limitations verbatim in their candidate artifacts' baseline snapshots, so their texts describe the pre-cycle states the cycles targeted (the ledger records each promotion and the regression suites re-verify the promoted modules), while the undeveloped entries describe the live modules (the enumeration cost of prn_core/inference/exact.py, the pairwise-only bound composition of prn_core/certificates/bounds.py, and the fixed-schedule trainer of prn_core/training/objectives.py).
# CEP:COST: constant data; no computation.
# CEP:EVIDENCE: si_agent/tests/test_hypotheses.py (bank integrity, the SI-H-0006 goal-directed gains, and determinism).
# CEP:SECURITY: no untrusted input.
def build_initial_hypothesis_bank() -> list[HypothesisSpec]:
    return [
        # The first improvement cycle's target (design.md section 84.5),
        # identified at declaration time and promoted by si-cycle-001: the
        # pre-cycle validate_adjacency walked the matrix in four separate
        # passes (the row-shape pass, the entry type-and-value pass, the
        # diagonal pass, and the symmetry pass), so one fused traversal raises
        # the same ValueErrors with one walk instead of several.
        HypothesisSpec(
            hypothesis_id="SI-H-0001",
            subsystem="prn_core.mathematics.discrete",
            description=(
                "identified at declaration time and preserved verbatim in"
                " the first cycle's candidate artifact, then promoted by"
                " si-cycle-001: the pre-cycle validate_adjacency of"
                " prn_core/mathematics/discrete/graph_properties.py validated"
                " an adjacency matrix in four separate passes (row shape, entry"
                " type and value, diagonal, and symmetry), so the entry scan"
                " plus the diagonal and symmetry revisits traversed the matrix"
                " several times where a single fused pass raises the same"
                " ValueErrors in one traversal; this limitation was the target"
                " of the first improvement cycle of design.md section 84.5"
            ),
            features=(
                # severity 0.7: every graph call in the discrete suite pays
                # the multi-pass validation cost, which the module's own cost
                # declaration calls quadratic per pass.
                0.7,
                # locality 0.9: the change is confined to one leaf function
                # in one module with an unchanged public contract.
                0.9,
                # expected_time_gain 0.5: fusing the passes removes up to
                # two thirds of the validation work; half is the declared
                # expectation for realistic matrix sizes.
                0.5,
                # expected_accuracy_gain 0.0: the fused validator changes no
                # numerical output of any kind, so no thinking-accuracy gain
                # is declared.
                0.0,
                # expected_capability_gain 0.1: no new mathematical
                # predicate; the modest value reflects larger graphs
                # becoming feasible within the same time budget.
                0.1,
                # verification_cost 0.2: the predicates are exact integer
                # checks with an existing test suite covering both the
                # acceptance and every rejection path.
                0.2,
                # risk 0.2: a leaf-function refactor whose residual risk is
                # a changed error message or a missed entry-type edge case.
                0.2,
            ),
        ),
        # Declared, undeveloped: the enumeration cost of exact inference.
        HypothesisSpec(
            hypothesis_id="SI-H-0002",
            subsystem="prn_core.inference",
            description=(
                "the exact kernels of prn_core/inference/exact.py compute"
                " marginals and partition functions by full joint"
                " enumeration, which the module's cost declaration states is"
                " the product of the domain sizes; a variable-elimination"
                " schedule for the same factor graphs would compute the same"
                " exact quantities with less work on sparse structures and"
                " is declared but not developed"
            ),
            features=(
                # severity 0.6: enumeration cost grows with the product of
                # domain sizes, which is exponential in the variable count.
                0.6,
                # locality 0.4: the change touches the inference kernels and
                # their Level 4 correctness obligations, not one leaf.
                0.4,
                # expected_time_gain 0.8: elimination on sparse structures
                # removes the dominant exponential term.
                0.8,
                # expected_accuracy_gain 0.2: variable elimination can reduce
                # accumulated cancellation on deep factors, but the numerics
                # are unchanged in kind, so the declaration stays honest and
                # modest.
                0.2,
                # expected_capability_gain 0.4: larger graphs become exactly
                # solvable, a verified capability domain expansion.
                0.4,
                # verification_cost 0.8: Level 4 correctness obligations
                # require agreement with enumeration on the reference domain.
                0.8,
                # risk 0.5: a new algorithmic path must preserve exact
                # semantics; an intermediate error would distort marginals.
                0.5,
            ),
        ),
        # Declared, undeveloped at declaration time, then developed and
        # promoted by si-cycle-003: the per-candidate re-enumeration of the
        # correction loop.
        HypothesisSpec(
            hypothesis_id="SI-H-0003",
            subsystem="prn_core.diagnostics",
            description=(
                "identified at declaration time and preserved verbatim in"
                " the third cycle's candidate artifact, then promoted by"
                " si-cycle-003: the pre-cycle run_correction_loop of"
                " prn_core/diagnostics/correction.py re-derived the Gibbs"
                " cell probabilities by full joint enumeration for every"
                " candidate evaluation (graph_cell_probabilities per corrected"
                " graph re-derived the assignment enumeration and re-gathered"
                " every factor's values), so a candidate that changed only a"
                " few factors still paid the full enumeration where the"
                " unchanged cells were reusable exactly; this limitation was"
                " the target of the third, goal-directed improvement cycle of"
                " design.md section 84.8"
            ),
            features=(
                # severity 0.4: the repeated cost is real but the declared
                # grids are finite and small.
                0.4,
                # locality 0.5: one loop inside one module, with the
                # kernel contract left untouched.
                0.5,
                # expected_time_gain 0.3: reuse removes only the repeated
                # enumeration share of the loop.
                0.3,
                # expected_accuracy_gain 0.0: the reused cells are bitwise
                # identical to the recomputed ones, so the correction loop's
                # numerical outputs are unchanged.
                0.0,
                # expected_capability_gain 0.0: identical diagnostics and
                # decisions, purely computational.
                0.0,
                # verification_cost 0.3: deterministic grid computations with
                # existing test evidence on the same loop.
                0.3,
                # risk 0.3: the reuse must not change the loop's reported
                # decisions or scores.
                0.3,
            ),
        ),
        # Declared, undeveloped: pairwise-only certified bound composition.
        HypothesisSpec(
            hypothesis_id="SI-H-0004",
            subsystem="prn_core.certificates",
            description=(
                "compose_certified in prn_core/certificates/bounds.py"
                " composes exactly two certified total-variation bounds into"
                " the sum bound, so a chain of approximations composes"
                " pairwise and re-derives its base bounds on every call; an"
                " n-ary composed-certificate record that keeps the validated"
                " intermediate bounds is declared but not developed"
            ),
            features=(
                # severity 0.3: the grid computations are linear and cheap.
                0.3,
                # locality 0.6: confined to the certificate module's records
                # and composition constructor.
                0.6,
                # expected_time_gain 0.2: removes linear-cost recomputation
                # only.
                0.2,
                # expected_accuracy_gain 0.1: an n-ary composed certificate
                # can tighten the recorded error bound modestly compared
                # with pairwise re-derivation.
                0.1,
                # expected_capability_gain 0.2: an n-ary composed-certificate
                # record strengthens the assurance vocabulary.
                0.2,
                # verification_cost 0.4: the pairwise sum bound is
                # Lean-backed; the n-ary extension needs a new Lean
                # obligation.
                0.4,
                # risk 0.3: the records must keep the unguaranteed refusal
                # semantics intact.
                0.3,
            ),
        ),
        # Declared, undeveloped: the fixed training schedule.
        HypothesisSpec(
            hypothesis_id="SI-H-0005",
            subsystem="prn_core.training",
            description=(
                "the trainer of prn_core/training/objectives.py takes"
                " full-batch gradient steps at the fixed learning rate for a"
                " fixed bounded step count inside one scan; an adaptive or"
                " momentum schedule that stays within the same bounded"
                " budget is declared but not developed"
            ),
            features=(
                # severity 0.3: the limitation is convergence speed, not
                # correctness.
                0.3,
                # locality 0.7: the scan body of one trainer module.
                0.7,
                # expected_time_gain 0.3: fewer steps to reach the same
                # loss target.
                0.3,
                # expected_accuracy_gain 0.2: an adaptive schedule can reach
                # a lower loss within the same bounded budget, a modest
                # accuracy gain on the training objective.
                0.2,
                # expected_capability_gain 0.0: same objective, same
                # results, purely computational.
                0.0,
                # verification_cost 0.3: the loss-history monotonicity tests
                # already bound the trainer's behavior.
                0.3,
                # risk 0.4: a schedule change could break the documented
                # non-increasing loss history contract.
                0.4,
            ),
        ),
        # The goal-directed second cycle's target (design.md section 84.7,
        # under the declared campaign goal of design.md section 79.5),
        # identified at declaration time and promoted by the goal-directed
        # cycle: the pre-cycle long-chain marginal underflow and the broadcast
        # message kernel of message passing.
        HypothesisSpec(
            hypothesis_id="SI-H-0006",
            subsystem="prn_core.inference",
            description=(
                "identified at declaration time and preserved verbatim in"
                " the candidate artifact's baseline snapshot, then promoted by"
                " the goal-directed cycle: the pre-cycle chain_marginals of"
                " prn_core/inference/message_passing.py propagated unnormalized"
                " messages along the chain, so the float32 forward messages"
                " underflow to zero on long chains (about one hundred and"
                " twenty steps with small potentials and about two hundred"
                " and forty with typical potentials, the recorded witness"
                " chains), which made every marginal NaN exactly where the"
                " reasoning engine needs them (the zero numerators divide by"
                " zero), and the pairwise message kernel materialized a full"
                " d-by-d broadcast intermediate before its reduction where one"
                " fused matrix-vector product computes the same message; the"
                " candidate is the normalized-sweep marginal with an"
                " accumulated log scale (the scale invariance the Lean"
                " headMarginalScaleInvariant theorem proves) plus the matvec"
                " kernel, and this limitation was the target of the second,"
                " goal-directed improvement cycle of design.md section 84.7"
            ),
            features=(
                # severity 0.9: NaN marginals are broken reasoning outputs on
                # reachable inputs.
                0.9,
                # locality 0.8: one module, two kernels, public contract
                # preserved.
                0.8,
                # expected_time_gain 0.6: the matvec kernel removes the
                # broadcast intermediate; the si-cycle-002 ledger record
                # measures whole-sweep median ratios 1.42 to 1.54 on the
                # timing grid.
                0.6,
                # expected_accuracy_gain 0.9: the underflow failure
                # eliminated: NaN marginals become exact to the float64
                # reference.
                0.9,
                # expected_capability_gain 0.7: long chains become a
                # supported verified input regime.
                0.7,
                # verification_cost 0.3: exact rational references and the
                # existing Lean scale-invariance theorem.
                0.3,
                # risk 0.2: a numerical path change bounded by the
                # differential battery.
                0.2,
            ),
        ),
    ]
