import os
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Task:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: str = "pending"
    input_path: Optional[str] = None
    output_path: Optional[str] = None
    output_filename: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    error: Optional[str] = None


class TaskManager:
    def __init__(self):
        self._tasks: dict[str, Task] = {}

    def create(self) -> Task:
        task = Task()
        self._tasks[task.id] = task
        return task

    def get(self, task_id: str) -> Optional[Task]:
        return self._tasks.get(task_id)

    def update(self, task_id: str, **kwargs):
        task = self._tasks.get(task_id)
        if task:
            for key, value in kwargs.items():
                setattr(task, key, value)

    def cleanup(self, max_age: float):
        """移除超过 max_age 秒的任务。"""
        now = time.time()
        to_remove = [
            tid for tid, t in self._tasks.items()
            if now - t.created_at > max_age
        ]
        for tid in to_remove:
            task = self._tasks[tid]
            if task.input_path:
                _safe_remove(task.input_path)
            if task.output_path:
                _safe_remove(task.output_path)
            del self._tasks[tid]


def _safe_remove(path: str):
    try:
        os.remove(path)
    except OSError:
        pass
