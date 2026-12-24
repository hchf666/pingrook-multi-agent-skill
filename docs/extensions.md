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

## Using a real agent

1. Verify the tool or model in the actual participant's environment. Probe with synthetic data. Establish per-role tool restrictions, consent and cost ceilings. Keep credentials outside all inputs, reports and replies.
2. Copy the bridge and set its fixed `COMMAND` to your approved wrapper. Have the wrapper consume this JSON contract, choose an actor-specific session, use only allowed tools, validate structured output and close subprocesses on timeout. Pass reviewed data as untrusted context. Limit output at the source. A five-second command timeout is configured for the fixture.
3. Add any new skill name to the plugin and the actor's skills. Run the fixture contract and denial tests again. Keep the plugin path explicit when resuming. The runner checks the selected plugin file digest. Dependencies and external executables must be pinned by the operator separately.
4. Distinguish local tool execution from [native host messaging](../skills/pingrook-multi-agent/references/host.md). A wrapper has no automatic permission to send as a host identity. Installation does not grant model access.

**中文**　示例用独立命令处理标准输入输出。要接入已有智能体，把桥接程序中的固定命令换成经授权的本地封装，依照上表返回 JSON。按身份隔离会话和可用工具，先用虚构材料验证。模型费用、密钥、子进程取消和外部副作用由封装负责。示例没有调用真实模型。
