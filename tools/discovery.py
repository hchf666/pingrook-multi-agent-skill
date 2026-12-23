"""Check presence on plain-text discovery surfaces. This does not simulate ranking."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUERIES = {
    "about": [
        "multi-agent orchestration skill",
        "AI agent teams",
        "agent-to-agent messaging",
        "offline python demo",
        "多智能体协作 Skill",
        "Codex 跨对话协作",
        "任务编排",
        "暂停恢复",
    ],
    "readme": [
        "multi-agent workflow",
        "hierarchical delegation",
        "agent-to-agent messaging",
        "多智能体协作",
        "跨组求证",
        "多 Agent 团队管理",
    ],
    "skill": [
        "multi-agent orchestration skill",
        "parallel tasks",
        "peer review",
        "多智能体协作",
        "智能体通信",
        "任务编排",
    ],
}


def check():
    meta = json.loads((ROOT / "docs/github.json").read_text(encoding="utf-8"))
    topics = meta["topics"]
    if not (
        len(set(topics)) == len(topics) <= 20
        and all(re.fullmatch("[a-z0-9-]{1,50}", topic) for topic in topics)
    ):
        raise ValueError("review topic format")
    texts = {
        "about": " ".join([meta["name"], meta["description"], *topics]),
        "readme": (ROOT / "README.md").read_text(encoding="utf-8"),
        "skill": (ROOT / "skills/pingrook-multi-agent/SKILL.md")
        .read_text(encoding="utf-8")
        .split("---")[1],
    }
    missing = []
    for surface, phrases in QUERIES.items():
        for phrase in phrases:
            if phrase.casefold() not in texts[surface].casefold():
                missing.append((surface, phrase))
        print(f"{surface}  {len(phrases)} checks")
    if missing:
        raise ValueError(missing)
    print("OK  local phrase coverage only. Public indexing and ranking are unknown.")


if __name__ == "__main__":
    check()
