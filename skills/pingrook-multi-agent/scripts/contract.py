"""Small, strict project format. Config data never names executable files."""

import json
import re
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _unique(pairs):
    data = {}
    for k, v in pairs:
        require(k not in data, f"duplicate key {k!r}")
        data[k] = v
    return data


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=_unique)


def fields(data, required, optional=()):
    require(type(data) is dict, "expected object")
    keys = set(data)
    require(not set(required) - keys, f"missing {set(required) - keys}")
    require(
        not keys.difference(required, optional),
        f"unknown keys {keys.difference(required, optional)}",
    )


def string(s, size=4000):
    require(
        isinstance(s, str) and s.strip() and len(s) <= size,
        f"expected non-empty text up to {size} characters",
    )
    return s


def strings(items):
    require(type(items) is list, "expected a list")
    for item in items:
        string(item)
    require(len(set(items)) == len(items), "duplicate list item")
    return items


def names(items, maximum):
    require(type(items) is dict and 1 <= len(items) <= maximum, f"expected 1..{maximum} entries")
    for name in items:
        require(re.fullmatch("[a-z][a-z0-9_-]{0,31}", name), f"bad identifier {name!r}")


def root(config):
    return next(k for k, v in config["team"].items() if v["lead"] is None)


def chain(config, member):
    while member is not None:
        yield member
        member = config["team"][member]["lead"]


def fits_batch(c, workers):
    """Charge each actual caller to every capped group in its reporting chain."""
    if len(workers) > c["limits"]["width"]:
        return False
    remaining = c["limits"].get("groups", {}).copy()
    for who in workers:
        require(who in c["team"], "unknown batch worker")
        for member in chain(c, who):
            if member in remaining:
                remaining[member] -= 1
                if remaining[member] < 0:
                    return False
    return True


def check_notes(notes, team, owner, peers=None):
    require(type(notes) is list and len(notes) <= 8, "up to eight contacts per plan")
    for note in notes:
        fields(note, ["to", "kind", "text"], ["topic"])
        require(note["to"] in team and note["to"] != owner, "invalid peer")
        require(peers is None or note["to"] in peers, "peer outside task scope")
        require(note["kind"] in ("ask", "challenge", "propose", "fyi"), "unknown contact type")
        string(note["text"])
        if "topic" in note:
            string(note["topic"])
    require(not notes or "contact" in team[owner]["allow"], f"{owner} lacks contact permission")
    for note in notes:
        if note["kind"] != "fyi":
            require("contact" in team[note["to"]]["allow"], f"{note['to']} cannot answer")
    return notes


def validate_plan(plan):
    fields(plan, ["project", "item", "version", "stage", "scope", "effort", "stop", "lead"],
           ["question"])
    for value in plan.values():
        string(value)
    require(plan["stage"] in ("sample", "production"), "unknown plan stage")
    require("question" not in plan or plan["stage"] == "sample", "a check requires a sample plan")


def revision_limit(c, task):
    plan = c.get("plans", {}).get(task.get("plan"), {})
    return 0 if "question" in plan else c["limits"]["revisions"]


def validate(c):
    required = ["goal", "intent", "bounds", "team", "gateways", "tasks", "limits"]
    fields(c, required, ["locale", "plans"])
    require(c.get("locale", "en") in ("zh", "en"), "unsupported locale")
    string(c["goal"])
    string(c["intent"])
    require(strings(c["bounds"]), "record at least one boundary")
    lim = c["limits"]
    fields(lim, ["budget", "revisions", "timeout", "width"], ["groups"])
    for k, low, high in [
        ("budget", 1, 1000000),
        ("revisions", 0, 20),
        ("timeout", 1, 600),
        ("width", 1, 16),
    ]:
        require(type(lim[k]) is int and low <= lim[k] <= high, f"invalid limit {k}")
    team = c["team"]
    names(team, 32)
    caps = lim.get("groups", {})
    require(type(caps) is dict and caps.keys() <= team.keys(), "unknown group")
    for cap in caps.values():
        require(type(cap) is int and 1 <= cap <= lim["width"], "invalid group width")
    for i, m in team.items():
        fields(m, ["role", "lead", "skills", "allow"], ["facts"])
        string(m["role"])
        require(m["lead"] is None or m["lead"] in team, f"unknown lead for {i}")
        require(
            set(strings(m["allow"])) <= {"work", "review", "contact", "handoff"}, "bad permission"
        )
        strings(m["skills"])
        require(type(m.get("facts", {})) is dict, "facts must be an object")
        for k, v in m.get("facts", {}).items():
            string(k)
            string(v)
    require(sum(m["lead"] is None for m in team.values()) == 1, "one root required")
    top = root(c)
    for i in team:
        seen = set()
        for p in chain(c, i):
            require(p not in seen, "reporting cycle")
            seen.add(p)
    for i in strings(c["gateways"]):
        require(i in team and team[i]["lead"] == top, "gateways must report to root")
    plans = c.get("plans", {})
    if "plans" in c:
        names(plans, 100)
        for plan in plans.values():
            validate_plan(plan)
            lead = plan["lead"]
            require(lead in team and "review" in team[lead]["allow"], "invalid decision lead")
        require(len({p["project"] for p in plans.values()}) == 1, "mixed project plans")
    tasks = c["tasks"]
    names(tasks, 100)
    for k, t in tasks.items():
        fields(
            t,
            ["goal", "owner", "skill", "input"],
            ["needs", "require", "consult", "hold", "accept_at", "peers", "plan", "pins", "optional"],
        )
        if "plan" in t:
            require(string(t["plan"]) in plans, f"unknown plan for {k}")
        string(t["goal"])
        string(t["skill"])
        require(type(t.get("hold", False)) is bool, f"bad hold flag for {k}")
        require(set(strings(t.get("needs", []))) <= tasks.keys(), f"unknown dependency of {k}")
        require(type(t.get("optional", False)) is bool, "invalid optional flag")
        pins = t.get("pins", {})
        require(type(pins) is dict and pins.keys() <= set(t.get("needs", [])), "pin must be a dependency")
        for version in pins.values():
            require(type(version) is int and version >= 1, "expected a positive draft number")
        strings(t.get("require", []))
        i = t["owner"]
        require(i in team and i != top, f"{k} needs a non-root owner and independent review")
        require(
            t["skill"] in team[i]["skills"] and "work" in team[i]["allow"],
            f"{i} lacks skill or work permission for {k}",
        )
        path = list(chain(c, i))
        final = t.get("accept_at", top)
        require(final in path[1:], f"{k} needs an ancestor as final reviewer")
        if final == top:
            require(path[-2] in c["gateways"], f"{k} has no authorized gateway")
        path = path[: path.index(final) + 1]
        for reviewer in path[1:]:
            require("review" in team[reviewer]["allow"], f"{reviewer} cannot review")
        for sender in path[1:-1]:
            require("handoff" in team[sender]["allow"], f"{sender} cannot hand off")
        if "peers" in t:
            require(set(strings(t["peers"])) <= team.keys() - {i}, f"invalid peers for {k}")
        check_notes(t.get("consult", []), team, i, t.get("peers"))
        require(len(json.dumps(t["input"], allow_nan=False)) < 250000, "input too large")
    for name, plan in plans.items():
        if "question" in plan:
            require(sum(t.get("plan") == name for t in tasks.values()) == 1,
                    "one check must cover exactly one task")
    for key, task in tasks.items():
        if not task.get("optional"):
            require(
                not any(tasks[dep].get("optional") for dep in task.get("needs", [])),
                "a required input cannot be optional",
            )
        if any("plan" in tasks[dep] for dep in task.get("needs", [])):
            require("plan" in task, f"{key} must identify the scope for using a gated input")
    done = set()
    while len(done) != len(tasks):
        ready = {k for k, t in tasks.items() if set(t.get("needs", [])) <= done} - done
        require(ready, "dependency cycle")
        done.update(ready)
    return c
