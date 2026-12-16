# CEP:FILE: prn_core/control/budget.py
# CEP:WHAT: The computation budget of design.md section 33: the ComputationBudget record with named default constants, the SpentRecord spent-tracking record, the remaining() helper, and the explicit budget-exhausted predicate.
# CEP:WHY: design.md section 33 defines the budget tuple (time, memory, iterations, samples, precision, proof attempts) that the controller observes and spends against; section 34 requires exhausted budgets to stop computation with a recorded reason, so exhaustion must be an explicit predicate.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: remaining() clamps every component at zero instead of going negative; is_exhausted() is the documented explicit predicate.
# CEP:ASSUMES: Budget components are non-negative quantities; overspending a component clamps to zero.
# CEP:COST: Constant per call.
# CEP:EVIDENCE: tests/test_controller.py::test_budget_remaining_and_exhaustion.
# CEP:SECURITY: no untrusted input; no subprocess.

"""The computation budget records of design.md section 33."""

import dataclasses

# Default time budget in seconds.
K_DEFAULT_TIME_BUDGET_SECONDS: float = 60.0

# Default memory budget in bytes.
K_DEFAULT_MEMORY_BUDGET_BYTES: int = 268435456

# Default iteration budget.
K_DEFAULT_ITERATION_BUDGET: int = 200

# Default sample budget.
K_DEFAULT_SAMPLE_BUDGET: int = 1000

# Default numerical precision budget in bits.
K_DEFAULT_PRECISION_BUDGET_BITS: int = 64

# Default proof-attempt budget.
K_DEFAULT_PROOF_ATTEMPT_BUDGET: int = 3


@dataclasses.dataclass
class ComputationBudget:
    """The six-component budget of design.md section 33.

    Exhaustion semantics of is_exhausted: time and memory are hard walls
    (either one depleted means no further work), and the remaining three
    components are fuel; the budget is exhausted when no fuel of any kind
    remains.
    """

    time_seconds: float
    memory_bytes: int
    iterations: int
    samples: int
    precision_bits: int
    proof_attempts: int

    # CEP:WHAT: Returns the remaining budget after the recorded spending, clamped at zero per component.
    # CEP:WHY: design.md section 33 has the controller choose an action from diagnostics and the remaining budget B - c_t, so remaining is a budget operation itself.
    # CEP:STATUS: complete
    # CEP:FAILURE: Overspent components clamp to zero; nothing goes negative.
    # CEP:ASSUMES: The spent record aligns componentwise with the budget.
    # CEP:COST: Constant.
    # CEP:EVIDENCE: tests/test_controller.py::test_budget_remaining_and_exhaustion.
    # CEP:SECURITY: no untrusted input.
    def remaining(self, spent):
        return ComputationBudget(
            time_seconds=max(0, self.time_seconds - spent.time_spent_seconds),
            memory_bytes=max(0, self.memory_bytes - spent.memory_used_bytes),
            iterations=max(0, self.iterations - spent.iterations_used),
            samples=max(0, self.samples - spent.samples_used),
            precision_bits=max(0, self.precision_bits - spent.precision_bits_used),
            proof_attempts=max(0, self.proof_attempts - spent.proof_attempts_used),
        )

    # CEP:WHAT: The explicit budget-exhausted predicate.
    # CEP:WHY: design.md section 34 lists the exhausted computation budget as a stopping condition that must be recorded; the predicate is the single place exhaustion is decided.
    # CEP:STATUS: complete
    # CEP:FAILURE: None; a boolean.
    # CEP:ASSUMES: Time and memory are walls; iterations, samples, and proof attempts are fuel.
    # CEP:COST: Constant.
    # CEP:EVIDENCE: tests/test_controller.py::test_budget_remaining_and_exhaustion.
    # CEP:SECURITY: no untrusted input.
    def is_exhausted(self):
        fuel_left = (
            self.time_seconds > 0 and self.memory_bytes > 0
            and (self.iterations > 0 or self.samples > 0 or self.proof_attempts > 0)
        )
        return not fuel_left


@dataclasses.dataclass
class SpentRecord:
    """The spent-tracking record, componentwise against the budget."""

    time_spent_seconds: float
    memory_used_bytes: int
    iterations_used: int
    samples_used: int
    precision_bits_used: int
    proof_attempts_used: int


# CEP:WHAT: Builds the default budget from the named constants.
# CEP:WHY: design.md section 33 defaults must be named and inspectable, not anonymous literals.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: none.
# CEP:COST: Constant.
# CEP:EVIDENCE: tests/test_controller.py::test_budget_remaining_and_exhaustion.
# CEP:SECURITY: no untrusted input.
def default_budget():
    return ComputationBudget(time_seconds=K_DEFAULT_TIME_BUDGET_SECONDS, memory_bytes=K_DEFAULT_MEMORY_BUDGET_BYTES, iterations=K_DEFAULT_ITERATION_BUDGET, samples=K_DEFAULT_SAMPLE_BUDGET, precision_bits=K_DEFAULT_PRECISION_BUDGET_BITS, proof_attempts=K_DEFAULT_PROOF_ATTEMPT_BUDGET)


# CEP:WHAT: Builds a zero-spending record for an untouched budget.
# CEP:WHY: Callers that have not spent anything need the identity element of remaining().
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: none.
# CEP:COST: Constant.
# CEP:EVIDENCE: tests/test_controller.py::test_budget_remaining_and_exhaustion.
# CEP:SECURITY: no untrusted input.
def no_spending():
    return SpentRecord(time_spent_seconds=0.0, memory_used_bytes=0, iterations_used=0, samples_used=0, precision_bits_used=0, proof_attempts_used=0)
