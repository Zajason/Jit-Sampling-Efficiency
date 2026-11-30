# Decision 002 — separate editable metadata and complete-generation recovery

Date: 30 November 2026. Status: accepted. Extends decision 001 without weakening
its requirement for complete artifacts, clean exits and healthy CUDA.

The extension's first 30,000 images completed successfully under frozen source
`35f92e4`. The generation worker exited with return code 0 and subsequent CUDA
qualification was healthy. The controller correctly stopped on an environment
comparison, but the mismatch was a false positive: `pip freeze` dynamically
reported the HEAD of the independently changing editable-install checkout.
All imported execution-source hashes/revision and all other environment fields
were identical. No extension FID had been evaluated before this correction.

Keep every raw dependency inventory. Normalize only the 40-character Git
revision in this repository's exact editable-package line when comparing
dependencies, and require the actual execution-source identity to match
independently. Changes to libraries, evaluator revision, driver, runtime
controls or imported code still block a run. Apply this rule to both study
controllers.

Preserve the stopped attempt unchanged. Explicitly import its fully completed
generation into a new attempt only after auditing all PNGs and receipts,
checking checkpoint/settings/upstream, original clean exit and health, and
matching the complete seven-module generation-code dependency fingerprint.
Controller/analysis-only changes are allowed under this explicit import path;
changes to any generation module reject the import. Require the original and
current dependency/runtime environments to match under the narrow rule above.

Copy the files, keep their original manifests/receipts and execution revision,
and save pinned original failure, worker, qualification and health evidence
separately. New acceptance records explain the corrected comparison and retain
the original false environment-match flag in the evidence. Qualify CUDA again
and run metrics afresh under supervision. Export/resume must verify the import
record and its evidence hashes. This imports complete generation, never
partial image sets or an unsuccessful worker, and does not change scientific
selection, seeds, counts, timing or the target.
