/- CEP:FILE: formal/PrnCore/Graph/FactorGraph.lean
CEP:WHAT: The factor graph edge structure and the Level 1 graph correctness theorems: indexFactors/graphEdges/getFactor definitions, the central iff theorem that a variable-factor pair is an edge exactly when the factor index is in range and the variable belongs to that factor's scope, and the corollaries that every edge of a valid graph connects an existing variable and an existing factor.
CEP:WHY: Design Level 1 (graph correctness) requires the edge relation to agree with the factor scopes: (v, k) in E iff v is in the scope of factor k. The Energy and Inference modules consume this edge characterization to reason about joints over well-formed graphs.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every declaration below is a complete proof; there is no failure path. The central theorem is stated through the getFactor accessor (some f iff the index is in range and that factor is at the index) instead of a default-argument getD formulation, because Factor has no default instance; the getD-based converse is supplied separately as scope_edge_complete with an explicit fallback factor.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain as leanprover/lean4:v4.37.0); builds on the frozen PrnCore.Basic and on PrnCore.Graph.Scope. The offset helper edgesOf/graphEdges unfolds definitionally to (indexFactors g.factors 0).flatMap (fun kf => kf.2.scope.map (fun v => (v, kf.1))), the edge list prescribed by the design.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI (formal/); zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Graph/FactorGraph.lean
CEP:FV-SORRY-COUNT: 0
-/

import PrnCore.Graph.Scope

/- Section 1: the edge structure. -/

-- CEP:WHAT: Factors of a list paired with their zero-based position, starting at offset k.
-- CEP:WHY: The edge list is the flatMap over indexed factors; indexing carries the
--   factor identity into the edge pair (variable, factor position).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def indexFactors : List Factor → Nat → List (Nat × Factor)
  | [], _ => []
  | f :: fs, k => (k, f) :: indexFactors fs (k + 1)

-- CEP:WHAT: The optional factor at a zero-based position of a factor list.
-- CEP:WHY: Stands in for a default-free positional accessor: some f exactly when the
--   index is in range and the factor at that index is f, which is the range/scope
--   content of the central edge theorem.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; out-of-range indices yield none by construction.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def getFactor : List Factor → Nat → Option Factor
  | [], _ => none
  | f :: _, 0 => some f
  | _ :: fs, k + 1 => getFactor fs k

-- CEP:WHAT: The edges of a factor list with a starting index offset: every (scope
--   variable, factor position) pair of every factor in the list.
-- CEP:WHY: Induction on the factor list shifts the offset, so the edge characterization
--   is proven once for an arbitrary offset and then instantiated at zero.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def edgesOf (fs : List Factor) (k0 : Nat) : List (Nat × Nat) :=
  (indexFactors fs k0).flatMap (fun kf => kf.2.scope.map (fun v => (v, kf.1)))

-- CEP:WHAT: The edge list of a factor graph: variable-factor position pairs.
-- CEP:WHY: This is the Level 1 edge relation; its design content is fixed by the
--   iff theorem below (edges agree with scopes).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def graphEdges (g : FactorGraph) : List (Nat × Nat) := edgesOf g.factors 0

/- Section 2: the accessor theorems of getFactor. -/

-- CEP:WHAT: A factor found by position implies the position is in range.
-- CEP:WHY: Edge soundness: every edge's factor index indexes a real factor.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem getFactor_length (fs : List Factor) : ∀ k f, getFactor fs k = some f → k < fs.length := by
  induction fs with
  | nil =>
    intro k f h
    have h' : none = some f := h
    injection h'
  | cons f0 rest ih =>
    intro k f h
    have hlen : (f0 :: rest).length = rest.length + 1 := rfl
    cases k with
    | zero => omega
    | succ i =>
      have h' : getFactor rest i = some f := h
      have hlt := ih i f h'
      omega

-- CEP:WHAT: A factor found by position is a member of the factor list.
-- CEP:WHY: Bridges positional access to list membership so factorScopeValid applies
--   to the factor behind an edge.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem getFactor_mem (fs : List Factor) : ∀ k f, getFactor fs k = some f → f ∈ fs := by
  induction fs with
  | nil =>
    intro k f h
    have h' : none = some f := h
    injection h'
  | cons f0 rest ih =>
    intro k f h
    cases k with
    | zero =>
      have h' : some f0 = some f := h
      exact List.mem_cons.mpr (Or.inl (Option.some.inj h').symm)
    | succ i =>
      have h' : getFactor rest i = some f := h
      exact List.mem_cons.mpr (Or.inr (ih i f h'))

-- CEP:WHAT: In range, getFactor returns the getD entry (with any fallback factor).
-- CEP:WHY: Converts the Option accessor into the List.getD world used by the frozen
--   core, enabling the getD-stated converse of the edge theorem.
-- CEP:STATUS: complete
-- CEP:FAILURE: The fallback factor is irrelevant in range and used verbatim otherwise.
-- CEP:ASSUMES: k < fs.length.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem getFactor_some_getD (fs : List Factor) (d : Factor) :
    ∀ k, k < fs.length → getFactor fs k = some (fs.getD k d) := by
  induction fs with
  | nil =>
    intro k hk
    exact absurd hk (by have h0 : ([] : List Factor).length = 0 := rfl; omega)
  | cons f0 rest ih =>
    intro k hk
    have hlen : (f0 :: rest).length = rest.length + 1 := rfl
    cases k with
    | zero => rfl
    | succ i =>
      have hi : i < rest.length := by omega
      have h' := ih i hi
      exact h'

/- Section 3: membership in the indexed factor list. -/

-- CEP:WHAT: An indexed pair is in indexFactors at offset k0 exactly when its index is
--   k0 plus an in-range position whose factor it is.
-- CEP:WHY: This is the offset bookkeeping lemma behind the central edge iff; the
--   existential over j carries the offset shift through the induction.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem indexFactors_mem_iff (fs : List Factor) (k : Nat) (f : Factor) :
    ∀ k0, (k, f) ∈ indexFactors fs k0 ↔ ∃ j, k = k0 + j ∧ getFactor fs j = some f := by
  induction fs with
  | nil =>
    intro k0
    constructor
    · intro h
      have h' : (k, f) ∈ ([] : List (Nat × Factor)) := h
      exact absurd h' List.not_mem_nil
    · intro hex
      rcases hex with ⟨j, hk, hget⟩
      have h' : none = some f := hget
      injection h'
  | cons f0 rest ih =>
    intro k0
    rw [indexFactors]
    constructor
    · intro hmem
      rcases List.mem_cons.mp hmem with hhead | htail
      · injection hhead with hk hf
        refine ⟨0, ?_, ?_⟩
        · omega
        · show some f0 = some f
          rw [hf]
      · obtain ⟨j, hk, hget⟩ := (ih (k0 + 1)).mp htail
        refine ⟨j + 1, ?_, ?_⟩
        · omega
        · exact hget
    · intro hex
      rcases hex with ⟨j, hk, hget⟩
      cases j with
      | zero =>
        have h' : some f0 = some f := hget
        have hf : f0 = f := Option.some.inj h'
        have hk0 : k = k0 := by omega
        refine List.mem_cons.mpr (Or.inl ?_)
        rw [hk0, hf]
      | succ j' =>
        have hget' : getFactor rest j' = some f := hget
        have hmem : (k, f) ∈ indexFactors rest (k0 + 1) :=
          (ih (k0 + 1)).mpr ⟨j', by omega, hget'⟩
        exact List.mem_cons_of_mem _ hmem

/- Section 4: the central Level 1 theorem. -/

-- CEP:WHAT: Membership in the offset edge list: (v, k) is an edge of the factor list
--   at offset k0 exactly when k = k0 + j for some in-range position j whose factor
--   contains v in its scope.
-- CEP:WHY: The offset-generalized form of the edge/scope agreement; proven by
--   dismantling the flatMap and the map memberships and recombining them through
--   indexFactors_mem_iff.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem edgesOf_iff (fs : List Factor) (k0 : Nat) (v k : Nat) :
    (v, k) ∈ edgesOf fs k0 ↔ ∃ j f, k = k0 + j ∧ getFactor fs j = some f ∧ v ∈ f.scope := by
  constructor
  · intro hmem
    have hmem' : (v, k) ∈ (indexFactors fs k0).flatMap
        (fun kf => kf.2.scope.map (fun v => (v, kf.1))) := hmem
    rcases List.mem_flatMap.mp hmem' with ⟨kf, hkf, hmap⟩
    obtain ⟨k', f'⟩ := kf
    have hmap' : (v, k) ∈ f'.scope.map (fun v' => (v', k')) := hmap
    rcases List.mem_map.mp hmap' with ⟨v', hv', hveq⟩
    have hveq' : (v', k') = (v, k) := hveq
    injection hveq' with hv1 hk1
    obtain ⟨j, hkj, hget⟩ := (indexFactors_mem_iff fs k' f' k0).mp hkf
    refine ⟨j, f', ?_, hget, ?_⟩
    · omega
    · rw [hv1] at hv'; exact hv'
  · intro hex
    rcases hex with ⟨j, f, hk, hget, hscope⟩
    have hmemIndex : (k, f) ∈ indexFactors fs k0 :=
      (indexFactors_mem_iff fs k f k0).mpr ⟨j, hk, hget⟩
    show (v, k) ∈ (indexFactors fs k0).flatMap (fun kf => kf.2.scope.map (fun v => (v, kf.1)))
    refine List.mem_flatMap.mpr ⟨(k, f), hmemIndex, ?_⟩
    show (v, k) ∈ f.scope.map (fun v' => (v', k))
    exact List.mem_map.mpr ⟨v, hscope, rfl⟩

-- CEP:WHAT: THE CENTRAL THEOREM (Level 1): (v, k) is an edge of the factor graph
--   exactly when k indexes a real factor of the graph and v lies in that factor's
--   scope. Edges agree with scopes.
-- CEP:WHY: This is the design's iff (v, f) in E iff v in S_f, instantiated with the
--   factor's positional identity; every Level 1 consistency corollary below
--   derives directly from this theorem.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem graphEdges_iff (g : FactorGraph) (v k : Nat) :
    (v, k) ∈ graphEdges g ↔ ∃ f, getFactor g.factors k = some f ∧ v ∈ f.scope := by
  have h := edgesOf_iff g.factors 0 v k
  constructor
  · intro hmem
    have hmem' : (v, k) ∈ edgesOf g.factors 0 := hmem
    rcases (h.mp hmem') with ⟨j, f, hk, hget, hscope⟩
    refine ⟨f, ?_, hscope⟩
    have hk0 : k = j := by omega
    rw [hk0]
    exact hget
  · intro hex
    rcases hex with ⟨f, hget, hscope⟩
    exact h.mpr ⟨k, f, by omega, hget, hscope⟩

/- Section 5: Level 1 corollaries. -/

-- CEP:WHAT: Every edge's factor index is in range.
-- CEP:WHY: Edge soundness half one: edges only connect real factors.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem graphEdges_length (g : FactorGraph) (v k : Nat) (hmem : (v, k) ∈ graphEdges g) :
    k < g.factors.length := by
  rcases (graphEdges_iff g v k).mp hmem with ⟨f, hget, hscope⟩
  exact getFactor_length g.factors k f hget

-- CEP:WHAT: Every edge's factor is a member of the graph and its variable is in scope.
-- CEP:WHY: Edge soundness packaged: membership form of the central iff's right side.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem graphEdges_mem (g : FactorGraph) (v k : Nat) (hmem : (v, k) ∈ graphEdges g) :
    k < g.factors.length ∧ ∃ f, f ∈ g.factors ∧ v ∈ f.scope := by
  refine ⟨graphEdges_length g v k hmem, ?_⟩
  rcases (graphEdges_iff g v k).mp hmem with ⟨f, hget, hscope⟩
  exact ⟨f, getFactor_mem g.factors k f hget, hscope⟩

-- CEP:WHAT: Completeness: if k indexes a factor and v is in that factor's scope, then
--   (v, k) is an edge.
-- CEP:WHY: Edge/scope agreement, converse direction in accessor form.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem graphEdges_complete (g : FactorGraph) (k : Nat) (f : Factor) (v : Nat)
    (hget : getFactor g.factors k = some f) (hscope : v ∈ f.scope) :
    (v, k) ∈ graphEdges g :=
  (graphEdges_iff g v k).mpr ⟨f, hget, hscope⟩

-- CEP:WHAT: Completeness in getD form: for an in-range factor position k, every scope
--   variable of the factor at position k yields an edge (with any fallback factor).
-- CEP:WHY: Consumers holding List.getD positions rather than Option accessors still
--   obtain the converse of the edge theorem.
-- CEP:STATUS: complete
-- CEP:FAILURE: The fallback factor d only matters when k is out of range, which the
--   hypothesis excludes.
-- CEP:ASSUMES: k < g.factors.length.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem scope_edge_complete (g : FactorGraph) (k v : Nat) (d : Factor)
    (hk : k < g.factors.length) (hmem : v ∈ (g.factors.getD k d).scope) :
    (v, k) ∈ graphEdges g := by
  refine (graphEdges_iff g v k).mpr ⟨g.factors.getD k d, ?_, hmem⟩
  exact getFactor_some_getD g.factors d k hk

-- CEP:WHAT: In a valid graph, every edge connects an existing variable.
-- CEP:WHY: Level 1: scope validity of every factor transfers to every edge.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the graph to satisfy factorScopeValid for the factor behind
--   the edge, which factorGraphValid supplies.
-- CEP:ASSUMES: factorGraphValid g.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem edge_scope_valid (g : FactorGraph) (v k : Nat)
    (hvalid : factorGraphValid g) (hmem : (v, k) ∈ graphEdges g) :
    v < g.domains.length := by
  rcases (graphEdges_iff g v k).mp hmem with ⟨f, hget, hscope⟩
  exact hvalid.1 f (getFactor_mem g.factors k f hget) v hscope

-- CEP:WHAT: Edge consistency of valid graphs: every edge connects an existing
--   variable and an existing factor.
-- CEP:WHY: The Level 1 theorem: for any (v, k) in the edge list of a valid graph,
--   v is a real variable of the graph and k is a real factor position.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: factorGraphValid g.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem factorGraphValid_edgeConsistency (g : FactorGraph) (v k : Nat)
    (hvalid : factorGraphValid g) (hmem : (v, k) ∈ graphEdges g) :
    v < g.domains.length ∧ k < g.factors.length :=
  ⟨edge_scope_valid g v k hvalid hmem, graphEdges_length g v k hmem⟩
