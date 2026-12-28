# Pingrook 信鸦 · 多智能体协作 Skill

[English](README.md) · [复制主对话提示词](#主对话提示词) · [安装入口](skills/pingrook-multi-agent/SKILL.md) · [真实智能体接入](skills/pingrook-multi-agent/references/host.md) · [贡献与测试](CONTRIBUTING.md) · [MIT](LICENSE)

**在一个对话里开工，切到任何一位成员的对话里看进展。** 给正在用的智能体装一个 Skill，继续用熟悉的模型和工具。只用协作指令，无需安装 Python、申请新密钥或部署服务。

在支持原生跨窗通信的 Codex 应用里，打开作者对话能看到编辑退回的问题，切到核数员对话能核对他查了什么、怎样回答，再回编辑对话看哪一稿通过。每个发件窗口都要有用户本人的授权。[复制启动语、查看对话和暂停](skills/pingrook-multi-agent/references/chat.md)

![虚构简报评审，作者收到编辑退修，直接向核数员求证，修订后回交](docs/chat-zh.png)

你来决定谁能结案、哪些结果需要上交。成员可以主动找同事反驳或求证。喊停以后，还可以查到谁没确认。对话的显示和保留范围取决于宿主。

## 安装，选一种就好

**让智能体帮你装。** 把下载包或当前仓库链接一起发给助手，再复制这句话。

> 请用我提供的来源，把信鸦安装到当前项目。先检查内容，再把 pingrook-multi-agent 整个目录复制到当前工具支持的技能目录。已有版本先保留。不要运行脚本、配置模型或发消息。装完检查文件，并告诉我能否实际加载这个技能。

**手动安装。** 把 [pingrook-multi-agent](skills/pingrook-multi-agent) 整个文件夹放进目标项目的技能目录。Codex 用 `.agents/skills/`，Claude Code 用 `.claude/skills/`。其他工具按各自的目录规则放置。[一行命令、安装验证和卸载](docs/install.md)

## 主对话提示词

装好后，在目标项目的主对话里说你想拿到什么。比如这样。

> 用 $pingrook-multi-agent。帮我把两页调研记录整理成一份给同事看的简报。数字需要独立核对，先别发出去。

**第一次会先看到一张[启动表](skills/pingrook-multi-agent/references/chat.md#first-use)。** 主对话会说清为什么建议这么分工，列出目标和交付、员工数与同时工作上限、谁负责验收、可选功能、预算或停在哪一步，以及还有什么需要你决定。两名员工加主对话共三人，仍可以只让一人同时工作。

你可以说「不要分组，最多两人一起做，只开审阅汇总」。信鸦会更新同一张表，等你明确同意最新版才开工。启动表只在对话里显示，无需填文件。已有偏好会沿用，员工不会再问一遍。创建对话和各窗口发信仍需相应授权，定时默认关闭。

### 已经想好怎么分工

> 用 $pingrook-multi-agent。你是本项目负责人，留在这个主对话。请在当前项目新建“编辑”“作者”“核验”三个可见对话，各自加载同一个技能。目标是写一份让第一次参加活动的人看懂的报名通知。编辑负责验收，作者与核验员能直接求证。先核对各自真正可用的工具，再开始工作。我授权当前主对话向这三位发送本次任务、交接和停工消息。其他发件窗口各自向我申请一次权限。给我对话索引，只把需我决定的事带回来。不要发布。

### 只做规划，先不开新对话

> 用 pingrook-multi-agent 帮我组织一次方案评审。先确认大家各自能用什么工具，列出一件主管能定的事和一件需要我决定的事。先给我看分工，暂时不联系其他人。

### 沿用团队，直接退修

> 沿用现有对话。编辑把第二稿退给原作者，只复核报名截止日期。作者直接找核验员确认原始依据，再交回编辑复验。其他内容保留。不要另开对话。

### 看看谁在等谁，先别催

> 报名通知这件事，作者只找核验员求证，交稿照常找编辑。只用已有记录告诉我，哪一稿在等谁，最后能核实的是哪句话。别发消息。第一稿的回复如果迟到了，留在第一稿，第二稿要另外验。

[看一个暂停前后的例子](skills/pingrook-multi-agent/references/chat.md#follow-one-question) · 项目授权仍按发件窗口分别确认。

### 开启主管定时检查，可选

**默认关闭。** 安装、建队、普通发信和“继续做”都不会打开定时。只想让某一位主管定时醒来时，在那位主管的原对话发下面这一句。主对话本身负责检查时就直接在主对话发。

> 请启用本主管对话的定时检查。按北京时间每 30 分钟查看一次活动通知是否有新二稿。有新稿只检查报名日期，无变化不催。通过验收、我要求停止或累计检查 4 次，任一条件满足就结束。只用本对话，不创建新任务窗口。告诉我是否已启用和下次检查时间。

### 暂停、恢复或取消

> 暂停本团队。冻结新任务，逐级收齐所有人的停工回执。暂停本团队的定时检查，单独列出没回执的人和没核实状态的计划。

> 只恢复上次未完成的工作，沿用原作者，不重复已验收的任务。定时检查继续关闭。

> 取消本主管对话的活动通知定时检查，确认已取消。其他项目和计划不动。

独立身份、原生发信和定时运行由宿主提供。修改检查间隔会复用同一计划。跨窗授权按发件窗口分别确认，定时不会扩大权限。本地定时任务需要设备和应用可用。[定时能力与边界](skills/pingrook-multi-agent/references/timers.md) · [更多对话操作](skills/pingrook-multi-agent/references/chat.md)

## 在工作台看阶段

> 用 $pingrook-multi-agent。保留现有计划和手改的工作台。把每个阶段拆到可以单独验收的步骤，没拆的单列。开启阶段工作台，显示当前负责人、依据和下一步。先让我审核方案。

工作台默认关闭。首次启动表只在对话里。选用并批准后，主对话优先复用本项目已有记录。点击阶段或步骤可预览启动语，复制后在负责人的对话里核对再发送。

试试在示例的「核对样本与结论」中筛选「已选方向」，再换成「明确批准」。喜欢一个方向，还没同意投入。要让其他人据此开工前，可以先请主对话[提一个最小验证](skills/pingrook-multi-agent/references/approvals.md#one-small-check)，说清问题、代价和停止点。明确批准后才做，原任务里保留实测和仍未证实的部分。

用 Python 3.10+ 在源码目录运行 `python pingrook.py board --open` 看虚构示例。已有离线运行目录可用 `python pingrook.py board runs/first --open`。Windows 用 `python pingrook.py board --shortcut "信鸦工作台.lnk"` 创建带信鸦图标的示例快捷方式。[接入自己的项目、保留手改与跳转设置](skills/pingrook-multi-agent/references/board.md)

## 没有密钥也能跑

解压完整仓库，在根目录打开终端。需要 Python 3.10 以上版本，使用标准库。生成报告时请选新目录。

**改成只报末班船，原来的两班时刻还能过审吗？** 试试 `python pingrook.py review-demo --zh`。再看看标题提前暗示答案、加长站名把时间挤掉，会怎样影响验收。[这三个例子](skills/pingrook-multi-agent/references/feedback.md#review-evidence)只做本地演示，不写运行记录，也没有真人参与。

**想体验上图的核数场景，先运行这一行。**

```sh
python pingrook.py demo zh --out runs/zh
```

打开 `runs/zh/review.html`，选择作者 `author` 和数据核验 `analyst`。两份材料由编辑验收，只有最后的简报交给负责人。演示用的是虚构材料和预设规则。

**想核对完整的发布流程，再运行下面两行。**

```sh
python pingrook.py demo release --out runs/first
python pingrook.py verify runs/first
```

双击 **`runs/first/review.html`**。点 `writer` 看作者怎么问，点 `tester` 看对方收到什么。展开第 10 条退修、第 14 条提问和第 18 条回答，查看双方进程号和对应的问题。作者补了回滚方法。另一组发现有一项测试跳过，决定只做内部预览。知会没有引出连环回复。

![发布前退修，作者跨组找测试员补回滚依据，再把修改版交给主管](docs/flight.png)

```text
OK  20 matched pipe receipts
DONE  3/3 accepted  16/32 calls
```

这里跑的是 **5 个独立本地进程、真实双向管道、确定性规则**。演示不调用大模型。每个进程准备自己的发件内容，接收方从专用管道读取并回信。调度器负责安排时机和核对回执。磁盘文件用来恢复和追溯。

## 最值得试的一步，在问完还没答时暂停

逐条执行。第一条按设计返回退出码 2，代表已暂停。

```sh
python pingrook.py demo release --pause-after 7 --out runs/cut
python pingrook.py brief runs/cut
python pingrook.py verify runs/cut
python pingrook.py resume runs/cut
python pingrook.py verify runs/cut
```

暂停时先冻结新工作，指令逐级下发，4 名下级逐一回执。恢复后会换进程号，原问题 ID 保留，测试员接着回答。缺少回执会显示未确认。也可以加 `--pace 0.4`，在终端按 Ctrl+C。

运行 `brief` 时，第二稿作者正在等测试员回答。还能看到本轮 4 份停机回执。恢复后再运行同一条 `brief`，对照问题和答复编号。这个命令只读取记录，不唤醒团队。想限制某件任务能问谁，给它加 `"peers": ["tester"]`。省略时沿用原角色权限，空列表关闭横向联系。[配置说明](skills/pingrook-multi-agent/references/runtime.md)

想知道这份简报从准备到交付花了多少，运行 `python pingrook.py brief runs/cut --cost brief`。可以看到前置任务、调用次数、返工和含等待的耗时。最后一个 `brief` 是任务编号，换成 `notes` 就只查撰稿这一步。[统计口径](skills/pingrook-multi-agent/references/runtime.md#cost-of-one-output)

## 换成你的项目

1. 复制[发布配置](skills/pingrook-multi-agent/examples/release.json)或[研究配置](skills/pingrook-multi-agent/examples/study.json)为 `team.json`。先改目标 `goal`、原意 `intent`、边界 `bounds`。
2. 在 `team` 写明每人的直属负责人、角色、实际技能、允许动作和可答复的事实。用 `gateways` 指定向总负责人正式交接的人。横向讨论另设 `contact` 权限。
3. 每项任务填写 `owner`、`goal`、`skill` 和 `input`。用 `needs` 连接依赖，`require` 写必须出现的文本，`accept_at` 允许主管直接结案。配置 `hold: true` 可在开始前暂停。人数和并行宽度分开配置。
4. 依次运行 `python pingrook.py check team.json` 和 `python pingrook.py run team.json`。检查结果与实际证据。文本通过只说明指定词句出现，无法判断事实真伪。

换个场景用 `python pingrook.py demo study`。同一套程序会计算 4 条阅读记录的均值 41 秒，再由原作者补上便利抽样的限制。详见[运行说明](skills/pingrook-multi-agent/references/runtime.md)。

## 三次到访，怎么只来了两个人？

统计卡左边只写了“3”，右边说“来了 3 人”。撰稿人让核数人补上单位，核数人发现有人来过两次，把文案退回。两人最后查的是编辑合成的同一版。[看双方怎么直接退回和复查](skills/pingrook-multi-agent/references/shared-work.md)。

如果只是数三个房间标签，`python pingrook.py solo` 就能一个人做完并自检，不创建其他成员。

## 只批了样稿，其他人还可以干什么？

> 只批借用目录第 2 版的一行样稿，最多十分钟，编辑看过就停。独立盘点照常做。正式稿若已在编辑对话里得到我明确批准，核对原决定后按那个范围继续。

遇到投入大、容易牵动多组返工的选择，先把方案名遮住，看看实际结果差在哪，用户能改哪一步、要投入多少。接班、转派和合稿前都按最新决定核对。[离线试一次](skills/pingrook-multi-agent/references/approvals.md)，先完成样稿和盘点两项，收到模拟的正式稿批准后再完成剩下两项。演练文件没有实际授权效力。

## 只说“读起来不对劲”，团队怎么改

保留原稿与认可的部分，先让两位不同视角的同事各自看同一份材料。等他们独立指出问题，再让原作者直接交流。主管说明取舍，先改一处，用同一条件复查。明确的笔误直接修。[查看活动通知的例子](skills/pingrook-multi-agent/references/feedback.md)

## 主管说转达了，写稿的人怎么理解？

> 把截止时间和地点写清楚，比如可以做张表。请只转给受影响的作者，看看他会不会把“做张表”当成硬要求。重启后读回他的交接记录，再检查实际成稿。

[跟着两级交接演练走一遍](skills/pingrook-multi-agent/references/feedback.md#follow-the-feedback)。第一次停在送达但没回答，第二次停在交接已保存但还没验稿。恢复后，一句话也能通过，漏了地点就过不了。

## 人手不够或需要换负责人时

先看谁能复用、谁来验收。演练支持组内并发限制、前置稿次核对和次要任务延后。换负责人时先只读试接，核准后只保留一个当前任次，通知结果不明先核对。[查看用人、质量与接班操作卡](skills/pingrook-multi-agent/references/operations.md)。本地辅助模块不会开窗、发信或切换模型。

## 怎么让真实智能体参与

在支持独立身份的宿主，确认权限和范围后，可以这样说。

> 用信鸦组织这次评审。各自先证明能用哪些工具，分头验证。遇到缺证据的结论直接找原作者，主管可以退修。对外操作前全部暂停，并列出没回执的人。

[宿主接入和逐窗授权](skills/pingrook-multi-agent/references/host.md)讲解如何核验真实跨窗通信。[外部工具示例](docs/extensions.md)演示独立命令如何分析数据、主动改进方案和处理退修。内置示例使用虚构数据。接入自己的模型要单独核实权限和费用。

## 使用边界

本地运行器面向可信环境。插件拥有当前用户的权限。运行记录包含输入和答复，请勿上传。异常中断需要先核对外部影响，调用次数上限无法替代金额上限。详见[安全说明](SECURITY.md)和[版本记录](CHANGELOG.md)。
