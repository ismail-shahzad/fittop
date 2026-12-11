# Contributing to fittop

Thanks for helping. fittop is small on purpose, and these notes are about keeping it that way.

## Principles

1. **Read-only by default.** The monitors never change the system. Anything that changes something belongs in `fittop-guard`, behind a typed confirmation, and refuses risky targets.
2. **Cheap to run.** The monitor must not compete with the model it's watching. Read `/proc` and `/sys` directly, don't launch other programs on every refresh, and add no background services. Budget for the GUI: about 120 MB of RAM and under 1% of one core.
3. **No new dependencies.** bash and procps for `fittop`, the Python standard library for `fittop-guard`, and the distribution's own GTK bindings for `fittop-gui`. No pip packages at runtime.
4. **One file per tool.** Each tool should stay readable top to bottom in one sitting, so people can review it before running it with sudo.

## Running the checks

```sh
sudo apt install shellcheck python3-gi python3-gi-cairo gir1.2-gtk-4.0
pipx install ruff          # or: pip install --user ruff

shellcheck fittop install.sh
ruff check && ruff format --check
python3 -m unittest discover -s tests -v
```

CI runs the same commands on every push and pull request.

To try the GUI with fake GPU numbers, for example on a machine without an AMD GPU:
```sh
mkdir -p /tmp/fakegpu
echo 63 > /tmp/fakegpu/gpu_busy_percent
echo $((12*1024**3)) > /tmp/fakegpu/mem_info_gtt_used
echo $((15*1024**3)) > /tmp/fakegpu/mem_info_gtt_total
FITTOP_GPU_DIR=/tmp/fakegpu ./fittop-gui
```

## Good first contributions

- GPU stats for Intel (i915/xe) or NVIDIA (without adding a dependency)
- Support for journald-only systems (Fedora, Arch) in the syslog checks
- More model servers in the default `FITTOP_PROCESS` pattern (vLLM, koboldcpp, …)
- Better screenshots from real hardware

## Pull requests

- Keep each PR to one topic, and explain *why* as well as what.
- Say what hardware and distribution you tested on. Many bugs here are hardware-specific.
- Add or update a test in `tests/` when you change `fittop-guard`.
- Update the README if behaviour or flags change, and add a line to `CHANGELOG.md`.

## AI-assisted contributions

This project was built with AI assistants, and AI-assisted contributions are welcome on the same terms as any other:

- **Say so in the PR description** (for example, "drafted with Copilot/ChatGPT/Claude, reviewed and tested by me").
- **You are the author.** You must understand every line you submit and be able to explain it in review.
- **Test it on a real machine**, not only in CI, especially anything that runs with sudo or stops processes.
- Don't submit large generated rewrites. Small, reviewable changes get merged; walls of generated code don't.

## Reporting bugs

Open an issue using the bug template, and include the output of `fittop-guard --report` and your CPU/GPU model. For security problems, follow [SECURITY.md](SECURITY.md) instead of opening a public issue.

By participating you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).
