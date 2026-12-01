"""Tells the dashboard when the data changes, using server-sent events."""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

CHECK_SECONDS = 0.1


class ChangeCounter:
    """Counts the changes this backend has made to the database."""

    def __init__(self) -> None:
        self.number = 0
        self._lock = Lock()

    def record(self) -> None:
        """Count one change."""
        with self._lock:
            self.number += 1


counter = ChangeCounter()


@dataclass(frozen=True)
class DataVersion:
    """What is compared to see whether the data has changed."""

    changes: int
    # The file's time also shows a reset, which runs outside the backend.
    file_modified: int


def data_version(database: Path) -> DataVersion:
    """Return the current version of the data."""
    modified = database.stat().st_mtime_ns if database.exists() else 0
    return DataVersion(counter.number, modified)


async def change_notices(
    database: Path, gone: Callable[[], Awaitable[bool]]
) -> AsyncIterator[str]:
    """Send a notice at once, then after each change, until the reader is gone."""
    seen = None
    while not await gone():
        version = data_version(database)
        if version != seen:
            seen = version
            yield f'data: {{"change": {version.changes}}}\n\n'
        await asyncio.sleep(CHECK_SECONDS)
