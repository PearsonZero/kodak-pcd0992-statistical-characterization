# Research corrections and clarification — December 9, 2026

This document corrects the classification tables, summary values and interpretive wording of the historical Statistical Characterization repository (Paper I). The following are unchanged: the manuscript (`baetzel_2026_kodak_pca_characterization.pdf`), the 24 profile PDFs, the 24 per-image JSONs, the suite master JSON and `paper1_pca_characterization.py`. The archived May 2026 version remains available in Git history (commit `683e26f`) and through its archival record (DOI 10.5281/zenodo.20148205). This correction does not change any computed eigenvalue, eigenvector, correlation, covariance or derived metric.

## 1. Canonical classification reference

The canonical reference for every classification in this series is the set of published per-image JSONs and profile sheets, read together with `docs/methodology.md` §7.4 (dimensionality tier), §7.5 (eigenvector pattern) and §10 (redundancy profile). Applying the §7.5 rules to the published PC1 loadings reproduces the published eigenvector pattern for all 24 images. The tier and blue-channel rules reproduce the published assignments for all 24 images in the same way. The README tables are drawn from these records.

## 2. Classification discrepancies

Two other sources in the repository classify eigenvector patterns differently. Both are retained unchanged as historical documents.

**Manuscript Table 4.** It differs from the published records on five images:

| Image | Manuscript Table 4 | Published record (canonical) |
|---|---|---|
| kodim03 | not listed | Green dominant |
| kodim04 | Blue dominant | Green-Blue coupled |
| kodim06 | Green dominant | Red dominant |
| kodim09 | not listed | Green dominant |
| kodim21 | Blue dominant | Green-Blue coupled |

The Table 4 column headings state thresholds (G, B > 0.59 and R < 0.52 for Green-Blue coupled, G > 0.60 for Green dominant, R > 0.62 for Red dominant, B > 0.61 and R < 0.52 for Blue dominant). These are not the §7.5 thresholds, and the image lists in Table 4 do not follow them consistently either (kodim01, kodim12 and kodim15 are listed as Green-Blue coupled with B < 0.59). The table lists 22 of the 24 images.

**Historical script classifier.** `paper1_pca_characterization.py` applies the manuscript's thresholds, with a balanced spread below 0.04 and a fallback label "Mixed". Applied to the published loadings, it differs from the published records on five images:

| Image | Historical script | Published record (canonical) |
|---|---|---|
| kodim01 | Green dominant | Green-Blue coupled |
| kodim12 | Green dominant | Green-Blue coupled |
| kodim15 | Green dominant | Green-Blue coupled |
| kodim22 | Mixed | Blue dominant |
| kodim23 | Mixed | Red dominant |

These discrepancies arise from differing classification rules and listings, and do not indicate an error in the eigendecomposition. The archived-record verification establishes the internal consistency of the published records; it does not independently establish numerical equivalence across the manuscript, the script and the published records. `scripts/verify_records.py` reads both tables in this section and checks them against the records.

## 3. Errata

Corrected values are taken from the published JSONs.

| # | Location | As published | Corrected |
|---|---|---|---|
| 1 | README, Suite Extremes, Avg \|r\| | Low kodim23 0.5595; high kodim20 0.9903 | Low **kodim03 0.5203**; high **kodim20 0.9768** |
| 2 | README, Suite Extremes, PC1 high | kodim20 98.42% | **kodim06 and kodim20, tied at 98.42%** (98.4224% and 98.4223% from the stored eigenvalues) |
| 3 | Manuscript Table 1, kodim24 PC1 dominant | Red (0.57) | **Green (0.59)**; PC1 loadings are R −0.5728, G −0.5911, B −0.5678 |
| 4 | Manuscript Table 2, kodim02 | Two-dimensional | **Three-dimensional**; PC1 is 73.37%, below the 75% threshold |
| 5 | Manuscript Table 2 and §4.2, condition-number ranges | See below | See below. The tiers **overlap** in condition number |
| 6 | Manuscript Table 3, kodim12 | 5–15% tier; tier range 4.2–13.0% | **Below 5%** (4.2%); the 5–15% tier range is **5.0–13.0%** |
| 7 | Manuscript Table 4 | See §2 | Published classification under §7.5 (§2) |
| 8 | `paper1_pca_characterization.py` classifier | See §2 | Documented as differing (§2); script unchanged |

Condition-number ranges by dimensionality tier (erratum 5):

| Tier | Images | Manuscript Table 2 | Published records |
|---|---|---|---|
| Three-Dimensional | kodim02, kodim03, kodim23 | 7.55–9.36 | **7.55–165.41** |
| Two-Dimensional | kodim14 | 29.44–165.41 | **29.44** |
| Weakly One-Dimensional | 8 images | 28.63–107.60 | **28.63–298.45** |
| Strongly One-Dimensional | 7 images | 92.70–824.20 | **95.39–824.20** |
| Near-Degenerate | 5 images | 160.51–1739.16 | 160.51–1739.16 |

The tiers are defined by PC1 variance explained, so they do not overlap in PC1. They do overlap in condition number: kodim02 (Three-Dimensional, 165.41) exceeds every Two-Dimensional and most Weakly One-Dimensional values, and kodim21 (Weakly One-Dimensional, 298.45) exceeds most Strongly One-Dimensional values. Section 4.2 of the manuscript states that each tier "occupies a distinct and non-overlapping region of the condition number space" and that tiers hold "between two and eight images each". Both statements are incorrect: the ranges overlap, and the Two-Dimensional tier holds one image.

## 4. Stored precision

Published values are rounded: correlations to six decimal places, eigenvalues and loadings to four, variance explained and condition numbers to two, and blue independence to one. `verify_records.py` treats each stored value as the interval its precision implies, propagates those intervals through each derived quantity, and accepts a value when the recomputed interval overlaps the published value's rounding interval. The tolerance for each check therefore follows from the stored precision and is not chosen separately.

- **kodim02 blue independence.** Recomputed from the stored loading, eigenvalue and variance, it is 27.46%, with an interval of 27.44–27.47%. That interval crosses the 27.45% rounding boundary, so the published 27.4% is consistent at stored precision. This is a stored-precision ambiguity, not a confirmed numerical error, and the published value is retained.
- **PC1 maximum.** kodim06 and kodim20 are tied at the published two-decimal precision (98.42%). The stored eigenvalues resolve them as 98.4224% and 98.4223%.

## 5. Decorrelation and independence

The Karhunen–Loève transform (PCA) produces mutually uncorrelated principal components. Zero correlation is not statistical independence, and the principal components of natural images generally remain dependent. The following phrases are corrected in the README and methodology:

- "each channel carries independent information" (condition number)
- "two independent dimensions" (Two-Dimensional tier)
- "maximal inter-channel independence" (manuscript §4.2)

Each now describes how variance is distributed across the principal axes. The condition number (λ1/λ3) is described as the disparity between the largest and smallest principal variances; a high value does not by itself show that most variance lies along PC1. The tier names are retained; the tiers classify PC1 variance concentration, and PC1 alone does not establish how the remaining variance divides between PC2 and PC3. "Blue channel independence" is kept as the metric's historical name and is defined in §6.

## 6. Blue channel independence

The metric is the percentage of blue-channel variance that lies off the PC1 axis:

  Blue independence = (1 − b₁² λ₁ / Var(B)) × 100

where b₁ is blue's loading on PC1 and λ₁ is the PC1 eigenvalue. The remaining blue variance lies along PC2 and PC3. Those axes are also combinations of R and G, so the remainder can still be partly predictable from the other two channels. The metric measures departure from the dominant axis. It does not measure information unique to blue. The manuscript's statement (§4.3) that high-independence blue channels carry variance that "cannot be reconstructed from the other channels" is therefore not established by this metric.

## 7. Numerical conventions

- **Eigenvector signs.** `numpy.linalg.eigh` returns each eigenvector with an arbitrary sign. All published PC1 loadings are negative. The pattern rules, dominant channel and blue independence all use absolute or squared values, so the sign does not affect any classification.
- **Variance and covariance.** Per-channel variance and standard deviation use the population form (divisor N). The covariance matrix uses the sample form (divisor N − 1). The two differ slightly; for kodim03 red they are 1938.8418 and 1938.8467.
- **Residual correlations.** Correlations between projected components are zero up to floating-point rounding and are reported as 0.000000. "Exactly zero" means zero at the reported precision.

## 8. Reproduction and verification

The published JSONs and profile PDFs were generated by the "Kodak PCA Master Script" named in the master JSON metadata. That script is not in this repository. `paper1_pca_characterization.py` is a separate script. It reproduces the core PCA quantities: per-channel means and standard deviations, pairwise correlations, the covariance matrix, the eigendecomposition, variance explained, condition number, eigenvalue ratios, blue independence and residual correlations. It writes them in a different JSON schema and applies the classifier described in §2. It does not produce kurtosis, skewness, minimum and maximum values, spatial autocorrelation, local variance, redundancy-profile text or PDFs. Its results are deterministic up to floating-point precision for a given NumPy build. It requires NumPy and Pillow; SciPy, listed in the methodology, applies only to the published generator.

Two kinds of check are now distinct:

- **Verification of archived records** (`scripts/verify_records.py`). Read-only. It requires the complete population and a manifest of exactly the 51 historical files, and checks file integrity, internal consistency, classifications, and the README and CORRECTIONS.md tables against the records, as described in the README. It does not read the Kodak images.
- **Independent pixel-level reproduction** (`paper1_pca_characterization.py` run on the Kodak PNGs). This recomputes the core quantities from pixels. It is not part of the December 2026 verification.

On December 9, 2026, `verify_records.py` passed on the canonical files: the manifest listed exactly the 51 historical files, all 51 matched their recorded SHA-256, all checks passed for 24 of 24 records, and the documentation tables matched the records. It failed as intended on temporary copies for each of these cases:

- a missing JSON or PDF, or an unexpected file
- a modified profile PDF, manuscript or historical script
- malformed JSON, a missing field or a non-numeric value
- a missing or altered master entry, or an `image_id` mismatch
- altered Avg |r|, variance explained, condition number, eigenvalue ratio or eigenvalue
- a non-unit eigenvector or a nonzero residual correlation
- kodim02 blue independence set to 27.3%
- an altered tier, pattern, dominant channel or profile text
- a missing, duplicate, unexpected or malformed manifest entry
- a changed README tier, condition range, pattern, extreme or PC1 tie, or a missing README table
- a changed CORRECTIONS.md discrepancy entry or condition range, or a missing CORRECTIONS.md
- a record change that contradicts a README extreme
- a reused output folder, or an output folder inside `baseline/`

The canonical files were not modified.

## 9. Priority and curation

The README no longer describes this work as the "first published" per-image characterization. The manuscript's conclusion that the suite reflects deliberate curation is the paper's historical interpretation. It is retained in the manuscript and is not established by these measurements: the records show a wide spread of redundancy structure across 24 images, but no sampling model or comparison set was tested, and the dimensionality tiers overlap in condition number (§3). No documentary record of Kodak's selection criteria is cited.

## 10. Not changed and deferred

- **Historical materials.** The manuscript, profile PDFs, JSONs and original script are unchanged. Their SHA-256 values are recorded in `scripts/historical_manifest.sha256`.
- **Downstream use.** The numerical baselines are unchanged. Inherited classification and interpretation discrepancies in the downstream repositories will be checked during their scheduled corrections.
- **Deferred.** The repository About text, Zenodo versions, citation title and series navigation are deferred to a consolidated final review.
