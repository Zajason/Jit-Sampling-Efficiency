# Execution environments

`2026-11-29.json` records the observed CUDA environment qualified before the new final study, including Python, installed packages, driver, GPU, checkpoint digest and source hashes. It is an evidence snapshot, not a universal installation recipe. In particular, install a PyTorch CUDA build compatible with the target GPU before project extras.

The dependency check, pretrained sampler parity and GPU feature-extraction probes all passed in that environment. Historical results retain their original environments in their manifests. A change of driver, package versions, implementation or checkpoint requires a new study attempt; do not silently combine environments under one run identity.
