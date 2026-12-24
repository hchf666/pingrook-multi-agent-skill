# Local runner · 运行说明

Use `python pingrook.py` in the full repository or `python /path/to/pingrook-multi-agent` with the installed directory. Pass `--help` after any command. Run from a writable folder you own.

## Single-person self-check

Run `python pingrook.py solo` for a local count or `python pingrook.py solo FILE` with a small JSON object containing only `goal`, `skill`, `input` and `expected`. Use a nonempty list of up to 1,000 rows with `counts`, `lines` or `mean`. The command prints the output and exits 1 if it differs from the expected string. It has no plugin, team, messaging, state or approval options. Keep sensitive material off the terminal. See [single and shared examples](shared-work.md).

## Project file

This is an independent offline rehearsal format. [Live setup](chat.md#first-use) stays entirely in the conversation. Never export it into a run configuration.

Edit [release](../examples/release.json) or [study](../examples/study.json). Files are UTF-8 JSON. Duplicate keys, unknown properties and cycles are rejected. Actor and task IDs start with a lowercase ASCII letter, then at most 31 lowercase letters, digits, underscores or hyphens. Descriptive text can use any language.

| Field | Meaning |
| --- | --- |
| `locale` | Optional `en` or `zh` for built-in questions and decisions. Try [the Chinese example](../examples/zh.json). |
| `goal`, `intent`, `bounds` | Shared result, why it matters and at least one constraint. Text informs the team. Use OS isolation for enforcement. |
| `team` | 2–32 processes in a rooted tree. Give each a `role`, `lead` (one null), `skills` list and `allow` list. Optional `facts` maps visible topic names to answers held by that worker. |
| `allow` | `work` runs an assigned skill. `review` decides. `handoff` forwards an approved subordinate's draft. `contact` initiates or answers peer questions. Receiving an FYI needs no reply permission. |
| `gateways` | Direct reports who may formally deliver to the root. An author needs work permission to submit to the direct lead. Leads forwarding others' work also need handoff permission. |
| `tasks` | 1–100 jobs. Each has a non-root `owner`, `goal`, `skill`, and JSON `input`. Optional `accept_at` names an ancestor who closes the task. Default is the root. |
| `needs`, `require` | Optional lists of prerequisite task IDs and case-sensitive substrings. Only accepted prerequisite outputs enter the next job. A text check cannot verify truth. |
| `pins` | Optional map from a direct dependency in `needs` to its required accepted draft number, starting at 1. A mismatch holds that consumer and its downstream work. |
| `optional` | Set true to defer a secondary task behind unblocked required work. A required task cannot depend on optional work. |
| `consult` | Optional ordered list of up to eight messages with `to`, `kind`, `text` and optional `topic`. An ask, challenge or proposal can get one answer. An FYI gets none. Use `ask`, `challenge`, `propose`, `fyi`. |
| `peers` | Optional peer IDs the author can contact, including FYIs. Omit to retain role permissions. Use `[]` to close all peer routes on this task. No self, unknown or repeated IDs. |
| `hold` | Optional true pauses the run before starting this job. The operator may resume with `--clear TASK` after authorization. |
| `limits` | Mandatory `budget` 1–1000000 calls, `revisions` 0–20 extra drafts, `timeout` 1–600 seconds for worker responses per batch, `width` 1–16 concurrent calculations. |

The tree and dependency graph are independent. An expert may answer outside their department even when they have no formal delivery authority. Contacts require permission on both sides for a reply. The root can delegate closure to an ancestor using `accept_at`. Set an explicit gateway only for work that reaches the root.

Set `"peers": ["tester"]` on the release task `notes`. Only that tester is eligible for the author's direct follow-up. A peer may reply to one open question once if their role permits. Assignments, reviews, handoffs and stop receipts use separate routes. Automated planning skips excluded sources. A disallowed explicit message fails validation. This does not sandbox plugins or hide the public roster.

在任务上设 `"peers": ["analyst"]`，作者只能向核验员发起本任务的横向联系。省略时沿用角色权限，空列表关闭横向联系。退修、正式交稿和停机照常。这个配置不代替真实宿主中的发信许可。

### Capacity and input revisions

Set `"groups": {"editor": 1}` inside `limits` to cap that member and their entire reporting subtree at one simultaneous calculation. An answering peer or reviewer counts against their own groups. Nested caps all apply, from 1 to `width`. These limits cover one run. All member processes still start. Cross-run capacity belongs to the host.

In a copy of [release.json](../examples/release.json), put `"pins": {"notes": 1}` on `brief`. The accepted notes reach draft 2, so assembly waits while checks finish. Run `brief RUN` to see both versions. For a separate rehearsal use a fresh configuration with the approved draft 2. Never edit an existing checkpoint to bypass a pin. Pins refer to task drafts, separate from the proposal version and [user scope](approvals.md).

For a secondary task use `"optional": true`. The runner defers it if the remaining calls cannot cover even planning, execution and a first review at each level. Contacts, retries or other work can still cost more. Deferred work stays open and the run pauses with receipts. It is never marked accepted or silently removed. Global holds and stop orders take precedence.

组内并发按实际执行者归属计算，含组长和下级，嵌套限制同时生效。用 `pins` 指定前置稿次，和用户批准的方案版本分开检查。用 `optional` 标次要任务，额度不足时保留待办。跨项目配额、用人和接班见[操作卡](operations.md)。

### Scoped decisions

For costly work, optional `plans` and task-level `plan` references keep a sample and production separate. Use [the catalog rehearsal](approvals.md) to test `--decisions`, partial progress and resuming at a handoff. A local scope check holds affected tasks and their consumers while other work proceeds. The existing `hold` flag remains a whole-run safety stop. The runner does not infer plans for legacy configurations.

需要区分试样与正式制作时，参见[授权范围和目录演练](approvals.md)。范围待核只影响相关任务和下游，已有的 `hold` 仍用于全局停机。旧配置不会自动获得范围检查。

### Built-in skills

- `lines` joins a list of short strings.
- `counts` counts labels and sorts the result.
- `mean` computes the arithmetic mean of a finite numeric list.
- `collect` prefixes a heading string to the accepted outputs of `needs`.

The built-ins append peer answers to the draft. On revision the planner looks for missing terms among advertised fact topics. It asks the first eligible match. With no match the revision cap stops the loop. Supply a trusted plugin for different planning, tools or review. Each actor receives its profile, the public capability directory and only the relevant task context. All actors share an OS user.

## Commands and failure states

```sh
python pingrook.py check team.json
python pingrook.py run team.json --out runs/team --pace 0.2
python pingrook.py status runs/team
python pingrook.py brief runs/team
python pingrook.py trace runs/team
python pingrook.py verify runs/team
```

Run directories include an atomic `state.json`, a kernel lock on `.lock` and a self-contained `review.html` written on exit. The report escapes input and has no scripts. The state holds the full configuration, previous drafts, decisions, session numbers, UTC times, process IDs, stable message IDs and receipts. Keep it private. An already completed resume does nothing. A new run requires an unused directory. A trace check catches inconsistent local records. It cannot authenticate an altered checkpoint.

Use `brief RUN` for a read-only, consistency-checked snapshot. It neither starts workers nor consumes calls. During a pause it counts only this session's stop receipts. After resume, an answered question links the original event to one reply. A decision tied to a superseded submission, a second reply or an altered handoff fails verification. The snapshot cannot prove an external participant is still online.

The report displays a submitted version only with its own author receipt. Pending revisions have history links but no current body. A supervisor forwarding a received version keeps that version visible. At the revision cap the last rejected submission goes to history and the counter stops. Worker receipts record delivery. They cannot establish a human read or approval.

用 `brief RUN` 看谁在等谁。暂停中只数本轮停机回执，恢复后按原问题编号查答复。点击 `review.html` 顶部的人名和编号，分别看对话和记录。退修后，旧稿可从“历史稿”点开。新版收到自己的交稿回执才显示正文。它只读上次保存的状态，不发催办，不替你确认外部动作。

| Exit | Interpretation and next step |
| --- | --- |
| 0 | Successful command. For a run look for DONE. Verification can also succeed for a valid PAUSED state. |
| 2 | Confirmed pause, or CLI usage error when accompanied by usage text. Check the reason first. |
| 1 | Failure or unconfirmed run. Check the cause and external effects. Never infer quiescence. |

A plan, work calculation, answer or review costs one call each. Calls reserve budget before dispatch. Transport and control traffic are separate. Only increase the budget after approval with `resume RUN --more 10`. Clear a preflight hold with `resume RUN --clear TASK`. Clearing a review hold asks the same reviewer to re-evaluate. Repeated holds can require a new plan. An exhausted revision cap requires a new run with revised inputs.

Ctrl+C or `--pause-after N` requests a cooperative pause. Stop granting work, settle the current transaction or batch, signal every child, then gather acknowledgements from leaves first. The root confirms only after all direct children have confirmed. Workers exit after the checkpoint. If a worker fails, the run is unconfirmed. A process hang may need OS intervention. Verify external jobs separately.

An abrupt crash may leave RUNNING, FREEZING or UNCONFIRMED. Reconcile live processes, pending message IDs and any plugin effects before `resume RUN --recover`. Only resume a trusted checkpoint with the same code and plugin. Resume starts new PIDs under the same roles. Completed transitions have stable IDs. A crash between a side effect and its checkpoint may repeat it. Keep tools idempotent, isolated and time-bounded.

### Sizing

One worker per member and one duplex pipe per pair means n(n−1)/2 data pipes. Width limits simultaneous calculations, not process count. A 32-member run uses 496 data pipes. Lower OS handle limits may require a smaller team. A batch has at most one calculation per identity. Independent work runs together, ordered messages are serialized. Drafts are limited to 16,000 characters after assembly. Keep inputs small since checkpoints retain history.

### 中文速查

`check` 校验结构和路线，启动时再核对技能实现。成功完成看 DONE，已暂停看 PAUSED，异常看 UNCONFIRMED。每次计划、计算、答复和评审扣一次调用额度。暂停后用 `resume 目录`，经授权追加次数用 `--more 10`，解除风险项用 `--clear 任务编号`。达到退修上限需要重新定题。异常重启前先排查遗留进程与外部副作用，再考虑 `--recover`。重启会保留角色和已确认记录，进程号会改变。插件权限、实际费用和事实正确性仍须单独把关。
