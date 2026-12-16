# CEP:FILE: prn_core/mathematics/expressions/types.py
# CEP:WHAT: The numeric type lattice of the expression core: the ExprKind total order (INTEGER, then RATIONAL, then REAL), the Type record carrying a kind plus an optional domain note, and the lattice join and containment test used to type compound expressions.
# CEP:WHY: design.md section 13 requires the expression representation to preserve type information, and design.md section 52 (Phase 2) names the typed expression AST with exact integer and rational arithmetic as the first mathematical foundation; the lattice encodes that exactness only widens and never silently narrows.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; pure ordering and record construction with no evaluation.
# CEP:ASSUMES: kind ordering follows the auto() member values assigned in declaration order (INTEGER, RATIONAL, REAL).
# CEP:COST: constant-time comparisons per operation.
# CEP:EVIDENCE: tests/test_math_expressions.py.
# CEP:SECURITY: no untrusted input.

"""Numeric kinds and the type lattice of the PRN expression core.

Rule (design.md section 13): types preserve domain semantics. The lattice
orders numeric exactness only: INTEGER sits below RATIONAL, which sits
below REAL. Joining types widens the kind and never removes a restriction;
domain restrictions themselves are tracked as DomainCondition objects (see
expressions.domains) and never silently folded into a Type.
"""

from dataclasses import dataclass
from enum import Enum, auto


class ExprKind(Enum):
    """Numeric kinds totally ordered INTEGER, then RATIONAL, then REAL."""

    INTEGER = auto()
    RATIONAL = auto()
    REAL = auto()


@dataclass(frozen=True)
class Type:
    """A numeric type: a kind plus an optional domain note."""

    kind: ExprKind
    domain_note: str = ""


# Shared singleton types, one per kind (immutable, safe to reuse).
K_INTEGER_TYPE: Type = Type(kind=ExprKind.INTEGER)
K_RATIONAL_TYPE: Type = Type(kind=ExprKind.RATIONAL)
K_REAL_TYPE: Type = Type(kind=ExprKind.REAL)


# CEP:WHAT: The lattice join of two kinds: the wider kind wins.
# CEP:WHY: design.md section 13.2 requires widening joins so integer arithmetic stays exact until a rational or real operand forces widening.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: member values increase with widening order.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_kind_lattice_orders_kinds.
# CEP:SECURITY: no untrusted input.
def join_kinds(left, right):
    return ExprKind(max(left.value, right.value))


# CEP:WHAT: The lattice join of two Type records: the kind widens and the domain note survives only when both sides carry the same note.
# CEP:WHY: design.md section 13 (types preserve domain semantics): conflicting notes are dropped rather than silently merged, because the authoritative record of a restriction is the DomainCondition set, not the type note.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: both operands are Type records.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_join_types_widens_kind.
# CEP:SECURITY: no untrusted input.
def join_types(left, right):
    joined = Type(kind=join_kinds(left.kind, right.kind))
    if left.domain_note != right.domain_note:
        return joined
    return Type(kind=joined.kind, domain_note=left.domain_note)


# CEP:WHAT: Lattice containment predicate: True when source sits at or below target in the kind order.
# CEP:WHY: Unification and well-typedness checks (design.md section 13) need the order test of the numeric lattice.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: both operands are Type records.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_kind_lattice_orders_kinds.
# CEP:SECURITY: no untrusted input.
def widens_to(source, target):
    return source.kind.value <= target.kind.value
