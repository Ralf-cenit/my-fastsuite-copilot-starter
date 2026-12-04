# DAIHEN Current Changes

## 2026-12-04

- Downloader: `SETPROCESSID <n>` is written after the header (`ProgramStart`, via the source header); `n` is the program attribute `OTC_POWER_SOURCE_NUMBER`.
- Technology: new plasma lead-in/lead-out events (`Single-point`, `Straight-perpendicular`, `Straight-tangential`, `Tangent-arc`, `Line-plus-arc`) with shared modules `PlasmaLeadInStrategies.py`, `PlasmaP2Accuracy.py`, `StraightPerpendicularSpeedUI.py`. `Single-point.py` was renamed to `Single-point-retract.py` (event name `Single-point-retract`).
- `StitchWeldingWorkMethod.PostWmInitRules` registers the events with `AddPyEvent(rule, eventName)` instead of `AddPyEventByUUID`.
- Removed the `PlasmaTrackingEvents` import and `AddTracking(...)` calls from all lead-in/lead-out scripts (the module does not exist). `StitchWeldingWorkMethod.py` still registers `ST.py` and `ET.py`, which do not exist either.
- `PlasmaCuttingAttribs.py`: no attribute is read-only any more; the optional 8th table item (`True` = read-only) is still supported by `CreatePlasmaAttributes`.
- New `Scripts/PlasmaAttributes.csv`: list of all `OTC_AS_*`, `OTC_ST_*`, `OTC_ET_*` attributes (name, type, default, vmin, vmax, step, literals). Documentation only.
- Language files: added `OTC_WELD_PRGNR` and `OTC_WELD_OFF_PRGNR` (copies of the `_DEF` texts). The NLS keys of the removed workmethods are still there.

## 2026-12-03 (cleanup)

- Plasma technology no longer loads the workmethods `TouchSensAutomatic`, `SeamSearching` and `SeamFinding`. Removed from `Technologies/.../PLASMACUTTING/Scripts/`: `SeamFindingWorkMethod.py`, `SeamFindingEvent.py`, `SeamFindingRefEvent.py`, `SeamFindingScanEvent.py`, `SeamFindingApproach.py`, `SeamFindingRetract.py`, `SeamSearchEvent.py`, the `TS_AUTO_*` attributes and `UpdateAutoDefault` in `TouchSensingWorkMethod.py`, and the related constants and branches in `ArcWeldingTechnology.py`, `RuleAfterRetract.py`, `SeamTrackingLeadInEvent.py`, `ArcOnEvent.py`.
- Downloader: removed `WM_NAME_SEAM`, `WM_NAME_SEAM_FIND`, the `SeamFinding*` state, `OutputSeamFindingEvent`, the `SeamFindingScanEvent` handler, and the SF3 offset activation after ArcOn that depended on a seam finding operation.
- Behavior change: the ZJ store number of the tracking ZJ cycle is now the operation attribute `LaserZjStoreNumber`; it was the seam finding counter (`LaserZjGAP - 1` without seam finding operations).
- `Settings.xml`: removed the tabs `SeamSearchWorkMethod` and `SeamFindingWorkMethod` and the container `TouchAutoOffsets` (`TS_AUTO_*`).
- Still open: the matching NLS keys in the language files (intentionally not changed yet).

## 2026-12-03

- Created the OTC plasma cutting variant as a copy of the Arc Welding downloader/technology: `OLPTranslators/DAIHEN/Daihen_FD19_PlasmaCutting.py` and `Technologies/ArcWeldingTechnology/DAIHEN/FD/PLASMACUTTING/` (`Standard/` kept as the unmodified original).
- Removed the welding-specific dataclass fields and attributes from the plasma copies; ArcOn values now come from the typed `OTC_AS_*` event attributes via `OTC_ARCON_JSON`.
- Technology: `OTC_AS_*` (ASPLX/AEPLX), `OTC_ST_*` / `OTC_ET_*` tracking `_DEF` attributes, shared table module `PlasmaCuttingAttribs.py`, containers `ASCuttingStart`, `ASCuttingEnd`, `STStartTracking`, `ETEndTracking` in `Settings.xml`, NLS keys in all six languages.
- Downloader: `OutputWBPLOn` / `OutputWBPLOff` renamed to `OutputASPLX` / `OutputAEPLX`; both build fixed-length argument lists (37 / 17) and fill mapped parameters when the program number is 0.
- Downloader: ST is written directly after ASPLX and ET directly before AEPLX when `OTC_ST_ST_ON` is true (`OutputST`, `OutputET`, `ReadTrackingParameters`).
- Uploader `Daihen_FD19_ul.py`: ArcOn attributes read from the NC parameter string; `OTC_MY_TEST_STRING` is a test attribute.
- Details and open points: `spec/plasma-cutting.md`.

## Not done / next

- Nothing has been run in E2; verify against a tree dump and the exported jobs 7000-7046.
- Uploader support for `ST`, `ET`, and the mapped ASPLX/AEPLX parameters.
- `Daihen_FD19_Arc_Classes.py` still contains the old welding dataclass fields.
- Golden files for plasma programs do not exist yet.
