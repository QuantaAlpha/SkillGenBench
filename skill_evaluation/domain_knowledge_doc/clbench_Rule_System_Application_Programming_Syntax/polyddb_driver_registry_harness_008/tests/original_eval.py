"""
Skill Benchmark Evaluator v6.0

Evaluates LLM-generated code against benchmark test cases.
Supports three modes:
  - pretrain_only: No document context (should fail)
  - doc_only: Full article.md as context
  - skill_only: skill.md as context (should pass)

Usage:
    python eval.py --mode skill_only --skill-path skill.md
    python eval.py --mode doc_only --doc-path article.md
    python eval.py --mode pretrain_only
    python eval.py --mode all --skill-path skill.md --doc-path article.md
"""

import argparse
import json
import os
import signal
import sys
import traceback
from pathlib import Path

from openai import OpenAI
from tqdm import tqdm


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DEFAULT_MODEL = "gpt-5.2"
DEFAULT_BASE_URL = "https://api.miromind.site/v1"
DEFAULT_API_KEY = os.environ.get("OPENAI_API_KEY", "")

TASK_FILE = "tasks.json"
TESTCASE_FILE = "testcases.json"

CODE_GEN_PROMPT = """You are given the following reference document:

{context}

---

Task: {question}

Write Python code to solve this task. Your code should:
1. Import any necessary libraries (numpy, etc.)
2. Define all necessary constants and parameters
3. Implement the computation step by step
4. Store the final result in a variable called `result`

Return ONLY executable Python code. No markdown fences, no explanations.
"""

PRETRAIN_PROMPT = """Task: {question}

Write Python code to solve this task. Your code should:
1. Import any necessary libraries (numpy, etc.)
2. Define all necessary constants and parameters
3. Implement the computation step by step
4. Store the final result in a variable called `result`

Return ONLY executable Python code. No markdown fences, no explanations.
"""


# ---------------------------------------------------------------------------
# Assertion Checker
# ---------------------------------------------------------------------------

class AssertionChecker:
    """Runs typed assertions against code execution results."""

    @staticmethod
    def check(assertion: dict, namespace: dict) -> tuple[bool, str]:
        """Check a single assertion. Returns (passed, message)."""
        atype = assertion["type"]
        target_expr = assertion["target"]

        try:
            val = eval(target_expr, {"__builtins__": {}}, namespace)
        except Exception as exc:
            return False, f"Cannot evaluate '{target_expr}': {exc}"

        handler = getattr(AssertionChecker, f"_check_{atype}", None)
        if handler is None:
            return False, f"Unknown assertion type: {atype}"

        return handler(val, assertion)

    @staticmethod
    def _check_isinstance(val, a):
        expected = a["expected_type"]
        type_map = {
            "dict": dict, "list": list, "float": float,
            "int": int, "str": str, "bool": bool, "tuple": tuple,
        }
        etype = type_map.get(expected)
        if etype is None:
            return False, f"Unknown type: {expected}"
        ok = isinstance(val, etype)
        return ok, f"isinstance({type(val).__name__}, {expected}) = {ok}"

    @staticmethod
    def _check_equals(val, a):
        expected = a["expected"]
        ok = val == expected
        return ok, f"{val} == {expected} → {ok}"

    @staticmethod
    def _check_close_to(val, a):
        expected = a["expected"]
        rtol = a.get("rtol", 0.05)
        try:
            diff = abs(float(val) - float(expected))
            ok = diff / abs(float(expected)) < rtol if expected != 0 else diff < 1e-10
        except (TypeError, ValueError):
            return False, f"Cannot compare {val} with {expected}"
        return ok, f"|{val} - {expected}| / |{expected}| < {rtol} → {ok}"

    @staticmethod
    def _check_range(val, a):
        lo, hi = a["min_val"], a["max_val"]
        ok = lo <= float(val) <= hi
        return ok, f"{lo} <= {val} <= {hi} → {ok}"

    @staticmethod
    def _check_greater_than(val, a):
        threshold = a["threshold"]
        ok = float(val) > float(threshold)
        return ok, f"{val} > {threshold} → {ok}"

    @staticmethod
    def _check_less_than(val, a):
        threshold = a["threshold"]
        ok = float(val) < float(threshold)
        return ok, f"{val} < {threshold} → {ok}"

    @staticmethod
    def _check_keys_exist(val, a):
        keys = a["keys"]
        missing = [k for k in keys if k not in val]
        ok = len(missing) == 0
        return ok, f"Missing keys: {missing}" if missing else "All keys present"

    @staticmethod
    def _check_len_equals(val, a):
        expected = a["expected_len"]
        ok = len(val) == expected
        return ok, f"len={len(val)}, expected={expected} → {ok}"

    @staticmethod
    def _check_classification(val, a):
        expected = a["expected"]
        ok = str(val).lower().strip() == str(expected).lower().strip()
        return ok, f"'{val}' == '{expected}' → {ok}"

    @staticmethod
    def _check_all_positive(val, _a):
        items = val.values() if isinstance(val, dict) else val
        ok = all(float(v) > 0 for v in items)
        return ok, f"all_positive → {ok}"

    @staticmethod
    def _check_sorted_order(val, a):
        ascending = a.get("ascending", True)
        lst = list(val)
        ok = lst == sorted(lst, reverse=not ascending)
        return ok, f"sorted({'asc' if ascending else 'desc'}) → {ok}"

    @staticmethod
    def _check_contains_all(val, a):
        items = a["items"]
        missing = [i for i in items if i not in val]
        ok = len(missing) == 0
        return ok, f"Missing: {missing}" if missing else "All items present"


# ---------------------------------------------------------------------------
# Timeout context manager
# ---------------------------------------------------------------------------

class Timeout:
    def __init__(self, seconds):
        self.seconds = seconds

    def __enter__(self):
        if hasattr(signal, "SIGALRM"):
            signal.signal(signal.SIGALRM, self._handler)
            signal.alarm(self.seconds)
        return self

    def __exit__(self, *args):
        if hasattr(signal, "SIGALRM"):
            signal.alarm(0)

    @staticmethod
    def _handler(_signum, _frame):
        raise TimeoutError("Code execution timed out")


# ---------------------------------------------------------------------------
# LLM code generation
# ---------------------------------------------------------------------------

def generate_code(client, model, question, context=None):
    """Call LLM to generate Python code for the task."""
    if context:
        prompt = CODE_GEN_PROMPT.format(context=context, question=question)
    else:
        prompt = PRETRAIN_PROMPT.format(question=question)

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=4096,
        )
        code = resp.choices[0].message.content.strip()
    except Exception as exc:
        return None, str(exc)

    # Strip markdown code fences if present
    if code.startswith("```python"):
        code = code[len("```python"):].strip()
    if code.startswith("```"):
        code = code[3:].strip()
    if code.endswith("```"):
        code = code[:-3].strip()

    return code, None


# ---------------------------------------------------------------------------
# Code execution + assertion checking
# ---------------------------------------------------------------------------

def run_testcase(tc, generated_code=None):
    """Execute test case and return results.

    If generated_code is provided, execute that instead of the reference
    solution_code.
    """
    code = generated_code if generated_code else tc["solution_code"]
    timeout = tc.get("timeout_seconds", 120)
    setup = tc.get("setup_code", "")

    namespace = {}

    try:
        with Timeout(timeout):
            # Execute setup
            if setup:
                exec(setup, namespace)

            # Execute solution
            exec(code, namespace)
    except TimeoutError:
        return {"error": "timeout", "assertions": [], "score": 0.0}
    except Exception as exc:
        return {
            "error": f"execution_error: {exc}",
            "traceback": traceback.format_exc(),
            "assertions": [],
            "score": 0.0,
        }

    # Run assertions
    assertion_results = []
    passed_count = 0

    for assertion in tc["assertions"]:
        ok, msg = AssertionChecker.check(assertion, namespace)
        assertion_results.append({
            "type": assertion["type"],
            "target": assertion["target"],
            "passed": ok,
            "message": msg,
        })
        if ok:
            passed_count += 1

    total = len(tc["assertions"])
    score = passed_count / total if total > 0 else 0.0

    return {
        "error": None,
        "assertions": assertion_results,
        "passed": passed_count,
        "total": total,
        "score": round(score, 4),
    }


# ---------------------------------------------------------------------------
# Main evaluation loop
# ---------------------------------------------------------------------------

def evaluate(tasks, testcases, client, model, context, mode_name):
    """Run full evaluation for a given context mode."""
    task_map = {t["task_id"]: t for t in tasks}
    results = []

    for tc in tqdm(testcases, desc=f"Evaluating [{mode_name}]"):
        task_id = tc["task_id"]
        test_id = tc["test_id"]
        task = task_map.get(task_id, {})
        question = task.get("question", "")

        # Generate code from LLM
        code, gen_err = generate_code(client, model, question, context)

        if gen_err:
            results.append({
                "task_id": task_id,
                "test_id": test_id,
                "mode": mode_name,
                "error": f"generation_error: {gen_err}",
                "generated_code": None,
                "score": 0.0,
            })
            continue

        # Execute and check assertions
        exec_result = run_testcase(tc, generated_code=code)

        results.append({
            "task_id": task_id,
            "test_id": test_id,
            "mode": mode_name,
            "generated_code": code,
            **exec_result,
        })

    return results


def verify_reference_solutions(testcases):
    """Verify that all reference solutions pass their assertions."""
    print("Verifying reference solutions...")
    all_pass = True
    for tc in tqdm(testcases, desc="Verifying references"):
        result = run_testcase(tc)
        if result["error"] or result["score"] < 1.0:
            all_pass = False
            print(f"  FAIL {tc['test_id']}: score={result['score']}")
            if result["error"]:
                print(f"    Error: {result['error']}")
            for a in result.get("assertions", []):
                if not a["passed"]:
                    print(f"    Failed: {a['type']} on {a['target']}: {a['message']}")
        else:
            print(f"  PASS {tc['test_id']}: score=1.0")

    return all_pass


def print_report(all_results, modes):
    """Print evaluation summary."""
    print("\n" + "=" * 70)
    print("EVALUATION REPORT")
    print("=" * 70)

    for mode in modes:
        mode_results = [r for r in all_results if r["mode"] == mode]
        if not mode_results:
            continue

        scores = [r["score"] for r in mode_results]
        avg = sum(scores) / len(scores) if scores else 0
        perfect = sum(1 for s in scores if s >= 1.0)
        nonzero = sum(1 for s in scores if s > 0)

        print(f"\n--- {mode.upper()} ---")
        print(f"  Tasks evaluated: {len(mode_results)}")
        print(f"  Average score:   {avg:.2%}")
        print(f"  Perfect (100%):  {perfect}/{len(mode_results)}")
        print(f"  Non-zero (>0%):  {nonzero}/{len(mode_results)}")

        print(f"\n  Per-task breakdown:")
        for r in mode_results:
            status = "PASS" if r["score"] >= 1.0 else ("PARTIAL" if r["score"] > 0 else "FAIL")
            err = f" [{r['error'][:40]}]" if r.get("error") else ""
            print(f"    {r['test_id']:8s} {status:7s} {r['score']:.2%}{err}")

    # Cross-mode comparison
    if len(modes) > 1:
        print(f"\n--- CROSS-MODE COMPARISON ---")
        for mode in modes:
            mode_results = [r for r in all_results if r["mode"] == mode]
            scores = [r["score"] for r in mode_results]
            avg = sum(scores) / len(scores) if scores else 0
            print(f"  {mode:20s}: {avg:.2%}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Skill Benchmark Evaluator v6.0")
    parser.add_argument("--mode", choices=["pretrain_only", "doc_only", "skill_only", "all", "verify"],
                        default="verify",
                        help="Evaluation mode")
    parser.add_argument("--skill-path", type=str, default=None,
                        help="Path to skill.md")
    parser.add_argument("--doc-path", type=str, default=None,
                        help="Path to article.md")
    parser.add_argument("--tasks", type=str, default=TASK_FILE,
                        help="Path to tasks.json")
    parser.add_argument("--testcases", type=str, default=TESTCASE_FILE,
                        help="Path to testcases.json")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL)
    parser.add_argument("--base-url", type=str, default=DEFAULT_BASE_URL)
    parser.add_argument("--api-key", type=str, default=DEFAULT_API_KEY)
    parser.add_argument("--output", type=str, default=None,
                        help="Save results to JSON file")
    parser.add_argument("--task-id", type=str, default=None,
                        help="Only evaluate specific task_id")
    parser.add_argument("--test-id", type=str, default=None,
                        help="Only evaluate specific test_id")

    args = parser.parse_args()

    # Load benchmark files
    script_dir = Path(__file__).parent
    tasks_path = script_dir / args.tasks if not os.path.isabs(args.tasks) else Path(args.tasks)
    tc_path = script_dir / args.testcases if not os.path.isabs(args.testcases) else Path(args.testcases)

    with open(tasks_path) as f:
        tasks = json.load(f)
    with open(tc_path) as f:
        testcases = json.load(f)

    # Filter if requested
    if args.task_id:
        testcases = [tc for tc in testcases if tc["task_id"] == args.task_id]
    if args.test_id:
        testcases = [tc for tc in testcases if tc["test_id"] == args.test_id]

    if not testcases:
        print("No test cases match the filter criteria.")
        sys.exit(1)

    # Verify mode: just check reference solutions
    if args.mode == "verify":
        ok = verify_reference_solutions(testcases)
        sys.exit(0 if ok else 1)

    # LLM evaluation modes
    client = OpenAI(base_url=args.base_url, api_key=args.api_key)

    modes = []
    if args.mode == "all":
        modes = ["pretrain_only", "doc_only", "skill_only"]
    else:
        modes = [args.mode]

    # Load contexts
    contexts = {}
    if "pretrain_only" in modes:
        contexts["pretrain_only"] = None

    if "doc_only" in modes:
        if not args.doc_path:
            print("Error: --doc-path required for doc_only mode")
            sys.exit(1)
        with open(args.doc_path) as f:
            contexts["doc_only"] = f.read()

    if "skill_only" in modes:
        if not args.skill_path:
            print("Error: --skill-path required for skill_only mode")
            sys.exit(1)
        with open(args.skill_path) as f:
            contexts["skill_only"] = f.read()

    # Run evaluation
    all_results = []
    for mode in modes:
        ctx = contexts.get(mode)
        results = evaluate(tasks, testcases, client, args.model, ctx, mode)
        all_results.extend(results)

    # Print report
    print_report(all_results, modes)

    # Save results
    if args.output:
        class NumpyEncoder(json.JSONEncoder):
            def default(self, obj):
                import numpy as np
                if isinstance(obj, (np.bool_,)):
                    return bool(obj)
                if isinstance(obj, (np.integer,)):
                    return int(obj)
                if isinstance(obj, (np.floating,)):
                    return float(obj)
                if isinstance(obj, np.ndarray):
                    return obj.tolist()
                return super().default(obj)

        with open(args.output, "w") as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False, cls=NumpyEncoder)
        print(f"\nResults saved to {args.output}")


if __name__ == "__main__":
    main()
