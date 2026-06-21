"""An optional executor backed by a real model. The core harness needs none of this.

Install the extra and set a key to use it:
    pip install "agent-board[llm]"
    export ANTHROPIC_API_KEY=sk-...
"""
from __future__ import annotations

from .board import Task

_SYSTEM = (
    "You are an executor on a task board. Follow the task spec exactly and output "
    "ONLY the artifact (the code), no prose. If a reviewer note is included, this is "
    "a fix attempt — address the note precisely and change nothing else."
)


class AnthropicExecutor:
    """Executor that asks Claude to produce the artifact. Lazy-imports `anthropic`."""

    def __init__(self, model: str = "claude-sonnet-4-6", system: str | None = None):
        import anthropic  # imported lazily so the core stays dependency-free

        self._client = anthropic.Anthropic()
        self._model = model
        self._system = system or _SYSTEM

    def execute(self, task: Task) -> str:
        prompt = f"TASK: {task.title}\n\nSPEC:\n{task.spec}\n"
        if task.review_note:
            prompt += f"\nThis is a FIX attempt. The reviewer said:\n{task.review_note}\n"
        message = self._client.messages.create(
            model=self._model,
            max_tokens=2000,
            system=self._system,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text
