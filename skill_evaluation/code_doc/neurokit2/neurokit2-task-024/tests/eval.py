"""Test cases for neurokit2_task_024: Signal detrending with method comparison

This test file supports both local testing and Docker testing via the TEST_ROOT_DIR
environment variable. By default, it uses /root (Docker mode).

Local testing:
    TEST_ROOT_DIR=/path/to/solution pytest tests/eval.py

Docker testing:
    pytest tests/eval.py
"""

import os
import importlib.util
import inspect
import ast
from typing import Any

import numpy as np
import pytest

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")


def load_module():
    """Dynamically load agent_output.py as a Python module."""
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"

    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    assert spec is not None
    assert spec.loader is not None, "Failed to create module loader for agent_output.py"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_code():
    """Read raw source code from agent_output.py."""
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
    with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
        return f.read()


def find_primary_callable(module):
    """Find the main user-implemented callable.

    Preference order:
    1. Common likely function names
    2. Any public function defined in agent_output.py
    """
    preferred_names = [
        "detrending_analysis",
        "analyze_detrending",
        "compare_detrending_methods",
        "signal_detrending_analysis",
        "analyze_signal_detrending",
    ]

    for name in preferred_names:
        obj = getattr(module, name, None)
        if callable(obj):
            return obj

    candidates = []
    for name in dir(module):
        if name.startswith("_"):
            continue
        obj = getattr(module, name)
        if callable(obj):
            try:
                src_file = inspect.getsourcefile(obj)
            except Exception:
                src_file = None
            if src_file and os.path.abspath(src_file) == os.path.abspath(OUTPUT_FILE):
                candidates.append((name, obj))

    assert candidates, "No public callable function found in agent_output.py"
    return candidates[0][1]


def get_detrended_signals(result):
    """Extract detrended signals from either nested or flat output styles.

    Accepts either:
    {
        "detrended_signals": {"linear": ..., "polynomial": ..., "spline": ...},
        ...
    }

    or flat:
    {
        "detrended_linear": ...,
        "detrended_polynomial": ...,
        ...
    }
    """
    if "detrended_signals" in result:
        detrended = result["detrended_signals"]
        assert isinstance(detrended, dict), "'detrended_signals' must be a dict"
        return detrended

    flat = {}
    for key, value in result.items():
        if key.startswith("detrended_"):
            method = key[len("detrended_") :]
            flat[method] = value

    assert flat, (
        "Output must contain either a 'detrended_signals' dict or flat keys like "
        "'detrended_linear', 'detrended_polynomial', etc."
    )
    return flat


def estimate_linear_slope(y):
    """Estimate first-order slope magnitude."""
    y = np.asarray(y, dtype=float)
    x = np.arange(len(y), dtype=float)
    coef = np.polyfit(x, y, deg=1)
    return float(coef[0])


def low_frequency_energy_ratio(y):
    """Crude measure of low-frequency dominance using FFT.

    Higher values suggest stronger trend / low-frequency content.
    """
    y = np.asarray(y, dtype=float)
    y = y - np.mean(y)
    fft = np.fft.rfft(y)
    power = np.abs(fft) ** 2

    if len(power) <= 1:
        return 0.0

    # Ignore DC term; focus on lowest non-zero frequencies
    non_dc = power[1:]
    k = max(1, len(non_dc) // 20)  # lowest 5%
    low = np.sum(non_dc[:k])
    total = np.sum(non_dc)
    if total == 0:
        return 0.0
    return float(low / total)


def residual_trend_score(y):
    """Composite trend score: lower is better after detrending."""
    slope = abs(estimate_linear_slope(y))
    lowfreq = low_frequency_energy_ratio(y)
    return float(slope + lowfreq)


def make_signal(kind="linear", n=1200, seed=123):
    """Create synthetic signals with different trend types."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 12, n)

    # Signal component intended to be preserved
    clean = (
        0.9 * np.sin(2 * np.pi * 1.2 * t)
        + 0.35 * np.sin(2 * np.pi * 2.8 * t + 0.3)
    )

    if kind == "linear":
        trend = 0.6 * np.linspace(0, 1, n)
    elif kind == "polynomial":
        x = np.linspace(-1, 1, n)
        trend = 1.8 * x**2 - 0.4 * x
    elif kind == "curved":
        trend = 0.6 * np.sin(2 * np.pi * 0.06 * t) + 0.25 * np.cos(2 * np.pi * 0.025 * t)
    elif kind == "mixed":
        x = np.linspace(-1, 1, n)
        trend = 0.35 * np.linspace(0, 1, n) + 0.8 * x**2 + 0.25 * np.sin(2 * np.pi * 0.05 * t)
    else:
        raise ValueError(f"Unknown signal kind: {kind}")

    noise = 0.05 * rng.normal(size=n)
    signal = clean + trend + noise
    return signal.astype(float), trend.astype(float), clean.astype(float)


def call_agent_function(func, signal):
    """Invoke the user's function and normalize simple signature differences."""
    try:
        result = func(signal)
    except TypeError:
        try:
            result = func(signal=signal)
        except TypeError as e:
            raise AssertionError(
                "Failed to call the agent function with either func(signal) or func(signal=signal). "
                "Please expose a callable that accepts the input signal."
            ) from e

    assert isinstance(result, dict), "Function must return a dictionary"
    return result


class TestImplementation:
    """Behavior-focused validation for signal detrending comparison task."""

    def test_file_exists(self):
        assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"

    def test_file_not_empty(self):
        code = read_code()
        assert len(code.strip()) > 20, "agent_output.py is empty or too short"

    def test_module_imports(self):
        load_module()

    def test_has_public_callable(self):
        module = load_module()
        func = find_primary_callable(module)
        assert callable(func), "No callable implementation found"

    def test_uses_neurokit2_somewhere(self):
        """Light static guard: require NeuroKit2 usage, but do not overfit to exact implementation."""
        code = read_code()
        tree = ast.parse(code)

        imported_neurokit2 = False
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "neurokit2":
                        imported_neurokit2 = True
            elif isinstance(node, ast.ImportFrom):
                if node.module == "neurokit2":
                    imported_neurokit2 = True

        mentions_nk = "nk." in code or "neurokit2" in code
        assert imported_neurokit2 or mentions_nk, "Implementation must use NeuroKit2"

    def test_runtime_calls_neurokit2_signal_detrend(self, monkeypatch):
        module = load_module()
        func = find_primary_callable(module)

        try:
            import neurokit2 as nk
        except Exception as e:
            pytest.fail(f"NeuroKit2 must be importable for this task: {e}")

        calls = []
        original = nk.signal_detrend

        def spy(*args, **kwargs):
            method = kwargs.get("method")
            if method is None and len(args) >= 2:
                method = args[1]
            calls.append(method)
            return original(*args, **kwargs)

        monkeypatch.setattr(nk, "signal_detrend", spy)
        if hasattr(module, "nk"):
            monkeypatch.setattr(module.nk, "signal_detrend", spy, raising=False)
        if hasattr(module, "signal_detrend"):
            monkeypatch.setattr(module, "signal_detrend", spy, raising=False)

        signal, _, _ = make_signal("linear")
        _ = call_agent_function(func, signal)

        assert len(calls) >= 3, "Implementation must call nk.signal_detrend at least 3 times"
        distinct = {str(x).strip().lower() for x in calls if x is not None}
        assert len(distinct) >= 3, "Implementation must call nk.signal_detrend with at least 3 distinct methods"

    def test_returns_dictionary(self):
        module = load_module()
        func = find_primary_callable(module)
        signal, _, _ = make_signal("linear")
        result = call_agent_function(func, signal)
        assert isinstance(result, dict), "Function must return a dictionary"

    def test_output_contains_required_top_level_fields(self):
        module = load_module()
        func = find_primary_callable(module)
        signal, _, _ = make_signal("linear")
        result = call_agent_function(func, signal)

        required = {"best_method", "power_removal_by_method", "method_comparison"}
        missing = required - set(result.keys())
        assert not missing, f"Missing required output keys: {sorted(missing)}"

    def test_returns_at_least_3_methods(self):
        module = load_module()
        func = find_primary_callable(module)
        signal, _, _ = make_signal("linear")
        result = call_agent_function(func, signal)

        detrended = get_detrended_signals(result)
        assert len(detrended) >= 3, "Must provide at least 3 detrending methods"

    def test_all_detrended_signals_match_input_shape_and_are_finite(self):
        module = load_module()
        func = find_primary_callable(module)
        signal, _, _ = make_signal("linear")
        result = call_agent_function(func, signal)

        detrended = get_detrended_signals(result)

        for method, arr in detrended.items():
            arr = np.asarray(arr, dtype=float)
            assert arr.shape == signal.shape, f"Detrended output for method '{method}' has wrong shape"
            assert np.isfinite(arr).all(), f"Detrended output for method '{method}' contains NaN/inf"

    def test_metrics_cover_all_methods(self):
        module = load_module()
        func = find_primary_callable(module)
        signal, _, _ = make_signal("linear")
        result = call_agent_function(func, signal)

        detrended = get_detrended_signals(result)
        methods = set(detrended.keys())

        power = result["power_removal_by_method"]
        comparison = result["method_comparison"]

        assert isinstance(power, dict), "'power_removal_by_method' must be a dict"
        assert isinstance(comparison, dict), "'method_comparison' must be a dict"

        assert methods.issubset(set(power.keys())), (
            "power_removal_by_method must contain entries for every detrending method"
        )
        assert methods.issubset(set(comparison.keys())), (
            "method_comparison must contain entries for every detrending method"
        )

        for method in methods:
            power_value = float(power[method])
            comp_value = float(comparison[method])
            assert np.isfinite(power_value), f"Non-finite power metric for method '{method}'"
            assert np.isfinite(comp_value), f"Non-finite comparison metric for method '{method}'"

    def test_best_method_is_valid_method_name(self):
        module = load_module()
        func = find_primary_callable(module)
        signal, _, _ = make_signal("linear")
        result = call_agent_function(func, signal)

        detrended = get_detrended_signals(result)
        methods = set(detrended.keys())

        assert result["best_method"] in methods, (
            "best_method must correspond to one of the returned detrending methods"
        )

    def test_best_method_matches_comparison_metric_minimum(self):
        """Assume lower comparison metric means better detrending quality."""
        module = load_module()
        func = find_primary_callable(module)
        signal, _, _ = make_signal("linear")
        result = call_agent_function(func, signal)

        comparison = {k: float(v) for k, v in result["method_comparison"].items()}
        expected_best = min(comparison, key=lambda k: comparison[k])

        assert result["best_method"] == expected_best, (
            "best_method should match the method with the best (lowest) comparison metric"
        )

    @pytest.mark.parametrize("kind", ["linear", "polynomial", "curved", "mixed"])
    def test_at_least_one_method_reduces_residual_trend(self, kind):
        """Behavioral core: some detrending method should genuinely reduce trend."""
        module = load_module()
        func = find_primary_callable(module)
        signal, _, _ = make_signal(kind)
        result = call_agent_function(func, signal)

        detrended = get_detrended_signals(result)
        original_score = residual_trend_score(signal)

        improved_methods = []
        for method, arr in detrended.items():
            arr = np.asarray(arr, dtype=float)
            score = residual_trend_score(arr)
            if score < original_score:
                improved_methods.append(method)

        assert improved_methods, (
            f"No detrending method reduced the residual trend score for '{kind}' signal"
        )

    @pytest.mark.parametrize("kind", ["linear", "polynomial", "curved"])
    def test_best_method_output_is_self_consistent_with_returned_signals(self, kind):
        """Best method should correspond to one of the returned outputs and metrics."""
        module = load_module()
        func = find_primary_callable(module)
        signal, _, _ = make_signal(kind)
        result = call_agent_function(func, signal)

        detrended = get_detrended_signals(result)
        best = result["best_method"]

        assert best in detrended, f"best_method '{best}' missing from returned detrended signals"
        assert best in result["power_removal_by_method"], (
            f"best_method '{best}' missing from power_removal_by_method"
        )
        assert best in result["method_comparison"], (
            f"best_method '{best}' missing from method_comparison"
        )

    def test_power_removal_is_nontrivial_on_trended_signal(self):
        """At least one method should remove measurable power on a strongly trended signal."""
        module = load_module()
        func = find_primary_callable(module)
        signal, _, _ = make_signal("mixed")
        result = call_agent_function(func, signal)

        power = {k: float(v) for k, v in result["power_removal_by_method"].items()}
        assert any(v > 0 for v in power.values()), (
            "At least one detrending method should remove non-zero power on a trended signal"
        )

    def test_comparison_metrics_show_method_variation(self):
        """Avoid trivial hard-coded identical metrics across all methods."""
        module = load_module()
        func = find_primary_callable(module)
        signal, _, _ = make_signal("mixed")
        result = call_agent_function(func, signal)

        comparison = [float(v) for v in result["method_comparison"].values()]
        rounded = {round(v, 10) for v in comparison}

        assert len(rounded) > 1, (
            "All comparison metrics are identical; this suggests methods were not meaningfully compared"
        )

    def test_handles_numpy_array_input_cleanly(self):
        module = load_module()
        func = find_primary_callable(module)

        rng = np.random.default_rng(7)
        signal = rng.normal(size=800).astype(float)

        result = call_agent_function(func, signal)
        assert isinstance(result, dict), "Function must return dict for plain numpy array input"

        detrended = get_detrended_signals(result)
        assert len(detrended) >= 3, "Must still return at least 3 methods on generic input"

    def test_no_empty_method_names(self):
        module = load_module()
        func = find_primary_callable(module)
        signal, _, _ = make_signal("linear")
        result = call_agent_function(func, signal)

        detrended = get_detrended_signals(result)
        for method in detrended.keys():
            assert isinstance(method, str) and method.strip(), "Method names must be non-empty strings"
