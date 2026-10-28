# Profile reconstruction mode

Profile reconstruction is an explicit workflow for deriving `Cs` and `D` from source-reported chloride concentration profiles. It operates independently from `source_reported` extraction and does not use ground-truth values or ground-truth row counts.

## Required extraction-prompt directives

```text
EXTRACTION_MODE: profile_reconstruction
RECONSTRUCTION_METHOD: fick_1d_erfc; c0=0.0001; convection_zone_mm=8; weighting=uniform; min_points=4; min_r2=0.90
```

The Study 15 values above reproduce the source method: initial chloride concentration of `0.0001%`, exclusion of the outer `8 mm`, uniform residual weighting, and the one-dimensional error-function solution of Fick's second law.

## Output controls

Each source receives `<source>_profile_reconstruction.json`, containing digitized points, source locator, series identity, fitting configuration, fitted parameters, RMSE, R², standard errors, approximate 95% confidence intervals, and failure reasons. Derived values enter the locked worksheet only when the fit converges and satisfies the declared `min_r2` threshold.

`source_reported` remains the default mode. Reported target values are never overwritten. Figure-only reported values continue through the separate figure-recovery path.
