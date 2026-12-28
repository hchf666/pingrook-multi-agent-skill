"""Offline reference skills and actor-local extension points."""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from math import isfinite
from statistics import fmean

from contract import check_notes, require, string
from review import review_issue


def lines(ctx):
    """Pick public lines from a list of short records."""
    rows = ctx["task"]["input"]
    require(type(rows) is list, "lines needs a list of text records")
    return "\n".join(string(s) for s in rows)


def counts(ctx):
    rows = ctx["task"]["input"]
    require(type(rows) is list and rows, "counts needs a non-empty list")
    keys = sorted({string(k) for k in rows})
    return ", ".join(f"{k}={rows.count(k)}" for k in keys)


def mean(ctx):
    rows = ctx["task"]["input"]
    require(
        type(rows) is list and rows and all(type(n) in (int, float) and isfinite(n) for n in rows),
        "mean needs finite numbers",
    )
    return f"n={len(rows)}, mean={fmean(rows):.2f}"


def collect(ctx):
    return "\n".join(
        [string(ctx["task"]["input"])]
        + [f"{key} | {val}" for key, val in ctx["dependencies"].items()]
    )


BUILTIN = {"lines": lines, "counts": counts, "mean": mean, "collect": collect}


def load_adapter(path):
    if not path:
        return None
    spec = spec_from_file_location("pingrook_local", path)
    require(spec and spec.loader, "use a trusted .py file")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plan(ctx):
    if not ctx["feedback"]:
        return ctx["task"].get("consult", [])
    # Find someone who can substantiate a missing review term.
    notes = []
    for term in ctx["missing"]:
        for name, card in ctx["directory"].items():
            if name not in ctx["task"].get("peers", ctx["directory"]):
                continue
            if name != ctx["me"] and term in card["topics"] and "contact" in card["allow"]:
                notes.append(
                    {
                        "to": name,
                        "kind": "ask",
                        "topic": term,
                        "text": (
                            f"编辑要补充“{term}”，你那里有什么证据？"
                            if ctx["project"]["locale"] == "zh"
                            else f"Review needs '{term}'. What evidence can we use?"
                        ),
                    }
                )
                break
    return notes


def answer(ctx):
    topic = ctx["incoming"].get("topic", "")
    facts = ctx["profile"].get("facts", {})
    unknown = (
        "尚无依据，请保留这个问题。"
        if ctx["project"]["locale"] == "zh"
        else "Unknown here. Keep this point open."
    )
    return facts.get(topic, unknown)


def review(ctx):
    missing = ctx["missing"]
    if ctx["project"]["locale"] == "zh":
        if missing:
            return {"decision": "revise", "reason": "请补充" + "、".join(missing) + "。"}
        return {"decision": "accept", "reason": "已通过指定文本检查。"}
    if missing:
        return {"decision": "revise", "reason": "Missing " + ", ".join(missing)}
    return {"decision": "accept", "reason": "Configured checks passed"}


class Actions:
    def __init__(self, me, profile, adapter):
        self.me = me
        self.profile = profile
        self.plugin = load_adapter(adapter)
        extra = getattr(self.plugin, "SKILLS", {})
        require(type(extra) is dict and not (extra.keys() & BUILTIN.keys()), "skill name conflict")
        self.skills = {**BUILTIN, **extra}
        for key in profile["skills"]:
            require(callable(self.skills.get(key)), f"{me} has no implementation for {key}")

    def run(self, op, ctx):
        ctx.update(me=self.me, profile=self.profile)
        permissions = self.profile["allow"]
        if op == "work":
            key = ctx["task"]["skill"]
            require("work" in permissions and key in self.profile["skills"], "work denied")
            result = string(self.skills[key](ctx), 12000)
            if key in BUILTIN:
                for item in ctx["discussion"][ctx.get("discussion_start", 0):]:
                    if item.get("reply"):
                        result += "\n" + item["reply"]
            return string(result, 16000)
        if op == "plan":
            peers = tuple(ctx["task"]["peers"]) if "peers" in ctx["task"] else None
            notes = getattr(self.plugin, "plan", plan)(ctx)
            return check_notes(notes, ctx["directory"], self.me, peers)
        if op == "answer":
            require("contact" in permissions, "reply denied")
            return string(getattr(self.plugin, "answer", answer)(ctx))
        if op == "review":
            require("review" in permissions, "review denied")
            handler = getattr(self.plugin, "review", review)
            result = handler(deepcopy(ctx)) if handler is not review else review(ctx)
            issue = review_issue(result, ctx["history"], ctx["attempt"], ctx["draft"],
                                 ctx["project"]["locale"] == "zh")
            if result["decision"] == "accept" and ctx["missing"]:
                return review(ctx)
            if issue:
                return {"decision": "hold", "reason": issue}
            return result
        raise ValueError("unknown action")
