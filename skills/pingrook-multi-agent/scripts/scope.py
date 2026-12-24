"""Compare declared work with current decisions. This module cannot authenticate a user."""

from contract import fields, require, root, string, validate_plan


def validate_snapshot(c, snapshot):
    """One current entry per plan. An entry describes evidence, never a tool permission."""
    plans = c.get("plans", {})
    require(type(snapshot) is dict, "expected a decision map")
    require(snapshot.keys() <= plans.keys(), "unknown plan in decision map")
    for entry in snapshot.values():
        fields(entry, ["source", "via", "ref", "terms"])
        for k in ("source", "via", "ref"):
            string(entry[k])
        validate_plan(entry["terms"])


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
    for field in ("project", "item", "version", "stage", "scope", "effort", "stop", "lead"):
        if plan[field] != entry["terms"][field]:
            return "changed " + field
    return ""


def accepted_versions(jobs):
    return {k: j["attempt"] for k, j in jobs.items() if j["phase"] == "done"}


def blocked(c, snapshot, versions=None):
    """Only affected plans and their consumers wait, even across a session boundary."""
    validate_snapshot(c, snapshot)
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


def latest(events):
    return next((e.get("decisions", {}) for e in reversed(events) if e["kind"] == "boot"), {})
