"""Full mesh of local OS pipes. Each endpoint belongs to one worker only."""

import json
import multiprocessing as mp
import os
import signal
from itertools import combinations
from time import monotonic

from actions import Actions
from contract import check_notes, require, root


def send(conn, data):
    conn.send_bytes(json.dumps(data, allow_nan=False, ensure_ascii=False).encode("utf-8"))


def receive(conn):
    return json.loads(conn.recv_bytes().decode("utf-8"))


class Outbox:
    """Only send locally prepared decisions, work and replies. Rehydrate pending items on resume."""

    def __init__(self, pending):
        self.items = {}
        for key, kind, target, body in pending:
            self.add(key, kind, target, body)

    def add(self, key, kind, target, body):
        self.items.setdefault((key, kind, target), []).append(body)

    def take(self, key, kind, target):
        queue = self.items.get((key, kind, target))
        require(queue, "no matching local intent")
        return queue.pop(0)


def restore(me, config, jobs):
    """Only this member's assignments and unsent items cross the boot channel."""
    pending = []
    team = config["team"]
    for key, task in config["tasks"].items():
        owner = task["owner"]
        j = jobs[key]
        if team[owner]["lead"] == me and j["phase"] == "ready":
            pending.append((key, "assign", owner, task["goal"]))
        if me == owner and j["phase"] in ("answer", "contact"):
            for item in j["outbox"]:
                pending.append((key, item["kind"], item["to"], item))
        if j["phase"] == "submit" and j["sender"] == me:
            kind = "submit" if me == owner else "handoff"
            pending.append((key, kind, team[me]["lead"], j["draft"]))
    return pending


def actor(me, profile, children, wires, control, adapter, pending):
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    frozen = False
    waiting = set(children)
    seen = set()
    pid = os.getpid()
    try:
        tools = Actions(me, profile, adapter)
        outbox = Outbox(pending)
        send(control, {"ok": {"pid": pid, "skills": profile["skills"]}})
        while True:
            command = receive(control)
            op = command["op"]
            if op == "quit":
                return
            if op == "freeze":
                require(profile["lead"] is None, "only the root starts a pause")
                frozen = True
                reason = command["reason"]
                result = pid
            elif op == "stopped":
                require(frozen and not waiting and profile["lead"] is None, "pause incomplete")
                result = pid
            elif op == "send":
                target, envelope = command["to"], command["envelope"]
                kind = envelope["kind"]
                if kind == "pause":
                    require(frozen and target in children, "invalid pause route")
                    body = reason
                elif kind == "stopped":
                    require(frozen and not waiting and target == profile["lead"], "still working")
                    body = "quiescent"
                else:
                    require(not frozen, "work frozen")
                    body = outbox.take(envelope["task"], kind, target)
                    if kind in ("submit", "handoff"):
                        require(target == profile["lead"], "invalid handoff route")
                    if kind == "handoff":
                        require("handoff" in profile["allow"], "handoff denied")
                    if kind in ("ask", "challenge", "propose", "fyi", "answer"):
                        require("contact" in profile["allow"], "contact denied")
                packet = dict(envelope, sender=me, target=target, sender_pid=pid, body=body)
                send(wires[target], packet)
                result = {"id": packet["id"], "pid": pid}
            elif op == "receive":
                source = command["source"]
                packet = receive(wires[source])
                require(
                    packet["sender"] == source
                    and packet["target"] == me
                    and packet["id"] == command["id"],
                    "misrouted packet",
                )
                require(packet["id"] not in seen, "duplicate packet")
                seen.add(packet["id"])
                kind = packet["kind"]
                if kind == "pause":
                    require(source == profile["lead"], "unexpected pause")
                    frozen = True
                    reason = packet["body"]
                elif kind == "stopped":
                    require(frozen and source in waiting, "unexpected stop receipt")
                    waiting.remove(source)
                else:
                    require(not frozen, "work frozen")
                result = dict(packet, receiver_pid=pid)
            else:
                require(not frozen, "work frozen")
                ctx = command["context"]
                key = ctx["task_id"]
                result = tools.run(op, ctx)
                if op == "plan":
                    for note in result:
                        outbox.add(key, note["kind"], note["to"], note)
                elif op == "work":
                    outbox.add(key, "submit", profile["lead"], result)
                elif op == "answer":
                    outbox.add(key, "answer", ctx["sender"], result)
                elif op == "review":
                    verdict = result["decision"]
                    recipient = ctx["submitted_by"] if verdict == "accept" else ctx["task"]["owner"]
                    outbox.add(key, verdict, recipient, result)
                    if (
                        verdict == "accept"
                        and profile["lead"]
                        and me != ctx["task"].get("accept_at")
                    ):
                        outbox.add(key, "handoff", profile["lead"], ctx["draft"])
            send(control, {"ok": result})
    except EOFError:
        pass
    except Exception as e:
        try:
            send(control, {"error": f"{me} / {type(e).__name__}: {e}"})
        except OSError:
            pass
    finally:
        control.close()
        for conn in wires.values():
            conn.close()


class Pool:
    """The supervisor owns control channels. It holds no data endpoints after boot."""

    def __init__(self, config, adapter):
        self.timeout = config["limits"]["timeout"]
        self.info = {}
        self.processes = {}
        self.controls = {}
        self.config = config
        self.adapter = adapter

    def start(self, jobs):
        spawn = mp.get_context("spawn")
        team = self.config["team"]
        wires = {m: {} for m in team}
        try:
            for a, b in combinations(team, 2):
                wires[a][b], wires[b][a] = spawn.Pipe()
            for me, profile in team.items():
                boss, child = spawn.Pipe()
                self.controls[me] = boss
                children = [i for i in team if team[i]["lead"] == me]
                process = spawn.Process(
                    target=actor,
                    name=me,
                    daemon=True,
                    args=(
                        me,
                        profile,
                        children,
                        wires[me],
                        child,
                        self.adapter,
                        restore(me, self.config, jobs),
                    ),
                )
                process.start()
                self.processes[me] = process
                child.close()
        finally:
            for links in wires.values():
                for pipe in links.values():
                    pipe.close()
        self.info = self.wait(team)
        for me in team:
            require(self.processes[me].pid == self.info[me]["pid"], "startup mismatch")
        return self.info

    def wait(self, names):
        deadline = monotonic() + self.timeout
        results = {}
        for name in names:
            conn = self.controls[name]
            if not conn.poll(max(0, deadline - monotonic())):
                raise TimeoutError(f"{name} exceeded {self.timeout}s")
            try:
                answer = receive(conn)
            except EOFError:
                raise RuntimeError(f"{name} disconnected") from None
            if "error" in answer:
                raise RuntimeError(answer["error"])
            results[name] = answer["ok"]
        return results

    def batch(self, requests):
        for name, cmd in requests.items():
            send(self.controls[name], cmd)
        return self.wait(requests)

    def deliver(self, sender, target, envelope):
        require(sender != target, "no self delivery")
        top = root(self.config)
        if target == top and envelope["kind"] in ("submit", "handoff"):
            require(sender in self.config["gateways"], "formal delivery denied")
        if envelope["kind"] in ("ask", "challenge", "propose", "fyi"):
            task = self.config["tasks"][envelope["task"]]
            note = envelope["body"]
            require(sender == task["owner"], "only the assigned author can initiate")
            check_notes([note], self.config["team"], sender, task.get("peers"))
            require(note["to"] == target and note["kind"] == envelope["kind"], "route mismatch")
        # Arm the receiving endpoint before writing, even for a large frame.
        header = {k: v for k, v in envelope.items() if k != "body"}
        replies = self.batch(
            {
                target: {"op": "receive", "source": sender, "id": envelope["id"]},
                sender: {"op": "send", "to": target, "envelope": header},
            }
        )
        packet = replies[target]
        require(packet["body"] == envelope["body"], "sender intent mismatch")
        require(
            packet["sender_pid"] == replies[sender]["pid"] == self.info[sender]["pid"]
            and packet["receiver_pid"] == self.info[target]["pid"]
            and packet["id"] == replies[sender]["id"],
            "unconfirmed delivery",
        )
        return packet

    def close(self):
        for conn in self.controls.values():
            try:
                send(conn, {"op": "quit"})
            except OSError:
                pass
            conn.close()
        for p in self.processes.values():
            p.join(0.3)
            if p.is_alive():
                p.terminate()
                p.join(1)
            if p.is_alive():
                p.kill()
                p.join()
            p.close()
