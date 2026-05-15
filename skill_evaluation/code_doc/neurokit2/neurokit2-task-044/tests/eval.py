"""
Test cases for neurokit2_task_044: ECG segment detection with feature extraction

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
import importlib.util
from typing import Callable, Any

import numpy as np
import pytest

nk = pytest.importorskip("neurokit2")

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")


REQUIRED_KEYS = {
    "beat_segmentations",
    "p_wave_features",
    "qrs_features",
    "t_wave_features",
    "beat_classifications",
    "abnormal_beat_indices",
}


def _load_module():
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    assert spec is not None and spec.loader is not None, "Failed to create import spec for agent_output.py"
    module = importlib.util.module_from_spec(spec)
    sys.modules["agent_output"] = module
    spec.loader.exec_module(module)
    return module


def _get_source_code() -> str:
    with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
        return f.read()


def _find_candidate_function(module) -> Callable[..., Any]:
    """
    Find the most likely user-implemented function.
    Prefer names related to ECG/segment/classify. Fallback to any
    module-defined callable with at least 2 parameters.
    """
    preferred_name_keywords = [
        "ecg", "segment", "segmentation", "classif", "beat", "morpholog", "detect"
    ]

    candidates = []
    for name, obj in inspect.getmembers(module, inspect.isfunction):
        if obj.__module__ != module.__name__:
            continue
        try:
            sig = inspect.signature(obj)
        except (TypeError, ValueError):
            continue
        params = list(sig.parameters.values())
        if len(params) < 2:
            continue

        score = sum(kw in name.lower() for kw in preferred_name_keywords)
        candidates.append((score, name, obj))

    assert candidates, (
        "No suitable function found in agent_output.py. "
        "Expected a module-defined callable that accepts at least "
        "(ecg_signal, sampling_rate)."
    )

    candidates.sort(key=lambda x: (-x[0], x[1]))
    return candidates[0][2]


def _call_solution(func: Callable, signal: np.ndarray, sampling_rate: int):
    """
    Call the solution with common-compatible signatures.
    """
    tried = []

    # Try positional first
    try:
        return func(signal, sampling_rate)
    except TypeError as e:
        tried.append(f"positional: {e}")

    # Try common keyword variants
    kw_variants = [
        {"ecg_signal": signal, "sampling_rate": sampling_rate},
        {"signal": signal, "sampling_rate": sampling_rate},
        {"ecg": signal, "sampling_rate": sampling_rate},
        {"ecg_signal": signal, "fs": sampling_rate},
        {"signal": signal, "fs": sampling_rate},
    ]
    for kwargs in kw_variants:
        try:
            return func(**kwargs)
        except TypeError as e:
            tried.append(f"{kwargs.keys()}: {e}")

    raise AssertionError(
        "Could not call the solution function with common ECG signatures. "
        f"Tried variants: {tried}"
    )


def _simulate_ecg(duration=10, sampling_rate=250, heart_rate=70, noise=0.01, random_state=42):
    # neurokit2 uses global randomness in some places; seed numpy for stability
    np.random.seed(random_state)
    signal = nk.ecg_simulate(
        duration=duration,
        sampling_rate=sampling_rate,
        heart_rate=heart_rate,
        noise=noise,
    )
    return np.asarray(signal, dtype=float)


def _expected_rpeak_count(ecg_signal: np.ndarray, sampling_rate: int) -> int:
    cleaned = nk.ecg_clean(ecg_signal, sampling_rate=sampling_rate)
    _, info = nk.ecg_peaks(cleaned, sampling_rate=sampling_rate)
    rpeaks = info.get("ECG_R_Peaks", [])
    return len(rpeaks)


def _is_non_string_sequence(x):
    return isinstance(x, (list, tuple, np.ndarray))


def _normalize_len(x):
    if isinstance(x, dict):
        return len(x)
    if _is_non_string_sequence(x):
        return len(x)
    return None


def _as_sequence(x):
    if isinstance(x, dict):
        return list(x.values())
    return list(x)


def _as_float_or_none(v):
    try:
        f = float(v)
    except Exception:
        return None
    if not np.isfinite(f):
        return None
    return f


class TestImplementation:
    def test_file_exists(self):
        assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"

    def test_file_not_empty_and_uses_neurokit2(self):
        code = _get_source_code()
        assert len(code.strip()) > 50, "agent_output.py is empty or too short"

        lowered = code.lower()
        assert "neurokit2" in lowered or "import nk" in lowered or "as nk" in lowered, (
            "Missing NeuroKit2 import/use. The task should use NeuroKit2."
        )
        assert "ecg_delineate" in code, "Missing NeuroKit2 ecg_delineate() usage."
        assert "ecg_peaks" in code, "Missing NeuroKit2 ecg_peaks() usage."

    def test_module_imports(self):
        _load_module()

    def test_has_callable_solution_function(self):
        module = _load_module()
        func = _find_candidate_function(module)
        assert callable(func), "No callable solution function found."

    def test_returns_required_top_level_structure(self):
        module = _load_module()
        func = _find_candidate_function(module)

        signal = _simulate_ecg(duration=10, sampling_rate=250, heart_rate=72, noise=0.01)
        result = _call_solution(func, signal, 250)

        assert isinstance(result, dict), "Function must return a dictionary."
        missing = REQUIRED_KEYS - set(result.keys())
        assert not missing, f"Missing required output keys: {sorted(missing)}"

    def test_output_lengths_are_consistent_with_beats(self):
        module = _load_module()
        func = _find_candidate_function(module)

        sampling_rate = 250
        signal = _simulate_ecg(duration=12, sampling_rate=sampling_rate, heart_rate=75, noise=0.01)
        result = _call_solution(func, signal, sampling_rate)

        beat_segmentations = result["beat_segmentations"]
        p_features = result["p_wave_features"]
        qrs_features = result["qrs_features"]
        t_features = result["t_wave_features"]
        beat_classifications = result["beat_classifications"]

        n_seg = _normalize_len(beat_segmentations)
        n_p = _normalize_len(p_features)
        n_qrs = _normalize_len(qrs_features)
        n_t = _normalize_len(t_features)
        n_cls = _normalize_len(beat_classifications)

        assert n_seg is not None and n_seg > 0, "beat_segmentations must be a non-empty sequence/dict-like object."
        assert n_p is not None and n_p == n_seg, "p_wave_features must align one-to-one with beats."
        assert n_qrs is not None and n_qrs == n_seg, "qrs_features must align one-to-one with beats."
        assert n_t is not None and n_t == n_seg, "t_wave_features must align one-to-one with beats."
        assert n_cls is not None and n_cls == n_seg, "beat_classifications must align one-to-one with beats."

        expected_beats = _expected_rpeak_count(signal, sampling_rate)
        # Delineation or boundary handling may drop a beat or two near edges.
        assert abs(n_seg - expected_beats) <= 2, (
            f"Detected/segmented beats look inconsistent with ECG content: "
            f"got {n_seg}, expected about {expected_beats}"
        )

    def test_segmentation_contains_p_qrs_t_information(self):
        module = _load_module()
        func = _find_candidate_function(module)

        signal = _simulate_ecg(duration=10, sampling_rate=250, heart_rate=70, noise=0.01)
        result = _call_solution(func, signal, 250)
        beat_segmentations = result["beat_segmentations"]

        if isinstance(beat_segmentations, dict):
            items = list(beat_segmentations.values())
        else:
            items = list(beat_segmentations)

        assert items, "beat_segmentations is empty."

        checked = 0
        for beat in items[: min(5, len(items))]:
            assert isinstance(beat, dict), "Each beat segmentation should be a dict-like structure."

            keys_lower = {str(k).strip().lower() for k in beat.keys()}

            def _has_any_wave(prefixes: tuple[str, ...]) -> bool:
                for k in keys_lower:
                    if any(k.startswith(p) for p in prefixes):
                        return True
                return False

            has_p = _has_any_wave(("p_", "pwave", "p-wave", "pwave_", "p_wave"))
            has_qrs = _has_any_wave(("qrs", "qrs_", "qrs-", "qrswave", "qrs_wave"))
            has_t = _has_any_wave(("t_", "twave", "t-wave", "twave_", "t_wave"))

            assert has_p, "Each beat segmentation should contain P-wave information."
            assert has_qrs, "Each beat segmentation should contain QRS information."
            assert has_t, "Each beat segmentation should contain T-wave information."
            checked += 1

        assert checked >= 1, "No beat segmentations were checked."

    def test_feature_entries_are_structured(self):
        module = _load_module()
        func = _find_candidate_function(module)

        signal = _simulate_ecg(duration=9, sampling_rate=250, heart_rate=68, noise=0.02)
        result = _call_solution(func, signal, 250)

        p_feats = _as_sequence(result["p_wave_features"])
        q_feats = _as_sequence(result["qrs_features"])
        t_feats = _as_sequence(result["t_wave_features"])

        assert p_feats and q_feats and t_feats

        for i, d in enumerate(p_feats):
            assert isinstance(d, dict), "p_wave_features entries must be dicts"
            assert "p_duration_s" in d, "p_wave_features entries must include p_duration_s"
            # duration may be None/NaN for some beats; classification rubric handles this downstream

        for i, d in enumerate(q_feats):
            assert isinstance(d, dict), "qrs_features entries must be dicts"
            assert "qrs_duration_s" in d, "qrs_features entries must include qrs_duration_s"
            assert "r_peak_amplitude" in d, "qrs_features entries must include r_peak_amplitude"

        for i, d in enumerate(t_feats):
            assert isinstance(d, dict), "t_wave_features entries must be dicts"
            assert "t_duration_s" in d, "t_wave_features entries must include t_duration_s"

    def test_classifications_are_beat_level_and_string_like(self):
        module = _load_module()
        func = _find_candidate_function(module)

        signal = _simulate_ecg(duration=10, sampling_rate=250, heart_rate=72, noise=0.015)
        result = _call_solution(func, signal, 250)
        classifications = result["beat_classifications"]

        if isinstance(classifications, dict):
            values = list(classifications.values())
        else:
            values = list(classifications)

        assert values, "beat_classifications must not be empty."
        values = [str(v).strip().lower() for v in values]
        assert all(v in {"normal", "abnormal", "unknown"} for v in values), (
            "beat_classifications must be one of: normal, abnormal, unknown"
        )

    def test_abnormal_indices_are_valid(self):
        module = _load_module()
        func = _find_candidate_function(module)

        signal = _simulate_ecg(duration=12, sampling_rate=250, heart_rate=80, noise=0.02)
        result = _call_solution(func, signal, 250)

        beat_segmentations = result["beat_segmentations"]
        abnormal = result["abnormal_beat_indices"]

        n_beats = _normalize_len(beat_segmentations)
        assert n_beats is not None
        assert isinstance(abnormal, (list, tuple, np.ndarray)), "abnormal_beat_indices must be a list-like object."

        for idx in abnormal:
            assert isinstance(idx, (int, np.integer)), "Each abnormal beat index must be an integer."
            assert 0 <= int(idx) < n_beats, f"Abnormal beat index {idx} out of valid range [0, {n_beats})."

    def test_abnormal_and_classification_match_qrs_duration_rubric(self):
        module = _load_module()
        func = _find_candidate_function(module)

        signal = _simulate_ecg(duration=12, sampling_rate=250, heart_rate=80, noise=0.02)
        result = _call_solution(func, signal, 250)

        beat_segmentations = result["beat_segmentations"]
        q_feats = _as_sequence(result["qrs_features"])

        classifications = result["beat_classifications"]
        cls_vals = [str(v).strip().lower() for v in _as_sequence(classifications)]

        n_beats = _normalize_len(beat_segmentations)
        assert n_beats is not None
        assert len(q_feats) == n_beats
        assert len(cls_vals) == n_beats

        expected_abnormal = []
        expected_cls = []
        for i, q in enumerate(q_feats):
            assert isinstance(q, dict)
            qrs = _as_float_or_none(q.get("qrs_duration_s"))
            if qrs is None:
                expected_cls.append("unknown")
                continue
            if qrs < 0.06 or qrs > 0.12:
                expected_cls.append("abnormal")
                expected_abnormal.append(i)
            else:
                expected_cls.append("normal")

        assert cls_vals == expected_cls, "beat_classifications must follow the qrs_duration_s rubric"

        abnormal = [int(x) for x in list(result["abnormal_beat_indices"])]
        assert sorted(abnormal) == expected_abnormal, "abnormal_beat_indices must match the qrs_duration_s rubric"

    def test_handles_short_signal_without_crashing(self):
        module = _load_module()
        func = _find_candidate_function(module)

        signal = _simulate_ecg(duration=3, sampling_rate=250, heart_rate=70, noise=0.01)
        result = _call_solution(func, signal, 250)

        assert isinstance(result, dict), "Function should still return a dict on shorter signals."
        missing = REQUIRED_KEYS - set(result.keys())
        assert not missing, f"Missing required keys on short signal: {sorted(missing)}"

    def test_handles_noisier_signal_without_crashing(self):
        module = _load_module()
        func = _find_candidate_function(module)

        signal = _simulate_ecg(duration=10, sampling_rate=250, heart_rate=78, noise=0.05)
        result = _call_solution(func, signal, 250)

        assert isinstance(result, dict), "Function should return a dict on noisy signals."
        missing = REQUIRED_KEYS - set(result.keys())
        assert not missing, f"Missing required keys on noisy signal: {sorted(missing)}"

        n_seg = _normalize_len(result["beat_segmentations"])
        assert n_seg is not None and n_seg > 0, "Noisy ECG should still produce at least some beat segmentations."

    def test_no_placeholder_only_solution(self):
        """
        Guard against trivial hardcoded placeholder returns.
        """
        module = _load_module()
        func = _find_candidate_function(module)

        sig1 = _simulate_ecg(duration=8, sampling_rate=250, heart_rate=60, noise=0.01, random_state=1)
        sig2 = _simulate_ecg(duration=8, sampling_rate=250, heart_rate=95, noise=0.03, random_state=2)

        res1 = _call_solution(func, sig1, 250)
        res2 = _call_solution(func, sig2, 250)

        n1 = _normalize_len(res1["beat_segmentations"])
        n2 = _normalize_len(res2["beat_segmentations"])

        assert n1 != n2 or res1["beat_classifications"] != res2["beat_classifications"], (
            "Outputs for clearly different ECG signals are suspiciously identical; "
            "this may indicate a placeholder implementation."
        )
