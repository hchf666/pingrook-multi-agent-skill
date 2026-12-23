# Design notes and publishing checks

## Why the first screen looks this way

- [Agent Skills specification](https://agentskills.io/specification) informed the directory name, short metadata and progressive loading of references. The [skills CLI](https://github.com/vercel-labs/skills) is one example of discovery by name and source. Our folder also works as a manual installation.
- [uv](https://github.com/astral-sh/uv) pairs short commands with visible outcomes. The first run here has a concrete result to check. [HTTPie](https://github.com/httpie/cli) illustrates how to offer an offline starting point. The release rehearsal uses local processes.
- [LangGraph](https://github.com/langchain-ai/langgraph) and its [persistence guide](https://docs.langchain.com/oss/python/langgraph/persistence) prompted a separate recovery exercise. This implementation uses its own state machine, process pipes and local JSON checkpoint.
- The [MIT license text](https://opensource.org/license/mit) permits redistribution with its notice. The full checkout and standalone skill both carry it.

## Search and discovery

GitHub's [repository search guide](https://docs.github.com/en/search-github/searching-on-github/searching-for-repositories) explains which fields are searched by default and when to add `in:readme`. [Topic guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics) covers the topic format. [Google Search Central](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) discusses descriptive headings and useful content. Indexing and placement depend on external services.

The proposed [repository name, description and topics](github.json) are metadata for a maintainer. GitHub does not apply this JSON automatically. Copy those fields into the public repository settings when authorized. The [offline coverage check](../tools/discovery.py) tests only literal phrases, excluding the project name. It cannot establish public search performance.

After publishing, use an unauthenticated browser where available. Record date, query, search surface, whether the repository appears, first result page and any title mismatch. Test these without the brand first.

| Surface | Sample query |
| --- | --- |
| GitHub repositories | `"multi-agent orchestration skill"` |
| GitHub repositories | `"多智能体协作" "任务编排"` |
| GitHub repositories | `"agent-to-agent messaging" in:readme topic:agent-skills` |
| Web search | `site:github.com Codex 跨对话协作 多智能体 Skill 暂停恢复` |
| Web search | `agent team skill let agents question each other pause resume offline` |
| Skill directory if included | `multi-agent orchestration` and `多智能体协作` |

Check the exact repository slug separately to distinguish missing indexing from poor query relevance. Revisit after one and four weeks. Improve examples and plain-language headings when queries fail. Record unlisted directories honestly.

## Release checklist

1. Run the tests, scale test and phrase check in [CONTRIBUTING](../CONTRIBUTING.md). Inspect all three demos. Test a pause between a question and its reply.
2. Inspect the skill, executable code, local links, versions, license, permissions, examples and project metadata. Confirm actual authority to publish the chosen material and license.
3. Build from the explicit file list with `python tools/package.py OUTPUT`, choosing a new output directory. Examine archive member names and checksums. Extract under a new path and rerun the offline tests from the extracted checkout.
4. Keep local evidence private. Publish only after a separate authorization. Verify discovery and installation using the actual published address. Record any untested host or platform.
