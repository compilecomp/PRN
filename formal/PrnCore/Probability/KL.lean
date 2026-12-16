/- CEP:FILE: formal/PrnCore/Probability/KL.lean
CEP:WHAT: KL divergence over the abstract LogSpec interface: the logSum fold, the derived abelian-group cancellation laws, rational division positivity, the pointwise log-ratio bound, the KL definition, and the KL non-negativity theorem (design levels 5/6), plus the ELBO functional and its pointwise term decomposition.
CEP:WHY: design.md requires KL(q||p) >= 0 and the ELBO identity; both contain logarithms of rationals, so they are proved once against the frozen LogSpec interface and hold for every realization, including the real logarithm of a future continuous extension.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: none; every obligation below is discharged with zero sorry.
CEP:ASSUMES: Lean 4 core only; PrnCore.Basic (frozen). LogSpec supplies no ordered-additive compatibility, so klNonneg carries haddmono as an explicit hypothesis (satisfied by every concrete realization, e.g. the real line); full support overlap (strict positivity of both masses on the domain) is likewise an explicit hypothesis. The ELBO identity and the ELBO <= lg z bound are dropped with a documented note at the end of this file.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Probability/KL.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; native_decide is banned in this file and not used.
-/

import PrnCore.Basic

/- Section 1: the log-sum fold over the abstract value type. -/

-- CEP:WHAT: logSum S l folds a list of S.V values with S.add from S.zero; logSum_nil/logSum_cons are its definitional equations.
-- CEP:WHY: KL divergence and the ELBO are finite sums of log-domain terms; this is the summation device over the LogSpec value type.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none beyond PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def logSum (S : LogSpec) : List S.V → S.V
  | [] => S.zero
  | x :: l => S.add x (logSum S l)

theorem logSum_nil (S : LogSpec) : logSum S [] = S.zero := rfl

theorem logSum_cons (S : LogSpec) (x : S.V) (l : List S.V) :
    logSum S (x :: l) = S.add x (logSum S l) := rfl

/- Section 2: group rearrangement and cancellation laws of S.add. -/

-- CEP:WHAT: Interchange ((a+b)+(c+d) = (a+c)+(b+d)), right cancellation, and left cancellation for S.add.
-- CEP:WHY: Every sum-level manipulation (append fold, pointwise-monotone fold, sign gymnastics) bottoms out in these laws.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the LogSpec laws add_comm/add_assoc/add_zero/add_neg of PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem logAddInterchange (S : LogSpec) (a b c d : S.V) :
    S.add (S.add a b) (S.add c d) = S.add (S.add a c) (S.add b d) := by
  calc S.add (S.add a b) (S.add c d)
      = S.add a (S.add b (S.add c d)) := S.add_assoc a b (S.add c d)
    _ = S.add a (S.add (S.add b c) d) := by rw [← S.add_assoc b c d]
    _ = S.add a (S.add (S.add c b) d) := by rw [S.add_comm b c]
    _ = S.add a (S.add c (S.add b d)) := by rw [S.add_assoc c b d]
    _ = S.add (S.add a c) (S.add b d) := by rw [← S.add_assoc a c (S.add b d)]

theorem logAddRightCancel (S : LogSpec) (a b c : S.V) (h : S.add a c = S.add b c) : a = b := by
  calc a = S.add a S.zero := (S.add_zero a).symm
    _ = S.add a (S.add c (S.neg c)) := by rw [S.add_neg c]
    _ = S.add (S.add a c) (S.neg c) := by rw [S.add_assoc a c (S.neg c)]
    _ = S.add (S.add b c) (S.neg c) := by rw [h]
    _ = S.add b (S.add c (S.neg c)) := by rw [S.add_assoc b c (S.neg c)]
    _ = S.add b S.zero := by rw [S.add_neg c]
    _ = b := S.add_zero b

theorem logAddLeftCancel (S : LogSpec) (a b c : S.V) (h : S.add a b = S.add a c) : b = c :=
  logAddRightCancel S b c a (by rw [S.add_comm b a, h, S.add_comm a c])

/- Section 3: derived eta, negation, and order laws of the interface. -/

-- CEP:WHAT: eta 0 = zero, eta(-b) = -(eta b), eta a - eta b = eta (a-b), and le-reflexivity of zero.
-- CEP:WHY: Zero/sign manipulation of eta images and the base case of sum monotonicity; etaSub is the supporting identity for later mass-difference manipulations.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the LogSpec laws eta_add/add_neg/add_zero/eta_mono of PrnCore.Basic plus Rat.add_neg_cancel/sub_eq_add_neg.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem etaZero (S : LogSpec) : S.eta 0 = S.zero := by
  have h : S.eta 0 = S.add (S.eta 0) (S.eta 0) := by rw [← S.eta_add, Rat.zero_add]
  exact (calc S.zero = S.add (S.eta 0) (S.neg (S.eta 0)) := (S.add_neg (S.eta 0)).symm
    _ = S.add (S.add (S.eta 0) (S.eta 0)) (S.neg (S.eta 0)) := by rw [← h]
    _ = S.add (S.eta 0) (S.add (S.eta 0) (S.neg (S.eta 0))) := by
        rw [S.add_assoc (S.eta 0) (S.eta 0) (S.neg (S.eta 0))]
    _ = S.add (S.eta 0) S.zero := by rw [S.add_neg (S.eta 0)]
    _ = S.eta 0 := S.add_zero (S.eta 0)).symm

theorem etaNeg (S : LogSpec) (b : Prob) : S.eta (-b) = S.neg (S.eta b) := by
  have h1 : S.add (S.eta b) (S.eta (-b)) = S.zero := by
    calc S.add (S.eta b) (S.eta (-b)) = S.eta (b + (-b)) := (S.eta_add b (-b)).symm
      _ = S.eta 0 := by rw [Rat.add_neg_cancel b]
      _ = S.zero := etaZero S
  exact logAddLeftCancel S (S.eta b) (S.eta (-b)) (S.neg (S.eta b))
    (h1.trans (S.add_neg (S.eta b)).symm)

theorem etaSub (S : LogSpec) (a b : Prob) :
    S.add (S.eta a) (S.neg (S.eta b)) = S.eta (a - b) := by
  calc S.add (S.eta a) (S.neg (S.eta b)) = S.add (S.eta a) (S.eta (-b)) := by rw [etaNeg]
    _ = S.eta (a + (-b)) := (S.eta_add a (-b)).symm
    _ = S.eta (a - b) := by rw [Rat.sub_eq_add_neg a b]

theorem logLeZero (S : LogSpec) : S.le S.zero S.zero := by
  have h := S.eta_mono 0 0 Rat.le_refl
  rw [etaZero S] at h
  exact h

/- Section 4: algebra of the logSum fold. -/

-- CEP:WHAT: logSum over append, logSum over a list of eta images equals eta of the rational sum, and pointwise monotonicity of logSum under the ordered-additive compatibility hypothesis.
-- CEP:WHY: klNonneg reassembles the KL sum as eta of the mass-difference sum (logSum_eta) and lifts the pointwise tangent bound through the fold (logSumMapLe).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: haddmono (ordered-additive compatibility of S.le with S.add) is a hypothesis of logSumMapLe/klNonneg because the frozen LogSpec interface carries no such law; it holds for every concrete realization.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem logSum_app (S : LogSpec) (l1 l2 : List S.V) :
    logSum S (l1 ++ l2) = S.add (logSum S l1) (logSum S l2) := by
  induction l1 with
  | nil =>
    rw [List.nil_append, logSum_nil]
    exact (S.add_zero (logSum S l2)).symm.trans (S.add_comm (logSum S l2) S.zero)
  | cons head tail ih =>
    rw [List.cons_append, logSum_cons, logSum_cons, ih,
      ← S.add_assoc head (logSum S tail) (logSum S l2)]

theorem logSumEta (S : LogSpec) (l : List Prob) : logSum S (l.map S.eta) = S.eta l.sum := by
  induction l with
  | nil => rw [List.map_nil, logSum_nil, List.sum_nil, etaZero]
  | cons head tail ih =>
    rw [List.map_cons, logSum_cons, ih, List.sum_cons, S.eta_add]

theorem logSumMapLe (S : LogSpec)
    (haddmono : ∀ a b c d : S.V, S.le a c → S.le b d → S.le (S.add a b) (S.add c d))
    {α : Type} (l : List α) (F G : α → S.V) (h : ∀ x ∈ l, S.le (F x) (G x)) :
    S.le (logSum S (l.map F)) (logSum S (l.map G)) := by
  induction l with
  | nil =>
    rw [List.map_nil, List.map_nil, logSum_nil]
    exact logLeZero S
  | cons head tail ih =>
    rw [List.map_cons, logSum_cons, List.map_cons, logSum_cons]
    exact haddmono (F head) (logSum S (tail.map F)) (G head) (logSum S (tail.map G))
      (h head List.mem_cons_self)
      (ih (fun x hx => h x (List.mem_cons_of_mem _ hx)))

/- Section 5: map congruence helper. -/

-- CEP:WHAT: l.map (fun x => S.eta (f x)) = (l.map f).map S.eta.
-- CEP:WHY: Converts a pointwise eta of a mass difference into the eta-image list to which logSumEta applies.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem mapEtaComp (S : LogSpec) {α : Type} (l : List α) (f : α → Prob) :
    l.map (fun x => S.eta (f x)) = (l.map f).map S.eta := by
  induction l with
  | nil => rfl
  | cons head tail ih => rw [List.map_cons, List.map_cons, List.map_cons, ih]

/- Section 6: rational helpers (positivity of division, division inversion). -/

-- CEP:WHAT: A positive rational is non-zero; division of positives is positive; x*c/c = x and multiplication right-cancellation; and p * (1/(p/q)) = q.
-- CEP:WHY: The KL term bound needs strict positivity of p/q for the logarithm laws, and the exact identity p*(1-1/(p/q)) = p-q to turn the tangent lower bound into eta (p-q).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat order lemmas of Lean core (le_total/lt_of_le_of_ne/mul_le_mul_of_nonneg_right/div_mul_cancel/mul_inv_cancel).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratNeZeroOfPosKL (p : Rat) (hp : 0 < p) : p ≠ 0 := by
  intro hzero
  rw [hzero] at hp
  exact Rat.lt_irrefl hp

theorem ratDivPosKL (a b : Rat) (ha : 0 < a) (hb : 0 < b) : 0 < a / b := by
  have hmul : a / b * b = a := Rat.div_mul_cancel (ratNeZeroOfPosKL b hb)
  have hcases : (0 : Rat) ≤ a / b ∨ a / b ≤ 0 := Rat.le_total
  rcases hcases with h | h
  · refine Rat.lt_of_le_of_ne h ?_
    intro hzero
    rw [← hzero, Rat.zero_mul] at hmul
    rw [← hmul] at ha
    exact Rat.lt_irrefl ha
  · have hle : a / b * b ≤ 0 * b := Rat.mul_le_mul_of_nonneg_right h (Rat.le_of_lt hb)
    rw [Rat.zero_mul] at hle
    have hale : a ≤ 0 := by
      rw [← hmul]
      exact hle
    exact absurd (Rat.le_antisymm (Rat.le_of_lt ha) hale).symm (ratNeZeroOfPosKL a ha)

theorem ratMulDivSelf (x c : Rat) (hc : c ≠ 0) : x * c / c = x := by
  calc x * c / c = x * c * c⁻¹ := by rw [Rat.div_def]
    _ = x * (c * c⁻¹) := by rw [Rat.mul_assoc]
    _ = x * 1 := by rw [Rat.mul_inv_cancel c hc]
    _ = x := Rat.mul_one x

theorem ratMulRightCancel (x y c : Rat) (h : x * c = y * c) (hc : c ≠ 0) : x = y := by
  calc x = x * c / c := (ratMulDivSelf x c hc).symm
    _ = y * c / c := by rw [h]
    _ = y := ratMulDivSelf y c hc

theorem ratMulOneDivDiv (p q : Rat) (hp : p ≠ 0) (hq : q ≠ 0) : p * (1 / (p / q)) = q := by
  have hpq : p / q ≠ 0 := by
    intro hzero
    have hmul : p / q * q = p := Rat.div_mul_cancel hq
    rw [hzero, Rat.zero_mul] at hmul
    exact hp hmul.symm
  have h1 : p * (p / q)⁻¹ * (p / q) = p := by
    calc p * (p / q)⁻¹ * (p / q) = p * ((p / q)⁻¹ * (p / q)) := by rw [Rat.mul_assoc]
      _ = p * ((p / q) * (p / q)⁻¹) := by rw [Rat.mul_comm (p / q)⁻¹ (p / q)]
      _ = p * 1 := by rw [Rat.mul_inv_cancel (p / q) hpq]
      _ = p := Rat.mul_one p
  have h2 : q * (p / q) = p := by
    rw [Rat.mul_comm q (p / q), Rat.div_mul_cancel hq]
  rw [Rat.div_def, Rat.one_mul]
  exact ratMulRightCancel (p * (p / q)⁻¹) q (p / q) (h1.trans h2.symm) hpq

theorem ratMulOneMinusInvDiv (p q : Rat) (hp : p ≠ 0) (hq : q ≠ 0) :
    p * (1 - 1 / (p / q)) = p - q := by
  have hM : p * (1 / (p / q)) = q := ratMulOneDivDiv p q hp hq
  have hL : p * (1 - 1 / (p / q)) + p * (1 / (p / q)) = p := by
    calc p * (1 - 1 / (p / q)) + p * (1 / (p / q))
        = p * ((1 - 1 / (p / q)) + (1 / (p / q))) :=
          (Rat.mul_add p (1 - 1 / (p / q)) (1 / (p / q))).symm
      _ = p * 1 := by rw [Rat.sub_add_cancel]
      _ = p := Rat.mul_one p
  have hR : p - q + q = p := Rat.sub_add_cancel
  rw [hM] at hL
  exact Rat.add_right_cancel (c := q) (hL.trans hR.symm)

/- Section 7: sums of pointwise combinations of rationals. -/

-- CEP:WHAT: Sum congruence for pointwise-equal functions, distribution of a sum over pointwise addition, the negated-sum lemma, and the mass-difference sum identity.
-- CEP:WHY: klNonneg evaluates the sum of eta (d.mass x - e.mass x) as the difference of the two normalization sums.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: finite lists; the same mirror-proof shapes as Basic.lean.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem sumMapCongrKL {α : Type} (l : List α) (F G : α → Rat) (h : ∀ x, F x = G x) :
    (l.map F).sum = (l.map G).sum := by
  induction l with
  | nil => rfl
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih, h head]

theorem ratSumAddMap {α : Type} (l : List α) (p q : α → Rat) :
    (l.map (fun x => p x + q x)).sum = (l.map p).sum + (l.map q).sum := by
  induction l with
  | nil =>
    rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, List.map_nil, List.sum_nil,
      Rat.add_zero]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, List.map_cons,
      List.sum_cons, ih]
    exact ratAddInterchange (p head) (q head) (tail.map p).sum (tail.map q).sum

theorem ratSumNegMap {α : Type} (l : List α) (g : α → Rat) :
    (l.map (fun x => -(g x))).sum = -((l.map g).sum) := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, Rat.neg_zero]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih, ← Rat.neg_add]

theorem ratSumSubMap {α : Type} (l : List α) (f g : α → Rat) :
    (l.map (fun x => f x - g x)).sum = (l.map f).sum - (l.map g).sum := by
  rw [sumMapCongrKL l (fun x => f x - g x) (fun x => f x + (-(g x)))
      (fun x => Rat.sub_eq_add_neg (f x) (g x)), ratSumAddMap, ratSumNegMap,
    Rat.sub_eq_add_neg]

/- Section 8: the logarithm subtraction lemma and the pointwise KL term bound. -/

-- CEP:WHAT: lg(p/q) + lg q = lg p (lgDiv), lg p - lg q = lg(p/q) (lgSub), and the tangent bound eta(p-q) <= p*(lg p - lg q) (klTermBound).
-- CEP:WHY: klTermBound is the heart of KL >= 0: the tangent lower bound lg x >= 1 - 1/x at x = p/q, scaled by p, is exactly eta(p-q) after the rational identity p*(1-1/(p/q)) = p-q.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: strict positivity of p and q (full support overlap), the LogSpec laws lg_mul/lg_lower/smul_mono/smul_eta.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem lgDiv (S : LogSpec) (p q : Prob) (hp : 0 < p) (hq : 0 < q) :
    S.add (S.lg (p / q)) (S.lg q) = S.lg p := by
  have hpq : 0 < p / q := ratDivPosKL p q hp hq
  have hmul : p / q * q = p := Rat.div_mul_cancel (ratNeZeroOfPosKL q hq)
  calc S.add (S.lg (p / q)) (S.lg q) = S.lg ((p / q) * q) := (S.lg_mul (p / q) q hpq hq).symm
    _ = S.lg p := by rw [hmul]

theorem lgSub (S : LogSpec) (p q : Prob) (hp : 0 < p) (hq : 0 < q) :
    S.add (S.lg p) (S.neg (S.lg q)) = S.lg (p / q) := by
  have c1 : S.add (S.add (S.lg p) (S.neg (S.lg q))) (S.lg q) = S.lg p := by
    calc S.add (S.add (S.lg p) (S.neg (S.lg q))) (S.lg q)
        = S.add (S.lg p) (S.add (S.neg (S.lg q)) (S.lg q)) := by
          rw [← S.add_assoc (S.lg p) (S.neg (S.lg q)) (S.lg q)]
      _ = S.add (S.lg p) S.zero := by
          rw [S.add_comm (S.neg (S.lg q)) (S.lg q), S.add_neg (S.lg q)]
      _ = S.lg p := S.add_zero (S.lg p)
  have c2 : S.add (S.lg (p / q)) (S.lg q) = S.lg p := lgDiv S p q hp hq
  exact logAddRightCancel S _ _ (S.lg q) (c1.trans c2.symm)

theorem klTermBound (S : LogSpec) (p q : Prob) (hp : 0 < p) (hq : 0 < q) :
    S.le (S.eta (p - q)) (S.smul p (S.add (S.lg p) (S.neg (S.lg q)))) := by
  have hsub : S.add (S.lg p) (S.neg (S.lg q)) = S.lg (p / q) := lgSub S p q hp hq
  have hpq : 0 < p / q := ratDivPosKL p q hp hq
  have hlow : S.le (S.eta (1 - 1 / (p / q))) (S.lg (p / q)) := S.lg_lower (p / q) hpq
  have hsmul : S.le (S.smul p (S.eta (1 - 1 / (p / q)))) (S.smul p (S.lg (p / q))) :=
    S.smul_mono p (S.eta (1 - 1 / (p / q))) (S.lg (p / q)) (Rat.le_of_lt hp) hlow
  have heta : S.smul p (S.eta (1 - 1 / (p / q))) = S.eta (p - q) := by
    calc S.smul p (S.eta (1 - 1 / (p / q))) = S.eta (p * (1 - 1 / (p / q))) := S.smul_eta p _
      _ = S.eta (p - q) := by
        rw [ratMulOneMinusInvDiv p q (ratNeZeroOfPosKL p hp) (ratNeZeroOfPosKL q hq)]
  rw [heta] at hsmul
  rw [← hsub] at hsmul
  exact hsmul

/- Section 9: the KL divergence and its non-negativity. -/

-- CEP:WHAT: The KL divergence of d against e as the logSum of d.mass x * (lg d.mass x - lg e.mass x) over d.domain.
-- CEP:WHY: The canonical relative entropy functional of design levels 5/6, expressed over the abstract LogSpec so the theorem holds for every realization.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none beyond PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def kl (S : LogSpec) {α : Type} (d e : FiniteDistribution α) : S.V :=
  logSum S (d.domain.map (fun x =>
    S.smul (d.mass x) (S.add (S.lg (d.mass x)) (S.neg (S.lg (e.mass x))))))

-- CEP:WHAT: THE KL non-negativity theorem (design levels 5/6): kl S d e >= 0 for two finite distributions sharing a domain with strictly positive masses on it.
-- CEP:WHY: The core information-theoretic inequality of the PRN probabilistic core; the proof bounds every term by eta (d.mass x - e.mass x) via the tangent bound, folds the monotonicity through logSumMapLe, and collapses the eta sum to eta (1 - 1) = zero by double normalization.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: e.domain = d.domain (same support list); strict positivity of both mass functions on the domain (full support overlap, documented honest weakening for the zero-mass edge); haddmono is the ordered-additive compatibility of the realization (true for every concrete realization such as the real line) because the frozen LogSpec interface does not bundle an le/add compatibility law.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem klNonneg (S : LogSpec) {α : Type} (d e : FiniteDistribution α)
    (hdom : e.domain = d.domain)
    (hposd : ∀ x ∈ d.domain, 0 < d.mass x) (hpose : ∀ x ∈ d.domain, 0 < e.mass x)
    (haddmono : ∀ a b c d : S.V, S.le a c → S.le b d → S.le (S.add a b) (S.add c d)) :
    S.le S.zero (kl S d e) := by
  have hterm : ∀ x ∈ d.domain,
      S.le (S.eta (d.mass x - e.mass x))
        (S.smul (d.mass x) (S.add (S.lg (d.mass x)) (S.neg (S.lg (e.mass x))))) :=
    fun x hx => klTermBound S (d.mass x) (e.mass x) (hposd x hx) (hpose x hx)
  have h1 : S.le (logSum S (d.domain.map (fun x => S.eta (d.mass x - e.mass x))))
      (logSum S (d.domain.map (fun x =>
        S.smul (d.mass x) (S.add (S.lg (d.mass x)) (S.neg (S.lg (e.mass x))))))) :=
    logSumMapLe S haddmono d.domain _ _ hterm
  have hE : (d.domain.map e.mass).sum = 1 := by
    rw [← hdom]
    exact e.normalized
  have hsum : (d.domain.map (fun x => d.mass x - e.mass x)).sum = 0 := by
    rw [ratSumSubMap, d.normalized, hE, Rat.sub_self]
  have h2 : logSum S (d.domain.map (fun x => S.eta (d.mass x - e.mass x))) = S.zero := by
    rw [mapEtaComp, logSumEta, hsum, etaZero]
  rw [h2] at h1
  exact h1

/- Section 10: the ELBO functional and its pointwise term decomposition. -/

-- CEP:WHAT: The ELBO functional E_q[lg psi - lg q] and the pointwise identity elboTerm: each term q.mass x * (lg psi x - lg q.mass x) equals q.mass x * lg (psi x / q.mass x).
-- CEP:WHY: This is the log-ratio decomposition of the ELBO integrand (design 7.2); summing it gives E_q[lg(psi/q)], the negative-KL form of the ELBO.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: strict positivity of psi x and q.mass x on the term.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def elbo (S : LogSpec) {α : Type} (q : FiniteDistribution α) (psi : α → Prob) : S.V :=
  logSum S (q.domain.map (fun x =>
    S.smul (q.mass x) (S.add (S.lg (psi x)) (S.neg (S.lg (q.mass x))))))

theorem elboTerm (S : LogSpec) {α : Type} (q : FiniteDistribution α) (psi : α → Prob) (x : α)
    (hpsi : 0 < psi x) (hq : 0 < q.mass x) :
    S.smul (q.mass x) (S.add (S.lg (psi x)) (S.neg (S.lg (q.mass x))))
      = S.smul (q.mass x) (S.lg (psi x / q.mass x)) := by
  rw [lgSub S (psi x) (q.mass x) hpsi hq]

/- ELBO drop note (documented per the task's minimum-viable path):
   The full ELBO identity E_q[lg psi - lg q] = lg z - KL(q || psi/z) and the ELBO bound
   E_q[lg psi - lg q] <= lg z require, beyond what the frozen LogSpec interface provides:
   (a) a scalar-sum folding law logSum (l.map (fun x => smul x c)) = smul l.sum c (hscale),
   (b) a unit-scalar law smul 1 v = v (hsmulone), and (c) an order law turning
   le zero (kl ...) into the bound (hsub). Each holds in every concrete realization
   (e.g. the real line), but none is derivable from the frozen LogSpec laws alone, so they
   must enter as explicit realizability hypotheses, exactly like haddmono does in klNonneg.
   Together with the psi/z pseudo-distribution construction and the constant-extraction
   sum lemmas they exceed the 400-line file cap; they are therefore dropped here with this
   note (klNonneg, the MUST target, is fully proved above), and are recorded as the next
   action for a follow-up file once the file budget allows. -/