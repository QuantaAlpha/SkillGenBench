# yule_triage_autofix_002

## Task Type

rule_application

## Task

Implement `solve(input_data)` as a **Yule static-and-runtime issue triager + auto-fixer**.

INPUT: a dict with keys:
- 'program_text': str — Yule source code for a single module containing:
  (1) at least one `type X = struct { ... };` declaration,
  (2) at least one `sleigh.map(...)` over a `Sleigh<Present<...>>`,
  (3) at least one `match (p) { Present(v) => ...; None => ...; }` inside that map,
  (4) at least one lambda whose body contains an `if (...) { ... } else { ... }` block.

OUTPUT: a dict with keys (shallow only):
- 'status': str — one of {'OK','HAS_ISSUES'}
- 'stage': str — the earliest compilation stage where an issue is detected, one of {'Lexing','Parsing','Symbol resolution','Type inference','Borrow/mutability checks','IR lowering','Interpreter or backend codegen'}
- 'diag_count': int — number of diagnostics emitted
- 'diag_codes': list[str] — ordered diagnostic codes in pipeline order
- 'fixed_program': str — corrected Yule program text (empty string if parsing fails)

RULES (from the document; apply in pipeline order):
- Parsing must follow the Compact BNF and semicolon/statement-terminator rules; `if (...) { ... } else { ... }` is an expression form and must not be broken by stray statement terminators.
- Field access is only valid on structs via `g.name` (Structs & Enums → Field access). Accessing a field on a `Present<T>` wrapper is a type error; you must access the payload bound by `Present(v)`.
- `gift expr;` / `return expr;` returns from the enclosing `elf` function (Quick reference; Semantics). Using it inside a lambda is invalid for producing the lambda’s value; lambdas must yield by expression.
- `sleigh.map<T,U>(s: Sleigh<T>, f: (T)->U)` requires arity 2 and the function argument must be unary; arity mismatches are compile-time errors (Standard library → Sleigh operations; Error model).
- `open(p)` on `None` is a runtime error with the documented error string; unsafe unwrapping must be reported as runtime hazard unless guarded by `match` or `present.is_some` (Types: Deep Dive → Present semantics; Error model).
- Classify each issue by the earliest stage it would be detected per the Compilation Model stages.

Diagnostics:
- Emit diagnostics in a linear order that mirrors the compilation stages.
- Each diagnostic code must be one of:
  'PARSE_SEMI_IF_ELSE', 'TYPE_FIELD_ON_PRESENT', 'TYPE_MAP_ARITY', 'TYPE_GIFT_IN_LAMBDA', 'RUNTIME_OPEN_NONE_HAZARD'.
- Only include diagnostics that actually apply to the input.

Auto-fix requirements (when parsing succeeds):
- Fix `if/else` semicolon/terminator mistakes inside lambda blocks.
- Replace invalid `gift`/`return` inside lambdas with expression-yielding form.
- Fix field access confusion by using the payload variable from `Present(v)`.
- Fix `sleigh.map` arity issues by rewriting to the correct 2-argument call.
- For `open(...)` hazards, rewrite to the document’s preferred safe optional handling (use `match` or `present.unwrap_or` / `present.is_some` + `open`).

Anti-contamination note: do not assume a specific struct or field name; infer from the input program text.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "status": "OK|HAS_ISSUES",
    "stage": "Lexing|Parsing|Symbol resolution|Type inference|Borrow/mutability checks|IR lowering|Interpreter or backend codegen",
    "diag_count": "int",
    "diag_codes": "list[str]",
    "fixed_program": "str"
  }
}
```

## Runtime Interface

- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- The submission must define solve(input_data).
- Tests will call solve(input_data) directly for each bundled test case.
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
