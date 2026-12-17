/- CEP:FILE: formal/PrnCore/Complexity/Word.lean
CEP:WHAT: The binary-word foundation of the P versus NP campaign (plan.md sections 3.1 and 7.1): the binary alphabet symbol type, the binary word type as a finite list of symbols, the word length, the empty word, word concatenation with its length law, the witness word of every length, and the bounded enumeration of all words of a given length as the finite input space of the worst-case time definitions.
CEP:WHY: plan.md section 3.1 fixes inputs as finite binary strings with the input length being the number of bits, and section 7.1 requires the formalization of finite alphabets and binary strings before any machine semantics; defining the word layer first, with no machine dependency, keeps every later complexity definition anchored to one explicit input representation, and the all-words enumeration supports the worst-case time bounds of the complexity layer exactly as plan.md section 3.1 defines them (the maximum over all binary inputs of length n).
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is a full proof; a failing check here is a build failure. The empty-word conventions are total functions with no failure path.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); no Mathlib and no other PrnCore module. The blank symbol is false, the campaign's sole alphabet convention over the binary alphabet of plan.md section 3.1, declared here and inherited by every later machine definition; every word is a finite list, so the all-words list of length n is finite by construction and no infinite object is used.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/Complexity/Word.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Complexity/Word.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; only Lean's own logical foundation through core lemmas.
CEP:FV-REFINEMENT: none; the Lean development is the artifact itself, with no extracted or hand written executable counterpart to refine.
-/

/- Section 1: the binary alphabet and the binary word (plan.md sections 3.1 and 7.1). -/

-- CEP:WHAT: The binary alphabet symbol: one bit, with false as the blank symbol of the plan.md section 3.1 binary alphabet.
-- CEP:WHY: plan.md section 3.1 fixes finite binary strings as the input representation, so the alphabet is Bool with the blank convention false stated once here for every later machine definition to inherit.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a type abbreviation.
-- CEP:ASSUMES: Bool of Lean 4 core with the usual decidable equality.
-- CEP:COST: constant.
-- CEP:EVIDENCE: lake build PrnCore in CI.
-- CEP:SECURITY: no untrusted input.
abbrev CmpSymm := Bool

-- CEP:WHAT: The binary word: a finite list of binary symbols, the input object of the whole campaign; its length is the number of input bits of plan.md section 3.1.
-- CEP:WHY: plan.md section 3.1 requires a finite binary representation with input length as the bit count; the list form makes both finiteness and the length convention immediate, and it is the representation every later definition (machine tapes, verifiers, reductions, SAT encodings) consumes.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a type.
-- CEP:ASSUMES: List of Lean 4 core.
-- CEP:COST: constant.
-- CEP:EVIDENCE: lake build PrnCore in CI.
-- CEP:SECURITY: no untrusted input.
abbrev CmpWord := List CmpSymm

-- CEP:WHAT: The word length: the number of symbols of the word, the input length n of the complexity definitions.
-- CEP:WHY: plan.md section 3.1 defines the worst-case time at length n as the maximum over all inputs of exactly n bits, so the length function is the single anchor of every size bound; giving it a campaign name keeps later statements free of representation detail.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.length of Lean 4 core.
-- CEP:COST: linear in the word length.
-- CEP:EVIDENCE: theorem cmpWordLengthAppend.
-- CEP:SECURITY: no untrusted input.
def cmpWordLength (x : CmpWord) : Nat := x.length

-- CEP:WHAT: The empty word: the word of length zero.
-- CEP:WHY: The empty word is the length-zero boundary case of the worst-case maxima and the small-input edge of the polynomial convention c times (n plus one) to the k of plan.md section 3.1; naming it keeps the boundary explicit where it is used.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the empty list.
-- CEP:COST: constant.
-- CEP:EVIDENCE: theorem cmpWordLengthEmpty.
-- CEP:SECURITY: no untrusted input.
def cmpWordEmpty : CmpWord := []

/- Section 2: concatenation and the length laws. -/

-- CEP:WHAT: Word concatenation: the list append of the two words.
-- CEP:WHY: Concatenation composes inputs and reduction outputs (plan.md section 4.1 reductions compose, and section 3.3 pair encodings concatenate); defining it over the list append reuses the core append and its laws.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.append of Lean 4 core.
-- CEP:COST: linear in the first word's length.
-- CEP:EVIDENCE: theorem cmpWordLengthAppend.
-- CEP:SECURITY: no untrusted input.
def cmpWordAppend (x y : CmpWord) : CmpWord := x ++ y

-- CEP:WHAT: The length law of concatenation: the length of the concatenation is the sum of the two lengths.
-- CEP:WHY: Every polynomial size analysis of composed encodings (plan.md sections 3.3 and 4.1) consumes this law; stating it as a theorem over the campaign names keeps the later poly-bound proofs short.
-- CEP:STATUS: complete
-- CEP:FAILURE: a failing proof is a build failure.
-- CEP:ASSUMES: List.length_append of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpWordLengthAppend (x y : CmpWord) :
    cmpWordLength (cmpWordAppend x y) = cmpWordLength x + cmpWordLength y := by
  exact List.length_append

-- CEP:WHAT: The length of the empty word is zero.
-- CEP:WHY: The length-zero boundary of the worst-case maxima and of the (n plus one) convention is used by later poly-bound lemmas; the fact is one reflexivity step stated once.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpWordLengthEmpty : cmpWordLength cmpWordEmpty = 0 := rfl

-- CEP:WHAT: Word concatenation with the empty word: the empty word is a right identity.
-- CEP:WHY: Encoding constructions that suffix separators reduce to this identity; stating it once avoids re-deriving the core append lemma in every later proof.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.append_nil of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpWordAppendEmptyRight (x : CmpWord) : cmpWordAppend x cmpWordEmpty = x := by
  exact List.append_nil x

-- CEP:WHAT: Word concatenation with the empty word: the empty word is a left identity.
-- CEP:WHY: Encoding constructions that prefix separators reduce to this identity; the two directions are separate theorems so each later use cites exactly the law it needs.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.nil_append of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpWordAppendEmptyLeft (x : CmpWord) : cmpWordAppend cmpWordEmpty x = x := by
  exact List.nil_append x

/- Section 3: words of every length (the input space of the worst-case time). -/

-- CEP:WHAT: The witness word of a given length: the all-blank word of exactly n symbols.
-- CEP:WHY: The worst-case maxima of plan.md section 3.1 range over all words of length n, so the space is never empty; the witness word is the one-line proof of that fact.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.replicate of Lean 4 core.
-- CEP:COST: linear in n.
-- CEP:EVIDENCE: theorem cmpWordOfLengthLength.
-- CEP:SECURITY: no untrusted input.
def cmpWordOfLength (n : Nat) : CmpWord := List.replicate n false

-- CEP:WHAT: The witness word has exactly the requested length.
-- CEP:WHY: The existence of a word of every length is the precondition of every worst-case maximum over length-n inputs; the length law of the replicate is the whole proof.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.length_replicate of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpWordOfLengthLength (n : Nat) : cmpWordLength (cmpWordOfLength n) = n :=
  List.length_replicate

-- CEP:WHAT: The all-words enumeration of a given length: every binary word of length n, in list form, built by the symbol extension recursion.
-- CEP:WHY: plan.md section 3.1 defines the worst-case time at length n as the maximum transition count over all binary inputs of length n; a finite list of exactly those inputs makes that maximum a bounded finite maximum in the complexity layer instead of an unbounded quantifier, and keeps the formal semantics total as plan.md section 7.2 requires.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the recursion is structural in n; the enumeration is a list, so it is finite by construction.
-- CEP:COST: exponential in n (two to the n entries); a proof-level object only, never executed at the sizes where that matters.
-- CEP:EVIDENCE: theorems cmpAllWordsLengthComplete and cmpAllWordsMem.
-- CEP:SECURITY: no untrusted input.
def cmpAllWords : Nat → List CmpWord
  | 0 => [cmpWordEmpty]
  | n + 1 =>
      (cmpAllWords n).flatMap (fun x => [false :: x, true :: x])

-- CEP:WHAT: Soundness of the all-words enumeration: every entry of the enumeration has the declared length.
-- CEP:WHY: The worst-case maximum over the enumeration must not silently range over words of other lengths; soundness closes the enumeration to at most the length-n inputs of plan.md section 3.1.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.mem_flatMap, List.mem_singleton, and List.mem_cons of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpAllWordsMem (n : Nat) (x : CmpWord)
    (h : x ∈ cmpAllWords n) : cmpWordLength x = n := by
  induction n generalizing x with
  | zero =>
      obtain hx : x = cmpWordEmpty := List.mem_singleton.mp h
      rw [hx, cmpWordLengthEmpty]
  | succ n ih =>
      simp only [cmpAllWords] at h
      rw [List.mem_flatMap] at h
      obtain ⟨y, hy, hx⟩ := h
      have hylen : cmpWordLength y = n := ih y hy
      have hcase : x = false :: y ∨ x = true :: y := by
        cases hx with
        | head _ => exact Or.inl rfl
        | tail _ hx' =>
            cases hx' with
            | head _ => exact Or.inr rfl
            | tail _ hbad => cases hbad
      rcases hcase with hx' | hx'
      · rw [hx', show cmpWordLength (false :: y) = cmpWordLength y + 1 from rfl, hylen]
      · rw [hx', show cmpWordLength (true :: y) = cmpWordLength y + 1 from rfl, hylen]

-- CEP:WHAT: Completeness of the all-words enumeration: every word of length n is an entry of the enumeration.
-- CEP:WHY: The worst-case maximum over the enumeration covers every input of the declared length only if this completeness holds; together with cmpAllWordsMem the enumeration is exactly the length-n input space of plan.md section 3.1, and the proof is the structural induction that unfolds one symbol of the word at a time.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.mem_flatMap and List.mem_cons of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpAllWordsLengthComplete (n : Nat) (x : CmpWord)
    (h : cmpWordLength x = n) : x ∈ cmpAllWords n := by
  induction n generalizing x with
  | zero =>
      cases x with
      | nil => exact List.mem_singleton.mpr rfl
      | cons b rest =>
          have hbad : rest.length + 1 = 0 := h
          omega
  | succ n ih =>
      cases x with
      | nil =>
          have hbad : (0 : Nat) = n + 1 := h
          omega
      | cons b rest =>
          have hrest : cmpWordLength rest = n := Nat.succ.inj h
          simp only [cmpAllWords]
          rw [List.mem_flatMap]
          refine ⟨rest, ih rest hrest, ?_⟩
          cases b with
          | false => exact List.mem_cons_self
          | true => exact List.mem_cons_of_mem _ List.mem_cons_self
