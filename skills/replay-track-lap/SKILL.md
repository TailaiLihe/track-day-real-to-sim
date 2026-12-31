---
name: replay-track-lap
description: Reconstruct a recorded lap in Blender from onboard footage, GNSS and vehicle telemetry. Use for video alignment, driving line correction, steering, G loads, braking, chassis vibration, slip review, procedural vehicle sound, clay previews and multi-camera direction with existing car and track models.
license: MIT for original code and tutorial. See NOTICE.md for case materials.
---

# Real to Sim

[Chinese edition](SKILL.zh-CN.md)

*From Track Telemetry and Video to Simulation*

Rebuild a recorded drive in an existing vehicle and circuit scene. First verify a front-camera replay, then direct exterior shots. Use your own models or check permissions for public ones. Open the [offline guide and 33-shot plan](index.html). Start with the T6 countersteer, T7 overhead and T10 kerb strike, then use chapters 01 and 09 to reproduce the [12-second practice film](assets/practice.mp4). The case provides selected clay stills, a shot list and a few event readings. Public code creates the practice car, road, data and sounds.

## Confirm inputs

1. Inventory the original front camera, optional dashboard edit, GNSS, CAN bus, inertial measurement unit (IMU), timing boundaries, vehicle variant and model coordinates. Classify ambiguous sensor data by columns. Coordinates, speed, braking and angular rates are telemetry. Orthophotos and elevation grids support registration but cannot establish steering or throttle.
2. Report what is directly readable, what can be estimated and what lacks evidence. Inspect files before requesting critical missing information. Confirm the requested lap, fastest valid lap or segment. Keep originals read-only and write derivatives to a new directory. Work offline by default.
3. Use one timeline for images, pose, lights and sound. Preserve raw channels and corrections. Distinguish four sources of values, namely raw measurements, calibrated signals, geometric inference and artistic choices. Claims about centimeter accuracy, actual scraping, slip angles and sound require independent evidence.

## Read by task

| Stage | Work and deliverables |
|---|---|
| First run | Read [setup and data contract](references/01-run.md). Run the fictional example, then replace the inputs. Report units, axes, sample rates and gaps. |
| Video synchronization | Read [three clocks and camera calibration](references/02-time.md). Use source PTS, independent anchors and held-out windows. With stable distant features, compare integrated yaw using `optical_clock.py`. Run `vision.py --map-only` to start with a frame map. Export clock transform, residuals and overlays. |
| Spatial reconstruction | Read [GPS, road and video constraints](references/03-path.md). Keep raw and corrected paths, adjustments and holdout error. With reliable maps and visual headings, also run `road_fit`. Use `validate_windows.py` to isolate contiguous turns. Keep final test data sealed. |
| Dynamics and slip | Read [G loads, steering, braking and countersteer](references/04-dynamics.md) and [vibration, four wheels and the Blender rig](references/05-rig.md). Separate body heading from travel direction. Export wheel paths, events and keyframes. |
| Synthesized sound | Read [telemetry-driven sound](references/06-audio.md). Control engine, brakes, tires, kerbs, chassis, wind and road independently. Listen to stems before mixing by listener position. |
| Delivery | Read [clay, final frames and acceptance](references/07-review.md). Use `clay.py` to save a separate clay project. Check front and original timing with `pair.py --verify-pts`. Review both sides of cuts. Decode the final movie with `audit_movie.py` to compare audio and video lengths. |
| Worked example | Read the [Sonoma lap](references/08-case.md). Its timings, vehicle parameters and errors belong to one reconstruction. Calibrate each new project independently. |
| Direction and rendering | Read [from clay to a director's cut](references/09-director.md). Use `director.py --front` for a matched camera check. Plan shots around events. Save `director.blend` separately. Verify cuts, listener positions and lenses before rendering PNG sequences. |
| New car or discrepancies | Read [porting and troubleshooting](references/10-reuse.md). Check the final sample interval, gear timing and brake light edges. Compare visual heading against a rigid front camera. Separate body motion and camera vibration. |

## Scope

`scripts/` is a minimal working example that accepts manually matched 3D landmarks or verified spatial anchors. It cannot interpret arbitrary videos automatically, infer a variant, build a circuit, reconstruct full suspension or detect every slip. Adapt the optical flow, segmented constraint optimization and mixing methods in the chapters to your inputs. If calibration or the car is missing, deliver the verifiable subset and list open issues.

## Acceptance criteria

- Map both ways among video frames, sensor readings, Blender frames and audio samples. Test the beginning, middle, end and at least one abrupt change.
- Compare raw and fitted median, P95, worst interval and failure reasons on the same holdout. Report constrained and held-out scores separately.
- Verify wheel contact. Switch brake lights immediately on the first active frame and check the previous frame, current frame and both shutter ends. Retain switch and pressure separately. Show wheel direction against yaw during countersteer. Check for false events in ordinary turns and straights.
- Provide repeatable settings, clay or keyframes, audio stems, error tables and unverified items. Render a full film only if requested. Keep source footage, models and private data local and seek authorization before any paid render.
