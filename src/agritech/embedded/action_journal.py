"""Journal adapters: where the approval gate writes what happened."""

import json
from pathlib import Path

from agritech.embedded.approval import JournalEntry


class JsonlActionJournal:
    """Append-only file, one JSON object per line, flushed on every entry."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def record(self, entry: JournalEntry) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        # default=str: a drone result must never make the journal fail.
        line = json.dumps(
            entry.to_dict(), sort_keys=True, ensure_ascii=False, default=str
        )
        with self._path.open("a", encoding="utf-8") as journal_file:
            journal_file.write(line + "\n")


class InMemoryActionJournal:
    """For tests and for reading back a trial."""

    def __init__(self) -> None:
        self._entries: list[JournalEntry] = []

    @property
    def entries(self) -> tuple[JournalEntry, ...]:
        return tuple(self._entries)

    def record(self, entry: JournalEntry) -> None:
        self._entries.append(entry)
