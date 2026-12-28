# DAIHEN OTC plasma cutting: technology and downloader spec

Status: implemented, not yet validated in E2 (static checks only).

## Scope and sources

| Item | Location |
|---|---|
| Downloader | `OLPTranslators/DAIHEN/Daihen_FD19_PlasmaCutting.py` (class `Daihen_FD19_PlasmaCutting(Daihen_FD19)`) |
| Uploader (Arc Welding ArcOn attributes) | `OLPTranslators/DAIHEN/Daihen_FD19_ul.py` |
| Technology | `Technologies/ArcWeldingTechnology/DAIHEN/FD/FD19PLASMACUTTING/` (`Standard/` is the untouched original) |
| Attribute table | `.../FD19PLASMACUTTING/Scripts/PlasmaCuttingAttribs.py` |
| Attribute list (documentation only) | `.../FD19PLASMACUTTING/Scripts/PlasmaAttributes.csv`, generated from the table, read by no script |
| Lead-in/lead-out events | `.../FD19PLASMACUTTING/Scripts/*-approach.py`, `*-retract.py`, `PlasmaLeadInStrategies.py`, `PlasmaP2Accuracy.py`, `StraightPerpendicularSpeedUI.py`; registered in `StitchWeldingWorkMethod.py` by event name (`AddPyEvent`) |
| Parameter evidence (outside the repo, read-only) | `C:\Store\FASTSuiteE2\Tech-Packages\Daihen_OTC_PlasmaCutting\Manual\` |

Manual files used: `Sources/Original_jobs/ASCII_Plasma_Parameter_Map.md` (raw ASCII layout, jobs 7000-7040), `Code/map-data.json`, `Code/process.js`, `Documentation/reference/ST_ASCII_Reference.png`, `ET_ASCII_Reference.png`, exported jobs `Sources/**/NV8L-02-A.70xx`. The manual describes observed serialization only; it is not a validated machine specification.

Workmethods in use: `StitchWeldingWorkMethod`, `ContourPointWorkMethod`, `TouchSensingWorkMethod` (`TouchSensByPoint`) and the `SeamTracking` calibration method. `TouchSensAutomatic`, `SeamSearching` and `SeamFinding` are not loaded.

## Data flow

1. Technology creates `OTC_AS_*` plus `OTC_WELD_PRGNR_DEF` / `OTC_WELD_OFF_PRGNR_DEF` and the `OTC_ST_*_DEF` / `OTC_ET_*_DEF` attributes (`ArcWeldingTechnology.py`, `_DEF` suffix, NLS key = name without suffix).
2. `ArcOnEvent.PostProcessAttributes` copies the `_DEF` values into the event (`CopyPlasmaDefaults`, automatically created events only) and writes all event values as JSON into `OTC_ARCON_JSON` (lengths in mm, times in s, enums as literal text, bools as JSON bool, ints as strings).
3. Downloader `OutputArcOnEvent` loads the JSON into `self.ArcOnInfo` via `setattr` and calls `OutputASPLX`, then `OutputST`. `OutputArcOffEvent` calls `OutputET`, then `OutputAEPLX`.
4. ST/ET parameters are not event attributes: `OperationStart` calls `ReadTrackingParameters`, which reads the operation's `_DEF` attributes (bubble-up) and builds `self.stArgs` when `OTC_ST_ST_ON` is true and `self.etArgs` when `OTC_ET_ET_OFF` is true (independent switches).

Visibility: mapped `OTC_AS_*` attributes are visible only when `OTC_WELD_PRGNR` = 0; the `OTC_ST_*_DEF` attributes only when `OTC_ST_ST_ON` is true, the `OTC_ET_*_DEF` attributes only when `OTC_ET_ET_OFF` is true. Within ST/ET (technology `_DEF` and `STEvent`/`ETEvent`), only `*_CONDITION_FILE_NO` stays visible when it is > 0; all other `OTC_ST_*` / `OTC_ET_*` attributes are visible only when it is 0 (`SetTrackingVisibility`). Both switches sit in the group `Tracking` of the container `Process` (NLS texts "ST" / "ET").

The events `STEvent` (after Arc On, all approach events) and `ETEvent` (before Arc Off, all retract events) show the `OTC_ST_*` / `OTC_ET_*` attributes on the event, initialised from the `_DEF` values. The approach/retract events mark the events they insert with the hidden flag `OTC_EVENT_AUTO`; the downloader ignores those (ST/ET come from `OutputST` / `OutputET`). A manually inserted `STEvent` / `ETEvent` (flag false) is output at its position by `HandleEvent`, with the values of the event attributes (`OutputManualSTEvent` / `OutputManualETEvent`).

## Output order

```text
SETPROCESSID n  (after the header, once per program; n = program attribute OTC_POWER_SOURCE_NUMBER)
ASPLX ...      (always)
ST ...         (only if OTC_ST_ST_ON)  directly after ASPLX
   ... motions ...
ET ...         (only if OTC_ET_ET_OFF) directly before AEPLX
AEPLX ...      (always)
```

Command names `ASPLX` / `AEPLX` come from `OTC_ARC_ON_CODE` / `OTC_ARC_OFF_CODE` (`TechTabs/CellDefaults.csv`).

## Argument layout

Positions are 1-based; the code uses list index = position - 1. Unlisted positions are written as `0` (base job value).

### ASPLX (37 arguments)

`OTC_WELD_PRGNR` > 0: `[1]=PowerSourceNumber, [2]=OTC_WELD_PRGNR, [3]=2`, rest 0. With 0, the following positions are filled:

| Pos | Source | Encoding |
|---:|---|---|
| 7 | `OTC_AS_PROCESSID` | direct |
| 8 | operation `Speed` | m/s x 60000 = mm/min (assumption) |
| 9 | `OTC_AS_THICKNESS` | mm |
| 11, 12, 16 | `OTC_AS_PLASMA_FLOW`, `_SHIELD_FLOW`, `_PIERCE_FLOW` | negative (see open points) |
| 17 | `OTC_AS_PIERCE_DELAY` | seconds x 10 |
| 18 | `OTC_AS_CREATE_START_MOVE` | Enabled 1 |
| 19 | `OTC_AS_PIERCE_TYPE` | Stationary 0, Edge -1 |
| 20, 21, 22 | `OTC_AS_CUTTING_HEIGHT`, `_IGNITION_HEIGHT`, `_PIERCE_HEIGHT` | mm, negative (see open points) |
| 23 | `OTC_AS_PIERCING_SPEED` | direct |
| 24, 25 | `OTC_AS_DELAY_IGNITION`, `_DELAY_MOVING` | seconds |
| 26 | `OTC_AS_MATERIAL` | Mild Steel 0, Aluminium 1, Stainless 2 |
| 27 | `OTC_AS_CUT_TYPE` | Cutting 0, Underwater 1, Marking 2 |
| 28, 29 | `OTC_AS_TORCH_PROTECTION`, `_RMPDWN_ERR_PROTECT` | Enabled 0, Disabled 1 |
| 30 | `OTC_AS_PROCESSID_SETTING_WAIT` | seconds |

### AEPLX (17 arguments)

`[1]=PowerSourceNumber, [2]=OTC_WELD_OFF_PRGNR, [3]=1`, rest 0. With `OTC_WELD_OFF_PRGNR` = 0: `[14]=OTC_AS_ARC_END_ADVANCE_TIME` (seconds).

### ST (43 arguments)

| Pos | Source (`OTC_ST_..._DEF`) | Encoding |
|---:|---|---|
| 1, 2 | `sf1P00SensorNumber`, `sf1P01MechanismNumber` | direct |
| 3, 4, 5 | `CONDITION_FILE_NO`, `SAMPLE_DATA_NO`, `TRACKING_SENSITIVITY_HORIZONTAL` | direct |
| 6 | `TRACKING_SENSITIVITY_VERT` | x 100 |
| 7, 8 | `OFFSET_HORIZONTAL`, `OFFSET` | mm |
| 9 | `TRACKING_COORDINATES` | Work 0, Torch 1 |
| 10 | `TRACK_DEVIATION_RANGE` | mm |
| 11, 12, 13 | `CENTER_INVALID_SECTION`, `TRACKING_KIND` (index), `WIRE_FEED_STABLE_SURVEILLANCE_VALUE` | direct |
| 14 | `ARC_STANDARD_VOLTAGE` | value - 123.0 (`ST_REFERENCE_VOLTAGE`) |
| 15 | `BASE_VOLTAGE` | direct |
| 16, 17, 18, 19, 20 | `..._INTEGRATION_TIME_HORIZONTAL`, `..._INTEG_TIME`, `EFFECT_VOLTAGE_LOW`, `_HEIGHT`, `CURRENT_RESPONSE` | direct |
| 21 | `TRACKING_ON_OFF` | ON 0, OFF 1 |
| 22 | `ST_COMMAND_VERSION` | direct (4) |
| 23-25 | `EFFECTIVE_VOLTAGE_RANGE_TRK_SECT_MODE`, `TRK_SECT_LOWER_LIMIT`, `_UPPER_LIMIT` | mode 0 Disabled / 1 Value (V x 10) / 2 Ratio (%) |
| 26-28 | `EFFECTIVE_VOLTAGE_RANGE_ADJ_SECT_MODE`, `ADJ_SECT_LOWER_LIMIT`, `_UPPER_LIMIT` | same as 23-25 |
| 32 | `TRACKING_DIRECTION_PLANE` | index: Torch 0, Robot XY 1, YZ 2, ZX 3, User XY 4 |
| 33 | `USER_COORDINATE_NUMBER` | direct |

### ET (10 arguments)

| Pos | Source (`OTC_ET_..._DEF`) | Encoding |
|---:|---|---|
| 1, 2 | `sf1P01MechanismNumber`, `sf1P00SensorNumber` | direct (mechanism first) |
| 3, 4 | `CONDITION_FILE_NO`, `STORE_NO` | direct |
| 5 | `ENDPOINT_DETECTION` | Enabled 1 |
| 6, 7 | `ENDPOINT_OFFSET`, `ENDPOINT_DETECTION_RANGE` | mm |
| 8 | `STORE_COORDINATES` | Machine 1, Tool 2 |
| 9 | `BASEMENT_OF_STORE` | Tracking Only 0, Teaching Point 1 |
| 10 | `KEEP_COMPENSATION` | Enabled 1 |

## Implementation rules

- Build argument lists as `["0"] * N` and assign by index; never write long literal zero strings.
- Format numbers with `formatPlasma()` (no trailing zeros, max 3 decimals, `-0` becomes `0`).
- `ArcOnInfo` (`Daihen_FD19_Arc_Classes.py`) does not declare the `OTC_AS_*` fields; they exist at runtime through `setattr`. Pylance reports them as unknown attributes.
- `PLASMA_MANUAL_NEGATIVE` switches the negative-value encoding of ASPLX [11], [12], [16], [20], [21], [22] off.

## Open points (unverified)

1. ASPLX [1] meaning as PowerSourceNumber; [3] constant 2; positions [4]-[6], [13]-[15], [31]-[37] unmapped.
2. ASPLX [8] cutting speed has no attribute; operation speed and unit are an assumption.
3. ASPLX [10] current has no attribute (written as 0).
4. Negative sign = manual override is inferred from jobs 7005-7008, 7014-7016; not proven.
5. ASPLX [17] x 10 scaling, [19] Edge = -1, [26]/[27] enum codes are observed only (jobs 7009, 7013, 7041-7044).
6. `OTC_AS_MOVE_COND_NO` has no argument position and is not output.
7. AEPLX: only [14] is mapped; [2]/[3] for `OTC_WELD_OFF_PRGNR` = 0 are assumed (0 / 1).
8. ST [1]/[2] and ET [1]/[2] use the touch-sense sensor/mechanism numbers (default 1/1); the manual lists sensor first for ST, mechanism first for ET.
9. ST [14] reference voltage 123 V is derived from one test (job 7023).
10. ST [24]/[25] and [27]/[28]: lower limit as first field, upper limit as second field is confirmed by the note in `map-data.json` ("Lower/upper order is confirmed by the manual figures"); the exact bound semantics when disabled are still open.
11. ST plane codes 5 and 6 (User YZ/ZX) are untested; the attribute offers only five literals.
12. ET [5]-[7] (endpoint detection) are untested in the manual.
13. ST/ET values are read per operation, not per event; the `_DEF` attributes have no event copy.
14. `SETPROCESSID` is not mapped in the manual (always `1` in the samples); the value is the program-level `OTC_POWER_SOURCE_NUMBER`, read in `ProgramStart`.
