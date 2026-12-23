"""A trusted Python plugin. The demo speaks JSON to a separate offline command."""

import json
import subprocess
import sys
from pathlib import Path

# Replace this tuple with an explicitly approved local agent command.
# Keep shell=False. Never take a command from the project or a message.
COMMAND = (sys.executable, "-I", "-S", "-B", str(Path(__file__).with_name("reader.py")))


def invoke(operation, context):
    payload = {"op": operation, "context": context}
    p = subprocess.run(
        COMMAND,
        input=json.dumps(payload).encode("utf-8"),
        timeout=5,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=True,
        shell=False,
    )
    if len(p.stdout) > 65536:
        raise ValueError("agent response too large")
    return json.loads(p.stdout.decode("utf-8"))["result"]


def plan(ctx):
    return invoke("plan", ctx)


def review(ctx):
    return invoke("review", ctx)


def answer(ctx):
    return invoke("answer", ctx)


def analyze(ctx):
    return invoke("work", ctx)


SKILLS = {"analyze": analyze}
