#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Exercise the tutorial with synthetic inputs and the approved 2D lighting case."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "assets" / "templates"


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def run(directory, cmd, reject=False):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    test = subprocess.run(cmd, cwd=directory, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, encoding="utf-8",
                          errors="replace", env=env, timeout=300)
    if (test.returncode == 0) == reject or test.returncode < 0:
        raise RuntimeError("Unexpected exit for " + str(cmd) + "\n" + test.stdout[-1600:])
    return test.stdout


def read(path):
    return path.read_text(encoding="utf-8")


def ordinary(work):
    def py(name, *args, reject=False):
        return run(work, [sys.executable, "-B", ROOT/"scripts"/(name+".py"), *args], reject)

    photos = DATA/"observations.csv"
    report = work/"photo.txt"
    args = [photos, "--part", "wing-chord", "--part", "mount-holes", "--out", report]
    py("photo_evidence", *args)
    result = read(report)
    require(all(s in result for s in ("A2", "2.25×", "6 px/mm", "mount-holes · overhead · Add")),
            "Photo choice, scale or next request changed")
    require("splitter-edge" not in result and "airbox" not in result, "Unrequested parts")
    py("photo_evidence", photos, "--out", report, reject=True)
    require(read(report) == result, "Report overwritten")
    duplicate = work/"duplicate.csv"
    duplicate.write_text(read(photos).replace("A3,", "A2,").replace(
        "3000,2000,732", "2400,1600,732"), encoding="utf-8")
    require("holdout" in py("photo_evidence", duplicate, reject=True),
            "One source cannot be both reference and holdout")
    print("OK  photo selection, holdout separation and write protection")

    anchors = DATA/"anchors.csv"
    lens = "--width 1600 --height 1000 --unit mm --sensor 36 --lens 35 50 70".split()
    scale = "--check-mm P01 P02 1440 1".split()
    result = json.loads(py("fit_camera", anchors, *lens, *scale))
    require(result["camera"]["lens_mm"] == 50 and result["fit"]["n"] == 9
            and result["holdout"]["n"] == 3, "Camera selection changed")
    require(abs(result["fit"]["rmse_px"] - .36) < .02
            and abs(result["holdout"]["rmse_px"] - 1.43) < .02, "Camera residuals changed")
    perturbed = work/"bad_holdout.csv"
    perturbed.write_text(read(anchors).replace("501.305", "701.305"), encoding="utf-8")
    verify = json.loads(py("fit_camera", perturbed, *lens, *scale))
    require(verify["camera"] == result["camera"] and verify["holdout"]["rmse_px"] > 100,
            "Holdout data leaked into fitting")
    py("fit_camera", anchors, *lens, "--check-mm", "P01", "P02", "144", "1", reject=True)
    print("OK  known camera, hidden holdout perturbation and rejected scale mismatch")

    result = list(csv.reader(io.StringIO(py("measure_light"))))
    reference = []
    for line in read(ROOT/"references"/"light-tool.md").splitlines():
        cells = [v.strip() for v in line.strip("|").split("|")]
        if len(cells) == 5 and cells[1][0:1].isdigit():
            reference.append([cells[0].split()[0], *cells[-3:]])
    require(len(reference) == 6 and len(result) == 7, "Need six lighting regions")
    for actual, expected in zip(result[1:], reference):
        require(len(actual) == 4 and actual[0] == expected[0] and all(
            abs(float(x)-float(y)) <= .00005 for x, y in zip(actual[1:], expected[1:])),
            "Lighting table disagrees with RGB16 pixels: " + str(actual))
    py("measure_light", "--roi", "outside", "1279", "700", "1281", "720", reject=True)
    print("OK  all 18 lighting readings and region bounds")


def blender_tests(work, blender, sweep_only=False):
    exe = shutil.which(blender)
    if not exe:
        raise SystemExit("Blender executable not found. Pass --blender with the full path.")
    base = [str(Path(exe).resolve()), "-b", "--factory-startup", "--disable-autoexec"]

    def blend(script, *args, source=None, reject=False):
        cmd = base + ([source] if source else []) + [
            "--python-exit-code", "1", "-P", ROOT/"scripts"/(script+".py"), "--", *args]
        return run(work, cmd, reject=reject)

    def pngs(folder, names):
        images = [(folder/(n+".png")).read_bytes() for n in names]
        require(all(im.startswith(b"\x89PNG\r\n\x1a\n") and len(im) > 500 for im in images)
                and len(set(images)) == len(images), "Empty or identical renders")

    def travel(step, tag, strict=False, rejected=False):
        dest = work/(tag+".json")
        flags = ["--strict"] if strict else []
        blend("check_sweep", "--demo", "--substeps", str(step), "--output", dest,
              *flags, reject=rejected)
        return json.loads(read(dest))

    coarse = travel(1, "integer", strict=True)
    fine = travel(4, "quarter")
    require(coarse["sample_count"] == 2 and coarse["samples_with_overlap"] == 0,
            "Integer poses should clear")
    require(fine["sample_count"] == 5 and fine["first_hit"] == fine["last_hit"] == 1.5
            and fine["samples_with_overlap"] == 1, "Missed mid-frame intersection")
    require(travel(4, "strict", strict=True, rejected=True) == fine, "Strict report differs")
    require(travel(1, "quarter", rejected=True) == fine, "Overwrote collision evidence")
    print("OK  clear integer samples, half-frame tyre overlap, strict gate and overwrite guard")

    if sweep_only:
        return

    normal, paint = work/"normal", work/"paint"
    log = blend("normal_lab", "--out", normal, "--save-lab")
    require('"geometry_equal": true' in log and (normal/"normal-lab.blend").is_file(),
            "The normal experiment did not preserve geometry")
    pngs(normal, ("automatic", "restored"))
    blend("paint_lab", "--out", paint, "--save-lab")
    pngs(paint, ("wrong", "smooth", "separate"))
    source = paint/"paint-lab.blend"
    original = source.read_bytes()
    blend("normal_lab", "--out", work/"forbidden", source=source, reject=True)
    require(not (work/"forbidden").exists(), "Lab accepted an existing scene")
    print("OK  normal and paint experiments, scene guard")

    obj = ["--object", "Coating sample"]
    probe = work/"probe.json"
    blend("reflection_probe", *obj, "--expect-next", "Thin strip", "--pixel", "300", "223",
          "--pixel", "300", "200", "--reach", "5", "--out", probe, source=source)
    hit, miss = json.loads(read(probe))["samples"]
    require(hit.get("matches_next") and not hit["next_backface"]
            and miss["state"] == "no_mesh_within_reach", "Reflection sample changed")
    first, second = work/"before.json", work/"repeat.json"
    blend("audit_mesh", *obj, "--output", first, source=source)
    def audit(dest, reject=False):
        blend("audit_mesh", *obj, "--protect", obj[1], "--baseline", first,
              "--output", dest, source=source, reject=reject)
        return json.loads(read(dest))["protected_changes"]
    require(not audit(second), "Unexpected changes to the sample")
    fake = json.loads(read(first))
    fake["meshes"][obj[1]]["original"]["normal_hash"] = "0"*64
    first.write_text(json.dumps(fake), encoding="utf-8")
    require(obj[1] in audit(work/"detected.json", reject=True), "Protected change undetected")
    passes = work/"passes"
    blend("review_passes", *obj, "--width", "320", "--samples", "4", "--out", passes, source=source)
    pngs(passes, ("clay", "gloss", "color"))
    require(json.loads(read(passes/"report.json"))["size_px"][0] == 320
            and source.read_bytes() == original, "Source or pass size changed")
    print("OK  reflection, audit, protected normals and three distinct review passes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", help="Also exercise Blender using this executable")
    parser.add_argument("--sweep-only", action="store_true",
                        help="Run only the Blender subframe checks. Never render.")
    args = parser.parse_args()
    if args.sweep_only and not args.blender:
        parser.error("--sweep-only requires --blender")
    with tempfile.TemporaryDirectory(prefix="vehicle-skill-") as folder:
        work = Path(folder)
        if not args.sweep_only:
            ordinary(work)
        if args.blender:
            blender_tests(work, args.blender, args.sweep_only)


if __name__ == "__main__":
    main()
