# fittop

**Does your local LLM fit?** A tiny, read-only monitor for running local models (LM Studio, llama.cpp, Ollama) on Linux laptops where the GPU shares system RAM. It also includes a guard for the runaway syslog floods that silently fill your disk.

<p align="center"><img src="docs/screenshot.png" alt="fittop-gui window showing CPU, RAM, model server, GPU and disk graphs" width="420"><br><sub>fittop-gui (example data)</sub></p>

Three small tools with no daemon and nothing to configure:

| Tool | What it is | Changes anything? |
|---|---|---|
| `fittop` | Live terminal view (bash) | No, read-only |
| `fittop-gui` | Small graph window (Python + GTK) | No, read-only |
| `fittop-guard` | Report, syslog-flood finder and two repair actions (Python) | Only after you type `yes` |

## When this is useful

- **Your GPU shares system RAM.** Examples are AMD Ryzen AI laptops (Radeon 780M/880M/890M) and other APUs. The model, the KV cache, your browser and the GPU all compete for the same RAM, so ordinary monitors don't tell you whether the model fits.
- **htop says you have plenty of free RAM, but generation crawls.** Model servers memory-map the model file, and Linux counts those pages as "cache", not "used". fittop shows what matters instead: available RAM, swap, disk reads and how much of the model is actually resident. If disk reads stay high while the model runs, the model doesn't fit.
- **You're tuning a model on a tight machine:** choosing a quant, context length or GPU offload. You can watch the effect live, including whether the built-in GPU is actually busy and how much shared memory it holds.
- **Your disk fills up overnight.** A crashing helper process can write gigabytes to `/var/log/syslog`. `fittop-guard --watch` names the process responsible, and `--stop` / `--clear-log` fix it after you confirm.

## When it isn't the right tool

- **A dedicated NVIDIA GPU:** use `nvtop` or `nvidia-smi`. fittop reads AMD's `amdgpu` GPU stats. On other GPUs the GPU rows are simply hidden.
- **Per-request tokens/s, prompt stats or multiple servers:** use a monitor that talks to the model server's API. fittop only looks at the operating system.
- **Non-Linux systems:** fittop reads Linux's `/proc` and `/sys`.

## Install

Requirements: Linux, bash, `procps` (`vmstat`, `pgrep`), Python 3.9+. For the GUI you also need the system Python's GTK bindings, which Ubuntu desktop usually has. If not:
```sh
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0
```

```sh
git clone https://github.com/<you>/fittop.git
cd fittop
./install.sh                # copies the three tools to ~/.local/bin and adds an app-grid launcher
./install.sh --uninstall    # removes them again
```

If `~/.local/bin` isn't on your PATH, add it: bash/zsh `export PATH="$HOME/.local/bin:$PATH"`, fish `fish_add_path ~/.local/bin`.

## fittop (terminal)

```sh
fittop        # refresh every 2 s
fittop 5      # every 5 s
```

The last line gives a verdict:

| Verdict | Meaning | What to do |
|---|---|---|
| ✓ Fits in RAM | Healthy | Nothing |
| ⚠ Under 2 GB available | One more browser tab may start swapping | Close apps, or lower the context length |
| ⚠ Heavy disk/swap traffic | The model is being re-read from disk | Use a smaller quant or context |
| ⚠ Under 5 GB free on / | Disk nearly full | `fittop-guard --report` |
| ⚠ Syslog is flooding | 10+ MB/min going into syslog | `fittop-guard --watch` |

## fittop-gui (window)

```sh
fittop-gui &
fittop-gui --interval 5 &
```

It has one 4-minute graph each for CPU (including time spent waiting on disk), RAM, model-server memory, GPU busy %, GPU shared memory, swap and disk reads, with the same verdict bar as `fittop`. Close it with the window button, **Esc** or **q**.

**What it costs:** about 95–115 MB of RAM and under 0.5% of one CPU core. It reads `/proc` and `/sys` directly instead of launching other programs, and redraws one widget every 2 seconds. It draws with the CPU on purpose (`GSK_RENDERER=cairo`), because on a shared-memory laptop the GPU belongs to your model.

## fittop-guard

```sh
fittop-guard --report                 # one-off: RAM, swap, disk, top processes by memory and by CPU right now
fittop-guard --watch                  # every 15 s, plus syslog growth and its busiest sources
fittop-guard --stop PID               # review, confirm, then politely stop one of your own processes
sudo python3 "$(command -v fittop-guard)" --clear-log /var/log/syslog   # empty a flooded log
```

**Finding a flood.** `--watch` shows syslog's growth rate, flags anything at 10 MB/min or more, and lists the programs that wrote most of the new lines:
```
Syslog: 2350.4 MiB, +31.20 MiB (124.8 MiB/min)  ⚠ FLOOD
  Busiest sources in the new lines:
    11240 (  96%)  update-notifier-crash[4242]
```
For large bursts, source counts cover the last 1 MiB of new data. A line that starts before the sample is not counted.

The number in brackets is the PID. Check it against the CPU list, then stop it with `fittop-guard --stop 4242`. Reading syslog needs the `adm` group, which Ubuntu's first user is usually in. Check with `groups`.

**Stopping a process (`--stop`)** only works on processes you own, and refuses to run under sudo. It shows the process's name, state and memory, asks you to type `yes`, checks it's still the same process, then sends `SIGTERM`. That can interrupt work, such as unsaved chats in the app you stop.

**Clearing a log (`--clear-log`)** accepts only `syslog`, `messages` or a regular `*.log` file with a single hard link, and refuses symlinks. After you type `yes`, it:
1. Saves the last 128 KiB to a private `<name>-cleanup-sample-*.bak` file next to the log.
2. Checks the log wasn't rotated or replaced while you were deciding.
3. Empties it in place.

**Older entries are permanently lost.** Copy the log elsewhere first if you need it. The systemd journal is separate: `journalctl --disk-usage`, then `sudo journalctl --vacuum-size=500M`.

**Zombies.** Run with no flags as your normal user, it also offers to send `SIGCHLD` to the parents of zombie processes. A zombie has already exited and uses no CPU or memory, so this is housekeeping, not a fix for slowness.

## Configuration

All optional, set as environment variables:

| Variable | Used by | Default / purpose |
|---|---|---|
| `FITTOP_PROCESS` | fittop, fittop-gui | Regex that finds the model-server process. Default: `lmstudio/extensions/backends/llama\.cpp\|llama-server\|ollama runner` |
| `FITTOP_GTK=3` | fittop-gui | Force GTK 3 (uses about 20 MB less RAM) |
| `FITTOP_GPU_DIR` | fittop-gui | A specific `/sys/class/drm/cardN/device` directory, for machines with several GPUs |

## Limitations

- GPU busy % and shared-memory figures come from the `amdgpu` driver. Intel and NVIDIA GPUs aren't shown yet (contributions welcome).
- "Model server" memory is the first matching process. Multiple model servers aren't summed.
- Syslog checks assume the Debian/Ubuntu path `/var/log/syslog`. Fedora and Arch log only to the journal.

## How this was built (AI-assisted)

This project was written with AI assistants. The first version of `fittop-guard` was generated with ChatGPT. Claude (Anthropic) then reviewed and fixed it, reconciled the docs with the code, and wrote `fittop`, `fittop-gui`, the tests and these docs. The maintainer directed the work and uses it on a Ryzen AI laptop.

What that means for you:
- Every change runs through linting (`shellcheck`, `ruff`) and unit tests in CI. The actions that change things require you to type a confirmation, and they refuse risky targets.
- **Read the code before running anything with `sudo`.** That's good practice for any script from the internet, AI-written or not. Each tool is a single short file.
- Found a bug the AI missed? Please open an issue. See [CONTRIBUTING.md](CONTRIBUTING.md); AI-assisted contributions are welcome there too.

## Contributing, conduct and security

- [CONTRIBUTING.md](CONTRIBUTING.md): how to run the checks and what makes a good change
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- [SECURITY.md](SECURITY.md): how to report a vulnerability privately

## License

[MIT](LICENSE)
