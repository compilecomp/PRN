# CEP:FILE: docs/waivers/causal_hidden_variables.md
# CEP:WHAT: The scope record for the hidden-variable causal models capability of design.md section 67.2: v0.6 implements fully observed structural causal models where every variable of the causal system is an enumerated endogenous variable, while latent-variable marginal joints and identification from observed marginals are deferred to a later version with the design target intact.
# CEP:WHY: The documentation standard (doc standard.md section 9) requires technical statements to be verifiable and gaps to be recorded rather than glossed; design.md section 67.2 lists hidden-variable causal models as a required capability, and this record makes the v0.6 scope decision explicit and auditable so the capability is never presented as covered when it is deferred.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; a document.
# CEP:ASSUMES: The design target of design.md section 67.2 is authoritative and unchanged; only the implementation schedule is recorded here.
# CEP:COST: offline document.
# CEP:EVIDENCE: prn_core/causal/scm.py implements the fully observed Scm whose variables tuple enumerates every variable of the causal system (scope statement in its file-header CEP:ASSUMES); formal/PrnCore/Causal/SCM.lean and formal/PrnCore/Causal/Identification.lean state their theorems over fully enumerated finite models; tests/test_causal.py pins the fully observed kernels.
# CEP:SECURITY: no untrusted input.

# Causal Hidden-Variable Scope Record

## What v0.6 implements

The causal subsystem implements fully observed structural causal models exactly as
design.md section 67.3 defines them: the `Scm` of `prn_core/causal/scm.py` holds one
tuple of causally ordered endogenous variables, and every variable of the causal
system appears in that tuple, so the induced joint is computed by full enumeration
over the observed variables with no hidden remainder. On that representation the
subsystem delivers the level 1 conditional, the level 2 interventional distribution
by graph surgery, the level 3 counterfactual by abduction, action, and prediction,
backdoor adjustment with stated conditions, Manski-style bounds with a containment
self-audit, and greedy discovery, all over exact rational arithmetic with Lean
counterparts in `formal/PrnCore/Causal/SCM.lean` and
`formal/PrnCore/Causal/Identification.lean` stated over fully enumerated finite
models.

## What is deferred

Two pieces of the hidden-variable capability are deferred beyond v0.6:

1. Latent-variable marginal joints: a structural causal model that declares
   unobserved (latent) variables, whose induced joint over the observed variables is
   the marginal obtained by summing the latents out. The v0.6 `Scm` has no
   observed/unobserved distinction, and no marginalization kernel over latents
   exists.
2. Identification from observed marginals: deciding whether a causal effect over
   the observed variables is identified when the causal system contains latents, for
   example by latent projection or an equivalent finite criterion, and returning the
   adjusted estimate, sound bounds, or the UNSUPPORTED refusal from that decision.

Queries that need these pieces are outside the v0.6 subsystem's scope: a caller
cannot declare a latent variable, and every identification decision in v0.6 is
taken over the fully observed enumeration.

## Why the design target stays intact

design.md section 67.2 continues to list hidden-variable causal models as a required
capability; this record changes no design text and weakens no target. The deferral is
a schedule decision recorded here for review. When the capability lands it must
extend `Scm` with an observed/unobserved distinction, add the latent marginalization
kernel with its own CEP:ID, registry entry, and dual-tier documentation, and state
the corresponding theorems over latent models in the Lean tree before the capability
may be reported as covered.

## Consistency rule

Any future edit that introduces latent variables must keep the fully observed path
over exact `Fraction` arithmetic unchanged, must record the marginalization and
identification kernels with their own CEP:IDs and Lean counterparts, and must close
this record by adding the delivered version to the revision history below. The
design target itself must not be edited to match the implementation schedule.

## Revision history

| Version | Description |
| --- | --- |
| 1.0 | Initial scope record for the v0.6 wave: fully observed SCMs implemented, latent-variable marginal joints and identification from observed marginals deferred. |
