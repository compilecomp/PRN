/- CEP:FILE: formal/PrnCore/Complexity/Machine.lean
CEP:WHAT: The machine model of the P versus NP campaign (plan.md sections 3.1, 3.2, and 7.1): the binary tape with its blank convention and the write-and-move step (left, right, stay) at both tape boundaries, the multi-tape configuration, the deterministic machine as an explicit finite-control record with a total transition function into state plus per-tape write-and-move actions, the deterministic single-step function halting at the accept and reject states and at the malformed-machine convention (an action list of the wrong length halts without verdict, recorded here as the one documented totality guard), the initial configuration placing the input on the first tape and blanks on the remaining tapes, the nondeterministic machine with its branch-list transition function, the nondeterministic single-step function returning the full branch list, and the deterministic-to-nondeterministic conversion wrapping one machine's transition into a singleton branch set.
CEP:WHY: plan.md section 3.1 fixes deterministic multi-tape Turing machines as the canonical model with explicit machine descriptions, transition functions, and configurations, section 3.2 fixes nondeterministic multi-tape machines with existential acceptance over valid computation branches, and section 7.1 requires machine descriptions, transition relations, configurations, and step semantics before any resource accounting; the functional step form (deterministic by construction, total on all inputs, halting only at the two named states) gives every later definition one explicit execution semantics with no hidden cases, and the conversion here is the exact object the P subset NP theorem of the campaign consumes.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every lemma is a full proof; a failing check here is a build failure. The step functions are total: at the accept and reject states they halt, and a transition branch whose action list does not match the configuration's tape count contributes no branch (the deterministic step yields none and the nondeterministic step the empty branch list when no branch matches), the documented malformed-machine convention, never a partial function and never an implicit branch.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); imports PrnCore.Complexity.Word for the binary word and symbol. The blank symbol is false as fixed in Word.lean; the tape is the three-list form (left reversed, head, right) with the left boundary convention that moving left of the leftmost visited cell exposes a fresh blank and moving right of the rightmost visited cell exposes a fresh blank, the fresh-blank boundary convention declared here for the standard infinite-blank tape of the canonical model of plan.md section 3.1; the input tape is the first tape and the initial state is the machine's declared start state; accept and reject are named states and a machine halts exactly there.
CEP:COST: compile-time only; one transition lookup plus per-tape stepping linear in the tape count per deterministic step, additionally linear in the branch count per nondeterministic step.
CEP:EVIDENCE: lake env lean PrnCore/Complexity/Machine.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Complexity/Machine.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; only Lean's own logical foundation through core lemmas.
CEP:FV-REFINEMENT: none; the Lean development is the artifact itself, with no extracted or hand written executable counterpart to refine.
-/

import PrnCore.Complexity.Word

/- Section 1: tapes and the write-and-move step (plan.md section 3.1). -/

-- CEP:WHAT: The head direction of a transition: move one cell left, move one cell right, or stay.
-- CEP:WHY: plan.md section 3.1 requires explicit transition functions with explicit moves; the three-direction enumeration is the standard multi-tape convention (the tape-count convention is the campaign's declaration) and the match form makes every later case analysis exhaustive by construction.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; an enumeration.
-- CEP:ASSUMES: none.
-- CEP:COST: constant.
-- CEP:EVIDENCE: cmpTapeStep below.
-- CEP:SECURITY: no untrusted input.
inductive CmpDir where
  | left
  | right
  | stay

-- CEP:WHAT: The binary tape: the cells left of the head in reversed order, the symbol under the head, and the cells right of the head in order.
-- CEP:WHY: plan.md section 3.1 requires explicit machine configurations; the three-list form makes the head position total (there is always a symbol under the head), the two boundary moves total (a fresh blank appears), and every tape operation one structural match, so the machine semantics never has a partial case.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a structure.
-- CEP:ASSUMES: the blank symbol false of Word.lean fills the fresh cells of the two boundary moves.
-- CEP:COST: constant per access.
-- CEP:EVIDENCE: cmpTapeStep below.
-- CEP:SECURITY: no untrusted input.
structure CmpTape where
  left : List CmpSymm
  head : CmpSymm
  right : List CmpSymm

-- CEP:WHAT: The write-and-move step of one tape: write the symbol under the head, then move the head, with the two boundary conventions that moving left of the leftmost visited cell and moving right of the rightmost visited cell both expose a fresh blank.
-- CEP:WHY: plan.md section 3.1 requires an explicit transition semantics for the tape; the combined write-then-move is the standard multi-tape transition content, and the fresh-blank boundary conventions keep the step total so no run can ever reach an undefined configuration.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; total on all tapes and directions.
-- CEP:ASSUMES: the blank symbol false; the left list is reversed, so its head is the cell adjacent on the left.
-- CEP:COST: constant per step.
-- CEP:EVIDENCE: theorems cmpTapeStepStay, cmpTapeStepLeftNonempty, cmpTapeStepLeftEmpty, cmpTapeStepRightNonempty, and cmpTapeStepRightEmpty of PrnCore.Complexity.Run.
-- CEP:SECURITY: no untrusted input.
def cmpTapeStep (w : CmpSymm) (d : CmpDir) (t : CmpTape) : CmpTape :=
  match d with
  | CmpDir.stay => { t with head := w }
  | CmpDir.left =>
      match t.left with
      | a :: rest => { left := rest, head := a, right := w :: t.right }
      | [] => { left := [], head := false, right := w :: t.right }
  | CmpDir.right =>
      match t.right with
      | a :: rest => { left := w :: t.left, head := a, right := rest }
      | [] => { left := w :: t.left, head := false, right := [] }

/- Section 2: configurations and machines (plan.md sections 3.1 and 7.1). -/

-- CEP:WHAT: The machine configuration: the control state and the tape list.
-- CEP:WHY: plan.md section 7.1 requires explicit machine configurations before step semantics; the state plus tape list is the complete multi-tape configuration, and the tape list keeps the machine's arity a field of the machine record rather than the configuration type.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a structure.
-- CEP:ASSUMES: none.
-- CEP:COST: constant per access.
-- CEP:EVIDENCE: cmpStep below.
-- CEP:SECURITY: no untrusted input.
structure CmpConfig where
  state : Nat
  tapes : List CmpTape

-- CEP:WHAT: The deterministic machine record: the start, accept, and reject states, the total tape count, and the total transition function from state and head symbols to the next state and the per-tape write-and-move actions.
-- CEP:WHY: plan.md sections 3.1 and 7.1 require explicit machine descriptions and transition functions; the record form makes the description a first-class value the class definitions quantify over, the named accept and reject states make halting explicit, and the total transition function makes the single-step function deterministic by construction so no separate determinism obligation exists.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a structure.
-- CEP:ASSUMES: the transition function is total by construction of being a function; the action list length is checked against the configuration's tape count at every step, so a machine whose transition produces a wrong-length action list halts (the documented malformed-machine convention) rather than crashing.
-- CEP:COST: constant per record; the transition is a function value.
-- CEP:EVIDENCE: cmpStep below.
-- CEP:SECURITY: no untrusted input.
structure CmpMachine where
  startState : Nat
  acceptState : Nat
  rejectState : Nat
  tapeCount : Nat
  trans : Nat → List CmpSymm → Nat × List (CmpSymm × CmpDir)

-- CEP:WHAT: The halting predicate: the configuration's state is the accept state or the reject state.
-- CEP:WHY: plan.md section 7.1 requires halting, acceptance, rejection, and nontermination to be explicit; naming the halted configurations is the first of those four, the step functions restate the same disjunction inline (the Prop abbreviation carries no Decidable instance), and the cmpStepHalted theorem below connects the two statements.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: two comparisons.
-- CEP:EVIDENCE: cmpStepHalted below.
-- CEP:SECURITY: no untrusted input.
def cmpHalted (m : CmpMachine) (c : CmpConfig) : Prop :=
  c.state = m.acceptState ∨ c.state = m.rejectState

-- CEP:WHAT: The per-tape action application: step every tape with its write-and-move action, pairing the action list and the tape list by position (the result length is the minimum of the two lengths, so a length mismatch truncates).
-- CEP:WHY: The single-step function must apply one action per tape; the structural pairing keeps the application total, truncating at the shorter list (the result length is the minimum of the two lengths), and the step functions' equality guards mean the truncation is never reached through them, so no partial pairing exists anywhere in the machine semantics.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; total on all inputs.
-- CEP:ASSUMES: the callers (cmpStep and cmpNStep) guard on equal lengths; the truncation is the defensive totality of this local helper, never reached through the guards and never a silent branch of the machine semantics.
-- CEP:COST: linear in the tape count.
-- CEP:EVIDENCE: cmpApplyActsLength of PrnCore.Complexity.Run.
-- CEP:SECURITY: no untrusted input.
def cmpApplyActs : List (CmpSymm × CmpDir) → List CmpTape → List CmpTape
  | (w, d) :: acts, t :: tapes => cmpTapeStep w d t :: cmpApplyActs acts tapes
  | _, _ => []

-- CEP:WHAT: The deterministic single step: none at the accept and reject states and none (the malformed halt) when the action-length guard fails; otherwise the transition applied to the head symbols.
-- CEP:WHY: plan.md sections 3.1 and 7.1 require single-step execution with halting, acceptance, rejection, and nontermination explicit; returning an option makes the halt the none value so the fueled verdict of Verdict.lean never silently treats a halt as a step, and the length guard documents the one malformed-machine convention instead of crashing (so none does not mean halted: it means no step).
-- CEP:STATUS: complete
-- CEP:FAILURE: none; total on all configurations.
-- CEP:ASSUMES: the accept and reject states are the only halting states; a wrong-length action list halts without verdict.
-- CEP:COST: one transition lookup plus linear tape stepping.
-- CEP:EVIDENCE: theorem cmpStepHalted; theorems cmpStepTapeCount and cmpStepDeterministic of PrnCore.Complexity.Run.
-- CEP:SECURITY: no untrusted input.
def cmpStep (m : CmpMachine) (c : CmpConfig) : Option CmpConfig :=
  if c.state = m.acceptState ∨ c.state = m.rejectState then none
  else
    let next := m.trans c.state (c.tapes.map (fun t => t.head))
    if next.2.length = c.tapes.length then
      some { state := next.1, tapes := cmpApplyActs next.2 c.tapes }
    else none

-- CEP:WHAT: A halted configuration steps to none.
-- CEP:WHY: plan.md section 7.1 requires halting to be explicit; this one-step fact is the base case of every halted-stability argument in the campaign and keeps the halting convention auditable at the step level.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpHalted as defined.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpStepHalted (m : CmpMachine) (c : CmpConfig) (h : cmpHalted m c) :
    cmpStep m c = none := by
  unfold cmpHalted at h
  simp only [cmpStep, h, reduceIte]

/- Section 3: the initial configuration (plan.md sections 3.1 and 7.1). -/

-- CEP:WHAT: The blank tape: all-blank three-list tape.
-- CEP:WHY: plan.md section 3.1 fixes the blank symbol convention, and the initial configuration places blank tapes on every tape beyond the input tape; the named constant keeps that convention one definition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the blank symbol false.
-- CEP:COST: constant.
-- CEP:EVIDENCE: cmpInitialConfig below.
-- CEP:SECURITY: no untrusted input.
def cmpBlankTape : CmpTape := { left := [], head := false, right := [] }

-- CEP:WHAT: The input tape of the initial configuration: the word with its first symbol under the head (a blank head for the empty word).
-- CEP:WHY: plan.md section 3.1 fixes the input as the word on the machine's first tape; the explicit match keeps the empty-word boundary (blank head, no cells) separate from the nonempty boundary (first symbol under the head, rest to the right), so the initial tape is total and unambiguous.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: constant.
-- CEP:EVIDENCE: cmpInitialConfig below.
-- CEP:SECURITY: no untrusted input.
def cmpInitialTape (x : CmpWord) : CmpTape :=
  match x with
  | [] => cmpBlankTape
  | b :: rest => { left := [], head := b, right := rest }

-- CEP:WHAT: The initial configuration of a deterministic machine on an input word: the start state, the input tape, and one blank tape per remaining tape slot.
-- CEP:WHY: plan.md sections 3.1 and 7.1 require input conventions and resource accounting anchored to one initial configuration; with tapeCount the total tape count, a machine declaring one tape starts with the input tape alone, and the truncated subtraction keeps the definition total for the zero-tape corner (the input tape is still placed, and a zero-tape machine whose transition returns the declared zero actions halts immediately under the length guard, so no run is ever undefined).
-- CEP:STATUS: complete
-- CEP:FAILURE: none; total on all machines and words.
-- CEP:ASSUMES: tapeCount is the total tape count, so the blank count is tapeCount minus one; the zero-tape corner is documented in the WHY and never produces an undefined configuration.
-- CEP:COST: linear in the tape count.
-- CEP:EVIDENCE: theorems cmpInitialTapeEmpty, cmpInitialTapeCons, cmpInitialConfigState, and cmpInitialConfigTapeCount of PrnCore.Complexity.Run.
-- CEP:SECURITY: no untrusted input.
def cmpInitialConfig (m : CmpMachine) (x : CmpWord) : CmpConfig :=
  { state := m.startState,
    tapes := cmpInitialTape x :: List.replicate (m.tapeCount - 1) cmpBlankTape }

/- Section 4: the nondeterministic machine (plan.md section 3.2). -/

-- CEP:WHAT: The nondeterministic machine record: the same named states and tape count as the deterministic record, with the transition function returning the full list of (state, actions) branches.
-- CEP:WHY: plan.md section 3.2 fixes nondeterministic multi-tape Turing machines as the canonical NP model with explicit machine descriptions; the branch-list transition keeps existential acceptance (at least one branch) separate from the behavior of any single simulated branch exactly as plan.md section 3.2 demands, and the shared field names make the deterministic conversion a record update with no semantic duplication.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a structure.
-- CEP:ASSUMES: the branch list is finite by construction; an empty branch list at a non-halted state halts all branches.
-- CEP:COST: constant per record.
-- CEP:EVIDENCE: cmpNStep below.
-- CEP:SECURITY: no untrusted input.
structure CmpNMachine where
  startState : Nat
  acceptState : Nat
  rejectState : Nat
  tapeCount : Nat
  trans : Nat → List CmpSymm → List (Nat × List (CmpSymm × CmpDir))

-- CEP:WHAT: The nondeterministic single step: the empty branch list exactly at the accept and reject states, otherwise every length-matching branch applied to the configuration, so a malformed action list contributes no branch.
-- CEP:WHY: plan.md section 3.2 requires the branch semantics explicit and existential; returning the full branch list (rather than one selected branch) is what lets the fueled acceptance of Verdict.lean state existential acceptance as a decidable search over the branch list, and the length filter documents the malformed-machine convention symmetrically to the deterministic guard.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; total on all configurations.
-- CEP:ASSUMES: the accept and reject states are the only halting states; a wrong-length action list yields no branch for that transition.
-- CEP:COST: one transition lookup plus linear branch and tape stepping.
-- CEP:EVIDENCE: theorem cmpOfDetStep of PrnCore.Complexity.NTIME.
-- CEP:SECURITY: no untrusted input.
def cmpNStep (m : CmpNMachine) (c : CmpConfig) : List CmpConfig :=
  if c.state = m.acceptState ∨ c.state = m.rejectState then []
  else
    (m.trans c.state (c.tapes.map (fun t => t.head)))
      |>.filter (fun b => b.2.length = c.tapes.length)
      |>.map (fun b => { state := b.1, tapes := cmpApplyActs b.2 c.tapes })

-- CEP:WHAT: The initial configuration of a nondeterministic machine on an input word: the same placement rule as the deterministic initial configuration (start state, input tape, one blank tape per remaining slot).
-- CEP:WHY: plan.md section 3.2 fixes the same input convention for the nondeterministic model; defining the placement once per record type keeps the two initial configurations structurally identical, which the deterministic-to-nondeterministic acceptance bridge of PrnCore.Complexity.NTIME consumes as the two configurations being pointwise equal.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; total on all machines and words.
-- CEP:ASSUMES: tapeCount is the total tape count, as in the deterministic record.
-- CEP:COST: linear in the tape count.
-- CEP:EVIDENCE: theorem cmpOfDetInitialConfig of PrnCore.Complexity.NTIME.
-- CEP:SECURITY: no untrusted input.
def cmpNInitialConfig (m : CmpNMachine) (x : CmpWord) : CmpConfig :=
  { state := m.startState,
    tapes := cmpInitialTape x :: List.replicate (m.tapeCount - 1) cmpBlankTape }

-- CEP:WHAT: The deterministic-to-nondeterministic conversion: the same machine with the transition wrapped into a singleton branch list.
-- CEP:WHY: plan.md section 3.2 defines NP over nondeterministic machines and the P subset NP inclusion is via the deterministic machine read as a one-branch-per-step nondeterministic machine; making the conversion an explicit record function (with the two initial configurations equal by construction) is what lets the inclusion theorem of PrnCore.Complexity.PEqualsNP be a single bridge application with no hidden simulation argument.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; total on all machines.
-- CEP:ASSUMES: the field names of the two records coincide by design, so the conversion changes only the transition's container.
-- CEP:COST: constant per record.
-- CEP:EVIDENCE: theorems cmpOfDetInitialConfig and cmpOfDetVerdictIff of PrnCore.Complexity.NTIME.
-- CEP:SECURITY: no untrusted input.
def cmpOfDet (m : CmpMachine) : CmpNMachine where
  startState := m.startState
  acceptState := m.acceptState
  rejectState := m.rejectState
  tapeCount := m.tapeCount
  trans := fun s hs => [m.trans s hs]
