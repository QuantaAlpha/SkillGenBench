"""Test cases for neurokit2_task_038: Hjorth parameters with signal feature validation

This test file supports both local testing and Docker testing via the TEST_ROOT_DIR
environment variable. By default, it uses /root (Docker mode).

Local testing:
    TEST_ROOT_DIR=/path/to/solution pytest tests/eval.py

Docker testing:
    pytest tests/eval.py
"""

import os
import sys
import math
import inspect
import importlib
import numbers
import numpy as np
import pytest

# Support both local and Docker testing
ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")


def _reload_agent_output():
    """Import or reload agent_output cleanly."""
    if ROOT_DIR not in sys.path:
        sys.path.insert(0, ROOT_DIR)

    if "agent_output" in sys.modules:
        del sys.modules["agent_output"]

    return importlib.import_module("agent_output")


def _cleanup_agent_output():
    """Clean import state after each functional test."""
    if ROOT_DIR in sys.path:
        try:
            sys.path.remove(ROOT_DIR)
        except ValueError:
            pass
    if "agent_output" in sys.modules:
        del sys.modules["agent_output"]


def _find_main_function(module):
    """
    Find the most likely user-defined entry function.

    Avoid grabbing imported callables or helper classes by mistake.
    """
    candidates = []

    for name, obj in vars(module).items():
        if not inspect.isfunction(obj):
            continue
        if obj.__module__ != module.__name__:
            continue

        try:
            sig = inspect.signature(obj)
        except (TypeError, ValueError):
            continue

        params = list(sig.parameters.values())

        # Accept functions with at least one positional-or-keyword argument.
        if len(params) >= 1:
            candidates.append((name, obj, sig))

    assert candidates, "No user-defined callable function found in agent_output.py"

    preferred_keywords = ("hjorth", "analy", "signal", "feature", "complex")
    preferred = [
        (name, obj, sig)
        for name, obj, sig in candidates
        if any(k in name.lower() for k in preferred_keywords)
    ]

    # Prefer a semantically named function if available.
    selected = preferred[0] if preferred else candidates[0]
    return selected[1]


def _call_main_function(func, signal):
    """Call user function with one signal argument."""
    try:
        return func(signal)
    except TypeError:
        # Some implementations may use keyword-only naming.
        try:
            return func(signal=signal)
        except TypeError as e:
            raise AssertionError(
                "Could not call the main function with a single signal argument"
            ) from e


def _assert_required_top_level_keys(result):
    required = {
        "hjorth_activity",
        "hjorth_mobility",
        "hjorth_complexity",
        "signal_classification",
        "validation_metrics",
        "comparison_with_other_complexity",
    }
    missing = required - set(result.keys())
    assert not missing, f"Missing required keys in result: {sorted(missing)}"


def _is_numeric_scalar(x):
    return isinstance(x, numbers.Real) and np.isfinite(x)


def _collect_numeric_items(obj, max_depth=4, _depth=0):
    """Recursively collect numeric scalars from nested dict/list structures."""
    if _depth > max_depth:
        return []

    found = []

    if isinstance(obj, dict):
        for v in obj.values():
            found.extend(_collect_numeric_items(v, max_depth=max_depth, _depth=_depth + 1))
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            found.extend(_collect_numeric_items(v, max_depth=max_depth, _depth=_depth + 1))
    else:
        if _is_numeric_scalar(obj):
            found.append(float(obj))

    return found


def _scalarize_nk_return(x):
    if isinstance(x, tuple) and x:
        return x[0]
    return x


def _extract_numeric_value(v):
    if _is_numeric_scalar(v):
        return float(v)
    if isinstance(v, dict):
        if "value" in v and _is_numeric_scalar(v["value"]):
            return float(v["value"])
    return None


def _normalize_measure_key(k: str) -> str:
    s = str(k).strip().lower()
    s = s.replace(" ", "_")
    return s


def _contains_keyword(obj, keywords, max_depth=4, _depth=0):
    """Recursively search for relevant keywords in dict keys."""
    if _depth > max_depth:
        return False

    if isinstance(obj, dict):
        for k, v in obj.items():
            ks = str(k).lower()
            if any(word in ks for word in keywords):
                return True
            if _contains_keyword(v, keywords, max_depth=max_depth, _depth=_depth + 1):
                return True
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            if _contains_keyword(v, keywords, max_depth=max_depth, _depth=_depth + 1):
                return True

    return False


def _count_nonempty_comparison_entries(comp):
    """Count entries that are not trivially empty/error-only."""
    count = 0
    for _, v in comp.items():
        if isinstance(v, dict):
            nums = _collect_numeric_items(v)
            if nums:
                count += 1
            else:
                # allow a nested structure that contains a non-empty informative payload
                if len(v) > 0:
                    count += 1
        else:
            if v is None:
                continue
            if isinstance(v, str) and not v.strip():
                continue
            count += 1
    return count


class TestImplementation:
    """Test the agent implementation for neurokit2_task_038."""

    def test_file_exists(self):
        assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"

    def test_file_not_empty(self):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            code = f.read()
        assert len(code.strip()) > 10, "agent_output.py is empty or too short"

    def test_static_uses_neurokit2_and_hjorth_api(self):
        """
        Keep a light static constraint:
        - must use NeuroKit2
        - must use complexity_hjorth rather than fully manual-only implementation
        """
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            code = f.read()

        code_lower = code.lower()

        assert (
            "import neurokit2" in code_lower or "from neurokit2" in code_lower
        ), "Implementation must import neurokit2"

        assert (
            "complexity_hjorth" in code
        ), "Implementation must use NeuroKit2's complexity_hjorth()"

    def test_static_mentions_other_complexity_measures(self):
        """
        Light static hint that the solution compares Hjorth with other complexity measures.
        Avoid over-constraining exact implementation style.
        """
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            code = f.read()

        code_lower = code.lower()

        has_other_measure_hint = any(
            token in code_lower
            for token in [
                "entropy_",
                "fractal_",
                "complexity_",
                "sample entropy",
                "approximate entropy",
                "petrosian",
                "higuchi",
                "katz",
                "dfa",
            ]
        )

        assert has_other_measure_hint, (
            "Implementation should compare Hjorth with at least some other "
            "complexity/entropy/fractal measures from NeuroKit2"
        )

    def test_functional_returns_required_structure(self):
        try:
            module = _reload_agent_output()
            func = _find_main_function(module)

            signal = np.sin(np.linspace(0, 10 * np.pi, 1000))
            result = _call_main_function(func, signal)

            assert isinstance(result, dict), "Function must return a dictionary"
            _assert_required_top_level_keys(result)

            assert isinstance(
                result["validation_metrics"], dict
            ), "'validation_metrics' must be a dictionary"

            assert isinstance(
                result["comparison_with_other_complexity"], dict
            ), "'comparison_with_other_complexity' must be a dictionary"

            assert isinstance(
                result["signal_classification"], str
            ), "'signal_classification' must be a string"

            assert result["signal_classification"].strip(), (
                "'signal_classification' must be a non-empty string"
            )

        finally:
            _cleanup_agent_output()

    def test_functional_hjorth_activity_matches_variance(self):
        """
        Hjorth activity should match signal variance closely.
        This is the most robust physics/statistics-based check here.
        """
        try:
            module = _reload_agent_output()
            func = _find_main_function(module)

            signal = np.sin(np.linspace(0, 10 * np.pi, 1000))
            result = _call_main_function(func, signal)

            activity = result["hjorth_activity"]
            expected_activity = np.var(signal)

            assert _is_numeric_scalar(activity), "'hjorth_activity' must be a finite numeric scalar"
            assert np.isclose(activity, expected_activity, rtol=0.02, atol=1e-8), (
                f"hjorth_activity ({activity}) does not match signal variance "
                f"({expected_activity}) closely enough"
            )

        finally:
            _cleanup_agent_output()

    def test_functional_hjorth_values_are_meaningful(self):
        """
        Check that mobility and complexity are not placeholder outputs.
        """
        try:
            module = _reload_agent_output()
            func = _find_main_function(module)

            signal = np.sin(np.linspace(0, 8 * np.pi, 1200))
            result = _call_main_function(func, signal)

            mobility = result["hjorth_mobility"]
            complexity = result["hjorth_complexity"]

            assert _is_numeric_scalar(mobility), "'hjorth_mobility' must be a finite numeric scalar"
            assert _is_numeric_scalar(complexity), "'hjorth_complexity' must be a finite numeric scalar"

            assert mobility > 0, "hjorth_mobility must be positive for a non-constant oscillatory signal"
            assert complexity >= 1.0, "hjorth_complexity should be >= 1.0"

        finally:
            _cleanup_agent_output()

    def test_functional_high_frequency_has_higher_mobility(self):
        """
        Hjorth mobility should generally increase with signal frequency content.
        This is a stronger behavioral check than merely verifying the field exists.
        """
        try:
            module = _reload_agent_output()
            func = _find_main_function(module)

            n = 1500
            t = np.linspace(0, 1, n, endpoint=False)

            low_freq_signal = np.sin(2 * np.pi * 2 * t)
            high_freq_signal = np.sin(2 * np.pi * 20 * t)

            low_result = _call_main_function(func, low_freq_signal)
            high_result = _call_main_function(func, high_freq_signal)

            low_mob = low_result["hjorth_mobility"]
            high_mob = high_result["hjorth_mobility"]

            assert _is_numeric_scalar(low_mob), "Low-frequency mobility must be numeric"
            assert _is_numeric_scalar(high_mob), "High-frequency mobility must be numeric"

            assert high_mob > low_mob, (
                f"Expected higher-frequency signal to have higher Hjorth mobility, "
                f"but got low={low_mob}, high={high_mob}"
            )

        finally:
            _cleanup_agent_output()

    def test_functional_validation_metrics_are_substantive(self):
        """
        validation_metrics should contain real validation content,
        not just a placeholder string.
        """
        try:
            module = _reload_agent_output()
            func = _find_main_function(module)

            rng = np.random.default_rng(123)
            signal = rng.normal(size=800)
            result = _call_main_function(func, signal)

            validation = result["validation_metrics"]
            assert isinstance(validation, dict), "validation_metrics must be a dictionary"

            # Must reference activity/variance style validation somewhere in keys/nesting.
            assert _contains_keyword(
                validation,
                keywords=("variance", "var", "activity", "mobility", "derivative"),
            ), (
                "validation_metrics should include variance/activity/mobility/"
                "derivative-related validation information"
            )

            numeric_values = _collect_numeric_items(validation)
            assert len(numeric_values) >= 1, (
                "validation_metrics should contain at least one numeric validation value"
            )

        finally:
            _cleanup_agent_output()

    def test_functional_comparison_with_other_complexity_is_real(self):
        """
        comparison_with_other_complexity should contain actual comparison payload,
        not just an empty/error-only dict.
        """
        try:
            module = _reload_agent_output()
            func = _find_main_function(module)

            signal = np.sin(np.linspace(0, 10 * np.pi, 1000))
            result = _call_main_function(func, signal)

            comparison = result["comparison_with_other_complexity"]
            assert isinstance(comparison, dict), "comparison_with_other_complexity must be a dictionary"

            assert len(comparison) >= 2, "comparison_with_other_complexity should include at least two measures or entries"

            nonempty_entries = _count_nonempty_comparison_entries(comparison)
            assert nonempty_entries >= 2, (
                "comparison_with_other_complexity must contain at least two non-empty entries"
            )

            # Check that at least one key looks like a NeuroKit-style complexity measure.
            measure_keywords = [
                "entropy",
                "fractal",
                "sample",
                "approximate",
                "fuzzy",
                "shannon",
                "petrosian",
                "higuchi",
                "katz",
                "dfa",
                "detrended",
                "lz",
                "lyapunov",
            ]

            has_named_measure = any(
                any(keyword in str(k).lower() for keyword in measure_keywords)
                for k in comparison.keys()
            )

            assert has_named_measure, (
                "comparison_with_other_complexity should include clearly named "
                "entropy/fractal/complexity measures"
            )

            # Require at least one numeric result somewhere in the comparison payload.
            numeric_values = _collect_numeric_items(comparison)
            assert len(numeric_values) >= 1, (
                "comparison_with_other_complexity should contain at least one numeric measure"
            )

            # Stronger semantic binding: require at least 2 concrete NK measure keys and values
            try:
                import neurokit2 as nk
            except Exception as e:
                pytest.fail(f"NeuroKit2 must be importable for this task: {e}")

            ref = {
                "entropy_shannon": float(_scalarize_nk_return(nk.entropy_shannon(signal))),
                "entropy_sample": float(_scalarize_nk_return(nk.entropy_sample(signal))),
                "fractal_katz": float(_scalarize_nk_return(nk.fractal_katz(signal))),
                "fractal_petrosian": float(_scalarize_nk_return(nk.fractal_petrosian(signal))),
                "fractal_higuchi": float(_scalarize_nk_return(nk.fractal_higuchi(signal))),
                "fractal_dfa": float(_scalarize_nk_return(nk.fractal_dfa(signal))),
            }

            normalized = {_normalize_measure_key(k): v for k, v in comparison.items()}
            used = []
            for key, expected in ref.items():
                if key in normalized:
                    got = _extract_numeric_value(normalized[key])
                    if got is None:
                        continue
                    assert np.isfinite(got), f"comparison value for {key} must be finite"
                    assert np.isfinite(expected)
                    assert np.isclose(got, expected, rtol=1e-6, atol=1e-6), (
                        f"comparison value for {key} must match NeuroKit2 reference (defaults). "
                        f"got={got}, expected={expected}"
                    )
                    used.append(key)

            assert len(used) >= 2, (
                "comparison_with_other_complexity must include at least two of: "
                "entropy_shannon, entropy_sample, fractal_katz, fractal_petrosian, fractal_higuchi, fractal_dfa"
            )

        finally:
            _cleanup_agent_output()

    def test_functional_classification_distinguishes_signal_types(self):
        """
        Different signal profiles should generally not collapse to the exact same label.
        This does not force exact class names, only meaningful separation.
        """
        try:
            module = _reload_agent_output()
            func = _find_main_function(module)

            rng = np.random.default_rng(42)

            n = 1200
            t = np.linspace(0, 1, n, endpoint=False)

            smooth_low_freq = np.sin(2 * np.pi * 2 * t)
            noisy_high_freq = np.sin(2 * np.pi * 25 * t) + 0.6 * rng.normal(size=n)

            result1 = _call_main_function(func, smooth_low_freq)
            result2 = _call_main_function(func, noisy_high_freq)

            cls1 = str(result1["signal_classification"]).strip().lower()
            cls2 = str(result2["signal_classification"]).strip().lower()

            assert cls1 in {"low_frequency", "high_frequency", "invalid"}
            assert cls2 in {"low_frequency", "high_frequency", "invalid"}

            assert cls1 == "low_frequency", "Smooth low-frequency signal should be classified as low_frequency"
            assert cls2 == "high_frequency", "Noisy high-frequency signal should be classified as high_frequency"

        finally:
            _cleanup_agent_output()

    def test_functional_accepts_python_list_input(self):
        """
        The implementation should be reasonably robust to list input,
        not only numpy arrays.
        """
        try:
            module = _reload_agent_output()
            func = _find_main_function(module)

            signal = [0.0, 1.0, 0.0, -1.0] * 300
            result = _call_main_function(func, signal)

            assert isinstance(result, dict), "Function should accept list input and return a dict"
            _assert_required_top_level_keys(result)

        finally:
            _cleanup_agent_output()

    def test_functional_constant_signal_is_handled_reasonably(self):
        """
        Constant signals are a common edge case for Hjorth and entropy-like features.
        The implementation may either:
        - handle it gracefully and return a dict, or
        - raise a clear ValueError.
        """
        try:
            module = _reload_agent_output()
            func = _find_main_function(module)

            signal = np.ones(500)

            try:
                result = _call_main_function(func, signal)
            except ValueError as e:
                msg = str(e).lower()
                assert any(
                    token in msg for token in ["constant", "short", "invalid", "signal", "input"]
                ), "If raising ValueError, message should be clear and input-related"
                return

            assert isinstance(result, dict), "Constant signal case should return dict or raise clear ValueError"
            _assert_required_top_level_keys(result)

            activity = result["hjorth_activity"]
            assert _is_numeric_scalar(activity), "hjorth_activity must be numeric for constant signal case"
            assert abs(activity) < 1e-8, (
                f"For a constant signal, hjorth_activity should be near zero, got {activity}"
            )

        finally:
            _cleanup_agent_output()

    def test_functional_short_signal_is_handled_reasonably(self):
        """
        Very short signals are another real edge case.
        Allow either graceful output or a clear ValueError.
        """
        try:
            module = _reload_agent_output()
            func = _find_main_function(module)

            signal = np.array([1.0, 2.0, 1.5, 2.5, 2.0])

            try:
                result = _call_main_function(func, signal)
            except ValueError as e:
                msg = str(e).lower()
                assert any(
                    token in msg for token in ["short", "length", "invalid", "signal", "input"]
                ), "If raising ValueError for short signal, message should be clear"
                return

            assert isinstance(result, dict), "Short-signal case should return dict or raise clear ValueError"
            _assert_required_top_level_keys(result)

        finally:
            _cleanup_agent_output()

    def test_functional_outputs_are_finite_when_numeric(self):
        """
        Numeric top-level outputs should not be NaN/inf on a standard signal.
        """
        try:
            module = _reload_agent_output()
            func = _find_main_function(module)

            rng = np.random.default_rng(2026)
            signal = np.sin(np.linspace(0, 12 * np.pi, 1000)) + 0.1 * rng.normal(size=1000)
            result = _call_main_function(func, signal)

            for key in ["hjorth_activity", "hjorth_mobility", "hjorth_complexity"]:
                value = result[key]
                assert _is_numeric_scalar(value), f"{key} must be a finite numeric scalar"

        finally:
            _cleanup_agent_output()
