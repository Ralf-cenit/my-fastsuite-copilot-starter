---
description: "Use when editing the DAIHEN OTC plasma cutting downloader, its technology scripts, or ASPLX/AEPLX/ST/ET output."
applyTo: "OLPTranslators/DAIHEN/Daihen_FD19_PlasmaCutting.py,Technologies/ArcWeldingTechnology/DAIHEN/FD/FD19PLASMACUTTING/**"
---

# DAIHEN Plasma Cutting

## Read First
- `skills/downloader/references/daihen.md` and `docs/ctrl-specific/DAIHEN/spec/plasma-cutting.md`.
- Technology files also need `skills/technology/SKILL.md` and its matching reference.

## Scope
- Downloader: `OLPTranslators/DAIHEN/Daihen_FD19_PlasmaCutting.py`, class `Daihen_FD19_PlasmaCutting(Daihen_FD19)`, `DOWNLOAD_CLASS_NAME = "Daihen_FD19_PlasmaCutting"`.
- Technology: `Technologies/ArcWeldingTechnology/DAIHEN/FD/FD19PLASMACUTTING/`.
- Do not change `Daihen_FD19_Arc_Welding.py`, `Daihen_FD19.py`, or `.../DAIHEN/Standard/`; they are the reference copies.
- If a task names a single file, change only that file.

## Output
- Output order: `SETPROCESSID` (after the header), `ASPLX`, then `ST`, motions, `ET`, then `AEPLX`; `ST` only when `OTC_ST_ST_ON` is true, `ET` only when `OTC_ET_ET_OFF` is true.
- `ASPLX` has 37 arguments, `AEPLX` 17, `ST` 43, `ET` 10. Keep these counts; verify by counting after every change.
- Program number > 0: write only `[1]` PowerSourceNumber, `[2]` program number and the fixed constant; fill the remaining positions from attributes only when the number is 0.
- Do not guess unmapped positions: write `0` and list the position in the spec's open points.

## Attributes
- Attribute tables live in `Scripts/PlasmaCuttingAttribs.py`; add attributes there, then update `Settings.xml`, all six language files and `Scripts/PlasmaAttributes.csv`.
- Event attributes are `OTC_AS_*`; technology defaults carry the `_DEF` suffix; the NLS key is the name without suffix.
- JSON values from `OTC_ARCON_JSON` are strings (ints, numbers, lengths in mm), JSON bools, or literal text for enums.
