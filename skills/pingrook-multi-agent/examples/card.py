"""Fictional visitor card. Rule-based example using only the ordinary plugin interface."""

import json
import re


def totals(ctx):
    events = ctx["profile"]["facts"]["events"].split(",")
    return len(events), len(set(events))


def caption(n):
    return f"{n} person" if n == 1 else f"{n} people"


def visit_label(n):
    return f"{n} visit" if n == 1 else f"{n} visits"


def labeled(card):
    return bool(
        re.fullmatch(r"[0-9]+ visits?", card["visits"])
        and re.fullmatch(r"[0-9]+ (?:person|people)", card["caption"])
    )


def capture(ctx):
    return json.dumps(ctx["task"]["input"])


def preview(ctx):
    """Use only the corrected fields accepted for this exact slice."""
    deps, spec = ctx["dependencies"], ctx["task"]["input"]
    original = json.loads(deps["source"])
    result = {"revision": spec["revision"]}
    if spec["revision"] == original["revision"]:
        raise ValueError("give the combined preview a new revision")
    for field, role in [("visits", "analyst"), ("caption", "writer")]:
        patch = json.loads(deps[field])
        if patch["source"] != original or patch["author"] != original[role] or (
            spec[role] != original[role]
        ):
            raise ValueError("wrong version or contributor")
        result[field] = patch["value"]
    if "columns" in spec:
        width = spec["columns"]
        if type(width) is not int or width < 1:
            raise ValueError("expected a positive plain-text width")
        # The fictional export uses one fixed-width ASCII line.
        separator = "/" if spec.get("compact") is True else " / "
        result["line"] = (result["visits"] + separator + result["caption"])[:width]
    return json.dumps(result)


def plan(ctx):
    skill, target = ctx["task"]["skill"], ctx["task"]["input"]
    if skill == "capture":
        return []
    if skill == "assemble":
        result = preview(ctx)
        return [
            {"kind": "ask", "to": target[role], "topic": "check-" + role, "text": result}
            for role in ("analyst", "writer")
        ]
    card = json.loads(ctx["dependencies"]["source"])
    if skill == "audit_count":
        issue = {"people": totals(ctx)[1], "check": "Use distinct people for the caption"}
        expected = card["writer"]
    else:
        issue = {"check": "Label the bare number with its unit"}
        expected = card["analyst"]
    if target != expected:
        raise ValueError("wrong neighbor")
    return [{"kind": "challenge", "to": target, "topic": skill,
             "text": json.dumps({"source": card, **issue})}]


def answer(ctx):
    message, skills = ctx["incoming"], ctx["profile"]["skills"]
    body, topic = json.loads(message["text"]), message["topic"]
    # Select by the assigned check. One participant may have additional skills.
    if topic == "check-analyst" and "audit_count" in skills:
        visits, people = totals(ctx)
        ok = body["visits"] == visit_label(visits) and body["caption"] == caption(people)
        return "pass" if ok else "return"
    if topic == "check-writer" and "audit_units" in skills:
        return "pass" if labeled(body) else "return"
    if topic == "audit_units" and "audit_count" in skills and ctx["me"] == body["source"]["analyst"]:
        return visit_label(totals(ctx)[0])
    if topic == "audit_count" and "audit_units" in skills and ctx["me"] == body["source"]["writer"]:
        return caption(body["people"])
    raise ValueError("unexpected responsibility")


def patch(ctx):
    # The checker preserves the correcting author's identity and actual answer.
    item, = ctx["discussion"]
    return {
        "source": json.loads(ctx["dependencies"]["source"]),
        "author": item["message"]["to"],
        "value": item["reply"],
    }


def audit_count(ctx):
    result = patch(ctx)
    if result["value"] != caption(totals(ctx)[1]):
        return json.dumps({"blocked": "Caption disagrees with distinct visitor count."})
    return json.dumps(result)


def audit_units(ctx):
    result = patch(ctx)
    if not re.fullmatch(r"[0-9]+ visits?", result["value"]):
        return json.dumps({"blocked": "Missing visits label."})
    return json.dumps(result)


def assemble(ctx):
    output = preview(ctx)
    spec = ctx["task"]["input"]
    expected = {(spec[role], "check-" + role) for role in ("analyst", "writer")}
    checks = ctx["discussion"]
    actual = {
        (q["message"]["to"], q["message"]["topic"]) for q in checks
        if q["reply"] == "pass" and q["message"]["text"] == output
    }
    if len(checks) != 2 or actual != expected:
        return json.dumps({"blocked": "Same preview needs both checks."})
    return output


def verdict(ok, reason):
    return {"decision": "accept" if ok else "hold", "reason": reason}


def review(ctx):
    task, draft = ctx["task"], json.loads(ctx["draft"])
    skill = task["skill"]
    if "blocked" in draft:
        return verdict(False, draft["blocked"])
    if skill == "capture":
        team = ctx["directory"]
        a, b = draft["analyst"], draft["writer"]
        if (draft != task["input"] or a == b or "audit_count" not in team[a]["skills"]
                or "audit_units" not in team[b]["skills"]):
            return verdict(False, "Missing distinct counting and wording responsibilities.")
        if any("contact" not in team[m]["allow"] for m in (a, b, task["owner"])):
            return verdict(False, "Missing contact permission.")
        return verdict(True, "Original identified for review only.")
    if skill == "assemble":
        if ctx["draft"] != assemble(ctx) or ctx["draft"] != preview(ctx):
            return verdict(False, "The same preview needs both checks.")
        if "columns" in task["input"]:
            # Inspect the exported fields without assuming which spacing the author chose.
            visible = [field.strip() for field in draft.get("line", "").split("/")]
            if visible != [draft["visits"], draft["caption"]]:
                return verdict(False, "Both fields passed but the exported line clips a label.")
        return verdict(True, "Exact preview checked for counts and labels.")
    if draft != patch(ctx):
        return verdict(False, "Correction does not match the author's reply.")
    return verdict(True, "Correction tied to its author and source.")


SKILLS = {
    "capture": capture,
    "audit_count": audit_count,
    "audit_units": audit_units,
    "assemble": assemble,
}
