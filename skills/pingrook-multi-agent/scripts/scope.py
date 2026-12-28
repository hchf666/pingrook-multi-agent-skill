"""Compare declared work with current decisions. This module cannot authenticate a user."""

from contract import fields, require, root, string, validate_plan


def validate_entry(entry):
    fields(entry, ["source", "via", "ref", "terms"], ["kind", "choice", "result"])
    for key in ("source", "via", "ref"):
        string(entry[key])
    validate_plan(entry["terms"])
    if "kind" in entry:
        require(entry["kind"] in ("read", "direction", "internal", "approved"),
                "unknown decision kind")
    if "choice" in entry:
        require(entry.get("kind") == "direction", "choice is only a preference")
        string(entry["choice"])


def validate_result(plan, entry, owner, task, rev):
    """A measurement belongs to one accepted attempt under this exact grant."""
    result = entry["result"]
    fields(result, ["task", "rev", "approval", "ref", "observed", "unknown", "verdict"])
    require("question" in plan and not mismatch(plan, entry, owner=owner),
            "a result needs matching check approval")
    require(result["task"] == task and type(result["rev"]) is int and result["rev"] == rev
            and result["approval"] == entry["ref"], "result needs the accepted task and approval")
    for key in ("ref", "observed", "unknown"):
        string(result[key])
    require(result["verdict"] in ("supported", "failed", "unclear"), "unknown check outcome")


def validate_snapshot(c, snapshot, versions=None):
    """One current entry per plan. An entry describes evidence, never a tool permission."""
    plans = c.get("plans", {})
    require(type(snapshot) is dict, "expected a decision map")
    require(snapshot.keys() <= plans.keys(), "unknown plan in decision map")
    for name, entry in snapshot.items():
        validate_entry(entry)
        if "result" in entry:
            task = next((k for k, t in c["tasks"].items() if t.get("plan") == name), None)
            validate_result(plans[name], entry, root(c), task, (versions or {}).get(task))


def verify_check_refs(c, events, upcoming=None):
    """Bind a reported observation to the grant in force at assignment."""
    checks = {name for name, plan in c.get("plans", {}).items() if "question" in plan}
    if not checks:
        return
    grants = {}

    def check(entries):
        for key, entry in entries.items():
            if "result" in entry:
                require(grants.get(key) == (entry["via"], entry["ref"]),
                        "result must cite the original check approval")

    current = {}
    for event in events:
        if event["kind"] == "boot":
            current = event.get("decisions", {})
            check(current)
        elif event["kind"] == "assign":
            key = c["tasks"][event["task"]].get("plan")
            if key in checks:
                grants[key] = current[key]["via"], current[key]["ref"]
    if upcoming is not None:
        check(upcoming)


def pending_check(c, entries):
    return next((key for key, plan in c.get("plans", {}).items()
                 if "question" in plan and "result" not in entries.get(key, {})), None)


def mismatch(plan, entry, *, owner):
    """Live callers must verify the original, current user decision before passing source=user."""
    if entry is None:
        return "missing"
    if entry["source"] == "notice":
        return "notified only"
    if entry["source"] == "withdrawn":
        return "withdrawn"
    if entry["source"] != "user":
        return "no user approval"
    if entry["via"] not in (plan["lead"], owner):
        return "wrong decision context"
    for field in ("project", "item", "version", "stage", "scope", "effort", "stop", "lead", "question"):
        if plan.get(field) != entry["terms"].get(field):
            return "changed " + field
    # Older snapshots already defined source=user as an explicit grant.
    if "kind" not in entry and "question" not in plan:
        return ""
    if entry.get("kind") != "approved":
        return {"read": "read only", "direction": "direction only",
                "internal": "internal acceptance only"}.get(entry.get("kind"), "approval required")
    return ""


def accepted_versions(jobs):
    return {k: j["attempt"] for k, j in jobs.items() if j["phase"] == "done"}


def assigned_checks(c, key, decisions):
    """Evidence consumed at assignment, derived from that session's existing snapshot."""
    checks = {}
    for dep in c["tasks"][key].get("needs", []):
        plan = c["tasks"][dep].get("plan")
        if "question" in c.get("plans", {}).get(plan, {}):
            checks[dep] = decisions.get(plan, {}).get("result")
    return checks


def current_blocks(state):
    c, entries, assigned = state["config"], {}, {}
    if not any("question" in p for p in c.get("plans", {}).values()):
        return blocked(c, latest(state["events"]), accepted_versions(state["jobs"]))
    for event in state["events"]:
        if event["kind"] == "boot":
            entries = event.get("decisions", {})
        elif event["kind"] == "assign":
            key = event["task"]
            assigned[key] = assigned_checks(c, key, entries)
    return blocked(c, entries, accepted_versions(state["jobs"]), assigned=assigned)


def blocked(c, snapshot, versions=None, *, assigned=None):
    """Only affected plans and their consumers wait, even across a session boundary."""
    validate_snapshot(c, snapshot, versions)
    versions = versions or {}
    owner = root(c)
    reasons = {
        name: mismatch(plan, snapshot.get(name), owner=owner)
        for name, plan in c.get("plans", {}).items()
    }
    waiting = {}
    for key, task in c["tasks"].items():
        name = task.get("plan")
        if name and reasons[name]:
            waiting[key] = f"{name} / {reasons[name]}"
            continue
        for dep in task.get("needs", []):
            parent = c["tasks"][dep].get("plan")
            if dep in versions and "question" in c.get("plans", {}).get(parent, {}):
                result = snapshot.get(parent, {}).get("result", {})
                outcome = result.get("verdict", "missing")
                if outcome != "supported":
                    waiting[key] = f"{dep} check result / {outcome}"
                    break
                previous = (assigned or {}).get(key, {})
                if dep in previous and previous[dep] != result:
                    waiting[key] = f"{dep} check evidence changed since assignment"
                    break
        for dep, expected in task.get("pins", {}).items():
            if dep in versions and versions[dep] != expected:
                waiting[key] = f"{dep} needs v{expected}, accepted v{versions[dep]}"
                break
    while True:
        changed = False
        for key, task in c["tasks"].items():
            if key in waiting:
                continue
            for dep in task.get("needs", []):
                if dep in waiting:
                    waiting[key] = f"dependency {dep} / {waiting[dep]}"
                    changed = True
                    break
        if not changed:
            return waiting


def input_view(state, key, recipient, actual, *, authorized=False, frozen=True, blind=True):
    """Read one authorized worker's inputs from a verified state. Never dispatch or grant rights."""
    if authorized is not True or blind is not False:
        return {"status": "hidden"}
    c, jobs = state["config"], state["jobs"]
    task = c["tasks"].get(key)
    if not task or not task.get("needs") or recipient not in c["team"]:
        return {"status": "hidden"}
    job = jobs[key]
    rights = c["team"][recipient]["allow"]
    author = recipient == task["owner"] and "work" in rights
    reviewing = (job["phase"] == "review" and recipient == job.get("reviewer")
                 and "review" in rights)
    if not author and not reviewing:
        return {"status": "hidden"}
    if frozen is not False or state["status"] != "running":
        return {"status": "hold"}
    if (job["phase"] not in ("ready", "plan", "work", "review")
            or any(j["phase"] in ("held", "exhausted") or
                   (c["tasks"][k].get("hold") and k not in state["cleared"])
                   for k, j in jobs.items() if j["phase"] != "done")):
        return {"status": "hold"}
    if key in current_blocks(state) or type(actual) is not dict:
        return {"status": "hold"}
    events = {e["id"]: e for e in state["events"] if "id" in e}
    receipts = {e["task"]: e for e in events.values() if e["kind"] == "accept"}
    entries, inputs = latest(state["events"]), {}
    for dep in task["needs"]:
        source, parent = jobs[dep], c["tasks"][dep]
        receipt = receipts.get(dep)
        if (source["phase"] != "done" or not receipt
                or receipt["sender"] != parent.get("accept_at", root(c))
                or receipt["attempt"] != source["attempt"]):
            return {"status": "hold"}
        submitted = events.get(receipt["reply_to"])
        if (not submitted or submitted["task"] != dep
                or submitted["attempt"] != receipt["attempt"]
                or submitted["body"] != source["draft"] or actual.get(dep) != source["draft"]):
            return {"status": "hold"}
        name = parent.get("plan")
        plan = c.get("plans", {}).get(name, {})
        item = dict(rev=source["attempt"], receipt=receipt["seq"],
                    scope=plan.get("scope", source["brief"]))
        if plan:
            item.update(version=plan["version"], stage=plan["stage"], stop=plan["stop"])
        if "question" in plan:
            result = entries[name]["result"]
            item.update(question=plan["question"], ref=result["ref"],
                        observed=result["observed"], unknown=result["unknown"])
        inputs[dep] = item
    return {"status": "matched", "inputs": inputs}


def latest(events):
    return next((e.get("decisions", {}) for e in reversed(events) if e["kind"] == "boot"), {})
