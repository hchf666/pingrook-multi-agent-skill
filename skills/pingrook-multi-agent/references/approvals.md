# Approve a specific change · 只批准当前这一步

Use this check for a consequential choice, a costly commitment or a change likely to cause rework for other people. Let the responsible lead handle routine details within an existing decision. Keep evidence of decisions separate from authority to contact someone, spend money, use tools or publish.

## Before committing resources

1. **Show the whole change.** Have the people who will do or consume the work describe the goal, observable features, sequence, what the user can still change and the result of each intervention. Name the teams affected, effort, irreversible steps and the cheapest representative sample.
2. **Hide the labels.** Remove names, branding and option numbers from the proposed outputs or steps. Can an affected reader tell the options apart by what happens, what they can control or what they receive? Record one distinguishing observation. If none exists, clarify the real choice or merge equivalents before asking for a commitment. A single proposal can be compared with today's behavior. Never invent an independent check.
3. **Tell the user before the work.** Present the meaningful choice, cost, trade-off and stop point. Ask only for a decision still missing. An announcement, silence, a lead's preference, an old ticket and a successful sample do not authorize a larger commitment.

For example, two catalog layouts both say “available”. Remove the titles. One offers a single total. The other lets the reader see which item is free before making a trip. If both contain only the same number, changing the titles will not resolve the choice.

## One small check

Keep a preference, a prediction and an observation separate. If the next decision is reversible and nobody relies on the prediction, keep discussing it. When a dependency matters, ask about the cheapest check that could change the next action. Specify the input version, one question, the method, a cost ceiling, who will review the result and when to stop. Wait for the user's explicit approval of those terms. Record actual findings, source and remaining uncertainty on the original task. A negative or inconclusive result can close the check. Hold any work that needs the unsupported assumption. A positive observation still needs separate authority for the next commitment.

**按需做一次小验证**　用户偏好在一行里并排看到两个数。纸面推演认为放得下。只讨论版面时可以继续比较，别安排试做。准备按这个假设排整份简报时，再提出「用第 2 稿的一行匿名记录，检查两个数会不会换行。一人五分钟，编辑核对，交一行观察就停。是否批准这一次？」用户只说喜欢这个方向就继续等。明确批准后，原任务记下实测条件、观察、出处和未证项。例如，桌面宽度放得下，手机宽度仍未测。保留原偏好和推演。不能据此直接排整份简报。已有相同条件的可靠证据，先复用。

**Optional offline rehearsal.** The catalog example remains unchanged. To exercise this behavior in a private fixture, give a single `sample` plan a nonempty `question` and copy it into the decision's exact `terms`. Keep its one task and the consumer's production plan separate. Supply `kind` with `read`, `direction`, `internal` or `approved`. Only the last can match a user grant. Legacy snapshots omitting `kind` keep their previous explicit-user meaning for ordinary plans only. A check has one attempt. A returned attempt cannot automatically retry.

After the check is internally accepted the runner pauses before dependent work. Inspect the output. On resume, include `result` on the original check entry, tied to the assigned approval reference, task and accepted attempt. For example, if the approved question was “Does the row show the count beside the item?” this fictional observation records a narrow finding.

```json
{"task":"proof","rev":1,"approval":"fictional-proof-2","ref":"proof row 1",
 "observed":"Camera and 2 available appear together.","unknown":"Reader comprehension.",
 "verdict":"supported"}
```

A result cannot be prefilled. Supply the full current snapshot when resuming. Only `supported` plus the consumer's own matching decision permits dependence. Use `failed` or `unclear` when appropriate. Do not fill in a positive verdict to advance the workflow. The runner checks declared evidence and cannot verify the truth of the observation or user identity. A standalone check can close with any recorded outcome. For a runnable test from the source tree, use `python -m unittest discover -s tests -p test_system.py -k check_`.

## Compare two versions

When alternatives seem interchangeable, hide names and compare three things separately. If a direct test is feasible and authorized, preserve the starting state and give each version a fresh copy. Keep the input, task and success check fixed. Never start the second version from the first one's output. If the starting conditions differ, disclose that gap and limit the conclusion.

Take the same three fixture rows, Camera, Camera, Tripod. Ask how many camera copies are listed.

| Check | One line per copy | Grouped inventory |
| --- | --- | --- |
| Presentation | Three lines with a repeated label | Two labels with totals |
| Actual behavior | The tool preserves one line per input row | The tool groups identical labels and counts them |
| Outcome for this question | Two cameras | Two cameras |

The displays and operations differ. The answer agrees on this input. Neither speed nor reader preference was measured. If only the color changed, record a presentation difference alone. If a repeated item goes missing, record the changed result even if the screens look identical.

**One more round.** Record the decision source, round, starting state, exact pair, allowance and stop point. When the user grants one extra comparison, finish just that pair and report it. Pause and resume retain the remaining work and budget. A completed pair, a third option, a changed baseline or a production rollout requires its own applicable authority. Do not infer another round from a wake-up, more budget or a favorable result.

For the local runner, use a separate sample plan for each round. Give both tasks the same immutable input and plan. For example, set `scope` to `Round 2 only / inventory-v1 / lines-v1 vs counts-v1 / one pass each`, set `stop` to `Report both results and stop`, and use zero revisions for a single pass. Include the same terms in the fictional snapshot. A round 3 plan with a different scope cannot use the unchanged round 2 terms. The runner compares declared terms within a run. It cannot detect a renamed trial, verify identical inputs automatically or prevent reuse of a copied snapshot in a new directory. The host must track consumed decisions at the source.

**两版对照**　先去掉名称。能直接试就从同一初始状态分别取副本，使用同样的输入、任务和检查方法。分别记录呈现看起来怎样、实际执行了什么、结果有何差别。起点不能复现时，写明缺口。比如两条相机记录加一条三脚架记录，逐行列出和按品类计数的呈现与处理方式不同，但对“有几台相机”都得到两台。没有测过就不推断哪个更快。

**只加一轮**　记下授权出处、轮次、起点、两个版本、投入和停止点。中断只续未完成的部分。对照完成就报告并停下，不能顺延到下一轮、换第三版或直接生产。离线演练每轮单列一个试样方案，轮次和版本写进 `scope`。真实授权是否已用完由宿主核对，复制配置不会续权。

## Carry one current decision

Record project, item, proposal version, stage, precise scope, effort ceiling, stopping point, responsible lead and where the user decided. Use a short private reference to the actual decision. Keep proposals, notification, sample approval, production approval, withdrawal and completion distinct. The proposal version identifies the approved approach. A correction inside that scope can advance the draft number without changing the proposal.

| Evidence | Permitted next step |
| --- | --- |
| Read, internally accepted, or the user chose a direction | Keep the evidence and revision. Ask only for the missing commitment before acting. |
| Only notified, unclear, superseded or withdrawn | Hold the affected branch and its consumers. Keep already authorized independent work moving. |
| User approves a sample | Make and review only that sample. Stop there. No rollout or automatic integration. |
| User approves production in the responsible lead's own conversation | Verify the original decision. Proceed within those terms. Record it for the owner without another approval round. |
| A prior order says “continue” after scope, cost, version or stop point changed | Preserve existing work. State the exact difference and resolve only that change. |

Check at takeover, assignment, reassignment, resume, timed wake, handoff and integration. Compare the latest verified decision with the proposed step and the inputs it uses. Check for withdrawal, completion and remaining effort. Never renew a spent allowance on resume. If the origin is inaccessible, ask the authorized decision holder to verify it at the source through an allowed route. A copied claim alone carries no authority. A general stop still freezes the whole team.

## 中文操作卡

- 大改或多组联动前，相关人员先说明目标、可辨识特征、步骤、用户能在哪儿介入、介入后结果如何变化，以及预计投入和可能返工的范围。去掉名称和编号再比较，指出实际能分辨的差别。只有一个方案就和现状比。看不出差别时先改清楚问题。
- 先告知关键选择和代价。分开记“已通知”“仅批试样”“已批正式制作”“已撤回”。记录项目、对象、方案版本、阶段、范围、投入上限、停止点、主管和原决定的可核实出处。用户在负责主管的原对话直接批过，核实后即生效，按范围交接，无须再找总负责人批准。
- 接班、转派、恢复、定时唤醒、交付和集成前核对最新决定，以及相关输入是否仍可使用。旧单、沉默、主管的偏好、样稿验收都不能扩权。缺一项就指出具体缺口，只停相关分支及下游。已授权的细节归负责人。全局停工指令始终优先。
- 例如，用户只批了借用目录第 2 版的一行样稿，限十分钟，交编辑看完就停。另一人照常盘点库存。做完样稿也不能自动制作整份目录。若用户直接在编辑处批准两行正式稿和本地合稿，确认原始决定后继续，仍须在对外分发前停下。

## Rehearse the boundary locally · 离线复验

Run each line from a fresh checkout. A process exit of **2** on the first line means a confirmed pause here. See the reason in the output. The sample and independent count complete. The full edition was only announced. After the simulated user decision in the editor's conversation, the remaining two tasks finish.

```sh
python pingrook.py run skills/pingrook-multi-agent/examples/catalog.json --decisions skills/pingrook-multi-agent/examples/sample-only.json --out runs/catalog
python pingrook.py brief runs/catalog
python pingrook.py resume runs/catalog --decisions skills/pingrook-multi-agent/examples/catalog-approved.json
python pingrook.py verify runs/catalog
```

- [Catalog](../examples/catalog.json) declares optional named `plans`. A task's `plan` selects one. Each consumer of a gated input names the same plan for work inside the boundary or a separate plan for a new commitment. Separate sample and production work explicitly. A lead must have review authority.
- [Sample only](../examples/sample-only.json) and [full local packet](../examples/catalog-approved.json) are **fictional decision snapshots**. Each entry names the source, conversation role (`via`), a private reference (`ref`) and exact `terms`. Only a simulated `user` entry from the designated lead or project owner can match. Missing, stale or withdrawn entries block affected work, including consumption of previously completed inputs. A malformed snapshot fails validation.
- Supply a complete current snapshot on each gated run or resume. An omitted snapshot grants nothing. Reuse verified decisions that are still valid. No new user vote is needed. `--clear`, `--recover`, extra budget and old logs cannot replace it. Look in `brief` or `review.html` for the decision status. Once independent work drains, the local processes shut down with receipts.
- This runner checks declared terms at session boundaries and uses that snapshot for the session. It cannot verify identity, measure actual expense, watch for new decisions or classify task meaning. Pause to change decisions. In live use, verify each action against the host's current user evidence. Never give a plugin, a message or a fixture authority to act on a real account.

上面四行依次演练只批样稿、查看待批项、沿用主管处已确认的决定、核对结果。示例文件只是虚构输入，不能授予真人权限。运行中变更决定需先暂停。实际沟通、定时、费用和发布仍按宿主与用户授权执行。
