# CEP:FILE: benchmarks/run_generalization_suite.py
# CEP:WHAT: The PRN-Generalization benchmark gate (design.md section 45): unseen graph topologies (a hub-and-leaves star, a bipartite cross-pair graph, and a layered chain with cross-layer skip edges), distribution shift (skewed near-0/1 potential entries plus a predictive NLL agreement row), a deliberately misspecified factor, incomplete and impossible evidence, and the amortized-inference degradation rows, each reported as per-problem rows (metric, declared tolerance, PASS/FAIL, detail) against independent plain-NumPy enumeration references, with a summary counts table and a non-zero exit on any breach.
# CEP:WHY: design.md section 45 defines the PRN-Generalization suite (unseen graph topologies, distribution shift, misspecified factors, incomplete evidence) and section 46.2 mandates independent reference implementations (plain NumPy loops over the full joint, never prn_core itself as ground truth) with exact answers wherever they can be calculated; section 44 forbids a single combined score, so every problem carries its own metric and tolerance through the shared benchmarks.suite_rows.outcome row; the amortized rows reuse the fixed design.md section 16 chain machinery of prn_core/inference/amortized.py exactly as tests/test_amortized.py drives it (one jax.random.PRNGKey(K_AMORTIZED_SEED) training run).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: exits non-zero ("GENERALIZATION GATE FAILED") when any declared tolerance is breached; the impossible-evidence row fails when either side reports non-zero mass instead of the detected zero (a silent NaN would fail that row); the misspecification rows fail when PRN disagrees with the reference on the SAME wrong model (a silent repair is a failure, not a pass).
# CEP:ASSUMES: enumerable family instances (five variables with domains of at most three values, at most 72 joint assignments); the topology families are the families the existing PRN-Discrete generator does not emit (mixed-domain pairwise potentials on stars and bipartite cross pairs, skip-edge layered chains, no root priors and no unary-per-variable CPT structure), which is a coverage claim, not a strict structural-disjointness claim (the discrete generator emits general parent-indexed DAGs including star-shaped ones).
# CEP:COST: the family references enumerate at most 72 assignments per instance (six instances per table family per topology family, twelve per table family across the two topology table families); the amortized category trains the recognition network once for the module's fixed 600-step budget (lru-cached) and evaluates two held-out encodings.
# CEP:EVIDENCE: tests/test_generalization_suite.py and the gate run recorded in the task report.
# CEP:SECURITY: no untrusted input; fixed seeds only (np.random.RandomState with declared per-family seeds, one jax.random.PRNGKey built from the amortized module's declared seed).

"""PRN-Generalization: the generalization gate with independent references."""

import functools
import sys

import jax
import jax.numpy as jnp
import numpy as np

from benchmarks.suite_rows import outcome
from prn_core.evaluation.metrics import kl_divergence
from prn_core.evaluation.metrics import marginal_error
from prn_core.evaluation.metrics import negative_log_likelihood
from prn_core.evaluation.metrics import total_variation
from prn_core.inference.amortized import K_AMORTIZED_SEED
from prn_core.inference.amortized import K_BINARY_DOMAIN
from prn_core.inference.amortized import K_CHAIN_LENGTH
from prn_core.inference.amortized import K_EVIDENCE_VARIABLE_B
from prn_core.inference.amortized import K_EVIDENCE_VARIABLE_C
from prn_core.inference.amortized import K_HELDOUT_CONFIGS
from prn_core.inference.amortized import K_LATENT_VARIABLE
from prn_core.inference.amortized import amortized_posterior
from prn_core.inference.amortized import encode_evidence
from prn_core.inference.amortized import evidence_from_config
from prn_core.inference.amortized import exact_root_posterior
from prn_core.inference.amortized import run_amortized_training
from prn_core.models.prn import build_model
from prn_core.models.prn import query_conditional
from prn_core.models.prn import query_marginals
from prn_core.models.prn import query_partition

# Topology family names (design.md section 45 "unseen graph topologies").
K_STAR_FAMILY: str = "star"
K_BIPARTITE_FAMILY: str = "bipartite"
K_LAYERED_FAMILY: str = "layered"

# Star family: one hub variable (index 0) with pairwise factors to four leaves.
K_STAR_DOMAINS: tuple = (2, 2, 3, 2, 3)
K_STAR_SCOPES: tuple = ((0, 1), (0, 2), (0, 3), (0, 4))

# Bipartite family: left variables 0 and 1, right variables 2, 3, and 4, with cross pair factors only.
K_BIPARTITE_DOMAINS: tuple = (2, 2, 3, 2, 3)
K_BIPARTITE_SCOPES: tuple = ((0, 2), (0, 3), (1, 3), (1, 4))

# Layered family: layers (0) | (1, 2) | (3, 4) with chain edges between adjacent layers plus cross-layer skip edges from variable 0 to layer 2.
K_LAYERED_DOMAINS: tuple = (2, 2, 3, 2, 2)
K_LAYERED_SCOPES: tuple = ((0, 1), (0, 2), (1, 3), (2, 4), (0, 3), (0, 4))

# Topology lookup by family name (fixed literal dict; key lookup only, never iterated for output order).
K_TOPOLOGY_BY_NAME: dict = {
    K_STAR_FAMILY: (K_STAR_DOMAINS, K_STAR_SCOPES),
    K_BIPARTITE_FAMILY: (K_BIPARTITE_DOMAINS, K_BIPARTITE_SCOPES),
    K_LAYERED_FAMILY: (K_LAYERED_DOMAINS, K_LAYERED_SCOPES),
}

# Per-family fixed seeds of the topology and shift instances (two seeds per family, section 45 family matrix).
K_STAR_SEEDS: tuple = (3101, 3102)
K_BIPARTITE_SEEDS: tuple = (3201, 3202)
K_LAYERED_SEEDS: tuple = (3301, 3302)

# Declared family order with per-family seeds (fixed tuple; the row order is semantic).
K_FAMILY_SEEDS: tuple = (
    (K_STAR_FAMILY, K_STAR_SEEDS),
    (K_BIPARTITE_FAMILY, K_BIPARTITE_SEEDS),
    (K_LAYERED_FAMILY, K_LAYERED_SEEDS),
)

# Table family names: the uniform-ish entries of the discrete suite versus the skewed family.
K_TABLE_FAMILY_UNIFORM: str = "uniform"
K_TABLE_FAMILY_SKEWED: str = "skewed"

# Entry floor of the uniform-ish table family (the discrete suite's CPT entry floor).
K_UNIFORM_ENTRY_FLOOR: float = 0.05

# Skewed family transform: p = 0.02 + 0.96 * u^3 with u a fixed-seed uniform draw (design.md section 45 distribution shift: entries concentrated near 0/1).
K_SKEW_FLOOR: float = 0.02
K_SKEW_SPAN: float = 0.96
K_SKEW_EXPONENT: int = 3

# Row-name prefixes of the two family-matrix categories.
K_TOPOLOGY_ROW_PREFIX: str = "unseen_topology"
K_SHIFT_ROW_PREFIX: str = "shift"

# Gate tolerance of the unseen-topology family rows (worst marginal error, KL, and TV).
K_TOPOLOGY_TOLERANCE: float = 1e-5

# Gate tolerance of the distribution-shift family rows (worst marginal error, KL, and TV).
K_SHIFT_TOLERANCE: float = 1e-5

# Gate tolerance of the misspecified-model agreement rows.
K_MISSPEC_TOLERANCE: float = 1e-5

# Gate tolerance of the incomplete-evidence conditional rows.
K_CONDITIONAL_TOLERANCE: float = 1e-5

# Gate tolerance of the predictive NLL agreement row (float32 PRN against the float64 reference).
K_NLL_TOLERANCE: float = 1e-6

# Boolean-row encoding: metric 0 passes against tolerance 0, metric 1 fails.
K_BOOLEAN_PASS: float = 0.0
K_BOOLEAN_FAIL: float = 1.0
K_BOOLEAN_TOLERANCE: float = 0.0

# Exact-zero mass threshold: products with an exact zero table entry are exactly zero in IEEE arithmetic.
K_EXACT_ZERO_MASS: float = 0.0

# Misspecification fixture: a three-variable chain whose BC factor table is deliberately replaced by a wrong (still valid) table.
K_MISSPEC_DOMAINS: tuple = (2, 2, 2)
K_MISSPEC_PRIOR_A: np.ndarray = np.asarray([0.5, 0.5], dtype=np.float64)
K_MISSPEC_PAIR_AB: np.ndarray = np.asarray([[0.7, 0.3], [0.2, 0.8]], dtype=np.float64)
K_MISSPEC_PAIR_BC_CORRECT: np.ndarray = np.asarray([[0.6, 0.4], [0.1, 0.9]], dtype=np.float64)
K_MISSPEC_PAIR_BC_WRONG: np.ndarray = np.asarray([[0.9, 0.1], [0.3, 0.7]], dtype=np.float64)
K_MISSPEC_FACTOR_INDEX: int = 2

# Incomplete-evidence row: the star instance seed and the declared partial evidence (leaves 1 and 4 observed, hub and leaves 2 and 3 free).
K_INCOMPLETE_EVIDENCE_SEED: int = 3101
K_INCOMPLETE_EVIDENCE: dict = {1: 1, 4: 2}

# Predictive NLL row: the shifted star instance seed, the full-leaf evidence (so the conditional is exactly the hub row p(hub | leaves)), and the declared observed hub value (the anti-modal state; measured NLL difference 2.4e-7).
K_NLL_SEED: int = 3401
K_NLL_EVIDENCE: dict = {1: 1, 2: 1, 3: 0, 4: 2}
K_NLL_OBSERVED_OUTCOME: int = 0

# Impossible-evidence fixture: the AB pair table carries an exact zero entry at (A=1, B=0).
K_IMPOSSIBLE_DOMAINS: tuple = (2, 2, 2)
K_IMPOSSIBLE_PRIOR_A: np.ndarray = np.asarray([0.5, 0.5], dtype=np.float64)
K_IMPOSSIBLE_PAIR_AB: np.ndarray = np.asarray([[0.6, 0.4], [0.0, 1.0]], dtype=np.float64)
K_IMPOSSIBLE_PAIR_BC: np.ndarray = np.asarray([[0.5, 0.5], [0.3, 0.7]], dtype=np.float64)
K_IMPOSSIBLE_EVIDENCE: dict = {K_LATENT_VARIABLE: 1, K_EVIDENCE_VARIABLE_B: 0}

# In-distribution amortized row tolerance: the held-out KL bound tests/test_amortized.py asserts (measured worst 0.0069).
K_AMORTIZED_HELDOUT_TOLERANCE: float = 0.05

# Shifted teacher chain CPTs: the design.md section 16 chain topology with every entry replaced by a skewed constant near 0/1.
K_SHIFT_P_A_ONE: float = 0.95
K_SHIFT_P_B_ONE_GIVEN_A_ONE: float = 0.95
K_SHIFT_P_B_ONE_GIVEN_A_ZERO: float = 0.05
K_SHIFT_P_C_ONE_GIVEN_B_ONE: float = 0.95
K_SHIFT_P_C_ONE_GIVEN_B_ZERO: float = 0.05

# Shifted amortized row tolerance: measured worst shifted KL 0.7784 over the two held-out evidence encodings; the bound keeps roughly double margin and asserts the recognition network does not collapse (a collapsed row would put zero mass where the shifted posterior is positive and yield inf).
K_AMORTIZED_SHIFT_TOLERANCE: float = 1.5


# Tolerance of the shifted-teacher independence row: the exact-core teacher
# versus the plain-NumPy enumeration of the same shifted chain (float32 kernel
# against float64 reference).
K_SHIFTED_TEACHER_TOLERANCE: float = 1e-5

# Cache depth of the lru-cached amortized training run (the gate trains the recognition network exactly once).
K_CACHE_SIZE: int = 1


# CEP:WHAT: Draws one positive potential table of the declared family: uniform-ish entries over the floor, or skewed entries p = 0.02 + 0.96 * u^3 concentrated near 0/1, normalized to unit table mass.
# CEP:WHY: The two table families implement the distribution-shift contrast of design.md section 45 (the skewed family replaces the uniform-ish family of the discrete suite); table normalization keeps the partition magnitudes comparable across families while leaving the entry proportions (the actual shift) untouched.
# CEP:STATUS: complete
# CEP:FAILURE: none; entries are bounded away from zero by the declared floors.
# CEP:ASSUMES: NumPy RandomState draws; the shape matches a family scope.
# CEP:COST: linear in the table entry count.
# CEP:EVIDENCE: tests/test_generalization_suite.py::test_skewed_family_reference_agreement.
# CEP:SECURITY: deterministic generation from the explicit fixed seed.
def draw_table(rng, shape, table_family):
    raw = rng.uniform(size=shape)
    if table_family == K_TABLE_FAMILY_SKEWED:
        table = K_SKEW_FLOOR + K_SKEW_SPAN * raw ** K_SKEW_EXPONENT
    else:
        table = K_UNIFORM_ENTRY_FLOOR + (1.0 - K_UNIFORM_ENTRY_FLOOR) * raw
    return table / table.sum()


# CEP:WHAT: Builds one benchmark instance of a declared topology family: the family's domains and pair-factor scopes with tables drawn from the declared table family by one fixed-seed RandomState.
# CEP:WHY: design.md section 45 requires graph topologies the PRN-Discrete generator never produces (a hub-and-leaves star of pairwise potentials, a bipartite cross-pair graph, a layered chain with cross-layer skip edges); the structure is declared as constants and only the tables are random, so the unseen-shape claim is auditable.
# CEP:STATUS: complete
# CEP:FAILURE: raises KeyError on an unknown family name (loud failure, no silent fallback).
# CEP:ASSUMES: the family name is one of the declared topology constants.
# CEP:COST: linear in the factor count.
# CEP:EVIDENCE: the topology rows of this gate's report and tests/test_generalization_suite.py.
# CEP:SECURITY: deterministic generation only (np.random.RandomState with the caller's fixed seed).
def build_family_instance(family, seed, table_family):
    domains, scopes = K_TOPOLOGY_BY_NAME[family]
    rng = np.random.RandomState(seed)
    factors = []
    for scope in scopes:
        shape = [int(domains[variable]) for variable in scope]
        factors.append((list(scope), draw_table(rng, shape, table_family)))
    return list(domains), factors


# CEP:ID: CS-246
# CEP:WHAT: The INDEPENDENT plain-NumPy reference joint of an instance: a full mixed-radix enumeration of every assignment of the domains with the product of the factor table entries, in float64 with no prn_core code involved.
# CEP:WHY: design.md section 46.2 mandates an independently written reference implementation ("Do not use PRN itself to generate its own ground truth"); this deliberately naive loop shares no code path with the JAX kernels under test and covers the star, bipartite, and layered families the discrete suite's reference does not.
# CEP:STATUS: complete
# CEP:FAILURE: none; exact enumeration.
# CEP:ASSUMES: positive domains and factor scopes within range.
# CEP:COST: O(product of domains times factor count) per instance (at most 72 assignments).
# CEP:EVIDENCE: tests/test_generalization_suite.py (reference agreement on every fixture).
# CEP:SECURITY: no untrusted input; deterministic.
def reference_joint_masses(domains, factors):
    total = int(np.prod(domains))
    joint = np.zeros((total,), dtype=np.float64)
    strides = []
    stride = 1
    for domain in reversed(domains):
        strides = [stride] + strides
        stride = stride * int(domain)
    for assignment_index in range(total):
        values = [
            (assignment_index // strides[variable]) % int(domains[variable])
            for variable in range(len(domains))
        ]
        mass = 1.0
        for scope, table in factors:
            mass = mass * float(table[tuple(values[variable] for variable in scope)])
        joint[assignment_index] = mass
    return joint


# CEP:WHAT: The INDEPENDENT plain-NumPy reference marginals of an instance: the joint reshaped over the domain axes with every other axis summed out, per variable, renormalized.
# CEP:WHY: The exact marginals are the ground truth of the unseen-topology and distribution-shift rows; computing them by axis summation over the independent joint keeps the reference a separate implementation from prn_core's exact kernels.
# CEP:STATUS: complete
# CEP:FAILURE: none; exact arithmetic on the enumerated joint.
# CEP:ASSUMES: positive-domain instance with strictly positive joint mass.
# CEP:COST: one axis reduction per variable over the enumerated joint.
# CEP:EVIDENCE: tests/test_generalization_suite.py (fixture agreement).
# CEP:SECURITY: no untrusted input; deterministic.
def reference_marginal_rows(domains, factors):
    joint = reference_joint_masses(domains, factors).reshape(list(domains))
    rows = []
    for variable in range(len(domains)):
        other_axes = tuple(axis for axis in range(len(domains)) if axis != variable)
        summed = np.sum(joint, axis=other_axes)
        rows.append(np.asarray(summed, dtype=np.float64) / float(summed.sum()))
    return rows


# CEP:ID: CS-247
# CEP:WHAT: The INDEPENDENT plain-NumPy reference conditional: the joint sliced at the evidence values (axes of the free variables, in ascending free-variable order), renormalized with an explicit float64 conversion, plus the evidence mass itself.
# CEP:WHY: The incomplete-evidence rows need p(free | evidence) on a reference implementation with no prn_core involvement; returning the evidence mass separately lets the impossible-evidence row detect zero mass before any normalization (the declared failure is a silent NaN, never a crash here).
# CEP:STATUS: complete
# CEP:FAILURE: zero evidence mass returns the all-zero masked table with mass 0 (the caller detects the zero and never normalizes).
# CEP:ASSUMES: evidence keys are in-range variable indices with in-range values.
# CEP:COST: one enumeration plus one slice reduction.
# CEP:EVIDENCE: tests/test_generalization_suite.py (conditional agreement and zero-mass detection).
# CEP:SECURITY: no untrusted input; deterministic.
def reference_conditional_table(domains, factors, evidence):
    joint = reference_joint_masses(domains, factors).reshape(list(domains))
    indexer = [slice(None)] * len(domains)
    for variable, value in sorted(evidence.items()):
        indexer[int(variable)] = int(value)
    masked = joint[tuple(indexer)]
    mass = float(masked.sum())
    if mass <= K_EXACT_ZERO_MASS:
        return masked, mass
    conditional = np.asarray(masked / mass, dtype=np.float64)
    return conditional, mass


# CEP:WHAT: Runs the PRN exact marginals of an instance through the model facade (validation airlock included).
# CEP:WHY: The comparison path goes through the public facade so the tested surface is the one every other benchmark and test calls; build_model normalizes the NumPy tables into the float32 kernels.
# CEP:STATUS: complete
# CEP:FAILURE: an airlock violation raises ValueError (the generated instances are structurally valid, so this never fires on the declared fixtures).
# CEP:ASSUMES: instance factor tables match the declared domains.
# CEP:COST: full enumeration per variable.
# CEP:EVIDENCE: the rows of this gate and tests/test_generalization_suite.py.
# CEP:SECURITY: no untrusted input.
def prn_marginal_rows(domains, factors):
    graph = build_model(domains, factors)
    return query_marginals(graph)


# CEP:WHAT: The worst marginal absolute error between the reference rows and the PRN rows over all variables.
# CEP:WHY: design.md section 14/44 makes marginal error the headline exact-inference accuracy metric against the independent reference; the worst case is the reported form.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: aligned rows per variable.
# CEP:COST: linear in the variable count.
# CEP:EVIDENCE: the family rows of this gate's report.
# CEP:SECURITY: no untrusted input.
def worst_marginal_error(reference_rows, prn_rows):
    worst = 0.0
    for variable in range(len(reference_rows)):
        error = float(marginal_error(jnp.asarray(reference_rows[variable]), prn_rows[variable]))
        worst = max(worst, error)
    return worst


# CEP:WHAT: The worst KL divergence between the reference rows and the PRN rows over all variables.
# CEP:WHY: design.md section 44 lists KL as a primary inference-accuracy metric that must be reported separately from the marginal error; the reference row is the first argument, mirroring run_discrete_suite.py.
# CEP:STATUS: complete
# CEP:FAILURE: inf when a PRN row has zero mass where the reference is positive (absolute-continuity violation, reported not clipped).
# CEP:ASSUMES: strictly positive rows on both sides.
# CEP:COST: linear in the variable count.
# CEP:EVIDENCE: the family rows of this gate's report.
# CEP:SECURITY: no untrusted input.
def worst_kl_over_rows(reference_rows, prn_rows):
    worst = 0.0
    for variable in range(len(reference_rows)):
        divergence = float(kl_divergence(jnp.asarray(reference_rows[variable]), prn_rows[variable]))
        worst = max(worst, divergence)
    return worst


# CEP:WHAT: The worst total-variation distance between the reference rows and the PRN rows over all variables.
# CEP:WHY: design.md section 44 lists TV as the metric that stays finite on all mass configurations; it is reported per family next to the error and KL.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: aligned rows per variable.
# CEP:COST: linear in the variable count.
# CEP:EVIDENCE: the family rows of this gate's report.
# CEP:SECURITY: no untrusted input.
def worst_tv_over_rows(reference_rows, prn_rows):
    worst = 0.0
    for variable in range(len(reference_rows)):
        variation = float(total_variation(jnp.asarray(reference_rows[variable]), prn_rows[variable]))
        worst = max(worst, variation)
    return worst


# CEP:ID: CS-248
# CEP:WHAT: The worst marginal error, KL, and TV of one family's seeded instances: for each seed, the instance's reference marginals and PRN marginals compared with the metric kernels, reduced to the worst value per metric.
# CEP:WHY: The per-family worst-value reduction is shared by the unseen-topology and distribution-shift categories (same topologies, same seeds, only the table family differs); isolating it keeps the paired contrast exactly comparable and the row builder free of metric plumbing.
# CEP:STATUS: complete
# CEP:FAILURE: none; metric values above tolerance surface in the caller's rows.
# CEP:ASSUMES: the declared family topologies and per-family seeds.
# CEP:COST: one enumeration per seed on both sides plus per-variable metric reductions.
# CEP:EVIDENCE: the family rows of this gate's report.
# CEP:SECURITY: deterministic generation only.
def family_instance_metrics(family, seeds, table_family):
    worst_error = 0.0
    worst_kl = 0.0
    worst_tv = 0.0
    for seed in seeds:
        domains, factors = build_family_instance(family, seed, table_family)
        reference = reference_marginal_rows(domains, factors)
        prn = prn_marginal_rows(domains, factors)
        worst_error = max(worst_error, worst_marginal_error(reference, prn))
        worst_kl = max(worst_kl, worst_kl_over_rows(reference, prn))
        worst_tv = max(worst_tv, worst_tv_over_rows(reference, prn))
    return worst_error, worst_kl, worst_tv


# CEP:ID: CS-249
# CEP:WHAT: Runs the family matrix of one table family over the three topology families and two seeds each, emitting per-family worst-marginal-error, worst-KL, and worst-TV rows against the declared tolerance.
# CEP:WHY: design.md section 45 "unseen graph topologies" and "distribution shift" are both family-matrix measurements, and section 44 requires the three inference metrics reported separately per family with no collapsed score; one shared builder emits both categories' rows in exactly the same shape.
# CEP:STATUS: complete
# CEP:FAILURE: a breached tolerance sets the row's pass flag to False and the gate exits non-zero.
# CEP:ASSUMES: the declared family topologies and per-family seeds.
# CEP:COST: six instances per table family, each an enumeration on both sides plus per-variable metric reductions.
# CEP:EVIDENCE: the topology and shift rows of this gate's report.
# CEP:SECURITY: deterministic generation only.
def family_metric_rows(row_prefix, table_family, tolerance):
    rows = []
    for family, seeds in K_FAMILY_SEEDS:
        worst_error, worst_kl, worst_tv = family_instance_metrics(
            family, seeds, table_family
        )
        detail = (
            f"worst over {len(seeds)} seeded {family} instances "
            f"of the {table_family} table family"
        )
        rows.append(
            outcome(
                f"{row_prefix}_{family}_marginal_error",
                worst_error,
                tolerance,
                detail,
            )
        )
        rows.append(outcome(f"{row_prefix}_{family}_kl", worst_kl, tolerance, detail))
        rows.append(outcome(f"{row_prefix}_{family}_tv", worst_tv, tolerance, detail))
    return rows


# CEP:WHAT: The unseen-topology category rows: the family matrix under the uniform-ish table family.
# CEP:WHY: Separating the category wrapper from the shared builder keeps the gate's category structure explicit (design.md section 45 bullet per category).
# CEP:STATUS: complete
# CEP:FAILURE: propagates row breaches to the gate driver.
# CEP:ASSUMES: the declared topology constants.
# CEP:COST: the family-matrix cost of one table family.
# CEP:EVIDENCE: the unseen_topology rows of this gate's report.
# CEP:SECURITY: deterministic generation only.
def rows_unseen_topology():
    return family_metric_rows(
        K_TOPOLOGY_ROW_PREFIX, K_TABLE_FAMILY_UNIFORM, K_TOPOLOGY_TOLERANCE
    )


# CEP:WHAT: The distribution-shift category rows: the family matrix under the skewed table family plus the predictive NLL agreement row.
# CEP:WHY: design.md section 45 distribution shift is measured on the same topologies with skewed entries (the paired contrast against the uniform-ish family) and one predictive NLL row verifying the two sides agree on a conditional prediction.
# CEP:STATUS: complete
# CEP:FAILURE: propagates row breaches to the gate driver.
# CEP:ASSUMES: the declared topology and skew constants.
# CEP:COST: the family-matrix cost of one table family plus one enumeration.
# CEP:EVIDENCE: the distribution_shift rows of this gate's report.
# CEP:SECURITY: deterministic generation only.
def rows_distribution_shift():
    return family_metric_rows(
        K_SHIFT_ROW_PREFIX, K_TABLE_FAMILY_SKEWED, K_SHIFT_TOLERANCE
    ) + rows_shift_predictive_nll()


# CEP:ID: CS-250
# CEP:WHAT: The predictive NLL agreement row: one skewed star instance with all leaves observed, the conditional p(hub | leaves) computed on both sides, and the absolute difference of the negative log-likelihood of a declared observed hub value.
# CEP:WHY: design.md section 44 lists NLL as the prediction-dimension metric; the row verifies the PRN conditional and the independent reference produce the same predictive probability row (the difference, not the value, is the metric, so the row gates agreement rather than calibration).
# CEP:STATUS: complete
# CEP:FAILURE: an NLL difference above the declared tolerance fails the row (an inf difference from a zero predicted probability is the loudest form of the failure).
# CEP:ASSUMES: positive evidence mass on the skewed fixture (entries are floored at the skew floor).
# CEP:COST: one conditional enumeration on each side.
# CEP:EVIDENCE: this gate's shift_predictive_nll row (measured difference 2.4e-7).
# CEP:SECURITY: deterministic generation only.
def rows_shift_predictive_nll():
    domains, factors = build_family_instance(
        K_STAR_FAMILY, K_NLL_SEED, K_TABLE_FAMILY_SKEWED
    )
    reference_row, mass = reference_conditional_table(domains, factors, K_NLL_EVIDENCE)
    prn_row = query_conditional(build_model(domains, factors), K_NLL_EVIDENCE)
    outcomes = jnp.asarray([K_NLL_OBSERVED_OUTCOME])
    nll_prn = float(negative_log_likelihood(prn_row[jnp.newaxis, :], outcomes))
    nll_reference = float(
        negative_log_likelihood(jnp.asarray(reference_row)[jnp.newaxis, :], outcomes)
    )
    metric = abs(nll_prn - nll_reference)
    detail = (
        f"nll_prn={nll_prn:.6g} nll_ref={nll_reference:.6g} observed hub value "
        f"{K_NLL_OBSERVED_OUTCOME} under evidence {K_NLL_EVIDENCE} "
        f"with evidence mass {mass:.3e}"
    )
    row = outcome(
        "shift_predictive_nll",
        metric,
        K_NLL_TOLERANCE,
        detail,
    )
    return [row]


# CEP:WHAT: The misspecification fixture: a three-variable chain whose BC factor is deliberately replaced by a wrong (still valid) table.
# CEP:WHY: The row must measure PRN computing the marginals of the MISSPECIFIED model exactly against a reference enumerating the SAME wrong model; the explicit replacement step (the correct table is loaded first, then overwritten by the declared wrong one) makes the deliberate misspecification auditable in code rather than implicit.
# CEP:STATUS: complete
# CEP:FAILURE: none; the fixture is deterministic and structurally valid (the wrong table keeps the correct shape and positive entries).
# CEP:ASSUMES: the declared fixture constants.
# CEP:COST: constant-time fixture construction.
# CEP:EVIDENCE: this gate's misspecification rows and tests/test_generalization_suite.py.
# CEP:SECURITY: no untrusted input.
def misspecified_network():
    factors = [
        ([K_LATENT_VARIABLE], K_MISSPEC_PRIOR_A),
        ([K_LATENT_VARIABLE, K_EVIDENCE_VARIABLE_B], K_MISSPEC_PAIR_AB),
        ([K_EVIDENCE_VARIABLE_B, K_EVIDENCE_VARIABLE_C], K_MISSPEC_PAIR_BC_CORRECT),
    ]
    factors[K_MISSPEC_FACTOR_INDEX] = ([K_EVIDENCE_VARIABLE_B, K_EVIDENCE_VARIABLE_C], K_MISSPEC_PAIR_BC_WRONG)
    return list(K_MISSPEC_DOMAINS), factors


# CEP:ID: CS-251
# CEP:WHAT: The misspecification rows: PRN marginals of the deliberately misspecified chain against the independent reference enumerating the SAME wrong model, reported as worst marginal error and worst TV.
# CEP:WHY: design.md section 45 misspecified factors: the measured property is AGREEMENT, not correctness (PRN must not silently repair the wrong table); a disagreement means either a kernel defect or an undocumented repair, both failures.
# CEP:STATUS: complete
# CEP:FAILURE: an error or TV above the declared tolerance fails the row (the detail states the model is deliberately misspecified so a reviewer never reads the numbers as correctness claims).
# CEP:ASSUMES: the misspecification fixture.
# CEP:COST: one enumeration on each side.
# CEP:EVIDENCE: this gate's misspecified_marginal_error and misspecified_total_variation rows.
# CEP:SECURITY: no untrusted input.
def rows_misspecification():
    domains, factors = misspecified_network()
    reference = reference_marginal_rows(domains, factors)
    prn = prn_marginal_rows(domains, factors)
    worst_error = worst_marginal_error(reference, prn)
    worst_tv = worst_tv_over_rows(reference, prn)
    detail = (
        "model deliberately misspecified: the BC factor table is replaced by a wrong "
        "(still valid) table; agreement between PRN and the independent reference on "
        "the SAME misspecified model is the measured property (a silent repair or a "
        "kernel disagreement would fail this row)"
    )
    rows = [
        outcome(
            "misspecified_marginal_error",
            worst_error,
            K_MISSPEC_TOLERANCE,
            detail,
        ),
        outcome(
            "misspecified_total_variation",
            worst_tv,
            K_MISSPEC_TOLERANCE,
            detail,
        ),
    ]
    return rows


# CEP:ID: CS-252
# CEP:WHAT: The incomplete-evidence rows: a star instance with a declared partial evidence subset (leaves 1 and 4 observed), PRN query_conditional over the free variables against the independent reference conditioning, reported as the maximum entrywise error and TV over the flattened conditional table.
# CEP:WHY: design.md section 45 incomplete evidence: only some variables are observed, so the query is the conditional over the remaining variables; the two sides must agree entrywise on the whole table (the free-variable axes are in ascending variable order on both sides).
# CEP:STATUS: complete
# CEP:FAILURE: an error or TV above the declared tolerance fails the row; zero evidence mass is impossible on the uniform-family fixture (entries floored above zero).
# CEP:ASSUMES: strictly positive evidence mass (the uniform-family entry floor).
# CEP:COST: one conditional enumeration on each side.
# CEP:EVIDENCE: this gate's incomplete_evidence_conditional_error and incomplete_evidence_conditional_tv rows.
# CEP:SECURITY: no untrusted input.
def rows_incomplete_evidence():
    domains, factors = build_family_instance(
        K_STAR_FAMILY, K_INCOMPLETE_EVIDENCE_SEED, K_TABLE_FAMILY_UNIFORM
    )
    reference_table, mass = reference_conditional_table(
        domains, factors, K_INCOMPLETE_EVIDENCE
    )
    prn_table = query_conditional(
        build_model(domains, factors), K_INCOMPLETE_EVIDENCE
    )
    flat_error = float(jnp.max(jnp.abs(jnp.asarray(reference_table) - prn_table)))
    flat_tv = float(
        total_variation(jnp.asarray(reference_table).ravel(), prn_table.ravel())
    )
    detail = (
        f"declared evidence {K_INCOMPLETE_EVIDENCE} with mass {mass:.6g}; "
        "conditional compared entrywise over the free variables"
    )
    rows = [
        outcome(
            "incomplete_evidence_conditional_error",
            flat_error,
            K_CONDITIONAL_TOLERANCE,
            detail,
        ),
        outcome(
            "incomplete_evidence_conditional_tv",
            flat_tv,
            K_CONDITIONAL_TOLERANCE,
            detail,
        ),
    ]
    return rows


# CEP:WHAT: The impossible-evidence fixture: a three-variable chain whose AB pair table carries an exact zero entry at (A=1, B=0).
# CEP:WHY: The impossible-evidence row needs evidence with provably zero joint mass; the declared zero table entry makes the zero provable by inspection (every joint with A=1 and B=0 multiplies the exact zero).
# CEP:STATUS: complete
# CEP:FAILURE: none; the fixture is deterministic.
# CEP:ASSUMES: the declared fixture constants.
# CEP:COST: constant-time fixture construction.
# CEP:EVIDENCE: this gate's impossible_evidence_zero_mass row and tests/test_generalization_suite.py.
# CEP:SECURITY: no untrusted input.
def impossible_evidence_network():
    factors = [
        ([K_LATENT_VARIABLE], K_IMPOSSIBLE_PRIOR_A),
        ([K_LATENT_VARIABLE, K_EVIDENCE_VARIABLE_B], K_IMPOSSIBLE_PAIR_AB),
        ([K_EVIDENCE_VARIABLE_B, K_EVIDENCE_VARIABLE_C], K_IMPOSSIBLE_PAIR_BC),
    ]
    return list(K_IMPOSSIBLE_DOMAINS), factors


# CEP:WHAT: The one-hot evidence clamp factors of an evidence dict: one unary factor per observed variable with mass 1 at the observed value and 0 elsewhere.
# CEP:WHY: Multiplying the clamps into the model makes the partition function equal the evidence mass, so query_partition on the clamped graph is the PRN-side zero-mass detector without ever normalizing (the declared failure of the impossible-evidence row is a silent NaN from conditioning, which this path avoids).
# CEP:STATUS: complete
# CEP:FAILURE: none; the factors are structurally valid unary tables.
# CEP:ASSUMES: evidence keys and values are in range.
# CEP:COST: linear in the evidence size.
# CEP:EVIDENCE: this gate's impossible_evidence_zero_mass row.
# CEP:SECURITY: no untrusted input.
def evidence_indicator_factors(domains, evidence):
    indicators = []
    for variable, value in sorted(evidence.items()):
        table = np.zeros(int(domains[int(variable)]), dtype=np.float64)
        table[int(value)] = 1.0
        indicators.append(([int(variable)], table))
    return indicators


# CEP:ID: CS-253
# CEP:WHAT: The impossible-evidence boolean row: evidence hitting the exact zero entry of the AB factor must be detected as zero mass by BOTH sides (the reference conditional mass and the PRN clamped-graph partition function).
# CEP:WHY: design.md section 45 incomplete evidence covers the zero-mass precondition: the declared failure of the row is a silent NaN instead of a detected zero, so the row is boolean (metric 0 passes when both sides report the zero).
# CEP:STATUS: complete
# CEP:FAILURE: metric 1 (failure) when either side reports non-zero mass; a NaN partition or mass compares false against the exact-zero threshold and fails the row loudly.
# CEP:ASSUMES: the impossible-evidence fixture with its exact zero entry.
# CEP:COST: one reference enumeration plus one clamped-graph partition.
# CEP:EVIDENCE: this gate's impossible_evidence_zero_mass row and tests/test_generalization_suite.py.
# CEP:SECURITY: no untrusted input.
def rows_impossible_evidence():
    domains, factors = impossible_evidence_network()
    _, reference_mass = reference_conditional_table(
        domains, factors, K_IMPOSSIBLE_EVIDENCE
    )
    clamped = build_model(
        domains,
        factors + evidence_indicator_factors(domains, K_IMPOSSIBLE_EVIDENCE),
    )
    partition = float(query_partition(clamped))
    detected = (
        reference_mass <= K_EXACT_ZERO_MASS and partition <= K_EXACT_ZERO_MASS
    )
    detail = (
        f"reference mass {reference_mass:.6g}; PRN clamped partition "
        f"{partition:.6g}; both sides must report the detected zero joint "
        "mass (a silent NaN instead of a detected zero fails this row)"
    )
    row = outcome(
        "impossible_evidence_zero_mass",
        K_BOOLEAN_PASS if detected else K_BOOLEAN_FAIL,
        K_BOOLEAN_TOLERANCE,
        detail,
    )
    return [row]


# CEP:WHAT: The shared lru-cached amortized training run: one run_amortized_training call under the module's declared PRNG key.
# CEP:WHY: The in-distribution and shifted rows both consume the identical trained recognition network; caching keeps the gate at one training cost exactly as tests/test_amortized.py caches its shared run.
# CEP:STATUS: complete
# CEP:FAILURE: propagates training failures (there is no fallback path).
# CEP:ASSUMES: jax.random.PRNGKey(K_AMORTIZED_SEED) is the canonical key of the amortized module.
# CEP:COST: one amortized training run (the module's fixed step budget), cached per process.
# CEP:EVIDENCE: the amortized rows of this gate's report.
# CEP:SECURITY: randomness only through the explicit key.
@functools.lru_cache(maxsize=K_CACHE_SIZE)
def trained_recognition_run():
    key = jax.random.PRNGKey(K_AMORTIZED_SEED)
    return run_amortized_training(key)


# CEP:ID: CS-254
# CEP:WHAT: Builds the parameter-shifted teacher chain: the fixed design.md section 16 topology (A prior, AB pair, BC pair) with every CPT entry replaced by a skewed constant near 0/1, through the validation airlock.
# CEP:WHY: design.md section 45 distribution shift applied to the amortized operator: same topology, different parameters; building it through build_model keeps the exact-teacher path identical to the unshifted module's (the only change is the declared CPT constants).
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError if the shifted graph fails the validation airlock (it cannot: the declared CPTs are valid).
# CEP:ASSUMES: the declared shifted CPT constants and the chain topology of the amortized module.
# CEP:COST: constant-time construction.
# CEP:EVIDENCE: this gate's amortized_shifted_posterior_kl row.
# CEP:SECURITY: no untrusted input.
def build_shifted_teacher_chain():
    prior_a = np.asarray(
        [1 - K_SHIFT_P_A_ONE, K_SHIFT_P_A_ONE], dtype=np.float32
    )
    cpt_b = np.asarray(
        [
            [1 - K_SHIFT_P_B_ONE_GIVEN_A_ZERO, K_SHIFT_P_B_ONE_GIVEN_A_ZERO],
            [1 - K_SHIFT_P_B_ONE_GIVEN_A_ONE, K_SHIFT_P_B_ONE_GIVEN_A_ONE],
        ],
        dtype=np.float32,
    )
    cpt_c = np.asarray(
        [
            [1 - K_SHIFT_P_C_ONE_GIVEN_B_ZERO, K_SHIFT_P_C_ONE_GIVEN_B_ZERO],
            [1 - K_SHIFT_P_C_ONE_GIVEN_B_ONE, K_SHIFT_P_C_ONE_GIVEN_B_ONE],
        ],
        dtype=np.float32,
    )
    factors = [
        ([K_LATENT_VARIABLE], prior_a),
        ([K_LATENT_VARIABLE, K_EVIDENCE_VARIABLE_B], cpt_b),
        ([K_EVIDENCE_VARIABLE_B, K_EVIDENCE_VARIABLE_C], cpt_c),
    ]
    return build_model([K_BINARY_DOMAIN] * K_CHAIN_LENGTH, factors)


# CEP:WHAT: The plain-NumPy KL divergence of two probability rows: sum p log(p/q) with no prn_core involvement.
# CEP:WHY: The shifted amortized row measures KL(amortized || shifted exact posterior) on the independent side (design.md section 46.2: the measurement itself must not reuse the system's own kernels); both rows are strictly positive so the plain formula is exact.
# CEP:STATUS: complete
# CEP:FAILURE: a zero reference entry under positive row mass yields inf (reported, the collapse signal the row guards against).
# CEP:ASSUMES: strictly positive normalized rows.
# CEP:COST: linear in the row length.
# CEP:EVIDENCE: this gate's amortized_shifted_posterior_kl row.
# CEP:SECURITY: no untrusted input.
def plain_kl(row, reference_row):
    return float(np.sum(row * (np.log(row) - np.log(reference_row))))


# CEP:ID: CS-255
# CEP:WHAT: The in-distribution amortized row: the held-out worst KL(amortized || exact) that the amortized module's published run already computes, gated at the same bound its tests assert.
# CEP:WHY: design.md section 45 generalization needs the unshifted baseline recorded next to the shifted row so the degradation is quantified against the published in-distribution number, not against an unwitnessed claim; the tolerance is tests/test_amortized.py's declared bound (measured worst 0.0069).
# CEP:STATUS: complete
# CEP:FAILURE: a held-out KL above the bound fails the row (the same failure the module's own test would report).
# CEP:ASSUMES: the amortized module's fixed teacher chain and splits, driven exactly as its tests drive it.
# CEP:COST: cached; one training run shared by both amortized rows.
# CEP:EVIDENCE: this gate's amortized_indistribution_heldout_kl row (measured 0.0069).
# CEP:SECURITY: randomness only through the explicit key.
def rows_amortized_in_distribution():
    run = trained_recognition_run()
    metric = float(run.heldout_worst_kl)
    detail = (
        "held-out worst KL(amortized || exact) of the fixed design.md section 16 "
        "chain recognition network; the tolerance is the bound tests/"
        "test_amortized.py asserts (measured worst 0.0069 on the held-out "
        "complete-evidence split)"
    )
    row = outcome(
        "amortized_indistribution_heldout_kl",
        metric,
        K_AMORTIZED_HELDOUT_TOLERANCE,
        detail,
    )
    return [row]


# CEP:ID: CS-260
# CEP:WHAT: The independent plain-NumPy enumeration of the shifted teacher chain's root posterior given one held-out evidence configuration: all 8 (A, B, C) assignments weighted by the shifted CPT products, pinned at the observed (B, C) values, renormalized over A.
# CEP:WHY: design.md section 46.2 requires the ground truth of every row to come from a reference that never calls prn_core; the shifted amortized row's exact teacher comes from the exact core (declared in its CEP:ASSUMES), so this enumeration is the independent cross-check that certifies those targets before the KL row reads them.
# CEP:STATUS: complete
# CEP:FAILURE: zero evidence mass would renormalize zeros; the shifted constants are strictly positive so the case is excluded by construction.
# CEP:ASSUMES: the shifted CPT constants of this module and one held-out (B, C) configuration.
# CEP:COST: eight weighted assignments.
# CEP:EVIDENCE: the amortized_shifted_teacher_independence row of this gate.
# CEP:SECURITY: no untrusted input; pure NumPy.
def reference_shifted_root_posterior(config):
    prior_a = np.asarray(
        [1 - K_SHIFT_P_A_ONE, K_SHIFT_P_A_ONE], dtype=np.float64
    )
    cpt_b = np.asarray(
        [
            [1 - K_SHIFT_P_B_ONE_GIVEN_A_ZERO, K_SHIFT_P_B_ONE_GIVEN_A_ZERO],
            [1 - K_SHIFT_P_B_ONE_GIVEN_A_ONE, K_SHIFT_P_B_ONE_GIVEN_A_ONE],
        ],
        dtype=np.float64,
    )
    cpt_c = np.asarray(
        [
            [1 - K_SHIFT_P_C_ONE_GIVEN_B_ZERO, K_SHIFT_P_C_ONE_GIVEN_B_ZERO],
            [1 - K_SHIFT_P_C_ONE_GIVEN_B_ONE, K_SHIFT_P_C_ONE_GIVEN_B_ONE],
        ],
        dtype=np.float64,
    )
    masses = np.zeros([K_BINARY_DOMAIN], dtype=np.float64)
    for a_value in range(K_BINARY_DOMAIN):
        for b_value in range(K_BINARY_DOMAIN):
            for c_value in range(K_BINARY_DOMAIN):
                if (b_value, c_value) != tuple(config):
                    continue
                weight = (
                    prior_a[a_value]
                    * cpt_b[a_value, b_value]
                    * cpt_c[b_value, c_value]
                )
                masses[a_value] += weight
    return masses / masses.sum()


# CEP:ID: CS-256
# CEP:WHAT: The shifted amortized row: the trained recognition network fed the SAME held-out evidence encodings, scored by a plain-NumPy KL against the exact posteriors of the parameter-shifted teacher chain, gated below a measured bound.
# CEP:WHY: design.md section 45 distribution shift for the amortized operator: the network was trained on the fixed section 16 chain only, so the shifted KL quantifies the degradation; the row asserts the network does not collapse (a collapse puts zero mass where the shifted posterior is positive and yields inf), and both KL values are printed so the degradation is read as evidence, never hidden.
# CEP:STATUS: complete
# CEP:FAILURE: a shifted KL above the measured bound fails the row; an inf KL (absolute-continuity violation from a collapsed row) fails it maximally.
# CEP:ASSUMES: the shifted teacher targets come from the exact core on the shifted chain (the PRN side); the amortized posteriors come from the trained network on the unchanged encodings; the independent KL is plain NumPy.
# CEP:COST: cached training plus two exact conditional enumerations and two network evaluations.
# CEP:EVIDENCE: this gate's amortized_shifted_posterior_kl row (measured worst 0.7784 against the bound 1.5).
# CEP:SECURITY: no untrusted input.
def rows_amortized_shifted():
    run = trained_recognition_run()
    shifted_graph = build_shifted_teacher_chain()
    worst_kl = 0.0
    for config in K_HELDOUT_CONFIGS:
        evidence = evidence_from_config(config)
        exact_row = np.asarray(
            exact_root_posterior(shifted_graph, evidence), dtype=np.float64
        )
        amortized_row = np.asarray(
            amortized_posterior(run.parameters, encode_evidence(config)),
            dtype=np.float64,
        )
        worst_kl = max(worst_kl, plain_kl(amortized_row, exact_row))
    reference_check = 0.0
    for config in K_HELDOUT_CONFIGS:
        evidence = evidence_from_config(config)
        exact_row = np.asarray(
            exact_root_posterior(shifted_graph, evidence), dtype=np.float64
        )
        reference_row = reference_shifted_root_posterior(config)
        reference_check = max(
            reference_check,
            float(np.max(np.abs(exact_row - reference_row))),
        )
    indistribution_kl = float(run.heldout_worst_kl)
    detail = (
        f"in-distribution worst KL {indistribution_kl:.6g}; shifted worst KL "
        f"{worst_kl:.6g} over the held-out evidence encodings against the "
        "skewed teacher chain (finite degradation expected; the network must "
        "not collapse)"
    )
    row = outcome(
        "amortized_shifted_posterior_kl",
        worst_kl,
        K_AMORTIZED_SHIFT_TOLERANCE,
        detail,
    )
    independence_row = outcome(
        "amortized_shifted_teacher_independence",
        reference_check,
        K_SHIFTED_TEACHER_TOLERANCE,
        "exact-core shifted teacher versus the plain-NumPy enumeration of "
        "the same shifted chain over all 8 assignments",
    )
    return [row, independence_row]


# CEP:ID: CS-257
# CEP:WHAT: Runs the full PRN-Generalization gate: every category's rows are printed with their metrics and declared tolerances, the per-category summary counts table follows, and the count of breached rows is returned as the exit verdict.
# CEP:WHY: design.md section 44 (no single combined score; per-problem metrics per category) and the gate contract of the section 45 suite family: the process exits non-zero exactly when a declared tolerance is breached.
# CEP:STATUS: complete
# CEP:FAILURE: returns the number of failed rows; the caller exits non-zero on a positive count.
# CEP:ASSUMES: the prn_core core and the amortized module are present (missing pieces raise from the modules).
# CEP:COST: the sum of the category costs (twelve family instances, four fixed-fixture enumerations, one cached training run).
# CEP:EVIDENCE: the gate run of this file recorded in the task report.
# CEP:SECURITY: no untrusted input; deterministic.
def run_generalization_suite():
    failed_rows = 0
    summaries = []
    print("[PRN-Generalization]")
    categories = (
        ("unseen_topology", rows_unseen_topology()),
        ("distribution_shift", rows_distribution_shift()),
        ("misspecification", rows_misspecification()),
        (
            "incomplete_evidence",
            rows_incomplete_evidence() + rows_impossible_evidence(),
        ),
        (
            "amortized_degradation",
            rows_amortized_in_distribution() + rows_amortized_shifted(),
        ),
    )
    for name, rows in categories:
        print(f"[{name}]")
        for row in rows:
            marker = "PASS" if row.passed else "FAIL"
            print(
                f"  {row.problem}: metric={row.metric:.6g} "
                f"tolerance={row.tolerance:.6g} {marker}"
            )
            print(f"    {row.detail}")
        summaries.append((name, rows))
        failed_rows += len([row for row in rows if not row.passed])
    print("[PRN-Generalization summary]")
    for name, rows in summaries:
        print_summary(name, rows)
    return failed_rows


# CEP:WHAT: Prints the per-category summary counts table line for one category's rows.
# CEP:WHY: design.md section 44 requires the summary to stay per-category (no collapsed score), so the table aggregates only counts, never metrics.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: rows carry their pass flag.
# CEP:COST: constant.
# CEP:EVIDENCE: this suite's printed report.
# CEP:SECURITY: no untrusted input.
def print_summary(name, rows):
    passed_count = len([row for row in rows if row.passed])
    failed_count = len(rows) - passed_count
    print(
        f"  {name}: problems={len(rows)} passed={passed_count} "
        f"failed={failed_count}"
    )


if __name__ == "__main__":
    exit_code = run_generalization_suite()
    if exit_code > 0:
        print(f"GENERALIZATION GATE FAILED: {exit_code} breached rows")
        sys.exit(1)
    print("generalization gate passed: all declared tolerances held")
