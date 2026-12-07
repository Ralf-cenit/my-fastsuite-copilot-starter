# DAIHEN (OTC) OLP Translators

## Daihen_FD19.py
Base DAIHEN FD19 controller downloader.

## Daihen_FD19_Arc_Welding.py
DAIHEN arc welding plugin — extends the base downloader with arc welding technology events. Reference copy for the plasma cutting variant.

## Daihen_FD19_PlasmaCutting.py
DAIHEN OTC plasma cutting plugin — `ASPLX` / `AEPLX` arc start/end, optional `ST` / `ET` tracking cycle. See `docs/ctrl-specific/DAIHEN/spec/plasma-cutting.md`.

## Daihen_FD19_Arc_Classes.py
Shared data classes used by the base, arc welding and plasma cutting downloaders.

## Daihen_FD19_ul.py
DAIHEN FD19 **uploader** — imports DAIHEN robot programs back into E2.

## Dependencies
- ArcWeldingTechnology — project copy in `Technologies/ArcWeldingTechnology/DAIHEN/` (`FD/FD19PLASMACUTTING/` for plasma cutting, `Standard/` original), community reference in `community/Technologies/ArcWeldingTechnology/DAIHEN/`
- Rules and evidence: `skills/downloader/references/daihen.md`, `.github/instructions/Daihen_PlasmaCutting.instructions.md`
