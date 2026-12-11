# Security policy

`fittop-guard` can stop processes and, when run with sudo, empty log files. A bug in that code could matter, so please report security problems privately.

## Reporting a vulnerability

Use GitHub's private reporting: the **Security** tab → **Report a vulnerability**. Please don't open a public issue for a security problem.

Include what you ran, what happened, your distribution, and whether sudo was involved. You should get a reply within a week.

## What counts

- Any way to make `fittop-guard` stop a process it shouldn't: one owned by another user, PID 1, or its own parent chain.
- Any way to make `--clear-log` truncate or write to a file other than the named regular log, for example through symlinks, hard links or races.
- The monitors (`fittop`, `fittop-gui`) changing anything on the system, or exposing information beyond what the user running them can already read.

## Supported versions

Only the latest release and `main` receive fixes.
