"""Black-box tests launch isolated Python subprocesses exactly as a user would."""

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "skills" / "pingrook-multi-agent"
sys.path.insert(0, str(APP / "scripts"))

from audit import verify  # noqa: E402
from cli import lock  # noqa: E402
from contract import validate  # noqa: E402


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def example(name="release"):
    return load(APP / "examples" / (name + ".json"))


def run(cmd, cwd, code=0):
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() in {"SYSTEMROOT", "PATH", "TEMP", "TMP", "TMPDIR", "WINDIR", "LANG"}
    }
    proc = subprocess.run(
        [sys.executable, "-I", "-B", "-S", *cmd], capture_output=True, cwd=cwd, timeout=90, env=env
    )
    if proc.returncode != code:
        raise AssertionError((proc.returncode, proc.stdout, proc.stderr))
    return proc.stdout


class Contracts(unittest.TestCase):
    def test_denials(self):
        for path, value in [
            (("team", "editor", "lead"), "writer"),
            (("tasks", "notes", "needs"), ["brief"]),
            (("tasks", "notes", "skill"), "shell"),
            (("team", "ops", "allow"), ["contact", "review"]),
            (("team", "writer", "allow"), []),
            (("team", "editor", "allow"), ["review", "work", "handoff"]),
            (("gateways",), ["editor"]),
            (("gateways",), ["writer"]),
            (("limits", "budget"), -1),
            (("limits", "width"), 0),
            (("tasks", "brief", "consult"), [{"kind": "assign", "to": "writer", "text": "no"}]),
        ]:
            c = example()
            d = c
            for key in path[:-1]:
                d = d[key]
            d[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                validate(c)


class System(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="pingrook test ")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.dest = self.base / "trial"

    def cli(self, *args, code=0):
        return run([APP, *args], self.base, code)

    def state(self):
        data = load(self.dest / "state.json")
        verify(data)
        return data

    def start(self, c, *flags, code=0):
        path = self.base / "project.json"
        path.write_text(json.dumps(c), encoding="utf-8")
        self.cli("run", path, "--out", self.dest, *flags, code=code)
        return self.state()

    def test_release(self):
        s = self.start(example())
        self.assertEqual(s["status"], "done")
        self.assertEqual(verify(s), 20)
        self.assertEqual(s["spent"], 16)
        self.assertEqual(s["jobs"]["notes"]["attempt"], 2)
        self.assertIn("Rollback", s["jobs"]["brief"]["draft"])
        ev = s["events"]
        self.assertTrue(
            any(
                e.get("calls") == {"writer": ["notes", "work"], "tester": ["checks", "work"]}
                for e in ev
            )
        )
        ask = next(e for e in ev if e["kind"] == "ask")
        reply = next(e for e in ev if e.get("reply_to") == ask["id"])
        self.assertEqual((reply["sender"], reply["target"]), ("tester", "writer"))
        self.assertEqual(ask["receiver_pid"], reply["sender_pid"])
        fyi = next(e for e in ev if e["kind"] == "fyi")
        self.assertFalse(any(e.get("reply_to") == fyi["id"] for e in ev))
        bad = copy.deepcopy(s)
        next(e for e in bad["events"] if e["kind"] == "accept")["sender_pid"] = -1
        with self.assertRaises(ValueError):
            verify(bad)
        self.cli("resume", self.dest)
        self.assertEqual(self.state(), s)

    def test_study_and_escape(self):
        c = example("study")
        c["intent"] = "<script>ignored()</script>"
        s = self.start(c)
        self.assertIn("mean=41.00", s["jobs"]["abstract"]["draft"])
        self.assertTrue(all(len(e["calls"]) == 1 for e in s["events"] if "calls" in e))
        html = (self.dest / "review.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("id='peer-curator'", html)
        self.assertIn("href='#peer-stats'", html)
        self.assertEqual(html.count("Which time unit was recorded?"), 3)

    def test_chinese_local_decisions(self):
        s = self.start(example("zh"))
        self.assertIn("保留 4 条", s["jobs"]["report"]["draft"])
        self.assertEqual(
            [e.get("task") for e in s["events"] if e.get("target") == "owner"], ["report"]
        )
        self.assertEqual(s["jobs"]["text"]["attempt"], 2)

    def test_pause_halfway_through_exchange(self):
        s = self.start(example(), "--pause-after", "7", code=2)
        self.assertEqual(s["status"], "paused")
        self.assertEqual(s["jobs"]["notes"]["phase"], "answer")
        stops = [e["sender"] for e in s["events"] if e["kind"] == "stopped"]
        self.assertEqual(set(stops), {"writer", "editor", "ops", "tester"})
        self.assertLess(stops.index("tester"), stops.index("ops"))
        bad = copy.deepcopy(s)
        next(e for e in bad["events"] if e["kind"] == "stopped")["kind"] = "fyi"
        with self.assertRaises(ValueError):
            verify(bad)
        self.cli("resume", self.dest)
        s = self.state()
        self.assertEqual(s["status"], "done")
        self.assertEqual(sum(e["kind"] == "ask" for e in s["events"]), 1)
        self.cli("verify", self.dest)

    def test_cost(self):
        c = example()
        c["limits"]["budget"] = 4
        s = self.start(c, code=2)
        self.assertEqual(s["spent"], 4)
        self.assertEqual(s["reason"], "budget spent")
        self.cli("resume", self.dest, "--more", "12")
        self.assertEqual(self.state()["status"], "done")

    def test_delegated_final_decision(self):
        c = example()
        c["gateways"].remove("ops")
        c["team"]["ops"]["allow"].remove("handoff")
        c["tasks"]["checks"]["accept_at"] = "ops"
        s = self.start(c)
        self.assertEqual(s["status"], "done")
        self.assertFalse(
            any(e.get("task") == "checks" and e.get("target") == "owner" for e in s["events"])
        )

    def test_hold_and_lock(self):
        c = example()
        c["tasks"]["notes"]["hold"] = True
        s = self.start(c, code=2)
        self.assertEqual(s["spent"], 0)
        with lock(self.dest):
            self.cli("resume", self.dest, "--clear", "notes", code=1)
        self.cli("resume", self.dest, "--clear", "notes")
        self.assertEqual(self.state()["status"], "done")

    def test_unsatisfied_review(self):
        c = example()
        c["tasks"]["notes"]["require"] = ["no-such-evidence"]
        s = self.start(c, code=2)
        self.assertEqual(s["jobs"]["notes"]["attempt"], 3)
        self.assertIn("revision cap", s["reason"])

    def test_real_command_extension(self):
        ext = ROOT / "extensions"
        c = load(ext / "field.json")
        s = self.start(c, "--plugin", ext / "bridge.py", "--pause-after", "2", code=2)
        self.assertEqual(s["jobs"]["wait"]["phase"], "contact")
        self.cli("resume", self.dest, code=1)
        self.cli("resume", self.dest, "--plugin", ext / "bridge.py")
        s = self.state()
        self.assertIn("range=3..90", s["jobs"]["wait"]["draft"])
        self.assertEqual(sum(e["kind"] == "propose" for e in s["events"]), 1)

    def test_missing_implementation(self):
        c = load(ROOT / "extensions" / "field.json")
        s = self.start(c, code=1)
        self.assertEqual(s["status"], "unconfirmed")
        self.assertIn("no implementation", s["reason"])

    def test_peer_timeout_is_not_pause(self):
        path = self.base / "slow.py"
        path.write_text("import time\ndef plan(ctx):\n    time.sleep(10)\n", encoding="utf-8")
        c = example()
        c["limits"]["timeout"] = 2
        s = self.start(c, "--plugin", path, code=1)
        self.assertEqual(s["status"], "unconfirmed")
        self.assertFalse(any(e["kind"] == "paused" for e in s["events"]))
        self.cli("resume", self.dest, "--plugin", path, code=1)

    def test_isolated_install(self):
        self.cli("install", self.base / "skills")
        installed = self.base / "skills" / "pingrook-multi-agent"
        self.assertTrue((installed / "SKILL.md").is_file())
        self.cli("install", self.base / "skills", code=1)
        run([installed, "demo", "study", "--out", self.dest], self.base)
        self.assertEqual(self.state()["status"], "done")

    def test_multiple_levels(self):
        c = example()
        parent = "editor"
        for n in range(3):
            lead = f"lead{n}"
            c["team"][lead] = {
                "lead": parent,
                "role": "Reader",
                "skills": [],
                "allow": ["review", "handoff"],
            }
            parent = lead
        c["team"]["writer"]["lead"] = parent
        s = self.start(c, "--pause-after", "5", code=2)
        self.cli("resume", self.dest)
        s = self.state()
        self.assertEqual(s["status"], "done")
        self.assertEqual(
            sum(e["kind"] == "handoff" and e["task"] == "notes" for e in s["events"]), 4
        )

    @unittest.skipUnless(os.environ.get("PINGROOK_SCALE"), "opt-in process scale test")
    def test_wide_roster(self):
        total = int(os.environ["PINGROOK_SCALE"])
        c = example()
        for n in range(total - len(c["team"])):
            who = f"peer{n}"
            c["team"][who] = dict(c["team"]["writer"])
            c["tasks"][who] = {
                "owner": who,
                "goal": "Read one line",
                "skill": "lines",
                "input": [str(n)],
            }
        c["limits"].update(budget=200, width=2, timeout=45)
        s = self.start(c, "--pause-after", "3", code=2)
        self.assertEqual(sum(e["kind"] == "stopped" for e in s["events"]), total - 1)
        self.cli("resume", self.dest)
        s = self.state()
        self.assertEqual(s["status"], "done")
        self.assertEqual(len(s["config"]["team"]), total)
        self.assertLessEqual(max(len(e["calls"]) for e in s["events"] if "calls" in e), 2)


if __name__ == "__main__":
    unittest.main()
