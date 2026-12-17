# CEP:FILE: docs/waivers/sbc_rank_uniformity_scope.md
# CEP:WHAT: The scope record for the design.md section 65.5 SBC rank-uniformity target: the Lean sbcRankUniform theorem covers the single-draw rank-mass form (the rank-zero and rank-one masses of one exact posterior draw, both exactly the fair half), and the general-L extension (uniformity of the rank of L posterior draws over its larger support) is a recorded design deviation, not a silent scope cut.
# CEP:WHY: The documentation standard (doc standard.md section 9) requires technical statements to be verifiable and scope decisions to be recorded; the FV rules forbid presenting unproved claims as established facts; this record documents the L equals one scope decision so reviewers can audit the gap between the design target and the proved theorem.
# CEP:CLASS: FV-2
# CEP:STATUS: complete
# CEP:FAILURE: none; a document.
# CEP:ASSUMES: design.md section 65.5's uniformity requirement is authoritative as the design target; only the proved scope is recorded here.
# CEP:COST: offline document.
# CEP:EVIDENCE: The Lean theorem sbcRankUniform (formal/PrnCore/Diagnostics/SBC.lean, closed by kernel-checked proof with zero unproven obligations) proving both single-draw rank masses equal the fair half under the positive-evidence hypothesis; the JAX counterpart sbc_rank_masses of prn_core/diagnostics/sbc.py and tests/test_diagnostics.py::test_sbc_uniformity_exact_posterior pinning both masses at the fair half numerically.
# CEP:SECURITY: no untrusted input.

# SBC Rank Uniformity Scope Record

## What is recorded

design.md section 65.5 requires the SBC rank statistic of an exact posterior to be
uniformly distributed over its support on finite discrete models. The design's rank
statistic is defined for an arbitrary list of `L` posterior draws, whose rank support
carries `L + 1` values on a discrete parameter support.

The Lean formalization proves, in `formal/PrnCore/Diagnostics/SBC.lean`:

- `sbcRankZeroOneEqual`: the rank-zero and rank-one masses are equal.
- `sbcRankZeroOneSum`: the two rank masses sum to one (positive evidence assumed).
- `sbcRankUniform`: both single-draw rank masses equal exactly the fair half
  `sbcFairCoinHalf`.

That is uniformity of the single-draw rank-mass form: the `L = 1` case of the design
target, where the rank support carries exactly two values. The general-L extension
(uniformity of the rank of `L > 1` posterior draws over its `L + 1`-value support) is
not proved in this repository and is not claimed anywhere; it is a recorded design
deviation, not a silent scope cut.

## How the scope decision is enforced

- The theorem statement itself never mentions the multi-draw rank; the file header's
  `CEP:FAILURE` block states the single-draw rank-mass scope explicitly and points to
  this record.
- The JAX counterpart `sbc_rank_masses` of `prn_core/diagnostics/sbc.py` computes
  the single-draw rank masses by declaration, matching the proved statement, and the
  file's `CEP:FAILURE` notes the single posterior draw by declaration.
- The numerical regression `tests/test_diagnostics.py::test_sbc_uniformity_exact_posterior`
  pins both single-draw masses at the fair half on the conjugate grid fixture.

## Consistency rule

Any future edit that claims the general-L uniformity must first prove it in Lean
(extend `formal/PrnCore/Diagnostics/SBC.lean` beyond the single-draw rank masses),
then update this record and the file header to remove the deviation. The theorem
`sbcRankUniform` itself stays as-is until that proof lands.

## Revision history

| Version | Description |
| --- | --- |
| 1.0 | Initial scope record for the L equals one uniformity scope. |
