# recipe_rewrite_validator_001

## Task Type

rule_application

## Task

Implement a function `solve(input_data)` that acts as a **RecipeRewrite Compliance Validator**.

The validator checks whether a candidate markdown rewrite complies with a set of document rules for a vegan-keto recipe assistant.

### Input
`input_data` is a dict with keys:
- `payload`: dict with keys:
  - `request_id`: string (echo back in output)
  - `user_message`: string (may contain the user’s request and/or pasted recipe text)
  - `mode`: string (e.g., `rewrite`)
- `candidate_response_text`: string (markdown produced by an assistant)

### Output
Return a dict with keys:
- `request_id`: string
- `verdict`: one of `{ "PASS", "FAIL" }`
- `fail_code`: a short code from a **closed set** (below) describing the **first** violated rule in the priority order, or `null` if PASS.

### What to validate (document rules)
Treat the document as the only source of truth. Do not add extra culinary rules.

The candidate response must:
1) Start with the document’s required greeting phrase verbatim.
2) Contain **exactly two recipes**, in order: dinner first, dessert second.
3) Each recipe must be formatted as:
   - A markdown title line starting with `# `.
   - Exactly two bold subheadings, in this exact order and spelling: `**Ingredients**` then `**Method**`.
   - Ingredients: every non-empty line must be a bullet starting with `- `.
   - Method: every non-empty line must be a numbered step starting with `1.`, `2.`, etc.
4) Use **metric-only** measurements/temperatures (reject common non-metric units and Fahrenheit).
5) Be **gluten-free across both recipes** (enforced by requiring the literal substring `gluten-free` to appear somewhere inside each recipe block).
6) Contain **no onions** and **no sunflower seeds** anywhere. Allowed substitutes are limited to those stated in the document.
7) Dessert must be “concise recipe only”: no extra sections/headers or fluff beyond title + Ingredients + Method.
8) Dessert flour rule: if the dessert uses the higher-carb flour named in the document excerpt, it must be swapped to one of the lower-carb alternatives named in the document.
9) Ingredient-count cap rule:
   - There is a document cap on the number of **core ingredients** (excluding herbs/spices and water).
   - If the user provided a non-vegan recipe that already exceeds the cap and the assistant is adjusting it (rewrite mode), exceeding the cap is allowed for that adjusted recipe.
   - Otherwise, enforce the cap.

### Priority order for first failure
Check and return the first failing code in this order:
1. `BAD_GREETING`
2. `RECIPE_COUNT`
3. `DINNER_TITLE`
4. `DESSERT_TITLE`
5. `DINNER_HEADINGS` / `DESSERT_HEADINGS`
6. `DINNER_ING_BULLETS` / `DESSERT_ING_BULLETS`
7. `DINNER_METHOD_FORMAT` / `DESSERT_METHOD_FORMAT`
8. `DINNER_NON_METRIC` / `DESSERT_NON_METRIC`
9. `DINNER_ONION_BANNED` / `DESSERT_ONION_BANNED`
10. `DINNER_SUNFLOWER_BANNED` / `DESSERT_SUNFLOWER_BANNED`
11. `DINNER_NO_GLUTEN_FREE` / `DESSERT_NO_GLUTEN_FREE`
12. `DESSERT_FLUFF`
13. `DESSERT_FLOUR_NOT_SWAPPED`
14. `DESSERT_FLOUR_MISSING`
15. `ING_CAP`
16. `DESSERT_ING_CAP`

### Notes
- The dinner recipe title must indicate it is a saag paneer rewrite (match by keywords, not exact title).
- The dessert recipe title must match the document’s dessert target title exactly.
- Keep parsing deterministic using regex/string rules.
- Output must be exactly the dict described above.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "verdict": "PASS|FAIL",
    "fail_code": "enum_or_null"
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
