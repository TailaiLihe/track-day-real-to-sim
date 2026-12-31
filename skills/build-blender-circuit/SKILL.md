---
name: build-blender-circuit
description: "Reconstruct or refine a real race circuit in Blender from dated onboard video, orthophotos, elevations, photos and telemetry. Use for layout identification, Assetto Corsa references, GPS registration, camera matching, kerb geometry, asphalt and rubber, terrain, vegetation, buildings, car reflections, clay, Cycles realism and staged review. Includes a fictional corner lab and review tools for environment and vehicle contact."
---

# Reconstruct a circuit from real observations

[Chinese edition](SKILL.zh-CN.md)

Build the requested year and layout so the circuit is recognizable from the cockpit, supports a vehicle and can be checked from nearby views. Prioritize working files and review images. For research or a local fix, limit work to the relevant steps. Resolve links and commands relative to this skill directory. Save output in a new versioned folder in the user's project.

## Choose a starting point

| Task | Read first | Show the user first |
|---|---|---|
| Only a track name, public file, video or a few photos | [Layout and base](references/route.md) · [Gather evidence](references/capture.md) | Period-correct route, fork diagram, available references and gaps |
| Model in the wrong place or shape | [Metric registration](references/registration.md) · [Single-frame pose](references/pose.md) · [Kerbs](references/curbs.md) | Holdout errors, clay, sections and plan view |
| Build a first section from scratch | [Corner lab](references/workshop.md) | Reopenable bend, baseline camera and two inspection images |
| Scene looks like a game | [Asphalt](references/asphalt.md) · [Landscape](references/landscape.md) · [Buildings](references/buildings.md) · [Air](references/air.md) | Matched-light comparison of the clearest problem, starting with near ground and silhouettes |
| Vehicle, camera, ground contact or rendering | [Vehicle](references/vehicle.md) · [Camera and Cycles](references/cycles.md) | Contact checks, reflections and motion sample |
| Delivery, iteration or machine change | [Review](references/review.md) · [Reopen checks](references/audit.md) | Traceable review board, audit report and reopening instructions |

Read only the relevant chapters first. See the [illustrated guide](index.html) for the full course and [credits and licenses](NOTICE.md) for publication scope.

## One production cycle

1. **Fix the scope.** Inspect the local project, user corrections and available material. Record circuit, year, layout, direction, season, target cameras, output resolution and objects to preserve. Retain prior deliverables, telemetry, approved cameras and source recordings. Save a versioned copy to its own output directory and record a baseline before editing. Parallel sessions need separate writable texture, cache and render paths.
2. **Check evidence first.** When external material is needed and permitted, check official layouts and resurfacing dates, original model pages, period onboard footage and high-resolution photographs. Verify download, modification and redistribution terms separately. Use old models as references and save revisions separately where permitted. Keep untraceable meshes, full aerial imagery and unlicensed photos or marks in the reference area. Log sources and uses in [sources.csv](assets/templates/sources.csv). Mark existing evidence on the [reshoot checklist](assets/templates/shots.csv). Once gaps are clear, ask together for the specific close-ups, source files or capture information needed. Continue independent work in the meantime.
3. **Index a lap.** Sample by presentation time, starting with a station every 2–3 seconds. Increase density near crests, forks, brake boards, bridges, kerb ends and island noses. Match source frame, overhead feature, camera and distance in [stations.csv](assets/templates/stations.csv). Reserve adjacent frames and a separate lap for checks. Without telemetry, reconstruct cameras and match landmarks. Mark errors and unseen areas. Leave unavailable GPS, gear or lap times unknown.
4. **Lock geographic coordinates.** Unify projection and elevation datum, then shift to local metric east, north and up. Log forward and inverse horizontal and vertical transforms, holdouts, time offset and antenna-to-camera extrinsics. Verify direction, units, road width, crests and grade transitions. Store mesh seam, timing line and driven path separately. Without a datum, keep relative local coordinates and identify the gap.
5. **Model one challenging corner.** Pick a section with grade, two kerb types and distant references. Build actual road sections, edges, line widths, runoff and slopes before the environment. Check clay from the recorded camera, a low side angle and above. Verify tooth pitch, crossfall, cone bases, wall sides, clearances and tire contact by segment. Rule out camera and timing errors before moving geometry. Limit localized repairs to the affected section.
6. **Layer materials.** Budget texels for each object's target framing. Separate base color, roughness, tangent normals, height and confidence-weighted wear. Reproject only repeatable relative signals tied to the ground. Distinguish near and far slopes, tree heights, exposed soil, grass and season. Inspect glass setbacks, bridge undersides, edge shadows, sun direction and car reflections. Keep weather, lens and grain layers switchable.
7. **Compare before expanding.** Save matched clay, previous and revised views. Check shape against the recording first. Compare a single change with identical lighting, camera, resolution, exposure, seed and denoising. Then switch to target weather and test another corner and a short animation. Log failures and fixes in [issues.csv](assets/templates/issues.csv). Expand only repeatable improvements to the full lap or a second circuit. Reuse the checks and gather new evidence for slopes, kerbs, seasons and decals. If the user wants one section reviewed first, deliver it here for approval.
8. **Reopen and deliver.** In a new process inspect the saved road, coordinates, cameras, missing images, drivers and links. Deliver an inexpensive lap board, a few full-resolution stills, actual sample settings, revision differences and unresolved points. Label observations, renders, estimates and demonstrations. Report only checks you ran. Prepare public releases separately using the [release checklist](references/release.md). By default exclude user models, recordings, coordinates, telemetry and caches.

## Included tools

- `scripts/evidence.py` indexes local onboard presentation times, samples frames and estimates useful photo pixels.
- `scripts/fit_grid.py` fits planar similarities and checks independent holdouts. Handle geographic projection separately.
- `scripts/solve_camera.py` recovers camera pose without telemetry using known intrinsics and measured landmarks.
- `scripts/circuit.py` and `scripts/corner_lab.py` turn local metric sections into a short bend, check cone footprints and render clay and materials in Blender.
- `scripts/road_check.py` recomputes highlight fractions and grayscale percentiles for a common asphalt patch.
- `scripts/review_board.py` builds an offline review page using only selected pictures.
- `scripts/audit_scene.py` checks trusted scenes in a separate process without overwriting the source.

Run the exercise in an empty workspace. For a real circuit use actual stations, period evidence and matching cameras. The exercise, plates and review data are for visualization only and carry no engineering, driving safety or survey certification.
