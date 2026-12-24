"""Optional local authority register for a trusted host. No messaging or permission grants."""

from contextlib import contextmanager
from dataclasses import dataclass, replace

from contract import require, string


@dataclass(frozen=True)
class Seat:
    project: str
    post: str
    holder: str
    entry: str
    checkpoint: str
    term: int = 1


@dataclass(frozen=True)
class Rehearsal:
    prior: Seat
    candidate: str
    reviewer: str
    evidence: str
    independent: bool = False
    read_only: bool = False
    matched: bool = False


@contextmanager
def _transaction(db):
    """Serialize competing handovers, including across connections in autocommit mode."""
    require(not db.in_transaction, "use a dedicated connection")
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def start(db, seat):
    """Register an already verified incumbent once. Use only a private local database."""
    for v in (seat.project, seat.post, seat.holder, seat.entry, seat.checkpoint):
        string(v)
    require(type(seat.term) is int and seat.term == 1, "initial term must be one")
    require(seat.holder != seat.entry, "use a stable entry separate from the holder")
    with _transaction(db):
        db.execute("""CREATE TABLE IF NOT EXISTS seats (
            project TEXT, post TEXT, holder TEXT, entry TEXT, checkpoint TEXT, term INTEGER,
            PRIMARY KEY (project, post))""")
        db.execute("""CREATE TABLE IF NOT EXISTS redirects (
            project TEXT, post TEXT, term INTEGER, target TEXT, successor TEXT, checkpoint TEXT,
            reviewer TEXT, trial TEXT, decision TEXT, status TEXT, receipt TEXT,
            PRIMARY KEY (project, post, term, target))""")
        db.execute("INSERT INTO seats VALUES (?,?,?,?,?,?)",
                   (seat.project, seat.post, seat.holder, seat.entry, seat.checkpoint, seat.term))


def current(db, project, post):
    row = db.execute("SELECT * FROM seats WHERE project=? AND post=?", (project, post)).fetchone()
    require(row is not None, "unknown post")
    return Seat(*row)


def _check(db, expected):
    require(current(db, expected.project, expected.post) == expected, "stale term or checkpoint")


def checkpoint(db, expected, reference, *, confirmed=False):
    """Keep the last confirmed reference if a new state is uncertain or stale."""
    require(confirmed is True, "unconfirmed checkpoint")
    with _transaction(db):
        _check(db, expected)
        db.execute("UPDATE seats SET checkpoint=? WHERE project=? AND post=?",
                   (string(reference), expected.project, expected.post))
    return replace(expected, checkpoint=reference)


def transfer(db, trial, *, decision, authorized=False, incumbent_stopped=False):
    """The host verifies trial isolation, decision scope and suspension of old authority."""
    before = trial.prior
    for v in (trial.candidate, trial.reviewer, trial.evidence, decision):
        string(v)
    require(trial.candidate not in (trial.reviewer, before.holder, before.entry), "invalid candidate")
    require(trial.independent is True and trial.read_only is True and trial.matched is True,
            "missing independent read-only rehearsal")
    require(authorized is True and incumbent_stopped is True, "handover not authorized or safe")
    after = replace(before, holder=trial.candidate, term=before.term + 1)
    with _transaction(db):
        _check(db, before)
        db.execute("UPDATE seats SET holder=?, term=? WHERE project=? AND post=?",
                   (after.holder, after.term, after.project, after.post))
        for target in (before.holder, before.entry):
            db.execute("INSERT INTO redirects VALUES (?,?,?,?,?,?,?,?,?,'pending',NULL)",
                       (after.project, after.post, after.term, target, after.holder,
                        after.checkpoint, trial.reviewer, trial.evidence, decision))
    return after


def notices(db, seat):
    """Read the two independent destinations and their last recorded states."""
    rows = db.execute(
        "SELECT target,status FROM redirects WHERE project=? AND post=? AND term=? AND successor=?",
        (seat.project, seat.post, seat.term, seat.holder),
    )
    return dict(rows)


def reserve(db, seat, target, *, sender_authorized=False):
    """Reserve once *before* host delivery. A crash or timeout leaves an unknown outcome."""
    require(sender_authorized is True, "sender permission required")
    with _transaction(db):
        _check(db, seat)
        updated = db.execute(
            """UPDATE redirects SET status='unknown'
               WHERE project=? AND post=? AND term=? AND target=? AND status='pending'""",
            (seat.project, seat.post, seat.term, target),
        )
        require(updated.rowcount == 1, "no pending notice, reconcile original delivery")
    return seat.project, seat.post, seat.term, target, seat.holder


def confirm(db, ticket, receipt, *, verified=False):
    """Record a matching host receipt, even if a later term has since taken over."""
    require(verified is True and len(ticket) == 5, "verify the native receipt first")
    with _transaction(db):
        updated = db.execute(
            """UPDATE redirects SET status='confirmed', receipt=?
               WHERE project=? AND post=? AND term=? AND target=? AND successor=?
               AND status='unknown'""",
            (string(receipt), *ticket),
        )
        require(updated.rowcount == 1, "receipt does not match an outstanding delivery")
