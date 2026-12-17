# CEP:FILE: si_agent/candidates/correction_reuse_candidate.py
# CEP:WHAT: The candidate artifact of the third goal-directed PRN-SI improvement cycle (si-cycle-003, campaign PRN-SI-GOAL-002): the preserved baseline snapshot of run_correction_loop of prn_core/diagnostics/correction.py (the per-candidate full Gibbs re-enumeration: graph_cell_probabilities per corrected graph re-derives the assignment enumeration and re-gathers every factor's values for every candidate evaluation), the candidate implementation (the cached enumeration and cached per-factor value columns computed once, with each candidate's corrected cell probabilities reconstructed by exactly one fresh gather of the changed or appended factor plus the left-associative multiply chain over the cached columns — bitwise identical to the baseline chain by the appended-factor and replaced-factor weight identities the Lean prodWeightAppend and prodReplaceAt theorems of formal/PrnCore/Diagnostics/CorrectionReuse.lean state over the rationals), the differential battery (deterministic exact-rational small graphs covering both candidate kinds, the no-unary replacement path, detected and undetected loops, and the two detection-threshold extremes, plus seeded moderate graphs, comparing the complete CorrectionReport of the baseline and the candidate for exact equality), the deterministic timing comparison of the two implementations, and the idempotent anchored promotion mechanics to the authoritative diagnostics module.
# CEP:WHY: design.md sections 79.5 and 84.8 require the third goal-directed cycle to run under the declared campaign goal PRN-SI-GOAL-002 (maximum speed and thinking accuracy) with an agent-identified limitation: run_correction_loop re-derives the Gibbs cell probabilities by full joint enumeration for every candidate evaluation, so a candidate that changes one factor still pays the whole enumeration (the recorded structural evidence is the battery's baseline enumeration count against the candidate's single cached enumeration plus one gather per candidate); the reuse is exact, not approximate: the corrected factor list of an added_factor candidate is the base list with the factor appended and the corrected chain is the cached base product times the appended column (the Lean prodWeightAppend identity), and the corrected list of an alternative_distribution candidate is the base list with the unary factor replaced in place and the chain over the cached columns with one swapped column reproduces the same multiplication order (the Lean prodReplaceAt identity), so the recorded thinking-accuracy evidence is the exact zero report difference of the differential battery; this module holds the candidate, the evidence generators, and the promotion mechanics so the reuse runner only orchestrates.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: the differential battery counts any report field inequality into its report_mismatches counter (zero required for the candidate to survive) and records the maximum absolute difference of the reports' float fields as the thinking-accuracy measurement (the declared bound of the cycle is exact zero); timing_comparison returns medians over the declared repetitions and asserts nothing itself; apply_promotion raises ValueError when any anchored old text is absent or not unique, so a drifted module fails loudly instead of being silently mispatched, and returns without writing when the promotion is already applied; already_applied detects the promoted gather helper together with the exp05 gate marker so promotion is idempotent.
# CEP:ASSUMES: the authoritative module prn_core/diagnostics/correction.py carries the pre-cycle run_correction_loop block with the exact text this module anchors on and the unchanged helper functions it imports (make_graph, enumerate_assignments, graph_cell_probabilities, pair_match_probability, dependency_p_value, log_predictive_score, apply_candidate, candidate_variables, CandidateEvaluation, CorrectionReport, K_NO_RECOMMENDATION, K_KIND_ADDED_FACTOR, K_KIND_ALTERNATIVE_DISTRIBUTION), which stay byte-identical through this cycle's promotion; the baseline snapshot below is the verbatim pre-cycle semantics; the battery's declared domain carries strictly positive potential tables and modest count totals, so every partition is strictly positive and no cell or report field is non-finite.
# CEP:COST: the exhaustive battery is constant (twenty-one exact-rational small cases over the seven declared shapes); the moderate battery is the declared case count times one baseline and one candidate loop; timing is the declared repetitions per declared graph shape.
# CEP:EVIDENCE: the reuse runner of the third cycle runs the battery and records its counts; the exp05 gate (experiments/exp05_self_improvement_reuse.py) is the CI consumer of the cycle.
# CEP:SECURITY: no untrusted input; the promotion writes only the repository's own module through exact anchors.

"""The correction-reuse candidate of the third, goal-directed self-improvement cycle."""

import math
import time
from fractions import Fraction
from itertools import combinations
from itertools import product

import jax.numpy as jnp
import numpy as np

from prn_core.diagnostics.correction import CandidateCorrection
from prn_core.diagnostics.correction import CandidateEvaluation
from prn_core.diagnostics.correction import CorrectionReport
from prn_core.diagnostics.correction import K_KIND_ADDED_FACTOR
from prn_core.diagnostics.correction import K_KIND_ALTERNATIVE_DISTRIBUTION
from prn_core.diagnostics.correction import K_NO_RECOMMENDATION
from prn_core.diagnostics.correction import apply_candidate
from prn_core.diagnostics.correction import candidate_variables
from prn_core.diagnostics.correction import dependency_p_value
from prn_core.diagnostics.correction import graph_cell_probabilities
from prn_core.diagnostics.correction import log_predictive_score
from prn_core.diagnostics.correction import pair_match_probability
from prn_core.graph.graph import make_graph
from prn_core.inference.exact import enumerate_assignments

# The exhaustive battery's exact-rational denominator of every table entry:
# eighths, representable exactly in float32.
K_EXHAUSTIVE_DENOMINATOR: int = 8

# The exhaustive battery's positive eighths numerators: strictly positive, so
# every table entry is positive and every partition is strictly positive.
K_EXHAUSTIVE_NUMERATORS: tuple = (1, 2, 3, 4, 5, 6, 7)

# The exhaustive battery's graph shapes as domain tuples: the two-variable
# binary graph, the two-variable mixed graph (no equal-domain pair, so the
# loop never detects), the three-variable binary chain, the mixed
# three-variable graph (one equal-domain pair), the mixed four-variable graph
# (two equal-domain pairs), the three-variable no-unary graph, and the
# two-variable no-unary graph.
K_EXHAUSTIVE_DOMAINS: tuple = ((2, 2), (2, 3), (2, 2, 2), (3, 2, 3), (2, 3, 2, 3), (2, 2, 2), (2, 2))

# The exhaustive battery's case indices per shape: three cycling cases sweep
# every table entry of every shape through the positive eighths numerators.
K_EXHAUSTIVE_CASES_PER_SHAPE: int = 3

# The exhaustive battery's detection thresholds: the forcing threshold that
# flags the concentrated counts' discrepancy, the zero threshold that never
# flags anything, and the beyond-one threshold that flags every pair.
K_EXHAUSTIVE_THRESHOLDS: tuple = (0.25, 0.0, 1.5)

# The count total of the concentrated and timing cases: the binomial tail's
# count total, modest so the exact binomial coefficients stay small (the
# spread cases' totals are their own sums, declared by their builders).
K_COUNT_TOTAL: int = 12

# The moderate battery's graph shapes as (domains, candidate count) pairs.
K_MODERATE_SHAPES: tuple = (((2, 3, 2, 3), 8), ((2, 3, 2, 3, 2), 8), ((2, 3, 2), 8))

# The moderate battery's detection threshold.
K_MODERATE_THRESHOLD: float = 0.25

# The moderate battery's case indices per shape.
K_MODERATE_CASES_PER_SHAPE: int = 2

# The battery's positive potential bounds of the seeded tables.
K_SEEDED_UNIF_LO: float = 0.15
K_SEEDED_UNIF_HI: float = 0.95

# The seed of the battery's seeded cases (the moderate graphs' tables and
# counts and the candidates' payloads).
K_RANDOM_SEED: int = 20261221

# The seed of the timing graphs (independent of the battery seed so battery
# cases and timing cases never alias).
K_TIMING_SEED: int = 20261222

# The timing comparison's grid (graph shape as domain tuple, candidate count)
# and repetitions, warm-up calls, and the milliseconds-per-second scale of the
# reported medians; the primary row is the largest graph (the mixed
# four-variable graph with every unary and every pairwise factor, ten
# factors, and thirty-two candidates), the regime where the re-enumeration
# the baseline pays per candidate is the largest share of the loop.
K_TIMING_SIZES: tuple = (((2, 3, 2), 16), ((2, 3, 2), 48), ((2, 3, 2, 3), 32))
K_TIMING_REPETITIONS: int = 9
K_TIMING_WARMUP_CALLS: int = 1
K_MS_PER_SECOND: float = 1000.0

# The median index divisor of the timing medians (the middle repetition).
K_MEDIAN_INDEX_DIVISOR: int = 2

# The pair size of the variable-pair enumerations (combinations of two
# variables).
K_PAIR_SIZE: int = 2

# The parity divisor of the alternating case and candidate kinds.
K_PARITY_DIVISOR: int = 2

# The spread count modulus of the exhaustive spread cases.
K_SPREAD_MODULUS: int = 3

# The spread upper bound of the seeded spread counts (zero-or-one draws).
K_SPREAD_UPPER: int = 2

# The first no-unary exhaustive shape index (the three-variable no-unary
# graph, the sixth declared shape).
K_NO_UNARY_SHAPE_INDEX: int = 5

# The unused variable marker of an added_factor candidate (the kind carries
# no replaced variable).
K_NO_VARIABLE: int = -1

# The no-change marker of an unknown candidate kind (no position is changed).
K_NO_CHANGED_POSITION: int = -1

# The flatten-all remainder of the table reshape in the factor value column
# gather (the exact.py K_SINGLETON precedent).
K_FLATTEN: int = 1

# The promoted module header's new WHAT line: mentions the incremental cell
# reuse the promotion writes.
K_PROMOTED_HEADER_WHAT = """# CEP:WHAT: The closed-loop model correction of design.md section 65.4 on finite discrete factor graphs: the Gibbs cell probabilities of a graph (its prior predictive over joint assignments), the exact match-probability dependency statistic of an observed count vector, the exact two-sided binomial tail p-value of that statistic, the closed correction loop (detect the dependency discrepancy, identify the affected variables, propose the declared candidates that touch them, evaluate every candidate by its worst-case corrected p-value over every affected pair and log predictive score, compare, and report whether each helped) with the incremental cell reuse of the third PRN-SI goal-directed cycle (the assignment enumeration and the per-factor value columns are derived once and each candidate's corrected cells are reconstructed from one fresh gather of the changed or appended factor), and the structured report records the loop returns."""

# The pre-cycle module header's WHAT line: the anchored old text.
K_PRECYCLE_HEADER_WHAT = """# CEP:WHAT: The closed-loop model correction of design.md section 65.4 on finite discrete factor graphs: the Gibbs cell probabilities of a graph (its prior predictive over joint assignments), the exact match-probability dependency statistic of an observed count vector, the exact two-sided binomial tail p-value of that statistic, the closed correction loop (detect the dependency discrepancy, identify the affected variables, propose the declared candidates that touch them, evaluate every candidate by its worst-case corrected p-value over every affected pair and log predictive score, compare, and report whether each helped), and the structured report records the loop returns."""

# The promoted module header's new COST and EVIDENCE lines (the two-line
# anchored block the promotion replaces, the cost statement of the reused
# loop and the exp05 gate reference).
K_PROMOTED_HEADER_COST_EVIDENCE = """# CEP:COST: one cached enumeration and one cached value column per factor for the base graph; each candidate evaluation is one fresh gather of the changed or appended factor plus the multiply chain over the cached columns and one binomial tail per affected pair over the count total; linear in candidates.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped; the exp05 goal-directed self-improvement gate (experiments/exp05_self_improvement_reuse.py) whose accepted candidate promoted the incremental cell reuse."""

# The pre-cycle module header's adjacent COST and EVIDENCE lines: the anchored
# old two-line block (the single evidence line is shared by ten functions of
# the module, so the two-line block is the unique anchor).
K_PRECYCLE_HEADER_COST_EVIDENCE = """# CEP:COST: each candidate evaluation is one full Gibbs enumeration of the corrected graph plus one binomial tail per affected pair over the count total; linear in candidates.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped."""

# The pre-cycle run_correction_loop block (CEP comment and function): the
# anchored old text the promotion replaces.
K_PRECYCLE_LOOP_BLOCK = """# CEP:ID: CS-298
# CEP:WHAT: THE closed correction loop of design.md section 65.4: detects the dependency discrepancy of the observed counts against the base model (the exact two-sided binomial p-value of each equal-domain pair's match statistic), identifies the affected variables from the flagged pairs, proposes the declared candidates that touch the affected variables, evaluates every proposed candidate's corrected model by its worst-case dependency p-value over every affected pair (the minimum across pairs) and log predictive score, compares the results, and returns the structured report; the base dependency p-value is the minimum over every evaluated equal-domain pair (the actual worst pair p-value, one only when no pair exists to evaluate); a candidate helped exactly when its corrected model resolves every flagged pair's dependency discrepancy (the worst-case p-value at or above the detection threshold) and its predictive score beats the base score, and the recommendation is the helped candidate with the highest score.
# CEP:WHY: design.md section 65.4 requires the six-step loop with failures reported with the same prominence as successes and adoption never happening silently; every intermediate number lands in the returned CorrectionReport (pure data, no mutation of the declared inputs), so the caller can audit detection, identification, each candidate's evidence, and the verdict before deciding anything; aggregating the corrected p-value as the minimum over every affected pair keeps a candidate that resolves one flagged pair but not another from counting as helped, and tracking the base value as the minimum over every evaluated pair keeps the reported worst pair honest even when nothing is flagged.
# CEP:STATUS: complete
# CEP:FAILURE: a candidate whose corrected model gives an observed cell zero mass carries an infinite negative score and cannot help; a candidate that resolves one affected pair but leaves another unresolved carries the unresolved pair's p-value as its reported worst case and cannot help; with no helped candidate the recommendation is the empty string and helped is false; the loop itself raises no error for ill-formed candidates (they surface as evaluations that did not help).
# CEP:ASSUMES: a validated base graph with positive partition function; counts aligned with the assignment enumeration; equal-domain pairs for the match statistic; declared candidate kinds.
# CEP:COST: one base enumeration and one enumeration plus one binomial tail per affected pair per proposed candidate.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped.
# CEP:SECURITY: no untrusted input.
def run_correction_loop(domains, base_factors, counts, candidates, detection_threshold):
    graph = make_graph(domains, base_factors)
    assignments = enumerate_assignments(graph.domains)
    cell_probabilities = graph_cell_probabilities(graph)
    observed_counts = jnp.asarray(counts, dtype=jnp.float32)
    total_count = int(jnp.sum(observed_counts))
    affected_pairs = []
    affected_variables = []
    base_p_value = 1.0
    variable_count = len(domains)
    for first in range(variable_count):
        for second in range(first + 1, variable_count):
            if int(domains[first]) != int(domains[second]):
                continue
            match_count = 0.0
            for index in range(assignments.shape[0]):
                if assignments[index, first] == assignments[index, second]:
                    match_count += float(observed_counts[index])
            match_probability = pair_match_probability(
                cell_probabilities, assignments, first, second
            )
            p_value = dependency_p_value(match_count, total_count, match_probability)
            base_p_value = min(base_p_value, p_value)
            if p_value < detection_threshold:
                affected_pairs.append((first, second))
                for variable in (first, second):
                    if variable not in affected_variables:
                        affected_variables.append(variable)
    detected = len(affected_pairs) > 0
    base_score = log_predictive_score(observed_counts, cell_probabilities)
    evaluations = []
    for candidate in candidates:
        touched = candidate_variables(candidate)
        touches_affected = any(
            variable in affected_variables for variable in touched
        )
        if not detected or not touches_affected:
            continue
        corrected_factors = apply_candidate(base_factors, candidate)
        corrected_graph = make_graph(domains, corrected_factors)
        corrected_cells = graph_cell_probabilities(corrected_graph)
        pair_p_values = []
        for pair_first, pair_second in affected_pairs:
            corrected_match = pair_match_probability(
                corrected_cells, assignments, pair_first, pair_second
            )
            corrected_match_count = 0.0
            for index in range(assignments.shape[0]):
                if assignments[index, pair_first] == assignments[
                    index, pair_second
                ]:
                    corrected_match_count += float(observed_counts[index])
            pair_p_values.append(
                dependency_p_value(
                    corrected_match_count, total_count, corrected_match
                )
            )
        corrected_p_value = min(pair_p_values)
        corrected_score = log_predictive_score(observed_counts, corrected_cells)
        helped = (
            corrected_p_value >= detection_threshold
            and corrected_score > base_score
        )
        if helped:
            interpretation = (
                "correction resolves every flagged pair's dependency "
                "discrepancy and improves the predictive score"
            )
        else:
            interpretation = (
                "correction leaves a flagged pair's dependency discrepancy "
                "unresolved or does not improve the predictive score"
            )
        evaluations.append(
            CandidateEvaluation(
                name=candidate.name,
                kind=candidate.kind,
                dependency_p_value=corrected_p_value,
                log_predictive_score=corrected_score,
                helped=helped,
                interpretation=interpretation,
            )
        )
    helped_candidates = [
        evaluation for evaluation in evaluations if evaluation.helped
    ]
    if helped_candidates:
        best = max(helped_candidates, key=lambda one: one.log_predictive_score)
        recommendation = best.name
        helped = True
        interpretation = "correction helped; the recommended candidate resolves the discrepancy"
    else:
        recommendation = K_NO_RECOMMENDATION
        helped = False
        interpretation = "no declared correction helped the detected discrepancy"
    return CorrectionReport(
        detected=detected,
        base_dependency_p_value=base_p_value,
        affected_pairs=affected_pairs,
        affected_variables=affected_variables,
        base_log_predictive_score=base_score,
        candidate_evaluations=evaluations,
        recommendation=recommendation,
        helped=helped,
        interpretation=interpretation,
    )"""

# The promoted loop block: the no-change sentinel constant, the two reuse
# helpers, and the reused-weights implementation of run_correction_loop,
# the exact anchored replacement text of the pre-cycle loop block.
K_PROMOTED_LOOP_BLOCK = """

# CEP:WHAT: The no-change marker of an unknown candidate kind: the corrected factor list equals the base list, so no position is changed.
# CEP:WHY: The reuse needs a marker distinct from every list position, and the negative sentinel is outside the position range by construction.
# CEP:STATUS: complete
# CEP:FAILURE: none; a named sentinel.
# CEP:ASSUMES: list positions are nonnegative.
# CEP:COST: constant.
# CEP:EVIDENCE: the exp05 goal-directed self-improvement gate.
# CEP:SECURITY: no untrusted input.
K_NO_CHANGED_POSITION: int = -1


# CEP:WHAT: The flatten-all remainder of the table reshape in the factor value column gather (the exact.py K_SINGLETON precedent).
# CEP:WHY: The gather reshapes each factor's table into its flat value list, and the reshape length is the named constant rather than a bare literal, exactly as prn_core/inference/exact.py names its own.
# CEP:STATUS: complete
# CEP:FAILURE: none; a named constant.
# CEP:ASSUMES: the reshape flattens the whole table.
# CEP:COST: constant.
# CEP:EVIDENCE: the exp05 goal-directed self-improvement gate.
# CEP:SECURITY: no untrusted input.
K_FLATTEN: int = 1


# CEP:ID: CS-484
# CEP:WHAT: The cached factor value column of one factor over the assignment enumeration: the gathered potential values of the factor's table, one entry per joint assignment in the enumeration's row-major order, exactly the values assignment_weights multiplies into its product chain for that factor.
# CEP:WHY: The incremental cell reuse of the third PRN-SI goal-directed cycle (si-cycle-003) derives the base graph's assignment enumeration and every factor's value column once and reconstructs each candidate's corrected weights from the cached columns, so the column gather is the one per-factor cost the reuse caches; the gather is the identical ravel_multi_index and take pair the enumeration kernel performs, so the cached column holds the exact values the direct enumeration would re-derive for every unchanged factor.
# CEP:STATUS: complete
# CEP:FAILURE: out-of-range scope entries raise IndexError; the validation airlock prevents this.
# CEP:ASSUMES: the graph is validated and the assignments columns align with the variables.
# CEP:COST: one gather per factor, once per loop.
# CEP:EVIDENCE: the exp05 goal-directed self-improvement gate; the exact-equality battery of si_agent/candidates/correction_reuse_candidate.py.
# CEP:SECURITY: no untrusted input.
def _factor_value_column(factor, assignments):
    scope = [int(v) for v in factor.scope]
    gather_columns = assignments[:, scope]
    flat_indices = jnp.ravel_multi_index(
        tuple(gather_columns[:, k] for k in range(len(scope))),
        dims=tuple(int(d) for d in factor.table.shape),
    )
    return jnp.take(factor.table.reshape(-K_FLATTEN), flat_indices)


# CEP:ID: CS-485
# CEP:WHAT: The position of the one factor a candidate changes: the appended position (the base factor count) for an added_factor candidate, the position of the base list's first unary factor on the candidate's variable for an alternative_distribution candidate (the base factor count when the base list carries none, the appended position the replacement constructor then uses), and the no-change marker of an unknown kind (the corrected list equals the base list).
# CEP:WHY: The reuse needs to know exactly which factor column to re-gather for each candidate: the corrected factor list of apply_candidate is the base list with one factor appended or one unary factor replaced in place, so the one changed position is determined by the candidate's kind and variable exactly as apply_candidate's own search determines it, and every other position's cached column is the corrected list's own factor value column.
# CEP:STATUS: complete
# CEP:FAILURE: an unknown candidate kind changes nothing, so the marker is returned and every cached column is reused (the corrected cells equal the base cells, the exact behavior of the baseline's unchanged corrected graph).
# CEP:ASSUMES: the candidate is one of the two declared kinds or an unknown kind; the base factors are the list the loop was called with, position-aligned with the base graph's factors.
# CEP:COST: linear in the base factor count for the unary search.
# CEP:EVIDENCE: the exp05 goal-directed self-improvement gate; the exact-equality battery of si_agent/candidates/correction_reuse_candidate.py.
# CEP:SECURITY: no untrusted input.
def _changed_factor_position(base_factors, candidate):
    if candidate.kind == K_KIND_ADDED_FACTOR:
        return len(base_factors)
    if candidate.kind == K_KIND_ALTERNATIVE_DISTRIBUTION:
        for position, (scope, _) in enumerate(base_factors):
            if list(scope) == [candidate.variable]:
                return position
        return len(base_factors)
    return K_NO_CHANGED_POSITION


# CEP:ID: CS-298
# CEP:WHAT: THE closed correction loop of design.md section 65.4 with the incremental cell reuse of the third PRN-SI goal-directed cycle: derives the base graph's assignment enumeration and every factor's value column once, computes the base cell probabilities as the normalized product chain (bitwise the enumeration kernel's own computation), detects the dependency discrepancy of the observed counts against the base model (the exact two-sided binomial p-value of each equal-domain pair's match statistic), identifies the affected variables from the flagged pairs, proposes the declared candidates that touch the affected variables, evaluates every proposed candidate by reconstructing its corrected cell probabilities from the cached columns with exactly one fresh gather of the changed or appended factor (the appended-factor and replaced-factor weight identities the Lean prodWeightAppend and prodReplaceAt theorems of formal/PrnCore/Diagnostics/CorrectionReuse.lean state: the reconstructed chain is the direct product of the corrected factor list), by its worst-case dependency p-value over every affected pair (the minimum across pairs) and log predictive score, compares the results, and returns the structured report; the base dependency p-value is the minimum over every evaluated equal-domain pair (the actual worst pair p-value, one only when no pair exists to evaluate); a candidate helped exactly when its corrected model resolves every flagged pair's dependency discrepancy (the worst-case p-value at or above the detection threshold) and its predictive score beats the base score, and the recommendation is the helped candidate with the highest score.
# CEP:WHY: design.md section 65.4 requires the six-step loop with failures reported with the same prominence as successes and adoption never happening silently, and the pre-cycle loop re-derived the Gibbs cell probabilities by full joint enumeration for every candidate evaluation (a candidate that changes one factor still paid the whole enumeration), so the promoted loop pays one enumeration and one value column per factor once and one gather per candidate instead; every intermediate number lands in the returned CorrectionReport (pure data, no mutation of the declared inputs), so the caller can audit detection, identification, each candidate's evidence, and the verdict before deciding anything; aggregating the corrected p-value as the minimum over every affected pair keeps a candidate that resolves one flagged pair but not another from counting as helped, and tracking the base value as the minimum over every evaluated pair keeps the reported worst pair honest even when nothing is flagged; the reuse is exact, not approximate: the corrected chain reproduces the direct enumeration's multiplication order factor by factor over identical values, so every reported field of the reused loop is bitwise identical to the pre-cycle loop's (the exact-equality battery of the promoting cycle).
# CEP:STATUS: complete
# CEP:FAILURE: a candidate whose corrected model gives an observed cell zero mass carries an infinite negative score and cannot help; a candidate that resolves one affected pair but leaves another unresolved carries the unresolved pair's p-value as its reported worst case and cannot help; with no helped candidate the recommendation is the empty string and helped is false; the loop itself raises no error for ill-formed candidates (they surface as evaluations that did not help).
# CEP:ASSUMES: a validated base graph with positive partition function; counts aligned with the assignment enumeration; equal-domain pairs for the match statistic; declared candidate kinds.
# CEP:COST: one cached enumeration and one cached value column per factor; each candidate evaluation is one fresh gather of the changed or appended factor plus the multiply chain over the cached columns and one binomial tail per affected pair; linear in candidates.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped; the exp05 goal-directed self-improvement gate (experiments/exp05_self_improvement_reuse.py) whose accepted candidate promoted this reuse.
# CEP:SECURITY: no untrusted input.
def run_correction_loop(domains, base_factors, counts, candidates, detection_threshold):
    graph = make_graph(domains, base_factors)
    assignments = enumerate_assignments(graph.domains)
    columns = [
        _factor_value_column(factor, assignments) for factor in graph.factors
    ]
    weights = jnp.ones(assignments.shape[0], dtype=jnp.float32)
    for column in columns:
        weights = weights * column
    cell_probabilities = weights / jnp.sum(weights)
    observed_counts = jnp.asarray(counts, dtype=jnp.float32)
    total_count = int(jnp.sum(observed_counts))
    affected_pairs = []
    affected_variables = []
    base_p_value = 1.0
    variable_count = len(domains)
    for first in range(variable_count):
        for second in range(first + 1, variable_count):
            if int(domains[first]) != int(domains[second]):
                continue
            match_count = 0.0
            for index in range(assignments.shape[0]):
                if assignments[index, first] == assignments[index, second]:
                    match_count += float(observed_counts[index])
            match_probability = pair_match_probability(
                cell_probabilities, assignments, first, second
            )
            p_value = dependency_p_value(match_count, total_count, match_probability)
            base_p_value = min(base_p_value, p_value)
            if p_value < detection_threshold:
                affected_pairs.append((first, second))
                for variable in (first, second):
                    if variable not in affected_variables:
                        affected_variables.append(variable)
    detected = len(affected_pairs) > 0
    base_score = log_predictive_score(observed_counts, cell_probabilities)
    evaluations = []
    for candidate in candidates:
        touched = candidate_variables(candidate)
        touches_affected = any(
            variable in affected_variables for variable in touched
        )
        if not detected or not touches_affected:
            continue
        corrected_factors = apply_candidate(base_factors, candidate)
        corrected_graph = make_graph(domains, corrected_factors)
        changed_position = _changed_factor_position(base_factors, candidate)
        corrected_columns = []
        for position, factor in enumerate(corrected_graph.factors):
            if position == changed_position:
                corrected_columns.append(
                    _factor_value_column(factor, assignments)
                )
            else:
                corrected_columns.append(columns[position])
        corrected_weights = jnp.ones(assignments.shape[0], dtype=jnp.float32)
        for column in corrected_columns:
            corrected_weights = corrected_weights * column
        corrected_cells = corrected_weights / jnp.sum(corrected_weights)
        pair_p_values = []
        for pair_first, pair_second in affected_pairs:
            corrected_match = pair_match_probability(
                corrected_cells, assignments, pair_first, pair_second
            )
            corrected_match_count = 0.0
            for index in range(assignments.shape[0]):
                if assignments[index, pair_first] == assignments[
                    index, pair_second
                ]:
                    corrected_match_count += float(observed_counts[index])
            pair_p_values.append(
                dependency_p_value(
                    corrected_match_count, total_count, corrected_match
                )
            )
        corrected_p_value = min(pair_p_values)
        corrected_score = log_predictive_score(observed_counts, corrected_cells)
        helped = (
            corrected_p_value >= detection_threshold
            and corrected_score > base_score
        )
        if helped:
            interpretation = (
                "correction resolves every flagged pair's dependency "
                "discrepancy and improves the predictive score"
            )
        else:
            interpretation = (
                "correction leaves a flagged pair's dependency discrepancy "
                "unresolved or does not improve the predictive score"
            )
        evaluations.append(
            CandidateEvaluation(
                name=candidate.name,
                kind=candidate.kind,
                dependency_p_value=corrected_p_value,
                log_predictive_score=corrected_score,
                helped=helped,
                interpretation=interpretation,
            )
        )
    helped_candidates = [
        evaluation for evaluation in evaluations if evaluation.helped
    ]
    if helped_candidates:
        best = max(helped_candidates, key=lambda one: one.log_predictive_score)
        recommendation = best.name
        helped = True
        interpretation = "correction helped; the recommended candidate resolves the discrepancy"
    else:
        recommendation = K_NO_RECOMMENDATION
        helped = False
        interpretation = "no declared correction helped the detected discrepancy"
    return CorrectionReport(
        detected=detected,
        base_dependency_p_value=base_p_value,
        affected_pairs=affected_pairs,
        affected_variables=affected_variables,
        base_log_predictive_score=base_score,
        candidate_evaluations=evaluations,
        recommendation=recommendation,
        helped=helped,
        interpretation=interpretation,
    )"""

# CEP:ID: CS-486
# CEP:WHAT: The pre-cycle authoritative correction loop preserved verbatim under its snapshot name: the full per-candidate re-enumeration semantics of run_correction_loop of prn_core/diagnostics/correction.py at the cycle's start revision — the base enumeration and cell probabilities, the pairwise detection with the exact binomial tails, and the per-candidate corrected-graph Gibbs enumeration through graph_cell_probabilities — recorded as the differential battery's comparison reference.
# CEP:WHY: design.md section 84.1 and the cycle contract require the previous authoritative version to be preserved and the evaluation to be reproducible from the recorded state; the differential battery compares the candidate against this snapshot, and post-promotion runs keep a faithful baseline reference through the unchanged helper functions the snapshot imports.
# CEP:STATUS: complete
# CEP:FAILURE: none; it is the recorded snapshot.
# CEP:ASSUMES: identical semantics to the authoritative run_correction_loop at the cycle's start revision; the helper functions it imports are unchanged by this cycle's promotion.
# CEP:COST: one full enumeration per candidate evaluation (the measured baseline).
# CEP:EVIDENCE: the authoritative module's pre-promotion revision.
# CEP:SECURITY: no untrusted input.
def baseline_run_correction_loop(domains, base_factors, counts, candidates, detection_threshold):
    graph = make_graph(domains, base_factors)
    assignments = enumerate_assignments(graph.domains)
    cell_probabilities = graph_cell_probabilities(graph)
    observed_counts = jnp.asarray(counts, dtype=jnp.float32)
    total_count = int(jnp.sum(observed_counts))
    affected_pairs = []
    affected_variables = []
    base_p_value = 1.0
    variable_count = len(domains)
    for first in range(variable_count):
        for second in range(first + 1, variable_count):
            if int(domains[first]) != int(domains[second]):
                continue
            match_count = 0.0
            for index in range(assignments.shape[0]):
                if assignments[index, first] == assignments[index, second]:
                    match_count += float(observed_counts[index])
            match_probability = pair_match_probability(
                cell_probabilities, assignments, first, second
            )
            p_value = dependency_p_value(match_count, total_count, match_probability)
            base_p_value = min(base_p_value, p_value)
            if p_value < detection_threshold:
                affected_pairs.append((first, second))
                for variable in (first, second):
                    if variable not in affected_variables:
                        affected_variables.append(variable)
    detected = len(affected_pairs) > 0
    base_score = log_predictive_score(observed_counts, cell_probabilities)
    evaluations = []
    for candidate in candidates:
        touched = candidate_variables(candidate)
        touches_affected = any(
            variable in affected_variables for variable in touched
        )
        if not detected or not touches_affected:
            continue
        corrected_factors = apply_candidate(base_factors, candidate)
        corrected_graph = make_graph(domains, corrected_factors)
        corrected_cells = graph_cell_probabilities(corrected_graph)
        pair_p_values = []
        for pair_first, pair_second in affected_pairs:
            corrected_match = pair_match_probability(
                corrected_cells, assignments, pair_first, pair_second
            )
            corrected_match_count = 0.0
            for index in range(assignments.shape[0]):
                if assignments[index, pair_first] == assignments[
                    index, pair_second
                ]:
                    corrected_match_count += float(observed_counts[index])
            pair_p_values.append(
                dependency_p_value(
                    corrected_match_count, total_count, corrected_match
                )
            )
        corrected_p_value = min(pair_p_values)
        corrected_score = log_predictive_score(observed_counts, corrected_cells)
        helped = (
            corrected_p_value >= detection_threshold
            and corrected_score > base_score
        )
        if helped:
            interpretation = (
                "correction resolves every flagged pair's dependency "
                "discrepancy and improves the predictive score"
            )
        else:
            interpretation = (
                "correction leaves a flagged pair's dependency discrepancy "
                "unresolved or does not improve the predictive score"
            )
        evaluations.append(
            CandidateEvaluation(
                name=candidate.name,
                kind=candidate.kind,
                dependency_p_value=corrected_p_value,
                log_predictive_score=corrected_score,
                helped=helped,
                interpretation=interpretation,
            )
        )
    helped_candidates = [
        evaluation for evaluation in evaluations if evaluation.helped
    ]
    if helped_candidates:
        best = max(helped_candidates, key=lambda one: one.log_predictive_score)
        recommendation = best.name
        helped = True
        interpretation = "correction helped; the recommended candidate resolves the discrepancy"
    else:
        recommendation = K_NO_RECOMMENDATION
        helped = False
        interpretation = "no declared correction helped the detected discrepancy"
    return CorrectionReport(
        detected=detected,
        base_dependency_p_value=base_p_value,
        affected_pairs=affected_pairs,
        affected_variables=affected_variables,
        base_log_predictive_score=base_score,
        candidate_evaluations=evaluations,
        recommendation=recommendation,
        helped=helped,
        interpretation=interpretation,
    )


# CEP:WHAT: The candidate's cached factor value column: the gathered potential values of one factor over the assignment enumeration, exactly the gather assignment_weights performs per factor.
# CEP:WHY: the candidate caches the base graph's factor columns once so each candidate evaluation re-gathers only the changed or appended factor; the gather is the identical ravel_multi_index and take pair of the authoritative kernel, so the cached column holds the values the direct enumeration would re-derive.
# CEP:STATUS: complete
# CEP:FAILURE: out-of-range scope entries raise IndexError; the validation airlock prevents this.
# CEP:ASSUMES: validated graph and aligned assignments.
# CEP:COST: one gather per factor, once per loop.
# CEP:EVIDENCE: the exact-equality battery of this module.
# CEP:SECURITY: no untrusted input.
def _factor_value_column(factor, assignments):
    scope = [int(v) for v in factor.scope]
    gather_columns = assignments[:, scope]
    flat_indices = jnp.ravel_multi_index(
        tuple(gather_columns[:, k] for k in range(len(scope))),
        dims=tuple(int(d) for d in factor.table.shape),
    )
    return jnp.take(factor.table.reshape(-K_FLATTEN), flat_indices)


# CEP:WHAT: The candidate's changed-position resolution: the appended position for an added_factor candidate, the first unary position on the candidate's variable for an alternative_distribution candidate (the base factor count when none exists), and the no-change marker for an unknown kind.
# CEP:WHY: the candidate must re-gather exactly the one factor column the corrected factor list changes; the resolution replicates apply_candidate's own search so the reused positions and the constructor's positions agree by construction.
# CEP:STATUS: complete
# CEP:FAILURE: an unknown candidate kind changes nothing, so every cached column is reused and the corrected cells equal the base cells.
# CEP:ASSUMES: the base factors are the list the loop was called with.
# CEP:COST: linear in the base factor count for the unary search.
# CEP:EVIDENCE: the exact-equality battery of this module.
# CEP:SECURITY: no untrusted input.
def _changed_factor_position(base_factors, candidate):
    if candidate.kind == K_KIND_ADDED_FACTOR:
        return len(base_factors)
    if candidate.kind == K_KIND_ALTERNATIVE_DISTRIBUTION:
        for position, (scope, _) in enumerate(base_factors):
            if list(scope) == [candidate.variable]:
                return position
        return len(base_factors)
    return K_NO_CHANGED_POSITION


# CEP:ID: CS-487
# CEP:WHAT: The candidate implementation: the correction loop with the incremental cell reuse — the base graph's assignment enumeration, per-factor value columns, product-chain weights, and normalized cells are derived once (bitwise the enumeration kernel's own computation), the detection phase reads the cached cells, and each proposed candidate's corrected cell probabilities are reconstructed from the cached columns with exactly one fresh gather of the changed or appended factor followed by the left-associative multiply chain and the normalization, after which the evaluation logic is the baseline's own.
# CEP:WHY: the identified limitation is the per-candidate full Gibbs re-enumeration (a candidate that changes one factor re-derives the whole enumeration and re-gathers every factor), and the reuse removes it exactly: the appended-factor and replaced-factor weight identities (the Lean prodWeightAppend and prodReplaceAt theorems) state that the chain over the cached columns with the one swapped or appended column is the direct product of the corrected factor list, and the multiplication order and values are replicated factor by factor, so every report field is bitwise identical to the baseline's while the per-candidate cost drops to one gather and the chain.
# CEP:STATUS: complete
# CEP:FAILURE: a zero-partition corrected graph divides zero by zero into NaN cells exactly as the baseline does (both report the same cells and the same infinite-negative score), a behavior the declared positive-potential battery domain never reaches.
# CEP:ASSUMES: the loop's declared input contract (validated graph, aligned counts, equal-domain pairs, declared candidate kinds).
# CEP:COST: one cached enumeration, one cached column per factor, one gather and one chain per candidate evaluation.
# CEP:EVIDENCE: the differential battery of this module (exact report equality over the exhaustive and moderate sets).
# CEP:SECURITY: no untrusted input.
def candidate_run_correction_loop(domains, base_factors, counts, candidates, detection_threshold):
    graph = make_graph(domains, base_factors)
    assignments = enumerate_assignments(graph.domains)
    columns = [
        _factor_value_column(factor, assignments) for factor in graph.factors
    ]
    weights = jnp.ones(assignments.shape[0], dtype=jnp.float32)
    for column in columns:
        weights = weights * column
    cell_probabilities = weights / jnp.sum(weights)
    observed_counts = jnp.asarray(counts, dtype=jnp.float32)
    total_count = int(jnp.sum(observed_counts))
    affected_pairs = []
    affected_variables = []
    base_p_value = 1.0
    variable_count = len(domains)
    for first in range(variable_count):
        for second in range(first + 1, variable_count):
            if int(domains[first]) != int(domains[second]):
                continue
            match_count = 0.0
            for index in range(assignments.shape[0]):
                if assignments[index, first] == assignments[index, second]:
                    match_count += float(observed_counts[index])
            match_probability = pair_match_probability(
                cell_probabilities, assignments, first, second
            )
            p_value = dependency_p_value(match_count, total_count, match_probability)
            base_p_value = min(base_p_value, p_value)
            if p_value < detection_threshold:
                affected_pairs.append((first, second))
                for variable in (first, second):
                    if variable not in affected_variables:
                        affected_variables.append(variable)
    detected = len(affected_pairs) > 0
    base_score = log_predictive_score(observed_counts, cell_probabilities)
    evaluations = []
    for candidate in candidates:
        touched = candidate_variables(candidate)
        touches_affected = any(
            variable in affected_variables for variable in touched
        )
        if not detected or not touches_affected:
            continue
        corrected_factors = apply_candidate(base_factors, candidate)
        corrected_graph = make_graph(domains, corrected_factors)
        changed_position = _changed_factor_position(base_factors, candidate)
        corrected_columns = []
        for position, factor in enumerate(corrected_graph.factors):
            if position == changed_position:
                corrected_columns.append(
                    _factor_value_column(factor, assignments)
                )
            else:
                corrected_columns.append(columns[position])
        corrected_weights = jnp.ones(assignments.shape[0], dtype=jnp.float32)
        for column in corrected_columns:
            corrected_weights = corrected_weights * column
        corrected_cells = corrected_weights / jnp.sum(corrected_weights)
        pair_p_values = []
        for pair_first, pair_second in affected_pairs:
            corrected_match = pair_match_probability(
                corrected_cells, assignments, pair_first, pair_second
            )
            corrected_match_count = 0.0
            for index in range(assignments.shape[0]):
                if assignments[index, pair_first] == assignments[
                    index, pair_second
                ]:
                    corrected_match_count += float(observed_counts[index])
            pair_p_values.append(
                dependency_p_value(
                    corrected_match_count, total_count, corrected_match
                )
            )
        corrected_p_value = min(pair_p_values)
        corrected_score = log_predictive_score(observed_counts, corrected_cells)
        helped = (
            corrected_p_value >= detection_threshold
            and corrected_score > base_score
        )
        if helped:
            interpretation = (
                "correction resolves every flagged pair's dependency "
                "discrepancy and improves the predictive score"
            )
        else:
            interpretation = (
                "correction leaves a flagged pair's dependency discrepancy "
                "unresolved or does not improve the predictive score"
            )
        evaluations.append(
            CandidateEvaluation(
                name=candidate.name,
                kind=candidate.kind,
                dependency_p_value=corrected_p_value,
                log_predictive_score=corrected_score,
                helped=helped,
                interpretation=interpretation,
            )
        )
    helped_candidates = [
        evaluation for evaluation in evaluations if evaluation.helped
    ]
    if helped_candidates:
        best = max(helped_candidates, key=lambda one: one.log_predictive_score)
        recommendation = best.name
        helped = True
        interpretation = "correction helped; the recommended candidate resolves the discrepancy"
    else:
        recommendation = K_NO_RECOMMENDATION
        helped = False
        interpretation = "no declared correction helped the detected discrepancy"
    return CorrectionReport(
        detected=detected,
        base_dependency_p_value=base_p_value,
        affected_pairs=affected_pairs,
        affected_variables=affected_variables,
        base_log_predictive_score=base_score,
        candidate_evaluations=evaluations,
        recommendation=recommendation,
        helped=helped,
        interpretation=interpretation,
    )


# CEP:WHAT: The exact-rational eighths entry of the exhaustive battery: the numerator at the cycling index over the seven positive numerators, divided by the declared denominator.
# CEP:WHY: exact rational tables keep the exhaustive cases deterministic and representable exactly in float32, so the baseline and the candidate consume identical float32 inputs.
# CEP:STATUS: complete
# CEP:FAILURE: none; the numerators are positive by declaration.
# CEP:ASSUMES: the cycling index is a nonnegative int.
# CEP:COST: constant.
# CEP:EVIDENCE: the exhaustive battery's case tables.
# CEP:SECURITY: no untrusted input.
def _eighths_fraction(cycle_index):
    numerator = K_EXHAUSTIVE_NUMERATORS[
        cycle_index % len(K_EXHAUSTIVE_NUMERATORS)
    ]
    return Fraction(numerator, K_EXHAUSTIVE_DENOMINATOR)


# CEP:WHAT: The rows of the assignment enumeration of a domain tuple where every equal-domain variable pair takes equal values (the match-consistent rows).
# CEP:WHY: the concentrated counts of the battery concentrate the declared count total on exactly these rows, so the observed match statistics deviate from the model's expectations and the loop detects the discrepancy deterministically (the timing comparison needs every candidate evaluated, which only happens when the detection flags pairs and the candidates touch the affected variables).
# CEP:STATUS: complete
# CEP:FAILURE: none on the declared domain tuples.
# CEP:ASSUMES: positive finite domain sizes.
# CEP:COST: the enumeration itself.
# CEP:EVIDENCE: the battery's concentrated cases.
# CEP:SECURITY: no untrusted input.
def _match_consistent_rows(domains):
    rows = []
    for row in product(*(range(int(d)) for d in domains)):
        if all(
            row[first] == row[second]
            for first, second in combinations(range(len(domains)), K_PAIR_SIZE)
            if domains[first] == domains[second]
        ):
            rows.append(row)
    return rows


# CEP:WHAT: The concentrated count vector of one battery case: the declared count total distributed over the match-consistent rows by the cycling index, forcing the dependency detection deterministically.
# CEP:WHY: the concentrated counts make the loop's detect step flag the equal-domain pairs on every case that uses them, so the candidate evaluation path (the path the reuse improves) is always exercised.
# CEP:STATUS: complete
# CEP:FAILURE: none; the match-consistent rows are never empty (the all-equal row always qualifies).
# CEP:ASSUMES: the declared domain tuple and count total.
# CEP:COST: linear in the enumeration.
# CEP:EVIDENCE: the battery's detected cases.
# CEP:SECURITY: no untrusted input.
def _concentrated_counts(domains, cycle_index):
    rows = _match_consistent_rows(domains)
    total = int(np.prod([int(d) for d in domains]))
    counts = [0] * total
    for draw in range(K_COUNT_TOTAL):
        row = rows[(cycle_index + draw) % len(rows)]
        flat = int(np.ravel_multi_index(row, [int(d) for d in domains]))
        counts[flat] += 1
    return counts


# CEP:WHAT: The spread count vector of one battery case: the cycling three-valued remainders over the enumeration rows, keeping the observed counts off the match-consistent concentration so the detection outcome is whatever the exact p-values decide.
# CEP:WHY: the undetected and threshold-extreme behavior of the loop must be exercised too: the spread counts leave the p-values at their natural sizes, and the two threshold extremes (zero and beyond-one) drive the never-flagged and all-flagged paths.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the declared domain tuple.
# CEP:COST: linear in the enumeration.
# CEP:EVIDENCE: the battery's undetected and all-flagged cases.
# CEP:SECURITY: no untrusted input.
def _spread_counts(domains, cycle_index):
    total = int(np.prod([int(d) for d in domains]))
    return [
        (cycle_index + row_index) % K_SPREAD_MODULUS
        for row_index in range(total)
    ]


# CEP:ID: CS-488
# CEP:WHAT: One exhaustive battery case as exact-rational eighths fixtures: the domain tuple, the factor list (unaries on every variable and pairwise factors on the adjacent pairs, or the adjacent pairs alone for the no-unary shapes), the count vector (concentrated or spread by the case's cycling index), the candidate list (an added_factor candidate on the first adjacent pair, an alternative_distribution candidate on the first variable exercising the replacement path, and for the no-unary shapes the appended-replacement path), and the detection threshold of the case (the forcing, zero, and beyond-one extremes cycling with the case index).
# CEP:WHY: the exhaustive battery needs deterministic exact fixtures whose tables are identical float32 inputs for both implementations and whose structure covers both candidate kinds, the replacement and appended replacement paths, the detected and undetected loops, and both threshold extremes.
# CEP:STATUS: complete
# CEP:FAILURE: none; a pure fixture builder.
# CEP:ASSUMES: the declared domain tuples and the case cycling indices.
# CEP:COST: linear in the fixture sizes.
# CEP:EVIDENCE: the exhaustive battery's case count.
# CEP:SECURITY: no untrusted input.
def _exhaustive_case(domains, shape_index, case_index):
    variable_count = len(domains)
    no_unary = shape_index >= K_NO_UNARY_SHAPE_INDEX
    factors = []
    if not no_unary:
        for variable in range(variable_count):
            domain = int(domains[variable])
            factors.append(
                (
                    [variable],
                    [
                        _eighths_fraction(
                            case_index + variable * domain + value
                        )
                        for value in range(domain)
                    ],
                )
            )
    pair_scopes = [
        (variable, variable + 1) for variable in range(variable_count - 1)
    ]
    for first, second in pair_scopes:
        first_domain = int(domains[first])
        second_domain = int(domains[second])
        factors.append(
            (
                [first, second],
                [
                    [
                        _eighths_fraction(
                            case_index
                            + first * first_domain * second_domain
                            + row * second_domain
                            + column
                        )
                        for column in range(second_domain)
                    ]
                    for row in range(first_domain)
                ],
            )
        )
    if case_index % K_PARITY_DIVISOR == 0:
        counts = _concentrated_counts(domains, case_index)
    else:
        counts = _spread_counts(domains, case_index)
    candidates = []
    first_pair = (0, 1) if variable_count > 1 else (0, 0)
    candidates.append(
        CandidateCorrection(
            name="exhaustive-added",
            kind=K_KIND_ADDED_FACTOR,
            variable=K_NO_VARIABLE,
            scope=first_pair,
            table=[
                [
                    _eighths_fraction(
                        case_index + row * int(domains[1]) + column
                    )
                    for column in range(int(domains[1]))
                ]
                for row in range(int(domains[0]))
            ],
        )
    )
    first_domain = int(domains[0])
    candidates.append(
        CandidateCorrection(
            name="exhaustive-alternative",
            kind=K_KIND_ALTERNATIVE_DISTRIBUTION,
            variable=0,
            scope=(),
            table=[
                _eighths_fraction(case_index + value)
                for value in range(first_domain)
            ],
        )
    )
    threshold = K_EXHAUSTIVE_THRESHOLDS[case_index % len(K_EXHAUSTIVE_THRESHOLDS)]
    return domains, factors, counts, candidates, threshold


# CEP:WHAT: Converts one exhaustive case's exact-rational factor tables to float32 arrays, keeping the (scope, table) list form the loop consumes.
# CEP:WHY: the battery runs the baseline and the candidate on float32 tables exactly as the authoritative module's callers pass them.
# CEP:STATUS: complete
# CEP:FAILURE: none; eighths convert exactly to float32.
# CEP:ASSUMES: the tables hold Fraction entries.
# CEP:COST: linear in the entry count.
# CEP:EVIDENCE: the exhaustive battery's comparisons.
# CEP:SECURITY: no untrusted input.
def _exact_tables_to_arrays(factors):
    converted = []
    for scope, table in factors:
        converted.append(
            (
                scope,
                jnp.asarray(
                    [
                        float(entry) if not isinstance(entry, list) else
                        [float(nested) for nested in entry]
                        for entry in table
                    ],
                    dtype=jnp.float32,
                ),
            )
        )
    return converted


# CEP:WHAT: The exact equality verdict of two correction-loop reports: every field compared with exact equality (the detected flag, the base p-value and score, the pair and variable lists, the evaluation records with their float fields and interpretation texts, the recommendation, the helped flag, and the loop interpretation).
# CEP:WHY: the candidate's claim is bitwise identity with the baseline, so the comparison relation is exact equality itself: any field difference (including a non-finite value mismatching itself under the equality) is a mismatch the battery counts, never a tolerance the battery forgives.
# CEP:STATUS: complete
# CEP:FAILURE: returns False on any field inequality, including a non-finite field on either side (NaN never equals itself, so a divergence can never be swallowed).
# CEP:ASSUMES: both arguments are CorrectionReport records of the same inputs.
# CEP:COST: linear in the evaluation count.
# CEP:EVIDENCE: the battery's report_mismatches counter.
# CEP:SECURITY: no untrusted input.
def _reports_identical(base, cand):
    return (
        base.detected == cand.detected
        and base.base_dependency_p_value == cand.base_dependency_p_value
        and list(base.affected_pairs) == list(cand.affected_pairs)
        and list(base.affected_variables) == list(cand.affected_variables)
        and base.base_log_predictive_score == cand.base_log_predictive_score
        and list(base.candidate_evaluations)
        == list(cand.candidate_evaluations)
        and base.recommendation == cand.recommendation
        and base.helped == cand.helped
        and base.interpretation == cand.interpretation
    )


# CEP:WHAT: The maximum absolute difference of the float fields of two correction-loop reports: the base p-value, the base log predictive score, and every evaluation's dependency p-value and log predictive score (zero when the reports are identical).
# CEP:WHY: the recorded thinking-accuracy measurement of the cycle is the exact zero difference of the reports' numerical outputs; a nonzero measurement is the honest size of a divergence the mismatch counter already records.
# CEP:STATUS: complete
# CEP:FAILURE: any non-finite difference returns infinity explicitly (Python's max would silently drop a NaN against finite values, so the non-finite case is guarded before the maximum is taken, the precedent of the chain candidate's marginal-error comparator).
# CEP:ASSUMES: aligned report records.
# CEP:COST: linear in the evaluation count.
# CEP:EVIDENCE: the battery's max_report_field_difference output.
# CEP:SECURITY: no untrusted input.
def _max_report_field_difference(base, cand):
    differences = [
        abs(base.base_dependency_p_value - cand.base_dependency_p_value),
        abs(
            base.base_log_predictive_score
            - cand.base_log_predictive_score
        ),
    ]
    for base_eval, cand_eval in zip(
        base.candidate_evaluations, cand.candidate_evaluations
    ):
        differences.append(
            abs(base_eval.dependency_p_value - cand_eval.dependency_p_value)
        )
        differences.append(
            abs(
                base_eval.log_predictive_score
                - cand_eval.log_predictive_score
            )
        )
    for difference in differences:
        if not math.isfinite(difference):
            return math.inf
    return max(differences) if differences else 0.0


# CEP:ID: CS-489
# CEP:WHAT: The differential battery of the third goal-directed cycle: the exhaustive set (every declared graph shape with exact-rational eighths tables through the cycling case indices, covering both candidate kinds, the replacement and appended replacement paths, the concentrated and spread counts, and the three threshold extremes) and the moderate set (seeded positive-potential graphs over the declared shapes with concentrated and spread counts and both candidate kinds), each case running the baseline snapshot and the candidate on identical float32 inputs and comparing the complete reports for exact equality; returns the case counts, the report mismatch counter, the maximum absolute report-field difference (the thinking-accuracy measurement), and the structural enumeration and gather counts of the two implementations over the moderate set (the baseline's per-candidate enumeration count against the candidate's single cached enumeration plus its per-candidate gathers, the recorded limitation evidence).
# CEP:WHY: design.md sections 84.3 and 84.8 require differential testing as the independent empirical battery of the goal-directed cycle; the exact-equality comparison is the finite evidence of the reuse's bitwise identity (the Lean append and replace identities are the mathematical statement), and the structural enumeration counts are the speed limitation's recorded evidence.
# CEP:STATUS: complete
# CEP:FAILURE: any report field inequality increments the mismatch counter, which the runner turns into a rejected candidate; the keyword parameters reduce the case counts only, never the comparison rules.
# CEP:ASSUMES: the declared domain carries strictly positive potentials and modest count totals; the fixture builders are deterministic.
# CEP:COST: constant for the exhaustive part; the declared moderate case count times one baseline and one candidate loop.
# CEP:EVIDENCE: the returned counts recorded in the cycle record by the reuse runner.
# CEP:SECURITY: no untrusted input; fixed seeds.
def differential_battery(
    exhaustive_case_limit: int = len(K_EXHAUSTIVE_DOMAINS),
    moderate_case_limit: int = len(K_MODERATE_SHAPES),
) -> dict:
    exhaustive_cases = 0
    report_mismatches = 0
    max_report_field_difference = 0.0
    for shape_index, domains in enumerate(K_EXHAUSTIVE_DOMAINS):
        if shape_index >= exhaustive_case_limit:
            break
        for case_index in range(K_EXHAUSTIVE_CASES_PER_SHAPE):
            case_domains, factors, counts, candidates, threshold = (
                _exhaustive_case(domains, shape_index, case_index)
            )
            converted = _exact_tables_to_arrays(factors)
            exhaustive_cases += 1
            base = baseline_run_correction_loop(
                case_domains, converted, counts, candidates, threshold
            )
            cand = candidate_run_correction_loop(
                case_domains, converted, counts, candidates, threshold
            )
            if not _reports_identical(base, cand):
                report_mismatches += 1
            max_report_field_difference = max(
                max_report_field_difference,
                _max_report_field_difference(base, cand),
            )
    generator = np.random.RandomState(K_RANDOM_SEED)
    moderate_cases = 0
    baseline_enumerations = 0
    candidate_gathers = 0
    for shape_index, (domains, candidate_count) in enumerate(K_MODERATE_SHAPES):
        if shape_index >= moderate_case_limit:
            break
        for case_index in range(K_MODERATE_CASES_PER_SHAPE):
            factors = _seeded_factors(generator, domains)
            if case_index % K_PARITY_DIVISOR == 0:
                counts = _seeded_concentrated_counts(generator, domains)
            else:
                counts = _seeded_spread_counts(generator, domains)
            candidates = _seeded_candidates(generator, domains, candidate_count)
            moderate_cases += 1
            base = baseline_run_correction_loop(
                domains, factors, counts, candidates, K_MODERATE_THRESHOLD
            )
            cand = candidate_run_correction_loop(
                domains, factors, counts, candidates, K_MODERATE_THRESHOLD
            )
            if not _reports_identical(base, cand):
                report_mismatches += 1
            max_report_field_difference = max(
                max_report_field_difference,
                _max_report_field_difference(base, cand),
            )
            baseline_enumerations += 1 + len(base.candidate_evaluations)
            candidate_gathers += len(factors) + len(base.candidate_evaluations)
    return {
        "exhaustive_cases": exhaustive_cases,
        "moderate_cases": moderate_cases,
        "report_mismatches": report_mismatches,
        "max_report_field_difference": max_report_field_difference,
        "baseline_enumerations": baseline_enumerations,
        "candidate_gathers": candidate_gathers,
    }


# CEP:WHAT: The seeded factor list of one moderate battery case: a unary factor on every variable and a pairwise factor on every variable pair, with positive uniform tables.
# CEP:WHY: the moderate cases need deterministic seeded graphs denser than the exhaustive shapes so the reuse's saved enumerations are exercised at a realistic factor count.
# CEP:STATUS: complete
# CEP:FAILURE: none; the output is positive by construction.
# CEP:ASSUMES: the caller supplies a seeded np.random.RandomState.
# CEP:COST: linear in the table entry count.
# CEP:EVIDENCE: the moderate battery's case count.
# CEP:SECURITY: no untrusted input; fixed seeds.
def _seeded_factors(generator, domains):
    factors = []
    for variable, domain in enumerate(domains):
        factors.append(
            (
                [variable],
                jnp.asarray(
                    generator.uniform(
                        K_SEEDED_UNIF_LO, K_SEEDED_UNIF_HI, int(domain)
                    ),
                    dtype=jnp.float32,
                ),
            )
        )
    for first, second in combinations(range(len(domains)), K_PAIR_SIZE):
        factors.append(
            (
                [first, second],
                jnp.asarray(
                    generator.uniform(
                        K_SEEDED_UNIF_LO,
                        K_SEEDED_UNIF_HI,
                        (int(domains[first]), int(domains[second])),
                    ),
                    dtype=jnp.float32,
                ),
            )
        )
    return factors


# CEP:WHAT: The seeded concentrated count vector of one moderate battery case: the declared count total drawn onto the match-consistent rows through the generator's choice.
# CEP:WHY: the detected moderate cases exercise the candidate evaluation path on seeded graphs.
# CEP:STATUS: complete
# CEP:FAILURE: none; the match-consistent rows are never empty.
# CEP:ASSUMES: a seeded generator and the declared domain tuple.
# CEP:COST: linear in the enumeration.
# CEP:EVIDENCE: the moderate battery's detected cases.
# CEP:SECURITY: no untrusted input; fixed seeds.
def _seeded_concentrated_counts(generator, domains):
    rows = _match_consistent_rows(domains)
    total = int(np.prod([int(d) for d in domains]))
    counts = [0] * total
    for row in generator.choice(len(rows), K_COUNT_TOTAL):
        flat = int(
            np.ravel_multi_index(rows[int(row)], [int(d) for d in domains])
        )
        counts[flat] += 1
    return counts


# CEP:WHAT: The seeded spread count vector of one moderate battery case: zero-or-one draws over the enumeration through the generator.
# CEP:WHY: the undetected moderate cases exercise the detection path on seeded graphs.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: a seeded generator and the declared domain tuple.
# CEP:COST: linear in the enumeration.
# CEP:EVIDENCE: the moderate battery's undetected cases.
# CEP:SECURITY: no untrusted input; fixed seeds.
def _seeded_spread_counts(generator, domains):
    total = int(np.prod([int(d) for d in domains]))
    return [int(value) for value in generator.randint(0, K_SPREAD_UPPER, total)]


# CEP:WHAT: The seeded candidate list of one moderate battery case: alternating added_factor candidates on the equal-domain variable pairs and alternative_distribution candidates on the equal-domain variables, so every candidate touches the variables of the pairs the concentrated counts flag.
# CEP:WHY: the moderate cases need every candidate evaluated under the concentrated counts, and the alternating kinds exercise both reuse paths on every case.
# CEP:STATUS: complete
# CEP:FAILURE: a graph with no equal-domain pair yields added candidates on the first adjacent pair and alternative candidates on the first variables (never evaluated by the concentrated counts' detection on such graphs, which the exact-equality comparison covers unchanged).
# CEP:ASSUMES: a seeded generator, the declared domain tuple (every declared shape carries at least two variables, so the adjacent-pair fallback is never empty), and a positive candidate count.
# CEP:COST: linear in the candidate count.
# CEP:EVIDENCE: the moderate battery's evaluation counts.
# CEP:SECURITY: no untrusted input; fixed seeds.
def _seeded_candidates(generator, domains, candidate_count):
    variable_count = len(domains)
    equal_pairs = [
        (first, second)
        for first, second in combinations(range(variable_count), K_PAIR_SIZE)
        if domains[first] == domains[second]
    ]
    pair_scopes = equal_pairs or [
        (variable, variable + 1) for variable in range(variable_count - 1)
    ]
    equal_variables = [
        variable
        for variable in range(variable_count)
        if any(
            variable in pair for pair in equal_pairs
        )
    ] or list(range(variable_count))
    candidates = []
    for index in range(candidate_count):
        if index % K_PARITY_DIVISOR == 0:
            first, second = pair_scopes[index % len(pair_scopes)]
            candidates.append(
                CandidateCorrection(
                    name=f"seeded-added-{index}",
                    kind=K_KIND_ADDED_FACTOR,
                    variable=K_NO_VARIABLE,
                    scope=(first, second),
                    table=jnp.asarray(
                        generator.uniform(
                            K_SEEDED_UNIF_LO,
                            K_SEEDED_UNIF_HI,
                            (int(domains[first]), int(domains[second])),
                        ),
                        dtype=jnp.float32,
                    ),
                )
            )
        else:
            variable = equal_variables[index % len(equal_variables)]
            candidates.append(
                CandidateCorrection(
                    name=f"seeded-alternative-{index}",
                    kind=K_KIND_ALTERNATIVE_DISTRIBUTION,
                    variable=variable,
                    scope=(),
                    table=jnp.asarray(
                        generator.uniform(
                            K_SEEDED_UNIF_LO,
                            K_SEEDED_UNIF_HI,
                            int(domains[variable]),
                        ),
                        dtype=jnp.float32,
                    ),
                )
            )
    return candidates


# CEP:ID: CS-490
# CEP:WHAT: The deterministic timing comparison: for each declared graph shape (domain tuple and candidate count) it builds one seeded dense graph (unaries and all pairwise factors), concentrated counts that force the detection, and the alternating candidate list, warms both implementations up, then times the baseline and candidate loop computations over the declared repetitions, returning the per-shape medians in milliseconds and the baseline-to-candidate ratio under the shape's key (the variable count and candidate count of the shape).
# CEP:WHY: the speed component of the campaign goal needs the measured performance vector; medians over declared repetitions with fixed fixtures keep the comparison reproducible while wall-clock values are reported as measurements, not invariants.
# CEP:STATUS: complete
# CEP:FAILURE: none asserted here; the reuse runner interprets the medians against the campaign's time component.
# CEP:ASSUMES: wall-clock timing on the host; the medians are recorded with the repetition count and shapes so the measurement is interpretable.
# CEP:COST: the declared repetitions per declared shape of one baseline and one candidate loop each.
# CEP:EVIDENCE: the returned medians recorded in the cycle record by the reuse runner.
# CEP:SECURITY: no untrusted input; fixed seed.
def timing_comparison() -> dict:
    generator = np.random.RandomState(K_TIMING_SEED)
    medians = {}
    for domains, candidate_count in K_TIMING_SIZES:
        factors = _seeded_factors(generator, domains)
        counts = _seeded_concentrated_counts(generator, domains)
        candidates = _seeded_candidates(generator, domains, candidate_count)
        for _ in range(K_TIMING_WARMUP_CALLS):
            baseline_run_correction_loop(
                domains, factors, counts, candidates, K_MODERATE_THRESHOLD
            )
            candidate_run_correction_loop(
                domains, factors, counts, candidates, K_MODERATE_THRESHOLD
            )
        baseline_times = []
        candidate_times = []
        for _ in range(K_TIMING_REPETITIONS):
            start = time.perf_counter()
            baseline_run_correction_loop(
                domains, factors, counts, candidates, K_MODERATE_THRESHOLD
            )
            baseline_times.append(time.perf_counter() - start)
            start = time.perf_counter()
            candidate_run_correction_loop(
                domains, factors, counts, candidates, K_MODERATE_THRESHOLD
            )
            candidate_times.append(time.perf_counter() - start)
        baseline_ms = K_MS_PER_SECOND * sorted(baseline_times)[
            len(baseline_times) // K_MEDIAN_INDEX_DIVISOR
        ]
        candidate_ms = K_MS_PER_SECOND * sorted(candidate_times)[
            len(candidate_times) // K_MEDIAN_INDEX_DIVISOR
        ]
        key = f"v{len(domains)}_c{candidate_count}"
        medians[key] = {
            "baseline_median_ms": baseline_ms,
            "candidate_median_ms": candidate_ms,
            "ratio": baseline_ms / candidate_ms if candidate_ms > 0.0 else None,
        }
    return medians


# The promoted gather helper marker of already_applied.
K_PROMOTED_HELPER_MARKER: str = "def _factor_value_column"

# The promoted gate marker of already_applied: the exp05 experiment the
# promoted header's EVIDENCE line names.
K_PROMOTED_GATE_MARKER: str = "experiments/exp05_self_improvement_reuse.py"

# The excerpt length of the anchor-naming ValueError message of
# apply_promotion.
K_ANCHOR_EXCERPT_LENGTH: int = 60

# The anchored promotion replacements: each old text must appear exactly once
# in the authoritative module, and the replacement is the exact new text.
K_PROMOTION_REPLACEMENTS: tuple = (
    (K_PRECYCLE_HEADER_WHAT, K_PROMOTED_HEADER_WHAT),
    (K_PRECYCLE_HEADER_COST_EVIDENCE, K_PROMOTED_HEADER_COST_EVIDENCE),
    (K_PRECYCLE_LOOP_BLOCK, K_PROMOTED_LOOP_BLOCK),
)


# CEP:ID: CS-491
# CEP:WHAT: Reports whether the authoritative diagnostics module already carries the promoted candidate: the gather helper definition and the exp05 gate reference must both be present in the module text.
# CEP:WHY: promotion must be idempotent (design.md section 84.4: repeated runs verify instead of re-applying), so the runner checks this before any application and CI leaves the repository unmodified after the promotion is committed.
# CEP:STATUS: complete
# CEP:FAILURE: none; a missing file reports False.
# CEP:ASSUMES: the two markers are unique to the promoted state of the authoritative module.
# CEP:COST: one file read.
# CEP:EVIDENCE: the reuse runner's already_authoritative branch of the integrate stage.
# CEP:SECURITY: reads repository files only.
def already_applied(module_path) -> bool:
    try:
        text = module_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return False
    return (
        K_PROMOTED_HELPER_MARKER in text
        and K_PROMOTED_GATE_MARKER in text
    )


# CEP:ID: CS-492
# CEP:WHAT: Applies the promotion to the authoritative diagnostics module through the declared anchored replacements (the header WHAT, COST, and EVIDENCE lines and the run_correction_loop block with the two reuse helpers), raising ValueError when any anchored old text is absent or not unique so a drifted module fails loudly instead of being silently mispatched, and returning without writing when the promotion is already applied.
# CEP:WHY: this is the promote step of design.md sections 80.3 and 84.4: the accepted candidate becomes the authoritative implementation through exact anchored replacements, never through silent broad edits; all anchor checks run before any write, so the function never writes a partially patched module.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when an anchored old text is missing or appears more than once, or when the patched text does not carry both promotion markers; the already-applied module returns without writing (idempotency through already_applied).
# CEP:ASSUMES: the module is the repository-controlled file with the pre-cycle layout or the already-promoted layout.
# CEP:COST: one read, the anchored replacements, one write.
# CEP:EVIDENCE: the promoted prn_core/diagnostics/correction.py and the cycle record's promotion field.
# CEP:SECURITY: writes one repository module file through exact anchors.
def apply_promotion(module_path) -> None:
    if already_applied(module_path):
        return
    text = module_path.read_text(encoding="utf-8")
    for old_text, _new_text in K_PROMOTION_REPLACEMENTS:
        if text.count(old_text) != 1:
            raise ValueError(
                "the promotion anchor was not found exactly once in the"
                " authoritative module: "
                + old_text[:K_ANCHOR_EXCERPT_LENGTH]
            )
    for old_text, new_text in K_PROMOTION_REPLACEMENTS:
        text = text.replace(old_text, new_text)
    if not (
        K_PROMOTED_HELPER_MARKER in text
        and K_PROMOTED_GATE_MARKER in text
    ):
        raise ValueError(
            "the patched module does not carry both promotion markers"
        )
    module_path.write_text(text, encoding="utf-8")
