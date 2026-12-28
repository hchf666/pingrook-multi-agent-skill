"""Local policy and interruption drills. No live identities, notifications or model calls."""

import sqlite3
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "skills" / "pingrook-multi-agent"
sys.path.insert(0, str(BASE / "scripts"))

import handover as h  # noqa: E402
from launch import LaunchReview, Team, suggest  # noqa: E402
from quality import Evaluation, Trial, quality_action, ready_for_review  # noqa: E402


class Evidence(unittest.TestCase):
    def test_recheck_exposure_and_independence_are_separate(self):
        from review import reading_basis

        clean = dict(independent=True, screened=True, seen=False, tipped=False)
        self.assertEqual(reading_basis(**clean), "first_read_eligible")
        for field in clean:
            self.assertEqual(reading_basis(**dict(clean, **{field: None})), "unverified")
        for field in ("tipped", "seen"):
            self.assertEqual(reading_basis(**dict(clean, **{field: True})), "informed")
        self.assertEqual(reading_basis(**dict(clean, independent=False)), "self_check")
        self.assertEqual(reading_basis(**dict(clean, screened=1)), "unverified")

    def test_recheck_changed_terms_replacement_and_weak_checks(self):
        from review import review_issue

        old = "B 11:20 18:40"
        changed = dict(attempt=1, draft=old, decision="revise", change="Only the last ferry",
                       expect=dict(include=["18:40"], exclude=["11:20"]))
        accept = dict(decision="accept", reason="Checked")
        self.assertIn("fails", review_issue(accept, [changed], 2, old + "!"))
        self.assertIn("fails", review_issue(accept, [changed], 2, "B"))
        self.assertIsNone(review_issue(accept, [changed], 2, "B 18:40"))
        weak = dict(changed, expect=dict(include=["B"]))
        self.assertIn("prior draft", review_issue(accept, [weak], 2, old + "!"))
        ordinary = dict(attempt=2, draft="B", decision="revise", reason="Please retry")
        self.assertIn("fails", review_issue(accept, [changed, ordinary], 3, "B 11:20"))
        new = dict(ordinary, change="Only first ferry", expect=dict(include=["11:20"]))
        self.assertIsNone(review_issue(accept, [changed, new], 3, "B 11:20"))

    def test_recheck_bad_contracts_fail_closed(self):
        from review import review_issue

        revise = dict(decision="revise", reason="Update", change="Last departure")
        accept = dict(decision="accept", reason="Checked")
        for invalid in (None, {}, {"exclude": []}, {"extra": ["x"]}, {"include": "y"},
                        {"exclude": [" "]}, {"include": ["B"], "exclude": ["B"]}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                review_issue(dict(revise, expect=invalid), [], 1, "B")
        for invalid in (dict(accept, expect={"include": ["B"]}), dict(accept, reuse="v1"),
                        dict(revise, reuse="v1"), dict(accept, change="Other")):
            with self.assertRaises(ValueError):
                review_issue(invalid, [], 1, "B")
        with self.assertRaises(ValueError):
            review_issue(dict(accept, reuse=" "), [dict(revise, draft="B")], 2, "B")

    def test_recheck_both_actual_readings_in_extension(self):
        from importlib.util import module_from_spec, spec_from_file_location

        spec = spec_from_file_location("reader", BASE.parents[1] / "extensions" / "reader.py")
        reader = module_from_spec(spec)
        spec.loader.exec_module(reader)
        ctx = {"task": {"input": [3, 4, 90]}, "draft": "median=4, range=3..9"}
        self.assertEqual(reader.respond("review", ctx)["decision"], "revise")
        ctx["draft"] = "median=4, range=3..90"
        self.assertEqual(reader.respond("review", ctx)["decision"], "accept")


class Launch(unittest.TestCase):
    def test_first_use_asks_for_goal_then_waits_even_for_zero_staff(self):
        lead = LaunchReview(project_lead=True)
        self.assertEqual(lead.step(), "ask_goal")
        self.assertIsNone(lead.displayed(resolved=True, supported=True))
        lead.changed(goal_known=True)
        team = suggest("self_check")
        self.assertEqual((team.staff, team.total, team.active), (0, 1, 1))
        self.assertFalse(team.missing(set()))
        lead.reply(None, explicit_user=True)
        self.assertEqual(lead.step(), "show_table")
        view = lead.displayed(resolved=True, supported=True)
        for signal in (False, "forwarded", 1, None):
            lead.reply(view, explicit_user=signal)
            self.assertEqual(lead.step(), "await_approval")
        lead.reply(view, explicit_user=True)
        self.assertEqual(lead.step(), "check_permissions")
        self.assertEqual(lead.step(stopped=True), "stop")

    def test_custom_staff_caps_and_unavailable_features(self):
        self.assertEqual(suggest("second_reader"), Team(1, 1))
        self.assertEqual(suggest("parallel"), Team(2, 2))
        opts = frozenset({"budget", "trial", "handover", "digest"})
        team = suggest("separate_decisions", staff=20, active=3, extras=opts)
        self.assertEqual((team.total, team.active, team.structure), (21, 3, "grouped"))
        missing = team.missing({"team", "budget", "digest"})
        self.assertEqual(missing, {"delegation", "trial", "handover"})
        lead = LaunchReview(project_lead=True, goal_known=True)
        self.assertEqual(lead.step(), "show_table")
        for resolved, supported in ((True, not missing), (False, True)):
            view = lead.displayed(resolved=resolved, supported=supported)
            lead.reply(view, explicit_user=True)
            self.assertEqual(lead.step(), "resolve_gaps")
        for edit in (
            {"staff": -1}, {"active": True}, {"active": 3}, {"structure": "grouped"},
            {"extras": frozenset({"stop"})}, {"extras": frozenset({"permissions"})},
        ):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                suggest("second_reader", **edit)

    def test_preferences_only_in_same_project_and_only_revise_requested_options(self):
        old = Team(6, 3, "grouped", frozenset({"digest"}))
        kept = suggest("parallel", prior=old, same_project=True)
        self.assertEqual(kept, old)
        self.assertEqual(suggest("parallel", prior=old), Team(2, 2))
        updated = suggest("parallel", prior=old, same_project=True, active=1)
        self.assertEqual(updated, replace(old, active=1))
        lead = LaunchReview(project_lead=True, goal_known=True)
        token = lead.displayed(resolved=True, supported=True)
        lead.reply(token, explicit_user=True)
        self.assertEqual(lead.step(), "check_permissions")
        self.assertEqual(lead.step(), "check_permissions")
        other = LaunchReview(project_lead=True, goal_known=True)
        other.displayed(resolved=True, supported=True)
        other.reply(token, explicit_user=True)
        self.assertEqual(other.step(), "await_approval")

    def test_yes_with_edits_and_reverting_to_old_settings_require_new_approval(self):
        lead = LaunchReview(project_lead=True, goal_known=True)
        original = lead.displayed(resolved=True, supported=True)
        lead.reply(original, explicit_user=True, edits=True)
        self.assertEqual(lead.step(), "show_table")
        second = lead.displayed(resolved=True, supported=True)
        lead.reply(original, explicit_user=True)
        self.assertEqual(lead.step(), "await_approval")
        lead.reply(second, explicit_user=True)
        self.assertEqual(lead.step(), "check_permissions")
        lead.changed()
        self.assertEqual(lead.step(), "show_table")
        reverted = lead.displayed(resolved=True, supported=True)
        for stale in (original, second):
            lead.reply(stale, explicit_user=True)
            self.assertEqual(lead.step(), "await_approval")
        lead.reply(reverted, explicit_user=True)
        self.assertEqual(lead.step(), "check_permissions")

    def test_member_does_not_open_setup_and_unknown_identity_is_blocked(self):
        member = LaunchReview(project_lead=False)
        self.assertIsNone(member.displayed(resolved=True, supported=True))
        self.assertEqual(member.step(), "keep_assignment")
        self.assertEqual(member.step(stopped=True), "stop")
        with self.assertRaises(ValueError):
            LaunchReview(project_lead=None)

    def test_chat_only_instructions_are_installed(self):
        skill = (BASE / "SKILL.md").read_text(encoding="utf-8")
        guide = (BASE / "references/chat.md").read_text(encoding="utf-8")
        self.assertLess(skill.index("If the goal is missing"), skill.index("one compact table"))
        self.assertIn("explicit approval of the latest table", skill)
        self.assertIn("启动表绝不落盘", skill)
        self.assertIn("员工不重复询问", skill)
        for item in ("目标与交付", "人数与并发", "分工与结构", "可选功能", "预算或停止条件", "待确认项"):
            self.assertIn(item, guide)
        self.assertIn("送达、已读、批准", guide)
        self.assertIn("唯一责任人", guide)


class Quality(unittest.TestCase):
    def test_trials_cannot_promote_another_specialty(self):
        key = ("library", "ivy", "indexing", "editor")
        item = Trial(*key[:3], "item-1", key[-1], "checked-row", True, True, True)
        second = replace(item, task="item-2", evidence="checked-heading")
        self.assertTrue(ready_for_review(*key, [item]))
        self.assertTrue(ready_for_review(*key, [item, second]))
        for trials in ([], [item, item], [item, second, replace(item, task="item-3")]):
            self.assertFalse(ready_for_review(*key, trials))
        for field, value in (
            ("project", "other"), ("member", "kim"), ("specialty", "printing"),
            ("reviewer", "ivy"), ("real_work", False), ("low_risk", False),
            ("accepted", False), ("evidence", ""),
        ):
            with self.subTest(field=field):
                self.assertFalse(ready_for_review(*key, [replace(item, **{field: value})]))

    def test_same_cases_first_and_critical_miss_restores(self):
        baseline = Evaluation("catalog", "batch-7", "rules-2", {"duplicate": True, "order": True})
        critical = {"duplicate"}
        self.assertEqual(quality_action(baseline, baseline, critical), "eligible_for_pilot")
        for case in (
            replace(baseline, kind="calendar"), replace(baseline, sample="batch-8"),
            replace(baseline, rubric="rules-1"), replace(baseline, results={"order": True}),
            replace(baseline, results={"duplicate": True, "order": False}),
        ):
            self.assertEqual(quality_action(baseline, case, critical), "keep_baseline")
        missed = replace(baseline, results={"duplicate": False, "order": True})
        self.assertEqual(quality_action(baseline, missed, critical), "keep_baseline")
        self.assertEqual(quality_action(baseline, missed, critical, in_use=True),
                         "restore_and_recheck")

    def test_automated_success_cannot_substitute_for_a_required_reader_check(self):
        known = Evaluation("timetable", "night", "legibility",
                           {"opens": True, "all_stops": True, "reader_finds_last_train": True})
        critical = {"reader_finds_last_train"}
        for results in ({"opens": True, "all_stops": True},
                        dict(known.results, reader_finds_last_train=False)):
            candidate = replace(known, results=results)
            self.assertEqual(quality_action(known, candidate, critical), "keep_baseline")
            self.assertEqual(quality_action(known, candidate, critical, in_use=True),
                             "restore_and_recheck")


class Handover(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "private.db"
        self.db = self.connect()
        self.before = h.Seat("catalog", "editor", "old", "directory", "sample-only-2")
        h.start(self.db, self.before)
        self.trial = h.Rehearsal(self.before, "next", "reader", "review-3", True, True, True)
        self.grant = dict(authorized=True, incumbent_stopped=True, decision="change-2")

    def connect(self):
        db = sqlite3.connect(self.path, isolation_level=None)
        self.addCleanup(db.close)
        return db

    def current(self):
        return h.current(self.db, "catalog", "editor")

    def test_no_takeover_without_independent_read_only_check_and_authority(self):
        for change in (
            dict(independent=False), dict(read_only=False), dict(matched=False),
            dict(reviewer="next"), dict(evidence=""), dict(candidate="old"),
        ):
            with self.assertRaises(ValueError):
                h.transfer(self.db, replace(self.trial, **change), **self.grant)
        for key in ("authorized", "incumbent_stopped"):
            with self.assertRaises(ValueError):
                h.transfer(self.db, self.trial, **{**self.grant, key: False})
        self.assertEqual(self.before, self.current())
        self.assertEqual(h.notices(self.db, self.before), {})

    def test_stale_trial_and_unconfirmed_checkpoint(self):
        with self.assertRaises(ValueError):
            h.checkpoint(self.db, self.before, "unverified")
        self.assertEqual(self.current(), self.before)
        saved = h.checkpoint(self.db, self.before, "new-scope", confirmed=True)
        with self.assertRaisesRegex(ValueError, "stale"):
            h.transfer(self.db, self.trial, **self.grant)
        self.assertEqual(self.current(), saved)

    def test_two_connections_cannot_win_the_same_term(self):
        barrier = threading.Barrier(2)

        def claim(candidate):
            db = sqlite3.connect(self.path, timeout=5)
            try:
                barrier.wait(timeout=5)
                return h.transfer(db, replace(self.trial, candidate=candidate), **self.grant)
            except ValueError as exc:
                self.assertIn("stale", str(exc))
                return None
            finally:
                db.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(claim, ["next", "alternate"]))
        self.assertEqual(results.count(None), 1)
        self.assertIn(self.current(), results)
        self.assertEqual(self.current().term, 2)
        with self.assertRaisesRegex(ValueError, "stale"):
            h.checkpoint(self.db, self.before, "old-work", confirmed=True)

    def test_interruption_rolls_back_authority_and_both_redirects(self):
        self.db.execute("""CREATE TRIGGER interrupted BEFORE INSERT ON redirects
                           WHEN NEW.target='directory' BEGIN SELECT RAISE(ABORT, 'lost'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            h.transfer(self.db, self.trial, **self.grant)
        self.db.close()
        self.db = self.connect()
        self.assertEqual(self.current(), self.before)
        self.assertEqual(self.db.execute("SELECT count(*) FROM redirects").fetchone(), (0,))

    def test_crash_between_reservation_and_receipt_never_resends(self):
        new = h.transfer(self.db, self.trial, **self.grant)
        self.assertEqual(h.notices(self.db, new), {"directory": "pending", "old": "pending"})
        with self.assertRaises(ValueError):
            h.reserve(self.db, new, "old")
        ticket = h.reserve(self.db, new, "old", sender_authorized=True)
        self.db.close()
        self.db = self.connect()
        self.assertEqual(new, self.current())
        self.assertEqual(h.notices(self.db, new), {"directory": "pending", "old": "unknown"})
        with self.assertRaisesRegex(ValueError, "reconcile"):
            h.reserve(self.db, new, "old", sender_authorized=True)
        with self.assertRaises(ValueError):
            h.confirm(self.db, ticket, "receipt")
        with self.assertRaises(ValueError):
            h.confirm(self.db, (*ticket[:-1], "other"), "wrong", verified=True)
        h.confirm(self.db, ticket, "receipt", verified=True)
        self.assertEqual(h.notices(self.db, new), {"directory": "pending", "old": "confirmed"})
        following = replace(self.trial, prior=new, candidate="third", evidence="trial-4")
        newer = h.transfer(self.db, following, **{**self.grant, "decision": "change-3"})
        self.assertEqual(newer.term, 3)
        with self.assertRaisesRegex(ValueError, "stale"):
            h.reserve(self.db, new, "directory", sender_authorized=True)


if __name__ == "__main__":
    unittest.main()
