"""A checkpointed state machine. Transport packets originate inside worker processes."""

import time
from datetime import datetime, timezone

from contract import chain, fits_batch, require, revision_limit, root
from review import last_change
from scope import current_blocks, input_view, latest, pending_check


def initial(config, plugin_digest):
    jobs = {
        k: {
            "phase": "ready",
            "attempt": 1,
            "discussion": [],
            "feedback": "",
            "missing": [],
            "brief": t["goal"],
            "draft": "",
            "history": [],
        }
        for k, t in config["tasks"].items()
    }
    return {
        "format": 1,
        "config": config,
        "plugin": plugin_digest,
        "status": "new",
        "reason": "",
        "session": 0,
        "jobs": jobs,
        "events": [],
        "rounds": 0,
        "budget": config["limits"]["budget"],
        "spent": 0,
        "cleared": [],
    }


def clear_returned_draft(job):
    """Keep the previous submission in history, including on older checkpoints."""
    if job["attempt"] > 1 and job["phase"] in ("plan", "contact", "answer", "work"):
        job["draft"] = ""
        for field in ("reference", "sender", "reviewer"):
            job.pop(field, None)


def record(state, kind, **fields):
    data = {
        "seq": len(state["events"]) + 1,
        "session": state["session"],
        "at": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "kind": kind,
        **fields,
    }
    state["events"].append(data)
    return data


class Engine:
    def __init__(self, state, pool, save):
        self.s = state
        self.pool = pool
        self.save = save
        self.c = state["config"]
        self.team = self.c["team"]
        self.tasks = self.c["tasks"]
        self.jobs = state["jobs"]
        self.top = root(self.c)
        self.interrupted = False
        self.decisions = latest(state["events"])
        self.waiting = current_blocks(state)
        self.receipts = {e["id"]: e for e in self.s["events"] if "id" in e}
        self.directory = {
            k: {
                "role": m["role"],
                "lead": m["lead"],
                "allow": m["allow"],
                "skills": m["skills"],
                "topics": list(m.get("facts", {})),
            }
            for k, m in self.team.items()
        }

    def post(self, key, sender, target, kind, body, reply_to=None, tag=""):
        require(key not in self.waiting, "work outside the current decision")
        attempt = self.jobs[key]["attempt"] if key else 0
        mid = f"{key or '@' + str(self.s['session'])}/{attempt}/{kind}/{sender}/{target}/{tag}"
        if mid in self.receipts:
            old = self.receipts[mid]
            require(old["body"] == body and old["reply_to"] == reply_to, "message id collision")
            return old
        envelope = dict(id=mid, task=key, attempt=attempt, kind=kind, body=body, reply_to=reply_to)
        packet = self.pool.deliver(sender, target, envelope)
        event = record(self.s, **packet)
        self.receipts[mid] = event
        return event

    def pause(self, reason):
        s = self.s
        s.update(status="freezing", reason=reason)
        record(s, "freeze", reason=reason)
        self.save()
        self.pool.batch({self.top: {"op": "freeze", "reason": reason}})
        order = sorted(self.team, key=lambda k: len(list(chain(self.c, k))))
        sent = {}
        for child in order[1:]:
            parent = self.team[child]["lead"]
            sent[child] = self.post("", parent, child, "pause", reason)["id"]
            self.save()
        for child in reversed(order[1:]):
            parent = self.team[child]["lead"]
            self.post("", child, parent, "stopped", "quiescent", sent[child])
            self.save()
        pid = self.pool.batch({self.top: {"op": "stopped"}})[self.top]
        record(s, "paused", actor=self.top, pid=pid, reason=reason)
        s["status"] = "paused"
        self.save()

    def context(self, key):
        task, j = self.tasks[key], self.jobs[key]
        shared = {k: self.c[k] for k in ("intent", "bounds", "goal")}
        shared["locale"] = self.c.get("locale", "en")
        ctx = dict(project=shared, directory=self.directory, task_id=key, attempt=j["attempt"])
        if j["phase"] == "answer":
            ctx["incoming"] = j["pending"]["body"]
            ctx["sender"] = j["pending"]["sender"]
            return ctx
        if "plan" in task:
            ctx["plan_terms"] = self.c["plans"][task["plan"]]
        dependencies = {dep: self.jobs[dep]["draft"] for dep in task.get("needs", [])}
        if dependencies:
            # Only the fixture's assigned author or current reviewer sees these inputs.
            # Peer answers returned above. The offline runner has no blind-review mode.
            actor = j["reviewer"] if j["phase"] == "review" else task["owner"]
            right = "review" if j["phase"] == "review" else "work"
            view = input_view(self.s, key, actor, dependencies,
                              authorized=right in self.team[actor]["allow"],
                              frozen=self.interrupted, blind=False)
            if self.interrupted:
                return None
            require(view["status"] == "matched", "hold: recheck task inputs")
            ctx["input_evidence"] = view["inputs"]
        changed = last_change(j["history"])
        if changed and "expect" in changed:
            ctx["expect"] = changed["expect"]
        if j["phase"] == "review":
            ctx["submitted_by"] = j["sender"]
        # Keep prior evidence accessible to adapters, but never append an old answer
        # automatically to a replacement brief. Derive the boundary on legacy resumes too.
        ctx["discussion_start"] = 0
        if j["attempt"] > 1 and j["discussion"]:
            recent = 0
            for event in reversed(self.s["events"]):
                if event.get("task") != key:
                    continue
                if event["kind"] == "revise" and "change" in event["body"]:
                    ctx["discussion_start"] = len(j["discussion"]) - recent
                    break
                if event["kind"] in ("answer", "fyi"):
                    recent += 1
        ctx.update(
            # The recorded assignment stays immutable. Every live prompt sees the same brief.
            task=dict(task, goal=j["brief"]),
            brief=j["brief"],
            feedback=j["feedback"],
            missing=j["missing"],
            draft=j["draft"],
            discussion=j["discussion"],
            history=j["history"],
            dependencies=dependencies,
        )
        return ctx

    def advance(self, key):
        """One message transaction. The caller checkpoints the resulting receiver state."""
        task, j = self.tasks[key], self.jobs[key]
        owner = task["owner"]
        phase = j["phase"]
        if phase == "ready":
            event = self.post(key, self.team[owner]["lead"], owner, "assign", j["brief"])
            j.update(phase="plan", brief=event["body"], assignment=event["id"])
        elif phase == "contact":
            item = j["outbox"][0]
            event = self.post(
                key, owner, item["to"], item["kind"], item, tag=str(len(j["discussion"]))
            )
            j["outbox"].pop(0)
            if item["kind"] == "fyi":
                j["discussion"].append({"message": event["body"]})
                j["phase"] = "contact" if j["outbox"] else "work"
            else:
                j.update(phase="answer", pending=event)
        elif phase == "submit":
            sender = j["sender"]
            reviewer = self.team[sender]["lead"]
            kind = "submit" if sender == owner else "handoff"
            event = self.post(key, sender, reviewer, kind, j["draft"], j["reference"])
            j.update(phase="review", reviewer=reviewer, draft=event["body"], reference=event["id"])
            j["missing"] = [term for term in task.get("require", []) if term not in j["draft"]]
        else:
            raise RuntimeError(f"unexpected phase {phase}")

    def complete(self, key, result):
        task, j = self.tasks[key], self.jobs[key]
        phase = j["phase"]
        owner = task["owner"]
        if phase == "plan":
            j.update(outbox=result, phase="contact" if result else "work")
        elif phase == "answer":
            item = j["pending"]
            event = self.post(
                key,
                item["target"],
                owner,
                "answer",
                result,
                item["id"],
                tag=str(len(j["discussion"])),
            )
            j.pop("pending")
            j["discussion"].append({"message": item["body"], "reply": event["body"]})
            j["phase"] = "contact" if j["outbox"] else "work"
        elif phase == "work":
            j.update(draft=result, phase="submit", sender=owner, reference=j["assignment"])
        elif phase == "review":
            reviewer = j["reviewer"]
            action = result["decision"]
            target = j["sender"] if action == "accept" else owner
            tag = str(len(j["history"])) if action == "hold" else ""
            event = self.post(key, reviewer, target, action, result, j["reference"], tag)
            verdict = event["body"]
            j["history"].append(
                {"attempt": j["attempt"], "reviewer": reviewer, "draft": j["draft"], **verdict}
            )
            if action == "accept":
                if reviewer == task.get("accept_at", self.top):
                    j["phase"] = "done"
                    self.waiting = current_blocks(self.s)
                else:
                    j.update(phase="submit", sender=reviewer, reference=event["id"])
            elif action == "hold":
                j.update(phase="held", feedback=verdict["reason"])
            elif j["attempt"] > revision_limit(self.c, task):
                j.update(phase="exhausted", feedback=verdict["reason"])
            else:
                j.update(
                    phase="plan",
                    attempt=j["attempt"] + 1,
                    feedback=verdict["reason"],
                    brief=verdict.get("change", j["brief"]),
                    assignment=event["id"],
                )
                clear_returned_draft(j)
        else:
            raise RuntimeError("invalid computation")

    def tick(self):
        batch = {}
        owners = {}
        progressed = False
        pending = None
        # Global stops take priority over scope checks, regardless of task order.
        for key, j in self.jobs.items():
            if j["phase"] == "done":
                continue
            if j["phase"] == "exhausted":
                return f"revision cap at {key}"
            if j["phase"] == "held":
                return f"review held for {key}"
            if self.tasks[key].get("hold") and key not in self.s["cleared"]:
                return f"approval needed for {key}"
        required_open = any(
            j["phase"] != "done" and not self.tasks[k].get("optional") and k not in self.waiting
            for k, j in self.jobs.items()
        )
        for key, j in self.jobs.items():
            if self.interrupted:
                return "operator pause"
            t = self.tasks[key]
            phase = j["phase"]
            if phase == "done":
                continue
            if key in self.waiting:
                pending = pending or f"scope pending for {key}: {self.waiting[key]}"
                continue
            if any(self.jobs[k]["phase"] != "done" for k in t.get("needs", [])):
                continue
            if t.get("optional"):
                if required_open:
                    continue
                if phase == "ready":
                    # Even an immediate pass costs a plan, the work and one call per review.
                    final = t.get("accept_at", self.top)
                    minimum = 2 + list(chain(self.c, t["owner"])).index(final)
                    if self.s["budget"] - self.s["spent"] < minimum:
                        pending = pending or f"deferred optional task {key}"
                        continue
            if phase in ("ready", "submit", "contact"):
                self.advance(key)
                progressed = True
                self.save()
                continue
            if phase == "answer":
                who = j["pending"]["target"]
            elif phase == "review":
                who = j["reviewer"]
            else:
                who = t["owner"]
            if who in batch or not fits_batch(self.c, [*batch, who]):
                continue
            if self.s["spent"] + len(batch) >= self.s["budget"]:
                continue
            context = self.context(key)
            if self.interrupted:
                return "operator pause"
            batch[who] = {"op": phase, "context": context}
            owners[who] = key
        if self.interrupted:
            return "operator pause"
        if batch:
            # Reserve before executing. A crash can consume budget, never refund a call.
            self.s["spent"] += len(batch)
            record(
                self.s, "batch", calls={who: [owners[who], cmd["op"]] for who, cmd in batch.items()}
            )
            self.save()
            results = self.pool.batch(batch)
            for who, value in results.items():
                self.complete(owners[who], value)
                self.save()
            return None
        if not progressed:
            return "budget spent" if self.s["spent"] >= self.s["budget"] else (pending or "idle")
        return None

    def run(self, pause_after, pace):
        s = self.s
        count = 0
        while True:
            if self.interrupted or (pause_after is not None and count >= pause_after):
                return self.pause("operator pause")
            if all(j["phase"] == "done" for j in self.jobs.values()):
                check = pending_check(self.c, self.decisions)
                if check:
                    return self.pause(f"check result pending for {check}")
                s.update(status="done", reason="")
                record(s, "done")
                self.save()
                return
            reason = self.tick()
            s["rounds"] += 1
            count += 1
            self.save()
            if reason:
                return self.pause(reason)
            if pace:
                time.sleep(pace)
