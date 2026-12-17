/- CEP:FILE: formal/PrnCore/Complexity/Encoding.lean
CEP:WHAT: The unambiguous pair encoding of the P versus NP campaign (plan.md sections 3.3 and 7.3), the campaign's declared convention of bit doubling with a true separator: each binary symbol encodes as a two symbol block that starts with false (false as [false, false], true as [false, true]), a word encodes as the concatenation of its blocks, and a pair of words encodes as the first word's blocks, then the single symbol block [true], then the second word's blocks. The module proves the word encoding cons law, the word encoding length law (twice the input length), the pair encoding length law (2|x| + 2|y| + 1), the structural block invariant of encoded words, the decoder that consumes two symbol blocks and stops at the separator with its two soundness lemmas, left cancellation for the campaign append, the unambiguity theorem cmpEncodePairInj (equal pair encodings imply equal component words), and the polynomial size analysis (the worst case bound function 2n + 2n + 1 is polynomially bounded in the c times (n plus 1) to the k convention, and every encoded pair length is bounded by the worst case bound at the maximum component length).
CEP:WHY: plan.md section 3.3 defines the verifier characterization of NP over the encoded pair (x, w) and requires the exact pairing and encoding convention to be specified, and plan.md section 7.3 requires the certificate and witness encodings and the pair encodings of the verifier layer; this module is that declared convention with its correctness. Bit doubling is the campaign's chosen convention because unambiguity is elementary and machine checkable: every block starts with false, so no encoded word contains the true separator at a block boundary, the single symbol [true] therefore splits a pair encoding exactly between the two components, and the decoder makes that split a left inverse. The length laws and the polynomial bound carry the encoded size analysis that every verifier running time bound of the later verifier layer consumes.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is a full proof; a failing check here is a build failure. The decoder returns none on malformed input (a block that starts with false but has no second symbol); that is an explicit total function with a failure value, never a hidden error path.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.Complexity.Word supplies the binary symbol type, the binary word, its length, and concatenation, and PrnCore.Complexity.Poly supplies the polynomial bound predicate. The encoding convention is the one declared in the header: bit doubling, false started two symbol blocks, and the single symbol true separator.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/Complexity/Encoding.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Complexity/Encoding.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none beyond Lean's own logical foundation (propext, Classical.choice, Quot.sound) through Lean core lemmas; no proof bridge constant is used.
CEP:FV-REFINEMENT: none; the Lean development is the artifact itself, with no extracted or hand written executable counterpart to refine.
-/

import PrnCore.Complexity.Word
import PrnCore.Complexity.Poly

/- Section 1: the pair encoding of plan.md sections 3.3 and 7.3. -/

-- CEP:WHAT: Encodes one binary symbol as a two symbol block: false becomes [false, false] and true becomes [false, true]; both blocks start with false.
-- CEP:WHY: plan.md section 3.3 requires the pairing convention to keep the separator unambiguous inside the encoded stream; the false start of both blocks guarantees the true separator never appears inside any bit block.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a total function on the binary symbol type.
-- CEP:ASSUMES: Bool of Lean 4 core as the binary symbol of Word.lean.
-- CEP:COST: constant; two list cells per symbol.
-- CEP:EVIDENCE: theorem cmpEncodeWordLength.
-- CEP:SECURITY: no untrusted input.
def cmpEncodeBit (b : CmpSymm) : CmpWord :=
  match b with
  | false => [false, false]
  | true => [false, true]

-- CEP:WHAT: Encodes a binary word as the concatenation of the blocks of its symbols, the bit doubling encoding of plan.md section 3.3.
-- CEP:WHY: The word level encoding keeps the encoded stream a strict block sequence (exactly two symbols per input symbol), which is the structure the block invariant and the decoder consume.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a total function.
-- CEP:ASSUMES: List.flatMap of Lean 4 core for the per symbol block concatenation.
-- CEP:COST: linear in the word length.
-- CEP:EVIDENCE: theorems cmpEncodeWordLength and cmpEncodeWordBlockInvariant.
-- CEP:SECURITY: no untrusted input.
def cmpEncodeWord (x : CmpWord) : CmpWord := x.flatMap cmpEncodeBit

-- CEP:WHAT: Encodes a pair of words: the encoding of the first word, then the single symbol block [true], then the encoding of the second word.
-- CEP:WHY: plan.md section 3.3 fixes the encoded pair as the verifier's input object and requires the exact pairing convention to be declared; the single symbol [true] is the declared split marker, it never occurs at a block boundary of an encoded word, and the unambiguity theorem below proves the split recovers the two components.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a total function.
-- CEP:ASSUMES: the two component encodings and the separator block through cmpWordAppend of Word.lean.
-- CEP:COST: linear in the total length of the two words.
-- CEP:EVIDENCE: theorems cmpEncodePairLength and cmpEncodePairInj.
-- CEP:SECURITY: no untrusted input.
def cmpEncodePair (x y : CmpWord) : CmpWord :=
  cmpWordAppend (cmpEncodeWord x) (cmpWordAppend [true] (cmpEncodeWord y))

-- CEP:WHAT: The cons law of the word encoding: encoding b :: x appends the block of b to the encoding of x.
-- CEP:WHY: Every induction over an encoded word (the length law, the block invariant, both decoder lemmas) peels one block at a time; stating the flatMap cons equation once through the campaign append keeps each of those proofs one rewrite long.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.flatMap_cons of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEncodeWordCons (b : CmpSymm) (x : CmpWord) :
    cmpEncodeWord (b :: x) = cmpWordAppend (cmpEncodeBit b) (cmpEncodeWord x) :=
  List.flatMap_cons

-- CEP:WHAT: The length law of the word encoding: an encoded word has exactly twice the length of its input.
-- CEP:WHY: Every exact size law of the pair encoding (the pair length law, and the bounded-by theorem through it) starts from this law; doubling is the exact expansion factor of the bit doubling convention, and the worst-case polynomial bound below is closed from the definitions directly.
-- CEP:STATUS: complete
-- CEP:FAILURE: a failing proof is a build failure.
-- CEP:ASSUMES: cmpWordLengthAppend of Word.lean and natural number linear arithmetic by omega.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEncodeWordLength (x : CmpWord) :
    cmpWordLength (cmpEncodeWord x) = 2 * cmpWordLength x := by
  induction x with
  | nil => rfl
  | cons b x ih =>
      rw [cmpEncodeWordCons, cmpWordLengthAppend, ih]
      cases b with
      | false =>
          show 2 + 2 * cmpWordLength x = 2 * (cmpWordLength x + 1)
          omega
      | true =>
          show 2 + 2 * cmpWordLength x = 2 * (cmpWordLength x + 1)
          omega

-- CEP:WHAT: The length law of the pair encoding: the encoded pair has twice the first length plus twice the second length plus one, the one being the separator.
-- CEP:WHY: The verifier running time bounds of plan.md section 3.3 are polynomial in the encoded pair size, and this exact law is the size function those bounds consume; it also carries the polynomial bound witness of Section 5.
-- CEP:STATUS: complete
-- CEP:FAILURE: a failing proof is a build failure.
-- CEP:ASSUMES: cmpWordLengthAppend and cmpEncodeWordLength.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEncodePairLength (x y : CmpWord) :
    cmpWordLength (cmpEncodePair x y) = 2 * cmpWordLength x + 2 * cmpWordLength y + 1 := by
  show cmpWordLength (cmpWordAppend (cmpEncodeWord x) (cmpWordAppend [true] (cmpEncodeWord y)))
      = 2 * cmpWordLength x + 2 * cmpWordLength y + 1
  rw [cmpWordLengthAppend, cmpWordLengthAppend, cmpEncodeWordLength, cmpEncodeWordLength]
  show 2 * cmpWordLength x + (1 + 2 * cmpWordLength y)
      = 2 * cmpWordLength x + 2 * cmpWordLength y + 1
  omega

/- Section 2: the block invariant of encoded words. -/

-- CEP:WHAT: The structural block invariant of a word: the empty word satisfies it, a word headed by false with a second symbol extends it to the tail after those two symbols, and every other shape (a true head, or a lone dangling false) violates it; it is the inductive form of the two facts that the length is even and every block start is false.
-- CEP:WHY: The unambiguity argument lives on this invariant: a word satisfying it never contains the true separator at a block boundary, so within a pair encoding the first [true] sits exactly after the first component's blocks; the inductive form (rather than positional indexing) is the strongest form that stays inside core list reasoning and the form the campaign's later verifier constructions consume.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a predicate.
-- CEP:ASSUMES: none.
-- CEP:COST: linear in the word length.
-- CEP:EVIDENCE: theorem cmpEncodeWordBlockInvariant.
-- CEP:SECURITY: no untrusted input.
def cmpBlockInvariant : CmpWord → Prop
  | [] => True
  | false :: _ :: rest => cmpBlockInvariant rest
  | _ => False

-- CEP:WHAT: Encoded words satisfy the structural block invariant.
-- CEP:WHY: This is the machine checked record of the block structure of the bit doubling encoding: every encoded word is a sequence of false started two symbol blocks, which is the structural reason the separator [true] is unambiguous; the unambiguity proof below takes the decoder route and does not need to unfold this theorem, and the theorem stands as the block structure record for the verifier layer's later separator arguments.
-- CEP:STATUS: complete
-- CEP:FAILURE: a failing proof is a build failure.
-- CEP:ASSUMES: cmpEncodeWordCons.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEncodeWordBlockInvariant (x : CmpWord) : cmpBlockInvariant (cmpEncodeWord x) := by
  induction x with
  | nil =>
      show True
      trivial
  | cons b x ih =>
      rw [cmpEncodeWordCons]
      cases b with
      | false =>
          show cmpBlockInvariant (false :: false :: cmpEncodeWord x)
          exact ih
      | true =>
          show cmpBlockInvariant (false :: true :: cmpEncodeWord x)
          exact ih

/- Section 3: the decoder and its soundness lemmas. -/

-- CEP:WHAT: The decoder: it consumes two symbol blocks of the form [false, b], prepending each payload symbol to the recursive result, stops at a leading true (the separator) returning the payload symbols decoded so far, and returns none on a dangling false with no partner symbol.
-- CEP:WHY: The unambiguity proof needs a left inverse of the encoding on exactly the strings a pair encoding presents: a first half that ends at the separator and a second half that ends at the end of the word; a structurally recursive decoder over the list makes both soundness lemmas plain inductions on the word.
-- CEP:STATUS: complete
-- CEP:FAILURE: Returns none exactly on malformed input: a block that starts with false but has no second symbol. A leading true is the separator and is never a failure.
-- CEP:ASSUMES: Option of Lean 4 core; structural recursion on the list.
-- CEP:COST: linear in the word length.
-- CEP:EVIDENCE: theorems cmpDecodeWordEncodeSep and cmpDecodeWordEncode.
-- CEP:SECURITY: no untrusted input.
def cmpDecodeWord : CmpWord → Option CmpWord
  | [] => some []
  | true :: _ => some []
  | false :: b :: rest =>
      match cmpDecodeWord rest with
      | some w => some (b :: w)
      | none => none
  | [false] => none

-- CEP:WHAT: Decoder soundness with a separator suffix: decoding the encoding of x followed by the separator block and any remainder returns x.
-- CEP:WHY: This is the left inverse law the first component of the unambiguity proof consumes: the decoder walks the blocks of the encoded first component and stops at the separator, so the decode identifies the first component independently of the remainder; the remainder stays universally quantified so the induction is on the word alone.
-- CEP:STATUS: complete
-- CEP:FAILURE: a failing proof is a build failure.
-- CEP:ASSUMES: cmpEncodeWordCons.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem cmpEncodePairInj.
-- CEP:SECURITY: no untrusted input.
theorem cmpDecodeWordEncodeSep (x : CmpWord) (rest : CmpWord) :
    cmpDecodeWord (cmpWordAppend (cmpEncodeWord x) (cmpWordAppend [true] rest)) = some x := by
  induction x generalizing rest with
  | nil => rfl
  | cons b x ih =>
      rw [cmpEncodeWordCons]
      cases b with
      | false =>
          show cmpDecodeWord
              (false :: false :: cmpWordAppend (cmpEncodeWord x) (cmpWordAppend [true] rest))
              = some (false :: x)
          simp only [cmpDecodeWord]
          rw [ih]
      | true =>
          show cmpDecodeWord
              (false :: true :: cmpWordAppend (cmpEncodeWord x) (cmpWordAppend [true] rest))
              = some (true :: x)
          simp only [cmpDecodeWord]
          rw [ih]

-- CEP:WHAT: Decoder soundness on plain encoded words: decoding the encoding of a word returns the word.
-- CEP:WHY: The second component of a pair encoding after the separator is a bare encoded word that ends with no trailing separator, so the second component's decode needs the left inverse law without any separator suffix; it is the companion induction of the separator lemma above.
-- CEP:STATUS: complete
-- CEP:FAILURE: a failing proof is a build failure.
-- CEP:ASSUMES: cmpEncodeWordCons.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem cmpEncodePairInj.
-- CEP:SECURITY: no untrusted input.
theorem cmpDecodeWordEncode (x : CmpWord) :
    cmpDecodeWord (cmpEncodeWord x) = some x := by
  induction x with
  | nil => rfl
  | cons b x ih =>
      rw [cmpEncodeWordCons]
      cases b with
      | false =>
          show cmpDecodeWord (false :: false :: cmpEncodeWord x) = some (false :: x)
          simp only [cmpDecodeWord]
          rw [ih]
      | true =>
          show cmpDecodeWord (false :: true :: cmpEncodeWord x) = some (true :: x)
          simp only [cmpDecodeWord]
          rw [ih]

/- Section 4: the unambiguity theorem of plan.md section 3.3. -/

-- CEP:WHAT: Left cancellation for word concatenation: a shared prefix cancels from an equation between two concatenations.
-- CEP:WHY: The unambiguity proof strips the shared prefix (the first component's encoding and the separator) from the pair encoding equation; stating the cancellation over the campaign append keeps the proof inside the module's folded forms, and the structural induction is three lines.
-- CEP:STATUS: complete
-- CEP:FAILURE: a failing proof is a build failure.
-- CEP:ASSUMES: List.cons.inj of Lean 4 core for the head symbol step.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem cmpEncodePairInj.
-- CEP:SECURITY: no untrusted input.
theorem cmpWordAppendCancelLeft (z : CmpWord) (u v : CmpWord)
    (h : cmpWordAppend z u = cmpWordAppend z v) : u = v := by
  induction z with
  | nil => exact h
  | cons a z ih =>
      have h2 : a :: cmpWordAppend z u = a :: cmpWordAppend z v := h
      exact ih (List.cons.inj h2).2

-- CEP:WHAT: The unambiguity theorem: two word pairs with equal pair encodings have equal first components and equal second components.
-- CEP:WHY: plan.md section 3.3 fixes the verifier input as the encoded pair and requires the encoding to be unambiguous; this theorem is the machine checked unambiguity: the decoder reads the first component out of both sides of the encoding equation (the separator lemma, so the first components are equal), the shared prefix of the first component's encoding and the separator cancels, and the plain decode lemma reads the second components out of the remaining equation.
-- CEP:STATUS: complete
-- CEP:FAILURE: a failing proof is a build failure.
-- CEP:ASSUMES: cmpDecodeWordEncodeSep, cmpDecodeWordEncode, cmpWordAppendCancelLeft, and Option.some_inj of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEncodePairInj (x1 y1 x2 y2 : CmpWord)
    (h : cmpEncodePair x1 y1 = cmpEncodePair x2 y2) : x1 = x2 ∧ y1 = y2 := by
  have hd1 : cmpDecodeWord (cmpEncodePair x1 y1) = some x1 :=
    cmpDecodeWordEncodeSep x1 (cmpEncodeWord y1)
  have hd2 : cmpDecodeWord (cmpEncodePair x2 y2) = some x2 :=
    cmpDecodeWordEncodeSep x2 (cmpEncodeWord y2)
  rw [h] at hd1
  have hx : x1 = x2 := Option.some_inj.mp (hd1.symm.trans hd2)
  rw [hx] at h
  have hstep : cmpWordAppend [true] (cmpEncodeWord y1)
      = cmpWordAppend [true] (cmpEncodeWord y2) :=
    cmpWordAppendCancelLeft (cmpEncodeWord x2) _ _ h
  have hyy : cmpEncodeWord y1 = cmpEncodeWord y2 :=
    cmpWordAppendCancelLeft [true] _ _ hstep
  have hd3 : cmpDecodeWord (cmpEncodeWord y1) = some y1 := cmpDecodeWordEncode y1
  have hd4 : cmpDecodeWord (cmpEncodeWord y2) = some y2 := cmpDecodeWordEncode y2
  rw [hyy] at hd3
  have hy : y1 = y2 := Option.some_inj.mp (hd3.symm.trans hd4)
  exact ⟨hx, hy⟩

/- Section 5: the polynomial size analysis (plan.md sections 3.1 and 7.2). -/

-- CEP:WHAT: The encoding growth per input symbol: two encoded symbols per input bit (the bit-doubling convention).
-- CEP:WHY: The bit-doubling convention of this module gives every input bit exactly two encoded symbols; naming the growth factor states the convention's definitional constant once (the Lean analog of the sanctioned constant assignment of standard.md chapter 11.3) so the bound function below cites the named constant instead of a magic literal.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; fixed data.
-- CEP:ASSUMES: the bit-doubling convention of cmpEncodeBit.
-- CEP:COST: constant.
-- CEP:EVIDENCE: def cmpPairLengthBound below.
-- CEP:SECURITY: no untrusted input.
def cmpEncodeGrowth : Nat :=
  2

-- CEP:WHAT: The worst case encoded length of a pair of inputs of length n: the two component doublings plus the separator.
-- CEP:WHY: The verifier layer's polynomial size bookkeeping needs one closed bound function for the pair encoding; taking both component lengths at the same n gives the bound at the maximum input length, and the growth factor is the named convention constant.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a total function.
-- CEP:ASSUMES: natural numbers; cmpEncodeGrowth as declared.
-- CEP:COST: constant.
-- CEP:EVIDENCE: theorems cmpPairLengthBoundPoly and cmpEncodePairLengthBoundedBy.
-- CEP:SECURITY: no untrusted input.
def cmpPairLengthBound (n : Nat) : Nat :=
  cmpEncodeGrowth * n + cmpEncodeGrowth * n + 1

-- CEP:WHAT: The worst case encoded length is polynomially bounded: 2n + 2n + 1 is at most 5 times (n plus 1) to the power 1 for every n.
-- CEP:WHY: plan.md sections 3.1 and 7.2 require every encoding size bound to enter the polynomial bound convention c times (n plus 1) to the k with explicit constants; the direct witness c equal 5 and k equal 1 (4n + 1 is at most 5n + 5) keeps the proof inside natural number linear arithmetic, and the closure laws of Poly.lean remain available for the composed bounds of later layers.
-- CEP:STATUS: complete
-- CEP:FAILURE: a failing proof is a build failure.
-- CEP:ASSUMES: cmpPolyBound of Poly.lean; Nat.pow_one and omega of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpPairLengthBoundPoly : cmpPolyBound cmpPairLengthBound := by
  refine ⟨5, 1, fun n => ?_⟩
  show cmpPairLengthBound n ≤ 5 * (n + 1) ^ 1
  rw [Nat.pow_one]
  show 2 * n + 2 * n + 1 ≤ 5 * (n + 1)
  omega

-- CEP:WHAT: Every encoded pair length is bounded by the worst case bound at the maximum of the two component lengths.
-- CEP:WHY: The verifier running time bounds of plan.md section 3.3 are stated in the input length n; this theorem transports the exact pair length law to that form so one parameter carries the whole encoded size analysis.
-- CEP:STATUS: complete
-- CEP:FAILURE: a failing proof is a build failure.
-- CEP:ASSUMES: cmpEncodePairLength, Nat.le_max_left, Nat.le_max_right, and omega of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEncodePairLengthBoundedBy (x y : CmpWord) :
    cmpWordLength (cmpEncodePair x y) ≤
      cmpPairLengthBound (max (cmpWordLength x) (cmpWordLength y)) := by
  rw [cmpEncodePairLength]
  show 2 * cmpWordLength x + 2 * cmpWordLength y + 1
      ≤ 2 * max (cmpWordLength x) (cmpWordLength y)
        + 2 * max (cmpWordLength x) (cmpWordLength y) + 1
  have hx : cmpWordLength x ≤ max (cmpWordLength x) (cmpWordLength y) := Nat.le_max_left _ _
  have hy : cmpWordLength y ≤ max (cmpWordLength x) (cmpWordLength y) := Nat.le_max_right _ _
  omega
