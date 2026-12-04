"""File-based FIFO queue with interprocess locking."""

import fcntl
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def queue_lock(path: Path):
    """Acquire an exclusive lock on a stable lock file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(".lock")

    with lock_path.open("a+b") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)

        try:
            yield
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def validate_name(name: str) -> str:
    """Validate and normalize a queue entry."""
    if not isinstance(name, str):
        raise TypeError("invalid name")

    clean_name = name.strip()

    if (
        not clean_name
        or len(clean_name) > 40
        or name.splitlines() != [name]
    ):
        raise ValueError("invalid name")

    return clean_name


def join(path: str | Path, name: str) -> int:
    """Append a name and return the new queue length."""
    clean_name = validate_name(name)

    path = Path(path)

    with queue_lock(path):
        if path.exists():
            names = path.read_text(encoding="utf-8").splitlines()
        else:
            names = []

        with path.open("a", encoding="utf-8") as file:
            file.write(clean_name + "\n")

        return len(names) + 1


def take(path: str | Path) -> str:
    """Remove and return the first name atomically."""
    path = Path(path)

    with queue_lock(path):
        if not path.exists():
            raise LookupError("empty")

        names = path.read_text(encoding="utf-8").splitlines()

        if not names:
            raise LookupError("empty")

        first_name = names.pop(0)
        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=path.parent,
                prefix=".queue-",
                suffix=".tmp",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                temporary.writelines(
                    name + "\n" for name in names
                )

            os.replace(temporary_path, path)

        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

        return first_name
