# CEP:FILE: prn_core/diagnostics/coverage.py
# CEP:WHAT: Posterior credible-interval coverage diagnostics of design.md section 65.2 on finite grids: the central credible interval of one posterior over an ordered support by cumulative-mass inversion (an interval edge whose cumulative target is never reached clamps to the last support value), and the empirical coverage diagnostic of aligned per-dataset posteriors and truths against a declared nominal level and tolerance.
# CEP:WHY: design.md section 65.2 requires posterior coverage diagnostics, and the Lean credibleRegionJointCoverage theorem certifies that an exact posterior credible region covers at least its nominal level under the prior-predictive joint; the central interval constructed here is the discrete central region of that statement, and the empirical coverage fraction over aligned datasets is the numerical regression surface for the theorem's guarantee with design.md section 65.6's status, value, reference, and interpretation.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a posterior row list of length zero reports UNSUPPORTED (empirical coverage of no intervals is undefined, not zero); masses whose cumulative sums never reach the interval targets clamp the interval edges to the last support value, and the coverage diagnostic reports any such row honestly as UNSUPPORTED rather than counting its clamped interval.
# CEP:ASSUMES: support_values is an ordered numeric array; each posterior row is aligned with it, non-negative, and sums to one; the level is strictly between zero and one; true_values lie on the support.
# CEP:COST: linear in datasets times support size per call; no sampling anywhere.
# CEP:EVIDENCE: tests/test_diagnostics.py.
# CEP:SECURITY: no untrusted input.

"""Posterior credible-interval coverage diagnostics (design.md 65.2)."""

import jax.numpy as jnp

from prn_core.diagnostics.results import DiagnosticResult
from prn_core.diagnostics.results import K_STATUS_FAIL
from prn_core.diagnostics.results import K_STATUS_PASS
from prn_core.diagnostics.results import K_STATUS_UNSUPPORTED

# The half factor of the central interval's cumulative-mass targets.
K_HALF: float = 0.5

# The exact unit total of probability rows.
K_UNIT_TOTAL: float = 1.0


# CEP:ID: CS-294
# CEP:WHAT: The central credible interval of one posterior over an ordered support at a declared level: the lower bound is the smallest support value whose cumulative mass reaches half of one minus the level, and the upper bound is the smallest support value whose cumulative mass reaches half of one plus the level; an interval edge whose target the cumulative mass never reaches clamps to the last support value, and the returned bounds stay ordered (the upper crossing cannot precede the lower).
# CEP:WHY: design.md section 65.2 requires posterior credible intervals; the central interval is the discrete central region of the Lean coverage theorem's statement (the region between the two cumulative-mass quantiles), and cumulative-mass inversion over the enumerated grid keeps the construction deterministic and exact for any declared posterior row.
# CEP:STATUS: complete
# CEP:FAILURE: a mass vector whose cumulative sum falls short of a target clamps that interval edge to the last support value rather than erroring (a vector short of both targets yields the degenerate interval at the last support value); the caller contract requires normalized rows, and the coverage diagnostic reports such rows as UNSUPPORTED.
# CEP:ASSUMES: the support is ordered and aligned with the masses, the masses are non-negative and sum to one, and the level is strictly between zero and one.
# CEP:COST: one cumulative sum, two boolean first-true searches, and one ordering guard.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_coverage_of_exact_interval and tests/test_diagnostics.py::test_central_interval_unreachable_targets_clamp.
# CEP:SECURITY: no untrusted input.
def central_credible_interval(support_values, masses, level):
    cumulative = jnp.cumsum(masses)
    lower_target = (K_UNIT_TOTAL - level) * K_HALF
    upper_target = (K_UNIT_TOTAL + level) * K_HALF
    last_index = len(support_values) - 1
    if jnp.any(cumulative >= lower_target):
        lower_index = int(jnp.argmax(cumulative >= lower_target))
    else:
        lower_index = last_index
    if jnp.any(cumulative >= upper_target):
        upper_index = int(jnp.argmax(cumulative >= upper_target))
    else:
        upper_index = last_index
    lower = float(support_values[min(lower_index, upper_index)])
    upper = float(support_values[max(lower_index, upper_index)])
    return lower, upper


# CEP:ID: CS-295
# CEP:WHAT: The posterior credible-interval empirical coverage diagnostic: the value is the fraction of true values covered by each posterior row's central credible interval at the declared level, and the status is pass exactly when that empirical fraction is within the declared tolerance of the nominal level; a posterior row whose cumulative mass never reaches the interval targets reports UNSUPPORTED (its interval is clamped to the last support value and the empirical coverage is undefined on it).
# CEP:WHY: design.md section 65.2 requires posterior coverage diagnostics and section 44 lists coverage as the calibration diagnostic of interval statements; comparing the empirical fraction against the nominal level is the direct numerical counterpart of the Lean credibleRegionJointCoverage guarantee (coverage at least the nominal level under the prior-predictive joint), and deviations in either direction are reported with the same prominence; a row that violates the normalized-row contract gets the design.md 65.6 UNSUPPORTED status so the clamped degenerate interval is never silently counted as coverage.
# CEP:STATUS: complete
# CEP:FAILURE: an empirical coverage outside the tolerance band of the nominal level fails; a dataset list of length zero reports UNSUPPORTED; a posterior row whose cumulative mass never reaches the interval targets reports UNSUPPORTED with the clamped interval named in the interpretation.
# CEP:ASSUMES: aligned support, posterior rows, and true values on the support; the level contract of central_credible_interval.
# CEP:COST: one interval construction, one reachability check, and one comparison per dataset.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_coverage_of_exact_interval and tests/test_diagnostics.py::test_central_interval_unreachable_targets_clamp.
# CEP:SECURITY: no untrusted input.
def coverage_diagnostic(support_values, posterior_rows, true_values, level, tolerance):
    if len(posterior_rows) == 0:
        return DiagnosticResult(
            status=K_STATUS_UNSUPPORTED,
            value=float("nan"),
            reference=tolerance,
            interpretation="empirical coverage is undefined for an empty dataset list",
        )
    upper_target = (K_UNIT_TOTAL + level) * K_HALF
    for row in posterior_rows:
        if not jnp.any(jnp.cumsum(row) >= upper_target):
            return DiagnosticResult(
                status=K_STATUS_UNSUPPORTED,
                value=float("nan"),
                reference=tolerance,
                interpretation=(
                    "a posterior row's cumulative mass never reaches the "
                    "interval targets; its credible interval is clamped to "
                    "the last support value and the empirical coverage is "
                    "undefined"
                ),
            )
    covered = 0
    for row, truth in zip(posterior_rows, true_values):
        lower, upper = central_credible_interval(support_values, row, level)
        if lower <= truth <= upper:
            covered += 1
    empirical = covered / len(posterior_rows)
    deviation = abs(empirical - level)
    if deviation <= tolerance:
        return DiagnosticResult(
            status=K_STATUS_PASS,
            value=empirical,
            reference=level,
            interpretation="empirical coverage matches the nominal level within tolerance",
        )
    return DiagnosticResult(
        status=K_STATUS_FAIL,
        value=empirical,
        reference=level,
        interpretation="empirical coverage deviates from the nominal level",
    )
