# Extension presentation build

`update_extension_presentation.mjs` imports the validated earlier six-slide
PowerPoint and produces a separate extension deck. It requires the bundled
`@oai/artifact-tool` runtime, the existing Manrope and DM Serif Display fonts,
and a complete archive from `scripts/export_extension.py`. It does not accept
partial studies or substitute invented measurements.

Copy the script into a new private build directory with `node_modules` linked
to the bundled workspace Node packages. Set `JIT_PROJECT_ROOT` to the project,
`JIT_EXTENSION_REPORT` to the completed extension archive,
`JIT_PRESENTATION_BUILD` to that build directory,
`JIT_PRESENTATIONS_SKILL_DIR` to the bundled Presentations skill directory and
`JIT_PRESENTATIONS_PYTHON` to the bundled Python. Run with the bundled Node.
The finalizer writes `output/presentation-extension.pptx` under the private
build directory and keeps its validation receipt outside `output/`. The builder
then freshly imports that exact final file without changes and renders all six
slides into `final-preview/` for delivery QA.

Before publishing, inspect every rendered slide, freshly import/render the
final PPTX, compare all native table values with `extension-summary.json`, and
check the guidance ratios in the text against the corresponding measured
rows. Copy the validated final file without modifications to a new filename
beside the original decks. Keep the original presentations unchanged.

Slides 1–3 retain the question, literature and numerical-method explanations.
Slides 4–5 explain the original controlled study and the predeclared extension.
Only slide 6 reports numerical outcomes: primary means and descriptive sample
SD across three 10,000-image repeats, plus exploratory guidance ratios. The
full per-repeat data remain in the linked evidence archive. Mean paired FID
ratios are distinct from a ratio of means. Neither summary establishes a
population-level quality guarantee.

An early native-table API check found that imported cell text has no readable
`style` object to mutate through `style.fontSize`. The builder uses the
documented complete `text.style = {...}` setter after replacing each cell's
value. The setter probe and Node syntax check pass. This check changes no
sampling code or data and does not substitute for final visual inspection.

The five methodology/literature slides have a separate private layout preview
using the exact presentation builder's method edits. This preview renders no
extension result slide and creates no deliverable PPTX. The changed design and
evaluation slides were visually inspected. The original falsifiable H2 sentence and its bold-label/regular-body emphasis
remain intact; the negative grid-validation finding appears on the results slide.

The results slide also reads the checksum-verified original 5,000-image summary
to show its target-pass count separately from the three 10,000-image outcomes.
Those earlier measurements never enter extension means or SD. Speaker notes
explain that both sample count and noise cohort differ, so these outcomes do
not isolate a causal effect of sample count.

## Validated delivery — 30 November 2026

The delivered copy is `presentation-extension-20261130.pptx`, SHA-256
`59214993344128570a5e7486d16a742b684003f792dabb38cf64df6c8eb47480`.
The measured input is `../experiment-artifacts/extension-20261130-complete/`;
its complete archive contains all five stages and no pending FID. Rendering
and package/geometry/reference-font/native-table/import checks passed in the
isolated private build. Every fresh final-file render was visually inspected.
A separate Python OOXML check compared all 24 native table cells, both guidance
ratios, primary target counts and retained hypotheses/negative result against
the audited inputs. This does not claim validation in desktop PowerPoint.

The exact validated final file was copied unchanged. The six fresh renders,
a matching PPTX copy and a source/measurement/builder manifest are separately
archived under `../experiment-artifacts/presentation-extension-20261130/`.
Private QA receipts stay outside the delivery directory. Original decks and
the completed measured-data archive remain unchanged.

Mean table values summarize the three primary repeat medians/FIDs, not a
pooled 30,000-image FID. The visible primary counts are AB2 2/3 and Euler 0/3
at CFG 3. Both AB2 guidance checks pass, while Euler also passes at CFG 5; the
full condition-level data are in the results report. Guidance remains a
single-repeat exploratory check.
