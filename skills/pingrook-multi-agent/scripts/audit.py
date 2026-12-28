"""Trace checks and a script-free, standalone report."""

import json
from html import escape

from brief import awaiting_submission, brief
from brief import caption as actor_caption
from contract import check_notes, fits_batch, require, revision_limit, root, string, validate
from review import review_issue
from scope import assigned_checks, blocked, pending_check, verify_check_refs


def verify(s):
    c = validate(s["config"])
    require(s["jobs"].keys() == c["tasks"].keys(), "incomplete task state")
    team, top = c["team"], root(c)
    messages, peers, finishing = {}, {}, {}
    paused = set()
    received = set()
    accepted = {}
    assignments, submissions, open_questions = {}, {}, {}
    revisions = {k: 1 for k in c["tasks"]}
    briefs = {k: t["goal"] for k, t in c["tasks"].items()}
    histories = {k: [] for k in c["tasks"]}
    closed = set()
    spent = 0
    session = 0
    decisions, versions, assigned = {}, {}, {}
    waiting = blocked(c, decisions)
    for seq, e in enumerate(s["events"], 1):
        kind = e["kind"]
        require(seq == e["seq"], "sequence gap")
        if kind == "boot":
            session += 1
            decisions = e.get("decisions", {})
            waiting = blocked(c, decisions, versions, assigned=assigned)
            finishing = {}
            paused = set()
            received = set()
            peers = {}
        require(e["session"] == session, "session mismatch")
        if kind == "online":
            peers = {k: data["pid"] for k, data in e["peers"].items()}
            require(
                peers.keys() == team.keys() and len(set(peers.values())) == len(team), "bad peers"
            )
        elif kind == "batch":
            require(not finishing and e["calls"] and fits_batch(c, e["calls"]), "invalid batch")
            used = set()
            for worker, (task_id, op) in e["calls"].items():
                require(task_id in c["tasks"] and task_id not in waiting, "unapproved call")
                require(task_id not in closed and task_id not in used, "duplicate or closed call")
                used.add(task_id)
                if op in ("plan", "work"):
                    expected = c["tasks"][task_id]["owner"]
                elif op == "answer" and task_id in open_questions:
                    expected = messages[open_questions[task_id]]["target"]
                elif op == "review" and task_id in submissions:
                    expected = messages[submissions[task_id]]["target"]
                else:
                    raise ValueError("unexpected batch operation")
                require(worker == expected, "wrong batch worker")
            spent += len(e["calls"])
        elif kind == "freeze":
            finishing[top] = True
        elif kind == "paused":
            require(
                received == set(team) - {top} and finishing.get(top) and e["pid"] == peers[top],
                "missing pause confirmation",
            )
            paused.add(top)
        elif "id" in e:
            a, b = e["sender"], e["target"]
            require(e["id"] not in messages and a != b, "duplicate or self message")
            require(peers[a] == e["sender_pid"] and peers[b] == e["receiver_pid"], "PID mismatch")
            parent = messages[e["reply_to"]] if e["reply_to"] else None
            if parent:
                require(parent["task"] == e["task"] and parent["kind"] != "fyi", "bad reference")
            if kind == "pause":
                require(a in finishing and team[b]["lead"] == a and b not in finishing, "bad pause")
                finishing[b] = True
            elif kind == "stopped":
                require(
                    a in finishing
                    and team[a]["lead"] == b
                    and a not in received
                    and parent
                    and parent["kind"] == "pause"
                    and parent["target"] == a
                    and parent["session"] == session,
                    "unexpected acknowledgement",
                )
                require(all(k in received for k in team if team[k]["lead"] == a), "premature stop")
                received.add(a)
            else:
                require(not finishing, "work after freeze")
                key = e["task"]
                require(key not in waiting, "unapproved work message")
                t = c["tasks"][key]
                attempt = e["attempt"]
                require(key not in closed and attempt == revisions[key], "stale task or draft")
                if parent:
                    require(parent["attempt"] == attempt or kind == "submit", "stale reference")
                if kind != "assign":
                    require(key in assignments, "missing assignment")
                if key in open_questions:
                    require(kind == "answer", "unanswered question")
                if kind == "assign":
                    require(
                        key not in assignments
                        and not parent
                        and a == team[t["owner"]]["lead"]
                        and b == t["owner"]
                        and set(t.get("needs", [])) <= accepted.keys(),
                        "early assignment",
                    )
                    require(e["body"] == briefs[key], "assignment differs from the original brief")
                    assignments[key] = e["id"]
                    assigned[key] = assigned_checks(c, key, decisions)
                elif kind == "answer":
                    require(
                        parent
                        and open_questions.get(key) == parent["id"]
                        and parent["kind"] in ("ask", "challenge", "propose")
                        and parent["sender"] == b
                        and parent["target"] == a,
                        "unpaired reply",
                    )
                    del open_questions[key]
                elif kind in ("submit", "handoff"):
                    require(team[a]["lead"] == b and (b != top or a in c["gateways"]), "bad route")
                    if kind == "submit":
                        require(a == t["owner"], "wrong author")
                        require(
                            e["reply_to"] == assignments[key] and key not in submissions,
                            "stale assignment",
                        )
                    else:
                        require(
                            parent
                            and parent["kind"] == "accept"
                            and parent["sender"] == a
                            and submissions.get(key) == parent["id"]
                            and messages[parent["reply_to"]]["body"] == e["body"],
                            "unreviewed handoff",
                        )
                    submissions[key] = e["id"]
                elif kind in ("accept", "revise", "hold"):
                    require(
                        parent
                        and parent["kind"] in ("submit", "handoff")
                        and parent["target"] == a
                        and submissions.get(key) == parent["id"]
                        and e["body"]["decision"] == kind,
                        "bad verdict",
                    )
                    issue = review_issue(e["body"], histories[key], attempt, parent["body"])
                    require(not issue, issue)
                    histories[key].append(dict(attempt=attempt, reviewer=a, draft=parent["body"],
                                               **e["body"]))
                    if kind == "accept":
                        require(all(term in parent["body"] for term in t.get("require", [])),
                                "missing mandatory review term")
                        require(b == parent["sender"], "wrong verdict recipient")
                        submissions[key] = e["id"]
                        if a == t.get("accept_at", top):
                            closed.add(key)
                            accepted[e["task"]] = parent["body"]
                            versions[key] = attempt
                            waiting = blocked(c, decisions, versions, assigned=assigned)
                    else:
                        require(b == t["owner"], "wrong revision recipient")
                        if kind == "revise":
                            del submissions[key]
                            if attempt > revision_limit(c, t):
                                closed.add(key)
                            else:
                                revisions[key] += 1
                                briefs[key] = string(e["body"].get("change", briefs[key]))
                                assignments[key] = e["id"]
                else:
                    require(kind in ("ask", "challenge", "propose", "fyi"), "unknown message")
                    require(not parent and a == t["owner"] and key not in submissions, "bad peer")
                    check_notes([e["body"]], team, a, t.get("peers"))
                    require(e["body"]["to"] == b and e["body"]["kind"] == kind, "misrouted note")
                    if kind != "fyi":
                        open_questions[key] = e["id"]
            messages[e["id"]] = e
    verify_check_refs(c, s["events"])
    require(spent == s["spent"] <= s["budget"], "budget mismatch")
    require(s["session"] == session, "invalid session")
    if s["status"] == "paused":
        require(top in paused, "unconfirmed pause")
    if s["status"] == "done":
        require(not pending_check(c, decisions), "missing check result")
        require(accepted.keys() == c["tasks"].keys(), "incomplete delivery")
        require(all(j["phase"] == "done" for j in s["jobs"].values()), "open task")
    for k, j in s["jobs"].items():
        require(j["attempt"] == revisions[k], "wrong current revision")
        require(j["brief"] == briefs[k], "wrong current brief")
        require(j["history"] == histories[k], "review history differs from messages")
        if k in open_questions or j["phase"] == "answer":
            require(
                k in open_questions
                and j["phase"] == "answer"
                and j.get("pending") == messages[open_questions[k]],
                "unmatched pending question",
            )
        if j["phase"] in ("review", "held"):
            require(
                submissions.get(k) == j["reference"]
                and messages[j["reference"]]["body"] == j["draft"]
                and messages[j["reference"]]["target"] == j["reviewer"],
                "wrong review target",
            )
        if j["phase"] == "done":
            require(accepted.get(k) == j["draft"], "unmatched output")
    return len(messages)


def describe(body):
    if isinstance(body, dict):
        if "change" in body or "reuse" in body:
            return json.dumps(body, ensure_ascii=False)
        return body.get("text") or body.get("reason") or json.dumps(body, ensure_ascii=False)
    return str(body)


def summary(s):
    total = len(s["jobs"])
    done = sum(j["phase"] == "done" for j in s["jobs"].values())
    return (
        f"{s['status'].upper()}  {done}/{total} accepted  "
        f"{s['spent']}/{s['budget']} calls  {s['reason']}"
    ).rstrip()


def report(s):
    c = s["config"]
    zh = c.get("locale") == "zh"
    names = {
        "assign": "派单",
        "submit": "交稿",
        "accept": "验收",
        "handoff": "交接",
        "ask": "求证",
        "answer": "答复",
        "challenge": "质疑",
        "propose": "提议",
        "fyi": "知会",
        "revise": "退修",
        "hold": "搁置",
        "pause": "暂停",
        "stopped": "停机确认",
        "plan": "规划",
        "work": "执行",
        "review": "评审",
    }

    def esc(data):
        return escape(str(data))

    pieces = [
        """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Pingrook · Run review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f4ed;color:#142c2a;font:16px/1.55 system-ui,sans-serif}
main{max-width:1000px;padding:4vw;margin:auto}header{background:#103a37;border-radius:24px;
padding:28px;color:#fbfaf4}h1{font-size:clamp(24px,4vw,44px);line-height:1.15;letter-spacing:-.04em}
b{color:#a7f599}header p{color:#c7e6dc}section{display:grid;gap:14px;
grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr))}
article,details{background:#fff;border:1px solid #dedfd3;border-radius:14px;padding:14px 18px}
h2{margin:32px 0 12px;letter-spacing:-.03em}small{color:#49645d}a{color:#176758}
code,pre{font:14px/1.55 ui-monospace,Consolas,monospace}pre{white-space:pre-wrap}
summary{cursor:pointer}details{margin:5px 0}i{font:600 13px system-ui;display:inline-block;
min-width:90px;background:#dcf4d6;padding:3px 8px;border-radius:6px;color:#174b35}
.revise,.hold,.challenge{background:#ffd3b8;color:#783513}.answer,.ask,.pause{background:#daebff;color:#254865}
article,details,header{overflow-wrap:anywhere}details:target{outline:2px solid #137c62}
nav{display:flex;flex-wrap:wrap;gap:7px;margin:14px 0}nav a{padding:7px 13px;
background:#163b36;color:white;text-decoration:none;border-radius:15px}
.thread{display:none;scroll-margin-top:95px;padding:20px 4%}.thread:target,.thread:last-child{display:block}
.thread:target~.thread{display:none}.thread pre{margin:6px 0}.thread h3{margin:0 0 10px}
.bubble{margin:14px 0;background:#f2f3ee;border-radius:15px 15px 15px 0;
padding:12px 18px;width:85%}.out{margin-left:auto;background:#e0f6cf;border-radius:15px 15px 0}
.activity{font:13px ui-monospace,monospace;color:#506560;text-align:center;margin:16px 0}
</style><main>""",
        f"<header><b>PINGROOK &nbsp; / &nbsp; RUN {s['session']:02}</b><h1>{esc(c['goal'])}</h1>",
        f"<p>{esc(c['intent'])}</p><code>{esc(summary(s))}</code></header>",
        "<h2>谁在等谁</h2><article>" if zh else "<h2>Who is waiting?</h2><article>",
    ]
    if zh:
        pieces[0] = pieces[0].replace('lang="en"', 'lang="zh-CN"')
    if s["status"] == "done":
        pieces.append("<strong>" + ("已全部验收" if zh else "All accepted") + "</strong>")
    for line, member, seq in brief(s):
        title = esc(actor_caption(c, member))
        peer = f"<a href='#peer-{esc(member)}'>{title}</a>" if member else ""
        ref = f" · <a href='#e{esc(seq)}'>#{esc(seq)}</a>" if seq else ""
        pieces.append(f"<div>{esc(line)}{peer}{ref}</div>")
    pieces.append("</article><h2>" + ("工作边界" if zh else "Boundaries") + "</h2><ul>")
    pieces += [f"<li>{esc(b)}</li>" for b in c["bounds"]]
    pieces.append(
        "</ul><h2>Conversations · 成员对话</h2>"
        "<small>Offline process replay · 本地进程记录</small><nav>"
    )
    team = c["team"]
    for who in team:
        caption = team[who]["role"] + " · " + who if zh else who
        pieces.append(f"<a href='#peer-{esc(who)}'>{esc(caption)}</a>")
    pieces.append("<a href='#trace'>" + ("全部记录" if zh else "Full trace") + " ↓</a></nav><div>")
    first = next((e["sender"] for e in s["events"] if e["kind"] == "ask"), root(c))
    for who in [k for k in team if k != first] + [first]:
        pieces.append(
            f"<article class='thread' id='peer-{esc(who)}'><h3>"
            f"{esc(who)} · {esc(team[who]['role'])}</h3>"
        )
        for e in s["events"]:
            if who in e.get("calls", {}):
                key, op = e["calls"][who]
                activity = "发起" + names.get(op, op) if zh else op + " requested"
                pieces.append(
                    f"<div class='activity'>#{e['seq']} &nbsp; {esc(key)} / {esc(activity)}</div>"
                )
            if "id" not in e or who not in (e["sender"], e["target"]):
                continue
            outgoing = who == e["sender"]
            person = e["target"] if outgoing else e["sender"]
            label = "To" if outgoing else "From"
            caption = person
            action = e["kind"]
            if zh:
                label = "发给" if outgoing else "来自"
                caption = team[person]["role"]
                action = names.get(action, action)
            version = f" · {esc(e['task'])} v{e['attempt']}" if e["task"] else ""
            style = "bubble out" if outgoing else "bubble"
            pieces.append(
                f"<div class='{style}'><small>{label} "
                f"<a href='#peer-{esc(person)}'>{esc(caption)}</a> · "
                f"{esc(action)}{version} · <a href='#e{e['seq']}'>#{e['seq']}</a></small>"
                f"<pre>{esc(describe(e['body']))}</pre></div>"
            )
        pieces.append("</article>")
    pieces.append("</div><h2>" + ("交付结果" if zh else "Deliverables") + "</h2><section>")
    stages = {
        "ready": "待派工",
        "plan": "待规划",
        "contact": "待联系",
        "answer": "待答复",
        "work": "撰写中",
        "submit": "待发送",
        "review": "待复核",
        "held": "搁置",
        "done": "已验收",
        "exhausted": "已退回",
    }
    submissions = {k: {} for k in s["jobs"]}
    for e in s["events"]:
        if e["kind"] == "submit":
            submissions[e["task"]][e["attempt"]] = e
    for k, j in s["jobs"].items():
        t, version = c["tasks"][k], j["attempt"]
        stage = stages.get(j["phase"], j["phase"]) if zh else j["phase"]
        pieces.append(
            f"<article><small>{esc(k)} · {esc(t['owner'])} / v{version} / {esc(stage)}</small>"
            f"<h3>{esc(j['brief'])}</h3>"
        )
        receipt = submissions[k].get(version)
        rejected = j["phase"] == "exhausted"
        if rejected:
            pieces.append("已退回，达到退修上限" if zh else "Revision cap reached. Returned.")
        elif awaiting_submission(j, t["owner"]):
            label = "新版待交" if version > 1 else "待交"
            pieces.append(label if zh else "Awaiting submission")
        elif (
            receipt
            and receipt["sender"] == t["owner"]
            and receipt["reply_to"] == j.get("assignment")
            and receipt["body"] == j["draft"]
        ):
            pieces.append(
                f"<a href='#e{receipt['seq']}'>{'交稿回执' if zh else 'Submission'} "
                f"#{receipt['seq']}</a><pre>{esc(receipt['body'])}</pre>"
            )
        else:
            pieces.append("交稿回执待核实" if zh else "Check submission receipt")
        history = [
            f"<a href='#e{e['seq']}'>v{v}</a>"
            for v, e in submissions[k].items()
            if v < version or (rejected and v == version)
        ]
        if history:
            title = "历史稿 " if zh else "History "
            pieces.append(f"<footer>{title}{' · '.join(history)}</footer>")
        pieces.append("</article>")
    pieces.append(
        "</section><h2 id='trace'>完整记录</h2><p>点开任意一行查看消息和进程号，按编号追到上一步。</p>"
        if zh
        else "</section><h2 id='trace'>Trace</h2><p>Expand a row for its payload. Follow the linked receipt to see the previous step.</p>"
    )
    ids = {e["id"]: e["seq"] for e in s["events"] if "id" in e}
    for e in s["events"]:
        kind, num = esc(e["kind"]), e["seq"]
        if "id" not in e:
            if kind == "batch":
                labels = [
                    f"{esc(who)} / {esc(op)} / {esc(key)}" for who, (key, op) in e["calls"].items()
                ]
                pieces.append(f"<p><small>#{num} / calls · {' + '.join(labels)}</small></p>")
                continue
            pieces.append(f"<p><small>#{num} / {kind} {esc(e.get('reason', ''))}</small></p>")
            continue
        ref = ids.get(e["reply_to"])
        link = f"<a href='#e{ref}'>Earlier #{ref}</a>" if ref else ""
        pieces.append(
            f"<details id='e{num}'><summary><i class='{kind}'>{kind}</i> "
            f"{esc(e['sender'])} → {esc(e['target'])} &nbsp; <small>#{num} "
            f"{esc(e['task'])} v{e['attempt']}</small></summary>"
            f"<pre>{esc(describe(e['body']))}</pre><small>PID {e['sender_pid']} → "
            f"{e['receiver_pid']} · {esc(e['at'])} &nbsp; {link}</small></details>"
        )
    return "".join(pieces) + "<p>Pingrook · local process receipts</p></main></html>"
