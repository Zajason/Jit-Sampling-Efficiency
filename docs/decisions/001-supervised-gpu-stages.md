# Decision 001 — supervise GPU stages independently

Date: 29 November 2026. Status: accepted.

The previous screen and validation saved complete outputs, but CUDA processes then remained in uninterruptible NVIDIA UVM waits. File completion alone is insufficient to launch the next stage safely.

Use one subprocess per GPU generation, metric and health stage. Store separate artifact, worker-exit and post-stage health states. Bound both work and shutdown time; terminate a timed-out process group with bounded waits, preserve its files and stop the study. Do not reset the desktop GPU or reboot automatically. Use zero DataLoader workers for FID while retaining CUDA feature extraction, avoiding nested worker shutdown as an additional variable.

Reuse only audited complete stages under the same implementation/environment identity. Import the historical frozen selection into a new attempt after auditing its source checkpoint, upstream files, metrics and image sets. Do not rerun selection on final seeds.

Tradeoff: repeated process/model setup adds wall-clock overhead. Setup, health probes and shutdown are excluded from sampler timing and cannot be counted as acceleration. Clean exits on smoke tests reduce risk but do not guarantee a long run will exit cleanly.
