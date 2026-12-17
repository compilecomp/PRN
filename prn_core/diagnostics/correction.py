# CEP:FILE: prn_core/diagnostics/correction.py
# CEP:WHAT: The closed-loop model correction of design.md section 65.4 on finite discrete factor graphs: the Gibbs cell probabilities of a graph (its prior predictive over joint assignments), the exact match-probability dependency statistic of an observed count vector, the exact two-sided binomial tail p-value of that statistic, the closed correction loop (detect the dependency discrepancy, identify the affected variables, propose the declared candidates that touch them, evaluate every candidate by its worst-case corrected p-value over every affected pair and log predictive score, compare, and report whether each helped) with the incremental cell reuse of the third PRN-SI goal-directed cycle (the assignment enumeration and the per-factor value columns are derived once and each candidate's corrected cells are reconstructed from one fresh gather of the changed or appended factor), and the structured report records the loop returns.
# CEP:WHY: design.md section 65.4 requires a closed loop from detected discrepancy to evaluated correction with the failures of corrections reported with the same prominence as successes and no silent adoption; every step is a deterministic grid or binomial computation (the binomial tail is the exact law of the match statistic under the model's cell probabilities), aggregating the corrected p-value as the minimum over every affected pair makes a candidate count as helped only when it resolves every flagged discrepancy, and the returned CorrectionReport is pure data: the caller, not this module, decides whether to adopt the recommendation.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a candidate whose corrected model assigns zero mass to an observed cell carries an infinite negative log score (a loud failure, reported in the evaluation); the loop never mutates the declared base factors or candidates; with no helped candidate the recommendation is the empty string and the report states it.
# CEP:ASSUMES: the graph is validated (the validation airlock of prn_core.graph.validation) with positive partition function; the count vector is aligned with enumerate_assignments of the graph's domains; the dependency detection covers variable pairs of equal domain sizes (the match statistic's precondition); candidate kinds are the two declared strings added_factor and alternative_distribution.
# CEP:COST: one cached enumeration and one cached value column per factor for the base graph; each candidate evaluation is one fresh gather of the changed or appended factor plus the multiply chain over the cached columns and one binomial tail per affected pair over the count total; linear in candidates.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped; the exp05 goal-directed self-improvement gate (experiments/exp05_self_improvement_reuse.py) whose accepted candidate promoted the incremental cell reuse.
# CEP:SECURITY: no untrusted input.

"""Closed-loop model correction (design.md 65.4)."""

import math
from typing import NamedTuple

import jax.numpy as jnp

from prn_core.graph.graph import make_graph
from prn_core.inference.exact import assignment_weights
from prn_core.inference.exact import enumerate_assignments

# Candidate kind: an additional factor on a declared scope.
K_KIND_ADDED_FACTOR: str = "added_factor"

# Candidate kind: a replacement distribution (unary factor) of one variable.
K_KIND_ALTERNATIVE_DISTRIBUTION: str = "alternative_distribution"

# Empty recommendation marker when no candidate helped.
K_NO_RECOMMENDATION: str = ""


class CandidateCorrection(NamedTuple):
    # CEP:WHAT: One declared candidate correction: its name, its kind (added_factor or alternative_distribution), the variable index it replaces the unary factor of, the factor scope it adds a factor on, and the factor table it carries.
    # CEP:WHY: design.md section 65.4 requires candidate additional factors or alternative distributions from a declared candidate list; one record with both payloads lets the loop evaluate both kinds through the same interface without encoding kinds into magic tags.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: exactly one kind field applies; the scope and table match the added_factor kind, the variable and table the alternative_distribution kind.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped.
    # CEP:SECURITY: no untrusted input.
    name: str
    kind: str
    variable: int
    scope: tuple
    table: object


class CandidateEvaluation(NamedTuple):
    # CEP:WHAT: One evaluated candidate: its name and kind, the worst-case dependency p-value over every affected pair and the log predictive score of the corrected model, whether the correction helped, and the interpretation text.
    # CEP:WHY: design.md section 65.4 requires comparing the predictive performance of the candidates and reporting whether the correction helped; carrying both numbers and the verdict per candidate keeps a failed correction as prominent as a successful one, and the worst-case p-value over every affected pair makes the resolved-every-flagged-discrepancy condition visible in the record itself.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: the fields are aligned with one run_correction_loop call.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped.
    # CEP:SECURITY: no untrusted input.
    name: str
    kind: str
    dependency_p_value: float
    log_predictive_score: float
    helped: bool
    interpretation: str


class CorrectionReport(NamedTuple):
    # CEP:WHAT: The structured report of one closed correction loop run: whether a discrepancy was detected, the base dependency p-value (the minimum over every evaluated equal-domain pair, the actual worst pair p-value; one only when no pair exists to evaluate), the affected variable pairs and variables, the base log predictive score, every candidate evaluation, the recommendation (the empty string when no candidate helped), whether the recommended correction helped, and the loop's interpretation.
    # CEP:WHY: design.md section 65.4 requires the loop to report whether the correction helped and forbids silent adoption; the report is pure data with no executable side effects, so adopting a recommendation remains an explicit caller decision, and the base value carries the worst evaluated pair rather than a silent unit default.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: the fields are aligned with one run_correction_loop call.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped.
    # CEP:SECURITY: no untrusted input.
    detected: bool
    base_dependency_p_value: float
    affected_pairs: list
    affected_variables: list
    base_log_predictive_score: float
    candidate_evaluations: list
    recommendation: str
    helped: bool
    interpretation: str


# CEP:WHAT: The Gibbs cell probabilities of a validated graph: the joint assignment weights normalized by the partition function, aligned with the row-major assignment enumeration.
# CEP:WHY: The prior predictive of a factor-graph model is its Gibbs distribution over joint assignments; the correction loop reads every model's cell probabilities through this one kernel (the array counterpart of the Lean gibbsMass).
# CEP:STATUS: complete
# CEP:FAILURE: a zero partition function (all-zero weights) divides by zero and yields undefined values, which propagate loudly into the p-values and scores.
# CEP:ASSUMES: a validated graph with a positive partition function.
# CEP:COST: one full joint enumeration of the graph.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped.
# CEP:SECURITY: no untrusted input.
def graph_cell_probabilities(graph):
    assignments = enumerate_assignments(graph.domains)
    weights = assignment_weights(graph, assignments)
    return weights / jnp.sum(weights)


# CEP:WHAT: The match probability of an equal-domain variable pair under the cell probabilities: the total probability of the joint assignments where the two variables take the same value.
# CEP:WHY: The dependency statistic of the correction loop is the observed match count of an equal-domain pair, whose exact predictive law is binomial with exactly this success probability, so the model side of the dependency check reduces to this one grid sum.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the two variables have equal domain sizes and the assignments align with the cell probabilities.
# CEP:COST: one comparison and one masked sum over the enumeration.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped.
# CEP:SECURITY: no untrusted input.
def pair_match_probability(cell_probabilities, assignments, first, second):
    matched = assignments[:, first] == assignments[:, second]
    masked = jnp.where(matched, cell_probabilities, 0.0)
    return float(jnp.sum(masked))


# CEP:WHAT: The exact two-sided binomial tail p-value of a match statistic: the probability, under the binomial law of the given match probability and count total, of a match count at least as far from the law's mean as the observed match count.
# CEP:WHY: design.md section 65.4's detect step needs an exact discrepancy statement, not an approximation: under the model each draw of the pair matches independently with the model's match probability, so the count's law is binomial and the two-sided tail is a finite deterministic sum over every possible count; no sampling and no asymptotic shortcut is taken.
# CEP:STATUS: complete
# CEP:FAILURE: a match probability of exactly one with an observed deviation of zero yields the exact p-value of one; boundary deviations are included by the at-least rule.
# CEP:ASSUMES: the match probability lies in the unit interval and the observed count is within the total.
# CEP:COST: linear in the count total (one binomial coefficient term per count).
# CEP:EVIDENCE: tests/test_diagnostics.py::test_dependency_p_value_hand_value.
# CEP:SECURITY: no untrusted input.
def dependency_p_value(match_count, total_count, match_probability):
    observed_deviation = abs(match_count - total_count * match_probability)
    tail = 0.0
    for count in range(total_count + 1):
        pmf = math.comb(total_count, count)
        pmf = pmf * match_probability ** count
        pmf = pmf * (1.0 - match_probability) ** (total_count - count)
        if abs(count - total_count * match_probability) >= observed_deviation:
            tail += pmf
    return tail


# CEP:WHAT: The log predictive score of an observed count vector under cell probabilities: the sum of the counts times the log cell probabilities.
# CEP:WHY: design.md section 65.4's compare step measures predictive performance; the log predictive density of the observed data under the model's joint cells is the strictly proper score that rewards models that assign the observed data high probability, and a zero-probability observed cell makes the score minus infinity, a loud failure no clipping hides.
# CEP:STATUS: complete
# CEP:FAILURE: an observed cell of zero probability yields an infinite negative score, reported as is.
# CEP:ASSUMES: the count vector is aligned with the cell probabilities.
# CEP:COST: one log and one dot product over the enumeration.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped.
# CEP:SECURITY: no untrusted input.
def log_predictive_score(observed_counts, cell_probabilities):
    weighted = observed_counts * jnp.log(cell_probabilities)
    return float(jnp.sum(weighted))


# CEP:ID: CS-357
# CEP:WHAT: Builds the corrected factor list of a candidate: an added_factor candidate appends its factor, an alternative_distribution candidate replaces the unary factor of its variable (or appends one when the base has none).
# CEP:WHY: design.md section 65.4's two declared candidate kinds must produce corrected models through one construction rule; the function builds a new list and never mutates the declared base factors, which is the no-silent-adoption guarantee at the data level.
# CEP:STATUS: complete
# CEP:FAILURE: an unknown candidate kind returns the base factors unchanged so the loop's evaluation surfaces the missing improvement honestly rather than erroring mid-loop.
# CEP:ASSUMES: the base factors are a list of (scope, table) pairs and the candidate is one of the two declared kinds; the base carries at most one unary factor per variable, so the first unary factor found on the candidate variable is the one replaced.
# CEP:COST: linear in the factor count.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped.
# CEP:SECURITY: no untrusted input.
def apply_candidate(base_factors, candidate):
    if candidate.kind == K_KIND_ADDED_FACTOR:
        return base_factors + [(candidate.scope, candidate.table)]
    if candidate.kind == K_KIND_ALTERNATIVE_DISTRIBUTION:
        replaced = []
        swapped = False
        for scope, _ in base_factors:
            if list(scope) == [candidate.variable] and not swapped:
                replaced.append(([candidate.variable], candidate.table))
                swapped = True
            else:
                replaced.append((scope, _))
        if swapped:
            return replaced
        return base_factors + [([candidate.variable], candidate.table)]
    return list(base_factors)


# CEP:WHAT: The touched variables of a candidate: the scope variables of an added factor, or the replaced unary's variable.
# CEP:WHY: design.md section 65.4's propose step selects the declared candidates that address the affected variables; this is the candidate-side set the affected set is intersected with.
# CEP:STATUS: complete
# CEP:FAILURE: an unknown candidate kind touches nothing and is never proposed, which the report shows as an empty evaluation set rather than a crash.
# CEP:ASSUMES: the candidate is one of the two declared kinds.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_correction_loop_missing_dependency_helped.
# CEP:SECURITY: no untrusted input.
def candidate_variables(candidate):
    if candidate.kind == K_KIND_ADDED_FACTOR:
        return list(candidate.scope)
    if candidate.kind == K_KIND_ALTERNATIVE_DISTRIBUTION:
        return [candidate.variable]
    return []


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
    )
