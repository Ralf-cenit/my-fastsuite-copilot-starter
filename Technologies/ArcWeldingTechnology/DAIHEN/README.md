# DAIHEN Arc Welding technology overlay

- `Standard/` — unmodified copy of the community DAIHEN Arc Welding technology (reference).
- `FD/FD19PLASMACUTTING/` — OTC plasma cutting variant: `OTC_AS_*` (ASPLX/AEPLX) and `OTC_ST_*` / `OTC_ET_*` (tracking) attributes, table module `Scripts/PlasmaCuttingAttribs.py` (list in `Scripts/PlasmaAttributes.csv`), plasma lead-in/lead-out events (`Scripts/*-approach.py`, `*-retract.py`). Workmethods: StitchWelding, ContourPoint, TouchSensing (by point), seam tracking.

Rules and spec: `.github/instructions/Daihen_PlasmaCutting.instructions.md`, `docs/ctrl-specific/DAIHEN/spec/plasma-cutting.md`.
