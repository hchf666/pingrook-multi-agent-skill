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

from actions import load_adapter  # noqa: E402
from audit import report, verify  # noqa: E402
from cli import lock  # noqa: E402
from contract import validate  # noqa: E402
from scope import blocked  # noqa: E402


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
        report = (self.dest / "review.html").read_text(encoding="utf-8")
        self.assertIn("谁在等谁", report)
        self.assertIn("数据核验 (analyst)", report)
        self.assertIn("已全部验收", report)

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

    def test_scoped_contacts(self):
        c = example()
        c["team"]["ops"]["facts"]["Rollback"] = "Rollback via an out-of-scope source."
        c["tasks"]["notes"]["peers"] = ["tester"]
        s = self.start(c)
        self.assertEqual([e["target"] for e in s["events"] if e["kind"] == "ask"], ["tester"])
        s["config"]["tasks"]["notes"]["peers"] = []
        with self.assertRaisesRegex(ValueError, "peer outside"):
            verify(s)

    def test_denied_peers(self):
        for peers in ([], ["ops"], ["missing"], ["editor"], None, ["tester", "tester"]):
            c = example()
            c["tasks"]["brief"]["peers"] = peers
            with self.subTest(peers=peers), self.assertRaises(ValueError):
                validate(c)
        c = example()
        c["tasks"]["notes"]["peers"] = []
        s = self.start(c, code=2)
        self.assertFalse(any(e["kind"] == "ask" for e in s["events"]))
        self.assertIn("revision cap", s["reason"])

    def test_plugin_cannot_widen_task_route(self):
        plugin = self.base / "other.py"
        plugin.write_text(
            "def plan(ctx):\n"
            "    ctx['task']['peers'] = ['ops']\n"
            "    return [{'kind':'ask','text':'check','to':'ops'}]\n",
            encoding="utf-8",
        )
        c = example()
        c["tasks"]["notes"]["peers"] = ["tester"]
        c["limits"]["width"] = 1
        s = self.start(c, "--plugin", plugin, code=1)
        self.assertIn("peer outside task scope", s["reason"])
        self.assertFalse(any(e["kind"] == "ask" for e in s["events"]))

    def test_brief_is_read_only_and_resolves_once(self):
        s = self.start(example(), "--pause-after", "7", code=2)
        checkpoint = (self.dest / "state.json").read_bytes()
        q = next(e for e in s["events"] if e["kind"] == "ask")
        result = self.cli("brief", self.dest)
        self.assertIn(b"notes v2", result)
        self.assertIn(b"writer awaits tester", result)
        self.assertIn(b"4/4", result)
        self.assertEqual((self.dest / "state.json").read_bytes(), checkpoint)
        html = (self.dest / "review.html").read_text(encoding="utf-8")
        self.assertIn("writer awaits <a href='#peer-tester'>tester</a>", html)
        self.assertIn(f"href='#e{q['seq']}'", html)
        s["jobs"]["notes"]["pending"]["body"]["to"] = "ops"
        with self.assertRaisesRegex(ValueError, "unmatched pending"):
            verify(s)
        self.cli("resume", self.dest)
        result = self.cli("brief", self.dest)
        self.assertNotIn(b"awaits", result)
        self.assertNotIn(b"Stop receipts", result)
        self.assertEqual(result.count(f"#{q['seq']} answered by tester".encode()), 1)

    def delivery_card(self, html=None):
        page = html or (self.dest / "review.html").read_text(encoding="utf-8")
        return page.split("<h2>Deliverables</h2>", 1)[-1].split("<h2>交付结果</h2>")[-1].split(
            "</section>", 1
        )[0]

    def test_revision_requires_its_own_receipt(self):
        c = example()
        c["tasks"] = {"notes": c["tasks"]["notes"]}
        s = self.start(c, "--pause-after", "5", code=2)
        job = s["jobs"]["notes"]
        self.assertEqual((job["attempt"], job["phase"]), (2, "plan"))
        first = next(e for e in s["events"] if e["kind"] == "submit")
        self.assertEqual(job["history"][0]["draft"], first["body"])
        card = self.delivery_card()
        self.assertNotIn(first["body"], card)
        self.assertIn(f"href='#e{first['seq']}'>v1</a>", card)
        self.assertIn("Awaiting submission", card)
        self.assertIn(b"notes v2", self.cli("brief", self.dest))
        self.assertEqual(job["draft"], "")
        self.assertTrue({"reference", "reviewer", "sender"}.isdisjoint(job))

        # Work has finished, but the author's process has not sent its draft.
        self.cli("resume", self.dest, "--pause-after", "4", code=2)
        job = self.state()["jobs"]["notes"]
        self.assertEqual((job["phase"], job["sender"]), ("submit", "writer"))
        self.assertIn("Rollback", job["draft"])
        self.assertNotIn("<pre>", self.delivery_card())
        self.assertIn("Awaiting submission", self.delivery_card())

        # First delivery, supervisor handoff and final acceptance use the same v2.
        for phase in ("review", "submit"):
            self.cli("resume", self.dest, "--pause-after", "1", code=2)
            self.assertEqual(self.state()["jobs"]["notes"]["phase"], phase)
            self.assertIn("Rollback", self.delivery_card())
            self.assertNotIn("Awaiting submission", self.delivery_card())
        self.cli("resume", self.dest)
        final = self.state()
        self.assertEqual(final["status"], "done")
        self.assertEqual([e["attempt"] for e in final["events"] if e["kind"] == "submit"], [1, 2])
        self.assertIn("Rollback", self.delivery_card())
        # Even a populated checkpoint cannot supply a missing or mismatched receipt.
        final["jobs"]["notes"]["draft"] = first["body"]
        card = self.delivery_card(report(final))
        self.assertIn("Check submission receipt", card)
        self.assertNotIn("<pre>", card)
        with self.assertRaisesRegex(ValueError, "unmatched output"):
            verify(final)

    def test_old_checkpoint_draft_is_only_history(self):
        c = example()
        c["locale"] = "zh"
        c["tasks"] = {"notes": c["tasks"]["notes"]}
        c["tasks"]["notes"]["input"] = ["<draft&1>"]
        s = self.start(c, "--pause-after", "7", code=2)
        j = s["jobs"]["notes"]
        first = next(e for e in s["events"] if e["kind"] == "submit")
        j.update(draft=first["body"], sender="writer", reviewer="editor", reference=first["id"])
        saved = self.dest / "state.json"
        saved.write_text(json.dumps(s), encoding="utf-8")
        before = saved.read_bytes()
        self.cli("brief", self.dest)
        self.assertEqual(saved.read_bytes(), before)
        html = report(s)
        self.assertIn("新版待交", self.delivery_card(html))
        self.assertNotIn("&lt;draft", self.delivery_card(html))
        self.assertIn("&lt;draft&amp;1&gt;", html.split("id='trace'>")[1])
        self.cli("resume", self.dest, "--pause-after", "1", code=2)
        revised = self.state()["jobs"]["notes"]
        self.assertEqual((revised["phase"], revised["draft"]), ("work", ""))
        self.assertEqual(revised["history"], j["history"])
        self.assertNotIn("reference", revised)
        self.cli("resume", self.dest)
        self.assertIn("Rollback", self.delivery_card())

    def test_exhausted_revision_has_history_and_no_phantom_next_version(self):
        c = example()
        c["tasks"] = {"notes": c["tasks"]["notes"]}
        c["tasks"]["notes"]["peers"] = []
        s = self.start(c, code=2)
        self.assertEqual(s["jobs"]["notes"]["phase"], "exhausted")
        card = self.delivery_card()
        for i in range(1, 4):
            self.assertIn(f">v{i}</a>", card)
        self.assertNotIn("v4", card)
        self.assertNotIn("<pre>", card)
        self.assertIn("Revision cap", card)

    def test_stale_verdict_and_duplicate_reply(self):
        s = self.start(example())
        bad = copy.deepcopy(s)
        old = next(e for e in bad["events"] if e["kind"] == "submit" and e["task"] == "notes")
        accepted = next(e for e in bad["events"] if e["kind"] == "accept" and e["task"] == "notes")
        accepted["reply_to"] = old["id"]
        with self.assertRaisesRegex(ValueError, "stale reference"):
            verify(bad)
        bad = copy.deepcopy(s)
        i = next(i for i, e in enumerate(bad["events"]) if e["kind"] == "answer")
        again = dict(bad["events"][i], id="late-answer")
        bad["events"].insert(i + 1, again)
        for seq, event in enumerate(bad["events"], 1):
            event["seq"] = seq
        with self.assertRaisesRegex(ValueError, "unpaired reply"):
            verify(bad)
        bad = copy.deepcopy(s)
        next(e for e in bad["events"] if e["kind"] == "handoff")["body"] = "new content"
        with self.assertRaisesRegex(ValueError, "unreviewed handoff"):
            verify(bad)

    def test_brief_missing_stop(self):
        s = self.start(example(), "--pause-after", "0", code=2)
        s["status"] = "freezing"
        s["events"].pop()
        missing = s["events"].pop()["sender"]
        (self.dest / "state.json").write_text(json.dumps(s), encoding="utf-8")
        out = self.cli("brief", self.dest)
        self.assertIn(b"3/4", out)
        self.assertIn(f"Missing receipt {missing}".encode(), out)
        self.assertIn(b"Root confirmation pending", out)

    def card_flags(self):
        return ("--plugin", APP / "examples/card.py",
                "--decisions", APP / "examples/card-approved.json")

    def test_neighbors_return_same_slice_and_recheck_the_exact_preview(self):
        s = self.start(example("card"), *self.card_flags())
        events = [e for e in s["events"] if "id" in e]
        asks = [e for e in events if e["kind"] == "challenge"]
        original = json.loads(s["jobs"]["source"]["draft"])
        self.assertEqual(len(asks), 2)
        self.assertEqual({(e["sender"], e["target"]) for e in asks},
                         {("analyst", "writer"), ("writer", "analyst")})
        self.assertTrue(all(json.loads(e["body"]["text"])["source"] == original for e in asks))
        self.assertNotIn("A,A,B", json.dumps(events))
        for ask in asks:
            reply, = [e for e in events if e.get("reply_to") == ask["id"]]
            patch = json.loads(s["jobs"][ask["task"]]["draft"])
            self.assertEqual((reply["sender"], reply["body"]), (patch["author"], patch["value"]))
        job = s["jobs"]["combined"]
        self.assertEqual(json.loads(job["draft"]),
                         {"revision": "r2", "visits": "3 visits", "caption": "2 people"})
        checks = [e for e in events if e["kind"] == "ask"]
        self.assertEqual({e["target"] for e in checks}, {"analyst", "writer"})
        self.assertTrue(all(e["body"]["text"] == job["draft"] for e in checks))
        self.assertEqual(job["sender"], "editor")
        self.assertEqual(job["phase"], "done")
        # A reply concerning a different version cannot support this preview.
        adapter = load_adapter(APP / "examples/card.py")
        ctx = dict(task=s["config"]["tasks"]["combined"], discussion=job["discussion"],
                   dependencies={k: s["jobs"][k]["draft"] for k in ("source", "caption", "visits")})
        self.assertEqual(adapter.assemble(ctx), job["draft"])
        ctx["discussion"][0]["message"]["text"] = s["jobs"]["source"]["draft"]
        self.assertIn("blocked", json.loads(adapter.assemble(ctx)))

    def test_check_the_export_under_changed_conditions_before_reuse(self):
        # Both contributors approved the fields. The independent reviewer checks the line a
        # reader actually receives. No claim about human preference follows from this fixture.
        for width, compact, passed in ((19, False, True), (18, False, False),
                                       (18, True, True), (17, True, True)):
            with self.subTest(width=width, compact=compact):
                tag = f"card-{width}-{compact}"
                self.dest = self.base / tag
                c, d = example("card"), example("card-approved")
                c["tasks"]["combined"]["input"].update(columns=width, compact=compact)
                c["plans"]["preview"].update(version=tag, scope=f"Check one export / {tag}")
                d["preview"].update(terms=c["plans"]["preview"], ref="approved-" + tag)
                grant = self.base / (tag + ".json")
                grant.write_text(json.dumps(d), encoding="utf-8")
                s = self.start(c, "--plugin", APP / "examples/card.py", "--decisions", grant,
                               code=0 if passed else 2)
                j = s["jobs"]["combined"]
                self.assertEqual([q["reply"] for q in j["discussion"]], ["pass", "pass"])
                self.assertEqual(j["reviewer"], "desk")
                self.assertEqual(j["phase"], "done" if passed else "held")
                expected = "3 visits/2 people" if compact else "3 visits / 2 people"
                self.assertEqual(json.loads(j["draft"])["line"], expected[:width])
                if not passed:
                    self.assertIn("clips a label", j["feedback"])
                # The source is a direct and an indirect input. Charge its calls only once.
                line = self.cli("brief", self.dest, "--cost", "combined").splitlines()[0]
                self.assertIn(b"tasks incl. inputs 4", line)
                self.assertIn(f"calls reserved {s['spent']} ".encode(), line)
                self.assertIn(b"internally accepted" if passed else b"not accepted", line)

    def test_one_contributor_can_use_several_skills_without_reading_private_events(self):
        c = example("card")
        c["team"]["writer"]["skills"].append("audit_count")
        c["team"]["analyst"]["facts"]["events"] = "A,B,A,C"
        s = self.start(c, *self.card_flags())
        draft = json.loads(s["jobs"]["combined"]["draft"])
        self.assertEqual((draft["visits"], draft["caption"]), ("4 visits", "3 people"))
        self.assertNotIn("A,B,A,C", json.dumps(s["events"]))

    def test_duplicate_counting_roles_do_not_cover_wording(self):
        c = example("card")
        c["team"]["writer"]["skills"] = ["audit_count"]
        c["tasks"]["visits"]["skill"] = "audit_count"
        s = self.start(c, *self.card_flags(), code=2)
        self.assertIn("distinct counting and wording", s["jobs"]["source"]["feedback"])
        self.assertFalse(any(e["kind"] == "challenge" for e in s["events"]))

    def test_card_requires_current_scope_and_contact_permission(self):
        c = example("card")
        c["team"]["writer"]["allow"].remove("contact")
        s = self.start(c, "--plugin", APP / "examples/card.py", code=2)
        self.assertEqual(s["spent"], 0)
        self.cli("resume", self.dest, *self.card_flags(), code=2)
        s = self.state()
        self.assertIn("Missing contact permission", s["jobs"]["source"]["feedback"])
        self.assertFalse(any(e["kind"] in ("ask", "challenge") for e in s["events"]))

    def test_solo_is_a_read_only_self_check(self):
        out = self.cli("solo")
        self.assertIn(b"North=2, South=1", out)
        self.assertIn(b"no independent review", out)
        self.assertNotIn(b"online", out)
        self.assertEqual(list(self.base.iterdir()), [])
        bad = self.base / "bad.json"
        for task in (dict(example("solo"), expected="North=3"),
                     dict(example("solo"), plan="preview"),
                     dict(example("solo"), skill="assemble"), example("card")):
            bad.write_text(json.dumps(task), encoding="utf-8")
            self.cli("solo", bad, code=1)
        self.cli("solo", "--plugin", APP / "examples/card.py", code=2)

    def test_two_hops_then_author_reads_note_after_restart(self):
        c = example("relay")
        plugin = APP / "examples/relay.py"
        s = self.start(c, "--plugin", plugin, "--pause-after", "3", code=2)
        # A delivery receipt without an answer cannot prove understanding.
        messages = [e for e in s["events"] if e.get("task") == "relay"]
        self.assertEqual([(e["sender"], e["target"]) for e in messages],
                         [("desk", "editor"), ("editor", "writer")])
        ask = messages[1]
        self.assertEqual(json.loads(ask["body"]["text"])["example"], "table")
        self.assertEqual(s["jobs"]["relay"]["phase"], "answer")
        self.cli("resume", self.dest, "--plugin", plugin, "--pause-after", "9", code=2)
        s = self.state()
        reply, = [e for e in s["events"] if e["kind"] == "answer"]
        self.assertEqual((reply["sender"], reply["reply_to"]), ("writer", ask["id"]))
        self.assertEqual(json.loads(reply["body"])["would_accept"], ["text", "table"])
        self.assertEqual(s["jobs"]["note"]["phase"], "done")
        note = json.loads(s["jobs"]["note"]["draft"])
        self.assertEqual(note["ref"], "F7")
        self.assertEqual(note["optional_layout"], "table")
        self.assertEqual(s["jobs"]["notice"]["phase"], "ready")
        self.cli("resume", self.dest, "--plugin", plugin)
        s = self.state()
        self.assertEqual(s["status"], "done")
        work = [e for e in s["events"] if e.get("task")]
        self.assertFalse(any("planner" in (e["sender"], e["target"]) for e in work))
        self.assertEqual(sum(e["kind"] == "ask" for e in work), 1)
        self.assertEqual([(e["task"], e["session"]) for e in work
                          if e["sender"] == "writer" and e["kind"] == "submit"],
                         [("note", 2), ("notice", 3)])
        self.assertEqual(s["jobs"]["notice"]["draft"], c["tasks"]["notice"]["input"][1])

    def test_example_mistaken_for_mandate_stops_before_recording(self):
        c = example("relay")
        c["team"]["writer"]["facts"]["acceptable_layouts"] = "table"
        s = self.start(c, "--plugin", APP / "examples/relay.py", code=2)
        self.assertEqual(s["jobs"]["relay"]["phase"], "held")
        self.assertIn("example became a layout requirement", s["jobs"]["relay"]["feedback"])
        self.assertTrue(any(e["kind"] == "answer" for e in s["events"]))
        self.assertFalse(any(e.get("task") in ("note", "notice") for e in s["events"]))

    def test_saved_note_does_not_prove_artifact_passed(self):
        c = example("relay")
        c["tasks"]["notice"]["input"] = ["Please register by Friday 17:00."]
        s = self.start(c, "--plugin", APP / "examples/relay.py", code=2)
        self.assertEqual(s["jobs"]["note"]["phase"], "done")
        self.assertEqual(s["jobs"]["notice"]["phase"], "held")
        self.assertIn("lacks a required fact", s["jobs"]["notice"]["feedback"])
        self.assertFalse(any(e["kind"] == "handoff" for e in s["events"]))

    def test_change_source_changes_selection_with_same_candidates(self):
        c = example("relay")
        c["tasks"]["relay"]["goal"] = "F8 | Must include Friday 17:00 | Example layout table"
        s = self.start(c, "--plugin", APP / "examples/relay.py")
        self.assertEqual(json.loads(s["jobs"]["note"]["draft"])["ref"], "F8")
        self.assertEqual(s["jobs"]["notice"]["draft"], c["tasks"]["notice"]["input"][0])

    def test_global_hold_precedes_partial_approval(self):
        c = example("catalog")
        c["tasks"]["packet"]["hold"] = True
        sample = APP / "examples/sample-only.json"
        s = self.start(c, "--decisions", sample, code=2)
        self.assertEqual(s["spent"], 0)
        self.assertEqual(s["reason"], "approval needed for packet")
        self.assertFalse(any(e["kind"] == "assign" for e in s["events"]))
        self.assertIn(b"Approval required", self.cli("brief", self.dest))
        self.cli("resume", self.dest, "--clear", "packet", "--decisions", sample, code=2)
        jobs = self.state()["jobs"]
        self.assertEqual({k for k, j in jobs.items() if j["phase"] == "done"}, {"proof", "counts"})

    def test_sample_only_keeps_independent_work_moving(self):
        sample = APP / "examples/sample-only.json"
        s = self.start(example("catalog"), "--decisions", sample, code=2)
        self.assertEqual({k for k, j in s["jobs"].items() if j["phase"] == "done"},
                         {"proof", "counts"})
        for k in ("edition", "packet"):
            self.assertEqual(s["jobs"][k]["phase"], "ready")
            self.assertFalse(any(e.get("task") == k for e in s["events"]))
        output = self.cli("brief", self.dest)
        self.assertIn(b"notified only", output)
        self.assertIn(b"matched via editor", output)
        self.assertIn(b"Stop before distribution", output)
        self.assertEqual(s["spent"], 6)
        # A legacy hold flag, extra budget or recovery cannot authorize new scope.
        self.cli("resume", self.dest, "--clear", "edition", code=1)
        self.cli("resume", self.dest, "--recover", "--more", "1", code=2)
        self.assertEqual(self.state()["spent"], 6)
        self.assertIn(b"missing", self.cli("brief", self.dest))
        self.cli("resume", self.dest, "--decisions", APP / "examples/catalog-approved.json")
        s = self.state()
        self.assertEqual(s["status"], "done")
        self.assertEqual(s["spent"], 12)
        self.assertEqual(sum(e["kind"] == "assign" for e in s["events"]), 4)

    def test_user_decision_in_lead_chat_needs_no_owner_reapproval(self):
        c = example("catalog")
        approvals = example("catalog-approved")
        self.assertEqual(approvals["edition"]["via"], "editor")
        self.assertEqual(blocked(c, approvals), {})
        approvals["edition"]["via"] = "desk"
        self.assertEqual(blocked(c, approvals), {})
        approvals["edition"]["via"] = "writer"
        self.assertEqual(set(blocked(c, approvals)), {"edition", "packet"})
        approvals["edition"]["via"] = "editor"
        for source in ("lead", "ticket", "notice", "silence", "withdrawn", "quoted_user"):
            approvals["edition"]["source"] = source
            with self.subTest(source=source):
                self.assertEqual(set(blocked(c, approvals)), {"edition", "packet"})

    def test_one_check_requires_approval_and_a_supported_result_before_use(self):
        from board import snapshot
        c, d = example("catalog"), example("catalog-approved")
        plan, entry = c["plans"]["proof"], d["proof"]
        plan["question"] = "Does one row show a count beside the item?"
        entry["terms"] = plan.copy()
        path = self.base / "evidence.json"

        def save():
            path.write_text(json.dumps(d), encoding="utf-8")

        def proof():
            return next(s for g in snapshot(self.dest)["stages"] for s in g["steps"]
                        if s["id"] == "proof")

        self.assertEqual(set(blocked(c, d)), {"proof", "edition", "packet"})
        for kind in ("internal", "read", "direction"):
            entry["kind"] = kind
            self.assertEqual(set(blocked(c, d)), {"proof", "edition", "packet"})
        save()
        state = self.start(c, "--decisions", path, code=2)
        self.assertEqual(state["jobs"]["counts"]["phase"], "done")
        self.assertFalse(any(e.get("task") == "proof" for e in state["events"]))
        self.assertEqual(proof()["review"]["signal"], "direction")
        self.assertIn(b"direction only", self.cli("brief", self.dest))
        entry["kind"] = "approved"
        for field in ("question", "version", "scope", "effort", "stop"):
            entry["terms"][field] += " changed"
            self.assertIn("proof", blocked(c, d))
            entry["terms"] = plan.copy()
        result = dict(task="proof", rev=1, approval=entry["ref"], ref="proof row 1",
                      observed="Camera | 2 available", unknown="Readability was not tested.",
                      verdict="supported")
        entry["result"] = result
        save()
        self.cli("resume", self.dest, "--decisions", path, code=1)
        self.assertEqual(self.state(), state)
        del entry["result"]
        save()
        self.cli("resume", self.dest, "--decisions", path, code=2)
        s = self.state()
        self.assertEqual(s["jobs"]["proof"]["draft"], result["observed"])
        self.assertEqual(s["jobs"]["edition"]["phase"], "ready")
        self.assertEqual(proof()["review"]["signal"], "sample")
        self.assertIn(b"check result / missing", self.cli("brief", self.dest))
        entry["result"] = result
        for verdict in ("unclear", "failed"):
            result["verdict"] = verdict
            self.assertEqual(set(blocked(c, d, {"proof": 1})), {"edition", "packet"})
        result["verdict"] = "supported"
        d["edition"]["kind"] = "read"
        save()
        self.cli("resume", self.dest, "--decisions", path, code=2)
        self.assertEqual(self.state()["spent"], s["spent"])
        self.assertEqual(proof()["review"]["result"], result)
        self.assertIn(result["unknown"].encode(), self.cli("brief", self.dest))
        d["edition"]["kind"] = "approved"
        save()
        self.cli("resume", self.dest, "--decisions", path)
        final = self.state()
        self.assertEqual(final["status"], "done")
        self.assertEqual(sum(e.get("task") == "proof" and e["kind"] == "assign"
                             for e in final["events"]), 1)

    def test_new_evidence_holds_only_prior_consumers_and_their_dependents(self):
        from board import snapshot
        from scope import input_view

        c, d = example("catalog"), example("catalog-approved")
        plan, grant = c["plans"]["proof"], d["proof"]
        plan["question"] = "Can the item count be checked on one row?"
        grant.update(terms=plan.copy(), kind="approved")
        c["plans"]["inventory"] = dict(c["plans"]["edition"], scope="Independent count")
        c["tasks"]["counts"]["plan"] = "inventory"
        path = self.base / "decisions.json"

        def save():
            path.write_text(json.dumps(d), encoding="utf-8")

        save()
        s = self.start(c, "--decisions", path, code=2)
        self.assertEqual(s["jobs"]["proof"]["phase"], "done")
        result = dict(task="proof", rev=1, approval=grant["ref"], ref="row-check",
                      observed=s["jobs"]["proof"]["draft"], unknown="Legibility",
                      verdict="supported")
        grant["result"] = result
        save()
        self.cli("resume", self.dest, "--decisions", path, "--pause-after", "1", code=2)
        assigned = self.state()
        self.assertEqual(assigned["jobs"]["edition"]["phase"], "plan")
        self.assertEqual(assigned["jobs"]["counts"]["phase"], "ready")
        active = dict(assigned, status="running")
        actual = {"proof": result["observed"]}
        flags = dict(authorized=True, frozen=False, blind=False)
        view = input_view(active, "edition", "writer", actual, **flags)
        evidence = view["inputs"]["proof"]
        self.assertEqual(evidence["scope"], plan["scope"])
        self.assertEqual(evidence["ref"], result["ref"])
        self.assertEqual(evidence["unknown"], result["unknown"])
        self.assertEqual(evidence["observed"], actual["proof"])
        self.assertNotIn("approval", evidence)
        self.assertEqual(input_view(active, "edition", "reader", actual, **flags),
                         {"status": "hidden"})
        d["inventory"] = dict(d["edition"], terms=c["plans"]["inventory"], ref="inventory-check")
        grant["result"] = dict(result, ref="replacement")
        save()
        self.cli("resume", self.dest, "--decisions", path, code=2)
        paused = self.state()
        self.assertEqual(paused["jobs"]["counts"]["phase"], "done")
        self.assertEqual(paused["jobs"]["edition"], assigned["jobs"]["edition"])
        self.assertEqual(input_view(dict(paused, status="running"), "edition",
                                    "writer", actual, **flags), {"status": "hold"})
        self.assertEqual(paused["jobs"]["packet"]["phase"], "ready")
        self.assertIn(b"evidence changed since assignment", self.cli("brief", self.dest))
        steps = {x["id"]: x for g in snapshot(self.dest)["stages"] for x in g["steps"]}
        self.assertEqual({k for k, v in steps.items() if v["state"] == "blocked"},
                         {"edition", "packet"})
        for change in ({"unknown": "Duration"}, {"observed": "Different observation"}):
            grant["result"] = dict(result, **change)
            save()
            self.cli("resume", self.dest, "--decisions", path, code=2)
            self.assertEqual(self.state()["spent"], paused["spent"])
        grant["result"] = result
        save()
        self.cli("resume", self.dest, "--decisions", path)
        final = self.state()
        self.assertEqual(final["status"], "done")
        last = next(e for e in reversed(final["events"]) if e["kind"] == "boot")
        last["decisions"]["proof"]["result"]["ref"] = "rewritten"
        with self.assertRaisesRegex(ValueError, "unapproved"):
            verify(final)

    def test_standalone_check_waits_for_an_observation_on_its_actual_grant(self):
        c = example("catalog")
        c["tasks"] = {"proof": c["tasks"]["proof"]}
        c["plans"] = {"proof": c["plans"]["proof"]}
        c["plans"]["proof"]["question"] = "Can a reader spot the item?"
        path = self.base / "check.json"
        entry = dict(kind="approved", via="editor", source="user", ref="approval-a",
                     terms=c["plans"]["proof"].copy())
        path.write_text(json.dumps({"proof": entry}), encoding="utf-8")
        state = self.start(c, "--decisions", path, code=2)
        self.assertEqual(state["reason"], "check result pending for proof")
        entry["ref"] = "approval-b"
        entry["result"] = dict(task="proof", rev=1, approval="approval-b", ref="row-first",
                               observed="Camera appears first.", unknown="Reader response",
                               verdict="unclear")
        path.write_text(json.dumps({"proof": entry}), encoding="utf-8")
        self.cli("resume", self.dest, "--decisions", path, code=1)
        self.assertEqual(self.state(), state)
        entry["ref"] = entry["result"]["approval"] = "approval-a"
        path.write_text(json.dumps({"proof": entry}), encoding="utf-8")
        self.cli("resume", self.dest, "--decisions", path)
        closed = self.state()
        self.assertEqual(closed["spent"], state["spent"])
        self.assertEqual(closed["status"], "done")
        closed["events"][0]["decisions"]["proof"]["ref"] = "approval-c"
        with self.assertRaisesRegex(ValueError, "original check approval"):
            verify(closed)

    def test_check_cannot_retry_or_expand_to_another_task(self):
        c, d = example("catalog"), example("catalog-approved")
        c["plans"]["proof"]["question"] = "Is a unit visible?"
        d["proof"].update(kind="approved", terms=c["plans"]["proof"].copy())
        c["tasks"]["counts"]["plan"] = "proof"
        with self.assertRaisesRegex(ValueError, "exactly one"):
            validate(c)
        del c["tasks"]["counts"]["plan"]
        c["tasks"]["proof"]["require"] = ["unit missing"]
        path = self.base / "one-check.json"
        path.write_text(json.dumps(d), encoding="utf-8")
        s = self.start(c, "--decisions", path, code=2)
        self.assertEqual(s["jobs"]["proof"]["phase"], "exhausted")
        self.assertEqual(s["jobs"]["proof"]["attempt"], 1)
        self.assertEqual(s["jobs"]["edition"]["phase"], "ready")
        self.cli("resume", self.dest, "--more", "2", "--decisions", path, code=2)
        self.assertEqual(self.state()["spent"], s["spent"])

    def test_same_start_comparison_covers_only_one_extra_round(self):
        c = example("catalog")
        c["limits"]["revisions"] = 0
        baseline = c["tasks"]["counts"]["input"]
        sample = c["plans"]["proof"]
        c["plans"], c["tasks"] = {}, {}
        for n in (2, 3):
            key = f"round{n}"
            c["plans"][key] = dict(
                sample, scope=f"Round {n} only / inventory-v1 / lines-v1 vs counts-v1 / one pass each",
                stop="Report both results and stop",
            )
            for owner, skill in (("writer", "lines"), ("reader", "counts")):
                c["tasks"][f"{skill}{n}"] = {
                    "owner": owner, "skill": skill, "goal": "Show the camera inventory",
                    "input": baseline.copy(), "plan": key, "accept_at": "editor",
                }

        approved = dict(source="user", via="editor", ref="fictional-round-2",
                        terms=c["plans"]["round2"])
        path = self.base / "one-round.json"
        path.write_text(json.dumps({"round2": approved}), encoding="utf-8")
        self.start(c, "--decisions", path, "--pause-after", "2", code=2)
        self.cli("resume", self.dest, "--decisions", path, code=2)
        s = self.state()
        rows = s["jobs"]["lines2"]["draft"].splitlines()
        grouped = s["jobs"]["counts2"]["draft"]
        self.assertEqual(rows, baseline)
        self.assertEqual(grouped, "Camera=2, Tripod=1")
        self.assertEqual(rows.count("Camera"), 2)
        self.assertEqual(s["spent"], 6)

        # Reusing the decision under another plan name must not extend it.
        path.write_text(json.dumps({"round2": approved, "round3": approved}), encoding="utf-8")
        self.cli("resume", self.dest, "--decisions", path, "--more", "8", code=2)
        self.assertIn(b"changed scope", self.cli("brief", self.dest))
        s = self.state()
        self.assertEqual(s["spent"], 6)
        self.assertFalse(any(e.get("task") in ("lines3", "counts3") for e in s["events"]))

    def test_prior_scope_does_not_extend(self):
        c = example("catalog")
        for field, replacement in (
            ("project", "another"), ("item", "another"), ("version", "1"),
            ("stage", "sample"), ("scope", "one line"), ("stop", "before assembly"),
            ("effort", "half an hour"), ("lead", "desk"),
        ):
            decisions = example("catalog-approved")
            decisions["edition"]["terms"][field] = replacement
            with self.subTest(field=field):
                reasons = blocked(c, decisions)
                self.assertIn("changed " + field, reasons["edition"])
                self.assertEqual(set(reasons), {"edition", "packet"})

    def test_handoff_cannot_resume_from_stale_ticket(self):
        approved = APP / "examples/catalog-approved.json"
        initial = self.start(example("catalog"), "--decisions", approved,
                             "--pause-after", "3", code=2)
        self.assertEqual(initial["jobs"]["proof"]["phase"], "submit")
        old = example("catalog-approved")
        old["proof"]["terms"]["version"] = "1"
        stale = self.base / "old.json"
        stale.write_text(json.dumps(old), encoding="utf-8")
        self.cli("resume", self.dest, "--decisions", stale, "--recover", code=2)
        s = self.state()
        self.assertEqual(s["jobs"]["proof"], initial["jobs"]["proof"])
        self.assertEqual(s["jobs"]["counts"]["phase"], "done")
        self.assertIn(b"changed version", self.cli("brief", self.dest))
        self.assertFalse(any(e.get("task") == "proof" and e["session"] == 2 for e in s["events"]))
        self.cli("resume", self.dest, "--decisions", approved)
        self.assertEqual(self.state()["status"], "done")

    def test_integration_rechecks_even_completed_inputs(self):
        c = example("catalog")
        # Use a dedicated integration plan to stop immediately before assembly.
        c["plans"]["merge"] = dict(c["plans"]["edition"], scope="Assemble locally")
        c["tasks"]["packet"]["plan"] = "merge"
        s = self.start(c, "--decisions", APP / "examples/catalog-approved.json", code=2)
        self.assertEqual(s["jobs"]["edition"]["phase"], "done")
        self.assertEqual(s["jobs"]["packet"]["phase"], "ready")
        d = example("catalog-approved")
        d["merge"] = dict(d["edition"], terms=c["plans"]["merge"], ref="local-merge")
        d["edition"]["source"] = "withdrawn"
        decisions = self.base / "changes.json"
        decisions.write_text(json.dumps(d), encoding="utf-8")
        self.cli("resume", self.dest, "--decisions", decisions, code=2)
        self.assertEqual(self.state()["spent"], s["spent"])
        self.assertIn(b"dependency edition", self.cli("brief", self.dest))
        d["edition"]["source"] = "user"
        decisions.write_text(json.dumps(d), encoding="utf-8")
        self.cli("resume", self.dest, "--decisions", decisions)
        s = self.state()
        self.assertEqual(s["status"], "done")
        s["events"][0]["decisions"]["proof"]["source"] = "notice"
        with self.assertRaisesRegex(ValueError, "unapproved work message"):
            verify(s)

    def test_unknown_or_bypassed_plan(self):
        c = example("catalog")
        del c["tasks"]["packet"]["plan"]
        with self.assertRaisesRegex(ValueError, "gated input"):
            validate(c)
        c["tasks"]["packet"]["plan"] = "old"
        with self.assertRaisesRegex(ValueError, "unknown plan"):
            validate(c)
        with self.assertRaises(ValueError):
            blocked(example("catalog"), {"made_up": {}})

    def test_group_limit_keeps_other_teams_moving(self):
        c = example()
        c["limits"].update(width=3, groups={"editor": 1})
        c["team"]["other"] = copy.deepcopy(c["team"]["writer"])
        c["tasks"]["extra"] = dict(c["tasks"]["notes"], owner="other", require=[])
        s = self.start(c)
        batches = [e["calls"] for e in s["events"] if e["kind"] == "batch"]
        self.assertTrue(any("writer" in b and "tester" in b for b in batches))
        self.assertTrue(any("other" in b for b in batches))
        self.assertTrue(all(len({"editor", "writer", "other"}.intersection(b)) <= 1 for b in batches))
        self.assertEqual(s["status"], "done")
        bad = copy.deepcopy(s)
        calls = next(e["calls"] for e in bad["events"] if "writer" in e.get("calls", {}))
        calls["other"] = calls.pop("tester")
        with self.assertRaisesRegex(ValueError, "invalid batch"):
            verify(bad)
        calls["ops"] = calls.pop("other")
        with self.assertRaisesRegex(ValueError, "wrong batch worker"):
            verify(bad)

    def test_input_view_matches_the_accepted_content_and_hides_unrelated_work(self):
        from scope import input_view

        c = example()
        c["tasks"]["brief"]["pins"] = {"notes": 2}
        frozen = self.start(c, "--pause-after", "13", code=2)
        actual = {k: frozen["jobs"][k]["draft"] for k in ("notes", "checks")}
        flags = dict(authorized=True, frozen=False, blind=False)
        self.assertEqual(input_view(frozen, "brief", "editor", actual, **flags), {"status": "hold"})
        # Simulate the host's in-memory eligibility checks. Never edit the real checkpoint.
        s = copy.deepcopy(frozen)
        s["status"] = "running"

        def view(actor="editor", materials=actual, **overrides):
            return input_view(s, "brief", actor, materials, **{**flags, **overrides})

        expected = view()
        self.assertEqual(expected["status"], "matched")
        inputs = expected["inputs"]
        self.assertEqual(set(inputs), {"notes", "checks"})
        self.assertEqual(inputs["notes"]["rev"], 2)
        receipt = s["events"][inputs["notes"]["receipt"] - 1]
        self.assertEqual((receipt["kind"], receipt["task"], receipt["attempt"]),
                         ("accept", "notes", 2))
        self.assertEqual(inputs["notes"]["scope"], c["tasks"]["notes"]["goal"])
        self.assertEqual(view("tester"), {"status": "hidden"})
        self.assertEqual(view("owner"), {"status": "hidden"})
        self.assertEqual(view(authorized=False), {"status": "hidden"})
        self.assertEqual(view(blind=True), {"status": "hidden"})
        self.assertEqual(input_view(s, "brief", "editor", actual), {"status": "hidden"})
        self.assertEqual(view(frozen=True), {"status": "hold"})
        self.assertEqual(view(materials=dict(actual, notes="edited in place")), {"status": "hold"})
        self.assertEqual(view(materials={}), {"status": "hold"})
        s["config"]["tasks"]["brief"]["pins"]["notes"] = 1
        self.assertEqual(view(), {"status": "hold"})
        s["config"]["tasks"]["brief"]["pins"]["notes"] = 2
        s["jobs"]["notes"]["phase"] = "review"
        self.assertEqual(view(), {"status": "hold"})
        s["jobs"]["notes"]["phase"] = "done"
        s["jobs"]["brief"].update(phase="review", reviewer="owner")
        self.assertEqual(view("owner"), expected)
        receipt["attempt"] = 1
        self.assertEqual(view(), {"status": "hold"})
        self.assertEqual(self.state(), frozen)

    def test_input_evidence_reaches_the_author_and_reviewer_only(self):
        # Exercise actual workers and peer replies. No actor receives new messaging rights.
        plugin = self.base / "inspect_inputs.py"
        plugin.write_text(
            "import actions\n"
            "def inspect(ctx):\n"
            "    if ctx['task_id'] == 'brief':\n"
            "        assert ctx['me'] in ('editor', 'owner')\n"
            "        data = ctx['input_evidence']\n"
            "        assert set(data) == set(ctx['dependencies']) == {'notes', 'checks'}\n"
            "        assert data['notes']['rev'] == 2 and data['notes']['receipt'] > 0\n"
            "        assert 'Rollback' in ctx['dependencies']['notes']\n"
            "    else:\n"
            "        assert 'input_evidence' not in ctx\n"
            "def plan(ctx):\n"
            "    inspect(ctx)\n"
            "    return actions.plan(ctx)\n"
            "def answer(ctx):\n"
            "    assert 'input_evidence' not in ctx and 'dependencies' not in ctx\n"
            "    return actions.answer(ctx)\n"
            "def review(ctx):\n"
            "    inspect(ctx)\n"
            "    return actions.review(ctx)\n",
            encoding="utf-8",
        )
        c = example()
        s = self.start(c, "--plugin", plugin)
        self.assertEqual(s["config"], c)
        self.assertEqual(verify(s), 20)
        self.assertEqual(s["spent"], 16)

    def test_draft_pin_only_blocks_its_consumers_after_revision(self):
        c = example()
        c["tasks"]["brief"]["pins"] = {"notes": 1}
        c["tasks"]["copy"] = dict(c["tasks"]["checks"], needs=["brief"])
        c["tasks"]["archive"] = dict(c["tasks"]["checks"], needs=["notes"], pins={"notes": 2})
        s = self.start(c, code=2)
        self.assertEqual(s["jobs"]["notes"]["attempt"], 2)
        self.assertEqual(s["jobs"]["archive"]["phase"], "done")
        self.assertIn(b"notes needs v1, accepted v2", self.cli("brief", self.dest))
        self.assertIn(b"dependency brief", self.cli("brief", self.dest))
        self.cli("resume", self.dest, "--more", "1", code=2)
        resumed = self.state()
        self.assertEqual(resumed["spent"], s["spent"])
        self.assertFalse(any(e.get("task") in {"brief", "copy"} for e in resumed["events"]))
        resumed["config"]["tasks"]["archive"]["pins"]["notes"] = 1
        with self.assertRaisesRegex(ValueError, "unapproved"):
            verify(resumed)

    def test_secondary_work_never_spends_the_primary_budget(self):
        c = example()
        # Secondary work comes first in the input file.
        c["tasks"] = {"extra": dict(c["tasks"]["notes"], optional=True, require=[]),
                      "checks": c["tasks"]["checks"]}
        c["limits"]["budget"] = 5
        s = self.start(c, code=2)
        self.assertEqual(s["jobs"]["checks"]["phase"], "done")
        self.assertFalse(any(e.get("task") == "extra" for e in s["events"]))
        self.assertEqual(s["spent"], 4)
        self.assertIn("deferred optional", s["reason"])
        self.cli("resume", self.dest, "--more", "3")
        self.assertEqual(self.state()["status"], "done")

    def test_optional_limits_and_pins_are_checked(self):
        for groups in ({"ghost": 1}, {"editor": True}, {"editor": 0}, {"ops": 3}):
            c = example()
            c["limits"]["groups"] = groups
            with self.assertRaises(ValueError):
                validate(c)
        for pins in ({"other": 1}, {"notes": False}, {"notes": 0}):
            c = example()
            c["tasks"]["brief"]["pins"] = pins
            with self.assertRaises(ValueError):
                validate(c)
        c = example()
        c["tasks"]["notes"]["optional"] = True
        with self.assertRaisesRegex(ValueError, "required input"):
            validate(c)

    def test_cost(self):
        c = example()
        c["limits"]["budget"] = 4
        s = self.start(c, code=2)
        self.assertEqual(s["spent"], 4)
        self.assertEqual(s["reason"], "budget spent")
        self.cli("resume", self.dest, "--more", "12")
        self.assertEqual(self.state()["status"], "done")

    def test_output_cost_follows_dependencies_across_a_pause(self):
        s = self.start(example(), "--pause-after", "6", code=2)
        partial = self.cli("brief", self.dest, "--cost", "brief").splitlines()[0]
        self.assertIn(b"not accepted", partial)
        self.assertIn(f"calls reserved {s['spent']} ".encode(), partial)
        self.cli("resume", self.dest)
        before = {p.name: p.read_bytes() for p in self.dest.iterdir()}
        self.assertNotIn(b"rework calls", self.cli("brief", self.dest))
        line = self.cli("brief", self.dest, "--cost", "brief").splitlines()[0]
        self.assertIn(b"internally accepted", line)
        self.assertIn(b"tasks incl. inputs 3", line)
        self.assertIn(b"calls reserved 16", line)
        self.assertIn(b"returns 1", line)
        self.assertIn(b"rework calls 5", line)
        self.assertRegex(line, rb"elapsed incl\. waits [0-9]+\.[0-9]{3}s")
        line = self.cli("brief", self.dest, "--cost", "checks").splitlines()[0]
        self.assertIn(b"tasks incl. inputs 1", line)
        self.assertIn(b"calls reserved 4", line)
        self.assertIn(b"rework calls 0", line)
        self.cli("brief", self.dest, "--cost", "missing", code=1)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.dest.iterdir()})

    def test_unstarted_or_unreliable_clock_has_no_made_up_duration(self):
        from brief import elapsed

        s = self.start(example(), "--pause-after", "0", code=2)
        line = self.cli("brief", self.dest, "--cost", "brief").splitlines()[0]
        self.assertIn(b"calls reserved 0", line)
        self.assertTrue(line.endswith(b"?"))
        first = {"at": "2020-01-01T00:00:00+00:00"}
        later = {"at": "2020-01-01T00:02:00+00:00"}
        self.assertEqual(elapsed([first, later]), 120)
        for bad in ([later, first], [first, {}], [{"at": "now"}], [{"at": "2020-01-01"}]):
            self.assertIsNone(elapsed(bad))
        self.assertEqual(s["spent"], 0)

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

    def ferry(self, request, response, code, *, full_chain=False):
        plugin = self.base / "ferry.py"
        plugin.write_text(
            "def review(ctx):\n"
            "    if ctx['attempt'] == 1:\n"
            f"        return {dict(decision='revise', reason='Recheck', **request)!r}\n"
            "    if ctx['me'] == 'owner':\n"
            "        return dict(decision='accept', reason='Checked the same sign')\n"
            f"    return {dict(decision='accept', reason='B is present', **response)!r}\n",
            encoding="utf-8",
        )
        c = example()
        c["tasks"] = {"ferry": dict(goal="List departures", owner="writer", skill="lines",
                                    input=["B 11:20 18:40"], require=["B"],
                                    accept_at="owner" if full_chain else "editor")}
        return self.start(c, "--plugin", plugin, code=code)

    def test_recheck_replay_pauses_and_clear_cannot_approve(self):
        from board import snapshot

        state = self.ferry(dict(change="Only the last departure"), {}, 2)
        self.assertEqual(state["status"], "paused")
        job = state["jobs"]["ferry"]
        self.assertEqual(job["phase"], "held")
        self.assertEqual(job["draft"], job["history"][0]["draft"])
        self.assertEqual([h["decision"] for h in job["history"]], ["revise", "hold"])
        self.assertNotIn("accept", [e["kind"] for e in state["events"]])
        self.assertIn(b"Unchanged", self.cli("brief", self.dest))
        step = snapshot(self.dest)["stages"][0]["steps"][0]
        self.assertEqual((step["state"], step["owner"]), ("blocked", "editor"))
        self.assertIn("Unchanged", step["next"])
        self.assertNotIn("11:20", json.dumps(step))
        self.cli("resume", self.dest, "--clear", "ferry", "--plugin", self.base / "ferry.py", code=2)
        self.assertEqual(self.state()["jobs"]["ferry"]["phase"], "held")
        job["history"][0]["draft"] = "B"
        with self.assertRaisesRegex(ValueError, "review history"):
            verify(state)

    def test_recheck_reuse_for_matching_original_survives_handoff(self):
        request = dict(change="List both departures in order", expect=dict(include=["11:20", "18:40"]))
        state = self.ferry(request, dict(reuse="Matched the approved two entries in table A"),
                           0, full_chain=True)
        decisions = state["jobs"]["ferry"]["history"]
        self.assertEqual([r["decision"] for r in decisions], ["revise", "accept", "accept"])
        self.assertIn("reuse", decisions[1])
        html = (self.dest / "review.html").read_text(encoding="utf-8")
        self.assertIn(decisions[1]["reuse"], html)
        self.assertIn("include", html)
        self.assertNotIn("reuse", decisions[2])
        for event in state["events"]:
            if event["kind"] == "accept":
                event["body"].pop("reuse", None)
        with self.assertRaisesRegex(ValueError, "Unchanged"):
            verify(state)

    def test_recheck_ordinary_return_can_confirm_existing_text(self):
        state = self.ferry({}, {}, 0)
        self.assertEqual(state["jobs"]["ferry"]["phase"], "done")

    def test_recheck_explicit_exclusion_wins_over_reuse(self):
        state = self.ferry(dict(change="Only last departure", expect=dict(exclude=["11:20"])),
                           dict(reuse="See timetable"), 2)
        self.assertIn("fails", state["jobs"]["ferry"]["feedback"])

    def test_changed_brief_follows_the_actual_return_across_all_current_views(self):
        from board import snapshot
        from engine import Engine

        ext = ROOT / "extensions"
        c = load(ext / "field.json")
        flags = ("--plugin", ext / "bridge.py")
        s = self.start(c, *flags, "--pause-after", "7", code=2)
        old = c["tasks"]["wait"]["goal"]
        revised = next(e["body"]["change"] for e in s["events"] if e["kind"] == "revise")
        self.assertNotEqual(old, revised)
        self.assertEqual(s["jobs"]["wait"]["phase"], "plan")
        for stage in ("pending", "accepted"):
            with self.subTest(stage=stage):
                ctx = Engine(s, None, None).context("wait")
                self.assertEqual(ctx["task"]["goal"], revised)
                self.assertEqual(ctx["brief"], revised)
                self.assertEqual(ctx["task"]["require"], ["median=4"])
                self.assertEqual(ctx["expect"], {"include": ["range="]})
                self.assertEqual(s["config"], c)
                self.assertEqual(snapshot(self.dest)["stages"][0]["steps"][0]["title"], revised)
                html = (self.dest / "review.html").read_text(encoding="utf-8")
                self.assertIn(f"<h3>{revised}</h3>", html)
                self.assertNotIn(f"<h3>{old}</h3>", html)
                self.assertIn(old, html)
            if stage == "pending":
                self.cli("resume", self.dest, *flags)
                s = self.state()
        s["jobs"]["wait"]["brief"] = old
        with self.assertRaisesRegex(ValueError, "wrong current brief"):
            verify(s)
        s["jobs"]["wait"]["brief"] = revised
        next(e for e in s["events"] if e["kind"] == "assign")["body"] = revised
        with self.assertRaisesRegex(ValueError, "original brief"):
            verify(s)

    def test_retired_advice_stays_in_history_but_fresh_evidence_survives(self):
        plugin = self.base / "notice.py"
        plugin.write_text(
            "def plan(ctx):\n"
            "    return [dict(kind='ask', to='tester', text='basis?', topic=str(ctx['attempt']))]\n"
            "def review(ctx):\n"
            "    if ctx['attempt'] == 1:\n"
            "        return dict(decision='revise', reason='Layout retired',\n"
            "                    change='Keep deadline only')\n"
            "    return dict(decision='accept', reason='Confirmed')\n",
            encoding="utf-8",
        )
        c = example()
        c["team"]["tester"]["facts"] = {"1": "Use a grid", "2": "Friday"}
        c["tasks"] = {"notice": dict(goal="Try a grid", owner="writer", skill="lines",
                                     input=["Due date"], require=["Friday"], accept_at="editor")}
        s = self.start(c, "--plugin", plugin, "--pause-after", "7", code=2)
        self.assertEqual(s["jobs"]["notice"]["brief"], "Keep deadline only")
        self.cli("resume", self.dest, "--plugin", plugin)
        job = self.state()["jobs"]["notice"]
        self.assertIn("Use a grid", job["history"][0]["draft"])
        self.assertEqual(job["draft"], "Due date\nFriday")
        self.assertEqual(job["attempt"], 2)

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
        entry = (installed / "SKILL.md").read_text(encoding="utf-8")
        guide = (installed / "references/chat.md").read_text(encoding="utf-8")
        self.assertIn("(references/chat.md#first-assignment)", entry)
        self.assertIn("only anonymized material and blind instructions", entry)
        brief = guide.split("### First assignment", 1)[1].split("### ", 1)[0]
        for condition in (
            "本人实收的本轮派单", "同岗", "临时成员", "必用能力", "按需参考",
            "第一件独立交付", "验收人", "停止点", "旧示例不能当作当前任务",
            "盲评揭示前只发匿名材料和盲评说明",
        ):
            self.assertIn(condition, brief)
        self.cli("install", self.base / "skills", code=1)
        before = set(self.base.rglob("*"))
        output = run(["-X", "utf8", installed, "review-demo"], self.base)
        for expected in (b"Unchanged", b"informed", b"first_read_eligible", b"restore_and_recheck"):
            self.assertIn(expected, output)
        output = run(["-X", "utf8", installed, "review-demo", "--zh"], self.base).decode("utf8")
        self.assertIn("知情复核", output)
        self.assertIn("Bay B 18'", output)
        self.assertTrue(output.rstrip().endswith("'B 18:40'"))
        self.assertEqual(before, set(self.base.rglob("*")))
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
