# agent-board

A tiny autonomous multi-agent harness. An **orchestrator** breaks a goal into tasks on a **board**,
**executors** build them, and the orchestrator **reviews every result** — nothing reaches `done` until it
passes. A failed review writes a fix note and re-queues the task. That review gate is the whole point.

I built this pattern to run my own multi-agent coding sessions (one model plans and reviews, others
execute). This is the clean, general core of it — no framework, ~150 lines, standard library only.

## The loop

```
        plan                 claim / build              review
 goal ─────────▶ [ board ] ───────────────▶ executor ──────────▶ orchestrator
                    ▲                                                │
                    │  FIX (re-queue with a note)        ┌──────────┴──────────┐
                    └────────────────────────────────────┤ pass? ── no ── FIX  │
                                                          │        └─ yes ─ DONE (commit)
                                                          └─────────────────────┘
```

State machine: `TODO → IN_PROGRESS → IN_REVIEW → DONE`, or `→ FIX` (back to the queue) and finally
`ABANDONED` after `max_attempts`. An executor never commits its own work — only a passed review does.

## Run the demo (no API key)

```bash
python -m examples.demo
```

It orchestrates building a small `stringutils` module. The first draft of `slugify` ships a bug on
purpose, the reviewer catches it, a fix note goes back, and the retry passes — so you can watch the
self-correction, not just read about it:

```
[T1] slugify(text)  →  done  (attempts: 2)
    - claimed (attempt 1)
    - submitted for review
    - FIX requested — slugify('Hello World!') == 'Hello-World', expected 'hello-world'
    - claimed (attempt 2)
    - submitted for review
    - APPROVED → committed
[T2] truncate(text, n)  →  done  (attempts: 1)
committed: ['T1', 'T2']
```

## Plug in a real model

The demo's executor is a deterministic mock so it runs offline. Swap in a real one:

```python
from agent_board import run
from agent_board.llm import AnthropicExecutor   # pip install "agent-board[llm]"; set ANTHROPIC_API_KEY
from examples.demo import DemoOrchestrator

board = run("Build a tiny stringutils module", DemoOrchestrator(), AnthropicExecutor())
```

`Executor` is a one-method protocol (`execute(task) -> str`), so any model or tool fits.

## How it works

- **`board.py`** — `Task` and `Board`: the state machine and the only legal transitions. The review gate
  lives here; there is no path to `done` that skips it.
- **`harness.py`** — `Orchestrator` (plans tasks, reviews results), the `Executor` protocol, and `run()`,
  the loop. The default review runs each task's own verifier; override `review()` to add an LLM critique.
- **Verification is per-task.** A task carries a `verify(artifact) -> (passed, reason)`, so "is this
  actually correct?" is decided by running the work, not by vibes.

## Design notes

- **Minimal on purpose.** Standard library only; the model adapter is optional and lazy-imported.
- **Executors don't drift.** They build the claimed task and hand it back; the orchestrator decides what
  commits. That separation is what makes an autonomous run safe to leave alone.
- **Fix loops are bounded.** `max_attempts` stops a task that can't be made to pass, so a run always ends.

## Install

```bash
git clone https://github.com/Heman10x-NGU/agent-board && cd agent-board
python -m examples.demo        # demo
pip install pytest && pytest   # tests for the state machine
```

## License

MIT
