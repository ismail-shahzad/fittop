"""Tests for fittop-guard. Run with: python3 -m unittest discover -s tests"""

import contextlib
import importlib.machinery
import importlib.util
import io
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_guard():
    loader = importlib.machinery.SourceFileLoader("fittop_guard", str(ROOT / "fittop-guard"))
    spec = importlib.util.spec_from_loader("fittop_guard", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


guard = load_guard()


def captured(func, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        func(*args)
    return out.getvalue()


class SyslogParsing(unittest.TestCase):
    def test_rfc3339_line(self):
        line = "2026-12-12T01:41:00.123+05:00 laptop update-notifier-crash[4242]: socket error"
        self.assertEqual(guard.syslog_source(line), "update-notifier-crash[4242]")

    def test_classic_line(self):
        line = "Dec 12 01:41:00 laptop lm-studio[999]: Failed to connect"
        self.assertEqual(guard.syslog_source(line), "lm-studio[999]")

    def test_tag_without_pid(self):
        self.assertEqual(guard.syslog_source("Dec 12 01:41:00 laptop kernel: usb"), "kernel")

    def test_short_or_empty_line(self):
        self.assertIsNone(guard.syslog_source(""))
        self.assertIsNone(guard.syslog_source("Dec 12"))


class SyslogWatchTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "syslog"
        self.path.write_text("")
        self.watch = guard.SyslogWatch(self.path)

    def tearDown(self):
        self.dir.cleanup()

    def test_single_complete_line_is_counted(self):
        self.path.write_text("Dec 12 01:40:00 host previous[4]: before\n")
        captured(self.watch.check)
        with self.path.open("a") as log:
            log.write("Dec 12 01:41:00 host quiet[1]: hello\n")
        output = captured(self.watch.check)
        self.assertIn("1 ( 100%)  quiet[1]", output)
        self.assertNotIn("previous[4]", output)

    def test_sample_starting_mid_line_skips_only_that_fragment(self):
        lines = b"not-a-date Dec 12 01:41:00 host wrong: msg\nDec 12 01:41:01 host correct: msg\n"
        self.path.write_bytes(lines)
        output = captured(self.watch.show_sources, 11, len(lines))
        self.assertIn("1 ( 100%)  correct", output)
        self.assertNotIn("wrong", output)

    def test_flood_is_flagged_with_source(self):
        captured(self.watch.check)
        with self.path.open("a") as log:
            for i in range(20000):
                log.write(f"2026-12-12T01:41:00+05:00 host noisy[4242]: error {i}\n")
            log.write("2026-12-12T01:41:00+05:00 host quiet[1]: hello\n")
        self.watch.when -= 1  # pretend one second passed
        out = captured(self.watch.check)
        self.assertIn("FLOOD", out)
        self.assertIn("noisy[4242]", out)

    def test_quiet_growth_is_not_flagged(self):
        captured(self.watch.check)
        self.path.write_text("2026-12-12T01:41:00+05:00 host quiet[1]: hello\n")
        self.watch.when -= 60
        self.assertNotIn("FLOOD", captured(self.watch.check))

    def test_rotation_is_reported(self):
        self.path.write_text("x" * 1000)
        captured(self.watch.check)
        self.path.write_text("")
        self.assertIn("rotated or truncated", captured(self.watch.check))


class ClearLogTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.original_confirm = guard.confirm
        guard.confirm = lambda prompt: True

    def tearDown(self):
        guard.confirm = self.original_confirm
        self.dir.cleanup()

    def test_clears_log_and_keeps_tail_sample(self):
        log = Path(self.dir.name) / "app.log"
        log.write_text("line\n" * 50000)
        captured(guard.clear_log, log)
        self.assertEqual(log.stat().st_size, 0)
        samples = list(Path(self.dir.name).glob("app.log-cleanup-sample-*.bak"))
        self.assertEqual(len(samples), 1)
        self.assertEqual(samples[0].stat().st_mode & 0o777, 0o600)
        self.assertLessEqual(samples[0].stat().st_size, 128 * 1024)

    def test_rejects_non_log_names(self):
        other = Path(self.dir.name) / "notes.txt"
        other.write_text("keep me")
        with self.assertRaises(RuntimeError):
            guard.clear_log(other)
        self.assertEqual(other.read_text(), "keep me")

    def test_refuses_symlink(self):
        target = Path(self.dir.name) / "real.log"
        target.write_text("keep me")
        link = Path(self.dir.name) / "link.log"
        link.symlink_to(target)
        with self.assertRaises(OSError):
            guard.clear_log(link)
        self.assertEqual(target.read_text(), "keep me")

    def test_refuses_when_cancelled(self):
        guard.confirm = lambda prompt: False
        log = Path(self.dir.name) / "app.log"
        log.write_text("keep me\n")
        captured(guard.clear_log, log)
        self.assertEqual(log.read_text(), "keep me\n")


class CpuSampling(unittest.TestCase):
    def test_busy_process_is_measured(self):
        busy = subprocess.Popen([sys.executable, "-c", "while True: pass"])
        try:
            time.sleep(0.3)
            usage = guard.current_cpu(1.0)
            self.assertGreater(usage.get(busy.pid, 0), 50)
        finally:
            busy.kill()
            busy.wait()


if __name__ == "__main__":
    unittest.main()
