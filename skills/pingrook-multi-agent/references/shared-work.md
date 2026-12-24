# One result, several specialties · 多人共做一件成品

## Decide who needs to be involved

Ask what someone can observe in the finished work. Agree on one question that every contributor can answer from the same permitted sample. Keep specialist checks separate. A reader can tell whether two quantities are labeled differently without seeing confidential source rows.

If one authorized person can complete and check a small task and no independent decision is required, let that person do it. Say which check they ran. Keep any existing approval, review, access or stop requirement. Never downgrade a team task to avoid a missing permission.

For a shared result, describe each responsibility by the decision it owns, a tool or skill actually available to its owner, and the error it can catch. A contributor can cover several compatible responsibilities. An author cannot provide their own independent review. Two people repeating the same check may supply replication but leave a different skill uncovered. Report that gap.

## Work on the same version

1. Name the final assembler and the reviewer with decision authority. Assembly alone grants no authority to approve, contact new people, publish or change scope.
2. Identify which outputs touch. Give neighbors the same small versioned excerpt or runnable input with its expected outcome. Share only what both can access. Keep unrelated context and private inputs local. If the permitted views cannot be compared, record the gap.
3. Each neighbor checks what the other supplied against the common question. Either can return a conflict to the relevant author via an [authorized direct route](host.md). Include the version, observation, consequence, and smallest check that could resolve it. Let the author correct, challenge or explain the trade-off. A handoff can go back in either direction. Avoid a cycle of task prerequisites.
4. The assembler combines only compatible revisions. Return the same combined sample to the affected people for a final check. Preserve a failed observation or disagreement. A reply about an older version does not cover the current one. Reopen only the affected parts, observe the revision budget and stop if a check is unavailable.
5. Verify [the approved scope](approvals.md) at each handoff. Send the checked result through the designated gateway. Report what remains untested.

## 中文操作卡

- 先用一句每个人都能判断的话说明成品要达到什么效果。每项分工写清能实际使用的技能、要做的决定和可能漏掉的错误。允许兼岗。有两个核数人，仍可能没人看单位是否写清。
- 指定一人负责合成。相邻岗位看同一版、同一小段结果，任何一方都能就具体冲突直接退给对方。交接写明版本、观察、影响和可验证的改法。原作者可以反驳。只让有权接触这段信息的人参与。
- 合成后把同一份新结果给相关人员复查。旧稿通过不能代替新稿复查。授权不足、输入不能共享或检查未通过时，只停相应依赖。合成权不扩大验收、发信、花费和发布权限。
- 一个人能在原范围内做完的小活就直接做，注明自检。需要独立审批时仍须找有权的另一人，不能把一人兼岗算作独立复核。

## Rehearse a conflict · 到访统计卡

> Can a reader tell how many visits came from how many people?
>
> 读者能否分清到访次数和实际人数？

The editor also assembles the preview. The analyst can count distinct visitors from fictional records. The writer checks whether each number has a clear unit. The decision owner reviews the assembled card. Only the analyst's worker gets the raw event list. The trusted operator can still read the project and checkpoint.

| Version | Visits field | Caption | What to inspect |
| --- | --- | --- | --- |
| r1 | 3 | 3 people | One person came twice. The analyst returns the caption to the writer. The writer returns the bare number to the analyst. |
| r2 | 3 visits | 2 people | Each author returns their own fix. Both inspect identical combined output before the editor submits it. |

Inspect [the project](../examples/card.json), [the Python plugin](../examples/card.py) and [fictional sample decision](../examples/card-approved.json). The plugin runs as your account. From the source root, in a fresh output folder, run each line separately.

```sh
python pingrook.py run skills/pingrook-multi-agent/examples/card.json --plugin skills/pingrook-multi-agent/examples/card.py --decisions skills/pingrook-multi-agent/examples/card-approved.json --out runs/card
python pingrook.py verify runs/card
```

Open `runs/card/review.html`. Compare the two `challenge` messages, replies and final `ask` messages. This example uses rules, versioned text and real process pipes. It checks a fixed problem with the plugin. It does not assess arbitrary skill quality, grant permissions or publish the result.

打开回放看两条反向质疑、两位作者各自的改稿和两条针对同一合成稿的复核。原稿里“3”缺单位，“3 人”把重复到访也算成了新人。结果应为“3 次到访，2 位访客”。另选新目录，去掉 `--decisions` 再运行第一行，预期退出码为 2，样稿没有获得演练授权，任务不会发出。

## Rehearse a small task · 单人自检

```sh
python pingrook.py solo
```

One operator counts the three room tags in [the input](../examples/solo.json) and compares the result to `North=2, South=1`. No participant processes, messages or run folder. The command cannot approve a team checkpoint. Use `solo FILE` for another small, non-sensitive example. The result is printed locally.

这个例子只统计三个房间标签，直接打印结果和自检结论。没有额外成员、独立评审或宿主对话。
