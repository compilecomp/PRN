# CEP:FILE: prn_core/mathematics/formal/verification.py
# CEP:WHAT: Rewrite-rule verification over the ordered-field fragment of Rat: a tokenizer and recursive-descent parser for the documented expression grammar, a translator to Lean, the rewrite-rule statement builder, the verify_rewrite_rule kernel hook, and the shipped section 60 regression proof.
# CEP:WHY: design.md section 21 lists soundness of rewrite rules as a formalization target and section 60 fixes the domain-preservation regression (x*x - 1)/(x - 1) = x + 1 guarded by x ≠ 1; this module is the Python-side hook the JAX and symbolic code calls, and a rule never becomes Proven unless the kernel accepted the file (design.md sections 18 and 55).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Text outside the fragment raises UnsupportedExpressionError inside the module and surfaces as an UNSUPPORTED outcome; a kernel rejection surfaces as UNKNOWN with the compiler's first error line; a missing proof hint is UNKNOWN; only kernel acceptance is PROVEN.
# CEP:ASSUMES: The single variable of the fragment is x over Rat; integer literals are exact rationals; power exponents are non-negative integers no larger than the translatable limit.
# CEP:COST: One bounded lake env lean subprocess per verification attempt.
# CEP:EVIDENCE: tests/test_lean_interface.py (the Proven, Unknown, and Unsupported branches of verify_rewrite_rule).
# CEP:SECURITY: No subprocess of its own; delegates every kernel contact to prn_core.mathematics.formal.lean_interface.check_claim, whose CEP:SECURITY field documents the exact process execution.

"""Rewrite-rule verification for the ordered-field fragment of Rat.

The expression text grammar accepted by this module is::

    equation    := expression "=" expression
    expression   := term (("+" | "-") term)*
    term         := factor (("*" | "/") factor)*
    factor       := "-" factor | power
    power        := atom ["^" nonnegative-integer]
    atom         := "(" expression ")" | "abs" "(" expression ")"
                   | variable | integer
    variable     := "x"
    integer      := digit+ (an exact rational literal)
    condition    := expression ("=" | "≠" | "!=") expression

Every equation is translated into the Lean statement

    ∀ x : Rat, (condition) → ... → ((source) = (target))

and handed to the kernel through lean_interface.check_claim together with a
caller-supplied proof hint. The shipped worked example is the design.md
section 60 regression::

    verify_rewrite_rule(
        "(x * x - 1) / (x - 1) = x + 1",
        conditions=["x ≠ 1"],
        proof_hint=K_SECTION60_PROOF_SCRIPT,
    )

whose statement is ``∀ x : Rat, (x ≠ 1) → (((x * x) - 1) / (x - 1)) = (x + 1)``
over Rat with the kernel-checked manual normalization proof kept in the
module constant below.
"""

import dataclasses

from prn_core.mathematics.formal import lean_interface
from prn_core.mathematics.formal.lean_interface import VerificationOutcome
from prn_core.mathematics.formal.lean_interface import VerificationStatus
from prn_core.mathematics.formal.lean_interface import check_claim

# Kind tag of an integer literal token.
K_TOKEN_INTEGER: str = "integer"

# Kind tag of an identifier token.
K_TOKEN_IDENTIFIER: str = "identifier"

# Kind tag of an operator token.
K_TOKEN_OPERATOR: str = "operator"

# The single-character operator symbols of the fragment.
K_SINGLE_CHARACTER_OPERATORS: str = "+-*/^()"

# The ASCII not-equals spelling accepted in condition text.
K_ASCII_NOT_EQUALS: str = "!="

# The Unicode not-equals spelling accepted in condition text.
K_UNICODE_NOT_EQUALS: str = "≠"

# The canonical not-equals operator of the fragment.
K_NOT_EQUALS: str = "≠"

# The equals operator of the fragment.
K_EQUALS: str = "="

# The unary minus operator of the fragment.
K_UNARY_MINUS: str = "-"

# The power operator of the fragment.
K_POWER_OPERATOR: str = "^"

# The opening parenthesis of the fragment.
K_OPEN_PARENTHESIS: str = "("

# The closing parenthesis of the fragment.
K_CLOSE_PARENTHESIS: str = ")"

# The absolute-value function name of the fragment.
K_ABSOLUTE_FUNCTION: str = "abs"

# The only variable of the fragment.
K_VARIABLE_NAME: str = "x"

# Additive operators at the expression level.
K_ADDITIVE_OPERATORS: list = ["+", "-"]

# Multiplicative operators at the term level.
K_MULTIPLICATIVE_OPERATORS: list = ["*", "/"]

# Operators allowed inside a condition.
K_CONDITION_OPERATORS: list = [K_EQUALS, K_NOT_EQUALS]

# Largest power exponent the translator expands into repeated multiplication.
K_MAXIMUM_TRANSLATABLE_EXPONENT: int = 4

# Header of the translated statement: one variable over Rat.
K_FOR_ALL_HEADER: str = "∀ x : Rat, "

# Default name of a rewrite rule in diagnostics.
K_DEFAULT_RULE_NAME: str = "prn_rewrite_rule"

# Node tag of an integer literal.
K_NODE_LITERAL: str = "literal"

# Node tag of the variable.
K_NODE_VARIABLE: str = "variable"

# Node tag of a binary operation.
K_NODE_BINARY: str = "binary"

# Node tag of a negation.
K_NODE_NEGATE: str = "negate"

# Node tag of an absolute value.
K_NODE_ABSOLUTE: str = "absolute"

# Node tag of a power with an integer exponent.
K_NODE_POWER: str = "power"

# Default rule name of the shipped section 60 regression.
K_SECTION60_RULE_NAME: str = "section60_rational_rewrite"

# The section 60 regression equation of design.md (x*x - 1)/(x - 1) = x + 1.
K_SECTION60_EQUATION: str = "(x * x - 1) / (x - 1) = x + 1"

# The domain condition of the section 60 regression.
K_SECTION60_CONDITIONS: list = ["x ≠ 1"]

# The kernel-checked Lean proof of the section 60 regression over Rat, written
# at a column-zero baseline (lean_interface indents it uniformly).
K_SECTION60_PROOF_SCRIPT: str = (
    "intro x hx\n"
    "have hne : x - 1 ≠ 0 := by\n"
    "  intro hzero\n"
    "  apply hx\n"
    "  calc x = x - 1 + 1 := by rw [Rat.sub_add_cancel]\n"
    "    _ = 0 + 1 := by rw [hzero]\n"
    "    _ = 1 := Rat.zero_add 1\n"
    "have expand : x * x - 1 = (x + 1) * (x - 1) := by\n"
    "  rw [Rat.sub_eq_add_neg, Rat.sub_eq_add_neg, Rat.mul_add, Rat.add_mul,\n"
    "      Rat.mul_neg, Rat.mul_one, Rat.neg_add, Rat.one_mul,\n"
    "      Rat.add_assoc, ← Rat.add_assoc x (-x) (-1), Rat.add_neg_cancel,\n"
    "      Rat.zero_add]\n"
    "rw [expand, Rat.mul_div_cancel hne]"
)


class UnsupportedExpressionError(ValueError):
    """Raised when text leaves the documented ordered-field fragment."""


@dataclasses.dataclass
class RewriteRule:
    """One rewrite rule: source and target expression text plus conditions."""

    name: str
    source_expr_text: str
    target_expr_text: str
    conditions: list


# CEP:ID: CS-088
# CEP:WHAT: Tokenizes expression text into (kind, value) pairs of the fragment.
# CEP:WHY: The recursive-descent parser consumes tokens, so tokenization is the first stage of the documented grammar; anything outside the token set is an explicit fragment violation.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError on any character outside digits, letters, and the operator symbols.
# CEP:ASSUMES: The text is ASCII operator symbols plus the Unicode not-equals sign and whitespace.
# CEP:COST: Linear in the text length.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_rewrite_outside_fragment_is_unsupported.
# CEP:SECURITY: No subprocess; pure in-memory scanning.
def tokenize(text):
    tokens = []
    position = 0
    while position < len(text):
        character = text[position]
        if character.isspace():
            position += 1
            continue
        if character.isdigit():
            digits = []
            while position < len(text) and text[position].isdigit():
                digits.append(text[position])
                position += 1
            tokens.append((K_TOKEN_INTEGER, "".join(digits)))
            continue
        if character.isalpha():
            letters = []
            while position < len(text) and text[position].isalpha():
                letters.append(text[position])
                position += 1
            tokens.append((K_TOKEN_IDENTIFIER, "".join(letters)))
            continue
        if text.startswith(K_ASCII_NOT_EQUALS, position):
            tokens.append((K_TOKEN_OPERATOR, K_NOT_EQUALS))
            position += len(K_ASCII_NOT_EQUALS)
            continue
        if character in K_SINGLE_CHARACTER_OPERATORS:
            tokens.append((K_TOKEN_OPERATOR, character))
            position += 1
            continue
        if character == K_UNICODE_NOT_EQUALS:
            tokens.append((K_TOKEN_OPERATOR, K_NOT_EQUALS))
            position += 1
            continue
        if character == K_EQUALS:
            tokens.append((K_TOKEN_OPERATOR, K_EQUALS))
            position += 1
            continue
        raise UnsupportedExpressionError(
            f"unexpected character in expression text: {character}"
        )
    return tokens


# CEP:WHAT: Returns the kind of the token at the cursor, or an empty string past the end.
# CEP:WHY: The parser needs an end-of-input sentinel that no real token kind collides with.
# CEP:STATUS: complete
# CEP:FAILURE: None; past-the-end yields an empty string.
# CEP:ASSUMES: Tokens are (kind, value) pairs.
# CEP:COST: Constant.
# CEP:EVIDENCE: Every parser branch uses this peek.
# CEP:SECURITY: No untrusted input.
def _peek_kind(tokens, cursor):
    if cursor >= len(tokens):
        return ""
    return tokens[cursor][0]


# CEP:WHAT: Returns the value of the token at the cursor, or an empty string past the end.
# CEP:WHY: The parser needs an end-of-input sentinel that no real token value collides with.
# CEP:STATUS: complete
# CEP:FAILURE: None; past-the-end yields an empty string.
# CEP:ASSUMES: Tokens are (kind, value) pairs.
# CEP:COST: Constant.
# CEP:EVIDENCE: Every parser branch uses this peek.
# CEP:SECURITY: No untrusted input.
def _peek_value(tokens, cursor):
    if cursor >= len(tokens):
        return ""
    return tokens[cursor][1]


# CEP:WHAT: Parses an expression: additive level of the grammar.
# CEP:WHY: The equation and condition grammar both recurse through this entry point.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError propagates from the deeper levels.
# CEP:ASSUMES: Tokens come from tokenize.
# CEP:COST: Linear in the token count.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_section60_rewrite_rule_proven.
# CEP:SECURITY: No untrusted input.
def _parse_expression(tokens, cursor):
    node, cursor = _parse_term(tokens, cursor)
    while _peek_value(tokens, cursor) in K_ADDITIVE_OPERATORS:
        operator = tokens[cursor][1]
        cursor += 1
        right_node, cursor = _parse_term(tokens, cursor)
        node = (K_NODE_BINARY, operator, node, right_node)
    return node, cursor


# CEP:WHAT: Parses a term: the multiplicative level of the grammar.
# CEP:WHY: Multiplication, division, and their precedence relative to addition are part of the documented grammar.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError propagates from the deeper levels.
# CEP:ASSUMES: Tokens come from tokenize.
# CEP:COST: Linear in the token count.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_section60_rewrite_rule_proven.
# CEP:SECURITY: No untrusted input.
def _parse_term(tokens, cursor):
    node, cursor = _parse_factor(tokens, cursor)
    while _peek_value(tokens, cursor) in K_MULTIPLICATIVE_OPERATORS:
        operator = tokens[cursor][1]
        cursor += 1
        right_node, cursor = _parse_factor(tokens, cursor)
        node = (K_NODE_BINARY, operator, node, right_node)
    return node, cursor


# CEP:WHAT: Parses a factor: unary negation or a power.
# CEP:WHY: The grammar distinguishes unary minus from subtraction; negation binds tighter than the multiplicative level.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError propagates from the deeper levels.
# CEP:ASSUMES: Tokens come from tokenize.
# CEP:COST: Constant per factor.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_section60_rewrite_rule_proven.
# CEP:SECURITY: No untrusted input.
def _parse_factor(tokens, cursor):
    if _peek_value(tokens, cursor) == K_UNARY_MINUS:
        cursor += 1
        inner_node, cursor = _parse_factor(tokens, cursor)
        return (K_NODE_NEGATE, inner_node), cursor
    return _parse_power(tokens, cursor)


# CEP:WHAT: Parses a power: a base atom with an optional integer exponent.
# CEP:WHY: The grammar exposes exponentiation at the tightest non-atom level so translation can expand it into repeated multiplication.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError when the exponent is missing.
# CEP:ASSUMES: Exponents are non-negative integers.
# CEP:COST: Constant per power.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_rewrite_outside_fragment_is_unsupported.
# CEP:SECURITY: No untrusted input.
def _parse_power(tokens, cursor):
    base_node, cursor = _parse_atom(tokens, cursor)
    if _peek_value(tokens, cursor) == K_POWER_OPERATOR:
        cursor += 1
        exponent_value, cursor = _parse_unsigned_integer(tokens, cursor)
        return (K_NODE_POWER, base_node, exponent_value), cursor
    return base_node, cursor


# CEP:WHAT: Parses one non-negative integer token.
# CEP:WHY: Power exponents are the only place the grammar requires a bare integer.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError when the token at the cursor is not an integer.
# CEP:ASSUMES: The integer fits in machine arithmetic.
# CEP:COST: Constant.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_rewrite_outside_fragment_is_unsupported.
# CEP:SECURITY: No untrusted input.
def _parse_unsigned_integer(tokens, cursor):
    if _peek_kind(tokens, cursor) != K_TOKEN_INTEGER:
        raise UnsupportedExpressionError(
            "the power operator requires an integer exponent"
        )
    value = int(tokens[cursor][1])
    cursor += 1
    return value, cursor


# CEP:ID: CS-089
# CEP:WHAT: Parses an atom: a parenthesized expression, an absolute-value call, the variable, or an integer literal.
# CEP:WHY: Atoms are the leaves of the grammar; every identifier other than the variable and abs is an explicit fragment violation.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError on an unclosed parenthesis, an unsupported identifier, or an unexpected token.
# CEP:ASSUMES: Tokens come from tokenize.
# CEP:COST: Constant per atom.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_rewrite_outside_fragment_is_unsupported.
# CEP:SECURITY: No untrusted input.
def _parse_atom(tokens, cursor):
    if _peek_value(tokens, cursor) == K_OPEN_PARENTHESIS:
        cursor += 1
        inner_node, cursor = _parse_expression(tokens, cursor)
        if _peek_value(tokens, cursor) != K_CLOSE_PARENTHESIS:
            raise UnsupportedExpressionError("unclosed parenthesis")
        cursor += 1
        return inner_node, cursor
    if _peek_value(tokens, cursor) == K_ABSOLUTE_FUNCTION:
        cursor += 1
        if _peek_value(tokens, cursor) != K_OPEN_PARENTHESIS:
            raise UnsupportedExpressionError("abs requires a parenthesis")
        cursor += 1
        inner_node, cursor = _parse_expression(tokens, cursor)
        if _peek_value(tokens, cursor) != K_CLOSE_PARENTHESIS:
            raise UnsupportedExpressionError("unclosed parenthesis in abs")
        cursor += 1
        return (K_NODE_ABSOLUTE, inner_node), cursor
    if _peek_kind(tokens, cursor) == K_TOKEN_IDENTIFIER:
        if tokens[cursor][1] != K_VARIABLE_NAME:
            raise UnsupportedExpressionError(
                f"unsupported identifier: {tokens[cursor][1]}"
            )
        cursor += 1
        return (K_NODE_VARIABLE,), cursor
    if _peek_kind(tokens, cursor) == K_TOKEN_INTEGER:
        value = int(tokens[cursor][1])
        cursor += 1
        return (K_NODE_LITERAL, value), cursor
    raise UnsupportedExpressionError(
        "expected a number, the variable, a parenthesis, or abs"
    )


# CEP:WHAT: Parses one expression text into a node, rejecting trailing tokens.
# CEP:WHY: A half-consumed expression is a fragment violation, not an accepted expression.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError on trailing tokens or grammar violations.
# CEP:ASSUMES: The text is one expression of the fragment.
# CEP:COST: Linear in the text length.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_section60_rewrite_rule_proven.
# CEP:SECURITY: No untrusted input.
def parse_expression_text(text):
    tokens = tokenize(text)
    node, cursor = _parse_expression(tokens, 0)
    if cursor != len(tokens):
        raise UnsupportedExpressionError(f"unexpected trailing tokens in: {text}")
    return node


# CEP:WHAT: Parses one equation text into its source and target nodes.
# CEP:WHY: Rewrite rules are equalities; the equation split is the entry point of verify_rewrite_rule.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError when the equals sign or an operand is missing.
# CEP:ASSUMES: The text is one equation of the fragment.
# CEP:COST: Linear in the text length.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_section60_rewrite_rule_proven.
# CEP:SECURITY: No untrusted input.
def parse_equation_text(text):
    tokens = tokenize(text)
    source_node, cursor = _parse_expression(tokens, 0)
    if _peek_value(tokens, cursor) != K_EQUALS:
        raise UnsupportedExpressionError("an equation needs one top-level equals sign")
    cursor += 1
    target_node, cursor = _parse_expression(tokens, cursor)
    if cursor != len(tokens):
        raise UnsupportedExpressionError(f"unexpected trailing tokens in: {text}")
    return source_node, target_node


# CEP:ID: CS-090
# CEP:WHAT: Parses one condition text into (left node, operator, right node).
# CEP:WHY: Rewrite-rule conditions are guarded comparisons; the parse keeps the operator so translation can distinguish equality from disequality.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError when the comparison operator or an operand is missing.
# CEP:ASSUMES: The text is one condition of the fragment.
# CEP:COST: Linear in the text length.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_section60_rewrite_rule_proven (the x ≠ 1 guard).
# CEP:SECURITY: No untrusted input.
def parse_condition_text(text):
    tokens = tokenize(text)
    left_node, cursor = _parse_expression(tokens, 0)
    operator = _peek_value(tokens, cursor)
    if operator not in K_CONDITION_OPERATORS:
        raise UnsupportedExpressionError("a condition needs an equals sign or a not-equals sign")
    cursor += 1
    right_node, cursor = _parse_expression(tokens, cursor)
    if cursor != len(tokens):
        raise UnsupportedExpressionError(f"unexpected trailing tokens in: {text}")
    return left_node, operator, right_node


# CEP:WHAT: Translates a power node into repeated multiplication over Rat.
# CEP:WHY: The fragment avoids power instances over Rat by expanding small integer exponents; larger ones are explicit fragment violations.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError when the exponent exceeds the translatable limit.
# CEP:ASSUMES: The exponent is a non-negative integer.
# CEP:COST: Linear in the exponent (bounded by the limit).
# CEP:EVIDENCE: tests/test_lean_interface.py::test_rewrite_outside_fragment_is_unsupported.
# CEP:SECURITY: No untrusted input.
def translate_power(base_node, exponent):
    if exponent > K_MAXIMUM_TRANSLATABLE_EXPONENT:
        raise UnsupportedExpressionError(f"exponent {exponent} exceeds the translatable fragment")
    if exponent == 0:
        return "(1)"
    base_text = f"({translate_expression(base_node)})"
    if exponent == 1:
        return base_text
    factors = [base_text] * exponent
    return "(" + " * ".join(factors) + ")"


# CEP:ID: CS-091
# CEP:WHAT: Translates one expression node into fully parenthesized Lean term text over Rat.
# CEP:WHY: The kernel consumes the translated statement; full parenthesization makes the translation a deterministic pure function of the parse tree.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError on an unknown node kind.
# CEP:ASSUMES: Nodes come from the parser of this module.
# CEP:COST: Linear in the node count.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_section60_rewrite_rule_proven.
# CEP:SECURITY: No untrusted input.
def translate_expression(node):
    kind = node[0]
    if kind == K_NODE_LITERAL:
        return str(node[1])
    if kind == K_NODE_VARIABLE:
        return K_VARIABLE_NAME
    if kind == K_NODE_BINARY:
        _, operator, left_node, right_node = node
        left_text = translate_expression(left_node)
        right_text = translate_expression(right_node)
        return f"({left_text} {operator} {right_text})"
    if kind == K_NODE_NEGATE:
        _, inner_node = node
        return f"-({translate_expression(inner_node)})"
    if kind == K_NODE_ABSOLUTE:
        _, inner_node = node
        return f"Rat.abs ({translate_expression(inner_node)})"
    if kind == K_NODE_POWER:
        _, base_node, exponent = node
        return translate_power(base_node, exponent)
    raise UnsupportedExpressionError(f"unsupported expression node: {kind}")


# CEP:WHAT: Translates one condition triple into a parenthesized Lean equality or disequality.
# CEP:WHY: Rewrite-rule guards become implication hypotheses over Rat.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError propagates from expression translation.
# CEP:ASSUMES: The operator is = or ≠.
# CEP:COST: Linear in the node count.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_section60_rewrite_rule_proven (the x ≠ 1 guard).
# CEP:SECURITY: No untrusted input.
def translate_condition(left_node, operator, right_node):
    left_text = translate_expression(left_node)
    right_text = translate_expression(right_node)
    if operator == K_NOT_EQUALS:
        return f"({left_text}) ≠ ({right_text})"
    return f"({left_text}) = ({right_text})"


# CEP:WHAT: Builds the Lean statement of one rewrite rule with its guards.
# CEP:WHY: design.md section 21: the soundness claim of a conditional rewrite rule is the guarded equality over the ordered field.
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedExpressionError propagates from translation.
# CEP:ASSUMES: Condition triples come from parse_condition_text.
# CEP:COST: Linear in the node count.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_section60_rewrite_rule_proven.
# CEP:SECURITY: No untrusted input.
def build_rewrite_statement(source_node, target_node, condition_triples):
    guards = [translate_condition(*triple) for triple in condition_triples]
    source_text = translate_expression(source_node)
    target_text = translate_expression(target_node)
    implication_parts = guards + [f"({source_text}) = ({target_text})"]
    return K_FOR_ALL_HEADER + " → ".join(implication_parts)


# CEP:ID: CS-092
# CEP:WHAT: Verifies one rewrite rule: parses the equation and conditions, builds the guarded Lean statement over Rat, and asks the kernel to accept the caller-supplied proof.
# CEP:WHY: design.md section 21 makes rewrite-rule soundness a formalization target and section 18 makes kernel acceptance the only path to Proven; this is the hook the JAX and symbolic code calls.
# CEP:STATUS: complete
# CEP:FAILURE: UNSUPPORTED when the text is outside the fragment; UNKNOWN without a proof hint, on kernel rejection, timeout, or sorry warning; PROVEN only on clean kernel acceptance.
# CEP:ASSUMES: The equation and conditions are inside the documented fragment and the proof hint is tactic-script text for the built statement.
# CEP:COST: One bounded subprocess per kernel attempt.
# CEP:EVIDENCE: tests/test_lean_interface.py (the Proven, Unknown, and Unsupported branches).
# CEP:SECURITY: No subprocess of its own; delegates to lean_interface.check_claim.
def verify_rewrite_rule(
    equation_text,
    conditions,
    proof_hint=None,
    rule_name=K_DEFAULT_RULE_NAME,
    executable=lean_interface.K_LAKE_EXECUTABLE,
    timeout=lean_interface.K_COMPILE_TIMEOUT_SECONDS,
    probe=lean_interface.toolchain_available,
):
    try:
        source_node, target_node = parse_equation_text(equation_text)
        condition_triples = [parse_condition_text(text) for text in conditions]
        statement = build_rewrite_statement(source_node, target_node, condition_triples)
    except UnsupportedExpressionError as error:
        return VerificationOutcome(
            statement=equation_text,
            proof="",
            status=VerificationStatus.UNSUPPORTED,
            kernel_accepted=False,
            diagnostics=f"rewrite rule {rule_name} is outside the translatable fragment: {error}",
            artifact_sha256="",
            artifact_source="",
            elapsed_seconds=0.0,
        )
    if proof_hint is None:
        return VerificationOutcome(
            statement=statement,
            proof="",
            status=VerificationStatus.UNKNOWN,
            kernel_accepted=False,
            diagnostics=(
                f"rewrite rule {rule_name} has no proof attempt supplied; "
                "the kernel cannot accept a file without a proof term"
            ),
            artifact_sha256="",
            artifact_source="",
            elapsed_seconds=0.0,
        )
    return check_claim(
        statement,
        proof_hint,
        executable=executable,
        timeout=timeout,
        probe=probe,
    )


# CEP:ID: CS-183
# CEP:WHAT: Verifies one RewriteRule record with a proof hint.
# CEP:WHY: Callers that hold structured rules need the same trust boundary as text callers.
# CEP:STATUS: complete
# CEP:FAILURE: See verify_rewrite_rule.
# CEP:ASSUMES: The rule's text fields are inside the fragment.
# CEP:COST: One bounded subprocess per kernel attempt.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_section60_rewrite_rule_proven (same path).
# CEP:SECURITY: Delegates to verify_rewrite_rule; no subprocess of its own.
def verify_rule(
    rule,
    proof_hint=None,
    executable=lean_interface.K_LAKE_EXECUTABLE,
    timeout=lean_interface.K_COMPILE_TIMEOUT_SECONDS,
    probe=lean_interface.toolchain_available,
):
    equation = f"{rule.source_expr_text} = {rule.target_expr_text}"
    return verify_rewrite_rule(
        equation,
        list(rule.conditions),
        proof_hint=proof_hint,
        rule_name=rule.name,
        executable=executable,
        timeout=timeout,
        probe=probe,
    )


# CEP:ID: CS-103
# CEP:WHAT: Runs the shipped design.md section 60 regression: the guarded rational rewrite rule with the kernel-checked proof kept in this module.
# CEP:WHY: design.md section 60 fixes the domain-preservation regression (x*x - 1)/(x - 1) = x + 1 with the condition x ≠ 1; shipping the proof as a worked example keeps the regression executable.
# CEP:STATUS: complete
# CEP:FAILURE: UNKNOWN or UNSUPPORTED exactly when the kernel cannot accept the shipped proof; PROVEN when it does.
# CEP:ASSUMES: The pinned Lean toolchain and the formal/ package are the checker.
# CEP:COST: One bounded subprocess.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_section60_rewrite_rule_proven.
# CEP:SECURITY: Delegates to verify_rewrite_rule; no subprocess of its own.
def verify_section60_regression(
    executable=lean_interface.K_LAKE_EXECUTABLE,
    timeout=lean_interface.K_COMPILE_TIMEOUT_SECONDS,
    probe=lean_interface.toolchain_available,
):
    return verify_rewrite_rule(
        K_SECTION60_EQUATION,
        conditions=list(K_SECTION60_CONDITIONS),
        proof_hint=K_SECTION60_PROOF_SCRIPT,
        rule_name=K_SECTION60_RULE_NAME,
        executable=executable,
        timeout=timeout,
        probe=probe,
    )
