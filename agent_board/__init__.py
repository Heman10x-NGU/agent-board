"""agent-board: a tiny, honest autonomous multi-agent harness."""
from .board import Board, Status, Task
from .harness import Executor, Orchestrator, run

__all__ = ["Board", "Task", "Status", "Orchestrator", "Executor", "run"]
__version__ = "0.1.0"
