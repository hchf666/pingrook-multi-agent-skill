# Connect a specialist tool or local agent

From the repository root run this self-contained example.

```sh
python pingrook.py run extensions/field.json --plugin extensions/bridge.py --out runs/field
python pingrook.py verify runs/field
```

[The bridge](../extensions/bridge.py) starts [a separate command](../extensions/reader.py) that reads one UTF-8 JSON request on stdin and returns one JSON response on stdout. It sees an outlier, proposes a median to a peer, receives a reply, and submits a result. The reviewer requests a revised brief. The original author returns `median=4, range=3..90`. The example is deterministic and never contacts a model.

## Adapter contract

A trusted Python file is loaded in each actor process only when named on the command line. It may export a `SKILLS` dictionary of new names to callables and optional `plan(ctx)`, `answer(ctx)` and `review(ctx)` hooks. Omitted hooks use the reference rules. The example forwards these four operations to an executable. The runner does not execute command strings from JSON.

| Request op | Return value inside `{"result": ...}` for the command bridge |
| --- | --- |
| plan | Array of zero to eight contacts, e.g. `[{"kind":"ask","to":"method","text":"What would falsify this?"}]` |
| answer | One short text reply, up to 4,000 characters |
| work | A draft string up to 12,000 characters. Include relevant replies yourself. On a new attempt `draft` starts empty. Use `history` for the previous submission and decision. |
| review | `{"decision":"revise","reason":"Show extremes","change":"Include the range."}` or `accept` or `hold` with a reason. A change is optional and only allowed with revise. |

The command receives `{"op": "...", "context": {...}}`. Common fields are `me`, `profile`, `project`, `directory`, `task_id`, `attempt`. Replies add only `sender` and `incoming`. Other operations add `task`, `brief`, `feedback`, `missing`, `draft`, `discussion`, `history`, and `dependencies`. Reviews include `submitted_by`. The directory contains roles, permissions, skills and topic names. Only the current profile contains its own answers. Each revision retains its task ID and increments the attempt. A change updates the brief inside the original agreement. Missing mandatory text blocks acceptance even if a plugin votes yes.

On an authorized `revise` with `change`, send the full replacement goal for the next attempt. The worker's `task.goal` and `brief`, the board and the current report heading all use it. The original assignment stays in the trace. The runner checks that the active brief follows the delivered decisions. Use older drafts and discussions as evidence only. An adapter sending a follow-up should forward only the relevant change and a permitted source reference. Fixed checks, inputs, permissions and dependencies remain in force. If those must change, stop the branch and obtain a revised agreement before preparing a separate run. Never edit an existing checkpoint.

After a replacement, `discussion_start` indexes the first current item of `discussion` (default zero for older hosts). Built-in text assembly appends only replies from that point onward. An ordinary revision without a replacement keeps applicable answers. Custom adapters can deliberately retain a still-valid observation from earlier discussion, as the queue example does with its median. Do not forward an entire history as current instructions.

For a dependent task, inspect [`input_evidence`](../skills/pingrook-multi-agent/references/runtime.md#current-inputs) alongside `dependencies` at the point of use. `rev` is the accepted draft number and `receipt` is the matching local event sequence. Use `scope` and any reported limitations to check applicability. Keep these records out of unrelated replies and anonymous first reads. The simulated worker context is visible to the trusted operator.

## A changed review

For example, return the following from `review(ctx)` within the existing task scope.

```json
{
  "decision": "revise",
  "reason": "The small sign has room for one departure.",
  "change": "Show only the last ferry from berth B.",
  "expect": {"include": ["18:40"], "exclude": ["11:20"]}
}
```

`expect` is optional and requires `change`. Use at least one nonempty list of distinct, nonblank, case-sensitive strings. Subsequent author and reviewer contexts expose the current `expect`. Ordinary returns keep it. The next replacement supersedes it. Fixed `task.require` still applies. Never forward the history to an anonymous reader.

Before returning `accept`, check the actual content against its source. The [reader example](../extensions/reader.py) recalculates both statistics even when the label is present. A new check that fails the draft or admits both different versions triggers a review hold. An unchanged result needs an explicit basis, e.g. `{"decision":"accept","reason":"Order confirmed","reuse":"Both rows match the approved two-row schedule A"}` when **both** rows are requested. Reuse is tied to that submission and can travel up its existing review chain. It cannot override a failed check. The plugin is trusted to supply real evidence. See [holds and recovery](../skills/pingrook-multi-agent/references/runtime.md#changed-briefs).

## Using a real agent

1. Verify the tool or model in the actual participant's environment. Probe with synthetic data. Establish per-role tool restrictions, consent and cost ceilings. Keep credentials outside all inputs, reports and replies.
2. Copy the bridge and set its fixed `COMMAND` to your approved wrapper. Have the wrapper consume this JSON contract, choose an actor-specific session, use only allowed tools, validate structured output and close subprocesses on timeout. Pass reviewed data as untrusted context. Limit output at the source. A five-second command timeout is configured for the fixture.
3. Add any new skill name to the plugin and the actor's skills. Run the fixture contract and denial tests again. Keep the plugin path explicit when resuming. The runner checks the selected plugin file digest. Dependencies and external executables must be pinned by the operator separately.
4. Distinguish local tool execution from [native host messaging](../skills/pingrook-multi-agent/references/host.md). A wrapper has no automatic permission to send as a host identity. Installation does not grant model access.

**中文**　示例用独立命令处理标准输入输出。要接入已有智能体，把桥接程序中的固定命令换成经授权的本地封装，依照上表返回 JSON。按身份隔离会话和可用工具，先用虚构材料验证。模型费用、密钥、子进程取消和外部副作用由封装负责。示例没有调用真实模型。
