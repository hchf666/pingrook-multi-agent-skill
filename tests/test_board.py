"""Offline board tests. All records, endpoints and handoffs are temporary and fictional."""

import copy
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlsplit

from test_system import APP, example, load, run

sys.path.insert(0, str(APP / "scripts"))

from board import EXAMPLE, checkpoint, normalize, safe_route, snapshot  # noqa: E402
from board_server import server  # noqa: E402
from launch import suggest  # noqa: E402


class Board(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.project = self.tmp / "record.json"
        self.routes = self.tmp / "private.json"
        self.record = load(EXAMPLE)
        self.save()

    def save(self):
        self.project.write_text(json.dumps(self.record), encoding="utf-8")

    def start(self, source=None, **options):
        http, url = server(source or self.project, **options)
        self.addCleanup(http.server_close)
        thread = threading.Thread(target=http.serve_forever, args=(0.03,), daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(http.shutdown)
        self.url = urlsplit(url)

    def get(self, key="data", headers=None, method="GET", expected=200):
        conn = HTTPConnection(self.url.hostname, self.url.port, timeout=5)
        try:
            uri = key if key.startswith("/") else self.url.path + key
            conn.request(method, uri, headers=headers or {})
            response = conn.getresponse()
            self.assertEqual(response.status, expected)
            if expected == 200:
                self.assertEqual(response.getheader("Cache-Control"), "no-store")
                self.assertIsNone(response.getheader("Access-Control-Allow-Origin"))
                self.assertIn("frame-ancestors 'none'", response.getheader("Content-Security-Policy"))
            return response.read()
        finally:
            conn.close()

    def test_opt_in_and_separate_progress(self):
        self.assertFalse(suggest("parallel").extras)
        self.assertEqual(suggest("parallel", extras=frozenset({"board"})).missing(["team"]), {"board"})
        self.assertEqual(snapshot(EXAMPLE)["mode"], "example")
        view = snapshot(self.project)
        self.assertEqual((view["done"], view["total"]), (3, 9))
        self.assertEqual([s["state"] for s in view["stages"]],
                         ["done", "revision", "planned", "blocked", "later"])
        check, draft = view["stages"][1:3]
        first = check["steps"][1]["ideas"][0]
        second = draft["steps"][0]["ideas"][0]
        self.assertEqual(first["from"], second["from"])
        self.assertEqual(first["decision"]["verdict"], "keep")
        self.assertNotIn("decision", second)
        self.assertEqual(check["steps"][2]["ideas"][0]["decision"]["verdict"], "drop")
        self.assertEqual(draft["done"], 0)
        self.assertEqual(load(self.project), self.record)

    def test_user_decisions_and_progress_are_independent(self):
        self.assertNotIn("validation", suggest("parallel").extras)
        self.assertEqual(suggest("parallel", extras=frozenset({"validation"})).missing(["team"]),
                         {"validation"})
        view = snapshot(self.project)
        items = {s["id"]: s for g in view["stages"] for s in g["steps"]}
        self.assertNotIn("review", items["audience"])
        self.assertEqual({k: s["review"]["signal"] for k, s in items.items() if "review" in s},
                         {"method": "approved", "count": "sample", "wording": "stale",
                          "preference": "direction", "limit": "read", "compose": "pending"})
        self.assertEqual(items["count"]["review"]["result"]["verdict"], "supported")
        self.assertEqual(items["wording"]["review"]["version"], "1")
        self.assertEqual(items["wording"]["rev"], 2)
        self.assertNotIn("accept", items["wording"])
        self.assertTrue(items["compose"]["paper"])
        self.assertTrue(items["compose"]["preference"])
        self.assertFalse("result" in items["compose"]["review"])
        # An approved action can be pending, and completed work can lack a user decision.
        task = self.record["stages"][2]["steps"][0]
        task["decision"] = dict(kind="approved", source="user", via="lead", ref="ok",
                                terms=copy.deepcopy(task["plan"]))
        self.save()
        self.assertEqual(snapshot(self.project)["stages"][2]["steps"][0]["review"]["signal"], "sample")
        self.assertEqual(snapshot(self.project)["done"], 3)
        task["plan"]["effort"] = "two days"
        self.save()
        self.assertEqual(snapshot(self.project)["stages"][2]["steps"][0]["review"]["signal"], "stale")

    def test_revision_or_unverified_origin_can_never_show_as_approved(self):
        item = self.record["stages"][1]["steps"][1]
        item["decision"]["terms"] = copy.deepcopy(item["plan"])
        for state, source, via, expected in [
            ("revision", "user", "lead", "stale"), ("review", "lead", "lead", "pending"),
            ("review", "user", "editor", "pending"), ("review", "withdrawn", "lead", "withdrawn"),
            ("review", "user", "lead", "approved")
        ]:
            item["state"] = state
            item["decision"].update(source=source, via=via)
            self.save()
            self.assertEqual(snapshot(self.project)["stages"][1]["steps"][1]["review"]["signal"],
                             expected)
        del item["decision"]["kind"]
        with self.assertRaisesRegex(ValueError, "decision kind"):
            normalize(copy.deepcopy(self.record))

    def test_probe_bound_to_original_task_and_accepted_revision(self):
        for change in ({"unknown": ""}, {"observed": ""}, {"ref": ""}, {"rev": 2},
                       {"approval": "elsewhere"}, {"verdict": "ok"}, {"task": "method"}):
            rec = copy.deepcopy(self.record)
            rec["stages"][1]["steps"][0]["decision"]["result"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                normalize(rec)
        for key in ("item", "version", "project", "lead"):
            rec = copy.deepcopy(self.record)
            rec["stages"][1]["steps"][0]["plan"][key] = "wrong"
            with self.subTest(key=key), self.assertRaises(ValueError):
                normalize(rec)

    def test_returned_check_keeps_only_the_historical_reference(self):
        step = self.record["stages"][1]["steps"][0]
        step.update(state="revision", rev=2)
        step["plan"]["version"] = "2"
        del step["accept"]
        self.save()
        view = snapshot(self.project)
        self.assertEqual(view["done"], 2)
        review = view["stages"][1]["steps"][0]["review"]
        self.assertEqual(review["signal"], "stale")
        self.assertEqual(review["ref"], step["decision"]["ref"])
        self.assertNotIn("result", review)
        self.assertEqual(load(self.project), self.record)

    def test_no_unearned_completion_or_dangling_notes(self):
        for change in ({"rev": 2}, {"evidence": ""}, {"accept": None},
                       {"accept": {"by": "missing", "rev": 1}}, {"id": "count"},
                       {"state": "planned"}, {"owner": "missing"}):
            rec = copy.deepcopy(self.record)
            rec["stages"][0]["steps"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                normalize(rec)
        self.record["notes"][0]["targets"].append("lost")
        with self.assertRaises(ValueError):
            normalize(self.record)

    def test_old_artifact_without_approval_stays_unverified(self):
        item = self.record["stages"][0]["steps"][0]
        del item["accept"]
        item["state"] = "unknown"
        self.save()
        view = snapshot(self.project)
        self.assertEqual(view["done"], 2)
        self.assertEqual(view["stages"][0]["state"], "unknown")
        self.assertTrue(view["stages"][0]["steps"][0]["evidence"])

    def test_no_invented_percentage_when_nothing_is_defined(self):
        self.record.update(stages=[self.record["stages"][-1]], notes=[])
        self.save()
        self.assertEqual(snapshot(self.project)["total"], 0)
        self.record["status"] = "done"
        self.save()
        with self.assertRaises(ValueError):
            snapshot(self.project)

    def test_live_changes_recovery_and_project_boundary(self):
        self.start()
        original = json.loads(self.get())
        self.project.write_text("{", encoding="utf-8")
        self.get(expected=409)
        self.record["stages"][1]["steps"][1]["owner"] = "verify"
        self.record["stages"][1]["steps"][1]["next"] = "Check new source"
        self.save()
        fresh = json.loads(self.get())
        self.assertEqual(original["stages"][0], fresh["stages"][0])
        self.assertEqual(fresh["stages"][1]["steps"][1]["owner"], "verify")
        self.record["project"] = "different"
        self.save()
        self.get(expected=409)

    def test_only_explicit_routes_to_a_matching_identity(self):
        target = "https://chat.invalid/fictional"
        directory = dict(project=self.record["project"], people={
            "editor": {"name": self.record["people"]["editor"], "url": target}
        })
        self.routes.write_text(json.dumps(directory), encoding="utf-8")
        self.assertEqual(snapshot(self.project)["routes"], {})
        self.start(routes=self.routes)
        self.assertEqual(json.loads(self.get())["routes"], {"editor": target})
        self.record["people"]["editor"] = "New reviewer"
        self.save()
        self.assertEqual(json.loads(self.get())["routes"], {})
        with self.assertRaises(ValueError):
            snapshot(EXAMPLE, self.routes)
        directory["project"] = "other"
        self.routes.write_text(json.dumps(directory), encoding="utf-8")
        self.get(expected=409)
        for bad in ("javascript:alert(1)", "file:///local", "https://a@b/c",
                    "https://a/b?message=stop", "codex://threads/bad/extra", "data:hello"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                safe_route(bad)

    def test_only_read_only_views_are_served(self):
        self.start()
        self.assertEqual(self.url.hostname, "127.0.0.1")
        self.get("/", expected=404)
        self.get("../record.json", expected=404)
        self.get("board.py", expected=404)
        self.get(headers={"Host": "foreign.invalid"}, expected=404)
        self.get(headers={"Origin": "https://other.invalid"}, expected=404)
        self.get(headers={"Sec-Fetch-Site": "cross-site"}, expected=404)
        self.get(method="POST", expected=501)
        self.assertIn(b"stageTrack", self.get(""))
        self.assertIn(b".stage-track", self.get("board.css"))
        self.assertIn(b"function stepList", self.get("board.js"))
        self.assertTrue(self.get("pingrook.ico").startswith(bytes([0, 0, 1, 0])))
        self.assertEqual(load(self.project), self.record)

    def test_existing_custom_view_and_work_survive_two_starts(self):
        view = self.tmp / "local-ui"
        shutil.copytree(APP / "board", view)
        with (view / "index.html").open("a", encoding="utf-8") as page:
            page.write("<!-- custom view -->")
        old = {p: p.read_bytes() for p in self.tmp.rglob("*") if p.is_file()}
        for _ in range(2):
            self.start(view=view)
            self.assertIn(b"custom view", self.get(""))
            self.assertEqual(json.loads(self.get())["done"], 3)
        self.assertEqual(old, {p: p.read_bytes() for p in self.tmp.rglob("*") if p.is_file()})

    def test_legacy_checkpoint_changes_with_no_extra_files(self):
        out = self.tmp / "legacy"
        run([APP, "demo", "release", "--out", out, "--pause-after", "7"], self.tmp, code=2)
        original = {p: p.read_bytes() for p in out.iterdir()}
        self.start(out)
        first = json.loads(self.get())
        self.assertEqual((first["status"], first["done"], first["total"]), ("paused", 1, 3))
        self.assertEqual(len(first["stages"]), 2)
        notes = first["stages"][0]["steps"][0]
        self.assertEqual((notes["state"], notes["owner"], notes["rev"]), ("revision", "tester", 2))
        self.assertNotIn("Kite 2.4 keeps", str(first))
        self.assertNotIn("sender_pid", str(first))
        self.assertEqual(original, {p: p.read_bytes() for p in out.iterdir()})
        run([APP, "resume", out], self.tmp)
        self.assertEqual(json.loads(self.get())["done"], 3)
        forged = load(out / "state.json")
        forged["jobs"]["notes"]["draft"] = "replacement"
        with self.assertRaises(ValueError):
            checkpoint(forged)

    def test_distinct_research_run_and_step_name_collision(self):
        config = example("study")
        config["tasks"]["level-1"] = config["tasks"].pop("abstract")
        f = self.tmp / "pilot.json"
        f.write_text(json.dumps(config), encoding="utf-8")
        out = self.tmp / "pilot"
        run([APP, "run", f, "--out", out], self.tmp)
        result = snapshot(out)
        self.assertEqual((result["done"], result["total"]), (2, 2))
        self.assertNotIn("level-1", [s["id"] for s in result["stages"]])

    @unittest.skipUnless(os.name == "nt", "Windows shortcut")
    def test_windows_shortcut_is_opt_in_and_never_overwritten(self):
        link = self.tmp / "Project board.lnk"
        cmd = [APP, "board", self.project, "--shortcut", link]
        run(cmd, self.tmp)
        original = link.read_bytes()
        self.assertIn("pingrook.ico".encode("utf-16le"), original)
        run(cmd, self.tmp, code=1)
        self.assertEqual(original, link.read_bytes())
