# DUCO Core 3.7 downloader

Writes one Lua `<E2-programname>.script` file for DUCO Core **3.7** (`movej2`, `movej_pose2`, `movel`, `movec`).
The script is only a program file; importing it into a native DUCO project and running it on a controller is a separate, manual step.
Generated scripts are not proven safe: check the Lua syntax, simulate, and commission before any controller use.

## Files

| File | Purpose |
|---|---|
| `Duco_DC00.py` | Base downloader `Duco_DC00` plus pipeline: source data -> `normalize` -> IR -> `validate_ir` -> `emit_lua` |
| `Duco_DC00_ArcWelding.py` | Derived downloader `Duco_DC00_ArcWelding(Duco_DC00)`; force-reloads `Duco_DC00` on every load (hot changes without E2 restart) |
| `tests/test_Duco_DC00.py`, `tests/golden/` | Unit and golden-file tests |
| `tests/examples/` | Hand-written DUCO reference scripts |
| `manuals/` | DUCO vendor manuals (PDF) |

Rules: `.github/instructions/DUCO.instructions.md`; Lua notes: `docs/ctrl-specific/DUCO/spec/DucoLua.md`.

No build step and no registration file exists in this repository: the E2 runtime loads the translator by its module-level `DOWNLOAD_CLASS_NAME`.

## Tests

From the repo root with the E2 interpreter from `.vscode/settings.json` (host modules `cenpy*` are stubbed):

```
python -B -m unittest discover -s OLPTranslators/DUCO/tests -p test_Duco_DC00.py -v
```

## Mapping

| E2 | DUCO |
|---|---|
| PTP with joint target | `movej2(joints, v, a, rad, block)` |
| PTP with Cartesian target | `movej_pose2(pose, v, a, rad, qnear, tool, wobj, block)` |
| LIN | `movel(pose, v, a, rad, qnear, tool, wobj, block)` |
| CIRC | `movec(via, end, v, a, rad, mode, qnear, tool, wobj, block)`; start is the previous motion's end |

- Units are converted exactly once in `normalize()`: m (or mm) -> m, degrees -> rad. E2 delivers meters and degrees.
- Orientation: E2 `Rx, Ry, Rz` is assumed to use `R = Rz*Ry*Rx`, the DUCO `pose_trans` convention, and passes through unchanged (`ORIENTATION_CONVENTION = "RzRyRx"`). `"RxRyRz"` is converted explicitly; gimbal singularities are rejected.
- Speeds: PTP speed/acceleration are E2 percentages scaled by `PTP_FULL_SPEED_RAD_S` / `PTP_FULL_ACCELERATION_RAD_S2`; contour speed/acceleration are used as m/s and m/s².
- Blend: contour accuracy (`Distance`, or `On` with a value) becomes the blend radius in meters. The last motion is always output with `rad = 0`.
- `qnear` is the E2 joint set of the target position; missing or malformed data raises `MissingIkDataError`. Nothing is fabricated.
- Tool/workobject: the maps are filled from `controller.GetToolProfiles()` / `GetBaseProfiles()`; the profile name is used as DUCO tool/wobj name. An operation whose tool or base profile is not among them aborts the download.
- Comments are reduced to single-line printable ASCII (other characters become `?`); strings are escaped.

## Unsupported (logged with `LogInfo` and skipped, the script is still written)

Digital I/O (`LogicPort`), dwell, raw (non-comment) text events, subprogram calls, frame changes, any other event, PTP blend/accuracy, external axes, prismatic joints.
Skipped operations do not appear in the script; check the E2 log after every download.
Reference motions are not output; a comment marks their position.
`sleep(ms)` and `set_standard_digital_out(port, bool)` exist in the 3.7 manual, but the E2 signal-to-port mapping is not defined, so they are not enabled.

## Remaining verification

- Robot model, installed Core build, and how `.script` files are imported on the controller.
- Whether the motion functions use the same `Rz*Ry*Rx` rotation convention as `pose_trans`, and that E2 orientation matches it.
- E2 PTP speed/acceleration units (percent assumed) and the real joint limits for `PTP_FULL_*`.
- Blend behavior with `block = false`, and how a script ending in a non-blocking move behaves.
- Whether E2 always supplies joint values for Cartesian targets (needed for `qnear`) and whether they match the intended IK branch.
- Which `movec` mode is correct per process (`CIRCULAR_MODE`, 0 = end posture, 1 = start posture, 2 = circle center); arc geometry is only checked against the previous Cartesian move.
- Frame names on the controller; the 32-byte name limit is taken from `set_tool_data`.
- No Lua interpreter was available, so generated Lua syntax was not machine-checked.
