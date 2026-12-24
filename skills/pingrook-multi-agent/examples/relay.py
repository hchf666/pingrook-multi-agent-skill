"""Trusted offline exercise. Uses a fixed brief format, never a language model or a network."""

import json


def source(brief):
    ref, facts, example = brief.split(" | ")
    if not facts.startswith("Must include ") or not example.startswith("Example layout "):
        raise ValueError("expected a labeled notice brief")
    return {
        "ref": ref,
        "include": facts.removeprefix("Must include ").split(" and "),
        "example": example.removeprefix("Example layout "),
    }


def plan(ctx):
    if ctx["task"]["skill"] != "relay":
        return []
    feedback = source(ctx["brief"])
    return [{
        "kind": "ask",
        "to": ctx["task"]["input"]["recipient"],
        "topic": feedback["ref"],
        "text": json.dumps(feedback),
    }]


def answer(ctx):
    # The author applies their own acceptance rule to two layouts with identical facts.
    feedback = json.loads(ctx["incoming"]["text"])
    layouts = ctx["profile"]["facts"]["acceptable_layouts"].split(",")
    return json.dumps({
        "ref": feedback["ref"],
        "check": feedback["include"],
        "example": feedback["example"],
        "would_accept": layouts,
    })


def check_readback(brief, reply):
    expected = source(brief)
    if reply["ref"] != expected["ref"] or reply["check"] != expected["include"]:
        return "Wrong reference or changed requirements"
    if reply["example"] != expected["example"]:
        return "Example changed in transit"
    if not {"text", "table"} <= set(reply["would_accept"]):
        return "An example became a layout requirement. Clarify before drafting."
    return ""


def relay(ctx):
    reply = ctx["discussion"][-1]["reply"]
    problem = check_readback(ctx["brief"], json.loads(reply))
    return problem or reply


def remember(ctx):
    reply = json.loads(ctx["dependencies"]["relay"])
    return json.dumps({
        "ref": reply["ref"],
        "when": ctx["task"]["input"],
        "include": reply["check"],
        "optional_layout": reply["example"],
        "next": "Reject missing facts. Allow another layout with the same facts.",
    })


def fits(note, draft):
    return all(fact in draft for fact in note["include"])


def notice(ctx):
    note = json.loads(ctx["dependencies"]["note"])
    choices = ctx["task"]["input"]
    # A failed draft is still shown to the reviewer, never silently marked complete.
    return next((draft for draft in choices if fits(note, draft)), choices[0])


def review(ctx):
    skill, draft = ctx["task"]["skill"], ctx["draft"]
    if skill == "relay":
        if draft != ctx["discussion"][-1]["reply"]:
            return {"decision": "hold", "reason": draft}
        error = check_readback(ctx["brief"], json.loads(draft))
        if error:
            return {"decision": "hold", "reason": error}
        reason = "Author accepts text and table if both facts survive."
    elif skill == "remember":
        if draft != remember(ctx):
            return {"decision": "hold", "reason": "Recheck the author's handoff."}
        reason = "Author's note accepted for the next draft."
    elif skill == "notice":
        note = json.loads(ctx["dependencies"]["note"])
        if not fits(note, draft):
            return {"decision": "hold", "reason": "Final notice lacks a required fact."}
        reason = "Both required facts found in the actual notice."
    else:
        raise ValueError("unexpected skill in notice exercise")
    return {"decision": "accept", "reason": reason}


SKILLS = {"relay": relay, "remember": remember, "notice": notice}
