/- CEP:FILE: formal/lakefile.lean
CEP:WHAT: Lake package configuration for the PRN Lean formalization: a single library PrnCore with no external dependencies.
CEP:WHY: Declares the default library target so lake build compiles the full formalization through the root module; zero dependencies keep the proof reproducible with only the pinned toolchain.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: A failed build is a hard error; there is no silent partial build.
CEP:ASSUMES: Toolchain pinned in lean-toolchain (leanprover/lean4:v4.37.0).
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI (formal/).
CEP:SECURITY: no untrusted input.
-/

import Lake
open Lake DSL

package PrnCore where
  version := v!"0.1.0"

lean_lib PrnCore
