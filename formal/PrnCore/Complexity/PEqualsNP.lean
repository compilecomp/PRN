/- CEP:FILE: formal/PrnCore/Complexity/PEqualsNP.lean
CEP:WHAT: The class relating theorems of the P versus NP campaign (plan.md sections 3.1, 3.2, and 14): the P subset NP inclusion (every deterministic polynomial time language is a nondeterministic polynomial time language, witnessed by the deterministic machine read through cmpOfDet and closed by the deterministic to nondeterministic acceptance bridge, the campaign's first machine checked class relation) and the separation problem statement cmpPDiffersNP (a language in NP that is not in P, the formal shape of plan.md section 1's second terminal outcome; the first terminal outcome's shape, cmpPEqualsNP, is stated in PrnCore.Complexity.Time).
CEP:WHY: plan.md section 14 orders the immediate execution as defining P and NP over the canonical machine model before any relation between them, and the first relation provable without a simulation construction is the deterministic-as-single-branch inclusion; machine-checking it closes the wave's foundation (the classes of Time.lean are nonempty-related by a kernel-checked inclusion rather than only by definition), and the separation statement records the campaign's P differs NP terminal outcome as a formal proposition over the same classes, so both directions of the campaign question now have exact formal shapes.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is a full proof; a failing check here is a build failure.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); imports PrnCore.Complexity.Time for the classes and the problem statement and PrnCore.Complexity.NTIME for the acceptance bridge (cmpOfDetVerdictIff) and the initial-configuration equality (cmpOfDetAcceptsFromDet). The inclusion consumes the deterministic machine itself as the nondeterministic witness through cmpOfDet, so no simulation theorem and no halting assumption is needed: nondeterministic acceptance is the existential branch search and the deterministic machine is the single-branch case.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/Complexity/PEqualsNP.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Complexity/PEqualsNP.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; only Lean's own logical foundation through core lemmas.
-/

import PrnCore.Complexity.Time
import PrnCore.Complexity.NTIME

/- Section 1: the inclusion theorem (plan.md section 14, step 7). -/

-- CEP:WHAT: The P subset NP inclusion: every language in P is in NP, witnessed by the deterministic machine of the P membership read through cmpOfDet.
-- CEP:WHY: plan.md section 14 orders the class definitions before the first class relation, and the single-branch reading of a deterministic machine is the inclusion that needs no simulation construction: the nondeterministic acceptance of cmpOfDet m is the same fueled verdict as the deterministic verdict by the bridge theorem cmpOfDetVerdictIff, and the two initial configurations agree by cmpOfDetAcceptsFromDet, so the acceptance-exactly-L law transports unchanged; this is the wave's first machine-checked statement connecting the two classes of the campaign question.
-- CEP:STATUS: complete
-- CEP:FAILURE: the proof fails if the bridge ever distinguishes the single-branch machine from the deterministic machine, which is the point: the inclusion is exactly the bridge.
-- CEP:ASSUMES: cmpOfDetVerdictIff and cmpOfDetAcceptsFromDet of PrnCore.Complexity.NTIME; the classes of PrnCore.Complexity.Time.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpPSubsetNP (L : CmpWord → Prop) (h : cmpInP L) : cmpInNP L := by
  obtain ⟨c, k, htime⟩ := h
  obtain ⟨m, _hhalts, hiff⟩ := htime
  refine ⟨c, k, cmpOfDet m, fun x => ?_⟩
  have hbridge : cmpNAcceptsFrom (cmpOfDet m) (c * (cmpWordLength x + 1) ^ k)
      (cmpInitialConfig m x) = true ↔
      cmpDetVerdict m (c * (cmpWordLength x + 1) ^ k) (cmpInitialConfig m x) = some true :=
    cmpOfDetVerdictIff m (c * (cmpWordLength x + 1) ^ k) (cmpInitialConfig m x)
  rw [cmpOfDetAcceptsFromDet m (c * (cmpWordLength x + 1) ^ k) x]
  constructor
  · intro hacc
    exact (hiff x).mp (hbridge.mp hacc)
  · intro hmem
    exact hbridge.mpr ((hiff x).mpr hmem)

/- Section 2: the separation problem statement (plan.md section 1, terminal outcome two). -/

-- CEP:WHAT: The P differs NP proposition: there exists a language in NP that is not in P.
-- CEP:WHY: plan.md section 1 fixes the two terminal outcomes of the campaign (P equals NP, and P differs from NP), and cmpPEqualsNP of PrnCore.Complexity.Time already states the first over the campaign's classes; this definition states the second as the separating-language existence over the same classes, so the campaign record can cite both terminal shapes by exact formal names while both remain open mathematics; by the inclusion theorem above the proposition is consistent with the classes' definitions (a separating language must be in NP but outside P, never the reverse).
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a proposition definition, no obligation.
-- CEP:ASSUMES: cmpInNP and cmpInP of PrnCore.Complexity.Time; cmpPSubsetNP above keeps the statement's nonemptiness conditions honest.
-- CEP:COST: constant.
-- CEP:EVIDENCE: theorem cmpPSubsetNP.
-- CEP:SECURITY: no untrusted input.
def cmpPDiffersNP : Prop :=
  ∃ L : CmpWord → Prop, cmpInNP L ∧ ¬ cmpInP L
