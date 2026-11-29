# Updating the six-slide PowerPoint

Keep the original `presentation.pptx` as the historical November deck. The update source is `update_presentation.mjs`: it imports that deck with the bundled Artifact Tool, preserves its six-slide structure and typography, updates the validation sentence, and replaces the last slide's raster table with a native editable table. Only the last slide contains measured result numbers.

The final table reads `final-summary.json` and the audited first-repeat manifest; it contains no hardcoded FIDs, timings or speedups. Final export requires two completed 5,000-image repeats. `--preview-partial` creates a private preview with an explicit Pending cell, never an invented second result.

Use the Node, package and Python paths returned by the Codex workspace dependency loader. Copy the source to a new private build directory and link that directory's `node_modules` to the bundled Node packages. Set `RUNTIME_NODE` and `RUNTIME_NODE_MODULES` to the bundled executable and package directory so validation subprocesses use the same dependencies. Run from the repository root, setting:

- `JIT_PRESENTATION_BUILD`: the new private build directory.
- `JIT_PRESENTATION_REPORT`: the exported figure/report directory containing `final-summary.json`.
- `JIT_PRESENTATION_STUDY`: the study directory containing `final-1/manifest.json` (the compact archive works too).
- `JIT_PRESENTATIONS_SKILL_DIR`: the bundled Presentations skill directory.
- `JIT_PRESENTATIONS_PYTHON`: the bundled Python executable used by its validators.

The build preserves the reference fonts, Manrope and DM Serif Display. For previews on a machine lacking them, install those same OFL fonts from the official Google Fonts repository and refresh the font cache. The font sources are [Manrope](https://github.com/google/fonts/tree/main/ofl/manrope) and [DM Serif Display](https://github.com/google/fonts/tree/main/ofl/dmserifdisplay). No substitute font is selected.

The imported deck combines fixed line heights with boxes whose rounding differs by fractions of a pixel. Automatic fitting can shrink headings almost to zero in the renderer. The update retains the original font size, disables this automatic shrink, and adds one pixel to the text-box height for rounding. Positions, widths, source graphics and typography stay tied to the source deck.

The builder renders all six slides, exports a private candidate, and runs package integrity, heading/geometry, slide-count, reference-font and native-table checks before writing a separate final file. Inspect every final slide, then copy the validated file unchanged into this directory under its new dated filename. Keep validation reports and partial previews in the private build directory.

The current copy is `presentation-20261129.pptx`, with a matching `presentation-outline-20261129.md`. Its preview images and measured inputs are in `../experiment-artifacts/2026-11-29/`. The build also adds source citations to speaker notes without removing the reference deck's existing content.
