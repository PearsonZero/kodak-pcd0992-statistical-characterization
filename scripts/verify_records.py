#!/usr/bin/env python3
"""
Read-only verification of the archived Paper I statistical records.

This script verifies the published numerical records in `baseline/` and
the historical files listed in `scripts/historical_manifest.sha256`. It
does not read the Kodak images, so it is not a pixel-level reproduction.
It checks the following:

  1. Population: exactly 24 per-image JSONs, 24 profile PDFs and the
     suite master JSON, with nothing missing and nothing unexpected.
  2. Integrity: the manifest lists exactly the 51 historical files
     (no missing, duplicate, unexpected or malformed entries), and each
     file's SHA-256 matches the value recorded at commit 683e26f.
  3. Master consistency: each master entry is identical to its
     per-image JSON.
  4. Internal consistency: derived values recompute from the stored
     values. Each stored value is treated as the interval implied by
     its published decimal places, and a check passes when the
     recomputed interval overlaps the stored value's interval.
  5. Classification: dimensionality tier, eigenvector pattern
     (docs/methodology.md §7.5), blue-independence tier, PC1 dominant
     channel and the redundancy-profile text.
  6. Documentation: the README tier, pattern and extremes tables, and
     the CORRECTIONS.md §2 discrepancy tables and §3 condition-number
     ranges, are read from the documents and compared with values
     derived from the records. Manuscript Table 4 is encoded below as
     printed; the manuscript itself is covered by the manifest.

The report is written only to a new or empty folder outside
`baseline/`. Any missing, unexpected, invalid or mismatched value
fails the run with exit status 1.

Usage: python3 scripts/verify_records.py [--baseline DIR] [--output DIR]
"""

import argparse
import datetime
import hashlib
import json
import math
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
IDS = [f"kodim{i:02d}" for i in range(1, 25)]
CH = ("R", "G", "B")

# Half-width of the rounding interval for each published precision.
H2, H4, H6 = 0.005, 0.00005, 0.0000005
H1 = 0.05

# ---------------------------------------------------------------------------
# Manuscript Table 4 as printed (kodim03 and kodim09 are not listed). The
# manuscript PDF itself is covered by the SHA-256 manifest.
# ---------------------------------------------------------------------------
MANUSCRIPT_TABLE4 = {
    "kodim07": "Balanced", "kodim13": "Balanced", "kodim20": "Balanced",
    "kodim24": "Balanced",
    "kodim01": "Green-Blue coupled", "kodim11": "Green-Blue coupled",
    "kodim12": "Green-Blue coupled", "kodim15": "Green-Blue coupled",
    "kodim05": "Green dominant", "kodim06": "Green dominant",
    "kodim08": "Green dominant", "kodim10": "Green dominant",
    "kodim16": "Green dominant", "kodim17": "Green dominant",
    "kodim02": "Red dominant", "kodim14": "Red dominant",
    "kodim18": "Red dominant", "kodim19": "Red dominant",
    "kodim23": "Red dominant",
    "kodim04": "Blue dominant", "kodim21": "Blue dominant",
    "kodim22": "Blue dominant",
}

TIER_ORDER = [(75, "Three-Dimensional"), (85, "Two-Dimensional"),
              (93, "Weakly One-Dimensional"), (97, "Strongly One-Dimensional"),
              (math.inf, "Near-Degenerate")]


class Report:
    def __init__(self):
        self.failures = []
        self.notes = []
        self.counts = {}

    def fail(self, check, msg):
        self.failures.append(f"[{check}] {msg}")

    def note(self, msg):
        self.notes.append(msg)

    def ok(self, check):
        self.counts[check] = self.counts.get(check, 0) + 1


# ---------------------------------------------------------------------------
# Interval helpers
# ---------------------------------------------------------------------------
def iv(x, h):
    return (x - h, x + h)


def iv_div(a, b):
    if b[0] <= 0 <= b[1]:
        return (-math.inf, math.inf)
    c = [a[0] / b[0], a[0] / b[1], a[1] / b[0], a[1] / b[1]]
    return (min(c), max(c))


def iv_mul(a, b):
    c = [a[0] * b[0], a[0] * b[1], a[1] * b[0], a[1] * b[1]]
    return (min(c), max(c))


def iv_sq_abs(x, h):
    lo, hi = abs(x) - h, abs(x) + h
    lo = max(lo, 0.0)
    return (lo * lo, hi * hi)


def overlaps(a, b, eps=1e-12):
    return a[0] <= b[1] + eps and b[0] <= a[1] + eps


def tier_of(pc1):
    for limit, name in TIER_ORDER:
        if pc1 < limit:
            return name


def pattern_s75(r, g, b):
    """docs/methodology.md §7.5, applied to absolute PC1 loadings."""
    a = (r, g, b)
    if max(a) - min(a) < 0.03:
        return "Balanced"
    if g > 0.58 and b > 0.56 and r < 0.53:
        return "Green-Blue coupled"
    m = max(a)
    if g == m and g > 0.59:
        return "Green dominant"
    if r == m and r > 0.59:
        return "Red dominant"
    if b == m and b > 0.59:
        return "Blue dominant"
    return {0: "Red dominant", 1: "Green dominant", 2: "Blue dominant"}[a.index(m)]


def pattern_historical_script(r, g, b):
    """Thresholds in paper1_pca_characterization.py (kept unchanged)."""
    a = (r, g, b)
    if max(a) - min(a) < 0.04:
        return "Balanced"
    if g > 0.59 and b > 0.59 and r < 0.52:
        return "Green-Blue coupled"
    if g > 0.60 and g == max(a):
        return "Green dominant"
    if r > 0.62:
        return "Red dominant"
    if b > 0.61 and r < 0.52:
        return "Blue dominant"
    return "Mixed"


def pattern_margin(r, g, b):
    """Smallest distance from any §7.5 threshold that bears on the result."""
    a = (r, g, b)
    d = [abs((max(a) - min(a)) - 0.03), abs(g - 0.58), abs(b - 0.56),
         abs(r - 0.53), abs(max(a) - 0.59)]
    s = sorted(a)
    d.append(s[2] - s[1])  # ordering of the two largest loadings
    return min(d)


def blue_tier(x):
    if x < 5:
        return None  # reports the percentage captured by PC1
    if x < 15:
        return "Moderate decoupling from PC1"
    if x < 35:
        return "Substantial independence from PC1"
    return "3D color; major blue variance"


def num(d, *path):
    for p in path:
        d = d[p]
    if isinstance(d, bool) or not isinstance(d, (int, float)) or not math.isfinite(d):
        raise ValueError(f"{'.'.join(path)} is not a finite number")
    return float(d)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
def check_population(base, rep):
    expected = {f"{i}_stats.json" for i in IDS}
    expected |= {f"{i.upper()}_STATISTICAL_PROFILE.pdf" for i in IDS}
    expected |= {"kodak_suite_master_stats.json"}
    present = {p.name for p in base.iterdir()} - {".gitkeep"}
    for m in sorted(expected - present):
        rep.fail("population", f"missing file: {m}")
    for u in sorted(present - expected):
        rep.fail("population", f"unexpected file: {u}")
    if expected == present:
        rep.ok("population")


MANIFEST_LINE = re.compile(r"^([0-9a-f]{64})  (\S(?:.*\S)?)$")


def expected_historical_paths():
    paths = ["baetzel_2026_kodak_pca_characterization.pdf", "paper1_pca_characterization.py",
             "baseline/kodak_suite_master_stats.json"]
    paths += [f"baseline/{i.upper()}_STATISTICAL_PROFILE.pdf" for i in IDS]
    paths += [f"baseline/{i}_stats.json" for i in IDS]
    return set(paths)  # 51 paths


def check_manifest(base, manifest, rep):
    if not manifest.is_file():
        rep.fail("manifest", f"manifest not found: {manifest}")
        return
    entries = {}
    valid = True
    for n, line in enumerate(manifest.read_text().splitlines(), 1):
        m = MANIFEST_LINE.match(line)
        if not m:
            rep.fail("manifest", f"line {n}: malformed entry {line!r}")
            valid = False
            continue
        digest, rel = m.groups()
        if rel in entries:
            rep.fail("manifest", f"line {n}: duplicate entry for {rel}")
            valid = False
            continue
        entries[rel] = digest
    want = expected_historical_paths()
    for rel in sorted(want - set(entries)):
        rep.fail("manifest", f"missing entry: {rel}")
        valid = False
    for rel in sorted(set(entries) - want):
        rep.fail("manifest", f"unexpected entry: {rel}")
        valid = False
    if valid:
        rep.ok("manifest")
    for rel in sorted(want & set(entries)):
        path = base / Path(rel).name if rel.startswith("baseline/") else REPO / rel
        if not path.is_file():
            rep.fail("integrity", f"missing historical file: {rel}")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != entries[rel]:
            rep.fail("integrity", f"SHA-256 mismatch: {rel}")
        else:
            rep.ok("integrity")


def load_records(base, rep):
    records = {}
    for i in IDS:
        p = base / f"{i}_stats.json"
        if not p.is_file():
            continue
        try:
            records[i] = json.loads(p.read_text())
        except Exception as e:  # noqa: BLE001
            rep.fail("parse", f"{p.name}: {e}")
    master = None
    mp = base / "kodak_suite_master_stats.json"
    if mp.is_file():
        try:
            master = json.loads(mp.read_text())
        except Exception as e:  # noqa: BLE001
            rep.fail("parse", f"{mp.name}: {e}")
    return records, master


def check_master(records, master, rep):
    if master is None:
        rep.fail("master", "master JSON unavailable")
        return
    keys = set(master)
    want = set(IDS) | {"_metadata"}
    for k in sorted(want - keys):
        rep.fail("master", f"missing master entry: {k}")
    for k in sorted(keys - want):
        rep.fail("master", f"unexpected master entry: {k}")
    for i in IDS:
        if i in master and i in records:
            if master[i] != records[i]:
                rep.fail("master", f"{i}: master entry differs from {i}_stats.json")
            else:
                rep.ok("master")


def check_record(i, d, rep, summary):
    try:
        if d["metadata"]["image_id"] != i:
            rep.fail("identity", f"{i}: metadata.image_id is {d['metadata']['image_id']!r}")
        else:
            rep.ok("identity")
        c = {k: num(d, "correlations", k) for k in ("R_G", "R_B", "G_B", "average_absolute")}
        cov = {k: num(d, "covariance_matrix", k) for k in ("RR", "GG", "BB", "RG", "RB", "GB")}
        ev = [num(d, "eigendecomposition", p, "eigenvalue") for p in ("PC1", "PC2", "PC3")]
        vp = [num(d, "eigendecomposition", p, "variance_explained_pct") for p in ("PC1", "PC2", "PC3")]
        vec = [[num(d, "eigendecomposition", p, "eigenvector", ch) for ch in CH]
               for p in ("PC1", "PC2", "PC3")]
        dm = d["derived_metrics"]
        cn = num(dm, "condition_number")
        r12 = num(dm, "eigenvalue_ratio_PC1_PC2")
        r23 = num(dm, "eigenvalue_ratio_PC2_PC3")
        bi = num(dm, "blue_channel_independence_pct")
        dom_load = num(dm, "pc1_dominant_loading")
        res = [num(d, "residual_correlations_pca_space", k) for k in ("PC1_PC2", "PC1_PC3", "PC2_PC3")]
    except (KeyError, TypeError, ValueError) as e:
        rep.fail("schema", f"{i}: {e}")
        return

    # Correlations and Avg |r| (six decimal places)
    if all(-1 <= c[k] <= 1 for k in ("R_G", "R_B", "G_B")):
        rep.ok("correlation")
    else:
        rep.fail("correlation", f"{i}: a pairwise correlation lies outside [-1, 1]")
    s = sum(abs(c[k]) for k in ("R_G", "R_B", "G_B"))
    avg_iv = ((s - 3 * H6) / 3, (s + 3 * H6) / 3)
    if overlaps(avg_iv, iv(c["average_absolute"], H6)):
        rep.ok("avg_abs_r")
    else:
        rep.fail("avg_abs_r", f"{i}: stored {c['average_absolute']} vs recomputed {s / 3:.7f}")

    # Eigenvalues, trace, variance explained
    if not (ev[0] >= ev[1] >= ev[2] > 0):
        rep.fail("eigenvalues", f"{i}: eigenvalues not positive and descending")
        return
    tr = cov["RR"] + cov["GG"] + cov["BB"]
    if abs(sum(ev) - tr) <= 6 * H4 + 1e-9:
        rep.ok("trace")
    else:
        rep.fail("trace", f"{i}: sum of eigenvalues {sum(ev):.4f} vs covariance trace {tr:.4f}")
    evi = [iv(e, H4) for e in ev]
    tot = (sum(e[0] for e in evi), sum(e[1] for e in evi))
    for k in range(3):
        pct = iv_div(iv_mul(evi[k], (100, 100)), (tot[0], tot[1]))
        if overlaps(pct, iv(vp[k], H2)):
            rep.ok("variance_explained")
        else:
            rep.fail("variance_explained", f"{i}: PC{k + 1} stored {vp[k]} vs recomputed "
                     f"{100 * ev[k] / sum(ev):.4f}")

    # Condition number and eigenvalue ratios (two decimal places)
    for name, stored, a, b in (("condition_number", cn, 0, 2),
                               ("ratio_PC1_PC2", r12, 0, 1),
                               ("ratio_PC2_PC3", r23, 1, 2)):
        if overlaps(iv_div(evi[a], evi[b]), iv(stored, H2)):
            rep.ok(name)
        else:
            rep.fail(name, f"{i}: stored {stored} vs recomputed {ev[a] / ev[b]:.4f}")

    # Eigenvectors: unit length and mutually orthogonal (four decimal places)
    tol_n = 2 * 3 * H4 * 1.0001 + 3 * H4 * H4
    ev_ok = True
    for k in range(3):
        n = sum(x * x for x in vec[k])
        if abs(n - 1) > tol_n:
            rep.fail("eigenvectors", f"{i}: PC{k + 1} squared norm {n:.6f}")
            ev_ok = False
    for a, b in ((0, 1), (0, 2), (1, 2)):
        dot = sum(x * y for x, y in zip(vec[a], vec[b]))
        if abs(dot) > 2 * 3 * H4 + 3 * H4 * H4:
            rep.fail("eigenvectors", f"{i}: PC{a + 1}·PC{b + 1} = {dot:.6f}")
            ev_ok = False
    if ev_ok:
        rep.ok("eigenvectors")

    # Residual correlations in PCA space (reported as zero)
    if any(r != 0 for r in res):
        rep.fail("residuals", f"{i}: residual correlations {res}")
    else:
        rep.ok("residuals")

    # Blue-channel independence (one decimal place)
    b_sq = iv_sq_abs(vec[0][2], H4)
    captured = iv_div(iv_mul(b_sq, evi[0]), iv(cov["BB"], H4))
    bi_iv = (100 * (1 - captured[1]), 100 * (1 - captured[0]))
    point = 100 * (1 - vec[0][2] ** 2 * ev[0] / cov["BB"])
    if overlaps(bi_iv, iv(bi, H1)):
        rep.ok("blue_independence")
        if round(point, 1) != bi:
            rep.note(f"{i}: blue independence {point:.2f}% from stored values "
                     f"(interval {bi_iv[0]:.2f}–{bi_iv[1]:.2f}%) spans the rounding "
                     f"boundary; published {bi}% is consistent at stored precision")
    else:
        rep.fail("blue_independence", f"{i}: stored {bi} vs recomputed {point:.2f} "
                 f"(interval {bi_iv[0]:.2f}–{bi_iv[1]:.2f})")

    # Dimensionality tier from the PC1 interval
    pc1_iv = iv_div(iv_mul(evi[0], (100, 100)), tot)
    t_lo, t_hi = tier_of(pc1_iv[0]), tier_of(pc1_iv[1])
    if t_lo != t_hi:
        rep.fail("tier", f"{i}: PC1 interval straddles a tier threshold")
    elif dm.get("dimensionality_tier") != t_lo:
        rep.fail("tier", f"{i}: stored {dm.get('dimensionality_tier')!r}, rule gives {t_lo!r}")
    else:
        rep.ok("tier")

    # Eigenvector pattern (§7.5) and PC1 dominant channel
    r, g, b = (abs(x) for x in vec[0])
    pat = pattern_s75(r, g, b)
    margin = pattern_margin(r, g, b)
    if margin <= 2 * H4:
        rep.fail("pattern", f"{i}: loadings within stored precision of a §7.5 threshold")
    elif dm.get("eigenvector_pattern") != pat:
        rep.fail("pattern", f"{i}: stored {dm.get('eigenvector_pattern')!r}, §7.5 gives {pat!r}")
    else:
        rep.ok("pattern")
    k = max(range(3), key=lambda j: abs(vec[0][j]))
    names = {"R": "Red", "G": "Green", "B": "Blue"}
    if dm.get("pc1_dominant_channel") != names[CH[k]] or dom_load != vec[0][k]:
        rep.fail("dominant_channel", f"{i}: stored {dm.get('pc1_dominant_channel')} "
                 f"({dom_load}), loadings give {names[CH[k]]} ({vec[0][k]})")
    else:
        rep.ok("dominant_channel")

    # Redundancy-profile text agrees with the fields it reports
    rp = d.get("redundancy_profile", {})
    cls = rp.get("classification", "")
    if not (cls.startswith(dm.get("dimensionality_tier", "\0"))
            and f"Condition Number: {cn:.2f}" in cls and f"PC1: {vp[0]:.2f}%" in cls):
        rep.fail("profile_text", f"{i}: classification text {cls!r}")
    elif not str(rp.get("eigenvector_pattern", "")).startswith(dm.get("eigenvector_pattern", "\0")):
        rep.fail("profile_text", f"{i}: eigenvector pattern text {rp.get('eigenvector_pattern')!r}")
    else:
        bt = blue_tier(bi)
        text = rp.get("blue_channel", "")
        want = bt if bt else f"{round(100 - bi, 1)}% captured by PC1"
        if not text.startswith(f"{bi}% independent") or want not in text:
            rep.fail("profile_text", f"{i}: blue channel text {text!r}")
        else:
            rep.ok("profile_text")

    summary[i] = {
        "avg_abs_r": c["average_absolute"], "pairs": {k: c[k] for k in ("R_G", "R_B", "G_B")},
        "pc1": vp[0], "pc1_exact": 100 * ev[0] / sum(ev), "cond": cn, "blue": bi,
        "tier": dm.get("dimensionality_tier"), "pattern": dm.get("eigenvector_pattern"),
        "script_pattern": pattern_historical_script(r, g, b),
    }


# ---------------------------------------------------------------------------
# Documentation tables (README.md and CORRECTIONS.md)
# ---------------------------------------------------------------------------
KODIM = re.compile(r"kodim\d{2}")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def md_table(text, *header_tokens):
    """Rows (lists of cells) of the first Markdown table whose header row
    contains every token. Returns None if no such table exists."""
    lines = text.splitlines()
    for n, line in enumerate(lines):
        if line.startswith("|") and all(t in line for t in header_tokens):
            rows = []
            for row in lines[n + 1:]:
                if not row.startswith("|"):
                    break
                cells = [c.strip() for c in re.split(r"(?<!\\)\|", row.strip())[1:-1]]
                if all(set(c) <= set("-: ") for c in cells):
                    continue
                rows.append(cells)
            return rows
    return None


def section(text, start, stop):
    a = text.find(start)
    if a < 0:
        return ""
    b = text.find(stop, a + len(start))
    return text[a:b if b >= 0 else len(text)]


def numbers(cell):
    """Numbers in a cell, in order, as (float, decimal places)."""
    out = []
    for tok in NUMBER.findall(cell.replace("**", "")):
        tok = tok.replace(",", "")
        out.append((float(tok), len(tok.split(".")[1]) if "." in tok else 0))
    return out


def doc_range(cell):
    vals = [v for v, _ in numbers(cell)]
    return (vals[0], vals[-1]) if vals else None


def check_docs(summary, readme, corrections, rep):
    if set(summary) != set(IDS):
        rep.fail("docs", f"documentation not checked: per-image checks covered {len(summary)} of 24 images")
        return
    tiers = {t: [i for i in IDS if summary[i]["tier"] == t] for _, t in TIER_ORDER}
    patterns = {}
    for i in IDS:
        patterns.setdefault(summary[i]["pattern"], []).append(i)

    def rng(ids, key):
        v = [summary[i][key] for i in ids]
        return (min(v), max(v))

    def compare(where, got, want):
        if got == want:
            rep.ok("docs")
        else:
            rep.fail("docs", f"{where}: documentation gives {got}, records give {want}")

    # README: dimensionality tiers
    rows = md_table(readme, "Tier", "PC1 Range", "Condition Number Range")
    if rows is None:
        rep.fail("docs", "README dimensionality-tier table not found")
    else:
        seen = []
        for cells in rows:
            if len(cells) != 5:
                rep.fail("docs", f"README tier row malformed: {cells}")
                continue
            name = cells[0].split(" (")[0]
            seen.append(name)
            ids = tiers.get(name, [])
            compare(f"README tier {name} images", KODIM.findall(cells[4]), ids)
            compare(f"README tier {name} count", cells[3], str(len(ids)))
            compare(f"README tier {name} PC1 range", doc_range(cells[1]), rng(ids, "pc1") if ids else None)
            compare(f"README tier {name} condition range", doc_range(cells[2]), rng(ids, "cond") if ids else None)
        compare("README tier names", seen, [t for _, t in TIER_ORDER])

    # README: eigenvector patterns
    rows = md_table(readme, "Pattern", "Count", "Images")
    if rows is None:
        rep.fail("docs", "README eigenvector-pattern table not found")
    else:
        doc = {}
        for cells in rows:
            if len(cells) != 3:
                rep.fail("docs", f"README pattern row malformed: {cells}")
                continue
            doc[cells[0]] = KODIM.findall(cells[2])
            compare(f"README pattern {cells[0]} count", cells[1], str(len(doc[cells[0]])))
        compare("README pattern table", doc, patterns)

    # README: suite extremes
    rows = md_table(readme, "Metric", "Low", "High")
    if rows is None:
        rep.fail("docs", "README suite-extremes table not found")
    else:
        pairs = {(i, k): summary[i]["pairs"][k] for i in IDS for k in ("R_G", "R_B", "G_B")}
        metrics = {"Avg": "avg_abs_r", "Condition": "cond", "PC1": "pc1", "Blue": "blue"}
        seen = set()
        for cells in rows:
            if len(cells) != 3:
                rep.fail("docs", f"README extremes row malformed: {cells}")
                continue
            label = cells[0]
            if label.startswith(("Highest", "Lowest")):
                seen.add(label.split()[0])
                cell = cells[2]
                m = re.search(r"(kodim\d{2})\s+([RGB])-([RGB])", cell)
                nums = numbers(cell.split(":")[-1])
                if not m or not nums:
                    rep.fail("docs", f"README extremes row malformed: {cells}")
                    continue
                pick = max if label.startswith("Highest") else min
                (bi, bk), bv = pick(pairs.items(), key=lambda kv: kv[1])
                v, dp = nums[0]
                compare(f"README extremes {label}", (m.group(1), f"{m.group(2)}_{m.group(3)}", v),
                        (bi, bk, round(bv, dp)))
                continue
            key = next((metrics[k] for k in metrics if label.startswith(k)), None)
            if key is None:
                rep.fail("docs", f"README extremes row not recognised: {label}")
                continue
            seen.add(key)
            for cell, pick in ((cells[1], min), (cells[2], max)):
                nums = numbers(cell.split(":")[-1])
                if not nums:
                    rep.fail("docs", f"README extremes {label}: no value in {cell!r}")
                    continue
                best = pick(summary[i][key] for i in IDS)
                ids = [i for i in IDS if summary[i][key] == best]
                v, dp = nums[0]
                compare(f"README extremes {label} {pick.__name__}", (KODIM.findall(cell), v),
                        (ids, round(best, dp)))
        compare("README extremes rows", sorted(seen), sorted(set(metrics.values()) | {"Highest", "Lowest"}))

    # CORRECTIONS.md §2: discrepancy lists, both columns
    ms_ids = [i for i in IDS if MANUSCRIPT_TABLE4.get(i) != summary[i]["pattern"]]
    sc_ids = [i for i in IDS if summary[i]["script_pattern"] != summary[i]["pattern"]]
    for title, stop, ids, other in (
            ("**Manuscript Table 4.**", "**Historical script classifier.**", ms_ids,
             lambda i: MANUSCRIPT_TABLE4.get(i, "not listed")),
            ("**Historical script classifier.**", "## 3.", sc_ids,
             lambda i: summary[i]["script_pattern"])):
        rows = md_table(section(corrections, title, stop), "Image", "canonical")
        if rows is None:
            rep.fail("docs", f"CORRECTIONS.md table under {title} not found")
            continue
        got = [(c[0], c[1], c[2]) for c in rows if len(c) == 3]
        compare(f"CORRECTIONS.md {title.strip('*.')} table", got,
                [(i, other(i), summary[i]["pattern"]) for i in ids])

    # CORRECTIONS.md §3: condition-number ranges by tier (published column)
    rows = md_table(corrections, "Tier", "Manuscript Table 2", "Published records")
    if rows is None:
        rep.fail("docs", "CORRECTIONS.md condition-number table not found")
    else:
        got = {c[0]: doc_range(c[3]) for c in rows if len(c) == 4}
        compare("CORRECTIONS.md condition-number ranges", got,
                {t: rng(ids, "cond") for t, ids in tiers.items()})

    top = sorted((i for i in IDS if summary[i]["pc1"] == max(summary[j]["pc1"] for j in IDS)),
                 key=lambda i: -summary[i]["pc1_exact"])
    if len(top) > 1:
        rep.note("PC1 maximum: " + ", ".join(f"{i} {summary[i]['pc1_exact']:.4f}%" for i in top)
                 + f" from stored eigenvalues; tied at the published {summary[top[0]]['pc1']:.2f}%")


def prepare_output(out, base):
    out = out.resolve()
    if out == base or base in out.parents:
        sys.exit(f"ERROR: output folder must be outside {base}")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        sys.exit(f"ERROR: output folder {out} exists and is not empty; choose a new folder")
    out.mkdir(parents=True, exist_ok=True)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--baseline", default=str(REPO / "baseline"))
    ap.add_argument("--manifest", default=str(REPO / "scripts" / "historical_manifest.sha256"))
    ap.add_argument("--docs", default=str(REPO), help="folder containing README.md and CORRECTIONS.md")
    ap.add_argument("--output", default=None,
                    help="new or empty folder for the report "
                         "(default: verification_output/run-<UTC timestamp>)")
    a = ap.parse_args()
    base = Path(a.baseline).resolve()
    if not base.is_dir():
        sys.exit(f"ERROR: baseline folder not found: {base}")
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = prepare_output(Path(a.output) if a.output else REPO / "verification_output" / f"run-{stamp}", base)

    rep = Report()
    check_population(base, rep)
    check_manifest(base, Path(a.manifest), rep)
    records, master = load_records(base, rep)
    check_master(records, master, rep)
    summary = {}
    for i in IDS:
        if i in records:
            check_record(i, records[i], rep, summary)
    docs = {}
    for name in ("README.md", "CORRECTIONS.md"):
        p = Path(a.docs) / name
        if p.is_file():
            docs[name] = p.read_text(encoding="utf-8")
        else:
            rep.fail("docs", f"{name} not found")
    if len(docs) == 2:
        check_docs(summary, docs["README.md"], docs["CORRECTIONS.md"], rep)

    status = "PASS" if not rep.failures else "FAIL"
    lines = [
        "Paper I archived-record verification",
        f"Status: {status}",
        "Scope: archived numerical records and historical file integrity. "
        "Not a pixel-level reproduction.",
        f"Records parsed: {len(records)} of 24 per-image JSONs; "
        f"master {'parsed' if master is not None else 'unavailable'}",
        "",
        "Checks passed:",
        *[f"  {k}: {v}" for k, v in sorted(rep.counts.items())],
        "",
        "Notes:", *([f"  {n}" for n in rep.notes] or ["  none"]),
        "",
        f"Failures ({len(rep.failures)}):", *([f"  {f}" for f in rep.failures] or ["  none"]),
    ]
    text = "\n".join(lines) + "\n"
    (out / "report.txt").write_text(text)
    (out / "report.json").write_text(json.dumps({
        "status": status, "checks_passed": rep.counts, "notes": rep.notes,
        "failures": rep.failures, "records_parsed": len(records)}, indent=2) + "\n")
    print(text, end="")
    print(f"Report written to {out}")
    sys.exit(0 if status == "PASS" else 1)


if __name__ == "__main__":
    main()
