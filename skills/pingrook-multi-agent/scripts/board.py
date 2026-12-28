"""Read-only project view. Accept explicit project records or verified runner checkpoints."""

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from audit import verify
from brief import awaiting_submission
from contract import fields, names, read, require, root, string, validate_plan
from review import hold_label, last_change
from scope import current_blocks, latest, mismatch, validate_entry, validate_result

HOME = Path(__file__).resolve().parents[1]
EXAMPLE = HOME / "examples" / "board.json"
STATES = ("blocked", "unknown", "revision", "review", "active", "planned", "done")


def identifier(value):
    require(isinstance(value, str) and re.fullmatch("[a-z][a-z0-9_-]{0,47}", value), "bad ID")
    return value


def checkpoint(state):
    """Dependency levels for existing runs. Do not send drafts or private facts to the page."""
    verify(state)
    c, jobs = state["config"], state["jobs"]
    zh = c.get("locale") == "zh"
    team, tasks, lead = c["team"], c["tasks"], root(c)
    reasons = current_blocks(state)
    events = {}
    for entry in state["events"]:
        if entry.get("task") and "id" in entry:
            events[entry["task"], entry["attempt"]] = entry
    levels = {}

    def depth(key):
        if key not in levels:
            levels[key] = 1 + max((depth(k) for k in tasks[key].get("needs", [])), default=0)
        return levels[key]

    groups = {}
    for key, task in tasks.items():
        level = depth(key)
        j = jobs[key]
        owner, phase, rev = task["owner"], j["phase"], j["attempt"]
        event = events.get((key, rev))
        proof = ""
        if event:
            proof = f"#{event['seq']} · {event['kind']} · {event['sender']} → {event['target']}"
        step = dict(id=key, title=j["brief"], rev=rev, evidence=proof)
        required = list(task.get("require", []))
        changed = last_change(j["history"])
        if changed and "expect" in changed:
            required.append("另核改题条件，见退修记录" if zh else "Check changed terms in the revision")
        step["check"] = " · ".join(required) or (
            "由指定验收人核对任务目标" if zh else "Reviewer checks the task goal"
        )
        if phase == "done":
            require(event and event["kind"] == "accept", "missing final acceptance")
            step["accept"] = dict(by=event["sender"], rev=rev)
            status, action = "done", ("已验收，无需重复启动" if zh else "Accepted. Do not restart.")
        elif key in reasons:
            status, action = "blocked", reasons[key]
        elif phase == "held":
            status, owner, action = "blocked", j["reviewer"], hold_label(j, zh)
        elif phase == "exhausted" or (task.get("hold") and key not in state["cleared"]):
            status, action = "blocked", (state["reason"] or ("核对审批" if zh else "Check approval"))
        elif phase == "answer":
            owner = j["pending"]["target"]
            status, action = "active", ("答复原问题" if zh else "Answer the open question")
        elif phase == "review":
            owner = j["reviewer"]
            status, action = "review", ("核对本次交稿" if zh else "Review this submission")
        elif phase == "ready":
            needs = [d for d in task.get("needs", []) if jobs[d]["phase"] != "done"]
            status, action = "planned", ("等待派单" if zh else "Await assignment")
            if needs:
                action = ("等前置验收 " if zh else "Await acceptance of ") + ", ".join(needs)
        elif phase == "submit":
            owner = j["sender"]
            status, action = "active", ("交给验收人" if zh else "Deliver to the reviewer")
        else:
            status, action = "active", ("继续本轮工作" if zh else "Continue this attempt")
        if rev > 1 and awaiting_submission(j, task["owner"]) and status != "blocked":
            status = "revision"
            action = ("新版待交 · " if zh else "Awaiting revision · ") + action
        step.update(state=status, next=action, owner=owner)
        groups.setdefault(level, []).append(step)

    prefix = "level-"
    if any(prefix + str(i) in tasks for i in groups):
        prefix = "generated-dependency-level-number-"
    stages = [
        dict(id=prefix + str(i), title=("依赖层级 " if zh else "Dependency level ") + str(i),
             owner=lead, steps=groups[i])
        for i in sorted(groups)
    ]
    fingerprint = hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()[:16]
    return dict(project="run-" + fingerprint, goal=c["goal"], locale=c.get("locale", "en"),
                people={k: v["role"] for k, v in team.items()}, stages=stages,
                status=state["status"], reason=state["reason"])


def decision_view(step, plan, entry, owner, *, returned=False):
    """Project the decision separately from work status. No inference from acceptance."""
    reason = mismatch(plan, entry, owner=owner)
    signal = {"read only": "read", "direction only": "direction",
              "internal acceptance only": "pending", "withdrawn": "withdrawn",
              "": "approved"}.get(reason, "pending")
    if reason.startswith("changed ") or (entry and (returned or step["state"] == "revision")):
        signal = "stale"
    if signal == "approved" and plan["stage"] == "sample":
        signal = "sample"
    view = {"signal": signal, "plan": plan}
    if entry:
        view.update(ref=entry["ref"], via=entry["via"], version=entry["terms"]["version"])
        if signal == "direction" and "choice" in entry:
            view["choice"] = entry["choice"]
        if signal == "sample" and "result" in entry:
            view["result"] = entry["result"]
    step["review"] = view


def project_decision(step, project):
    """Live projections bind one proposal to this project, step and revision."""
    if "plan" not in step:
        require("decision" not in step and "paper" not in step and "preference" not in step,
                "missing decision plan")
        return
    plan = step.pop("plan")
    validate_plan(plan)
    require(plan["project"] == project["project"] and plan["item"] == step["id"]
            and plan["version"] == str(step["rev"]) and plan["lead"] in project["people"],
            "plan must identify this project, step, revision and lead")
    for key in ("preference", "paper"):
        if key in step:
            string(step[key])
    owner = project.get("lead", plan["lead"])
    entry = step.pop("decision", None)
    if entry is not None:
        validate_entry(entry)
        require("kind" in entry or entry["source"] != "user", "specify decision kind")
        if "result" in entry:
            original = entry["terms"]
            if original["version"] != plan["version"]:
                # An archived result may remain on the source record. Never project it as current.
                require(original["project"] == project["project"] and original["item"] == step["id"]
                        and original["version"].isdecimal()
                        and 0 < int(original["version"]) < step["rev"], "bad result history")
                validate_result(original, entry, owner, step["id"], int(original["version"]))
            else:
                rev = step["rev"] if step["state"] == "done" else None
                validate_result(plan, entry, owner, step["id"], rev)
    decision_view(step, plan, entry, owner)


def normalize(project):
    fields(project, ["project", "goal", "people", "stages"],
           ["locale", "notes", "status", "reason", "lead"])
    people = project["people"]
    identifier(project["project"])
    string(project["goal"])
    names(people, 1000)
    if "lead" in project:
        require(project["lead"] in people, "unknown project lead")
    for label in people.values():
        string(label, 180)
    language = project.get("locale", "en")
    require(language in ("en", "zh"), "unknown language")
    stages = project["stages"]
    require(type(stages) is list and stages, "provide at least one stage")
    targets, done, total = {}, 0, 0

    def register(item, index):
        key = identifier(item["id"])
        require(key not in targets, "duplicate stage or step ID")
        string(item["title"])
        require(item["owner"] in people, "unknown owner")
        targets[key] = (item, index)

    # The input is a private copy. Derived counts and decisions are never written back.
    for index, stage in enumerate(stages):
        fields(stage, ["id", "title", "owner", "steps"], ["next"])
        register(stage, index)
        steps = stage["steps"]
        require(type(steps) is list, "steps must be a list")
        if not steps or "next" in stage:
            string(stage.get("next"))
        for step in steps:
            fields(step, ["id", "title", "owner", "check", "state", "next"],
                   ["rev", "evidence", "accept", "plan", "decision", "paper", "preference"])
            register(step, index)
            string(step["check"], 30000)
            string(step["next"], 12000)
            rev = step.setdefault("rev", 1)
            require(type(rev) is int and rev > 0, "bad revision")
            require(step["state"] in STATES, "unknown step state")
            if "evidence" in step and step["evidence"] != "":
                string(step["evidence"], 12000)
            if step["state"] == "done":
                approval = step.get("accept")
                fields(approval, ["by", "rev"])
                string(step.get("evidence"), 12000)
                require(approval["by"] in people and type(approval["rev"]) is int
                        and approval["rev"] == rev, "acceptance must match this revision")
            else:
                require("accept" not in step, "remove superseded acceptance")
            project_decision(step, project)
        count = sum(step["state"] == "done" for step in steps)
        done += count
        total += len(steps)
        kinds = {step["state"] for step in steps}
        stage["done"] = count
        if not steps:
            stage["state"] = "later"
        elif count == len(steps):
            stage["state"] = "done"
        elif kinds == {"planned", "done"}:
            stage["state"] = "active"
        else:
            stage["state"] = next(key for key in STATES if key in kinds)

    notes = project.get("notes", [])
    require(type(notes) is list, "notes must be a list")
    for note in notes:
        fields(note, ["from", "ref", "text", "targets"], ["decisions"])
        source = note["from"]
        string(note["ref"])
        string(note["text"])
        links, decisions = note["targets"], note.get("decisions", {})
        require(source in targets and type(links) is list and links
                and len(links) == len(set(links)) and set(links) <= targets.keys(),
                "unknown or duplicate suggestion target")
        require(type(decisions) is dict and decisions.keys() <= set(links), "unrelated decision")
        for key in links:
            item = targets[key][0]
            entry = {"from": source, "ref": note["ref"], "text": note["text"]}
            if key in decisions:
                choice = decisions[key]
                fields(choice, ["by", "verdict", "reason"])
                require(choice["by"] in people and choice["verdict"] in ("keep", "drop"),
                        "bad suggestion decision")
                string(choice["reason"])
                entry["decision"] = choice
            item.setdefault("ideas", []).append(entry)
    status = project.get("status", "open")
    require(status in ("open", "paused", "running", "freezing", "unconfirmed", "done", "new"),
            "invalid project status")
    if status == "done":
        require(done == total and all(s["steps"] for s in stages), "unfinished project")
    reason = project.get("reason", "")
    require(isinstance(reason, str), "bad status reason")
    return dict(project=project["project"], goal=project["goal"], locale=language,
                stages=stages, people=people, done=done, total=total, status=status, reason=reason)


def safe_route(value):
    """Only a separately supplied private directory can enable conversation navigation."""
    string(value, 2048)
    require(value.isascii() and not re.search(r"[\s\\\x00-\x1f\x7f]", value), "bad route")
    url = urlsplit(value)
    require(url.hostname and "@" not in url.netloc and not url.query and not url.fragment,
            "expected a direct conversation link without credentials or parameters")
    if url.scheme == "codex":
        require(url.netloc == "threads" and re.fullmatch(r"/[A-Za-z0-9_-]+", url.path),
                "invalid conversation link")
    else:
        require(url.scheme == "https" and re.fullmatch("[A-Za-z0-9.-]+", url.netloc)
                and len(url.path) > 1, "only HTTPS conversation links are supported")
    return value


def snapshot(source, routes=None):
    source = Path(source)
    if source.is_dir():
        state = read(source / "state.json")
        raw = checkpoint(state)
        mode = "run"
    else:
        raw = read(source)
        mode = "example" if source.resolve() == EXAMPLE.resolve() else "project"
    data = normalize(raw)
    data.update(mode=mode, routes={})
    if mode == "run":
        c, entries = state["config"], latest(state["events"])
        for stage in data["stages"]:
            for step in stage["steps"]:
                name = c["tasks"][step["id"]].get("plan")
                if name:
                    job = state["jobs"][step["id"]]
                    decision_view(step, c["plans"][name], entries.get(name), root(c),
                                  returned=job["phase"] == "exhausted")
    if routes is not None:
        require(mode == "project", "attach routes only to a real project record")
        directory = read(routes)
        fields(directory, ["project", "people"])
        require(directory["project"] == data["project"], "wrong route project")
        require(type(directory["people"]) is dict, "expected route directory")
        for key, route in directory["people"].items():
            fields(route, ["name", "url"])
            if key in data["people"] and data["people"][key] == route["name"]:
                data["routes"][key] = safe_route(route["url"])
    return data
