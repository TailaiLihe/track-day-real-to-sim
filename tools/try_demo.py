#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Run the three independent public exercises in a new local directory."""

import argparse
import csv
from importlib.util import find_spec
import os
from pathlib import Path
from shutil import which
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CAR = ROOT / "skills/refine-blender-vehicle"
TRACK = ROOT / "skills/build-blender-circuit"
LAP = ROOT / "skills/replay-track-lap"
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
ENV.pop("PYTHONOPTIMIZE", None)


def run(cwd, *command):
    print("\n→", cwd.name, *(str(c) for c in command), flush=True)
    subprocess.run([str(c) for c in command], cwd=cwd, env=ENV, check=True)


def py(folder, script, *args):
    run(folder, sys.executable, "-B", script, *args)


def exercise(out, blender, video):
    lap, bend, corner = out / "lap", out / "bend", out / "corner"

    def blend(folder, script, *args, scene=None):
        files = [lap / scene] if scene else []
        run(folder, blender, "-b", "--factory-startup", "--disable-autoexec", "-t", "4",
            *files, "--python-exit-code", "16", "--python", script, "--", *args)

    print("\n[1/3] Vehicle · evidence, camera fit and lighting", flush=True)
    py(CAR, "tools/check_examples.py", *(["--blender", blender] if blender else []))

    print("\n[2/3] Circuit · generate and validate a fictional bend", flush=True)
    py(TRACK, "scripts/circuit.py", "demo", "--out-dir", bend)
    py(TRACK, "scripts/circuit.py", "check", bend)
    if blender:
        blend(TRACK, "scripts/corner_lab.py", "--source", bend, "--out-dir", corner,
              "--save", "--width", "640", "--samples", "4")
        blend(TRACK, "tools/check_lab.py", corner)

    print("\n[3/3] Lap · synchronize a synthetic 12-second run", flush=True)
    py(LAP, "scripts/demo.py", lap, *(["--video"] if video else []))
    py(LAP, "scripts/vision.py", lap, *(["--video", lap / "points.avi"] if video else []))
    py(LAP, "scripts/replay.py", lap)
    with (lap / "frame_map.csv").open(encoding="utf-8-sig", newline="") as f:
        frames = list(csv.DictReader(f))
    if len(frames) != 288 or not (lap / "report.json").is_file():
        raise SystemExit("Incomplete practice lap. Expected 288 frame mappings and report.json.")
    if not blender:
        py(LAP, "scripts/check.py")
    else:
        blend(LAP, "scripts/blender_lap.py", lap, "--demo")
        blend(LAP, "scripts/check_blender.py", lap, scene="replay.blend")
        plan = "assets/try-shots.json"
        blend(LAP, "scripts/director.py", lap, "--front", scene="replay.blend")
        blend(LAP, "scripts/check_cameras.py", lap, scene="front.blend")
        blend(LAP, "scripts/director.py", lap, "--plan", plan, "--blur", "--dof",
              scene="replay.blend")
        blend(LAP, "scripts/check_cameras.py", lap, plan, scene="director.blend")
        # Reproduce the same outside listener positions as the seven-shot practice movie.
        with (lap / "listener.csv").open("xb") as stream:
            stream.write((lap / "cut_listener.csv").read_bytes())
        py(LAP, "scripts/sound.py", lap)
        py(LAP, "scripts/check.py", lap)
        py(LAP, "scripts/lesson.py", lap, lap / "lesson")
    print("\nPASS · 3 independent exercises\n", lap / "report.json")
    if blender:
        print("", corner / "study.blend", "\n", lap / "front.blend",
              "\n", lap / "director.blend", "\n", lap / "audio/mix.wav")
    else:
        print("Blender stage skipped. Use --blender with a fresh output directory for 3D and audio.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New directory outside this checkout")
    parser.add_argument("--blender", metavar="EXE", help="Also run Blender examples, e.g. --blender blender")
    parser.add_argument("--no-video", action="store_true", help="Use synthetic correspondences without MJPG")
    args = parser.parse_args()
    out = args.out.expanduser().resolve()
    if sys.version_info < (3, 10):
        parser.error("Use Python 3.10+ (tested with 3.11)")
    if out.is_relative_to(ROOT) or out.exists() or args.out.expanduser().is_symlink():
        parser.error("Choose a new output directory outside the source tree.")
    missing = [n for n in ("numpy", "scipy", "cv2", "PIL") if not find_spec(n)]
    if missing:
        parser.error("Missing " + ", ".join(missing) + ". Run python -m pip install -r requirements.txt")
    blender = None
    if args.blender:
        exe = which(os.path.expanduser(args.blender))
        if not exe:
            parser.error("Blender executable not found. Provide its full path, or omit --blender.")
        blender = Path(exe).resolve()
    out.mkdir(parents=True)
    try:
        exercise(out, blender, not args.no_video)
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"Exercise stopped (exit {error.returncode}). Partial output kept in {out}.") from error


if __name__ == "__main__":
    main()
