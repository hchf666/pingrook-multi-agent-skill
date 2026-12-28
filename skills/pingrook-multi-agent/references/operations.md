# Staffing, quality and succession · 用人、质量与接班

Open this guide when there is a capacity gap, a change of method or a new decision owner. Keep routine assignments with their existing lead. For a small task use [the single-person path](shared-work.md).

## A role can have several members

Keep three records distinct. A reusable role describes outcomes, skills and checks. A named member has their own evidence, authority and reviewer. A host conversation has a verified address, a lifetime and a stop condition. A temporary engagement ends after the named result and handoff. A continuing conversation retains context subject to the host's policy. Neither lifetime activates a schedule or transfers permission.

For example, one catalog reviewer checks duplicate entries this week. Another reviewer with the same role covers missing labels for one shipment. Give each a separate member ID, relevant inputs and actual tools. Keep their evidence separate.

- The work lead states the missing capability or capacity, deliverable, current input revision, deadline or effort limit, and who will accept the result. Reuse a qualified available person first.
- Only unresolved gaps or competing allocations need a staffing decision. The designated allocator can reuse, queue, suggest a temporary or continuing seat, or decline expansion. It can be an existing lead. The work lead retains acceptance. Check both total and group capacity including other active assignments. No automatic hiring, new conversations or contact.
- Start a newcomer on one or two real, reversible, low-risk units of already authorized work with a named reviewer. When a trial is unsuitable, restrict work to supervised preparation. A drill can establish access only. Review the actual output, errors and corrections. Consider one next responsibility for that specialty, with explicit authority and a withdrawal point. Never inherit another member's approvals. A miss narrows the affected responsibility pending review.
- On return, read the previous lesson and its conditions. Apply, adapt or reject it using the present input and one observation. For instance, merging rows by title may suit one inventory but erase distinct editions in another. Preserve the counterexample in the existing authorized handoff when it will change the next decision.

## Cost per accepted result

Start with one usable result and an agreed quality bar. Count preparation, specialist work, reviews, failed attempts, corrections and integration across that dependency chain. Report actual usage units, returns and elapsed delivery time separately. Count shared inputs once. When comparing batches divide by comparable accepted results only. With none accepted, report the spend and blocker. Missing usage stays unknown. The [offline cost view](runtime.md#cost-of-one-output) measures reserved calls and clock time. Only the host can supply actual model usage or charges.

- **Continue** with the same person for the same question. Send the change, the source to reopen and the stop. If history is distorting the result, try an authorized, independent read-only reconstruction from current material. A clean context grants no authority. Consider a different specialist when the missing skill is demonstrated. Retain the [single-owner transfer](#one-current-decision-owner) for any authority change.
- **Add capacity** when an independent piece shortens delivery after onboarding, coordination and review. If a single required reviewer is the bottleneck, more drafts can increase the wait. Keep mandatory independent reviews even when slower.
- **Choose settings separately.** For difficult work prefer the strongest reasoning available within authority. For simple work or a task with credible parity, a lighter setting can be proposed with the ordinary assignment. Check the result before expanding use. Choose speed for the actual deadline and cost. If switching and rebuilding context consume the expected saving, stay put. Preserve settings the host cannot control. Label only confirmed changes as applied.
- **Credit contributions.** Keep a short link from who found the issue on which revision, through who corrected it, to who independently checked the result. If a later source revision fixes the problem, retain the earlier finding. Look for reuse under changed conditions and evidence that a peer could act on the handoff. Repeated reports of the same success add no evidence. Never rank or remove people by volume or spend alone.

## Preserve quality before reducing cost

1. Name the current reliable method, task family, representative material, checks and unacceptable errors. Compare the proposed cheaper mode on the same inputs with the same rubric. A good result on an unrelated task does not qualify it.
2. If critical checks pass and no existing pass is lost, consider a limited, authorized pilot. Track affected outputs from the last known good checkpoint. Continue independent review where required.
3. On a critical miss, stop relying on that mode for the affected class. Restore the verified method if authorized, otherwise hold that branch. Trace affected outputs since the last good check and recheck their consumers. Report uncertainty. Do not resume the cheaper mode on the strength of a single correction.
4. Cut or defer optional work before weakening checks. Preserve required review, safety, stop receipts and consent. If the remaining scope still exceeds the budget, show the unresolved choice. Do not increase spending or change model settings automatically.

[quality.py](../scripts/quality.py) provides optional host-side checks. `ready_for_review` validates a small evidence set for a particular member, reviewer and specialty. `quality_action` compares explicit case results for a fixed task kind, sample and rubric. A failed comparison before rollout keeps the baseline. In use it recommends restoration and rechecking. The host verifies evidence and performs any authorized action. These helpers never select a model, grant rights or certify real trial results.

## One current decision owner

Use an authoritative record per project and responsibility, with one current term, holder, stable entry and last confirmed checkpoint. A term identifies decision authority. A process restart, role label or chat title cannot change it.

1. Keep a candidate read-only. Give them permitted source records without a proposed answer. Independently reconstruct the goal, active constraints, exact input revisions, current user approvals and stop points, pending effects, next safe step and remaining budget. An authorized reviewer compares this with the confirmed state. Missing evidence or a changed checkpoint means the trial is incomplete.
2. Verify authority for this specific change. Freeze old decisions and relevant schedules, reconcile in-flight work and prevent the previous holder from acting. Missing stop evidence blocks the transfer. Preserve unrelated work. Recheck the expected term and checkpoint at the instant of transfer.
3. Commit a single new term and both redirect obligations together. The former conversation and stable project entry should point to the verified destination, effective term and stopped scope. Never copy restricted details into public locations. Recheck the current holder and term before each consequential action. Reject late actions from older terms. A return to an earlier holder still takes a new term.
4. Follow [native authorization](host.md) separately for each sender and destination. Reserve the original notice ID before sending. Keep pending, unknown and confirmed distinct. Reconcile unknown delivery at the receiver by that ID, even after restart. Never resend just because a receipt is missing. An unreachable old conversation remains an explicit gap. A directory update cannot prove native delivery.
5. After interruption, read the last committed state. Before commit the prior record stands, with the affected work still frozen until reconciled. After commit the new term stands even with outstanding redirects. Reopen only the permitted work. Do not restart a timer or grant access implicitly.

### Optional single-host helper

[handover.py](../scripts/handover.py) accepts a dedicated Python SQLite connection on a trusted local disk. Use a private location outside source control and short references to evidence. The adapter must authenticate each decision, enforce read-only access and check the current term at the point of action. A shared database alone cannot fence independent hosts.

| Operation | Effect |
| --- | --- |
| `start(db, seat)`, `current(db, project, post)` | Register an existing holder once and read the stable record. |
| `checkpoint(db, expected, reference, confirmed=True)` | Advance only from the expected record after external confirmation. Keep a new immutable reference for each change. |
| `transfer(db, trial, decision=ref, authorized=True, incumbent_stopped=True)` | Compare with the trial's original seat. Atomically change the holder and term and queue the two destinations. |
| `notices(db, seat)`, `reserve(db, seat, target, sender_authorized=True)` | Inspect status. Reserve only a pending destination in the current term. Persist uncertainty before one authorized attempt. |
| `confirm(db, ticket, receipt, verified=True)` | Record a verified native receipt against the matching original ticket. |

The true flags above represent evidence that the host has already verified. Never infer them from text, sample data or the existence of this file. Nothing here edits the offline team of a running job, opens a conversation or sends a message. Try the local drills from a source checkout with `python -I -B -S -m unittest discover -s tests -p test_operations.py -v`.

## 中文操作卡

- **成本和用人**　先定义一件合格结果，把准备、协作、复核、退修和合成算到同一条依赖链，共用前置只算一次。分别报用量、返工与交付耗时。尚未交成就报已花多少和卡点。不能凭用量淘汰成员。同题续用，只传变化、原件位置和停点。受旧上下文干扰先获准做独立只读试接，确有专长缺口再考虑换人。加并行要算上沟通和排队后仍能提前交付。
- **设置**　速度看时限与成本，推理看难度。难题优先用已授权的最高推理能力。简单或有依据预计等效时，可随单选轻量设置并复查。切换开销抵消节省就沿用。宿主无法调整或未获授权时保持现状。不能凭建议声称已切换。
- **成长**　按原件和版本保留谁发现、谁修正、谁复证。上游换稿消除了错误，仍保留下游先前的发现。看换条件后能否复用、同事是否据此解决了问题。同一成果反复汇报不增加贡献。

- **分工**　岗位模板只写职责、技能和验收条件。同岗可以多人，每人单独核对身份、能力证据和权限。临时会话约定交到哪一步结束，常驻会话也不自动轮值。主管报缺什么、交什么、前置版本、投入和验收人。仅有缺口或跨组争用时，由获授权的人员统筹者查复用、排队或增人，同时核全局与组内余量。无需专设一岗。
- **试岗**　从已授权的实际工作中取一两件低风险、可撤销的小任务。按专长保留验收依据，只考虑下一步职责。其他专长、发信、审批等权限仍单独核实。上次按标题合并图书，这次遇到同名不同版，保留反例并拒用旧规则。练习成绩不能代替真实试岗。
- **质量**　同类、同样本、同标准验证后才考虑小范围降档。漏掉关键错误就停用受影响的方法，按权限恢复上次可靠方案，回查从最后确认点起的产物和下游。预算紧先减次要工作。前置稿或用户授权不匹配只停关联分支。全局停工优先。
- **接班**　候选人独立只读试接，复述当前事实、批准范围、待核效果和下一步，验收人对照已确认记录。确认旧任停止、授权有效且记录没变，才切换唯一任次。旧会话和稳定入口分别提示新去处。中断读回最后确认状态，未知送达按原编号核对，不重复发送。任次不等于会话或进程编号。
- **边界**　[运行配置](runtime.md)能控制单次演练的并发、输入稿件和任务顺序。上面的两个适配辅助模块供宿主按需接入。真实身份、只读隔离、跨项目配额、权限变更、切换模型、回查和通知都需要宿主实际执行。
