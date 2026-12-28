# Feedback review · 先理解，再改动

Use this path when a negative reaction leaves the cause unclear. When the user identifies a specific fix, do it and check the result. If the user explicitly wants a full redesign, preserve the original for comparison and honor the requested scope.

## Follow the feedback

A lead who hears about a consequential change identifies the specific deliverable, revision and people whose next action changes. Keep requirements, examples, proposals and unanswered questions separate. Preserve the source reference and any limits. If the user mandates a format, keep that requirement. If a format was illustrative, try an alternative that achieves the same result. Resolve ambiguity only where it affects the decision.

Send the minimum needed context through [authorized messaging](host.md). A lead receiving a decision passes it to the affected author in their own words with the reference intact. Confirm the last hop. If the author already heard it directly, reuse that evidence. Do not notify the entire roster. At reassignment, check the new author's access and understanding. If a route is blocked, identify the missing hop and hold only the affected work.

| Evidence per author and revision | What to check |
| --- | --- |
| Delivered | A matching receipt in the actual author's context. A lead's inbox covers one hop. |
| Understood | The author's own next choice, paraphrase or counterexample preserves the requirement and leaves examples optional. Resolve a disagreement before adopting a rule. “Received” alone is insufficient. |
| Recorded | For a lesson that will change future decisions, the author saves when it applies, what to do differently, what remains optional, the source and when to revisit it in an authorized handoff they can reopen. Verify retrieval on return. A shared note cannot send a message. |
| Verified | Inspect the actual output version against the required outcome. Name the check, result and limits. A saved lesson cannot pass a draft. |

Use existing task messages and artifacts when they supply this evidence. Track any missing, disputed, failed or inapplicable item independently. Avoid four acknowledgement requests. Leave unrelated people and routine FYIs alone. Keep sensitive details in the authorized workspace. Never write global memory or widen access to satisfy a handoff.

### 关键反馈要到实际执行者

主管先分清必须满足的结果、用户举的例子、自己的建议和待确认项。只联系下一步会因此改变的同事，保留来源、对象和版本。确认最后一跳。中间人收到只能证明这一跳。换人时检查接手者是否读得到、理解是否一致。

- **已送达**看实际作者处对应消息的收件证据。
- **本人理解**看作者如何选择，能否举出另一个同样合格的做法。只回“收到”还不能确认理解。
- **已持久记录**由本人把会改变下次取舍的经验写到获准使用、下次能读回的工作交接处。写明适用场景、应改什么、哪些可选、依据和复查条件。恢复时读回。一次性小修可标为不适用。
- **产物已验证**检查实际版本中的结果，记录通过项和仍缺什么。更换版本后重查受影响的部分。

一条实质答复或一次交稿可以提供多项证据。缺哪项标哪项，不要求四次回信。发现把举例变成了硬要求，先保留原意，纠正受影响的交接和后续检查。

### Rehearse two hops · 两级交接演练

A fictional event owner requires the time and desk location and suggests a table. The editor sends the distinction to the writer. The writer tests two possible layouts, saves a note, then uses the note after restart to select a complete text notice. An unrelated planner receives only team stop traffic.

Inspect [the local adapter](../examples/relay.py) and [the exercise](../examples/relay.json) before running. A Python plugin runs as your account. From the source root, run each command separately. The first two stop with exit code 2 as intended. View `runs/relay/review.html` after each stop.

```sh
python pingrook.py run skills/pingrook-multi-agent/examples/relay.json --plugin skills/pingrook-multi-agent/examples/relay.py --out runs/relay --pause-after 3
python pingrook.py resume runs/relay --plugin skills/pingrook-multi-agent/examples/relay.py --pause-after 9
python pingrook.py resume runs/relay --plugin skills/pingrook-multi-agent/examples/relay.py
python pingrook.py verify runs/relay
```

1. At the first stop inspect the owner's assignment and the editor's question in the writer's view. There is no answer yet.
2. At the second stop check the writer's own answer, the editor's return and the writer's accepted `note`. The notice has not been inspected.
3. On the final run the writer reads the note as a dependency from the local checkpoint. Both reviewers check the submitted notice. The check only looks for the specified literal facts. It cannot infer human understanding or natural-language intent. The note lives inside this run. Deleting it removes that history.

试着把配置副本里作者的 `acceptable_layouts` 改成 `table`，换个新输出目录跑第一行并去掉 `--pause-after 3`。此时消息送到了，作者也答了，但错误地只接受表格。主管会指出偏差，流程停在记录经验之前。另一个反例是只保留 `notice.input` 里第一条缺地点的候选稿。前面的记录通过，实际稿件仍会被拦下。这里用固定格式和独立本地进程模拟决策，结果只覆盖本次演练，程序不会写入宿主记忆。

## One current instruction

Use the existing task entry. When an authorized decision changes, replace the affected instruction there and preserve its purpose, decision source, applicable revision and evidence. Keep the old assignment and verdict in history. A new preference, a suggested example and an approval have different effects. Never turn a rejected idea into a standing ban.

Before the next handoff, read the current requirement together with its prerequisites, limits and acceptance check. Check the next prompt, actual work surface and review criteria for a surviving fragment of the superseded rule. Correct only the affected references within authority. If an immutable check conflicts, stop that dependency and resolve the mismatch. A new brief cannot waive hard checks.

For instance, a class timetable must let a commuter find the final train. A sample grid was retired when readers started using small screens. Preserve the departure time, route and source. Remove “same grid” from the editor's checklist and inspect the next export for the actual train time. Keep the cramped version only as a counterexample for that display size.

**续单**　在原入口改当前指令，保留目的、决定出处、版本和有效证据。前置、要求、验收合起来读，再从实际发出的提示和交件处反查。参考版式已撤，就检查评语里是否还在用它退稿。旧件保留在历史，失败只说明当时条件下哪里出了问题。不能擅改硬性限制。

### Carry a lesson forward

When asked to sync an improvement, use one line in the existing handoff or change note. Give the bounded problem, the rule already in force, the disposition (adopted, already covered, inapplicable or unverified) and the test or counterexample. Test a neutral case and a case where the rule should stay off. Update the relevant entry and linked checks only. A source project's people, settings, evidence and permissions stay there. No recurring job or separate register.

后续同步只需说明「什么条件下出错、现有规则是否覆盖、采用或不适用的理由、如何复验」。缺证标待证，已有就指向原条款。用虚构例子试一次，并保留一个无需启用的反例。无需新表或定时任务。

## Coordination failures

Compare the instructions in force at the time, the actual assignment, the recipient's matching record and the result. If evidence is missing, leave the cause open. With the original goal and inputs fixed, would following those instructions have prevented the failure?

- **Missed step.** The author received a requirement to include the desk location but omitted it. Restore the location and recheck the notice under the same rule. If the omission happened in transit, repair that handoff instead.
- **Rule gap.** A notice for readers across time zones must identify one deadline. The notice check requires the time and desk only. A draft with both can still be ambiguous. Within authority, amend just that check to require the agreed time zone for this case and rerun the same example.

If both occurred, correct the omission and test the gap independently. Preserve any earlier verdict under the original rules. A later change in the user's goal belongs to the new assignment.

协作出错时，对照当时生效的原文、实际派单、本人实收记录和交件。证据不足先待核。要求已送达却漏写地点，就补地点并按原标准复核，保留清楚的规则。跨时区通知即使写齐规定的时间和地点仍无法确定唯一截止时刻，才在授权内补相应验收条件。两种原因并存时分别处理。

## Review evidence

Use only the check the decision needs. Try `python pingrook.py review-demo` from source or `python pingrook-multi-agent review-demo --zh` beside the extracted skill. These are fictional examples. No message, file change or live reader is involved.

1. **Replay the old answer.** Judge it against the assignment the author received. Leave that verdict open if the assignment is unknown. Then the recipient tries the unchanged answer against the new test. The old ferry sign `B 11:20 18:40` passes a check for berth B even after the goal becomes “last departure only”. Check for the last time and the absence of the earlier time. If the original genuinely meets the new goal, cite why in the existing review. Otherwise fix the affected check and its consumers. A changed character proves nothing about meaning.
2. **Check what the reader actually saw.** Before a first-use trial, screen the invitation, file name, preview and prior context as well as the sample. “Check the missing minutes” gives away the answer. Ask “What would you do next, and why?” Record the unaided response before discussion. Prior exposure makes a separate reader informed, unknown exposure stays unverified. An author can self-check. Neither role-play nor opening a blank chat establishes first use. [The helper](../scripts/review.py) classifies reported conditions only. A real observation still needs a real first encounter.
3. **Compare at delivery.** Keep an untouched version and a way back. With the same input, output channel and eight columns, `B 18:40` fits but `Bay B 18:40` becomes `Bay B 18`. A more explicit label costs the rider the minutes. Inspect the actual combined result with the consumer. If worse, keep the original or restore it within authority, then repeat the same check. Hold if restoration needs permission or the baseline is no longer valid. A program can check clipping. It cannot decide what readers prefer.

**三种情况各用一招，沿用原验收。**

- 改题先按实收旧题评价原件，再由接手人拿新条件反查旧件。若只查泊位，两班船也能通过“只留末班”的验收。核对该留的时间和该去掉的班次。确实能沿用时，在同一次复核里写明依据。只重查受影响的部分。
- 初见前看实际邀请、标题、文件名、预览和已有上下文。把“检查分钟有没有被截掉”换成“你下一步会怎么做，依据是什么”。先收原始反应再讨论。看过提示仍可独立做知情复核，接触情况不明就待核。
- 保留未改原件，在同一块八列屏上看最终显示。泊位全称更明确，却挤掉了分钟。保留能用的旧版，已替换则在权限内撤回本次变化并同条件复查。旧版也已失效或无权还原时先停。程序只验截断，偏好另看真实读者。

## Review sequence

1. **Preserve the original.** Keep a version or reference and the elements the user wants to retain. Capture exact feedback privately. Separate observations, assumptions and unknowns.
2. **Independent reads.** Choose one reviewer who did not author the work and another relevant non-author with a different perspective. Send both the same original, audience and intended outcome. Withhold the proposed cause, fix and other reader's opinion. Ask each for one specific observation, a plausible alternative interpretation and a cheap way to tell them apart. If either independent review is unavailable, record that gap.
3. **Direct discussion.** After both reads, share evidence with the author. Let participants question each other directly, look for a counterexample and improve the question. Follow [native authorization](host.md) on every route. No proxy replies.
4. **Decide and test.** The responsible lead records the decision, supporting observation, retained parts, disagreement and what would reverse the decision. Ask the original author for the smallest informative change within scope.
5. **Repeat the same check.** Use the same input, context, task and acceptance rule. If the change fails, revisit the cause. Preserve conflicting observations. Limit the verdict to the versions actually checked. Close the review once the decision is supported, or stop at the agreed budget.

For “these feel the same”, use [a paired comparison](approvals.md#compare-two-versions). Keep presentation, behavior and outcome separate. A single approved extra round ends after the named pair has been compared.

## Worked example · 活动通知

**Fictional original** — “Doors open at 9. Registration closes on Friday. The workshop begins at 10. Book at the front desk.”

**Reaction** — “I like the short sentences, but it feels confusing.” Preserve sentence length. The cause is unknown.

**Opening prompt** — “Read this once. What would you do next? Point to the words that led you there.” Ask about alternatives after capturing the initial response.

A first-time visitor might look for a booking deadline. A coordinator might worry that the opening time and workshop time will be confused. These are possible findings, never evidence that anyone was consulted. After independent replies, the author can ask whether each interpretation predicts a booking error or an arrival error.

For a booking problem, try moving the booking action next to its deadline. Keep both times and the wording unchanged. Ask comparable readers the same two questions about booking and arrival. If booking still fails, investigate whether “Friday” needs a date. Record unresolved uncertainty about arrival separately. Do not conclude that short sentences failed.

**中文操作卡**

- 保存原版。把“句子短很好，但读起来有点乱”拆成保留项和待查问题。用户说了什么、实际观察到什么、推测原因是什么，分别记录。
- 让两位非作者按不同视角独立看同一份活动通知。只发原件、读者和目标。先收齐各自观察与反例，再让原作者、两位评审直接讨论。缺一个就注明缺口。
- 如果怀疑报名动作和截止时间分得太远，先只把两句放到一起。编辑记录理由，并保留对入场时间的异议。按同样条件再问“怎么报名、几点到场”。若仍然答错，重查日期是否明确，保留短句。结论只覆盖本次对照。
- 已知“周五”错写成“周王”时，核对原始日期直接修正，省去交叉评审。
