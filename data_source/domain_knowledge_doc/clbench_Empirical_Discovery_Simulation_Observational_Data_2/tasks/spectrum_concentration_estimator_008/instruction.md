# spectrum_concentration_estimator_008

## Task Type

function

## Task

Implement `solve(input_data)` that estimates an unknown sample concentration by fitting its measured spectrum as a scaled version of a calibration spectral shape derived from provided calibration spectra.

INPUT (dict):
- 'wavelength_nm': list[float] — wavelength grid (nm), same length for all spectra.
- 'calibration': list[dict] — each dict has:
  - 'concentration_uM': float
  - 'signal': list[float] — spectrum on the same wavelength grid
- 'unknown_signal': list[float] — unknown spectrum on the same wavelength grid

OUTPUT (dict):
- 'concentration_uM': float — estimated concentration
- 'concentration_uncertainty_uM': float — 1-sigma uncertainty from the fit residuals
- 'fit': dict with:
  - 'scale': float — fitted scale factor relative to the derived unit-concentration shape
  - 'baseline': float — fitted constant baseline offset
  - 'rmse': float — root-mean-square error of the spectral fit
  - 'r2': float — coefficient of determination for the fit
- 'shape_ok': bool — whether the unknown spectrum shape is consistent with the calibration shape according to the procedure
- 'flags': list[str] — any triggered conditions (e.g., out-of-range, poor-shape, ill-conditioned)

RULES (from the document):
- Treat the calibration set as obeying a linear scaling relationship between spectrum and concentration; derive a single reference shape from all calibrations and then fit the unknown as (scale * shape + baseline).
- Use least-squares fitting across all wavelengths (multi-wavelength fit), not single-wavelength.
- Estimate uncertainty from residual variance and the parameter covariance of the linear least-squares model.
- Detect and flag shape deviation when the normalized residual is above the document tolerance; also flag if the estimated concentration is outside the calibration concentration range.
- Use dataset-related analysis only; do not invent missing units.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "concentration_uM": "float",
    "concentration_uncertainty_uM": "float",
    "shape_ok": "bool",
    "flags": "list[str]"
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
