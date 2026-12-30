# Changelog

## Unreleased

- `fittop-guard --watch` now counts the first complete syslog line in each sample, including when only one line arrived.

## 0.1.0 (2026-12-12)

First public release.

- `fittop`: live terminal view of available RAM, swap, model-server memory, GPU shared memory (amdgpu), disk reads, free disk space and syslog growth, with a fit verdict.
- `fittop-gui`: the same in a small GTK 4/3 window with 4-minute graphs. Uses about 100 MB of RAM and under 0.5% CPU, and draws with the CPU so the GPU is left to the model.
- `fittop-guard`: one-off report, CPU measured now rather than averaged since start, syslog-flood detection that names the busiest sources, `--stop PID` and `--clear-log PATH` with typed confirmation.
- Model-server detection covers LM Studio, llama-server and Ollama, and can be changed with `FITTOP_PROCESS`.
