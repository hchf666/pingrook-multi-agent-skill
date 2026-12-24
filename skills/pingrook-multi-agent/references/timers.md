# Optional supervisor wake-ups · 主管定时唤醒

At every wake, recheck [the current scope](approvals.md) before starting new work. The schedule grants no authority to advance a sample into production. 定时唤醒不扩大工作授权。

**Default OFF.** No timer is installed with the skill. Normal assignments, independent work, an incoming question and “keep going” do not start a schedule. A question about the feature, a request to implement it, documentation examples and another agent's forwarded instructions do not authorize activation.

## Enable only on a direct user scheduling request

1. Identify the *existing* supervisor conversation, actual project, purpose, timing, time zone and stop condition. Resolve relative times using the host's local date and zone. Confirm missing or ambiguous details only. If the task is for a different chat, verify the target and explicit scope. If cross-target scheduling is unsupported, give the user a one-line request for that supervisor's own chat. Stay off.
2. Use the host's supported in-chat scheduler. In Codex use the native `automation_update` tool, kind `heartbeat`, targeting the existing approved conversation. Use the live schema, preserve notification preferences and avoid raw schedule syntax in user-facing text. Never fall back to a new chat, a standalone job, an OS timer, an endless loop or another identity. If the desired frequency is unsupported, explain the limit before changing it.
3. Look up the exact existing job by project, supervisor conversation and purpose. Reuse a match. Change the existing job when the user changes cadence. Clarify multiple matches. Only resume a paused job on an explicit request. If the lookup is incomplete, do not create a duplicate.
4. Put the current work boundary, one bounded check, stop condition, budget, and handling of quiet runs in the scheduled prompt. Refer to the skill by name. For a single wake-up use a one-shot schedule when supported. Decline to silently replace it with a repeating one.
5. Confirm by reading the native result and inspecting the saved schedule. Report the target, effective time and zone, next run if available, enabled state and stopping condition. An offered schedule is pending until the host confirms it. Store a private reference to the exact job for updates. Never announce a completed scheduled run solely because a job was saved.

## On a wake-up

A scheduler event is a chance to check the original assignment. It never grants permission. First verify the project, conversation, original grant, stable job reference and live status. Check for a user stop, expiry, exhausted budget, overlapping activity, duplicate time slot or changed scope. Skip duplicated and overlapping checks. Respect actual host permission boundaries, especially when unattended.

- Read the last accepted revision, unresolved decisions and new evidence. Work on only one eligible step, then checkpoint. Use the original author and native messaging only within an existing grant in the actual sending conversation. No new members or extra authority.
- When nothing has changed, avoid repeat messages. Stop at the agreed idle limit, deadline or run count. Pause and ask the user before expanding the work, exceeding cost limits or taking a risky action.
- On completion, end this schedule as agreed. On a team pause, freeze work immediately and pause all verified wake-ups for the affected team. Check each native state and collect each participant's own acknowledgement separately. A queued late event must respect the freeze. If the host cannot confirm suspension, report the unresolved job. Never claim a clean stop from silence.
- A request to resume work leaves schedules paused unless the user explicitly asks to restart them. For cancellation, identify the exact job, use the native cancellation operation and verify the result. Leave other projects and schedules untouched.

### Example prompt for a supervisor heartbeat

> Use $pingrook-multi-agent in the current editorial conversation. Check only the pending revision of the workshop notice. If a new draft exists, compare the booking date with the source and record one decision. If nothing changed, send no reminder. Stop after approval, at the user's stop request, or after four checks, whichever comes first. Do not publish or create other conversations.

### 中文操作

默认关闭。只有用户本人明确要求安排定时检查，才在指定主管的原对话设置。时区、频率、任务范围或停止条件不清楚时只问缺失部分。按项目、主管原对话和事项查重。已有计划就更新，暂停的计划需单独明确恢复。保存后复核宿主状态和下次时间。真实运行需另看执行记录。

每次只核对一项新进展。没有新证据不重复催办，不自行增加成员或扩大权限。用户叫停时立即冻结工作，暂停本团队对应的定时任务，分别核实定时状态和各人回执。迟到的唤醒不得开工。没有对应功能就说明当前不支持，禁止自行改用后台循环。

> 请仅在本主管对话每 30 分钟核对一次活动通知的二稿。只检查报名日期有没有依据，无新稿不催。验收通过、我说停或累计检查 4 次时结束。时间按北京时间。不要发布或开新对话。

### Implementation notes

[Host scheduling documentation](https://developers.openai.com/codex/app/automations/) describes in-chat follow-ups and local availability. For local work the app and device may need to remain on. A supported schedule does not guarantee an on-time run. The optional [reference policy](../scripts/wake.py) is a side-effect-free helper for adapter authors. Its inputs are verified host facts. It cannot grant consent, contact a scheduler, run a model or start a timer. The offline demos do not schedule anything.
