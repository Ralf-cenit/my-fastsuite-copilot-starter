---
description: "Use when editing the DUCO Core 3.7 Lua downloader (Duco_DC00 base class, Duco_DC00_ArcWelding derived class), its tests, golden files or examples."
applyTo: "OLPTranslators/DUCO/**"
---
# DUCO downloader (DUCO Core 3.7, Lua `.script`)

## Scope
- Work within `OLPTranslators/DUCO/` only unless explicitly instructed otherwise. Do not edit other translators.
- References: `skills/downloader/references/duco.md`, `docs/ctrl-specific/DUCO/spec/DucoLua.md`, `OLPTranslators/DUCO/tests/examples/*.script`, `OLPTranslators/DUCO/README.md`, PDFs in `OLPTranslators/DUCO/manuals/` (e.g. `duco-application-weld-v3.2-en.pdf` for welding).
- Target DUCO Core **3.7**; script API: https://docs.ducorobots.cn/en/core/3.7/Script_Manual/System_Function_Specification/index.html

## Layout (same pattern as `OLPTranslators/DAIHEN/Daihen_FD19.py` + `Daihen_FD19_Arc_Welding.py`)
- `Duco_DC00.py`: base downloader `Duco_DC00(Downloader)`, `DOWNLOAD_CLASS_NAME = "Duco_DC00"`. Contains the module constants, the pipeline functions and the E2 lifecycle/event methods.
- `Duco_DC00_ArcWelding.py`: `Duco_DC00_ArcWelding(Duco_DC00)`, `DOWNLOAD_CLASS_NAME = "Duco_DC00_ArcWelding"`. Must call `ensure_module_is_updated('Duco_DC00')` before `from Duco_DC00 import Duco_DC00`; this reload lets E2 pick up base changes without a restart. Never import the base with `import X as y` only.
- Technology additions go into the derived class: override methods and call `super()`. Do not use `from Duco_DC00 import *` (would overwrite `DOWNLOAD_CLASS_NAME`).
- `tests/test_Duco_DC00.py` + `tests/golden/*.script`: tests without the E2 host; `tests/examples/*.script`: hand-written DUCO reference scripts.
- 3-space indentation, `sys.dont_write_bytecode = True`, `DevLogging()` gated by `self.OnDev`.

## Pipeline in `Duco_DC00.py` (keep the stages separate)
1. The downloader callbacks only collect source data in E2 units into `self.Source` (`SourceMotion`, `SourceComment`, `SourceUnsupported`).
2. `normalize()` converts units exactly once (m -> m, deg -> rad) and orientation (`ORIENTATION_CONVENTION`), producing frozen IR dataclasses (`JointMove`, `PoseJointMove`, `LinearMove`, `CircularMove`, `Comment`). Change IR items with `dataclasses.replace`, never by attribute assignment.
3. `validate_ir()` checks finite values, ranges, `qnear`, frame names, `movec` mode and arc geometry; the last motion is forced to `rad = 0`.
4. `emit_lua()` writes deterministic Lua: `fmt_number` (invariant, 6 decimals, trimmed), `lua_string` (escaped), `lua_comment_text` (single-line ASCII).
5. `WriteOutputFile()` builds the whole script first and only then writes `<program>.script`; a `DucoError` aborts without a partial file.

## Mapping decisions
- PTP joint target -> `movej2`; PTP Cartesian -> `movej_pose2`; LIN -> `movel`; CIRC -> `movec(via, end, ..., CIRCULAR_MODE, ...)`. Signatures verified against the 3.7 manual; `movec` mode 0/1/2 = end/start/circle-center posture.
- PTP speed/acceleration are E2 percent scaled by `PTP_FULL_SPEED_RAD_S` / `PTP_FULL_ACCELERATION_RAD_S2`; contour values are m/s, m/s².
- Contour accuracy (`Distance`, or `On` with value) -> blend `rad` in meters. The `block`/`rad` rule in `_check_motion` is disabled on purpose (user decision); `BLOCK` is a global constant.
- `qnear` = E2 main joint values of the target; never fabricate IK seeds.
- Tool/wobj maps are filled from `controller.GetToolProfiles()` / `GetBaseProfiles()`; the profile name is the DUCO name. Unknown names abort.
- Unsupported operations (I/O, dwell, raw text, subprograms, other events, PTP accuracy, external axes, prismatic joints) are recorded as `SourceUnsupported`; `normalize()` reports them via the module-level `Logging.LogInfo(...)` and skips them (user decision, no abort). `Logging` is set in `Duco_DC00.Initialize()`; guard with `if Logging is not None`.
- Never invent DUCO functions. `sleep(ms)` / `set_standard_digital_out(port, bool)` exist but stay disabled until the E2 signal-to-port mapping is defined.

## Testing
- Run from the repo root with the E2 interpreter configured in `.vscode/settings.json`:
  `python -B -m unittest discover -s OLPTranslators/DUCO/tests -p test_Duco_DC00.py -v`
- Update golden files only deliberately; compare them with `tests/examples` first.
- Generated scripts are NOT proven safe. Never deploy or run programs on a robot; keep script export and controller deployment separate.
- Open controller questions are listed in `OLPTranslators/DUCO/README.md` ("Remaining verification"); keep that list current.
