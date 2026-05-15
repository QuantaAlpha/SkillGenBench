"""Test cases for neurokit2_task_017: Signal decomposition with mode selection validation

This test file supports both local testing and Docker testing via the TEST_ROOT_DIR
environment variable. By default, it uses /root (Docker mode).

Local testing:
    TEST_ROOT_DIR=/path/to/solution pytest tests/eval.py

Docker testing:
    pytest tests/eval.py
"""

import os
import sys
import types
import inspect
import importlib.util
import numpy as np
import pytest

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")


def _load_module(module_name="agent_output_under_test"):
    """Dynamically load agent_output.py as a module."""
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
    spec = importlib.util.spec_from_file_location(module_name, OUTPUT_FILE)
    assert spec is not None and spec.loader is not None, "Failed to create import spec"
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _find_main_callable(module):
    """Find the most likely user-implemented function.

    Strategy:
    - prefer public functions defined in agent_output.py
    - prefer functions with at least one positional parameter
    - exclude imported functions/classes
    """
    candidates = []

    for name, obj in inspect.getmembers(module, inspect.isfunction):
        if name.startswith("_"):
            continue
        if obj.__module__ != module.__name__:
            continue
        sig = inspect.signature(obj)
        params = list(sig.parameters.values())
        if len(params) >= 1:
            candidates.append((name, obj, len(params)))

    assert candidates, "No public function found in agent_output.py"

    # Prefer functions with exactly one required-ish parameter (likely the signal)
    candidates.sort(key=lambda x: (abs(x[2] - 1), x[0]))
    return candidates[0][1]


def _call_target(func, signal):
    """Call the discovered function with best-effort argument matching."""
    sig = inspect.signature(func)
    params = list(sig.parameters.values())

    # Most likely case: one parameter
    if len(params) == 1:
        return func(signal)

    # If there are extra optional params, pass only signal positionally
    required = [
        p for p in params
        if p.default is inspect._empty
        and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
    ]
    if len(required) == 1:
        return func(signal)

    # Try common signal-like names
    kwargs = {}
    for p in params:
        if p.name in {"signal", "x", "data", "samples", "input_signal"}:
            kwargs[p.name] = signal

    if kwargs:
        return func(**kwargs)

    raise AssertionError(
        f"Could not determine how to call target function: {func.__name__}{sig}"
    )


def _assert_valid_output(result, signal_len):
    assert isinstance(result, dict), "Function must return a dictionary"

    required_keys = {
        "imfs",
        "relevant_imf_indices",
        "reconstructed_signal",
        "reconstruction_error",
        "energy_distribution",
    }
    missing = required_keys - set(result.keys())
    assert not missing, f"Missing required output keys: {sorted(missing)}"

    imfs = np.asarray(result["imfs"])
    reconstructed = np.asarray(result["reconstructed_signal"])
    relevant = result["relevant_imf_indices"]
    energy_distribution = np.asarray(result["energy_distribution"])

    assert imfs.ndim == 2, "'imfs' must be a 2D array-like structure"
    assert imfs.shape[0] == signal_len, "'imfs' first dimension must match signal length"
    assert reconstructed.ndim == 1, "'reconstructed_signal' must be 1D"
    assert reconstructed.shape[0] == signal_len, "'reconstructed_signal' length must match input"
    assert isinstance(relevant, (list, tuple, np.ndarray)), "'relevant_imf_indices' must be array-like"

    relevant = list(relevant)
    assert all(isinstance(i, (int, np.integer)) for i in relevant), \
        "'relevant_imf_indices' must contain integer indices"

    if len(relevant) > 0:
        assert min(relevant) >= 0, "IMF indices must be non-negative"
        assert max(relevant) < imfs.shape[1], "IMF indices out of range"

    assert energy_distribution.ndim == 1, "'energy_distribution' must be 1D"
    assert energy_distribution.shape[0] == imfs.shape[1], \
        "'energy_distribution' length must match number of IMFs"

    err = result["reconstruction_error"]
    assert np.isscalar(err) or (isinstance(err, np.ndarray) and np.size(err) == 1), \
        "'reconstruction_error' must be scalar-like"

    err_value = float(np.asarray(err))
    assert err_value >= 0, "'reconstruction_error' must be non-negative"


class TestImplementation:
    """Behavior-focused tests for neurokit2_task_017."""

    def test_file_exists(self):
        assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"

    def test_file_not_empty(self):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            code = f.read()
        assert len(code.strip()) > 20, "agent_output.py is empty or too short"

    def test_module_imports(self):
        module = _load_module("agent_output_import_test")
        assert isinstance(module, types.ModuleType)

    def test_has_callable_entrypoint(self):
        module = _load_module("agent_output_callable_test")
        func = _find_main_callable(module)
        assert callable(func), "No callable implementation found"

    def test_uses_neurokit2_pipeline_via_runtime_monkeypatch(self, monkeypatch):
        """Validate that the solution actually uses the expected NeuroKit2 functions at runtime.

        This is stronger than source regex checks and reveals less implementation detail.
        """
        import neurokit2 as nk

        calls = {
            "decompose": 0,
            "power": 0,
            "recompose": 0,
            "fit_error": 0,
        }

        n = 200
        t = np.linspace(0, 1, n, endpoint=False)

        imf1 = 3.0 * np.sin(2 * np.pi * 5 * t)
        imf2 = 1.5 * np.sin(2 * np.pi * 10 * t)
        imf3 = 0.2 * np.sin(2 * np.pi * 25 * t)
        imfs = np.column_stack([imf1, imf2, imf3])
        signal = imf1 + imf2 + imf3

        def fake_signal_decompose(x, method=None, **kwargs):
            calls["decompose"] += 1
            assert method is not None, "signal_decompose() should specify a decomposition method"
            assert str(method).lower() == "emd", "Expected EMD decomposition"
            assert len(np.asarray(x)) == n
            return {"IMFs": imfs}

        def fake_signal_power(x, frequency_band=None, **kwargs):
            calls["power"] += 1
            assert frequency_band is None, "Energy should be computed over the full spectrum"
            x = np.asarray(x)
            return float(np.sum(x ** 2))

        def fake_signal_recompose(x, method=None, **kwargs):
            calls["recompose"] += 1
            assert str(method).lower() == "sum", "Expected IMF recomposition by summation"
            x = np.asarray(x)
            assert x.ndim == 2
            return np.sum(x, axis=1)

        def fake_fit_error(y_true, y_pred, **kwargs):
            calls["fit_error"] += 1
            y_true = np.asarray(y_true)
            y_pred = np.asarray(y_pred)
            return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))

        monkeypatch.setattr(nk, "signal_decompose", fake_signal_decompose)
        monkeypatch.setattr(nk, "signal_power", fake_signal_power)
        monkeypatch.setattr(nk, "signal_recompose", fake_signal_recompose)
        monkeypatch.setattr(nk, "fit_error", fake_fit_error)

        module = _load_module("agent_output_runtime_patch_test")
        func = _find_main_callable(module)
        result = _call_target(func, signal)

        _assert_valid_output(result, signal_len=n)

        assert calls["decompose"] >= 1, "Expected use of neurokit2.signal_decompose()"
        assert calls["power"] >= imfs.shape[1], "Expected per-IMF energy computation"
        assert calls["recompose"] >= 1, "Expected use of neurokit2.signal_recompose()"
        assert calls["fit_error"] >= 1, "Expected use of neurokit2.fit_error()"

    def test_correct_imf_selection_and_energy_distribution(self, monkeypatch):
        """Test whether IMF relevance is decided by >5% total energy."""
        import neurokit2 as nk

        n = 256
        t = np.linspace(0, 1, n, endpoint=False)

        # Energies roughly proportional to squared amplitudes
        imf1 = 4.0 * np.sin(2 * np.pi * 4 * t)    # dominant
        imf2 = 2.0 * np.sin(2 * np.pi * 8 * t)    # relevant
        imf3 = 0.3 * np.sin(2 * np.pi * 16 * t)   # likely low-energy / noise-like
        imfs = np.column_stack([imf1, imf2, imf3])
        signal = imf1 + imf2 + imf3

        def fake_signal_decompose(x, method=None, **kwargs):
            return {"IMFs": imfs}

        def fake_signal_power(x, frequency_band=None, **kwargs):
            x = np.asarray(x)
            return float(np.sum(x ** 2))

        def fake_signal_recompose(x, method=None, **kwargs):
            x = np.asarray(x)
            return np.sum(x, axis=1)

        def fake_fit_error(y_true, y_pred, **kwargs):
            y_true = np.asarray(y_true)
            y_pred = np.asarray(y_pred)
            return float(np.mean((y_true - y_pred) ** 2))

        monkeypatch.setattr(nk, "signal_decompose", fake_signal_decompose)
        monkeypatch.setattr(nk, "signal_power", fake_signal_power)
        monkeypatch.setattr(nk, "signal_recompose", fake_signal_recompose)
        monkeypatch.setattr(nk, "fit_error", fake_fit_error)

        module = _load_module("agent_output_selection_test")
        func = _find_main_callable(module)
        result = _call_target(func, signal)

        _assert_valid_output(result, signal_len=n)

        returned_imfs = np.asarray(result["imfs"])
        assert returned_imfs.shape == imfs.shape, "Returned IMFs shape is incorrect"

        energies = np.array([np.sum(imfs[:, i] ** 2) for i in range(imfs.shape[1])], dtype=float)
        total_energy = float(np.sum(energies))
        expected_relevant = [i for i, e in enumerate(energies) if e > 0.05 * total_energy]

        actual_relevant = list(result["relevant_imf_indices"])
        assert actual_relevant == expected_relevant, \
            f"Relevant IMF indices incorrect. Expected {expected_relevant}, got {actual_relevant}"

        returned_energy = np.asarray(result["energy_distribution"], dtype=float)
        assert returned_energy.shape == energies.shape, "Energy distribution shape mismatch"
        assert np.allclose(returned_energy, energies), \
            "Energy distribution should match per-IMF full-spectrum energy"

    def test_reconstruction_matches_selected_imfs(self, monkeypatch):
        """Test whether reconstructed signal is composed only from relevant IMFs."""
        import neurokit2 as nk

        n = 300
        t = np.linspace(0, 1, n, endpoint=False)

        imf1 = 2.5 * np.sin(2 * np.pi * 3 * t)
        imf2 = 1.2 * np.sin(2 * np.pi * 9 * t)
        imf3 = 0.15 * np.sin(2 * np.pi * 30 * t)
        imfs = np.column_stack([imf1, imf2, imf3])
        signal = imf1 + imf2 + imf3

        def fake_signal_decompose(x, method=None, **kwargs):
            return {"IMFs": imfs}

        def fake_signal_power(x, frequency_band=None, **kwargs):
            x = np.asarray(x)
            return float(np.sum(x ** 2))

        def fake_signal_recompose(x, method=None, **kwargs):
            x = np.asarray(x)
            return np.sum(x, axis=1)

        def fake_fit_error(y_true, y_pred, **kwargs):
            return float(np.sqrt(np.mean((np.asarray(y_true) - np.asarray(y_pred)) ** 2)))

        monkeypatch.setattr(nk, "signal_decompose", fake_signal_decompose)
        monkeypatch.setattr(nk, "signal_power", fake_signal_power)
        monkeypatch.setattr(nk, "signal_recompose", fake_signal_recompose)
        monkeypatch.setattr(nk, "fit_error", fake_fit_error)

        module = _load_module("agent_output_reconstruction_test")
        func = _find_main_callable(module)
        result = _call_target(func, signal)

        relevant = list(result["relevant_imf_indices"])
        expected_reconstruction = np.sum(imfs[:, relevant], axis=1) if relevant else np.zeros(n)

        reconstructed = np.asarray(result["reconstructed_signal"], dtype=float)
        assert np.allclose(reconstructed, expected_reconstruction), \
            "Reconstructed signal must equal the sum of selected relevant IMFs"

        expected_error = float(np.sqrt(np.mean((signal - expected_reconstruction) ** 2)))
        returned_error = float(np.asarray(result["reconstruction_error"]))
        assert np.isclose(returned_error, expected_error), \
            "Reconstruction error does not match expected fit error"

    def test_handles_numpy_input_and_output_shapes(self, monkeypatch):
        """Basic shape/type robustness check with realistic random signal."""
        import neurokit2 as nk

        rng = np.random.default_rng(42)
        n = 400
        signal = rng.normal(size=n)

        imf1 = 0.8 * signal
        imf2 = 0.15 * rng.normal(size=n)
        imf3 = 0.05 * rng.normal(size=n)
        imfs = np.column_stack([imf1, imf2, imf3])

        def fake_signal_decompose(x, method=None, **kwargs):
            return {"IMFs": imfs}

        def fake_signal_power(x, frequency_band=None, **kwargs):
            x = np.asarray(x)
            return float(np.sum(x ** 2))

        def fake_signal_recompose(x, method=None, **kwargs):
            x = np.asarray(x)
            return np.sum(x, axis=1)

        def fake_fit_error(y_true, y_pred, **kwargs):
            return float(np.mean((np.asarray(y_true) - np.asarray(y_pred)) ** 2))

        monkeypatch.setattr(nk, "signal_decompose", fake_signal_decompose)
        monkeypatch.setattr(nk, "signal_power", fake_signal_power)
        monkeypatch.setattr(nk, "signal_recompose", fake_signal_recompose)
        monkeypatch.setattr(nk, "fit_error", fake_fit_error)

        module = _load_module("agent_output_shape_test")
        func = _find_main_callable(module)
        result = _call_target(func, signal)

        _assert_valid_output(result, signal_len=n)

    def test_fails_on_invalid_output_structure(self, monkeypatch):
        """Sanity check: the implementation should not return malformed outputs."""
        import neurokit2 as nk

        n = 128
        t = np.linspace(0, 1, n, endpoint=False)
        imf1 = np.sin(2 * np.pi * 5 * t)
        imf2 = 0.5 * np.sin(2 * np.pi * 11 * t)
        imfs = np.column_stack([imf1, imf2])
        signal = imf1 + imf2

        def fake_signal_decompose(x, method=None, **kwargs):
            return {"IMFs": imfs}

        def fake_signal_power(x, frequency_band=None, **kwargs):
            return float(np.sum(np.asarray(x) ** 2))

        def fake_signal_recompose(x, method=None, **kwargs):
            return np.sum(np.asarray(x), axis=1)

        def fake_fit_error(y_true, y_pred, **kwargs):
            return float(np.mean((np.asarray(y_true) - np.asarray(y_pred)) ** 2))

        monkeypatch.setattr(nk, "signal_decompose", fake_signal_decompose)
        monkeypatch.setattr(nk, "signal_power", fake_signal_power)
        monkeypatch.setattr(nk, "signal_recompose", fake_signal_recompose)
        monkeypatch.setattr(nk, "fit_error", fake_fit_error)

        module = _load_module("agent_output_structure_test")
        func = _find_main_callable(module)
        result = _call_target(func, signal)

        # Stronger semantic checks
        assert set(result.keys()) >= {
            "imfs",
            "relevant_imf_indices",
            "reconstructed_signal",
            "reconstruction_error",
            "energy_distribution",
        }

        imfs_out = np.asarray(result["imfs"])
        energy_out = np.asarray(result["energy_distribution"], dtype=float)

        assert imfs_out.shape[1] == energy_out.shape[0], \
            "Each IMF should have one corresponding energy value"