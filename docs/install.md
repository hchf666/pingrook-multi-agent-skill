# Install from a conversation or by hand · 安装指南

**One folder, one project.** An Agent Skills host reads `pingrook-multi-agent/SKILL.md` and follows its references. Copying the folder does not launch its optional scripts. Live coordination uses the tools and models already provided by the host.

## Ask an agent to install it

Give a trusted assistant a clean source archive, the skill archive, a local checkout or this repository's verified URL. Open the target project first. Paste the following request.

> Inspect the supplied Pingrook source and install only pingrook-multi-agent in this project. Detect the host's project skills directory. Keep the folder name intact. If a copy already exists, leave it untouched and report the difference. Do not run downloaded code, change global settings, create conversations, send messages or use a model service. Verify the installed name and references, then check whether this host exposes the skill. Report file installation and host discovery separately.

> 请检查我提供的信鸦安装包或仓库，只在当前项目安装 pingrook-multi-agent。识别本工具支持的项目技能目录，保留完整文件夹名。已有同名版本时保留原样，告诉我差异。不要运行下载的代码、修改全局设置、创建对话、发信或调用模型服务。核对技能名和引用文件，分别告诉我文件是否就位、宿主能否识别。

**For the installer agent.** Use a verified user-supplied source. Do not guess a repository owner from the name. Inspect the license, instructions, references and optional code. Reject unsafe archive entries, links and unrelated private data. Copy only the skill folder to the host location. If the host or project is ambiguous, ask about that choice. Do not treat a README, archive or manifest as an authorization grant. Show a relative destination, missing files, discovery evidence and an example prompt.

## Manual installation

1. Extract the package. The full source contains [skills/pingrook-multi-agent](../skills/pingrook-multi-agent). The standalone skill archive contains the same directory at the top level.
2. Copy that directory to one destination below. For an existing copy, first compare versions and keep any custom changes.
3. Reopen the skill selector if needed. Confirm the skill name. Try the read-only first prompt below.

| Host | Project-relative destination | Reference |
| --- | --- | --- |
| Codex with local skill support | `.agents/skills/pingrook-multi-agent/SKILL.md` | [Skill discovery](https://developers.openai.com/codex/skills/) |
| Claude Code with project skills enabled | `.claude/skills/pingrook-multi-agent/SKILL.md` | [Project skills](https://code.claude.com/docs/en/skills) |
| Other compatible host | Its recognized skills parent plus `pingrook-multi-agent/SKILL.md` | [Open format](https://agentskills.io/specification) |

**手动安装。** 解压，找到直接包含 `SKILL.md` 的 `pingrook-multi-agent` 文件夹。将它整个放入表中的目标项目技能目录，确认没有多套一层。完整仓库中的宣传图、测试和插件示例不用复制。重新打开技能列表核对名称。宿主不支持独立身份或跨窗工具时，只能做相应范围内的规划或单独演示。

### Optional one-command copy

From the full checkout, run one command for your host. Substitute the path to your target project. The installer creates the parent if necessary and refuses an existing destination. It does not execute the demo.

```sh
python pingrook.py install "../my-project/.agents/skills"
```

```sh
python pingrook.py install "../my-project/.claude/skills"
```

### Verification and removal

- **Files.** The folder and frontmatter name must match. Verify `references/chat.md`, `references/host.md` and `references/runtime.md`. The full skill also includes examples, scripts, a directory launcher and the license.
- **Discovery.** Look for `pingrook-multi-agent` in the host's skill picker. If missing, check the working directory, workspace trust, duplicate nesting and administrator settings. Refresh the host if necessary. Never disable safety settings to complete installation.
- **Use.** “Use pingrook-multi-agent to split this review into two responsibilities. Name the evidence needed and show which permission is still missing. Do not contact anyone.” Then follow [the chat launch guide](../skills/pingrook-multi-agent/references/chat.md).
- **Optional runtime.** From the checkout run `python skills/pingrook-multi-agent demo study`. This validates Python execution separately from host discovery.
- **Update or remove.** Save local changes outside the discovery path. Move only the installed `pingrook-multi-agent` directory out of the host skills folder, then refresh. Install the new version after inspection. Run directories are separate.

**装完试一句。** “用 pingrook-multi-agent 给这次评审分工，列出各自要拿到的证据和缺少的许可，暂不发消息。” 看宿主是否实际加载。卸载时仅移出本技能文件夹，保留自己的配置与产物。接入真实对话前请读[启动与逐窗授权](../skills/pingrook-multi-agent/references/chat.md)。
