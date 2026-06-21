"""Offline demo: orchestrate building a tiny `stringutils` module.

Runs anywhere with no API key — the executor here is a deterministic mock so you
can watch the full loop, including a deliberate review failure and the fix cycle.
Swap in `agent_board.llm.AnthropicExecutor` to drive it with a real model.

    python -m examples.demo      # from the repo root
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from agent_board import Task, run                       # noqa: E402
from agent_board.harness import Orchestrator            # noqa: E402


def make_verify(checks: "list[tuple[str, object]]"):
    """Build a verifier that runs the produced code and asserts a few call results."""
    def verify(artifact: str) -> "tuple[bool, str]":
        namespace: dict = {}
        try:
            exec(artifact, namespace)
        except Exception as exc:               # noqa: BLE001 — any import error is a real failure
            return False, f"code did not load: {exc}"
        for call, expected in checks:
            try:
                got = eval(call, namespace)    # noqa: S307 — sandboxed demo namespace
            except Exception as exc:           # noqa: BLE001
                return False, f"{call} raised {exc}"
            if got != expected:
                return False, f"{call} == {got!r}, expected {expected!r}"
        return True, "all checks passed"
    return verify


class DemoOrchestrator(Orchestrator):
    """Decomposes the goal into two concrete, verifiable tasks. (Your 'Fable' seat.)"""

    def plan(self, goal: str) -> "list[Task]":
        return [
            Task(
                id="T1",
                title="slugify(text)",
                spec="Lowercase, replace spaces with '-', strip anything that isn't a letter, digit, or '-'.",
                verify=make_verify([
                    ("slugify('Hello World!')", "hello-world"),
                    ("slugify('  A B  ')", "a-b"),
                ]),
            ),
            Task(
                id="T2",
                title="truncate(text, n)",
                spec="Return text unchanged if len(text) <= n, else text[:n-1] + '…'.",
                verify=make_verify([
                    ("truncate('hello', 10)", "hello"),
                    ("truncate('hello world', 8)", "hello w…"),
                ]),
            ),
        ]


class MockExecutor:
    """Deterministic stand-in for an LLM executor.

    For T1 it returns a buggy first draft (forgets to lowercase), then a correct
    version once the reviewer's fix note arrives — so the demo shows the fix cycle.
    """

    def execute(self, task: Task) -> str:
        if task.id == "T1":
            if not task.review_note:  # first draft — BUG: never lowercases
                return (
                    "import re\n"
                    "def slugify(text):\n"
                    "    return re.sub(r'[^a-zA-Z0-9-]', '', text.replace(' ', '-'))\n"
                )
            return (  # fix attempt — strips and lowercases
                "import re\n"
                "def slugify(text):\n"
                "    s = text.strip().lower().replace(' ', '-')\n"
                "    return re.sub(r'[^a-z0-9-]', '', s)\n"
            )
        if task.id == "T2":
            return (
                "def truncate(text, n):\n"
                "    return text if len(text) <= n else text[:n - 1] + '…'\n"
            )
        return ""


def main() -> None:
    board = run("Build a tiny stringutils module", DemoOrchestrator(), MockExecutor())

    print("=== board history ===")
    for task in board.tasks:
        print(f"\n[{task.id}] {task.title}  →  {task.status.value}  (attempts: {task.attempts})")
        for entry in task.history:
            print(f"    - {entry}")
    print(f"\ncommitted: {board.commits}")


if __name__ == "__main__":
    main()
