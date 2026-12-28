"""CLI entry point. The checkpoint is an audit log, never a transport."""

import argparse
import hashlib
import json
import os
import shutil
import signal
import sys
from contextlib import contextmanager
from pathlib import Path
from time import sleep, strftime

from actions import BUILTIN
from audit import describe, report, summary, verify
from brief import cost_line, text_brief
from contract import fields, read, require, string, validate
from engine import Engine, clear_returned_draft, initial, record
from peers import Pool
from scope import accepted_versions, validate_snapshot, verify_check_refs

HOME = Path(__file__).resolve().parents[1]
VERSION = "0.5.0"
SKILL_FILES = (
    "SKILL.md",
    "LICENSE",
    "__main__.py",
    "board/index.html",
    "board/pingrook.ico",
    "board/board.css",
    "board/board.js",
    "examples/board.json",
    "examples/release.json",
    "examples/study.json",
    "examples/zh.json",
    "examples/catalog.json",
    "examples/relay.py",
    "examples/relay.json",
    "examples/card.json",
    "examples/card-approved.json",
    "examples/card.py",
    "examples/solo.json",
    "references/board.md",
    "references/shared-work.md",
    "references/operations.md",
    "examples/sample-only.json",
    "examples/catalog-approved.json",
    "references/approvals.md",
    "references/host.md",
    "references/runtime.md",
    "references/chat.md",
    "references/feedback.md",
    "references/timers.md",
    "scripts/actions.py",
    "scripts/audit.py",
    "scripts/board.py",
    "scripts/board_server.py",
    "scripts/brief.py",
    "scripts/cli.py",
    "scripts/contract.py",
    "scripts/engine.py",
    "scripts/handover.py",
    "scripts/launch.py",
    "scripts/quality.py",
    "scripts/review.py",
    "scripts/peers.py",
    "scripts/scope.py",
    "scripts/wake.py",
)


def atomic(path, data):
    part = path.with_suffix(path.suffix + ".tmp")
    with part.open("w", encoding="utf-8", newline="\n") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    # On Windows a short-lived reader can temporarily deny replacement.
    for delay in (0.01, 0.02, 0.04, 0.08, 0.16, 0.32):
        try:
            os.replace(part, path)
            return
        except PermissionError:
            if os.name != "nt":
                raise
            sleep(delay)
    os.replace(part, path)


@contextmanager
def lock(folder):
    # The kernel releases this lock on process death. No stale lock deletion.
    with (folder / ".lock").open("a+b") as f:
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ValueError("another operator owns this run") from None
        yield


def show(e):
    if "id" in e:
        a, b = e["sender"], e["target"]
        text = " ".join(describe(e["body"]).split())
        print(
            f"  {e['seq']:03} {e['kind']:10} {a} > {b}  {e['task']} v{e['attempt']}  {text[:88]}",
            flush=True,
        )
    elif e["kind"] == "online":
        print(
            "  online  " + "  ".join(f"{k}[{v['pid']}]" for k, v in e["peers"].items()), flush=True
        )


def execute(args):
    decisions = read(args.decisions) if args.decisions else {}
    plugin = args.plugin.resolve() if args.plugin else None
    digest = hashlib.sha256(plugin.read_bytes()).hexdigest() if plugin else None
    require(args.pause_after is None or args.pause_after >= 0, "pause-after must be nonnegative")
    require(0 <= args.pace <= 10, "pace must be 0..10 seconds")
    if args.cmd == "resume":
        folder = args.folder
        require(folder.is_dir(), "unknown run")
    else:
        config = validate(
            read(HOME / "examples" / (args.name + ".json") if args.cmd == "demo" else args.config)
        )
        validate_snapshot(config, decisions)
        s = initial(config, digest)
        label = getattr(args, "name", "run")
        folder = args.out or Path("runs") / (
            label + "-" + strftime("%Y%m%d-%H%M%S") + "-" + str(os.getpid())
        )
        folder.mkdir(parents=True, exist_ok=False)
    with lock(folder):
        path = folder / "state.json"
        if args.cmd == "resume":
            s = read(path)
            require(s["format"] == 1 and s["plugin"] == digest, "use same release and --plugin")
            verify(s)
            validate_snapshot(s["config"], decisions, accepted_versions(s["jobs"]))
            verify_check_refs(s["config"], s["events"], decisions)
            if s["status"] == "done":
                print(summary(s))
                return 0
            if s["status"] in ("running", "freezing", "unconfirmed"):
                require(
                    args.recover, "unclean stop: check old workers and effects, then use --recover"
                )
            require(0 <= args.more <= 1000000, "bad budget increment")
            s["budget"] += args.more
            for k in args.clear:
                require(k in s["jobs"], "unknown task")
                j = s["jobs"][k]
                if j["phase"] == "held":
                    j.update(phase="review")
                elif s["config"]["tasks"][k].get("hold") and k not in s["cleared"]:
                    s["cleared"].append(k)
                else:
                    raise ValueError("no such hold")
            for job in s["jobs"].values():
                clear_returned_draft(job)
        s["session"] += 1
        s.update(status="running", reason="")
        cursor = len(s["events"])
        record(
            s,
            "boot",
            extra=getattr(args, "more", 0),
            cleared=getattr(args, "clear", []),
            recovery=getattr(args, "recover", False),
            decisions=decisions,
        )

        def save():
            nonlocal cursor
            atomic(path, json.dumps(s, ensure_ascii=False, allow_nan=False))
            for e in s["events"][cursor:]:
                show(e)
            cursor = len(s["events"])

        print(
            f"PINGROOK {VERSION}  /  {'trusted plugin' if plugin else 'offline rules'}  /  {folder}"
        )
        save()
        pool = Pool(s["config"], plugin)
        engine = Engine(s, pool, save)

        def pause(_sig, _frame):
            engine.interrupted = True

        old = signal.signal(signal.SIGINT, pause)
        try:
            record(s, "online", peers=pool.start(s["jobs"]))
            save()
            engine.run(args.pause_after, args.pace)
            verify(s)
        except Exception as e:
            s.update(status="unconfirmed", reason=f"{type(e).__name__}: {e}")
            record(s, "failure", reason=s["reason"])
            save()
        finally:
            pool.close()
            signal.signal(signal.SIGINT, old)
        atomic(folder / "review.html", report(s))
        print(summary(s))
        print(f"  review  {folder / 'review.html'}")
        return {"done": 0, "paused": 2}.get(s["status"], 1)


def solo(task):
    """Read-only self-check. Never open a team run, load plugins or provide sign-off."""
    fields(task, ["goal", "skill", "input", "expected"])
    goal, skill = string(task["goal"]), string(task["skill"])
    expected = string(task["expected"], 12000)
    require(skill in ("counts", "mean", "lines"), "solo only supports counts, mean and lines")
    require(type(task["input"]) is list and 1 <= len(task["input"]) <= 1000, "use 1..1000 rows")
    result = string(BUILTIN[skill]({"task": task}), 12000)
    print(f"SOLO / self-check only / no independent review\n{goal}\n{result}")
    require(result == expected, "self-check failed")
    print("OK  exact match")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(
        prog="pingrook", description="Local, evidence-first agent teamwork"
    )
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("demo", "run", "resume"):
        p = sub.add_parser(name)
        if name == "demo":
            p.add_argument("name", choices=["release", "study", "zh"], nargs="?", default="release")
        elif name == "run":
            p.add_argument("config", type=Path)
        else:
            p.add_argument("folder", type=Path)
            p.add_argument("--more", type=int, default=0, help="increase call budget")
            p.add_argument(
                "--clear", action="append", default=[], metavar="TASK",
                help="release a configured hold or retry a held review with checks intact"
            )
            p.add_argument(
                "--recover", action="store_true", help="retry after checking ambiguous effects"
            )
        if name != "resume":
            p.add_argument("--out", type=Path, help="new output directory")
        p.add_argument(
            "--plugin", type=Path, help="trusted local Python code (full user privileges)"
        )
        p.add_argument(
            "--decisions", type=Path, help="current decision snapshot for offline rehearsal only"
        )
        p.add_argument("--pause-after", type=int, help="pause at this round boundary")
        p.add_argument("--pace", default=0, type=float, help="seconds between rounds")
    for name in ("status", "brief", "trace", "verify"):
        p = sub.add_parser(name)
        p.add_argument("folder", type=Path)
        if name == "brief":
            p.add_argument("--cost", metavar="TASK",
                           help="show calls, rework and elapsed time for one output and its inputs")
    board = sub.add_parser("board", help="read-only stage view on loopback")
    board.add_argument("source", nargs="?", type=Path, help="run folder or project JSON")
    board.add_argument("--routes", type=Path, help="private directory for project chats")
    board.add_argument("--port", type=int, default=0, help="local port (automatic by default)")
    board.add_argument("--view", type=Path, help="trusted local compatible view directory")
    choice = board.add_mutually_exclusive_group()
    choice.add_argument("--open", action="store_true", help="open in the default browser")
    choice.add_argument("--shortcut", type=Path, help="create a new Windows .lnk instead of serving")
    demo = sub.add_parser("review-demo", help="read-only examples of review failures")
    demo.add_argument("--zh", action="store_true")
    sub.add_parser("check").add_argument("config", type=Path)
    sub.add_parser("solo", help="read-only self-check for one small input").add_argument(
        "config", type=Path, nargs="?", default=HOME / "examples/solo.json"
    )
    sub.add_parser("install").add_argument("parent", type=Path, help="your host's skills directory")
    args = parser.parse_args()
    try:
        if args.cmd == "board":
            from board_server import serve, shortcut

            if args.shortcut:
                shortcut(args)
            else:
                serve(args.source, args.routes, args.port, args.open, args.view)
        elif args.cmd == "review-demo":
            from review import demonstrate

            demonstrate(args.zh)
        elif args.cmd == "solo":
            solo(read(args.config))
        elif args.cmd == "check":
            validate(read(args.config))
            print("OK  project structure and routes")
        elif args.cmd == "install":
            target = (args.parent / "pingrook-multi-agent").resolve()
            require(
                HOME != target and HOME not in target.parents, "choose an external skills parent"
            )
            require(not target.exists(), "destination exists")
            for item in SKILL_FILES:
                src = HOME / item
                require(src.is_file() and src.resolve() == src, "unexpected or missing skill file")
            target.mkdir(parents=True, exist_ok=False)
            for item in SKILL_FILES:
                dest = target / item
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(HOME / item, dest)
            print("Installed", target)
        elif args.cmd in ("verify", "status", "brief", "trace"):
            s = read(args.folder / "state.json")
            if args.cmd == "verify":
                print(f"OK  {verify(s)} matched pipe receipts")
            elif args.cmd == "brief":
                verify(s)
                if args.cost is not None:
                    print(cost_line(s, args.cost))
                for line in text_brief(s):
                    print(line)
            elif args.cmd == "trace":
                for e in s["events"]:
                    show(e)
            print(summary(s))
            if args.cmd == "verify" and s["status"] not in ("done", "paused"):
                return 1
        else:
            return execute(args)
        return 0
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as e:
        print(f"pingrook: {e}", file=sys.stderr)
        return 1
