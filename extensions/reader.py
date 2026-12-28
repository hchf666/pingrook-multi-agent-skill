"""Deterministic stand-in for a local agent. JSON stdin and stdout, no model or network."""

import json
import sys
from statistics import median


def respond(op, ctx):
    if op == "answer":
        return ctx["profile"]["facts"]["metric"]
    samples = ctx["task"]["input"]
    if op == "plan":
        if max(samples) > 4 * median(samples) and ctx["attempt"] == 1:
            peer = next(k for k, card in ctx["directory"].items() if "metric" in card["topics"])
            return [
                {
                    "kind": "propose",
                    "to": peer,
                    "text": "An outlier skews the mean. Use the median?",
                }
            ]
        return []
    if op == "work":
        value = median(samples)
        draft = f"median={value:g}"
        if "range" in ctx["brief"]:
            draft += f", range={min(samples)}..{max(samples)}"
        return draft + "\n" + ctx["discussion"][0]["reply"]
    if op == "review":
        if "range=" not in ctx["draft"]:
            return {
                "decision": "revise",
                "reason": "Preserve the high reading too.",
                "change": "Include the median and the observed range.",
                "expect": {"include": ["range="]},
            }
        expected = f"median={median(samples):g}, range={min(samples)}..{max(samples)}"
        if ctx["draft"].splitlines()[0] != expected:
            return {"decision": "revise", "reason": "Recalculate both readings from the samples."}
        return {"decision": "accept", "reason": "Both readings match the samples."}
    raise ValueError("bad operation")


if __name__ == "__main__":
    request = json.load(sys.stdin)
    print(json.dumps({"result": respond(request["op"], request["context"])}))
