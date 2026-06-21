"""The board: tasks and the state machine that gates every commit."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional


class Status(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    FIX = "fix"            # review failed — needs another attempt
    DONE = "done"          # review passed — committed
    ABANDONED = "abandoned"  # gave up after max_attempts


# A verifier takes the produced artifact and returns (passed, reason).
Verifier = Callable[[str], "tuple[bool, str]"]


@dataclass
class Task:
    id: str
    title: str
    spec: str
    verify: Verifier
    status: Status = Status.TODO
    attempts: int = 0
    artifact: str = ""
    review_note: str = ""
    history: list[str] = field(default_factory=list)

    def log(self, msg: str) -> None:
        self.history.append(msg)


@dataclass
class Board:
    """A task queue with a strict state machine. The only way to DONE is through review."""
    tasks: list[Task] = field(default_factory=list)
    commits: list[str] = field(default_factory=list)
    max_attempts: int = 3

    def add(self, task: Task) -> None:
        self.tasks.append(task)

    def next_actionable(self) -> Optional[Task]:
        """The next task an executor can pick up: fresh work or a requested fix."""
        for t in self.tasks:
            if t.status in (Status.TODO, Status.FIX):
                return t
        return None

    # --- transitions (the only legal moves) ---
    def claim(self, t: Task) -> None:
        t.attempts += 1
        t.status = Status.IN_PROGRESS
        t.log(f"claimed (attempt {t.attempts})")

    def submit(self, t: Task, artifact: str) -> None:
        t.artifact = artifact
        t.status = Status.IN_REVIEW
        t.log("submitted for review")

    def approve(self, t: Task) -> None:
        t.status = Status.DONE
        t.log("APPROVED → committed")
        self.commits.append(t.id)

    def request_fix(self, t: Task, note: str) -> None:
        t.review_note = note
        if t.attempts >= self.max_attempts:
            t.status = Status.ABANDONED
            t.log(f"ABANDONED after {t.attempts} attempts — {note}")
        else:
            t.status = Status.FIX
            t.log(f"FIX requested — {note}")
