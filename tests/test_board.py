"""Tests for the state machine — the part that must never let unreviewed work commit."""
from agent_board import Board, Status, Task
from agent_board.harness import Orchestrator, run


class _Echo:
    def execute(self, task):
        return "artifact"


def _orchestrator(verify):
    class _O(Orchestrator):
        def plan(self, goal):
            return [Task("T", "title", "spec", verify)]
    return _O()


def test_happy_path_commits():
    board = run("g", _orchestrator(lambda a: (True, "ok")), _Echo())
    assert board.tasks[0].status is Status.DONE
    assert board.commits == ["T"]


def test_failed_review_blocks_commit_then_fixes():
    calls = {"n": 0}

    def verify(_artifact):
        calls["n"] += 1
        return (calls["n"] >= 2, "first attempt fails on purpose")

    board = run("g", _orchestrator(verify), _Echo())
    assert board.tasks[0].status is Status.DONE
    assert board.tasks[0].attempts == 2  # failed once, fixed on retry
    assert board.commits == ["T"]


def test_abandons_after_max_attempts():
    board = Board(max_attempts=2)
    board = run("g", _orchestrator(lambda a: (False, "never passes")), _Echo(), board=board)
    assert board.tasks[0].status is Status.ABANDONED
    assert board.tasks[0].attempts == 2
    assert board.commits == []  # nothing unreviewed ever commits


def test_loop_terminates_and_orders_fix_before_new_work():
    # Two tasks; the first needs a fix. It must finish before the loop moves on.
    first_calls = {"n": 0}

    def first_verify(_a):
        first_calls["n"] += 1
        return (first_calls["n"] >= 2, "fix me")

    class _O(Orchestrator):
        def plan(self, goal):
            return [
                Task("A", "a", "s", first_verify),
                Task("B", "b", "s", lambda a: (True, "ok")),
            ]

    board = run("g", _O(), _Echo())
    assert [t.status for t in board.tasks] == [Status.DONE, Status.DONE]
    assert board.commits == ["A", "B"]  # A fully resolved before B committed
