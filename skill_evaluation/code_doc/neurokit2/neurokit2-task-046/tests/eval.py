import os
import sys
import importlib
import inspect
import numpy as np
import pytest

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")
sys.path.insert(0, ROOT_DIR)


def load_agent_module():
    if not os.path.exists(OUTPUT_FILE):
        pytest.fail(f"agent_output.py not found at {OUTPUT_FILE}")

    try:
        if "agent_output" in sys.modules:
            return importlib.reload(sys.modules["agent_output"])
        return importlib.import_module("agent_output")
    except Exception as e:
        pytest.fail(f"Failed to import agent_output.py: {e}")


def get_func():
    mod = load_agent_module()
    if not hasattr(mod, "merge_signals_with_quality_weighting"):
        pytest.fail("merge_signals_with_quality_weighting not found in agent_output.py")
    fn = mod.merge_signals_with_quality_weighting
    if not callable(fn):
        pytest.fail("merge_signals_with_quality_weighting is not callable")
    return mod, fn


def make_base_signal(length=400, cycles=6):
    t = np.linspace(0, cycles * 2 * np.pi, length)
    return np.sin(t) + 0.15 * np.sin(3 * t)


def add_noise(x, scale, seed=123):
    rng = np.random.default_rng(seed)
    return x + rng.normal(0, scale, len(x))


def add_jump_artifacts(x, jump_positions=(120, 260), magnitude=3.0):
    y = x.copy()
    for p in jump_positions:
        if 0 <= p < len(y):
            y[p:] += magnitude if p % 2 == 0 else -magnitude
    return y


def add_spike_outliers(x, positions=(80, 200, 320), magnitude=8.0):
    y = x.copy()
    for i, p in enumerate(positions):
        if 0 <= p < len(y):
            y[p] += magnitude if i % 2 == 0 else -magnitude
    return y


def add_flat_segment(x, start=150, end=190):
    y = x.copy()
    y[start:end] = y[start]
    return y


def make_nonstationary(x):
    y = x.copy()
    half = len(y) // 2
    y[half:] = 2.0 * y[half:] + 1.2
    return y


def artifact_region_mask(length, regions):
    mask = np.zeros(length, dtype=bool)
    for start, end in regions:
        start = max(0, start)
        end = min(length, end)
        if start < end:
            mask[start:end] = True
    return mask


def _moving_average(x, window=11):
    x = np.asarray(x, dtype=float)
    if int(window) <= 1:
        return x
    kernel = np.ones(int(window), dtype=float) / float(window)
    return np.convolve(x, kernel, mode="same")


def _zscore(x):
    x = np.asarray(x, dtype=float)
    mu = float(np.mean(x))
    sd = float(np.std(x))
    if sd == 0.0 or not np.isfinite(sd):
        return np.zeros_like(x, dtype=float)
    return (x - mu) / sd


def _artifact_mask_from_definition(x):
    x = np.asarray(x, dtype=float)
    z = _zscore(x)
    dz = np.diff(x)
    abs_dz = np.abs(dz)
    med = float(np.median(abs_dz)) if abs_dz.size else 0.0
    thresh = 6.0 * med

    mask = np.zeros_like(x, dtype=bool)
    mask |= np.abs(z) > 4.0
    if abs_dz.size:
        mask[1:] |= abs_dz > thresh
    return mask


def _metrics_from_definition(x):
    x = np.asarray(x, dtype=float)
    xs = _moving_average(x, window=11)
    resid = x - xs

    snr = float(np.var(xs) / (float(np.var(resid)) + 1e-12))

    half = len(x) // 2
    m1 = float(np.mean(x[:half])) if half > 0 else float(np.mean(x))
    m2 = float(np.mean(x[half:])) if half > 0 else float(np.mean(x))
    stationarity = float(1.0 / (1.0 + abs(m1 - m2)))

    dx = np.diff(x)
    max_abs_dx = float(np.max(np.abs(dx))) if dx.size else 0.0
    continuity = float(1.0 / (1.0 + max_abs_dx))

    z = _zscore(x)
    outlier_frac = float(np.mean(np.abs(z) > 4.0)) if len(x) else 0.0
    outlier_score = float(1.0 / (1.0 + outlier_frac))

    overall = float(snr * stationarity * continuity * outlier_score)
    return {
        "snr_score": snr,
        "stationarity_score": stationarity,
        "continuity_score": continuity,
        "outlier_score": outlier_score,
        "overall_quality": overall,
    }


class TestSignalMergeQualityWeighted:
    def test_file_exists_and_not_empty(self):
        assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            code = f.read().strip()
        assert len(code) > 50, "agent_output.py is empty or too short"

    def test_import_and_signature(self):
        _, fn = get_func()
        sig = inspect.signature(fn)
        assert list(sig.parameters.keys()) == ["signals", "sampling_rate"], \
            "Function signature must be merge_signals_with_quality_weighting(signals, sampling_rate)"

    def test_basic_output_contract(self):
        _, fn = get_func()
        base = make_base_signal(300)
        signals = [base, base + 0.05, base - 0.05]

        result = fn(signals, sampling_rate=100)

        assert isinstance(result, dict), "Output must be a dict"
        required_keys = {
            "merged_signal",
            "quality_weights",
            "artifact_masks",
            "merge_quality",
            "weighting_metadata",
        }
        assert required_keys.issubset(result.keys()), f"Missing keys: {required_keys - set(result.keys())}"

        assert isinstance(result["merged_signal"], np.ndarray), "merged_signal must be a numpy array"
        assert isinstance(result["artifact_masks"], list), "artifact_masks must be a list"
        assert isinstance(result["merge_quality"], dict), "merge_quality must be a dict"
        assert isinstance(result["weighting_metadata"], dict), "weighting_metadata must be a dict"

        q = result["quality_weights"]
        assert isinstance(q, (list, np.ndarray)), "quality_weights must be a list or numpy array"
        q = np.asarray(q, dtype=float)
        assert q.shape == (len(signals),), "quality_weights must contain one global weight per signal"
        assert np.all(np.isfinite(q)), "quality_weights must be finite"
        assert np.all(q >= 0), "quality_weights must be non-negative"

    def test_artifact_masks_shape_and_dtype(self):
        _, fn = get_func()
        base = make_base_signal(300)
        corrupted = add_spike_outliers(add_flat_segment(base), positions=(40, 90, 200), magnitude=10.0)
        result = fn([corrupted, base], sampling_rate=100)

        masks = result["artifact_masks"]
        assert len(masks) == 2, "Need one artifact mask per signal"

        for i, m in enumerate(masks):
            assert isinstance(m, np.ndarray), f"artifact_masks[{i}] must be ndarray"
            assert m.dtype == np.bool_ or np.issubdtype(m.dtype, np.bool_), f"artifact_masks[{i}] must be boolean"
            assert m.shape == (300,), f"artifact_masks[{i}] must match input signal length"

        assert masks[0].sum() > 0, "Corrupted signal should have detected artifacts"

    def test_merge_output_is_finite_and_reasonable(self):
        _, fn = get_func()
        base = make_base_signal(400)
        signals = [
            add_noise(base, 0.1, seed=1),
            add_noise(base, 0.2, seed=2),
            add_noise(base, 0.05, seed=3),
        ]
        result = fn(signals, sampling_rate=200)
        merged = result["merged_signal"]

        assert np.all(np.isfinite(merged)), "merged_signal must not contain NaN/Inf"
        assert merged.ndim == 1, "merged_signal must be 1D"
        assert len(merged) > 0, "merged_signal must not be empty"

        # Loose range sanity check
        stacked = np.concatenate(signals)
        lo = np.nanmin(stacked) - 2.0
        hi = np.nanmax(stacked) + 2.0
        assert np.min(merged) >= lo and np.max(merged) <= hi, \
            "merged_signal is far outside the input value range"

    def test_quality_ranking_clean_vs_degraded(self):
        _, fn = get_func()
        base = make_base_signal(400)

        clean = base.copy()
        noisy = add_noise(base, 0.35, seed=10)
        discontinuous = add_jump_artifacts(base, jump_positions=(120, 240), magnitude=2.5)
        nonstationary = make_nonstationary(base)

        result = fn([clean, noisy, discontinuous, nonstationary], sampling_rate=100)
        q = np.asarray(result["quality_weights"], dtype=float)

        assert q[0] == np.max(q), f"Clean signal should receive highest global quality weight, got {q}"
        assert q[1] < q[0], f"Noisy signal should score lower than clean, got {q}"
        assert q[2] < q[0] * 0.90, f"Discontinuous signal should be clearly penalized, got {q}"
        assert q[3] < q[0] * 0.90, f"Nonstationary signal should be clearly penalized, got {q}"

    def test_local_artifact_suppression_effect(self):
        """
        Core semantic test:
        In a localized artifact region on one signal, the merged output should stay
        much closer to the clean peer than a naive mean would.
        """
        _, fn = get_func()
        base = make_base_signal(500)

        clean = base.copy()
        bad = base.copy()
        bad[220:260] += 6.0   # strong local artifact block
        bad[350:360] = bad[350]  # flat segment

        result = fn([clean, bad], sampling_rate=100)
        merged = result["merged_signal"]

        # Align comparison length conservatively
        L = min(len(merged), len(base))
        merged = merged[:L]
        clean = clean[:L]
        bad = bad[:L]
        naive = (clean + bad) / 2.0

        region = artifact_region_mask(L, [(220, 260), (350, 360)])
        non_region = ~region

        merged_region_err = np.mean(np.abs(merged[region] - clean[region]))
        naive_region_err = np.mean(np.abs(naive[region] - clean[region]))

        assert merged_region_err < naive_region_err * 0.90, \
            f"Merged signal should suppress artifact regions better than naive mean; merged err={merged_region_err}, naive err={naive_region_err}"

        # Outside artifact region, it should remain reasonably consistent
        merged_non_region_err = np.mean(np.abs(merged[non_region] - clean[non_region]))
        assert merged_non_region_err < 0.5, \
            f"Merged signal deviates too much from clean signal outside artifacts: {merged_non_region_err}"

    def test_merge_improves_over_noisy_inputs_globally(self):
        _, fn = get_func()
        base = make_base_signal(450)

        s1 = add_noise(base, 0.30, seed=1)
        s2 = add_noise(base, 0.20, seed=2)
        s3 = add_noise(base, 0.10, seed=3)
        s2 = add_spike_outliers(s2, positions=(100, 260, 390), magnitude=6.0)
        s1 = add_flat_segment(s1, start=200, end=220)

        result = fn([s1, s2, s3], sampling_rate=100)
        merged = result["merged_signal"][:len(base)]

        # Baselines
        naive = np.mean(np.vstack([s1, s2, s3]), axis=0)
        best_input_mae = min(
            np.mean(np.abs(s1 - base)),
            np.mean(np.abs(s2 - base)),
            np.mean(np.abs(s3 - base)),
        )
        merged_mae = np.mean(np.abs(merged - base))
        naive_mae = np.mean(np.abs(naive - base))

        assert merged_mae <= naive_mae, \
            f"Merged signal should not be worse than naive mean: merged={merged_mae}, naive={naive_mae}"

        # Don't require it to beat the best single channel, but it should be close.
        assert merged_mae <= best_input_mae * 1.15, \
            f"Merged signal is unexpectedly poor vs best input: merged={merged_mae}, best_input={best_input_mae}"

    def test_weighting_metadata_contains_multi_metric_quality_info(self):
        _, fn = get_func()
        base = make_base_signal(300)
        signals = [
            base,
            add_noise(base, 0.25, seed=42),
            add_jump_artifacts(base, jump_positions=(100, 180), magnitude=2.5),
        ]
        result = fn(signals, sampling_rate=100)
        meta = result["weighting_metadata"]

        assert len(meta) > 0, "weighting_metadata must not be empty"
        assert "per_signal_metrics" in meta, \
            "weighting_metadata must contain per_signal_metrics for strong evalability"

        metrics = meta["per_signal_metrics"]
        assert isinstance(metrics, list), "per_signal_metrics must be a list"
        assert len(metrics) == len(signals), "per_signal_metrics must have one entry per signal"

        required = {"snr_score", "stationarity_score", "continuity_score", "outlier_score", "overall_quality"}

        for i, m in enumerate(metrics):
            assert isinstance(m, dict), f"per_signal_metrics[{i}] must be a dict"
            assert required.issubset(m.keys()), f"per_signal_metrics[{i}] missing keys: {sorted(required - set(m.keys()))}"

            exp = _metrics_from_definition(signals[i])
            for k in sorted(required):
                got = float(m[k])
                expected = float(exp[k])
                assert np.isfinite(got)
                assert np.isfinite(expected)
                assert np.isclose(got, expected, rtol=1e-5, atol=1e-5), (
                    f"per_signal_metrics[{i}].{k} must match the instruction definition. got={got}, expected={expected}"
                )

        assert "local_weight_maps" in meta, "weighting_metadata must contain local_weight_maps"
        local_maps = meta["local_weight_maps"]
        assert isinstance(local_maps, list), "local_weight_maps must be a list"
        assert len(local_maps) == len(signals), "Need one local weight map per signal"

    def test_local_weight_maps_reflect_artifacts(self):
        _, fn = get_func()
        base = make_base_signal(320)
        bad = add_spike_outliers(add_flat_segment(base, 120, 140), positions=(60, 200), magnitude=8.0)

        result = fn([bad, base], sampling_rate=100)
        meta = result["weighting_metadata"]
        local_maps = meta["local_weight_maps"]
        masks = result["artifact_masks"]

        bad_weights = np.asarray(local_maps[0], dtype=float)
        bad_mask = np.asarray(masks[0], dtype=bool)

        assert bad_weights.shape == bad_mask.shape, \
            "Local weight map and artifact mask must have the same shape for each signal"
        assert np.all(np.isfinite(bad_weights)), "Local weights must be finite"

        assert set(np.unique(bad_weights)).issubset({0.1, 1.0}), "local weights must be 0.1 or 1.0"
        assert np.all(bad_weights[bad_mask] == 0.1), "artifact samples must have local weight 0.1"
        assert np.all(bad_weights[~bad_mask] == 1.0), "clean samples must have local weight 1.0"

    def test_artifact_masks_match_definition(self):
        _, fn = get_func()
        base = make_base_signal(320)
        bad = add_spike_outliers(add_flat_segment(base, 120, 140), positions=(60, 200), magnitude=8.0)

        result = fn([bad, base], sampling_rate=100)
        masks = result["artifact_masks"]

        exp0 = _artifact_mask_from_definition(bad)
        exp1 = _artifact_mask_from_definition(base)
        assert np.array_equal(np.asarray(masks[0], dtype=bool), exp0)
        assert np.array_equal(np.asarray(masks[1], dtype=bool), exp1)

    def test_runtime_calls_neurokit2_signal_merge(self, monkeypatch):
        mod, fn = get_func()

        try:
            import neurokit2 as nk
        except Exception as e:
            pytest.fail(f"NeuroKit2 must be importable for this task: {e}")

        calls = {"n": 0}
        original = nk.signal_merge

        def spy(*args, **kwargs):
            calls["n"] += 1
            return original(*args, **kwargs)

        monkeypatch.setattr(nk, "signal_merge", spy)

        # If the implementation imported `signal_merge` directly, patch that too when possible.
        if hasattr(mod, "signal_merge"):
            monkeypatch.setattr(mod, "signal_merge", spy)

        base = make_base_signal(250)
        signals = [base, add_noise(base, 0.1, seed=1), add_noise(base, 0.2, seed=2)]
        _ = fn(signals, sampling_rate=100)

        assert calls["n"] >= 1, \
            "Implementation must call NeuroKit2's signal_merge() during execution"

    def test_single_signal_supported(self):
        _, fn = get_func()
        base = make_base_signal(200)
        result = fn([base], sampling_rate=100)

        q = np.asarray(result["quality_weights"], dtype=float)
        assert q.shape == (1,), "Single-signal case must still return one quality weight"
        assert len(result["artifact_masks"]) == 1, "Single-signal case must return one artifact mask"
        assert len(result["merged_signal"]) > 0, "Single-signal case must return a merged_signal"

    def test_unequal_lengths_supported(self):
        _, fn = get_func()
        s1 = make_base_signal(200)
        s2 = make_base_signal(260)
        s3 = make_base_signal(180)

        result = fn([s1, s2, s3], sampling_rate=100)
        merged = result["merged_signal"]

        assert isinstance(merged, np.ndarray), "merged_signal must be ndarray for unequal-length inputs"
        assert len(merged) >= max(len(s1), len(s2), len(s3)) - 5, \
            "Unequal-length handling appears to degrade to simple truncation"

    @pytest.mark.parametrize(
        "signals,sampling_rate",
        [
            ([], 100),
            ([np.zeros((10, 2))], 100),
            ([np.array([1.0, np.nan, 2.0])], 100),
            ([np.array([1.0, np.inf, 2.0])], 100),
            ([np.arange(10)], 0),
            ([np.arange(10)], -5),
        ],
    )
    def test_invalid_inputs_raise_value_error(self, signals, sampling_rate):
        _, fn = get_func()
        with pytest.raises(ValueError):
            fn(signals, sampling_rate=sampling_rate)
