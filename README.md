# Pingrook · Multi-agent orchestration skill

[简体中文](README.zh-CN.md) · [Install](#install-the-skill) · [Team configuration](skills/pingrook-multi-agent/references/runtime.md) · [Live agents](skills/pingrook-multi-agent/references/host.md) · [MIT](LICENSE)

**Start a team in chat. Open any participant's conversation to see what changed.** Pingrook gives the agents you already use a shared way to delegate, challenge a brief and review each other's work. Keep your tools and models. Copy one [Agent Skill](skills/pingrook-multi-agent/SKILL.md) folder. The chat instructions require no Python setup.

In a Codex app with native cross-thread messaging enabled, start in one conversation. Switch to the author to see an incoming correction, then to the analyst to see the evidence they returned. Follow the editor's decision in the original thread. [Chat launch guide and permissions](skills/pingrook-multi-agent/references/chat.md)

**信鸦是一套通用的多智能体协作 Skill。** 支持多 Agent 团队管理、任务编排、智能体直接通信、跨组求证、退修、分级决策和暂停恢复。[中文上手 →](README.zh-CN.md)

![Illustration of a report review across separate conversations. The author asks why one row is missing.](docs/chat.png)

**What you control** · Match each task to a real tool. Allow agent-to-agent messaging across groups. Use hierarchical delegation to decide who can close a review and who may deliver to the project owner. Pause and check whose acknowledgement is missing.

## Install the skill

**Ask your agent.** Attach the downloaded package or give it this repository's URL and paste this.

> Install the Pingrook skill from the source I provided for this project only. Inspect it first. Copy the pingrook-multi-agent directory into the skill location supported by this host. Keep any existing installation. Skip scripts, model setup and messaging. Verify the installed files and tell me whether you can actually load the skill.

**Install manually.** Copy [skills/pingrook-multi-agent](skills/pingrook-multi-agent) into your project's `.agents/skills/` for Codex or `.claude/skills/` for Claude Code. Choose your host's documented location. Keep one folder level under `skills/`. [One-command copy, verification and removal](docs/install.md)

## Prompts for the lead conversation

> Use $pingrook-multi-agent. Turn two pages of field notes into a brief for colleagues. Have the numbers independently checked. Stop before sharing.

**Review the [first-use table](skills/pingrook-multi-agent/references/chat.md#first-use) in this chat.** The lead asks for your goal if needed, recommends a team and explains why. Review the deliverable, staff count, active limit, responsibilities, optional features, budget or stop point and open decisions. Two staff plus the lead means three people, even if only one works at a time.

Try “Keep both contributors reporting directly to you. At most two active. Only enable review summaries.” The lead revises the table and waits for explicit approval of the latest version. Nothing to fill in or save. Reuse confirmed project preferences. Members skip setup. Creation and sender permissions remain separate.

**Specify your own team.** Adapt the roles and the deliverable to your project.

> Use $pingrook-multi-agent. Coordinate in this conversation. Create three visible chats in the current project for an editor, an author and a fact checker. Have each load the skill and identify a working tool. Draft a workshop notice. Let the author ask the fact checker directly and the editor decide on wording. I authorize this chat to send project assignments, handoffs and stop messages to those three. Each other sender must request its own permission. Show me the conversation index. Do not publish.

**Plan only**

> Use pingrook-multi-agent to plan a review of this proposal. Check which tools are actually available. Identify one decision the reviewer can make and one that requires me. Show me the plan before contacting anyone.

**Request a revision**

> Return draft two to the same author. Recheck the booking deadline with the fact checker, retain the rest and have the editor review the evidence. Reuse existing conversations.

**Schedule a supervisor check only when you want one.** Scheduling is off by default. Use the supervisor's existing chat. A team launch, a peer message and an ordinary resume leave it off.

> Enable a check in this chat every 30 minutes, London time. Look for an updated workshop notice. Check the booking deadline only on a new revision. Stay quiet when nothing changed. End at approval, my stop request or the fourth check. Confirm the saved schedule and next check.

**Find the open question without sending reminders**

> On this report, the author may consult only the verifier. Keep the normal editor review. From existing records, show who is waiting, which draft and the last verified event. Leave late decisions on the draft they refer to. Send no messages.

[Follow a question across a pause](skills/pingrook-multi-agent/references/chat.md#follow-one-question). Each sender still needs permission.

**Pause or resume**

> Freeze this team. Collect each stop receipt and pause attached supervisor check-ins. Report missing receipts and any schedule whose state could not be verified.

> Continue unfinished work in the same chats. Keep scheduled checks paused.

The host provides the identities, tools and permission checks. For local work keep the device and app available. [Supervisor scheduling and limitations](skills/pingrook-multi-agent/references/timers.md)

## See stages in the optional local board

Filter the example by direction chosen, then by explicit approval. Internal review counts toward progress. Choosing a direction grants no authority to start. Before others rely on an assumption, you can ask for [one small check](skills/pingrook-multi-agent/references/approvals.md#one-small-check) with a cost limit and a stop.

Ask the lead to preserve existing plans and reviews, propose verifiable steps and enable the board after approval. The first-use table stays in chat. Run `python pingrook.py board --open` for a fictional example or `python pingrook.py board runs/first --open` for an existing run. Inspect evidence, revisit early suggestions and preview prompts before you copy and send them yourself. [Project records, shortcuts and custom views](skills/pingrook-multi-agent/references/board.md)

## Try the offline demo

Use Python 3.10+ from the repository root. No pip, network or API key.

**Can an old answer pass a new question?** Run `python pingrook.py review-demo`. A ferry sign still shows two departures after the editor asked for only the last one. Try the [three checks](skills/pingrook-multi-agent/references/feedback.md#review-evidence) for a stale answer, a leading title and a clipped time. This read-only example uses no live readers.

To see messages between processes, pick a new output directory.

```sh
python pingrook.py demo release --out runs/first
python pingrook.py verify runs/first
```

Open **`runs/first/review.html`**. Expand `revise`, then `answer`. The author asked a peer in another group for the missing rollback step. Follow the receipt back to the question. Look for these lines in the terminal, abbreviated here.

```text
010 revise     editor > writer  notes v1  Missing Rollback
014 ask        writer > tester  notes v2  Review needs 'Rollback'. What evidence can we use?
018 answer     tester > writer  notes v2  Rollback to Kite 2.3 using the saved profile.
OK  20 matched pipe receipts
DONE  3/3 accepted  16/32 calls
```

The demo runs five separate local processes with deterministic rules. Each pair has a direct OS pipe. The sender prepares the content. The receiver reads it, identifies the sending process and can answer over the same channel. The scheduler records both ends. No language model runs in this example.

![Five agents run a review. A writer asks a tester for rollback evidence and returns to the editor.](docs/flight.png)

## Pause and resume a multi-agent workflow

```sh
python pingrook.py demo release --out runs/cut --pause-after 7
python pingrook.py brief runs/cut
python pingrook.py verify runs/cut
python pingrook.py resume runs/cut
python pingrook.py verify runs/cut
```

The first command deliberately exits **2**. Run the lines separately. See the writer's open question and four stop acknowledgements. After resume, a new set of processes completes the same conversation. A missing acknowledgement leaves the run unconfirmed. Try `--pace 0.4` and Ctrl+C for a manual pause.

Run `brief` again after resume to match the tester's reply with the original question. This read-only view never wakes a worker. Add `"peers": ["tester"]` to the `notes` task to restrict the author's peer contacts. Omit the list to retain role permissions or use an empty list to close peer routes. [Runtime guide](skills/pingrook-multi-agent/references/runtime.md)

Run `python pingrook.py brief runs/cut --cost brief` to see what the completed note took, including its inputs, checks, rework and elapsed time. [What the counts mean](skills/pingrook-multi-agent/references/runtime.md#cost-of-one-output)

## Change the team, keep the engine

| Try it | What to check |
| --- | --- |
| [Chinese report review](skills/pingrook-multi-agent/examples/zh.json) · `python pingrook.py demo zh` | The editor closes two local tasks. Only the combined report goes to the project owner. |
| [Software release](skills/pingrook-multi-agent/examples/release.json) · `python pingrook.py demo release` | Two parallel tasks, a challenge between leads and one FYI with no reply |
| [Research collaboration](skills/pingrook-multi-agent/examples/study.json) · `python pingrook.py demo study` | Sequential analysis of four observations, mean 41.00, sample caveat added on review |
| [External command](extensions/bridge.py) · `python pingrook.py run extensions/field.json --plugin extensions/bridge.py` | A separate offline program proposes a median. The reviewer asks for a range. Final result 4, range 3–90. |

Start with either JSON example. Change the goal, decision rights, skills, materials and dependency graph. Set `accept_at` to let a lead close a task. Use `gateways` for formal handoffs to the root. Configure parallelism separately from team size. [Runtime and limits](skills/pingrook-multi-agent/references/runtime.md)

## Does this need a team?

For three room tags, run `python pingrook.py solo` for a self-check. For a card that confuses visits with visitors, [follow two contributors checking the same draft](skills/pingrook-multi-agent/references/shared-work.md). The writer spots a missing unit and the analyst catches a double count. An editor assembles the result for both to check.

## A sample can end at the sample

> Approve one catalog row for version 2. Stop after local review. Continue the independent inventory count. Check the editor's original conversation before starting the full packet.

For expensive decisions, compare the alternatives without their labels and show what changes for the user. A confirmed decision in the responsible lead's chat stands. [Rehearse a scoped approval](skills/pingrook-multi-agent/references/approvals.md) with four local tasks. Two finish before the pause, then two more finish after approval. The fixtures simulate decisions and cannot authorize live tools.

## When a reviewer says “this feels wrong”

Keep the original. Let two independent readers inspect it before they hear a proposed fix. Bring the author into the discussion, change one thing, then repeat the same check. Fix obvious errors directly. [Try a workshop notice review](skills/pingrook-multi-agent/references/feedback.md)

## Did the correction reach the author?

“Include the deadline and location. A table, for example.” Would a plain sentence pass? [Follow the two-hop exercise](skills/pingrook-multi-agent/references/feedback.md#follow-the-feedback) from the editor's inbox to the writer's answer, saved handoff and checked notice. Pause before the answer and restart after the note.

## When staffing or responsibility changes

[Check capacity and handover](skills/pingrook-multi-agent/references/operations.md) before adding people or changing leads. The offline runner supports group caps, required input drafts and secondary work. The optional host helpers test evidence and coordinate one current term on a single machine. They never create chats or send notifications.

## Connect real agents

- **Native host.** Use authorized identities, their actual skills and the host's own messaging. See the [host checklist](skills/pingrook-multi-agent/references/host.md) for a two-way acceptance test and conditional Codex instructions. A shared file cannot demonstrate receipt.
- **Local agent or tool.** Follow [the extension contract](docs/extensions.md). The bundled command is a deterministic fixture. Replace it only with a trusted program and appropriate permission. No model service, SDK or account is bundled.

## Limits and trust

The local runner assumes one trusted operator. A plugin has the user's privileges. Call limits count invocations, not money. Review rules check exact text. Receipts are local consistency evidence. The workflow cannot guarantee exactly-once external effects across crashes. Never publish a live run directory.

[Security](SECURITY.md) · [Contributing and tests](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [Design sources](docs/notes.md)
