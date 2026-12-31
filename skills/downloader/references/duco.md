# DUCO translator reference

Use this reference for `OLPTranslators/DUCO/` (downloaders `Duco_DC00`, `Duco_DC00_ArcWelding`; DUCO Core 3.7 Lua `.script` output).

## Authority and evidence

| Topic | Source |
|---|---|
| Downloader rules, pipeline, mapping decisions | `.github/instructions/DUCO.instructions.md` (auto-attached by GitHub Copilot via `applyTo`; Codex must read it explicitly) |
| DUCO Lua syntax notes | `docs/ctrl-specific/DUCO/spec/DucoLua.md` |
| Mapping table, unsupported operations, open controller questions | `OLPTranslators/DUCO/README.md` |
| Change log | `docs/ctrl-specific/DUCO/current.md` |
| Hand-written reference scripts / golden output | `OLPTranslators/DUCO/tests/examples/`, `OLPTranslators/DUCO/tests/golden/` |
| Vendor manuals (core, weld, interface, ...) | `OLPTranslators/DUCO/manuals/*.pdf` |
| Script function API (Core 3.7) | https://docs.ducorobots.cn/en/core/3.7/Script_Manual/System_Function_Specification/index.html |

## Required invariants

- Base/derived split: generic motion and output in `Duco_DC00.py`; technology overrides only in `Duco_DC00_ArcWelding.py`, which force-reloads the base via `ensure_module_is_updated('Duco_DC00')`.
- Keep the pipeline stages separate: collect source (E2 units) -> `normalize()` (single unit/orientation conversion) -> `validate_ir()` -> `emit_lua()` -> write whole file.
- IR dataclasses are frozen; change them with `dataclasses.replace`.
- Never invent DUCO functions or IK seeds (`qnear` = E2 joint values of the target).
- Unsupported operations are logged with `LogInfo` and skipped; frame/validation errors (`DucoError`) abort without a partial file.
- Output must stay deterministic; update golden files only deliberately.
- Never deploy or run generated scripts on a robot.
