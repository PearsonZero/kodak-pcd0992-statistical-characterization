[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.20148205.svg)](https://doi.org/10.5281/zenodo.20148205)
# Kodak PCD0992 Statistical Profile Series

**Per-Image PCA and Inter-Channel Redundancy Analysis of the Kodak Lossless True Color Image Suite**

Baetzel, J. (2026)

-----

## Research status — December 2026

This repository preserves the historical May 2026 records. The manuscript, the 24 profile sheets, the 24 per-image JSONs, the suite master JSON and `paper1_pca_characterization.py` are unchanged. This README and `docs/methodology.md` have been corrected, and a read-only verification script has been added. See [CORRECTIONS.md](CORRECTIONS.md).

The published JSONs and profile sheets, classified under [methodology §7.5](docs/methodology.md#75-eigenvector-pattern-classification), are the canonical classification reference. The manuscript's Table 4 and the historical script's classifier each differ on five images. The manuscript's Tables 1–3 contain errata, and its condition-number ranges by tier overlap rather than separating. These are listed in [CORRECTIONS.md](CORRECTIONS.md). No eigenvalue, eigenvector, correlation or derived metric has changed.

-----

> **Follow-up (2026b):** For per-image measurement of how BT.601 performs against these KLT ceilings, see [BT.601 Decorrelation Gap Analysis](https://github.com/PearsonZero/kodak-pcd0992-bt601-decorrelation-gap).

-----

## Overview

This repository contains a per-image statistical characterization of all 24 images in the Kodak Lossless True Color Image Suite (PCD0992). Each image is documented as a two-page reference data sheet reporting its inter-channel redundancy structure: covariance matrix, eigendecomposition, Pearson correlations, spatial autocorrelation, and derived classification metrics.

All statistics were computed directly from the 8-bit RGB pixel arrays of the standard 768x512 base-resolution PNG distribution. No subjective descriptions appear in any profile. All redundancy classifications are generated programmatically from the computed metrics using fixed thresholds documented in the methodology (§7.4, §7.5 and §10).

-----

## Related Research

**Parent Paper:** Baetzel, J. (2026). *Statistical Characterization of Inter-Channel Redundancy Structure in the Kodak Lossless True Color Image Suite.* Per-Image Principal Component Decomposition of PCD0992.

- Focus: Per-image PCA decomposition of the Kodak suite. Documents the dimensionality spectrum, the blue channel independence range and eigenvector loading patterns, and interprets the suite's selection. The curation interpretation is historical and is not established by these measurements ([CORRECTIONS.md §9](CORRECTIONS.md#9-priority-and-curation)).
- Availability: Included in this repository (`baetzel_2026_kodak_pca_characterization.pdf`), with errata in [CORRECTIONS.md](CORRECTIONS.md).

**This Series:** Baetzel, J. (2026). *Kodak PCD0992 Statistical Profile Series.* Per-Image PCA and Inter-Channel Redundancy Analysis.

- Focus: Individual reference data sheets and machine-readable metric exports for each of the 24 images. Provides the per-image evidence underlying the suite-wide analysis in the parent paper — covariance matrices, eigendecompositions, correlation heatmaps, spatial autocorrelation, and logic-generated redundancy classifications.
- Availability: `/baseline/` directory (24 PDFs + 25 JSON files).

The parent paper describes how the Kodak suite spans a wide range of inter-channel redundancy. The profile series documents what each individual image contributes to that range.

-----

## Dataset Specifications

|Property   |Value                                                               |
|-----------|--------------------------------------------------------------------|
|Suite      |Kodak Lossless True Color Image Suite (PCD0992)                     |
|Image Count|24                                                                  |
|Resolution |768x512 or 512x768                                                  |
|Bit Depth  |24-bit (8 bits per channel)                                         |
|Color Space|sRGB                                                                |
|Color Mode |RGB                                                                 |
|Format     |PNG (lossless)                                                      |
|Provenance |Kodak PCD Film Scanner 2000, 35mm film, PhotoYCC decode to 8-bit RGB|

-----

## Computed Metrics Per Image

Each two-page profile reports the following:

**Page 1**

- RGB channel distribution (smoothed density curves from pixel data)
- Per-channel statistics: mean, standard deviation, variance, kurtosis, skewness, min, max
- Inter-channel correlation heatmap (3x3)
- Pairwise Pearson correlation coefficients (R-G, R-B, G-B) and suite average
- Full 3x3 covariance matrix

**Page 2**

- Eigendecomposition: eigenvalues, variance explained (%), eigenvector loadings
- Derived metrics: condition number, eigenvalue ratios, blue channel independence, PC1 dominant channel
- Dimensionality tier classification
- Spatial autocorrelation (lag-1, horizontal and vertical)
- Average local variance (3x3 neighborhood)
- Redundancy profile (logic-generated from computed metrics)

-----

## Suite Overview

The 24 images span a wide range of inter-channel redundancy. Condition numbers range from 7.55 to 1,739.16 — more than two orders of magnitude — covering color distributions from near-spherical to extremely elongated.

### Dimensionality Tiers

|Tier                                 |PC1 Range   |Condition Number Range|Count|Images                                                                |
|-------------------------------------|------------|----------------------|-----|----------------------------------------------------------------------|
|Three-Dimensional (PC1 < 75%)        |69.27-73.37%|7.55-165.41           |3    |kodim02, kodim03, kodim23                                             |
|Two-Dimensional (PC1 75-85%)         |81.60%      |29.44                 |1    |kodim14                                                               |
|Weakly One-Dimensional (PC1 85-93%)  |86.87-91.91%|28.63-298.45          |8    |kodim04, kodim05, kodim07, kodim09, kodim11, kodim18, kodim21, kodim22|
|Strongly One-Dimensional (PC1 93-97%)|93.36-96.96%|95.39-824.20          |7    |kodim01, kodim08, kodim10, kodim12, kodim15, kodim16, kodim19         |
|Near-Degenerate (PC1 > 97%)          |97.36-98.42%|160.51-1,739.16       |5    |kodim06, kodim13, kodim17, kodim20, kodim24                           |

Tiers classify PC1 variance concentration and do not overlap in PC1. Their condition-number ranges overlap: PC1 share and condition number (λ1/λ3) measure different aspects of the eigenvalue spectrum.

### Eigenvector Loading Patterns

Classified from the absolute PC1 loadings under methodology §7.5. Manuscript Table 4 and the historical script's classifier differ on five images each ([CORRECTIONS.md §2](CORRECTIONS.md#2-classification-discrepancies)).

|Pattern           |Count|Images                                                       |
|------------------|-----|-------------------------------------------------------------|
|Green dominant    |7    |kodim03, kodim05, kodim08, kodim09, kodim10, kodim16, kodim17|
|Green-Blue coupled|6    |kodim01, kodim04, kodim11, kodim12, kodim15, kodim21         |
|Red dominant      |6    |kodim02, kodim06, kodim14, kodim18, kodim19, kodim23         |
|Balanced          |4    |kodim07, kodim13, kodim20, kodim24                           |
|Blue dominant     |1    |kodim22                                                      |

### Suite Extremes

|Metric               |Low            |High               |
|---------------------|---------------|-------------------|
| Avg \|r\| | kodim03: 0.5203 | kodim20: 0.9768 |
|Condition Number     |kodim23: 7.55  |kodim20: 1,739.16  |
|PC1 Variance         |kodim03: 69.27%|kodim06, kodim20: 98.42% (tied)|
|Blue Independence    |kodim15: 2.3%  |kodim03: 52.0%     |
|Highest Single Pair r|               |kodim20 R-G: 0.9955|
|Lowest Single Pair r |               |kodim03 R-B: 0.2890|

At higher precision, the stored eigenvalues give PC1 shares of 98.4224% (kodim06) and 98.4223% (kodim20).

-----

## How to Read a Profile Sheet

**Condition Number** (lambda1/lambda3): Ratio of the largest to smallest eigenvalue. High values indicate a large disparity between the largest and smallest principal variances, an elongated distribution; they do not by themselves show that most variance lies along PC1. Low values indicate a more spherical distribution.

**Blue Channel Independence**: The percentage of blue channel variance that lies off the first principal axis, computed as (1 - (blue_loading_PC1^2 x lambda1 / Var(B))) x 100. Low values indicate blue variance lies almost entirely along the primary axis. High values indicate substantial blue variance along PC2 and PC3. Because those axes also involve R and G, the metric measures departure from the primary axis rather than information unique to blue.

**Dimensionality Tier**: Classification of PC1 variance concentration. Thresholds at 75%, 85%, 93%, and 97% produce five tiers from Three-Dimensional to Near-Degenerate. The tier names are historical; PC1 alone does not establish how the remaining variance divides between PC2 and PC3.

**Eigenvector Pattern**: The loading structure of the first principal component, classified from absolute loadings (eigenvector signs are arbitrary). Identifies which channel or channel pair drives the dominant variance axis: balanced (all channels near-equal), coupled (two channels co-load), or dominant (one channel leads).

**Spatial Autocorrelation** (lag-1): Pearson correlation between each pixel and its immediate neighbor, computed separately for horizontal and vertical directions. Values near 1.0 indicate smooth, spatially coherent image data.

PCA produces mutually uncorrelated principal components. Zero correlation is not statistical independence.

-----

## File Structure

```
/
    README.md
    CORRECTIONS.md
    baetzel_2026_kodak_pca_characterization.pdf
    paper1_pca_characterization.py
/baseline/
    KODIM01_STATISTICAL_PROFILE.pdf
    kodim01_stats.json
    KODIM02_STATISTICAL_PROFILE.pdf
    kodim02_stats.json
    ...
    KODIM24_STATISTICAL_PROFILE.pdf
    kodim24_stats.json
    kodak_suite_master_stats.json
/docs/
    methodology.md
/scripts/
    verify_records.py
    test_verify_records.py
    historical_manifest.sha256
```

**Root**: The parent PCA characterization paper, the historical core-PCA script, this README and the corrections record.
**`/baseline/`**: 24 two-page PDF reference data sheets and 25 JSON files (24 individual + 1 master). These are the canonical records.
**`/docs/`**: Computation pipeline documentation.
**`/scripts/`**: Read-only verification of the archived records, its failure-case tests, and SHA-256 values of the historical files.

-----

## Verifying the Archived Records

```
git clone https://github.com/PearsonZero/kodak-pcd0992-statistical-characterization
cd kodak-pcd0992-statistical-characterization
python3 scripts/verify_records.py
```

`verify_records.py` needs only the Python 3 standard library and is read-only. It requires the complete population (24 per-image JSONs, 24 profile PDFs and the master JSON, with nothing missing or unexpected) and checks:

- **Integrity.** SHA-256 of the manuscript, the historical script and every file in `baseline/`, against `scripts/historical_manifest.sha256`.
- **Master consistency.** Each master entry is identical to its per-image JSON.
- **Internal consistency.** Avg |r|, variance explained, condition number, eigenvalue ratios, covariance trace, eigenvector orthonormality, residual correlations and blue independence are recomputed from the stored values. Each stored value is treated as the interval its published precision implies, so tolerances follow from the rounding.
- **Classification.** Dimensionality tier, eigenvector pattern (§7.5), blue-independence tier, PC1 dominant channel and redundancy-profile text.
- **Documentation.** The tier, pattern and extremes tables in this README, and the discrepancy tables (§2) and condition-number ranges (§3) in CORRECTIONS.md, are read from the documents and compared with values derived from the records.

This verifies the archived records. It does not read the Kodak images and is not a pixel-level reproduction. Each run writes its report to a new folder under `verification_output/`, or to a new or empty folder given with `--output`. Any missing, unexpected, invalid or mismatched value fails the run with exit status 1. `python3 scripts/test_verify_records.py` runs the failure cases on temporary copies.

## Recomputing from the Images

`paper1_pca_characterization.py` is the historical core-PCA script and is kept unchanged. It recomputes per-channel means and standard deviations, pairwise correlations, the covariance matrix, eigendecomposition, variance explained, condition number, eigenvalue ratios, blue independence and residual correlations from the Kodak PNGs. It writes them in its own JSON schema, which differs from the published records, and it does not produce kurtosis, skewness, spatial autocorrelation, local variance, redundancy-profile text or the PDFs. Its eigenvector-pattern labels follow its own thresholds, which differ from §7.5 ([CORRECTIONS.md §2](CORRECTIONS.md#2-classification-discrepancies)). The published records were generated by a separate master script that is not included.

Requirements: Python 3.8+, NumPy, Pillow.

```
pip install numpy Pillow
python paper1_pca_characterization.py --input-dir ./kodak_images --output-dir ./results
```

Download the 24 Kodak PNGs from http://r0k.us/graphics/kodak/ first. Write results to a separate folder, not `baseline/`. Computations are deterministic up to floating-point precision.

-----

## References

[1] Eastman Kodak Company. Kodak Publication No. PCD-042, 1992.

[2] Baetzel, J. (2026). “Statistical Characterization of Inter-Channel Redundancy Structure in the Kodak Lossless True Color Image Suite.”

[3] Watanabe, S. “Karhunen-Loeve Expansion and Factor Analysis,” pp. 635-660, 1965.

[4] Giorgianni, E.J. and Madden, T.E. *Digital Color Management*. Addison-Wesley, 1998.

-----

## Citation

```
Baetzel, J. (2026). Kodak PCD0992 Statistical Profile Series:
Per-Image PCA and Inter-Channel Redundancy Analysis of the
Kodak Lossless True Color Image Suite.
```

-----

## License

Statistical analysis and profile sheets by Jasmine Baetzel (2026). Benchmark images from the Kodak Lossless True Color Image Suite (PCD0992), released by Eastman Kodak Company for unrestricted usage.
