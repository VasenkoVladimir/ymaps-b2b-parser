from __future__ import annotations

import asyncio
from collections.abc import Coroutine


class JobRunner:
    def __init__(self) -> None:
        self.tasks: dict[int, asyncio.Task] = {}

    def start(self, job_id: int, coro: Coroutine) -> None:
        self.tasks[job_id] = asyncio.create_task(coro)

    def is_running(self, job_id: int) -> bool:
        task = self.tasks.get(job_id)
        return task is not None and not task.done()


job_runner = JobRunner()

