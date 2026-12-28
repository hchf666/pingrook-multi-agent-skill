"""Build two deterministic ZIPs from explicit paths. No Git or network access."""

import hashlib
import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = "pingrook-multi-agent"
SKILL = ROOT / "skills" / NAME
sys.path.insert(0, str(SKILL / "scripts"))
from cli import SKILL_FILES, VERSION  # noqa: E402

PUBLIC = """
.gitignore LICENSE README.md README.zh-CN.md CONTRIBUTING.md SECURITY.md CHANGELOG.md
pingrook.py pyproject.toml
docs/chat.png docs/chat-zh.png docs/flight.png docs/github.json docs/extensions.md docs/install.md docs/notes.md
extensions/bridge.py extensions/reader.py extensions/field.json
tests/test_system.py tests/test_release.py tests/test_wake.py tests/test_operations.py tests/test_board.py
tools/discovery.py tools/package.py
""".split()


def manifest():
    return [ROOT / p for p in PUBLIC] + [SKILL / p for p in SKILL_FILES]


def check():
    entries = set(manifest())
    for file in entries:
        if not file.is_file() or file.resolve() != file:
            raise ValueError(f"missing file or unsafe path: {file.name}")
        if file.suffix == ".md":
            data = file.read_text(encoding="utf-8")
            for target in re.findall(r"\]\(([^)]+)\)", data):
                if target.startswith(("https://", "#")):
                    continue
                dest = (file.parent / target.partition("#")[0]).resolve()
                if dest not in entries and dest != SKILL:
                    raise ValueError(f"link from {file.name} leaves package: {target}")
        if file.suffix not in (".png", ".ico"):
            data = file.read_text(encoding="utf-8")
            if re.search(r"(?i)(?:[a-z]:)?[\\/](?:users|home)[\\/][a-z0-9_]+", data):
                raise ValueError(f"personal path in {file.name}")
    if (ROOT / "LICENSE").read_bytes() != (SKILL / "LICENSE").read_bytes():
        raise ValueError("license drift")
    header = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
    if f"name: {NAME}\n" not in header or f'version: "{VERSION}"' not in header:
        raise ValueError("metadata mismatch")


def build(dest):
    check()
    dest.mkdir(parents=True, exist_ok=False)
    sums = []
    for label, prefix, origin, files in (
        ("source", f"{NAME}-skill", ROOT, manifest()),
        ("skill", NAME, SKILL, [SKILL / p for p in SKILL_FILES]),
    ):
        path = dest / f"pingrook-{label}-{VERSION}.zip"
        with ZipFile(path, "x") as z:
            for src in sorted(files, key=lambda p: p.as_posix()):
                arc = f"{prefix}/{src.relative_to(origin).as_posix()}"
                item = ZipInfo(arc, date_time=(2026, 1, 1, 0, 0, 0))
                item.external_attr = 0o100644 << 16
                z.writestr(item, src.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(path) as z:
            if z.testzip() is not None or len(files) != len(z.namelist()):
                raise ValueError("bad archive")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        sums.append(f"{digest}  {path.name}")
        print(path.name, len(files), "files")
    (dest / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="ascii", newline="\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python tools/package.py NEW_OUTPUT_DIRECTORY")
    build(Path(sys.argv[1]))
