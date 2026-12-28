"""Public surface, installed skill and deterministic build checks."""

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


class Release(unittest.TestCase):
    def test_skill_metadata_is_portable(self):
        entry = ROOT / "skills" / "pingrook-multi-agent" / "SKILL.md"
        marker, header, _ = entry.read_text(encoding="utf-8").split("---", 2)
        self.assertEqual(marker, "")
        keys = {line.split(":", 1)[0] for line in header.splitlines() if line and not line[0].isspace()}
        self.assertTrue({"name", "description"} <= keys)
        self.assertFalse(keys - {"name", "description", "license", "metadata", "allowed-tools"})

    def test_feedback_guide_is_shipped_and_ordered(self):
        base = ROOT / "skills" / "pingrook-multi-agent"
        skill = (base / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("(references/feedback.md)", skill)
        self.assertIn("correct it directly", skill)
        guide = (base / "references/feedback.md").read_text(encoding="utf-8")
        headings = [
            "Preserve the original",
            "Independent reads",
            "Direct discussion",
            "Decide and test",
            "Repeat the same check",
        ]
        positions = [guide.index(heading) for heading in headings]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("revisit the cause", guide)
        self.assertIn("两位非作者", guide)

    def test_discovery(self):
        subprocess.run(
            [sys.executable, "-B", "-I", "-S", ROOT / "tools/discovery.py"],
            check=True,
            stdout=subprocess.PIPE,
        )

    def test_build_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            for k in ("first", "second"):
                subprocess.run(
                    [sys.executable, "-B", "-I", "-S", ROOT / "tools/package.py", dest / k],
                    check=True,
                    stdout=subprocess.PIPE,
                )
            a, b = dest / "first", dest / "second"
            self.assertEqual((a / "SHA256SUMS").read_bytes(), (b / "SHA256SUMS").read_bytes())
            for zipfile in a.glob("*.zip"):
                digest = hashlib.sha256(zipfile.read_bytes()).hexdigest()
                self.assertIn(digest, (a / "SHA256SUMS").read_text())
                with ZipFile(zipfile) as z:
                    names = z.namelist()
                    self.assertEqual(len(names), len(set(names)))
                    self.assertEqual(sum(n.endswith("/SKILL.md") for n in names), 1)
                    self.assertFalse(
                        any(
                            n.startswith("/")
                            or ".." in n.split("/")
                            or n.endswith(("state.json", ".pyc", "review.html"))
                            for n in names
                        )
                    )
                    if "-skill-" in zipfile.name:
                        self.assertIn("pingrook-multi-agent/references/timers.md", names)
                        self.assertIn("pingrook-multi-agent/scripts/wake.py", names)
                        self.assertIn("pingrook-multi-agent/scripts/brief.py", names)
                        for name in (
                            "references/approvals.md",
                            "scripts/scope.py",
                            "references/operations.md",
                            "scripts/handover.py",
                            "scripts/launch.py",
                            "scripts/board.py",
                            "scripts/board_server.py",
                            "examples/board.json",
                            "references/board.md",
                            "board/index.html",
                            "board/board.css",
                            "board/board.js",
                            "board/pingrook.ico",
                            "scripts/quality.py",
                            "scripts/review.py",
                            "examples/card.py",
                            "examples/card.json",
                            "examples/card-approved.json",
                            "examples/solo.json",
                            "references/shared-work.md",
                            "examples/relay.py",
                            "examples/relay.json",
                            "examples/catalog.json",
                            "examples/sample-only.json",
                            "examples/catalog-approved.json",
                        ):
                            self.assertIn("pingrook-multi-agent/" + name, names)
                        self.assertIn("pingrook-multi-agent/references/feedback.md", names)
                        z.extractall(dest / "copy")
            script = dest / "copy" / "pingrook-multi-agent"
            result = subprocess.run(
                [sys.executable, "-I", "-B", "-S", script, "demo", "study"],
                cwd=dest,
                capture_output=True,
                check=True,
                timeout=60,
                env={
                    k: v
                    for k, v in os.environ.items()
                    if k.upper() in ("SYSTEMROOT", "PATH", "TMP", "TEMP", "WINDIR", "LANG")
                },
            )
            self.assertIn(b"DONE  2/2 accepted", result.stdout)
