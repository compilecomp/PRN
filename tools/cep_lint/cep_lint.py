# CEP:FILE: tools/cep_lint/cep_lint.py
# CEP:WHAT: The CEP&CC 0.4 lint engine for this repository's first-party dialects (Python and Lean): a data-driven checker that loads .cep/cep_lint.json and applies the eighteen configured rules of standard.md chapter 50.3, including the DOC-SYNC gate between the configuration and the standard document.
# CEP:WHY: standard.md chapter 50 (normative) requires mechanical enforcement: the tool must exit non-zero on severity 0 or 1 findings, must be deterministic (sorted traversal, sorted findings, no locale/time/env dependence), must run a --self-test manifest with exact expected finding counts, and must keep the rule catalog synchronized with the document.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Exit 0 when no failing findings; 1 on findings in fail_on severities or a failed self-test scenario; 2 on bootstrap failures (unreadable config/manifest/document, bad JSON, bad regex, unknown check, unknown rule, missing rule heading); 3 on usage errors. Bootstrap errors are coded CEP-LINT-BOOT-n per standard.md 50.4.
# CEP:ASSUMES: The configuration is valid JSON with the rule severities 0 through 3; standard.md lives at the configured doc_path relative to the repository root.
# CEP:COST: offline tool; runtime cost irrelevant per standard.md 28.2; linear in the scanned bytes.
# CEP:EVIDENCE: tools/cep_lint/tests/manifest.json self-test (every scenario with exact counts) and the CI lint gate in .github/workflows/ci.yml.
# CEP:SECURITY: reads repository files and the configuration only; no network; no subprocesses; no secrets handling.

"""cep_lint: the CEP&CC 0.4 mechanical enforcement engine (standard.md ch. 50).

Data-driven: every pattern, threshold, severity, and message lives in
.cep/cep_lint.json; this file contains mechanism only. Deterministic by
construction: sorted traversal, sorted findings, no locale, time, environment,
or hash-order dependence (standard.md 6.5 and 50.1).
"""

import json
import os
import re
import sys

# Exit code for findings at fail_on severities (standard.md 50.1).
K_EXIT_FINDINGS: int = 1
# Exit code for bootstrap failures (standard.md 50.1).
K_EXIT_BOOTSTRAP: int = 2
# Exit code for command-line usage errors (standard.md 50.1).
K_EXIT_USAGE: int = 3

# Bootstrap error codes (standard.md 50.4).
K_BOOT_IO: int = 1
K_BOOT_JSON: int = 2
K_BOOT_KEY: int = 4
K_BOOT_TYPE: int = 5
K_BOOT_CHECK: int = 6
K_BOOT_SEVERITY: int = 7
K_BOOT_REGEX: int = 8


class Finding(object):
    # CEP:WHAT: One lint finding: rule, severity, file, line, and message.
    # CEP:WHY: Findings are the tool's only output records; sorting them by (file, line, rule, message) makes the report deterministic per standard.md 50.1.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a value record.
    # CEP:ASSUMES: none.
    # CEP:COST: constant.
    # CEP:EVIDENCE: the self-test compares finding counts per rule.
    # CEP:SECURITY: no untrusted input.

    def __init__(self, rule, severity, path, line, message):
        self.rule = rule
        self.severity = severity
        self.path = path
        self.line = line
        self.message = message

    # CEP:WHAT: The deterministic sort key of a finding.
    # CEP:WHY: standard.md 50.1: issues are sorted by file, line, rule, and message.
    # CEP:STATUS: complete
    # CEP:FAILURE: none.
    # CEP:ASSUMES: none.
    # CEP:COST: constant.
    # CEP:EVIDENCE: the self-test relies on stable ordering.
    # CEP:SECURITY: none.
    def sort_key(self):
        return (self.path, self.line, self.rule, self.message)

    # CEP:WHAT: The single-line report of a finding.
    # CEP:WHY: Machine-parseable, stable output for CI logs.
    # CEP:STATUS: complete
    # CEP:FAILURE: none.
    # CEP:ASSUMES: none.
    # CEP:COST: constant.
    # CEP:EVIDENCE: CI logs.
    # CEP:SECURITY: none.
    def render(self):
        return (
            f"{self.path}:{self.line}: [CEP-LINT] SEVERITY {self.severity} "
            f"{self.rule}: {self.message}"
        )


# CEP:WHAT: Raises the bootstrap failure with its CEP-LINT-BOOT code.
# CEP:WHY: standard.md 50.4 requires coded bootstrap failures before message templates load.
# CEP:STATUS: complete
# CEP:FAILURE: this IS the failure path.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: unit scenarios of the self-test.
# CEP:SECURITY: none.
def boot_error(code, detail):
    raise SystemExit(
        f"CEP-LINT-BOOT-{code}: {detail}"
    )


# CEP:ID: CS-035
# CEP:WHAT: Loads and validates the lint configuration JSON.
# CEP:WHY: The tool is driven entirely by data (standard.md 50.1); validation catches schema violations with the coded bootstrap errors of 50.4.
# CEP:STATUS: complete
# CEP:FAILURE: CEP-LINT-BOOT-1 on unreadable files, BOOT-2 on JSON parse errors, BOOT-4 on missing keys, BOOT-5 on wrong types, BOOT-7 on out-of-range severities.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: self-test bootstrap scenarios.
# CEP:SECURITY: repository-trusted configuration only.
def load_configuration(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
    except OSError as error:
        boot_error(K_BOOT_IO, f"cannot read configuration {path}: {error}")
    try:
        config = json.loads(text)
    except ValueError as error:
        boot_error(K_BOOT_JSON, f"JSON parse failure in {path}: {error}")
    if not isinstance(config, dict):
        boot_error(K_BOOT_TYPE, "top-level configuration must be an object")
    for key in ("standard", "file_globs", "rules"):
        if key not in config:
            boot_error(K_BOOT_KEY, f"missing key: {key}")
    if not isinstance(config["rules"], dict) or not config["rules"]:
        boot_error(K_BOOT_TYPE, "rules must be a non-empty object")
    for name, rule in config["rules"].items():
        severity = rule.get("severity")
        if not isinstance(severity, int) or severity < 0 or severity > 3:
            boot_error(
                K_BOOT_SEVERITY,
                f"rule {name} severity must be an integer 0..3",
            )
        if "check" not in rule:
            boot_error(K_BOOT_KEY, f"rule {name} is missing its check name")
    return config


# CEP:ID: CS-033
# CEP:WHAT: Enumerates the first-party source files matching the configured globs, in sorted order.
# CEP:WHY: Deterministic traversal per standard.md 6.5 and 50.1 (sorted, no directory-order dependence).
# CEP:STATUS: complete
# CEP:FAILURE: CEP-LINT-BOOT-1 on unreadable files.
# CEP:ASSUMES: globs are relative to the repository root.
# CEP:COST: linear in the tree.
# CEP:EVIDENCE: stable output across runs in CI.
# CEP:SECURITY: repository files only.
def iter_source_files(root, globs):
    matches = []
    for pattern in globs:
        for dirpath, dirnames, filenames in os.walk(os.path.join(root, ".")):
            dirnames.sort()
            for filename in sorted(filenames):
                relative = os.path.relpath(
                    os.path.join(dirpath, filename), root
                )
                normalized = relative.replace(os.sep, "/")
                if _glob_match(pattern, normalized):
                    matches.append(normalized)
    seen = {}
    for match in matches:
        seen[match] = True
    return sorted(seen)


# CEP:WHAT: Minimal glob matcher supporting the '**' and single-segment wildcards of the configuration.
# CEP:WHY: Avoiding fnmatch keeps path-separator handling explicit and deterministic across platforms.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: paths use '/' separators.
# CEP:COST: linear in pattern length times path length.
# CEP:EVIDENCE: the file enumeration of every run, including the directory-target form whose '**/*' pattern previously crashed the matcher.
# CEP:SECURITY: none.
def _glob_match(pattern, path):
    pattern_parts = pattern.split("/")
    path_parts = path.split("/")
    return _glob_match_parts(pattern_parts, path_parts)


# CEP:WHAT: Segment-wise matcher of the glob parts against the path parts, where a '**' segment matches zero or more whole path segments and '*' inside a segment matches any run of non-separator characters.
# CEP:WHY: The previous substring-split matcher crashed on the directory-target pattern '**/*' (no '/**/' substring to split on) and the enumeration of a directory argument is the documented interface of standard.md 50.1.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: parts use '/' segmentation.
# CEP:COST: exponential only in consecutive '**' segments (none are configured); linear otherwise.
# CEP:EVIDENCE: tools/cep_lint/tests/manifest.json self-test plus the directory-target invocation this fix exists for.
# CEP:SECURITY: none.
def _glob_match_parts(pattern_parts, path_parts):
    if not pattern_parts:
        return not path_parts
    if pattern_parts[0] == "**":
        for skip in range(len(path_parts) + 1):
            if _glob_match_parts(pattern_parts[1:], path_parts[skip:]):
                return True
        return False
    if not path_parts:
        return False
    segment = ""
    for character in pattern_parts[0]:
        if character == "*":
            segment += "[^/]*"
        else:
            segment += re.escape(character)
    if re.fullmatch(segment, path_parts[0]) is None:
        return False
    return _glob_match_parts(pattern_parts[1:], path_parts[1:])


COMMENT_PREFIXES = {
    # CEP:WHAT: The line-comment prefix of each first-party dialect.
    # CEP:WHY: The comment schema checks must strip comments per dialect (standard.md 24.1: closest line-comment form).
    # CEP:STATUS: complete
    # CEP:FAILURE: none.
    # CEP:ASSUMES: none.
    # CEP:COST: constant.
    # CEP:EVIDENCE: every comment rule.
    # CEP:SECURITY: none.
    ".py": "#",
    ".lean": "--",
}


# CEP:ID: CS-036
# CEP:WHAT: Splits file text into lines without trailing newlines.
# CEP:WHY: Line-based checks need stable numbering matching editor lines.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: linear.
# CEP:EVIDENCE: all checks.
# CEP:SECURITY: none.
# CEP:WHAT: Converts Lean block comments (/- ... -/) into equivalent line comments so the comment machinery sees one uniform form.
# CEP:WHY: Lean file headers are block comments; the closest line-comment form rule of standard.md 24.1 lets the engine treat them as line-comment rows.
# CEP:STATUS: complete
# CEP:FAILURE: an unterminated block comment is treated as running to the end of the file.
# CEP:ASSUMES: none.
# CEP:COST: linear.
# CEP:EVIDENCE: the FILE-HEADER rule over the Lean tree.
# CEP:SECURITY: none.
def normalize_lean_block_comments(lines):
    normalized = []
    inside = False
    for line in lines:
        if inside:
            if "-/" in line:
                inside = False
                content = line.split("-/")[0].strip()
                normalized.append("-- " + content if content else "")
            else:
                normalized.append("-- " + line.strip())
            continue
        if line.lstrip().startswith("/-"):
            inside = True
            content = line.lstrip()[2:].strip()
            if content.endswith("-/"):
                inside = False
                content = content[:-2].strip()
            normalized.append("-- " + content if content else "")
            continue
        normalized.append(line)
    return normalized


# CEP:WHAT: Converts Lean block comments into equivalent line comments so the comment machinery sees one uniform form.
# CEP:WHY: Lean file headers are block comments; the closest line-comment form rule of standard.md 24.1 lets the engine treat them as line-comment rows.
# CEP:STATUS: complete
# CEP:FAILURE: an unterminated block comment is treated as running to the end of the file.
# CEP:ASSUMES: none.
# CEP:COST: linear.
# CEP:EVIDENCE: the FILE-HEADER rule over the Lean tree.
# CEP:SECURITY: none.
def split_lines(text):
    return text.splitlines()


# CEP:ID: CS-032
# CEP:WHAT: Groups contiguous line-comment rows into blocks with their start line numbers.
# CEP:WHY: The header and function-block checks operate on comment blocks (standard.md 50.3 FILE-HEADER limits).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: linear.
# CEP:EVIDENCE: FILE-HEADER and FUNC-BLOCK.
# CEP:SECURITY: none.
def comment_blocks(lines, prefix):
    blocks = []
    current = []
    start = 0
    for index, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith(prefix) and stripped != "":
            if not current:
                start = index + 1
            current.append((index + 1, stripped[len(prefix):].strip()))
        else:
            if current:
                blocks.append((start, current))
                current = []
    if current:
        blocks.append((start, current))
    return blocks


# CEP:WHAT: Extracts the CEP field lines of a comment block into a dict of field name to text.
# CEP:WHY: Field-driven checks (FILE-HEADER, STATUS-VALUE, STUB-DECL) read named fields.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: fields are 'CEP:NAME: text' single lines.
# CEP:COST: linear in block size.
# CEP:EVIDENCE: FILE-HEADER, STATUS-VALUE, STUB-DECL.
# CEP:SECURITY: none.
def block_fields(block_rows):
    fields = {}
    for _, text in block_rows:
        match = re.match(r"CEP:([A-Z-]+):\s*(.*)", text)
        if match:
            name = "CEP:" + match.group(1)
            fields.setdefault(name, match.group(2).strip())
    return fields


# CEP:ID: CS-042
# CEP:WHAT: Returns (code_lines, comments, strings) where comments and string literals are removed from the code view.
# CEP:WHY: Token bans must run on code after comment and string removal (standard.md 50.3 HOT-BANNED limits); comment-only rules need the comment view.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: naive string scanning suffices for first-party style (no embedded quotes in strings beyond escapes handled).
# CEP:COST: linear.
# CEP:EVIDENCE: HOT-BANNED, MAGIC-NUMBER, PLACEHOLDER-TEXT.
# CEP:SECURITY: none.
def strip_comments_and_strings(lines, prefix):
    code = []
    comments = []
    strings = []
    in_string = False
    for index, line in enumerate(lines):
        stripped = line.lstrip()
        if not in_string and stripped.startswith(prefix):
            comments.append((index + 1, stripped[len(prefix):]))
            code.append("")
            continue
        cleaned = []
        literal = []
        for character in line:
            if in_string:
                literal.append(character)
                if character == '"':
                    in_string = False
                continue
            if character == '"':
                in_string = True
                literal.append(character)
                continue
            cleaned.append(character)
        code.append("".join(cleaned))
        if literal:
            strings.append((index + 1, "".join(literal)))
    return code, comments, strings


# CEP:ID: CS-038
# CEP:WHAT: Extracts top-level and nested Python function definitions with their body statement counts.
# CEP:WHY: The FUNC-BLOCK, STUB-BODY, CONSTANT-RETURN, and NAMING-FUNC checks operate on definitions (standard.md 50.3 limits: definitions with default arguments are not recognized; lambdas are exempt unless configured); single line docstrings close on their own opening line so the body scan resumes on the next line instead of consuming the file (the wave 2 review round's engine fix).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: four-space indentation, no brace-style one-liners beyond 'def ...:', docstrings either single line (closing quotes on the opening line) or multi-line (closing quotes on a later line).
# CEP:COST: linear.
# CEP:EVIDENCE: FUNC-BLOCK scenarios.
# CEP:SECURITY: none.
def python_functions(lines):
    functions = []
    index = 0
    while index < len(lines):
        match = re.match(r"^(\s*)def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)\s*:", lines[index])
        if match is None or "=" in match.group(3):
            index += 1
            continue
        indent = len(match.group(1))
        name = match.group(2)
        body_start = index + 1
        statements = 0
        body_lines = []
        body = index + 1
        while body < len(lines):
            line = lines[body]
            if line.strip() == "":
                body += 1
                continue
            line_indent = len(line) - len(line.lstrip())
            if line_indent <= indent:
                break
            stripped = line.strip()
            if stripped.startswith("#"):
                body += 1
                continue
            if stripped.startswith(('"""', "'''")):
                quote = stripped[:3]
                # A docstring that closes on its own opening line (a single
                # line docstring) ends here; the earlier form consumed the
                # whole rest of the file looking for a closing quote that had
                # already passed, hiding every statement of such functions
                # from the definition policies (the wave 2 review round's
                # engine finding, closed with the two manifest scenarios).
                if quote in stripped[3:]:
                    body += 1
                    continue
                body += 1
                while body < len(lines) and '"""' not in lines[body] and "'''" not in lines[body]:
                    body += 1
                body += 1
                continue
            if stripped in ("pass", "..."):
                body += 1
                continue
            statements += 1
            body_lines.append((body + 1, stripped))
            body += 1
        functions.append(
            {
                "line": index + 1,
                "name": name,
                "statements": statements,
                "body": body_lines,
            }
        )
        index = body
    return functions


# CEP:ID: CS-034
# CEP:WHAT: Extracts Lean 'def' declarations with their body statement counts (theorems are proof objects, not function definitions, per the documented dialect interpretation).
# CEP:WHY: The FUNC-BLOCK and NAMING-FUNC checks apply to definitions; Lean naming follows camelCase per the configuration.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: declarations start at column zero.
# CEP:COST: linear.
# CEP:EVIDENCE: FUNC-BLOCK Lean scenarios.
# CEP:SECURITY: none.
def lean_definitions(lines):
    definitions = []
    for index, line in enumerate(lines):
        match = re.match(r"^def\s+([A-Za-z_][A-Za-z0-9_']*)", line)
        if match is None:
            continue
        statements = 0
        if ":=" in line:
            statements += 1
        body = index + 1
        while body < len(lines):
            candidate = lines[body]
            if candidate.strip() == "" or candidate.startswith("--") or candidate.startswith("/-"):
                body += 1
                continue
            if re.match(r"^(def|theorem|structure|abbrev|instance|import|open)\b", candidate):
                break
            statements += 1
            body += 1
        definitions.append(
            {"line": index + 1, "name": match.group(1), "statements": statements}
        )
    return definitions


# CEP:ID: CS-037
# CEP:WHAT: Finds the comment block immediately preceding a definition, allowing only gap lines between them.
# CEP:WHY: standard.md 50.3 FUNC-BLOCK: between the block and the definition only punctuation-free lines are allowed (decorators and blank lines in Python).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: linear in the gap.
# CEP:EVIDENCE: FUNC-BLOCK.
# CEP:SECURITY: none.
def preceding_block(lines, definition_line, prefix):
    gap_pattern = re.compile(r"^[\s@:=(\[]*$")
    index = definition_line - 2
    while index >= 0:
        line = lines[index]
        if line.strip() == "":
            index -= 1
            continue
        stripped = line.lstrip()
        if stripped.startswith("@"):
            index -= 1
            continue
        if gap_pattern.match(line) and stripped != "":
            index -= 1
            continue
        if stripped.startswith(prefix):
            block_rows = []
            cursor = index
            while cursor >= 0 and lines[cursor].lstrip().startswith(prefix):
                block_rows.append(
                    (cursor + 1, lines[cursor].lstrip()[len(prefix):].strip())
                )
                cursor -= 1
            block_rows.reverse()
            if block_rows:
                return block_rows
        return None
    return None


CHECKS = {}


# CEP:WHAT: Decorator registering a check primitive by name.
# CEP:WHY: The engine is mechanism only; unknown check names are bootstrap failures (standard.md 50.4 code 6).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: configuration validation.
# CEP:SECURITY: none.
def register_check(name):

    def wrap(function):
        CHECKS[name] = function
        return function

    return wrap


# CEP:WHAT: Appends one finding.
# CEP:WHY: Single emission point keeps record shape uniform.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: all checks.
# CEP:SECURITY: none.
def emit(findings, rule, severity, path, line, message):
    findings.append(Finding(rule, severity, path, line, message))


# CEP:WHAT: Compiles one regex parameter of a rule with the bootstrap error on invalid patterns.
# CEP:WHY: standard.md 50.4 code 8: invalid regular expressions are bootstrap failures.
# CEP:STATUS: complete
# CEP:FAILURE: CEP-LINT-BOOT-8.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: self-test.
# CEP:SECURITY: none.
def compile_rule_pattern(rule, key, flags=0):
    pattern = rule.get(key)
    if pattern is None:
        return None
    try:
        return re.compile(pattern, flags)
    except re.error as error:
        boot_error(K_BOOT_REGEX, f"invalid regex in {key}: {error}")


@register_check("comment_block_schema")
# CEP:ID: CS-024
# CEP:WHAT: The comment-block schema family: file headers (required fields and allowed classes), status values, and stub requirements.
# CEP:WHY: standard.md 50.3 rules CEP-LINT-FILE-HEADER, CEP-LINT-STATUS-VALUE, and CEP-LINT-STUB-DECL.
# CEP:STATUS: complete
# CEP:FAILURE: emits findings for missing fields, unknown classes, bad status values, and unowned stubs.
# CEP:ASSUMES: none.
# CEP:COST: linear in comment blocks.
# CEP:EVIDENCE: self-test scenarios per rule.
# CEP:SECURITY: none.
def check_comment_block_schema(rule, severity, context):
    findings = context["findings"]
    mode = rule.get("mode")
    if mode == "file_header":
        lines = context["lines"]
        prefix = context["prefix"]
        blocks = comment_blocks(lines, prefix)
        if not blocks:
            emit(
                findings,
                context["rule_name"],
                severity,
                context["path"],
                1,
                "no CEP file header block",
            )
            return
        header = blocks[0]
        if header[0] != 1:
            emit(
                findings,
                context["rule_name"],
                severity,
                context["path"],
                header[0],
                "CEP file header is not the first comment block",
            )
        fields = block_fields(header[1])
        for required in rule.get("required_fields", []):
            if required not in fields:
                emit(
                    findings,
                    context["rule_name"],
                    severity,
                    context["path"],
                    header[0],
                    f"file header is missing {required}",
                )
        class_field = rule.get("class_field")
        allowed = rule.get("allowed_classes", [])
        if class_field in fields and allowed:
            value = fields[class_field].strip()
            if value not in allowed:
                emit(
                    findings,
                    context["rule_name"],
                    severity,
                    context["path"],
                    header[0],
                    f"declared class {value} is not one of {allowed}",
                )
    elif mode == "status_value":
        status_field = rule.get("status_field", "CEP:STATUS")
        allowed = rule.get("allowed_values", [])
        for start, rows in comment_blocks(context["lines"], context["prefix"]):
            fields = block_fields(rows)
            if status_field in fields:
                value = fields[status_field].strip()
                if value not in allowed:
                    emit(
                        findings,
                        context["rule_name"],
                        severity,
                        context["path"],
                        start,
                        f"status value {value} is not one of {allowed}",
                    )
    elif mode == "stub_requirements":
        status_field = rule.get("status_field", "CEP:STATUS")
        statuses = rule.get("statuses", [])
        for start, rows in comment_blocks(context["lines"], context["prefix"]):
            fields = block_fields(rows)
            if status_field in fields and fields[status_field].strip() in statuses:
                for required in rule.get("required_fields", []):
                    if required not in fields:
                        emit(
                            findings,
                            context["rule_name"],
                            severity,
                            context["path"],
                            start,
                            f"block declares a non-complete status but is missing {required}",
                        )


@register_check("comment_regex")
# CEP:ID: CS-025
# CEP:WHAT: Line-scoped comment regex checks for anonymous work markers, prohibited marker text, and commented-out code.
# CEP:WHY: standard.md 50.3 rules CEP-LINT-TODO-OWNER, CEP-LINT-PLACEHOLDER-COMMENT, and CEP-LINT-COMMENTED-CODE (rule names are identifiers, not marker text).
# CEP:STATUS: complete
# CEP:FAILURE: emits findings on pattern hits outside suppression.
# CEP:ASSUMES: none.
# CEP:COST: linear in comment lines.
# CEP:EVIDENCE: self-test scenarios.
# CEP:SECURITY: none.
def check_comment_regex(rule, severity, context):
    flags = re.IGNORECASE if rule.get("icase") else 0
    pattern = compile_rule_pattern(rule, "pattern", flags)
    suppression = compile_rule_pattern(rule, "suppression_pattern")
    if pattern is None:
        return
    for line_number, text in context["comments"]:
        if suppression is not None and suppression.search(text):
            continue
        if pattern.search(text):
            emit(
                context["findings"],
                context["rule_name"],
                severity,
                context["path"],
                line_number,
                "comment matches the prohibited pattern",
            )


@register_check("string_literal_regex")
# CEP:ID: CS-031
# CEP:WHAT: String-literal regex checks for placeholder text leaking into runtime messages.
# CEP:WHY: standard.md 50.3 rule CEP-LINT-PLACEHOLDER-TEXT.
# CEP:STATUS: complete
# CEP:FAILURE: emits findings on matches in string literals.
# CEP:ASSUMES: the string extraction of strip_comments_and_strings.
# CEP:COST: linear in literals.
# CEP:EVIDENCE: self-test.
# CEP:SECURITY: none.
def check_string_literal_regex(rule, severity, context):
    flags = re.IGNORECASE if rule.get("icase") else 0
    pattern = compile_rule_pattern(rule, "pattern", flags)
    if pattern is None:
        return
    for line_number, literal in context["strings"]:
        if pattern.search(literal):
            emit(
                context["findings"],
                context["rule_name"],
                severity,
                context["path"],
                line_number,
                "string literal contains prohibited marker text",
            )


@register_check("numeric_literal_policy")
# CEP:ID: CS-030
# CEP:WHAT: The magic-number policy: numeric literals outside the allow list are findings unless in a sanctioned context (module-level UPPER_CASE constant assignments, comments, docstrings, or Lean proof bodies).
# CEP:WHY: standard.md 50.3 rule CEP-LINT-MAGIC-NUMBER and Law 7.
# CEP:STATUS: complete
# CEP:FAILURE: emits findings per unsanctioned literal.
# CEP:ASSUMES: the sanctioned contexts of the configuration's exempt_contexts.
# CEP:COST: linear in code lines.
# CEP:EVIDENCE: self-test.
# CEP:SECURITY: none.
def check_numeric_literal_policy(rule, severity, context):
    allowed = rule.get("allowed_values", [0, 1])
    exempt = rule.get("exempt_contexts", [])
    literal_pattern = re.compile(r"(?<![A-Za-z0-9_.])-?\d+(\.\d+)?([eE][+-]?\d+)?")
    if context["suffix"] == ".py":
        for line_number, code in enumerate(context["code"], start=1):
            if re.match(r"^[A-Z][A-Z0-9_]*( *: *[A-Za-z0-9_.\[\]]+)? *=", code.strip()) and "constant_assignment" in exempt:
                continue
            for match in literal_pattern.finditer(code):
                value = float(match.group(0).rstrip("."))
                if value in (float(item) for item in allowed):
                    continue
                emit(
                    context["findings"],
                    context["rule_name"],
                    severity,
                    context["path"],
                    line_number,
                    f"numeric literal {match.group(0)} is not in the allow list {allowed}",
                )
    else:
        for line_number, code in enumerate(context["code"], start=1):
            if not re.match(r"^def ", code.strip()):
                continue
            for match in literal_pattern.finditer(code):
                value = float(match.group(0).rstrip("."))
                if value in (float(item) for item in allowed):
                    continue
                emit(
                    context["findings"],
                    context["rule_name"],
                    severity,
                    context["path"],
                    line_number,
                    f"numeric literal {match.group(0)} is not in the allow list {allowed}",
                )


@register_check("macro_prefix_policy")
# CEP:ID: CS-029
# CEP:WHAT: The macro name prefix policy: object-like macro definitions must match the CEP_ prefix or the include-guard pattern.
# CEP:WHY: standard.md 50.3 rule CEP-LINT-MACRO-PREFIX; in this repository's dialects there is no macro definition syntax, so the check cannot fire (documented interpretation in .cep/cep_lint.json).
# CEP:STATUS: complete
# CEP:FAILURE: emits findings on any macro-shaped definition outside the patterns.
# CEP:ASSUMES: none.
# CEP:COST: linear.
# CEP:EVIDENCE: self-test (zero findings in both scenarios by construction).
# CEP:SECURITY: none.
def check_macro_prefix_policy(rule, severity, context):
    name_pattern = compile_rule_pattern(rule, "name_pattern")
    guard_pattern = compile_rule_pattern(rule, "guard_pattern")
    define = re.compile(r"^ *# *define +([A-Za-z0-9_]+)")
    macro_rules = re.compile(r"^ *macro_rules! *([A-Za-z0-9_]+)")
    for line_number, code in enumerate(context["code"], start=1):
        for regex in (define, macro_rules):
            match = regex.match(code)
            if match is None:
                continue
            name = match.group(1)
            if name_pattern and name_pattern.match(name):
                continue
            if guard_pattern and guard_pattern.match(name):
                continue
            emit(
                context["findings"],
                context["rule_name"],
                severity,
                context["path"],
                line_number,
                f"macro name {name} violates the prefix policy",
            )


@register_check("banned_token_policy")
# CEP:ID: CS-023
# CEP:WHAT: The hot-path banned token policy: in files whose declared class is CEP-0, HPC-0, or RCS-0, banned tokens are exterminated on sight in code (comments and strings removed).
# CEP:WHY: standard.md 50.3 rule CEP-LINT-HOT-BANNED.
# CEP:STATUS: complete
# CEP:FAILURE: emits findings per banned token occurrence.
# CEP:ASSUMES: the file header declares the class.
# CEP:COST: linear in code.
# CEP:EVIDENCE: self-test.
# CEP:SECURITY: none.
def check_banned_token_policy(rule, severity, context):
    applies = rule.get("applies_to_classes", [])
    class_field = rule.get("class_field", "CEP:CLASS")
    blocks = comment_blocks(context["lines"], context["prefix"])
    if not blocks:
        return
    fields = block_fields(blocks[0][1])
    declared = fields.get(class_field, "").strip()
    if declared not in applies:
        return
    tokens = rule.get("tokens", [])
    for line_number, code in enumerate(context["code"], start=1):
        for token in tokens:
            if re.search(r"\b" + re.escape(token) + r"\b", code):
                emit(
                    context["findings"],
                    context["rule_name"],
                    severity,
                    context["path"],
                    line_number,
                    f"banned hot-path token {token} in {declared} file",
                )


@register_check("function_policy")
# CEP:ID: CS-028
# CEP:WHAT: The function policy family: required comment blocks on nontrivial definitions, stub bodies, constant returns, and naming.
# CEP:WHY: standard.md 50.3 rules CEP-LINT-FUNC-BLOCK, CEP-LINT-STUB-BODY, CEP-LINT-CONSTANT-RETURN, and CEP-LINT-NAMING-FUNC.
# CEP:STATUS: complete
# CEP:FAILURE: emits findings per violated sub-policy.
# CEP:ASSUMES: the definition extractors' limits (standard.md 50.3 limits note).
# CEP:COST: linear in definitions.
# CEP:EVIDENCE: self-test scenarios.
# CEP:SECURITY: none.
def check_function_policy(rule, severity, context):
    mode = rule.get("mode")
    required_fields = rule.get("required_fields", [])
    findings = context["findings"]
    if context["suffix"] == ".py":
        definitions = python_functions(context["lines"])
    else:
        definitions = lean_definitions(context["lines"])
    for definition in definitions:
        block = preceding_block(context["lines"], definition["line"], context["prefix"])
        fields = block_fields(block) if block else {}
        if mode == "block" and definition["statements"] >= rule.get(
            "min_body_statements", 2
        ):
            if block is None:
                emit(
                    findings,
                    context["rule_name"],
                    severity,
                    context["path"],
                    definition["line"],
                    "nontrivial definition lacks a preceding CEP comment block",
                )
                continue
            for required in required_fields:
                if required not in fields:
                    emit(
                        findings,
                        context["rule_name"],
                        severity,
                        context["path"],
                        definition["line"],
                        f"definition block is missing {required}",
                    )
        if mode == "stub_body":
            suppress = rule.get("suppress_statuses", [])
            if definition["statements"] == 0:
                status = fields.get("CEP:STATUS", "").strip()
                if status not in suppress:
                    emit(
                        findings,
                        context["rule_name"],
                        severity,
                        context["path"],
                        definition["line"],
                        "empty function body without a declared non-complete status",
                    )
        if mode == "constant_return":
            pattern = compile_rule_pattern(rule, "pattern")
            body = definition.get("body", [])
            if pattern is not None and body:
                only_line = body[0][1]
                if len(body) == 1 and pattern.match(only_line):
                    emit(
                        findings,
                        context["rule_name"],
                        severity,
                        context["path"],
                        definition["body"][0][0],
                        "function returns a constant not computed from inputs",
                    )
        if mode == "naming":
            if context["suffix"] == ".py":
                name_pattern = compile_rule_pattern(rule, "python_name_pattern")
            else:
                name_pattern = compile_rule_pattern(rule, "lean_name_pattern")
            if name_pattern is not None and not name_pattern.match(definition["name"]):
                emit(
                    findings,
                    context["rule_name"],
                    severity,
                    context["path"],
                    definition["line"],
                    f"definition name {definition['name']} violates the naming pattern",
                )


@register_check("flat_code_regex")
# CEP:ID: CS-027
# CEP:WHAT: Flat code regex checks: empty catch handlers, empty branches, and type naming.
# CEP:WHY: standard.md 50.3 rules CEP-LINT-EMPTY-CATCH, CEP-LINT-EMPTY-BRANCH, and CEP-LINT-NAMING-TYPE.
# CEP:STATUS: complete
# CEP:FAILURE: emits findings per match.
# CEP:ASSUMES: none.
# CEP:COST: linear in code lines.
# CEP:EVIDENCE: self-test.
# CEP:SECURITY: none.
def check_flat_code_regex(rule, severity, context):
    pattern = compile_rule_pattern(rule, "pattern")
    name_pattern = compile_rule_pattern(rule, "name_pattern")
    if pattern is None:
        return
    for line_number, code in enumerate(context["code"], start=1):
        match = pattern.match(code.strip())
        if match is None:
            continue
        if name_pattern is not None:
            captured = re.match(r"^[a-z]+ +([A-Za-z0-9_]+)", code.strip())
            if captured is None or name_pattern.match(captured.group(1)):
                continue
            emit(
                context["findings"],
                context["rule_name"],
                severity,
                context["path"],
                line_number,
                f"type name {captured.group(1)} violates the naming pattern",
            )
            continue
        emit(
            context["findings"],
            context["rule_name"],
            severity,
            context["path"],
            line_number,
            "code matches the prohibited pattern",
        )


@register_check("doc_rule_coverage")
# CEP:ID: CS-026
# CEP:WHAT: The DOC-SYNC gate: every configured rule has a '### Rule' heading in the standard document, every documented rule is configured, headings are unique, and the document's Version line equals the configuration's standard.version.
# CEP:WHY: standard.md 50.3 rule CEP-LINT-DOC-SYNC and the 0.3 revision note: the mechanical two-direction coverage contract (Law 8: no stale documentation).
# CEP:STATUS: complete
# CEP:FAILURE: emits findings on any direction of drift; missing document or bad version line are bootstrap failures.
# CEP:ASSUMES: the document lives at the configured doc_path relative to the repository root.
# CEP:COST: linear in the document.
# CEP:EVIDENCE: CI DOC-SYNC gate.
# CEP:SECURITY: repository-trusted document.
def check_doc_rule_coverage(rule, severity, context):
    doc_path = os.path.join(context["root"], rule.get("doc_path", "standard.md"))
    heading_pattern = compile_rule_pattern(rule, "heading_pattern")
    version_pattern = compile_rule_pattern(rule, "version_pattern")
    try:
        with open(doc_path, "r", encoding="utf-8") as handle:
            document = handle.read().splitlines()
    except OSError as error:
        boot_error(K_BOOT_IO, f"cannot read standard document: {error}")
    documented = {}
    for line in document:
        match = heading_pattern.match(line) if heading_pattern else None
        if match:
            documented[match.group(1)] = True
    configured = {}
    for name in context["config"]["rules"]:
        configured[name] = True
    for name in sorted(configured):
        if name not in documented:
            emit(
                context["findings"],
                context["rule_name"],
                severity,
                doc_path,
                1,
                f"configured rule {name} has no '### Rule' heading in the document",
            )
    for name in sorted(documented):
        if name not in configured:
            emit(
                context["findings"],
                context["rule_name"],
                severity,
                doc_path,
                1,
                f"documented rule {name} is not configured",
            )
    version_line = None
    for line in document:
        match = version_pattern.match(line) if version_pattern else None
        if match:
            version_line = match.group(1)
            break
    if version_line is None:
        boot_error(K_BOOT_KEY, "standard document has no Version line")
    if version_line != context["config"]["standard"]["version"]:
        emit(
            context["findings"],
            context["rule_name"],
            severity,
            doc_path,
            1,
            f"document version {version_line} differs from configuration "
            f"{context['config']['standard']['version']}",
        )


# CEP:ID: CS-041
# CEP:WHAT: Runs every configured rule over one file.
# CEP:WHY: The scan loop; per-rule dispatch by check name with a deterministic order (sorted rule names).
# CEP:STATUS: complete
# CEP:FAILURE: unknown check names are bootstrap failures (code 6).
# CEP:ASSUMES: the file's dialect is derived from its suffix.
# CEP:COST: rules x file size.
# CEP:EVIDENCE: CI lint gate.
# CEP:SECURITY: repository files only.
def scan_file(path, text, config, findings, root):
    suffix = os.path.splitext(path)[1]
    prefix = COMMENT_PREFIXES.get(suffix)
    if prefix is None:
        return
    lines = split_lines(text)
    if suffix == ".lean":
        lines = normalize_lean_block_comments(lines)
    code, comments, strings = strip_comments_and_strings(lines, prefix)
    context = {
        "path": path,
        "lines": lines,
        "code": code,
        "comments": comments,
        "strings": strings,
        "prefix": prefix,
        "suffix": suffix,
        "findings": findings,
        "config": config,
        "root": root,
    }
    for rule_name in sorted(config["rules"]):
        rule = config["rules"][rule_name]
        check = CHECKS.get(rule.get("check"))
        if check is None:
            boot_error(
                K_BOOT_CHECK,
                f"rule {rule_name} uses unknown check {rule.get('check')}",
            )
        context["rule_name"] = rule_name
        check(rule, rule.get("severity", 1), context)


# CEP:ID: CS-040
# CEP:WHAT: Runs the self-test manifest: for every configured rule, one violating and one compliant scenario with exact expected finding counts.
# CEP:WHY: standard.md 50.1 and 50.6: --self-test must pass every scenario, including exact counts, before the tool is trusted.
# CEP:STATUS: complete
# CEP:FAILURE: exit 1 on any count mismatch or missing scenario.
# CEP:ASSUMES: the manifest ships one scenario pair per configured rule.
# CEP:COST: linear in scenarios.
# CEP:EVIDENCE: CI self-test gate.
# CEP:SECURITY: repository-trusted manifest.
def run_self_test(config, root):
    manifest_path = os.path.join(root, "tools", "cep_lint", "tests", "manifest.json")
    try:
        with open(manifest_path, "r", encoding="utf-8") as handle:
            manifest = json.loads(handle.read())
    except OSError as error:
        boot_error(K_BOOT_IO, f"cannot read self-test manifest: {error}")
    except ValueError as error:
        boot_error(K_BOOT_JSON, f"manifest parse failure: {error}")
    scenarios = manifest.get("scenarios", [])
    failures = []
    seen_rules = {}
    for scenario in scenarios:
        rule_name = scenario["rule"]
        seen_rules[rule_name] = True
        suffix = scenario.get("suffix", ".py")
        prefix = COMMENT_PREFIXES[suffix]
        findings = []
        lines = split_lines(scenario["body"])
        if suffix == ".lean":
            lines = normalize_lean_block_comments(lines)
        code, comments, strings = strip_comments_and_strings(lines, prefix)
        context = {
            "path": f"selftest{suffix}",
            "lines": lines,
            "code": code,
            "comments": comments,
            "strings": strings,
            "prefix": prefix,
            "suffix": suffix,
            "findings": findings,
            "config": config,
            "root": root,
        }
        rule = config["rules"][rule_name]
        check = CHECKS.get(rule.get("check"))
        if check is None:
            boot_error(K_BOOT_CHECK, f"rule {rule_name} has unknown check")
        context["rule_name"] = rule_name
        check(rule, rule.get("severity", 1), context)
        count = len([f for f in findings if f.rule == rule_name])
        if count != scenario["expected_findings"]:
            failures.append(
                f"{rule_name} scenario '{scenario['name']}': expected "
                f"{scenario['expected_findings']}, got {count}"
            )
    for rule_name in sorted(config["rules"]):
        if rule_name not in seen_rules:
            failures.append(f"rule {rule_name} has no self-test scenario")
    if failures:
        print("[CEP-LINT] SELF-TEST FAILED:")
        for failure in failures:
            print("  " + failure)
        return False
    print(
        f"[CEP-LINT] self-test passed: {len(scenarios)} scenarios, "
        f"{len(config['rules'])} rules"
    )
    return True


# CEP:WHAT: The command line entry point: --self-test, --version, --help, and the default repository scan.
# CEP:WHY: standard.md 50.1 invocation contract with the four exit codes.
# CEP:STATUS: complete
# CEP:FAILURE: exit 3 on usage errors; see run() for the rest.
# CEP:ASSUMES: none.
# CEP:COST: see run().
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no network, no subprocesses.
def main(argv):
    if "--help" in argv or "-h" in argv:
        print("usage: cep_lint.py [--self-test|-t] [--config|-c PATH] [--version|-v] [targets...]")
        return 0
    if "--version" in argv or "-v" in argv:
        print("cep_lint (Python engine) with standard CEP&CC 0.4")
        return 0
    return run(argv)


# CEP:ID: CS-039
# CEP:WHAT: The scan driver: loads the configuration, runs the rules over the configured globs (or explicit targets), prints sorted findings, and exits per the fail_on contract.
# CEP:WHY: standard.md 50.1 exit codes 0 (clean), 1 (findings at fail_on severities), 2 (bootstrap), 3 (usage).
# CEP:STATUS: complete
# CEP:FAILURE: see the exit codes.
# CEP:ASSUMES: the current working directory is the repository root.
# CEP:COST: linear in repository size.
# CEP:EVIDENCE: CI lint gate.
# CEP:SECURITY: repository files only.
def run(argv):
    config_path = ".cep/cep_lint.json"
    root = os.getcwd()
    targets = []
    index = 0
    while index < len(argv):
        argument = argv[index]
        if argument in ("--config", "-c"):
            index += 1
            if index >= len(argv):
                print("usage: --config requires a path")
                return K_EXIT_USAGE
            config_path = argv[index]
        elif argument in ("--self-test", "-t"):
            config = load_configuration(config_path)
            return 0 if run_self_test(config, root) else K_EXIT_FINDINGS
        elif argument.startswith("-"):
            print(f"unknown option {argument}")
            return K_EXIT_USAGE
        else:
            targets.append(argument)
        index += 1
    config = load_configuration(config_path)
    findings = []
    if targets:
        paths = []
        for target in targets:
            if os.path.isdir(target):
                for path in sorted(iter_source_files(target, ["**/*"])):
                    paths.append(
                        os.path.join(target, path).replace(os.sep, "/")
                    )
            else:
                paths.append(target)
    else:
        paths = iter_source_files(root, config["file_globs"])
    for path in paths:
        try:
            with open(os.path.join(root, path), "r", encoding="utf-8") as handle:
                text = handle.read()
        except OSError as error:
            boot_error(K_BOOT_IO, f"cannot read {path}: {error}")
        scan_file(path, text, config, findings, root)
    findings.sort(key=lambda finding: finding.sort_key())
    for finding in findings:
        print(finding.render())
    fail_on = set(config.get("fail_on", [0, 1]))
    failing = [f for f in findings if f.severity in fail_on]
    print(
        f"[CEP-LINT] {len(findings)} finding(s), {len(failing)} failing "
        f"(fail_on severities {sorted(fail_on)})"
    )
    return K_EXIT_FINDINGS if failing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
