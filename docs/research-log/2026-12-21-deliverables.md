# Research deliverables — 21 December 2026

The user explicitly requested updating the paper, PowerPoint, poster and repository
after confirming H2 was complete. This extends the earlier report/archive-only
scope; it does not authorize or require new GPU experiments.

Started from clean `main` at `a614474`. Branch:
`codex/update-research-deliverables-20261221`. The latest user-authored 20-slide
project deck and seven-slide short deck are both updated. The dated historical
decks and all measured-data archives are preserved.

The paper adds the AB2h/DPM++ method definitions, predeclared follow-up design,
all 22 new rows and two verified figures. The poster retains its A0 landscape
layout and separates November repeats from December outcomes. Both decks
retain their original slide counts, design and editable tables. The completed
negative H2 result replaces pending-work wording. The DPM++ adaptation's end-region
ODE and single-cohort limitations remain explicit. No finalist is reselected.

The earlier unsupported claim that small-sample FID necessarily pushes every
ratio toward one is corrected: bias is model-dependent, and count and seeds both
change across the earlier cohorts. Related-work framing now describes this
specific DPM++ adaptation rather than assuming generic transfer of literature
results. Primary sources checked: arXiv:2211.01095, arXiv:2511.13720,
arXiv:2604.04646v2 Table 1 and arXiv:1911.07023.

The figure/table builder verifies all 99 December payload hashes before reading
results. PDF text checks find each of the 22 expected numeric rows. The new
native slide matrices match archive-derived values. Retained historical tables
and all original LPIPS chart cells/formulas remain unchanged; only its embedded
workbook font is normalized to the deck's Arial. The chart remains editable.
Disposable-table edit/reopen checks and fresh final-file renders cover the saved
PowerPoints. The companion PDFs use headless LibreOffice. This is not a claim
of desktop Microsoft PowerPoint validation.

The unit suite ran 86 tests in 9.709 s, OK with one opt-in GPU test skipped.
The 20 December pretrained qualification and complete GPU study remain the real
checkpoint evidence. No mock/analytic number becomes an image-generation result.
Build details and tool limitations are in `docs/deliverables-build.md`; output
hashes and source identities are in `docs/deliverables-manifest-20261221.json`.

Commits are separated into paper/figures, poster, PowerPoints and repository
index/provenance notes, followed by a normal merge after branch CI. Earlier
experiment commits remain intact. No execution behavior changes in this update.

## Batch history

- `8869c03`: paper, verified December figures/tables and rebuilt PDF.
- `2aa9e8a`: poster source and rebuilt A0 PDF.
- `91f6483`: both current editable decks, PDF companions, previews and builders.
- Final repository batch: current-deliverable links, build instructions, hash
  manifest, test log and this research note.

All 796 archived payload hashes and eight official file hashes were reverified.
Protected experiment, protocol/config and historical-deck paths have no diff
from `a614474`. All 27 final deck renders match the inspected revision pixel
for pixel. Both PDF companions retain the new FID values and expected page
counts. Seven full-deck and five short-deck native tables passed disposable
first/last-cell edits, save and reopen checks.
