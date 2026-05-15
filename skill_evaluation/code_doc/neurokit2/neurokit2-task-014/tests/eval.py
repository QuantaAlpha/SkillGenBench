"""Test cases for neurokit2_task_014: EEG microstate analysis with optimal cluster number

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


# Support both local and Docker testing
ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")


# ----------------------------
# Helpers
# ----------------------------

def load_module():
    """Dynamically load agent_output.py as a module."""
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"

    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None, "Failed to create loader for agent_output.py"
    spec.loader.exec_module(module)
    return module


def find_target_function(module):
    """Find the user-implemented target function.

    Strongly prefers explicit canonical names. Falls back to the first user-defined
    callable with a plausible 2-argument signature.
    """
    preferred_names = [
        "eeg_microstate_analysis",
        "analyze_eeg_microstates",
        "microstate_analysis",
        "analyze_microstates",
    ]

    for name in preferred_names:
        fn = getattr(module, name, None)
        if callable(fn):
            return fn, name

    candidates = []
    for name in dir(module):
        if name.startswith("_"):
            continue
        obj = getattr(module, name)
        if not callable(obj):
            continue
        if getattr(obj, "__module__", None) != module.__name__:
            continue

        try:
            sig = inspect.signature(obj)
        except (TypeError, ValueError):
            continue

        params = list(sig.parameters.values())
        positional_like = [
            p for p in params
            if p.kind in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        ]
        if len(positional_like) >= 2:
            candidates.append((name, obj))

    assert candidates, (
        "No suitable user-defined function found in agent_output.py. "
        "Expected something like: eeg_microstate_analysis(eeg_data, sampling_rate)"
    )
    return candidates[0][1], candidates[0][0]


def ensure_module_has_nk_namespace(module):
    """Ensure module.nk exists so monkeypatch can attach fake NeuroKit2 functions.

    This makes the eval more tolerant if the agent forgot `import neurokit2 as nk`
    but still uses a global `nk` name or could accept patched namespace.
    """
    if not hasattr(module, "nk"):
        module.nk = types.SimpleNamespace()


def extract_labels_from_segment_result(segment_result):
    """Best-effort extraction of labels from a microstates_segment-like result."""
    if isinstance(segment_result, dict):
        for key in ["Sequence", "Labels", "Microstates_Sequence", "sequence", "labels"]:
            if key in segment_result:
                return np.asarray(segment_result[key])

    if isinstance(segment_result, tuple):
        # Try elements in tuple
        for item in segment_result:
            if isinstance(item, dict):
                for key in ["Sequence", "Labels", "Microstates_Sequence", "sequence", "labels"]:
                    if key in item:
                        return np.asarray(item[key])
            if isinstance(item, (list, np.ndarray)):
                arr = np.asarray(item)
                if arr.ndim == 1:
                    return arr

    if isinstance(segment_result, (list, np.ndarray)):
        arr = np.asarray(segment_result)
        if arr.ndim == 1:
            return arr

    raise AssertionError("Could not extract labels from segmentation result mock.")


# ----------------------------
# Tests
# ----------------------------

class TestImplementation:
    """Test the agent implementation for neurokit2_task_014."""

    def test_file_exists(self):
        assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"

    def test_file_not_empty(self):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            code = f.read()
        assert len(code.strip()) > 20, "agent_output.py is empty or too short"

    def test_imports_successfully(self):
        load_module()

    def test_has_plausible_entrypoint(self):
        module = load_module()
        fn, name = find_target_function(module)
        assert callable(fn), f"Resolved entrypoint {name!r} is not callable"

    def test_pipeline_calls_and_output_contract(self, monkeypatch):
        """Main behavioral test.

        Verifies:
        - preprocessing via eeg_rereference()
        - GFP computation via eeg_gfp()
        - optimal cluster search via microstates_findnumber()
        - segmentation uses optimal n_clusters
        - static params and transition matrix are computed
        - output structure matches the task contract
        - critical call ordering is correct
        """
        module = load_module()
        ensure_module_has_nk_namespace(module)

        try:
            import neurokit2 as nk
        except Exception as e:
            pytest.fail(f"NeuroKit2 must be importable for this task: {e}")
        fn, fn_name = find_target_function(module)

        rng = np.random.default_rng(123)
        eeg = rng.normal(size=(8, 500))
        reref_eeg = eeg + 0.01  # distinguish from input
        gfp = np.abs(rng.normal(size=500))
        gfp_peaks = np.array([10, 50, 100, 150, 200, 250, 300, 350, 420], dtype=int)
        optimal_n = 4
        labels = rng.integers(0, optimal_n, size=500)
        tm = np.full((optimal_n, optimal_n), 0.25)

        microstate_params = {
            "duration": np.array([20.0, 25.0, 22.5, 18.0]),
            "occurrence": np.array([4.0, 5.0, 4.5, 6.0]),
            "coverage": np.array([0.24, 0.26, 0.25, 0.25]),
        }

        calls = []

        def fake_eeg_rereference(x, reference="average", **kwargs):
            calls.append(("eeg_rereference", {"reference": reference, **kwargs}))
            assert isinstance(x, np.ndarray), "eeg_rereference input must be ndarray"
            assert x.shape == (8, 500), "Input EEG shape should be preserved"
            return reref_eeg

        def fake_eeg_gfp(x, sampling_rate=None, **kwargs):
            calls.append(("eeg_gfp", {"sampling_rate": sampling_rate, **kwargs}))
            assert isinstance(x, np.ndarray), "eeg_gfp input must be ndarray"
            assert x.shape == (8, 500), "eeg_gfp should receive rereferenced EEG shape"
            assert sampling_rate == 250, "eeg_gfp must receive provided sampling_rate"
            return gfp

        def fake_microstates_findnumber(x, **kwargs):
            calls.append(("microstates_findnumber", dict(kwargs)))
            assert isinstance(x, np.ndarray), "microstates_findnumber input must be ndarray"
            assert x.shape == (8, 500), "microstates_findnumber should receive EEG data"
            return optimal_n, {"scores": [0.2, 0.4, 0.8], "best": optimal_n}

        def fake_microstates_segment(x, n_microstates=None, **kwargs):
            calls.append(("microstates_segment", {"n_microstates": n_microstates, **kwargs}))
            assert isinstance(x, np.ndarray), "microstates_segment input must be ndarray"
            assert x.shape == (8, 500), "microstates_segment should receive EEG data"
            assert n_microstates == optimal_n, (
                "microstates_segment must use optimal cluster number returned by "
                "microstates_findnumber"
            )
            # Include multiple possible fields to maximize compatibility.
            return {
                "Sequence": labels,
                "Labels": labels,
                "Microstates": rng.normal(size=(optimal_n, 8)),
                "GEV": 0.71,
            }

        def fake_microstates_static(seq, sampling_rate=None, **kwargs):
            calls.append(("microstates_static", {"sampling_rate": sampling_rate, **kwargs}))
            seq = np.asarray(seq)
            assert seq.ndim == 1, "microstates_static should receive 1D label sequence"
            assert len(seq) == 500, "microstates_static should receive full sequence"
            assert sampling_rate == 250, "microstates_static should receive provided sampling_rate"
            return microstate_params

        def fake_transition_matrix(seq, **kwargs):
            calls.append(("transition_matrix", dict(kwargs)))
            seq = np.asarray(seq)
            assert seq.ndim == 1, "transition_matrix should receive 1D label sequence"
            assert len(seq) == 500, "transition_matrix should receive full sequence"
            return tm

        # Optional helper if agent explicitly computes GFP peaks via dedicated function.
        def fake_microstates_peaks(x, gfp=None, sampling_rate=None, **kwargs):
            calls.append(("microstates_peaks", {"sampling_rate": sampling_rate, **kwargs}))
            assert isinstance(x, np.ndarray)
            assert x.shape == (8, 500)
            if gfp is not None:
                np.testing.assert_allclose(np.asarray(gfp), gfp)
            return gfp_peaks

        # Patch both common import styles:
        # - `import neurokit2 as nk`
        # - indirect access via a module-level `nk` namespace
        monkeypatch.setattr(nk, "eeg_rereference", fake_eeg_rereference, raising=False)
        monkeypatch.setattr(nk, "eeg_gfp", fake_eeg_gfp, raising=False)
        monkeypatch.setattr(nk, "microstates_findnumber", fake_microstates_findnumber, raising=False)
        monkeypatch.setattr(nk, "microstates_segment", fake_microstates_segment, raising=False)
        monkeypatch.setattr(nk, "microstates_static", fake_microstates_static, raising=False)
        monkeypatch.setattr(nk, "transition_matrix", fake_transition_matrix, raising=False)
        monkeypatch.setattr(nk, "microstates_peaks", fake_microstates_peaks, raising=False)

        monkeypatch.setattr(module.nk, "eeg_rereference", fake_eeg_rereference, raising=False)
        monkeypatch.setattr(module.nk, "eeg_gfp", fake_eeg_gfp, raising=False)
        monkeypatch.setattr(module.nk, "microstates_findnumber", fake_microstates_findnumber, raising=False)
        monkeypatch.setattr(module.nk, "microstates_segment", fake_microstates_segment, raising=False)
        monkeypatch.setattr(module.nk, "microstates_static", fake_microstates_static, raising=False)
        monkeypatch.setattr(module.nk, "transition_matrix", fake_transition_matrix, raising=False)
        monkeypatch.setattr(module.nk, "microstates_peaks", fake_microstates_peaks, raising=False)

        # Also patch direct imports like `from neurokit2 import microstates_segment` if present.
        for name, fn in [
            ("eeg_rereference", fake_eeg_rereference),
            ("eeg_gfp", fake_eeg_gfp),
            ("microstates_findnumber", fake_microstates_findnumber),
            ("microstates_segment", fake_microstates_segment),
            ("microstates_static", fake_microstates_static),
            ("transition_matrix", fake_transition_matrix),
            ("microstates_peaks", fake_microstates_peaks),
        ]:
            if hasattr(module, name):
                monkeypatch.setattr(module, name, fn, raising=False)

        result = fn(eeg, 250)

        assert isinstance(result, dict), (
            f"{fn_name} must return a dict, got {type(result).__name__}"
        )

        required_keys = {
            "microstate_labels",
            "optimal_n_clusters",
            "microstate_parameters",
            "transition_matrix",
            "gfp_peaks",
        }
        missing = required_keys - set(result.keys())
        assert not missing, f"Missing required output keys: {missing}"

        # optimal_n_clusters
        assert isinstance(result["optimal_n_clusters"], (int, np.integer)), (
            "optimal_n_clusters must be an integer"
        )
        assert int(result["optimal_n_clusters"]) == optimal_n, (
            "optimal_n_clusters should match result from microstates_findnumber"
        )

        # microstate_labels
        out_labels = np.asarray(result["microstate_labels"])
        assert out_labels.ndim == 1, "microstate_labels must be 1D"
        assert len(out_labels) == eeg.shape[1], (
            "microstate_labels length must match number of EEG samples"
        )
        unique_labels = np.unique(out_labels)
        assert unique_labels.min() >= 0, "microstate labels should be non-negative"
        assert unique_labels.max() < optimal_n, (
            "microstate labels should be in range [0, optimal_n_clusters - 1]"
        )

        # microstate_parameters
        params = result["microstate_parameters"]
        assert isinstance(params, dict), "microstate_parameters must be a dict"
        for key in ["duration", "occurrence", "coverage"]:
            assert key in params, f"microstate_parameters missing '{key}'"
            arr = np.asarray(params[key])
            assert arr.ndim >= 1, f"microstate_parameters['{key}'] must be array-like"
            assert len(arr) == optimal_n, (
                f"microstate_parameters['{key}'] length should match optimal_n_clusters"
            )

        # transition_matrix
        out_tm = np.asarray(result["transition_matrix"])
        assert out_tm.ndim == 2, "transition_matrix must be 2D"
        assert out_tm.shape == (optimal_n, optimal_n), (
            "transition_matrix shape must be (optimal_n_clusters, optimal_n_clusters)"
        )

        # gfp_peaks
        out_peaks = np.asarray(result["gfp_peaks"])
        assert out_peaks.ndim == 1, "gfp_peaks must be 1D array-like"
        assert np.issubdtype(out_peaks.dtype, np.integer), "gfp_peaks must be integer indices"
        assert np.all(out_peaks >= 0), "gfp_peaks indices must be non-negative"
        assert np.all(out_peaks < eeg.shape[1]), "gfp_peaks must index valid samples"

        # Validate critical pipeline calls happened
        call_names = [name for name, _ in calls]
        for expected in [
            "eeg_rereference",
            "eeg_gfp",
            "microstates_findnumber",
            "microstates_segment",
            "microstates_static",
            "transition_matrix",
        ]:
            assert expected in call_names, f"Expected pipeline call missing: {expected}"

        # Critical order: determine optimal clusters before segmentation
        assert call_names.index("microstates_findnumber") < call_names.index("microstates_segment"), (
            "microstates_findnumber must be called before microstates_segment"
        )

        # Reasonable order: preprocessing before later pipeline steps
        assert call_names.index("eeg_rereference") < call_names.index("microstates_findnumber"), (
            "eeg_rereference should occur before optimal cluster search"
        )
        assert call_names.index("eeg_rereference") < call_names.index("microstates_segment"), (
            "eeg_rereference should occur before segmentation"
        )

        # GFP should be computed before returning peaks, though exact peak extraction implementation may vary
        assert call_names.index("eeg_gfp") < call_names.index("microstates_segment"), (
            "eeg_gfp should be computed before segmentation in this pipeline"
        )

    def test_accepts_basic_realistic_input_shape(self, monkeypatch):
        """Lightweight smoke test on realistic dimensions using mocked NeuroKit2 calls."""
        module = load_module()
        ensure_module_has_nk_namespace(module)
        fn, _ = find_target_function(module)

        eeg = np.random.randn(16, 1000)
        labels = np.zeros(1000, dtype=int)
        tm = np.array([[1.0]])

        monkeypatch.setattr(module.nk, "eeg_rereference", lambda x, **k: x, raising=False)
        monkeypatch.setattr(module.nk, "eeg_gfp", lambda x, sampling_rate=None, **k: np.ones(x.shape[1]), raising=False)
        monkeypatch.setattr(module.nk, "microstates_findnumber", lambda x, **k: (1, {"best": 1}), raising=False)
        monkeypatch.setattr(
            module.nk,
            "microstates_segment",
            lambda x, n_microstates=None, **k: {"Sequence": labels},
            raising=False,
        )
        monkeypatch.setattr(
            module.nk,
            "microstates_static",
            lambda seq, sampling_rate=None, **k: {
                "duration": np.array([1.0]),
                "occurrence": np.array([1.0]),
                "coverage": np.array([1.0]),
            },
            raising=False,
        )
        monkeypatch.setattr(module.nk, "transition_matrix", lambda seq, **k: tm, raising=False)
        monkeypatch.setattr(module.nk, "microstates_peaks", lambda x, gfp=None, **k: np.array([0, 10, 20]), raising=False)

        result = fn(eeg, 500)
        assert isinstance(result, dict)
        assert np.asarray(result["microstate_labels"]).shape == (1000,)
        assert np.asarray(result["transition_matrix"]).shape == (1, 1)

    @pytest.mark.parametrize(
        "bad_eeg",
        [
            np.array([]),               # empty
            np.random.randn(500),       # 1D
            np.random.randn(2, 3, 4),   # 3D
        ],
    )
    def test_rejects_invalid_eeg_shape(self, bad_eeg):
        module = load_module()
        fn, _ = find_target_function(module)

        with pytest.raises((ValueError, TypeError, AssertionError)):
            fn(bad_eeg, 250)

    @pytest.mark.parametrize("bad_sr", [0, -1, -250, None])
    def test_rejects_invalid_sampling_rate(self, bad_sr):
        module = load_module()
        fn, _ = find_target_function(module)

        eeg = np.random.randn(8, 500)
        with pytest.raises((ValueError, TypeError, AssertionError)):
            fn(eeg, bad_sr)

    def test_handles_too_short_signal_reasonably(self, monkeypatch):
        """Very short EEG should not silently produce malformed output.

        Passing criteria:
        - either raises a clear error
        - or returns a valid dict that still satisfies the output contract
        """
        module = load_module()
        ensure_module_has_nk_namespace(module)
        fn, _ = find_target_function(module)

        short_eeg = np.random.randn(8, 5)

        def fake_reref(x, **kwargs):
            return x

        def fake_gfp(x, sampling_rate=None, **kwargs):
            return np.ones(x.shape[1])

        def fake_findnumber(x, **kwargs):
            # Simulate failure due to signal too short
            raise ValueError("EEG signal too short for reliable cluster number optimization")

        monkeypatch.setattr(module.nk, "eeg_rereference", fake_reref, raising=False)
        monkeypatch.setattr(module.nk, "eeg_gfp", fake_gfp, raising=False)
        monkeypatch.setattr(module.nk, "microstates_findnumber", fake_findnumber, raising=False)

        try:
            result = fn(short_eeg, 250)
        except (ValueError, TypeError, AssertionError):
            return

        assert isinstance(result, dict), (
            "For short signals, implementation should either raise a clear exception "
            "or return a dict with valid output structure"
        )
        for key in [
            "microstate_labels",
            "optimal_n_clusters",
            "microstate_parameters",
            "transition_matrix",
            "gfp_peaks",
        ]:
            assert key in result, f"Returned dict missing key '{key}' for short signal case"

    def test_not_pure_keyword_spoof(self):
        """Basic anti-spoof check: file should contain actual function definition."""
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            code = f.read()

        assert "def " in code, "agent_output.py should define at least one function"
        # Loose sanity check against comment-only spoofing
        non_comment_lines = []
        for line in code.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#"):
                continue
            non_comment_lines.append(stripped)

        joined = "\n".join(non_comment_lines)
        assert "def " in joined, "Implementation appears to contain no executable function definition"
