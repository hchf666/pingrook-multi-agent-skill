"""Pure policy for a host adapter. No clocks, scheduler calls, file reads or workers."""

from dataclasses import dataclass
from enum import Enum


class Action(str, Enum):
    OFF = "off"
    ASK = "clarify"
    REGISTER = "register"
    KEEP = "keep"
    UPDATE = "update"
    CHECK = "check_once"
    SKIP = "skip"
    PAUSE = "pause"
    CANCEL = "cancel"


@dataclass(frozen=True)
class Schedule:
    project: str
    thread: str
    purpose: str
    cadence: str
    timezone: str
    stop: str

    def complete(self):
        return all(isinstance(v, str) and v.strip() for v in vars(self).values())

    @property
    def identity(self):
        return self.project, self.thread, self.purpose


def configure(
    *,
    request=None,
    user_requested=False,
    supported=False,
    matches=(),
    paused=False,
    resume_requested=False,
):
    """Called by the host on direct user input only. Return an intention, never dispatch."""
    if user_requested is not True:
        return Action.OFF
    if (
        supported is not True
        or not isinstance(request, Schedule)
        or not request.complete()
        or len(matches) > 1
    ):
        return Action.ASK
    if not matches:
        return Action.REGISTER
    old = matches[0]
    if not isinstance(old, Schedule) or old.identity != request.identity:
        return Action.ASK
    if paused:
        return Action.UPDATE if resume_requested is True else Action.ASK
    return Action.KEEP if old == request else Action.UPDATE


def on_wake(
    *,
    registered=False,
    identity_matches=False,
    active=False,
    allowed=False,
    stopped=False,
    complete=False,
    budget_left=False,
    duplicate=False,
    busy=False,
    idle_limit=False,
):
    """Evaluate a host tick. Inputs must be verified by the host, never read from a message."""
    if registered is not True or identity_matches is not True:
        return Action.OFF
    if active is not True:
        return Action.SKIP
    if stopped or allowed is not True or budget_left is not True or idle_limit:
        return Action.PAUSE
    if complete:
        return Action.CANCEL
    if duplicate or busy:
        return Action.SKIP
    return Action.CHECK
