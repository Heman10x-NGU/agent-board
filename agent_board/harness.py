"""The harness: an orchestrator plans + reviews, executors build, the loop ties them together."""
from __future__ import annotations

from typing import Callable, Optional, Protocol

from .board import Board, Status, Task


class Executor(Protocol):
    """Builds the artifact for a task. On a fix attempt, it gets `task.review_note`."""
    def execute(self, task: Task) -> str: ...


class Orchestrator:
    """Plans tasks onto the board and reviews every result before it can commit.

    Subclass and implement `plan`. The default `review` runs the task's own
    verification — override it to add an LLM critique on top.
    """
    def plan(self, goal: str) -> list[Task]:
        raise NotImplementedError

    def review(self, task: Task) -> "tuple[bool, str]":
        return task.verify(task.artifact)


def run(
    goal: str,
    orchestrator: Orchestrator,
    executor: Executor,
    board: Optional[Board] = None,
    on_commit: Optional[Callable[[Task], None]] = None,
) -> Board:
    """Plan the goal onto the board, then drive every task to DONE or ABANDONED.

    The loop is the whole point: a task only reaches DONE by passing review. A
    failed review re-queues it with a fix note; executors never skip the gate.
    """
    board = board or Board()
    for task in orchestrator.plan(goal):
        board.add(task)

    while (task := board.next_actionable()) is not None:
        board.claim(task)
        artifact = executor.execute(task)
        board.submit(task, artifact)
        passed, note = orchestrator.review(task)
        if passed:
            board.approve(task)
            if on_commit is not None:
                on_commit(task)
        else:
            board.request_fix(task, note)

    return board
