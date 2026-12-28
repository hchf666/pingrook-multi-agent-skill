# 阶段工作台 · Stage board

工作台默认关闭。只用对话时无需安装依赖。首次组队表只在主对话里展示，不能转存为进度文件。用户选用并批准工作台后，才在获准范围内接入已有工作记录。没有可读记录或没有本地运行能力时，在对话里按需列出阶段和缺口。

## 先看目标项目

1. 先只读核对目标、现有阶段、任务、实物、审批依据、正在看的版本和用户手改的界面。只使用本项目准许的材料。确认用户想启用的功能。沿用已有编号，旧件缺少对应验收记录时标为 `unknown`。
2. 用能分别判断成败的产出划阶段。例如简报项目可以先确定样本，再核对结论，最后交稿。负责人把每个阶段拆成步骤，每步有唯一的下一步责任人、验收条件和可复查的依据。还不能拆的阶段写明下一项待定问题，排在“尚未细分”。不强制固定层级、人数或阶段数。
3. 先用原有工作台。已有兼容记录直接读取。格式不同，优先就地小改已有映射，或经授权从原台账投影最少的进度字段。仅当缺少界面且用户选择了工作台时，使用随技能提供的通用底稿。不要复制整个项目或覆盖现有页面。
4. 在已有授权内，负责人只在实际状态变化时更新相应条目。先复读最新记录，核对稿次和人工修改，冲突时保留双方依据并停下该条更新。原子替换记录，保留原始验收与退修历史。来源断开时不凭聊天猜完成。下次调用复用同一入口、编号和选项。
5. 早期建议可以关联后续多个阶段或步骤。保留出处，分别在目标位置复核、保留或推翻，写清理由。建议本身不改变开工或验收状态。盲评揭示前不向盲评者展示会泄题的记录。

## 打开与重开

从源码根目录运行。已安装时将 `python pingrook.py` 换成 `python <技能目录>`。下列命令各自独立。

```sh
python pingrook.py board --open
python pingrook.py board runs/first --open
python pingrook.py board my-project.json --open --port 48731
python pingrook.py board my-project.json --shortcut "Pingrook.lnk" --port 48731
```

- 不给路径时显示[虚构调研示例](../examples/board.json)。传已有运行目录时，直接验证并读取 `state.json`，按依赖层次自动分组。真实项目传自己的进度 JSON。工作台每两秒读一次，不监控私人对话，不会自行修改记录、运行任务、发消息或批准。
- `--open` 打开浏览器。没有自动打开时复制终端里完整的本机网址。用 Ctrl+C 关闭服务。启动后地址仅限本机，含随机访问路径，不分享。可省略端口，让系统自动选择空闲端口。
- Windows 的 `--shortcut` 只新建指定位置的快捷方式，拒绝覆盖。它引用本机 Python、技能和可选的项目位置，留在本机。双击后用信鸦图标打开工作台。移动安装目录后重新创建。其他系统直接用上述打开命令。
- 同一浏览器、端口和项目可恢复所选阶段、展开项与状态筛选。浏览器禁用本地存储时仅保留本次页面状态。正在展开阅读或预览时，新件排队。换人、暂停、数据损坏时优先提示，核实前不能使用旧入口。点击“查看更新”切换。
- 为已授权的负责人绑定对话时，单独指定 `--routes private-routes.json`。只用宿主核实过的直达链接。先预览、复制、打开目标对话，确认项目、当前身份和授权范围后自行粘贴发送。复制被拒绝时文字自动选中。没有链接或系统不支持跳转时，按负责人名称和项目手动打开。用户点击不是发信回执，逐发件窗口授权仍按[宿主要求](host.md)核对。

## 分开看进度和决定

在示例的「核对样本与结论」里筛选「已选方向」可看到晚间需求。换成「明确批准」没有结果。切到「确认调研范围」再筛选，有一项明确批准，两项内部验收。青色表示内部验收，紫红色表示已选方向，灰色表示仅已读，绿色表示明确批准，蓝色表示仅批试样。每种标记均有文字。进度只累计内部验收，每步最多一次。

退修后仅显示新稿的状态。旧批准显示「旧决定失效」和原出处，不能拿来放行。查看「复算有效样本数」可见一次小验证的结果和未证项。「整合结论与范围说明」保留了偏好和纸面推演，尚在等明确批准。预览含决定的步骤或阶段只请求核对，复制和跳转都不能启动验证。

## Record contract

The board is optional. Keep launch review in chat. Read existing plans, accepted work and outstanding decisions first. Use the project's own view if it meets the need. For a new view use the installed template directly. For an existing trusted customization use `--view DIR` with compatible `index.html`, `board.css` and `board.js` there. The server reads those three assets at startup and uses the packaged icon. It never writes into the directory. Treat custom JavaScript as trusted code with access to displayed records and configured links. Never load a third-party view without inspection.

A project file is a UTF-8 projection of authorized work records, maintained by the host or responsible lead. It has one source of truth. Do not create a second plan or export the chat setup. The server polls this file or a verified offline checkpoint. It cannot infer results from a conversation, authenticate user consent or translate arbitrary old formats. If there is no eligible data source, leave progress unverified. Without a board, continue the usual chat workflow.

- Use a stable `project` ID, `goal`, `people` mapping stable IDs to labels, and ordered `stages`. Optional `locale` is `en` or `zh`. Optional project `status` defaults to `open`. Use `paused` or `unconfirmed` with a `reason` on holds. IDs start with a lowercase Latin letter, then lowercase letters, digits, underscores or hyphens. Keep IDs under 32 characters and never recycle them.
- Each stage has `id`, `title`, `owner`, `steps` and optional `next`. An empty list requires `next` and is excluded from the denominator. Choose the number and order of stages for this project. Stage and step IDs share a namespace.
- Each step has `id`, `title`, current `owner`, `check`, `next`, `state`, optional `evidence` and positive integer `rev` (default 1). States are `unknown`, `planned`, `active`, `revision`, `review`, `blocked`, `done`. Each defined step counts once. Only `done` counts toward completion and requires both evidence and `accept` with reviewer `by` and matching `rev`. A returned draft keeps prior receipts in the source history. Advance `rev`, remove current acceptance and mark the new work pending. A stage completes only when all its defined steps pass.
- Only steps needing a decision add `plan` and, when available, `decision`. See the [fictional record](../examples/board.json) and [approval fields](approvals.md#one-small-check). Bind the plan to this `project`, the step ID as `item`, the current revision as a string `version` and the decision lead. Set a project-level `lead` only if the project owner can also verify decisions. Use `source`, `via`, `ref`, `kind` and a frozen copy of the original `terms`. A `direction` can include a short `choice`. A withdrawal uses `source` set to `withdrawn`. Never silently retarget the old terms on revision. Archive prior measurements before a return.
- A proposed small check may preserve `preference` and `paper` on that step. Put the question in the sample plan and the verified `result` on its decision after internal review. Distinct text and color identify acceptance, read, direction, approval, sample and outcome. Filters apply within the selected stage. Only internal acceptance counts as progress. Runner views label plan versions separately because a proposal and an author's draft can have different numbers.
- Optional `notes` entries carry `from` (stage or step ID), `ref` (source evidence), `text` and `targets` (stage or step IDs). Optional `decisions` is keyed by target with `by`, `verdict` (`keep` or `drop`) and `reason`. Keep the source visible after rejection. A decision on an idea never approves the work.
- The optional private routes file has the same `project` ID and a `people` object mapping IDs to objects with matching `name` and verified `url`. Use plain HTTPS conversation links or a host-provided Codex thread link, without credentials, query or fragment. A change of owner requires a distinct ID and a fresh mapping. No routes are attached to rehearsals. Do not commit routes, real records or shortcuts.
- The loopback endpoint is read-only. A random URL protects against casual discovery, not other privileged users on the machine. Use a trusted browser and host. The board remembers navigation IDs and filters in browser storage for the same origin and project. Reuse a free fixed port to restore them across restarts. The page does not persist draft text, prompts, searches or conversation links. Keep sensitive data out of records.

## Try the two paths

Run `python pingrook.py board --open` to inspect the sample, open a step, follow a suggestion to its source and preview a prompt. For an independent software example use a fresh run directory.

```sh
python pingrook.py demo release --pause-after 7 --out runs/board-check
python pingrook.py board runs/board-check --open
```

The intentional pause exits with code 2. In another terminal, run `python pingrook.py resume runs/board-check` for this fictional exercise. The accepted count changes from 1/3 to 3/3. If reading a step, apply the queued update. Stop the server with Ctrl+C. Creating or viewing a board never starts a worker.
