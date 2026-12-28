"""Read-only handover from the current checkpoint. Never wakes a participant."""

from datetime import datetime

from contract import require, root
from review import hold_label
from scope import current_blocks, latest, mismatch


def awaiting_submission(job, owner):
    return job["phase"] in ("ready", "plan", "contact", "answer", "work") or (
        job["phase"] == "submit" and job["sender"] == owner
    )


def brief(s):
    """Yield (summary, member to inspect, source event number). Inputs stay local."""
    c = s["config"]
    zh = c.get("locale") == "zh"
    team = c["team"]
    ids = {e["id"]: e["seq"] for e in s["events"] if "id" in e}
    current = [e for e in s["events"] if e["session"] == s["session"]]
    decisions = latest(current)
    waiting = current_blocks(s)

    if any(e["kind"] == "freeze" for e in current):
        expected = set(team) - {root(c)}
        received = {e["sender"] for e in current if e["kind"] == "stopped"}
        missing = sorted(expected - received)
        total = f"{len(received)}/{len(expected)}"
        yield (("本轮停机回执 " if zh else "Stop receipts this session ") + total, None, None)
        for person in missing:
            yield ("未确认 " if zh else "Missing receipt ", person, None)
        if not any(e["kind"] == "paused" for e in current):
            yield ("负责人尚未确认" if zh else "Root confirmation pending", root(c), None)

    if s["status"] in ("unconfirmed", "running", "freezing"):
        label = "只显示最后记录，请核实现场状态" if zh else "Last checkpoint only. Check live state."
        yield (label, None, None)

    for plan_id, plan in c.get("plans", {}).items():
        entry = decisions.get(plan_id)
        reason = mismatch(plan, entry, owner=root(c))
        status = reason or f"matched via {entry['via']} ({entry['ref']})"
        line = (
            f"{plan_id} / {plan['item']} · {plan['version']} · {plan['stage']} · {status}"
            f" · {plan['scope']} · {plan['effort']} · {plan['stop']}"
        )
        if "question" in plan:
            line += " · " + plan["question"]
            result = (entry or {}).get("result")
            if result:
                line += (f" · {result['task']} v{result['rev']} · {result['verdict']} ({result['ref']})"
                         f" · {result['observed']} · " + ("未证 " if zh else "Unverified ") + result["unknown"])
        yield (line, None, None)

    replies = {e["reply_to"]: e for e in s["events"] if e["kind"] == "answer"}
    for key, j in s["jobs"].items():
        task = c["tasks"][key]
        phase = j["phase"]
        prefix = f"{key} v{j['attempt']} · "
        if phase == "done":
            continue
        if j["attempt"] > 1 and awaiting_submission(j, task["owner"]):
            prefix += "新版待交 · " if zh else "Awaiting submission · "
        ref = ids.get(j.get("reference"))
        if phase == "held":
            yield (prefix + hold_label(j, zh) + " · ", j["reviewer"], ref)
        elif task.get("hold") and key not in s["cleared"]:
            yield (prefix + ("等待批准" if zh else "Approval required"), None, ref)
        elif phase == "exhausted":
            yield (prefix + ("达到退修上限 " if zh else "Revision cap "), task["owner"], ref)
        elif key in waiting:
            label = "待核授权 " if zh else "Scope pending "
            yield (prefix + label + waiting[key], None, None)
        elif phase == "answer":
            q = j["pending"]
            line = caption(c, q["sender"]) + (" 等 " if zh else " awaits ")
            yield (prefix + line, q["target"], q["seq"])
        elif phase == "review":
            yield (prefix + ("待复核 " if zh else "Review by "), j["reviewer"], ref)
        elif phase == "submit":
            if j["sender"] == task["owner"]:
                action = "待交稿 " if zh else "Submit by "
            else:
                action = "待上交 " if zh else "Handoff by "
            yield (prefix + action, j["sender"], ref)
        else:
            deps = [k for k in task.get("needs", []) if s["jobs"][k]["phase"] != "done"]
            if deps:
                line = ("等前置任务 " if zh else "Waiting for ") + ", ".join(deps)
                yield (prefix + line, None, None)
            else:
                label = {"ready": "待派给", "plan": "待规划", "contact": "待联系", "work": "待处理"}
                action = label.get(phase, phase) if zh else phase
                yield (prefix + action + " ", task["owner"], ids.get(j.get("assignment")))

    for mid, answer in replies.items():
        if answer["attempt"] != s["jobs"][answer["task"]]["attempt"]:
            continue
        src = ids[mid]
        label = f"{answer['task']} v{answer['attempt']} · #{src}"
        yield (label + (" 已答 " if zh else " answered by "), answer["sender"], answer["seq"])


def caption(c, who):
    if who and c.get("locale") == "zh":
        return f"{c['team'][who]['role']} ({who})"
    return who or ""


def elapsed(events):
    """Return wall time including waits. Older or inconsistent clocks stay unknown."""
    start = previous = None
    try:
        for event in events:
            stamp = datetime.fromisoformat(event["at"])
            if stamp.tzinfo is None or (previous is not None and stamp < previous):
                return None
            start = start or stamp
            previous = stamp
    except (ValueError, KeyError, TypeError, OverflowError):
        return None
    return (previous - start).total_seconds() if start else None


def cost_line(s, target):
    """One verified checkpoint, one output and the union of its declared prerequisites."""
    c = s["config"]
    tasks = c["tasks"]
    require(target in tasks, "unknown cost target")
    chain, stack = set(), [target]
    while stack:
        key = stack.pop()
        if key not in chain:
            chain.add(key)
            stack.extend(tasks[key].get("needs", []))

    events = s["events"]
    start, end = None, len(events)
    calls = returns = rework = 0
    revised = set()
    reviewer = tasks[target].get("accept_at", root(c))
    for index, e in enumerate(events):
        kind, key = e["kind"], e.get("task")
        if kind == "batch":
            for name, _ in e["calls"].values():
                if name in chain:
                    calls += 1
                    rework += name in revised
        elif key in chain:
            if kind == "assign" and start is None:
                start = index
            elif kind == "revise":
                returns += 1
                revised.add(key)
            elif kind == "accept" and key == target and e["sender"] == reviewer:
                end = index + 1
                break
    seconds = elapsed(events[start:end]) if start is not None else None
    span = f"{seconds:.3f}s" if seconds is not None else "?"
    accepted = s["jobs"][target]["phase"] == "done"
    if c.get("locale") == "zh":
        status = "内部验收" if accepted else "未验收，累计至存档"
        return (f"{target} · {status} · 含前置共 {len(chain)} 项 · 预留 {calls} 次调用"
                f" · 退修 {returns} 次，返工调用 {rework} 次 · 含等待耗时 {span}")
    status = "internally accepted" if accepted else "not accepted, through checkpoint"
    return (f"{target} · {status} · tasks incl. inputs {len(chain)} · calls reserved {calls}"
            f" · returns {returns} · rework calls {rework} · elapsed incl. waits {span}")


def text_brief(s):
    for line, person, seq in brief(s):
        yield line + caption(s["config"], person) + (f"  [#{seq}]" if seq else "")
