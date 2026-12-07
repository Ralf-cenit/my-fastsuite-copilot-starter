# DAIHEN translators reference

Use this reference for `OLPTranslators/DAIHEN/` (downloaders `Daihen_FD19`, `Daihen_FD19_Arc_Welding`, `Daihen_FD19_PlasmaCutting`; uploader `Daihen_FD19_ul`) and `Technologies/ArcWeldingTechnology/DAIHEN/`.

## Authority and evidence

| Topic | Source |
|---|---|
| Plasma cutting rules (downloader, technology) | `.github/instructions/Daihen_PlasmaCutting.instructions.md` (auto-attached by GitHub Copilot via `applyTo`; Codex must read it explicitly) |
| ASPLX/AEPLX/ST/ET layout, data flow, open points | `docs/ctrl-specific/DAIHEN/spec/plasma-cutting.md` |
| Change log | `docs/ctrl-specific/DAIHEN/current.md` |
| Raw parameter evidence (outside the repo) | `C:\Store\FASTSuiteE2\Tech-Packages\Daihen_OTC_PlasmaCutting\Manual\` |
| Community Arc Welding reference | `community/OLPTranslators/DAIHEN/`, `community/Technologies/ArcWeldingTechnology/DAIHEN/` |

Read the spec before changing output behavior. Update the spec and `current.md` when the output changes.

## Required invariants

- `Daihen_FD19_Arc_Welding.py` and `Technologies/ArcWeldingTechnology/DAIHEN/Standard/` are the reference copies; plasma changes go only into `Daihen_FD19_PlasmaCutting.py` and `.../FD/FD19PLASMACUTTING/`.
- Parameters travel technology to downloader as: `_DEF` technology attributes, event attributes, JSON in `OTC_ARCON_JSON`, `ArcOnInfo` via `setattr`. Tracking (ST/ET) values are the exception: they are read from the operation's `_DEF` attributes in `OperationStart`.
- Build NC argument lists by index (`["0"] * N`), not as long literal strings.
- Lines that belong between header and first operation (e.g. `SETPROCESSID`) go through `AddLineToSourceHeader()` in `ProgramStart`; the base `ProgramStart` runs first.
- Technology event rules are bound by event name (`AddPyEvent(rule, "<GetEventName()>")`); keep file name, `GetEventName()`, `RegisterPyTechnologyEvent(...)` and rule calls in sync when renaming an event.
- `Scripts/PlasmaAttributes.csv` documents the attribute table; regenerate it after changing `PlasmaCuttingAttribs.py`.
- Python attribute name, `Settings.xml` name, and NLS key must match in all six language files (en-US, de-DE, fr-FR, it-IT, ja-JP, zh-CN).
- E2 lengths are metres; the DAIHEN output uses millimetres. Technology JSON already carries mm and seconds; operation attributes read in the downloader are SI and must be converted.
- Mark every inferred encoding as unverified in the spec; do not present observed job patterns as controller rules.
- Scripts use 3-space indentation; `Settings.xml` and `.xaml` use CRLF.
