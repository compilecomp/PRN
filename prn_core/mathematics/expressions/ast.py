# CEP:FILE: prn_core/mathematics/expressions/ast.py
# CEP:WHAT: The immutable typed expression AST: exact rational literals, typed variables, negation and absolute value, the four arithmetic operations, integer powers, and the real-domain functions sqrt and log, plus the typing judgment, the well-typedness checker, free-variable collection, capture-free substitution, the unambiguous pretty-printer, and size and depth measures.
# CEP:WHY: design.md section 13 requires a typed expression representation that preserves type information and domain restrictions, and design.md section 52 (Phase 2) makes the typed AST the first mathematical foundation of the core.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: infer_type raises TypeError for an unknown node shape; is_well_typed returns False for foreign field types instead of raising; no evaluation happens in this module.
# CEP:ASSUMES: nodes are constructed only through the public dataclass constructors and exponents are Python ints.
# CEP:COST: every utility is linear in node count.
# CEP:EVIDENCE: tests/test_math_expressions.py.
# CEP:SECURITY: no untrusted input.

"""The immutable typed expression AST of the PRN mathematical core.

Design.md section 13: the representation preserves type information and
domain restrictions. Nodes are frozen dataclasses, so structural equality
and hashing are the dataclass operations. Substitution replaces variables
whole; the v0.1 language has no binders, so substitution is capture-free
by construction. Semantic equality (equality by exact evaluation at
rational valuations) lives in symbolic.algebra; this module provides the
structural predicate only, keeping the two notions separate as design.md
section 13.2 requires.
"""

from dataclasses import dataclass
from enum import Enum, auto
from fractions import Fraction
from typing import Union

from prn_core.mathematics.expressions.types import ExprKind
from prn_core.mathematics.expressions.types import K_INTEGER_TYPE
from prn_core.mathematics.expressions.types import K_RATIONAL_TYPE
from prn_core.mathematics.expressions.types import K_REAL_TYPE
from prn_core.mathematics.expressions.types import Type
from prn_core.mathematics.expressions.types import join_kinds
from prn_core.mathematics.expressions.types import join_types


class UnaryOp(Enum):
    """Unary operators of the v0.1 language."""

    NEG = auto()
    ABS = auto()


class BinaryOp(Enum):
    """Binary arithmetic operators of the v0.1 language."""

    ADD = auto()
    SUB = auto()
    MUL = auto()
    DIV = auto()


class FuncName(Enum):
    """Real-domain functions of the v0.1 language."""

    SQRT = auto()
    LOG = auto()


class Binding(Enum):
    """Operator binding tightness used by the pretty-printer."""

    SUM = auto()
    PRODUCT = auto()
    UNARY = auto()
    ATOM = auto()


@dataclass(frozen=True)
class Literal:
    """An exact rational constant."""

    value: Fraction


@dataclass(frozen=True)
class Var:
    """A typed variable."""

    name: str
    type: Type


@dataclass(frozen=True)
class Unary:
    """Negation or absolute value of one operand."""

    op: UnaryOp
    operand: "Expr"


@dataclass(frozen=True)
class Binary:
    """One arithmetic operation on two operands."""

    op: BinaryOp
    left: "Expr"
    right: "Expr"


@dataclass(frozen=True)
class Power:
    """An integer power of a base expression."""

    base: "Expr"
    exponent: int


@dataclass(frozen=True)
class FuncCall:
    """A real-domain function application."""

    name: FuncName
    argument: "Expr"


Expr = Union[Literal, Var, Unary, Binary, Power, FuncCall]


# Infix symbols and function spellings of the pretty-printer.
K_OPERATOR_SYMBOLS: dict = {BinaryOp.ADD: " + ", BinaryOp.SUB: " - ", BinaryOp.MUL: " * ", BinaryOp.DIV: " / "}
K_FUNCTION_NAMES: dict = {FuncName.SQRT: "sqrt", FuncName.LOG: "log"}


# CEP:WHAT: Returns the child expressions of a node in evaluation order (atoms have none).
# CEP:WHY: Generic traversal (free variables, substitution, simplification, domain collection) needs one uniform child accessor over the six constructors.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the node is one of the six constructors.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_free_variables_and_substitution.
# CEP:SECURITY: no untrusted input.
def expression_children(expression):
    if isinstance(expression, Unary):
        return (expression.operand,)
    if isinstance(expression, Binary):
        return (expression.left, expression.right)
    if isinstance(expression, Power):
        return (expression.base,)
    if isinstance(expression, FuncCall):
        return (expression.argument,)
    return ()


# CEP:WHAT: Rebuilds a node with replacement children, preserving the operator, the function name, and the exponent metadata.
# CEP:WHY: Bottom-up normalization (design.md section 13.2) rewrites children and reassembles the parent without touching node metadata.
# CEP:STATUS: complete
# CEP:FAILURE: returns the node unchanged for atoms.
# CEP:ASSUMES: the replacement count matches the constructor's child count.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_free_variables_and_substitution.
# CEP:SECURITY: no untrusted input.
def replace_children(expression, new_children):
    if isinstance(expression, Unary):
        return Unary(op=expression.op, operand=new_children[0])
    if isinstance(expression, Binary):
        return Binary(op=expression.op, left=new_children[0], right=new_children[1])
    if isinstance(expression, Power):
        return Power(base=new_children[0], exponent=expression.exponent)
    if isinstance(expression, FuncCall):
        return FuncCall(name=expression.name, argument=new_children[0])
    return expression


# CEP:WHAT: Collects the names of all variables of an expression as a sorted tuple.
# CEP:WHY: design.md section 12 (variable and type context) and the valuation-based checks need the exact free-variable set of an expression.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: linear in node count.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_free_variables_and_substitution.
# CEP:SECURITY: no untrusted input.
def free_variables(expression):
    names = set()
    if isinstance(expression, Var):
        names.add(expression.name)
    for child in expression_children(expression):
        names.update(free_variables(child))
    return tuple(sorted(names))


# CEP:WHAT: Substitutes variables by name with replacement expressions, rebuilding the tree bottom-up.
# CEP:WHY: design.md section 14 lists substitution among the symbolic capabilities; the v0.1 language has no binders, so the substitution is capture-free by construction.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: replacements map variable names to expressions.
# CEP:COST: linear in node count.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_free_variables_and_substitution.
# CEP:SECURITY: no untrusted input.
def substitute_variables(expression, replacements):
    if isinstance(expression, Var) and expression.name in replacements:
        return replacements[expression.name]
    new_children = []
    for child in expression_children(expression):
        new_children.append(substitute_variables(child, replacements))
    return replace_children(expression, tuple(new_children))


# CEP:WHAT: Counts the nodes of the expression tree.
# CEP:WHY: Rewrite termination arguments and the simplifier's pass bound are stated in node count.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: linear in node count.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_free_variables_and_substitution.
# CEP:SECURITY: no untrusted input.
def expression_size(expression):
    total = 1
    for child in expression_children(expression):
        total += expression_size(child)
    return total


# CEP:WHAT: Measures the nesting depth of the expression tree (an atom has depth one).
# CEP:WHY: Depth bounds recursive rendering and simplification work per node.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: linear in node count.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_free_variables_and_substitution.
# CEP:SECURITY: no untrusted input.
def expression_depth(expression):
    children = expression_children(expression)
    if not children:
        return 1
    return 1 + max(expression_depth(child) for child in children)


# CEP:ID: CS-043
# CEP:WHAT: The typing judgment of the AST: computes the Type of an expression by the lattice rules (integer operations stay exact; division and negative powers widen to at least rational; sqrt and log land in the reals).
# CEP:WHY: design.md section 13 requires the representation to preserve type information, and the lattice rules of expressions.types decide how exactness widens through compound expressions; a negative integer power is a division in disguise, so widening it the same way keeps the judgment sound (the value of x to the minus one over integer x is rational, never integer).
# CEP:STATUS: complete
# CEP:FAILURE: raises TypeError for a node shape outside the six constructors.
# CEP:ASSUMES: Var nodes carry their declared Type; literals are exact Fractions; exponents are Python ints.
# CEP:COST: linear in node count.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_infer_type_rules and tests/test_math_expressions.py::test_negative_power_widens_type_to_rational.
# CEP:SECURITY: no untrusted input.
def infer_type(expression):
    if isinstance(expression, Literal):
        if expression.value.denominator == 1:
            return K_INTEGER_TYPE
        return K_RATIONAL_TYPE
    if isinstance(expression, Var):
        return expression.type
    if isinstance(expression, Unary):
        return infer_type(expression.operand)
    if isinstance(expression, Binary):
        left = infer_type(expression.left)
        right = infer_type(expression.right)
        if expression.op is BinaryOp.DIV:
            widened = join_kinds(join_kinds(left.kind, right.kind), ExprKind.RATIONAL)
            return Type(kind=widened)
        return join_types(left, right)
    if isinstance(expression, Power):
        base_type = infer_type(expression.base)
        if expression.exponent < 0:
            widened = join_kinds(base_type.kind, ExprKind.RATIONAL)
            return Type(kind=widened)
        return base_type
    if isinstance(expression, FuncCall):
        return K_REAL_TYPE
    raise TypeError("unknown node shape in infer_type")


# CEP:ID: CS-044
# CEP:WHAT: The well-typedness checker: validates that every node is one of the six constructors with correctly typed fields, recursively.
# CEP:WHY: design.md section 13 keeps type information in the representation; this checker is the mechanical gate that rejects foreign field types (for example a non-int exponent or a non-Fraction literal) instead of letting them flow into evaluation.
# CEP:STATUS: complete
# CEP:FAILURE: returns False for the first violation found; never raises.
# CEP:ASSUMES: the typing rules themselves are computed by infer_type; this check covers constructor and field integrity.
# CEP:COST: linear in node count.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_is_well_typed_flags_foreign_shapes.
# CEP:SECURITY: no untrusted input.
def is_well_typed(expression):
    if isinstance(expression, Literal):
        return isinstance(expression.value, Fraction)
    if isinstance(expression, Var):
        return isinstance(expression.name, str) and isinstance(expression.type, Type)
    if isinstance(expression, Unary):
        return isinstance(expression.op, UnaryOp) and is_well_typed(expression.operand)
    if isinstance(expression, Binary):
        return isinstance(expression.op, BinaryOp) and is_well_typed(expression.left) and is_well_typed(expression.right)
    if isinstance(expression, Power):
        return isinstance(expression.exponent, int) and is_well_typed(expression.base)
    if isinstance(expression, FuncCall):
        return isinstance(expression.name, FuncName) and is_well_typed(expression.argument)
    return False


# CEP:WHAT: Structural equality predicate: True when the two trees are the same node for node.
# CEP:WHY: design.md section 13.2 separates syntactic from semantic equality; this is the syntactic half, kept explicit instead of relying on bare operator use at call sites.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: both operands are AST nodes.
# CEP:COST: proportional to the shared prefix.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_structural_equality_and_hash.
# CEP:SECURITY: no untrusted input.
def structurally_equal(left, right):
    return left == right


# CEP:WHAT: The binding tightness of a node for the pretty-printer (sum-level, product-level, unary-level, or atomic).
# CEP:WHY: Precedence-aware parenthesization needs a total binding order over the constructors.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the node is one of the six constructors.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_render_expression_is_unambiguous.
# CEP:SECURITY: no untrusted input.
def _node_binding(expression):
    if isinstance(expression, (Literal, Var, FuncCall)):
        return Binding.ATOM
    if isinstance(expression, Unary):
        if expression.op is UnaryOp.ABS:
            return Binding.ATOM
        return Binding.SUM
    if isinstance(expression, Power):
        return Binding.PRODUCT
    return _binary_binding(expression.op)


# CEP:WHAT: The binding level of one binary operator.
# CEP:WHY: Addition and subtraction bind looser than multiplication and division in the rendering grammar.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the operator is a BinaryOp member.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_render_expression_is_unambiguous.
# CEP:SECURITY: no untrusted input.
def _binary_binding(op):
    if op is BinaryOp.ADD or op is BinaryOp.SUB:
        return Binding.SUM
    return Binding.PRODUCT


# CEP:WHAT: Renders a child node, parenthesizing it when its binding sits strictly below the threshold.
# CEP:WHY: Loose operands (same or tighter binding than the parent) need no parentheses; this is the lenient side of the rendering grammar.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the child is one of the six constructors.
# CEP:COST: linear in child node count.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_render_expression_is_unambiguous.
# CEP:SECURITY: no untrusted input.
def _render_child_below(child, threshold):
    text = _render_node(child)
    if _node_binding(child).value < threshold.value:
        return "(" + text + ")"
    return text


# CEP:WHAT: Renders a child node, parenthesizing it when its binding sits at or below the threshold.
# CEP:WHY: Right operands of subtraction and division are non-associative positions: equal binding must be parenthesized so the string keeps exactly one parse.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the child is one of the six constructors.
# CEP:COST: linear in child node count.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_render_expression_is_unambiguous.
# CEP:SECURITY: no untrusted input.
def _render_child_at_or_below(child, threshold):
    text = _render_node(child)
    if _node_binding(child).value <= threshold.value:
        return "(" + text + ")"
    return text


# CEP:ID: CS-045
# CEP:WHAT: Renders one node with precedence-aware parentheses so the produced string has exactly one conventional parse.
# CEP:WHY: design.md section 13 requires an inspectable expression representation; ambiguous rendering would hide the structural differences that the equality checks and diagnostics rely on.
# CEP:STATUS: complete
# CEP:FAILURE: none; nodes outside the six constructors cannot be produced through the public constructors.
# CEP:ASSUMES: the node is one of the six constructors.
# CEP:COST: linear in node count.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_render_expression_is_unambiguous.
# CEP:SECURITY: no untrusted input.
def _render_node(expression):
    if isinstance(expression, Literal):
        return str(expression.value)
    if isinstance(expression, Var):
        return expression.name
    if isinstance(expression, Unary) and expression.op is UnaryOp.ABS:
        return "abs(" + _render_node(expression.operand) + ")"
    if isinstance(expression, Unary):
        return "-" + _render_child_below(expression.operand, Binding.PRODUCT)
    if isinstance(expression, Binary):
        return _render_binary_node(expression)
    if isinstance(expression, Power):
        return _render_child_below(expression.base, Binding.UNARY) + "^" + str(expression.exponent)
    return K_FUNCTION_NAMES[expression.name] + "(" + _render_node(expression.argument) + ")"


# CEP:WHAT: Renders one binary node: left operand lenient, right operand parenthesized at equal binding for the non-associative subtraction and division.
# CEP:WHY: Equal-binding right operands of subtraction and division change meaning if left unparenthesized, so the strict threshold keeps the string unambiguous.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the node is a Binary.
# CEP:COST: linear in operand node counts.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_render_expression_is_unambiguous.
# CEP:SECURITY: no untrusted input.
def _render_binary_node(expression):
    symbol = K_OPERATOR_SYMBOLS[expression.op]
    binding = _binary_binding(expression.op)
    left = _render_child_below(expression.left, binding)
    if expression.op is BinaryOp.SUB or expression.op is BinaryOp.DIV:
        right = _render_child_at_or_below(expression.right, binding)
        return left + symbol + right
    right = _render_child_below(expression.right, binding)
    return left + symbol + right


# CEP:WHAT: Pretty-prints an expression to an unambiguous string.
# CEP:WHY: design.md section 13.2 keeps normalized forms inspectable; the renderer is the single entry point used by diagnostics and tests.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the expression is one of the six constructors.
# CEP:COST: linear in node count.
# CEP:EVIDENCE: tests/test_math_expressions.py::test_render_expression_is_unambiguous.
# CEP:SECURITY: no untrusted input.
def render_expression(expression):
    return _render_node(expression)
