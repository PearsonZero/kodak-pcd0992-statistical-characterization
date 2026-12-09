#!/usr/bin/env python3
"""
Failure-case tests for scripts/verify_records.py.

Each case copies the repository to a temporary folder, applies one
deliberate defect and requires the verifier to exit with status 1 and
report the expected check. The canonical case must pass. The
repository's own files are never modified.

Usage: python3 scripts/test_verify_records.py
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
COPY = ["baseline", "scripts", "baetzel_2026_kodak_pca_characterization.pdf",
        "paper1_pca_characterization.py", "README.md", "CORRECTIONS.md"]


def edit_json(name, fn):
    def apply(root):
        p = root / "baseline" / name
        d = json.loads(p.read_text())
        fn(d)
        p.write_text(json.dumps(d, indent=2))
    return apply


def edit_master(fn):
    return edit_json("kodak_suite_master_stats.json", fn)


def both(image, fn):
    """Apply the same edit to a per-image JSON and its master entry, so the
    master check passes and only the targeted check can fail."""
    def apply(root):
        edit_json(f"{image}_stats.json", fn)(root)
        edit_master(lambda m: fn(m[image]))(root)
    return apply


def set_path(path, value):
    def fn(d):
        for k in path[:-1]:
            d = d[k]
        d[path[-1]] = value
    return fn


def edit_text(rel, old, new):
    def apply(root):
        p = root / rel
        text = p.read_text(encoding="utf-8")
        assert text.count(old) == 1, f"test fixture not found once in {rel}: {old!r}"
        p.write_text(text.replace(old, new), encoding="utf-8")
    return apply


MANIFEST = "scripts/historical_manifest.sha256"


def manifest_lines(fn):
    def apply(root):
        p = root / MANIFEST
        p.write_text("\n".join(fn(p.read_text().splitlines())) + "\n")
    return apply


def flip_byte(rel):
    def apply(root):
        p = root / rel
        b = bytearray(p.read_bytes())
        b[len(b) // 2] ^= 0x01
        p.write_bytes(bytes(b))
    return apply


CASES = [
    # (name, mutation, expected check tag, extra verifier args)
    ("missing per-image JSON", lambda r: (r / "baseline/kodim07_stats.json").unlink(), "[population]", []),
    ("missing profile PDF", lambda r: (r / "baseline/KODIM11_STATISTICAL_PROFILE.pdf").unlink(), "[population]", []),
    ("unexpected file", lambda r: (r / "baseline/kodim25_stats.json").write_text("{}"), "[population]", []),
    ("modified profile PDF byte", flip_byte("baseline/KODIM05_STATISTICAL_PROFILE.pdf"), "[integrity]", []),
    ("modified manuscript byte", flip_byte("baetzel_2026_kodak_pca_characterization.pdf"), "[integrity]", []),
    ("modified historical script", flip_byte("paper1_pca_characterization.py"), "[integrity]", []),
    ("malformed JSON", lambda r: (r / "baseline/kodim09_stats.json").write_text("{not json"), "[parse]", []),
    ("master entry differs", edit_master(set_path(["kodim10", "correlations", "R_G"], 0.5)), "[master]", []),
    ("master entry missing", edit_master(lambda m: m.pop("kodim18")), "[master]", []),
    ("image_id mismatch", both("kodim04", set_path(["metadata", "image_id"], "kodim40")), "[identity]", []),
    ("non-numeric value", both("kodim08", set_path(["derived_metrics", "condition_number"], "261.0")), "[schema]", []),
    ("missing field", both("kodim16", lambda d: d["eigendecomposition"]["PC2"].pop("eigenvalue")), "[schema]", []),
    ("Avg |r| beyond precision", both("kodim03", set_path(["correlations", "average_absolute"], 0.520317)), "[avg_abs_r]", []),
    ("PC1 % altered", both("kodim12", set_path(["eigendecomposition", "PC1", "variance_explained_pct"], 95.12)), "[variance_explained]", []),
    ("condition number altered", both("kodim17", set_path(["derived_metrics", "condition_number"], 1388.9)), "[condition_number]", []),
    ("eigenvalue ratio altered", both("kodim19", set_path(["derived_metrics", "eigenvalue_ratio_PC1_PC2"], 15.0)), "[ratio_PC1_PC2]", []),
    ("eigenvalue altered (trace)", both("kodim21", set_path(["eigendecomposition", "PC3", "eigenvalue"], 20.0)), "[trace]", []),
    ("eigenvector not unit length", both("kodim22", set_path(["eigendecomposition", "PC2", "eigenvector", "R"], 0.6)), "[eigenvectors]", []),
    ("nonzero residual correlation", both("kodim24", set_path(["residual_correlations_pca_space", "PC1_PC2"], 0.01)), "[residuals]", []),
    ("kodim02 blue independence 27.3%", both("kodim02", set_path(["derived_metrics", "blue_channel_independence_pct"], 27.3)), "[blue_independence]", []),
    ("dimensionality tier changed", both("kodim02", set_path(["derived_metrics", "dimensionality_tier"], "Two-Dimensional")), "[tier]", []),
    ("eigenvector pattern changed", both("kodim06", set_path(["derived_metrics", "eigenvector_pattern"], "Green dominant")), "[pattern]", []),
    ("dominant channel changed", both("kodim24", set_path(["derived_metrics", "pc1_dominant_channel"], "Red")), "[dominant_channel]", []),
    ("profile text inconsistent", both("kodim14", set_path(["redundancy_profile", "blue_channel"], "47.6% independent  |  Moderate decoupling from PC1")), "[profile_text]", []),
    ("record changes a README extreme", both("kodim20", set_path(["correlations", "average_absolute"], 0.990300)), "[docs]", []),
    # Manifest coverage
    ("manifest entry missing", manifest_lines(lambda l: l[:-1]), "[manifest]", []),
    ("manifest entry duplicated", manifest_lines(lambda l: l + [l[0]]), "[manifest]", []),
    ("manifest entry unexpected", manifest_lines(lambda l: l + ["0" * 64 + "  baseline/extra.json"]), "[manifest]", []),
    ("manifest entry malformed", manifest_lines(lambda l: [l[0].replace("  ", " ", 1)] + l[1:]), "[manifest]", []),
    # Documentation tables
    ("README tier membership", edit_text("README.md", "|3    |kodim02, kodim03, kodim23", "|3    |kodim03, kodim14, kodim23"), "[docs]", []),
    ("README condition range", edit_text("README.md", "|7.55-165.41  ", "|7.55-9.36    "), "[docs]", []),
    ("README pattern count", edit_text("README.md", "|Blue dominant     |1    |", "|Blue dominant     |2    |"), "[docs]", []),
    ("README pattern membership", edit_text("README.md", "|kodim07, kodim13, kodim20, kodim24 ", "|kodim07, kodim13, kodim20, kodim23 "), "[docs]", []),
    ("README Avg |r| extreme", edit_text("README.md", "kodim20: 0.9768", "kodim20: 0.9903"), "[docs]", []),
    ("README PC1 tie", edit_text("README.md", "kodim06, kodim20: 98.42% (tied)", "kodim20: 98.42%"), "[docs]", []),
    ("README pair extreme", edit_text("README.md", "kodim03 R-B: 0.2890", "kodim03 R-B: 0.2900"), "[docs]", []),
    ("README table missing", edit_text("README.md", "|Pattern           |Count|Images", "|Loading pattern   |Total|Images"), "[docs]", []),
    ("CORRECTIONS manuscript list", edit_text("CORRECTIONS.md", "| kodim06 | Green dominant | Red dominant |", "| kodim07 | Green dominant | Red dominant |"), "[docs]", []),
    ("CORRECTIONS script list", edit_text("CORRECTIONS.md", "| kodim22 | Mixed | Blue dominant |", "| kodim22 | Mixed | Red dominant |"), "[docs]", []),
    ("CORRECTIONS condition range", edit_text("CORRECTIONS.md", "**28.63–298.45**", "**28.63–107.60**"), "[docs]", []),
    ("CORRECTIONS.md missing", lambda r: (r / "CORRECTIONS.md").unlink(), "[docs]", []),
]


def run(root, args):
    return subprocess.run([sys.executable, str(root / "scripts" / "verify_records.py"), *args],
                          capture_output=True, text=True)


def fresh_copy(tmp):
    root = Path(tempfile.mkdtemp(dir=tmp))
    for c in COPY:
        src = REPO / c
        (shutil.copytree if src.is_dir() else shutil.copy2)(src, root / c)
    return root


def main():
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        root = fresh_copy(tmp)
        p = run(root, ["--output", str(tmp / "out-canonical")])
        results.append(("canonical files pass", p.returncode == 0 and "Status: PASS" in p.stdout))

        for n, (name, mutate, tag, args) in enumerate(CASES):
            root = fresh_copy(tmp)
            mutate(root)
            p = run(root, ["--output", str(tmp / f"out-{n}"), *args])
            results.append((name, p.returncode == 1 and tag in p.stdout))

        # A failed eigenvector check must not also be counted as passed.
        root = fresh_copy(tmp)
        both("kodim22", set_path(["eigendecomposition", "PC2", "eigenvector", "R"], 0.6))(root)
        out = tmp / "out-counts"
        run(root, ["--output", str(out)])
        rj = json.loads((out / "report.json").read_text())
        results.append(("failed check not counted as passed",
                        rj["checks_passed"].get("eigenvectors") == 23
                        and any(f.startswith("[eigenvectors] kodim22") for f in rj["failures"])))

        root = fresh_copy(tmp)
        used = tmp / "out-reused"
        used.mkdir()
        (used / "report.txt").write_text("earlier run\n")
        p = run(root, ["--output", str(used)])
        results.append(("reused output folder refused",
                        p.returncode == 1 and (used / "report.txt").read_text() == "earlier run\n"))

        p = run(root, ["--output", str(root / "baseline" / "out")])
        results.append(("output folder inside baseline refused",
                        p.returncode == 1 and not (root / "baseline" / "out").exists()))

    for name, ok in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    failed = sum(not ok for _, ok in results)
    print(f"\n{len(results) - failed} of {len(results)} cases behaved as intended")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
