# Research deliverables updated 21 December 2026

The current paper, A0 landscape poster and both current PowerPoints incorporate
the complete December follow-up. The full deck retains 20 slides; the shorter
deck retains seven and places its numerical findings on slide 6. Dated decks
under `docs/jit-sampling-efficiency/` remain historical inputs.

The paper reports every one of the 22 new configuration/cohort measurements.
The poster and decks emphasize the main DPM++ comparison and the completed H2
study. They retain the earlier five-repeat evidence separately. The follow-up
has one noise repeat per stage, no repeat SD/CI and no new finalist selection.
The DPM++ endpoint/ODE difference and remaining schedule comparison limits are
explicit. The 0.1/0.2 margins are operational rules, not equivalence tests.

## Data and figures

The input is `docs/experiment-artifacts/followup-20261220-complete/`.
`docs/paper/make_followup_figures.py` checks all 99 archive payload hashes,
requires all 106,000 images / 22 rows, and generates the two new figures and
`figures/followup-tables.tex`. It does not generate samples or estimate FID.

```bash
.venv/bin/python docs/paper/make_followup_figures.py
```

The original three figures still come from `docs/paper/make_figures.py` and
their November archives. They are unchanged in this update.

## Paper and poster

Compile the editable TeX sources with a TeX installation containing IEEEtran,
TikZ/tikzposter, booktabs, balance and the standard Times/Helvetica fonts. This
update used bundled Tectonic 0.17.0, which fetches/cache-loads those dependencies.
T1 font encoding preserves the paper's Times family and bold text with Tectonic.
Build into private directories, render with Poppler and copy only reviewed PDFs
back to their stable repository paths. The paper has eight pages; the poster
is one A0 landscape page. Ordinary underfull-box warnings remain. Tikzposter's
Filled title-style initialization produces nonprinting nullfont warnings with
Tectonic; the rendered poster has no missing audience text or clipped blocks.

```bash
tectonic docs/paper/jit-sampling-efficiency-paper.tex --outdir /tmp/jit-paper --keep-logs
tectonic docs/poster/jit-sampling-efficiency-poster.tex --outdir /tmp/jit-poster --keep-logs
```

Create the output directories first. The original source also supports a
standard `pdflatex` build (run twice).

## PowerPoint reproduction

Use the bundled Node/Artifact Tool and Python paths from workspace dependency
loading. Set `RUNTIME_NODE`, `RUNTIME_NODE_MODULES`, `RUNTIME_PYTHON`,
`JIT_PRESENTATIONS_PYTHON` and `JIT_PRESENTATIONS_SKILL_DIR`. The last path is
the Presentations skill directory. Use a new private `JIT_DELIVERABLE_BUILD`;
link its `node_modules` to `RUNTIME_NODE_MODULES` and copy
`docs/presentation/update_followup_presentations.mjs` into it before running.
Set `JIT_PROJECT_ROOT` to this repository.

Edits start from the original user decks at commit `a614474`, not an already
updated deck. Extract those two files into a separate source root, preserving
their relative paths, and set `JIT_PRESENTATION_SOURCE_ROOT` to that directory:

```bash
git show 'a614474:docs/presentation/jit-sampling-efficiency-presentation.pptx' > "$SOURCES/docs/presentation/jit-sampling-efficiency-presentation.pptx"
git show 'a614474:docs/Accelerating JiT Sampling.pptx' > "$SOURCES/docs/Accelerating JiT Sampling.pptx"
"$RUNTIME_NODE" --check "$JIT_DELIVERABLE_BUILD/update_followup_presentations.mjs"
"$RUNTIME_NODE" "$JIT_DELIVERABLE_BUILD/update_followup_presentations.mjs"
```

Create the source subdirectories first. The builder checks the data receipt,
imports the originals, edits native tables/text, finalizes both candidates and
freshly imports/renders the exact saved outputs. Validation receipts stay in the
private build directory. It preserves the original LPIPS chart and all its data;
`normalize_chart_workbook_fonts.py` changes only its retained workbook font from
Geneva to Arial, while asserting all worksheet/formula payloads remain byte-identical.
No workbook values are replaced or inferred.

Convert the final PPTX files to PDF with headless LibreOffice, using a private
profile. Re-render and inspect those PDFs too. Copy reviewed `full.pptx/.pdf` to
`docs/presentation/jit-sampling-efficiency-presentation.*`; copy the short versions
to `docs/Accelerating JiT Sampling.pptx/.pdf`. Desktop Microsoft PowerPoint was
not available for this build; Artifact Tool and headless LibreOffice supplied
import/render checks. The editable table checks include modifying first/last
cells in disposable copies, saving and reopening them.

## Publication checks

The saved slide tables were compared with the full-precision archive, retained
historical tables/chart values were checked against the originals, and all 22
new numeric rows were checked in extracted paper PDF text. Paper pages, poster,
all final slides and companion PDFs were rendered for visual inspection.
The repository unit suite ran 86 tests in 9.709 seconds: OK, one opt-in GPU test
skipped for this documentation run. The earlier real-checkpoint qualification
and 106,000-image evidence remain unchanged.

Separate commits cover paper/verified figures, poster, PowerPoints and repository
index/build/provenance notes. `deliverables-manifest-20261221.json` records final
file hashes and measured-source provenance. No sampler, protocol, configuration,
checkpoint, official vendor file or experiment archive is modified.

## Correction, 24 December 2026

Slide 7 of the full deck gave 1.34–1.40 ms per pass per image, the range of the
2,000-image screen only. It now gives 1.29–1.46, the range over all archived
runs. The PowerPoint, PDF page 7, its preview tile and the builder changed; the
paper and poster quote the screen range for the screen and are unchanged.
