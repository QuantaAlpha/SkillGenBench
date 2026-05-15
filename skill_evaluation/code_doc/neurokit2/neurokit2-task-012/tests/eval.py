"""Test cases for neurokit2_task_012: Fractal dimension comparison across multiple methods

Local:
    TEST_ROOT_DIR=/path/to/solution pytest tests/eval.py

Docker:
    pytest tests/eval.py
"""

import os
import math
import importlib.util
import inspect
import numpy as np
import pytest

try:
    import neurokit2 as nk
except Exception:
    nk = None

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")

REQUIRED_METHODS = {"katz", "petrosian", "sevcik", "higuchi", "dfa"}


def load_agent_module():
    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def get_target_function(module):
    """
    Prefer the expected function name if present.
    Fall back to exactly one user-defined public function with one required argument.
    """
    preferred_names = [
        "fractal_dimension_comparison",
        "compare_fractal_dimensions",
        "analyze_fractal_dimensions",
    ]
    for name in preferred_names:
        if hasattr(module, name) and callable(getattr(module, name)):
            return getattr(module, name)

    candidates = []
    for name, obj in inspect.getmembers(module, inspect.isfunction):
        if name.startswith("_"):
            continue
        if obj.__module__ != module.__name__:
            continue
        sig = inspect.signature(obj)
        required_params = [
            p for p in sig.parameters.values()
            if p.default is inspect._empty
            and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
        ]
        if len(required_params) == 1:
            candidates.append(obj)

    assert len(candidates) == 1, (
        "Could not uniquely identify target function. "
        "Please define a single public function taking one required argument "
        "or use a clear function name such as fractal_dimension_comparison."
    )
    return candidates[0]


def assert_finite_number(x, msg="value must be a finite number"):
    assert isinstance(x, (int, float, np.floating, np.integer)), msg
    assert np.isfinite(float(x)), msg


def normalize_method_names(method_dict):
    """
    Normalize keys like 'fractal_katz', 'Katz', 'katz_fd' -> canonical required names.
    """
    normalized = {}
    for k, v in method_dict.items():
        key = str(k).strip().lower()
        if "katz" in key:
            normalized["katz"] = v
        elif "petrosian" in key:
            normalized["petrosian"] = v
        elif "sevcik" in key:
            normalized["sevcik"] = v
        elif "higuchi" in key:
            normalized["higuchi"] = v
        elif key == "dfa" or "fractal_dfa" in key or "detrended fluctuation" in key:
            normalized["dfa"] = v
        else:
            normalized[key] = v
    return normalized


def _scalarize_neurokit2_return(x):
    if isinstance(x, tuple) and x:
        return x[0]
    return x


def reference_dimensions(signal):
    assert nk is not None, "NeuroKit2 must be importable for this task"
    return {
        "katz": _scalarize_neurokit2_return(nk.fractal_katz(signal)),
        "petrosian": _scalarize_neurokit2_return(nk.fractal_petrosian(signal)),
        "sevcik": _scalarize_neurokit2_return(nk.fractal_sevcik(signal)),
        "higuchi": _scalarize_neurokit2_return(nk.fractal_higuchi(signal)),
        "dfa": _scalarize_neurokit2_return(nk.fractal_dfa(signal)),
    }


class TestImplementation:
    def test_file_exists(self):
        assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"

    def test_file_not_empty(self):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            code = f.read()
        assert len(code.strip()) > 20, "agent_output.py is empty or too short"

    def test_module_loads(self):
        load_agent_module()

    def test_has_callable_target_function(self):
        module = load_agent_module()
        func = get_target_function(module)
        assert callable(func), "Target function is not callable"

    def test_normal_signal_output_schema(self):
        module = load_agent_module()
        func = get_target_function(module)

        np.random.seed(42)
        signal = np.cumsum(np.random.randn(256)) * 0.1
        result = func(signal)

        assert isinstance(result, dict), "Function must return a dictionary"

        required_keys = {
            "dimensions_by_method",
            "consensus_dimension",
            "coefficient_of_variation",
            "outlier_methods",
            "method_disagreement_score",
        }
        missing = required_keys - set(result.keys())
        assert not missing, f"Missing required keys: {missing}"

        assert isinstance(result["dimensions_by_method"], dict), "'dimensions_by_method' must be a dict"
        assert isinstance(result["outlier_methods"], (list, tuple, set)), "'outlier_methods' must be a list/tuple/set"

    def test_computes_required_methods_on_reasonable_signal(self):
        module = load_agent_module()
        func = get_target_function(module)

        np.random.seed(0)
        signal = np.cumsum(np.random.randn(512)) * 0.05
        result = func(signal)

        dims = normalize_method_names(result["dimensions_by_method"])
        missing = REQUIRED_METHODS - set(dims.keys())
        assert not missing, f"Missing required methods in output: {missing}"

        for method in REQUIRED_METHODS:
            assert_finite_number(dims[method], f"Dimension for {method} must be finite numeric")

        refs = reference_dimensions(signal)
        for method in REQUIRED_METHODS:
            got = float(dims[method])
            exp = float(refs[method])
            assert math.isfinite(exp)
            assert abs(got - exp) <= 1e-6 + 1e-6 * abs(exp), (
                f"Returned dimension for '{method}' must match NeuroKit2 reference (defaults). "
                f"got={got}, expected={exp}"
            )

    def test_values_change_with_input_signal(self):
        module = load_agent_module()
        func = get_target_function(module)

        np.random.seed(11)
        s1 = np.cumsum(np.random.randn(512)) * 0.05
        np.random.seed(12)
        s2 = np.cumsum(np.random.randn(512)) * 0.05

        r1 = func(s1)
        r2 = func(s2)

        d1 = normalize_method_names(r1["dimensions_by_method"])
        d2 = normalize_method_names(r2["dimensions_by_method"])

        deltas = []
        for m in REQUIRED_METHODS:
            if m in d1 and m in d2:
                deltas.append(abs(float(d1[m]) - float(d2[m])))
        assert deltas, "Expected at least one overlapping method between two runs"
        assert any(d > 1e-8 for d in deltas), "All method outputs are identical across different signals"

    def test_accepts_numpy_array_and_list_input_consistently(self):
        module = load_agent_module()
        func = get_target_function(module)

        np.random.seed(1)
        arr = np.cumsum(np.random.randn(300)) * 0.1
        lst = arr.tolist()

        result_arr = func(arr)
        result_lst = func(lst)

        dims_arr = normalize_method_names(result_arr["dimensions_by_method"])
        dims_lst = normalize_method_names(result_lst["dimensions_by_method"])

        assert REQUIRED_METHODS.issubset(dims_arr.keys())
        assert REQUIRED_METHODS.issubset(dims_lst.keys())

        for method in REQUIRED_METHODS:
            assert abs(float(dims_arr[method]) - float(dims_lst[method])) < 1e-6, (
                f"List and ndarray input should produce same result for {method}"
            )

    def test_short_signal_is_handled_gracefully(self):
        module = load_agent_module()
        func = get_target_function(module)

        signal = np.array([1.0, 2.0, 1.5, 2.5, 1.8])

        try:
            result = func(signal)
        except ValueError as e:
            assert any(word in str(e).lower() for word in ["short", "length", "few"]), (
                "If raising ValueError for short input, message should mention length/shortness"
            )
            return

        assert isinstance(result, dict), "Short-signal handling should still return a dict if not raising"
        assert "dimensions_by_method" in result
        assert "outlier_methods" in result

        dims = result["dimensions_by_method"]
        assert isinstance(dims, dict), "dimensions_by_method must remain a dict on short signals"

        # Allow fewer than 5 methods for short signals, but any returned values must be valid
        for method, value in dims.items():
            assert_finite_number(value, f"Short-signal result for {method} must be finite numeric")

    def test_invalid_inputs_raise_clean_errors(self):
        module = load_agent_module()
        func = get_target_function(module)

        bad_inputs = [
            np.array([]),
            np.array([1.0]),
            np.array([[1.0, 2.0], [3.0, 4.0]]),
            np.array([1.0, np.nan, 2.0]),
            np.array([1.0, np.inf, 2.0]),
        ]

        for bad in bad_inputs:
            with pytest.raises((ValueError, TypeError)):
                func(bad)

    def test_coefficient_of_variation_matches_dimensions(self):
        module = load_agent_module()
        func = get_target_function(module)

        np.random.seed(2)
        signal = np.cumsum(np.random.randn(400)) * 0.05
        result = func(signal)

        dims = list(normalize_method_names(result["dimensions_by_method"]).values())
        dims = np.asarray(dims, dtype=float)

        assert len(dims) >= 2, "Need at least 2 valid methods to compute CV"
        mean_dim = float(np.mean(dims))
        std_dim = float(np.std(dims, ddof=1)) if len(dims) > 1 else 0.0
        expected_cv = std_dim / abs(mean_dim) if mean_dim != 0 else 0.0

        assert_finite_number(result["coefficient_of_variation"], "CV must be finite numeric")
        assert abs(float(result["coefficient_of_variation"]) - expected_cv) < 1e-6

    def test_outlier_detection_matches_2std_rule(self):
        module = load_agent_module()
        func = get_target_function(module)

        np.random.seed(3)
        signal = np.cumsum(np.random.randn(500)) * 0.05
        result = func(signal)

        dims = normalize_method_names(result["dimensions_by_method"])
        values = np.asarray(list(dims.values()), dtype=float)

        if len(values) < 2:
            pytest.skip("Not enough valid methods to test outlier logic")

        mean_dim = float(np.mean(values))
        std_dim = float(np.std(values, ddof=1))
        expected_outliers = {
            method for method, value in dims.items()
            if abs(float(value) - mean_dim) > 2 * std_dim
        }

        reported = {str(x).strip().lower() for x in result["outlier_methods"]}
        # allow loose naming in output
        normalized_reported = set()
        for name in reported:
            for canon in REQUIRED_METHODS:
                if canon in name:
                    normalized_reported.add(canon)

        assert normalized_reported == expected_outliers, (
            f"Outlier methods should match 2*std rule. "
            f"Expected {expected_outliers}, got {normalized_reported}"
        )

    def test_consensus_excludes_outliers(self):
        module = load_agent_module()
        func = get_target_function(module)

        np.random.seed(4)
        signal = np.cumsum(np.random.randn(500)) * 0.05
        result = func(signal)

        dims = normalize_method_names(result["dimensions_by_method"])
        reported = {str(x).strip().lower() for x in result["outlier_methods"]}

        normalized_outliers = set()
        for name in reported:
            for canon in REQUIRED_METHODS:
                if canon in name:
                    normalized_outliers.add(canon)

        non_outlier_values = [
            float(v) for k, v in dims.items()
            if k not in normalized_outliers
        ]

        if not non_outlier_values:
            assert result["consensus_dimension"] is None
            return

        expected_consensus = float(np.mean(non_outlier_values))
        assert_finite_number(result["consensus_dimension"], "Consensus dimension must be finite numeric")
        assert abs(float(result["consensus_dimension"]) - expected_consensus) < 1e-6

    def test_method_disagreement_score_is_meaningful(self):
        module = load_agent_module()
        func = get_target_function(module)

        np.random.seed(5)
        signal = np.cumsum(np.random.randn(500)) * 0.05
        result = func(signal)

        dims = np.asarray(list(normalize_method_names(result["dimensions_by_method"]).values()), dtype=float)
        assert len(dims) >= 2, "Need at least 2 valid methods to assess disagreement"

        # Since the prompt does not define the exact formula, require a sensible nonnegative scalar.
        score = result["method_disagreement_score"]
        assert_finite_number(score, "method_disagreement_score must be finite numeric")
        assert float(score) >= 0, "method_disagreement_score must be nonnegative"

        # It should not contradict the CV: zero disagreement only if all methods equal
        if np.allclose(dims, dims[0]):
            assert abs(float(score)) < 1e-12, "Disagreement score should be zero when all methods agree"
        else:
            assert float(score) > 0, "Disagreement score should be positive when methods differ"

    def test_constant_signal_does_not_crash(self):
        module = load_agent_module()
        func = get_target_function(module)

        signal = np.ones(256)

        try:
            result = func(signal)
        except Exception as e:
            pytest.fail(f"Constant signal should be handled gracefully, but raised: {e}")

        assert isinstance(result, dict), "Constant signal should still return dict"
        assert "dimensions_by_method" in result
