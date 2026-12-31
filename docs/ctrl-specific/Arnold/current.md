# Arnold Current Changes

## 2026-12-31

- `Arnold5X`: REGSHAPE event blocks are now framed by `; REGSHAPE :<event-name>` on both start and end (was `; START OF :` / `; END OF :`), synced from the source repository.

## 2026-11-22

- Imported `Arnold2D`, `Arnold2DS`, `Arnold5X` downloaders and `Arnold5X_ul` uploader into `OLPTranslators/Arnold/`.
- Translator rules moved to `.github/instructions/Arnold*.instructions.md`; uploader parsing notes to `spec/Arnold5X_Uploader.txt`.
- Uploader tests moved to `OLPTranslators/Arnold/tests/` with the `PRG001.iso` fixture under `tests/fixtures/`.
