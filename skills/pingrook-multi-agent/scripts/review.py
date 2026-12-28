"""Checks on review evidence. The reviewer remains responsible for meaning and authority."""

from contract import fields, require, string, strings


def last_change(history):
    return next((r for r in reversed(history) if "change" in r), None)


def meets(text, expect):
    return all(s in text for s in expect.get("include", [])) and not any(
        s in text for s in expect.get("exclude", [])
    )


def review_issue(result, history, attempt, draft, zh=False):
    """Validate the envelope. Return a safe hold reason before an unsafe acceptance."""
    fields(result, ["decision", "reason"], ["change", "expect", "reuse"])
    decision = result["decision"]
    require(decision in ("accept", "revise", "hold"), "invalid decision")
    string(result["reason"])
    if "change" in result:
        require(decision == "revise", "change requires revision")
        string(result["change"])
    if "expect" in result:
        require("change" in result, "expect requires a changed brief")
        rules = result["expect"]
        fields(rules, [], ["include", "exclude"])
        include = strings(rules.get("include", []))
        exclude = strings(rules.get("exclude", []))
        require(include or exclude, "empty changed check")
        require(not set(include).intersection(exclude), "contradictory changed check")
    old = last_change(history)
    same = old is not None and draft.strip() == old["draft"].strip()
    if "reuse" in result:
        require(decision == "accept" and same, "reuse requires the unchanged prior result")
        string(result["reuse"])
    if decision != "accept" or old is None:
        return None
    rules = old.get("expect")
    if rules and not meets(draft, rules):
        return "交稿未满足改题后的条件" if zh else "Draft fails the changed checks"
    if same:
        # No duplicate attestation when the same submission moves up its existing review chain.
        if "reuse" not in result and not any(
            r["attempt"] == attempt and r["draft"] == draft and "reuse" in r for r in history
        ):
            return ("改题后仍是原稿，请核对沿用依据" if zh
                    else "Unchanged after a new brief. Check the basis for reuse")
    elif rules and meets(old["draft"], rules):
        return ("原稿也能通过新条件，请核对差异" if zh
                else "The prior draft also passes. Recheck the changed criteria")
    return None


def reading_basis(*, independent=None, seen=None, tipped=None, screened=None):
    """Classify reported exposure, never infer it from a new session or a different name."""
    if independent is False:
        return "self_check"
    if independent is not True:
        return "unverified"
    if seen is True or tipped is True:
        return "informed"
    if screened is True and seen is False and tipped is False:
        return "first_read_eligible"
    return "unverified"


def hold_label(job, zh):
    """Only display generated diagnostics on the board, never arbitrary plugin text."""
    issue = review_issue({"decision": "accept", "reason": "check"}, job["history"],
                         job["attempt"], job["draft"], zh)
    return issue or ("等待复核" if zh else "Review held")


def demonstrate(zh=False):
    """Read-only cases using the same checks as the runner and the host quality helper."""
    from quality import Evaluation, quality_action

    old = "B 11:20 18:40"
    fixed = "B 18:40"
    accept = dict(decision="accept", reason="B is present")
    revision = dict(decision="revise", change="Show the last ferry only", reason="Too many times")
    record = dict(attempt=1, draft=old, reviewer="editor", **revision)
    replay = review_issue(accept, [record], 2, old, zh)
    record["expect"] = dict(include=["18:40"], exclude=["11:20"])
    cosmetic = review_issue(accept, [record], 2, old + "!", zh)
    require(replay and cosmetic and not review_issue(accept, [record], 2, fixed, zh),
            "unexpected review outcome")
    print("离线演示 · 虚构渡船时刻" if zh else "Offline demo · fictional ferry")
    print("1.", old, "→", replay)
    print("  ", old + "!", "→", cosmetic)
    print("  ", fixed, "→", "通过新条件" if zh else "passes the new checks")
    for tipped in (True, False):
        basis = reading_basis(independent=True, screened=True, seen=False, tipped=tipped)
        if zh:
            labels = {"informed": "知情复核", "first_read_eligible": "仅有初见资格，尚无真人观察"}
            print("2. 标题暗示结论" if tipped else "   无提示且未看过", "→", labels[basis])
        else:
            print("2. Leading title" if tipped else "   Neutral packet", "→", basis)

    def evaluate(text):
        # This fictional display has eight ASCII columns, including the berth.
        return Evaluation("departure", "B / 8 columns", "visible time", {"time": "18:40" in text[:8]})

    longer = "Bay B 18:40"
    action = quality_action(evaluate(fixed), evaluate(longer), {"time"}, in_use=True)
    restored = fixed if action == "restore_and_recheck" else longer
    require(evaluate(restored).results["time"], "restored display still clips the time")
    print("3.", "同一块 8 列屏" if zh else "Same 8-column display",
          repr(fixed[:8]), "→", repr(longer[:8]), "→",
          "演示中还原并复查" if zh else action, repr(restored[:8]))
