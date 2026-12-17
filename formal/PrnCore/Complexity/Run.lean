/- CEP:FILE: formal/PrnCore/Complexity/Run.lean
CEP:WHAT: The deterministic execution micro laws of the P versus NP campaign over the machine model of Machine.lean: the five tape step boundary laws (the stay law rewrites only the head symbol; each move direction splits into the cell present law and the fresh blank boundary law), the action application length law, the step's tape count preservation, the step's determinism, and the initial configuration laws (the empty word starts on the blank tape, a nonempty word starts with its first symbol under the head, the initial state is the machine's start state, and the initial tape count is the declared tape count).
CEP:WHY: plan.md section 3.1 fixes deterministic multi tape Turing machines as the canonical model with explicit machine descriptions, transition functions, and configurations, section 7.1 requires machine descriptions, configurations, and single step execution to be formalized before any resource accounting, and section 7.2 requires the semantics to stay total and explicit so no bounded run is ever read as an unbounded halting computation. This module is the wave one run module of the campaign's formal roadmap: it proves the single step facts once, so later fuel, verdict, and class arguments can consume the execution laws established here instead of rederiving them per use (as of this wave no module imports Run: the fuel and class modules argue directly on cmpStep and cmpDetVerdict, and the laws stand as the campaign's auditable execution record).
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is a full proof; a failing check here is a build failure. Each move law carries its boundary shape as an explicit hypothesis on the neighbor list, so no law silently assumes a present cell or an empty side.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); imports PrnCore.Complexity.Machine for the machine model and PrnCore.Complexity.Word for the word names of the initial configuration laws. The tape conventions (the blank symbol false, the fresh blank at both boundaries, the reversed left list, the malformed machine halt of a wrong length action list) are fixed by Machine.lean and are used here, not restated.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/Complexity/Run.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Complexity/Run.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; only Lean's own logical foundation through core lemmas.
CEP:FV-REFINEMENT: none; the Lean development is the artifact itself, with no extracted or hand written executable counterpart to refine.
-/

import PrnCore.Complexity.Machine
import PrnCore.Complexity.Word

/- Section 1: the tape step boundary laws (plan.md sections 3.1 and 7.1). -/

-- CEP:WHAT: The stay law of the tape step: a stay transition rewrites the symbol under the head and leaves both tape sides unchanged.
-- CEP:WHY: The run layer consumes all three directions of cmpTapeStep as explicit equations; the stay case is the no move boundary of the move laws below and the base equation of every later step induction that must discharge the stay branch.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpTapeStep of PrnCore.Complexity.Machine as written.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpTapeStepStay (w : CmpSymm) (t : CmpTape) :
    cmpTapeStep w CmpDir.stay t = { t with head := w } := rfl

-- CEP:WHAT: The left law of the tape step at a present cell: the head moves onto the adjacent left cell, the written symbol is pushed onto the right side, and the consumed cell is dropped from the left side.
-- CEP:WHY: plan.md section 3.1 requires the transition semantics of the tape to be explicit; this is the stepping equation at a present left cell, and the structure of the left side is the explicit hypothesis that selects the branch, so the boundary shape is never silent.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the left list of Machine.lean is reversed, so its head is the cell adjacent on the left.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpTapeStepLeftNonempty (w : CmpSymm) (a : CmpSymm) (rest : List CmpSymm)
    (t : CmpTape) (hleft : t.left = a :: rest) :
    cmpTapeStep w CmpDir.left t = { left := rest, head := a, right := w :: t.right } := by
  simp only [cmpTapeStep, hleft]

-- CEP:WHAT: The left law of the tape step at the left boundary: with no cell to the left, the move exposes a fresh blank as the new head and pushes the written symbol onto the right side.
-- CEP:WHY: plan.md section 3.1 fixes the infinite blank tape convention; this law is the machine checked half of that convention for the left boundary, so no later run proof argues the boundary case informally.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the blank symbol false of PrnCore.Complexity.Word fills the fresh head cell.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpTapeStepLeftEmpty (w : CmpSymm) (t : CmpTape) (hleft : t.left = []) :
    cmpTapeStep w CmpDir.left t = { left := [], head := false, right := w :: t.right } := by
  simp only [cmpTapeStep, hleft]

-- CEP:WHAT: The right law of the tape step at a present cell: the head moves onto the adjacent right cell, the written symbol is pushed onto the left side, and the consumed cell is dropped from the right side.
-- CEP:WHY: The right direction is the mirror of the left direction and the second stepping equation of every later run induction; stating it with the structure of the right side as the explicit hypothesis keeps the two directions symmetric and the branch selection visible.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none beyond cmpTapeStep as written.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpTapeStepRightNonempty (w : CmpSymm) (a : CmpSymm) (rest : List CmpSymm)
    (t : CmpTape) (hright : t.right = a :: rest) :
    cmpTapeStep w CmpDir.right t = { left := w :: t.left, head := a, right := rest } := by
  simp only [cmpTapeStep, hright]

-- CEP:WHAT: The right law of the tape step at the right boundary: with no cell to the right, the move exposes a fresh blank as the new head and leaves the right side empty.
-- CEP:WHY: This law is the remaining half of the infinite blank tape convention of plan.md section 3.1; with the left boundary law above, both boundary cases are closed once for the whole campaign.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the blank symbol false of PrnCore.Complexity.Word fills the fresh head cell.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpTapeStepRightEmpty (w : CmpSymm) (t : CmpTape) (hright : t.right = []) :
    cmpTapeStep w CmpDir.right t = { left := w :: t.left, head := false, right := [] } := by
  simp only [cmpTapeStep, hright]

/- Section 2: the action application and the single step laws (plan.md sections 3.1 and 7.1). -/

-- CEP:WHAT: The length law of the per tape action application: an action list as long as the tape list steps one tape per action and produces exactly as many tapes as it consumed.
-- CEP:WHY: The step function accepts a transition only when the action list length equals the tape count, so this law is the machine checked content of that guard: the application preserves the tape count whenever the guard passes; the proof is the structural induction pairing the two lists.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpApplyActs of PrnCore.Complexity.Machine pairs the two lists by position and returns the empty list on a length mismatch, so the theorem hypothesis is exactly the guard condition of cmpStep.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem cmpStepTapeCount.
-- CEP:SECURITY: no untrusted input.
theorem cmpApplyActsLength (acts : List (CmpSymm × CmpDir)) (tapes : List CmpTape)
    (h : acts.length = tapes.length) :
    (cmpApplyActs acts tapes).length = tapes.length := by
  induction acts generalizing tapes with
  | nil =>
      cases tapes with
      | nil => rfl
      | cons _ ts =>
          have hbad : (0 : Nat) = ts.length + 1 := h
          omega
  | cons a acts' ih =>
      obtain ⟨w, d⟩ := a
      cases tapes with
      | nil =>
          have hbad : acts'.length + 1 = 0 := h
          omega
      | cons t ts =>
          have hlen : acts'.length + 1 = ts.length + 1 := h
          have ihlen : (cmpApplyActs acts' ts).length = ts.length :=
            ih ts (by omega)
          simp only [cmpApplyActs, List.length_cons]
          omega

-- CEP:WHAT: The tape count preservation of the single step: whenever the step of a configuration yields a successor configuration, the successor has exactly as many tapes as its predecessor.
-- CEP:WHY: plan.md section 3.1 fixes the multi tape machine with a fixed tape count per machine, so the run and fuel arguments of the later modules need the step to preserve that count; the proof splits the step into its halted branch (no successor exists) and its guard branch (the action application length law closes it).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpStep of PrnCore.Complexity.Machine with its halt branch and its length guard.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpStepTapeCount (m : CmpMachine) (c c' : CmpConfig) (h : cmpStep m c = some c') :
    c'.tapes.length = c.tapes.length := by
  simp only [cmpStep] at h
  split at h
  · exact absurd h (by simp)
  · split at h
    · rename_i hguard
      injection h with hc'
      subst hc'
      exact cmpApplyActsLength _ _ hguard
    · exact absurd h (by simp)

-- CEP:WHAT: The determinism law of the single step: a configuration that steps to two successor configurations steps to the same one twice.
-- CEP:WHY: plan.md section 3.1 fixes the deterministic machine as a total transition function, so determinism holds of the model by construction; stating it as a theorem records that guarantee once for every later run argument that needs a unique successor, and the one line transport through the option equality is the whole proof.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpStep of PrnCore.Complexity.Machine is a function, so two steps from one configuration agree.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpStepDeterministic (m : CmpMachine) (c c1 c2 : CmpConfig)
    (h1 : cmpStep m c = some c1) (h2 : cmpStep m c = some c2) : c1 = c2 :=
  Option.some.inj (h1.symm.trans h2)

/- Section 3: the initial configuration laws (plan.md sections 3.1 and 7.1). -/

-- CEP:WHAT: The initial tape of the empty word is the blank tape.
-- CEP:WHY: plan.md section 3.1 requires the input convention explicit; the empty word boundary of the initial tape is the length zero corner of every worst case argument, and this law closes it once as a definitional equality.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpWordEmpty and cmpBlankTape as defined in the imported modules.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpInitialTapeEmpty : cmpInitialTape cmpWordEmpty = cmpBlankTape := rfl

-- CEP:WHAT: The initial tape of a nonempty word: no cell to the left, the first symbol under the head, and the rest of the word to the right.
-- CEP:WHY: plan.md section 3.1 places the input word on the first tape with the head at its first symbol; the law is the definitional statement of that placement for the nonempty case and the companion of the empty word law above.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpInitialTapeCons (b : CmpSymm) (rest : List CmpSymm) :
    cmpInitialTape (b :: rest) = { left := [], head := b, right := rest } := rfl

-- CEP:WHAT: The initial configuration starts at the machine's declared start state.
-- CEP:WHY: plan.md section 7.1 requires the input conventions of the model explicit; the start state law anchors every fueled run to the same initial control state and is a definitional projection of the initial configuration record.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpInitialConfig of PrnCore.Complexity.Machine as written.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpInitialConfigState (m : CmpMachine) (x : CmpWord) :
    (cmpInitialConfig m x).state = m.startState := rfl

-- CEP:WHAT: The initial configuration carries exactly the machine's declared number of tapes: the input tape plus one blank tape per remaining slot.
-- CEP:WHY: plan.md section 3.1 fixes the machine's tape count as part of its description, and the resource accounting of the complexity layer counts the initial tapes of a run; the hypothesis that the machine declares at least one tape is exactly what makes the truncated blank count land on the declared total.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.replicate of Lean 4 core with its length law; the zero tape corner is excluded by the hypothesis.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpInitialConfigTapeCount (m : CmpMachine) (x : CmpWord) (h : 1 ≤ m.tapeCount) :
    (cmpInitialConfig m x).tapes.length = m.tapeCount := by
  simp only [cmpInitialConfig, List.length_cons, List.length_replicate]
  omega
