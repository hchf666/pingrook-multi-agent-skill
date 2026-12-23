"""Policy-only checks. No native or operating-system schedules are created."""

import sys
import unittest
from dataclasses import replace
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "skills" / "pingrook-multi-agent"
sys.path.insert(0, str(BASE / "scripts"))

from wake import Action, Schedule, configure, on_wake  # noqa: E402

EXAMPLE = Schedule("workshop", "editor", "review", "every 30 minutes", "UTC", "four checks")
EXPLICIT = {"request": EXAMPLE, "user_requested": True, "supported": True}
TICK = {
    "registered": True,
    "identity_matches": True,
    "active": True,
    "allowed": True,
    "budget_left": True,
}


class Scheduling(unittest.TestCase):
    def test_default_off_and_no_inferred_grant(self):
        self.assertEqual(configure(), Action.OFF)
        self.assertEqual(configure(request=EXAMPLE, supported=True), Action.OFF)
        self.assertEqual(configure(**{**EXPLICIT, "user_requested": "forwarded"}), Action.OFF)
        self.assertEqual(on_wake(), Action.OFF)
        self.assertIn("OFF by default", (BASE / "SKILL.md").read_text(encoding="utf-8"))

    def test_explicit_and_complete_only(self):
        self.assertEqual(configure(**EXPLICIT), Action.REGISTER)
        self.assertEqual(configure(**{**EXPLICIT, "supported": False}), Action.ASK)
        for field in vars(EXAMPLE):
            partial = replace(EXAMPLE, **{field: " "})
            self.assertEqual(configure(**{**EXPLICIT, "request": partial}), Action.ASK)

    def test_reuse_and_scope(self):
        self.assertEqual(configure(**EXPLICIT, matches=[EXAMPLE]), Action.KEEP)
        self.assertEqual(configure(**EXPLICIT, matches=[EXAMPLE, EXAMPLE]), Action.ASK)
        self.assertEqual(
            configure(**EXPLICIT, matches=[replace(EXAMPLE, thread="another")]), Action.ASK
        )
        self.assertEqual(
            configure(**EXPLICIT, matches=[replace(EXAMPLE, cadence="daily")]), Action.UPDATE
        )

    def test_work_resume_does_not_restart_timer(self):
        self.assertEqual(configure(matches=[EXAMPLE], paused=True), Action.OFF)
        self.assertEqual(configure(**EXPLICIT, matches=[EXAMPLE], paused=True), Action.ASK)
        self.assertEqual(
            configure(**EXPLICIT, matches=[EXAMPLE], paused=True, resume_requested=True),
            Action.UPDATE,
        )
        self.assertEqual(on_wake(**{**TICK, "active": False}), Action.SKIP)

    def test_stop_dominates_a_queued_tick(self):
        self.assertEqual(on_wake(**TICK, stopped=True, busy=True), Action.PAUSE)
        self.assertEqual(on_wake(**TICK, idle_limit=True), Action.PAUSE)
        self.assertEqual(on_wake(**{**TICK, "budget_left": False}), Action.PAUSE)
        self.assertEqual(on_wake(**{**TICK, "allowed": False}), Action.PAUSE)
        self.assertEqual(on_wake(**{**TICK, "identity_matches": False}), Action.OFF)

    def test_tick_dedup_and_completion(self):
        self.assertEqual(on_wake(**TICK), Action.CHECK)
        self.assertEqual(on_wake(**TICK, duplicate=True), Action.SKIP)
        self.assertEqual(on_wake(**TICK, busy=True), Action.SKIP)
        self.assertEqual(on_wake(**TICK, complete=True), Action.CANCEL)
