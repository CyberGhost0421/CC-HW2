"""File-based FIFO queue."""

from pathlib import Path


def join(path: str | Path, name: str) -> int:
    """Append a name and return the new queue length."""
    if not isinstance(name, str):
        raise ValueError("invalid name")

    clean_name = name.strip()

    if (
        not clean_name
        or len(clean_name) > 40
        or name.splitlines() != [name]
    ):
        raise ValueError("invalid name")

    path = Path(path)

    if path.exists():
        names = path.read_text(encoding="utf-8").splitlines()
    else:
        names = []

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("a", encoding="utf-8") as file:
        file.write(clean_name + "\n")

    return len(names) + 1


def take(path: str | Path) -> str:
    """Remove and return the first name in the queue."""
    path = Path(path)

    if not path.exists():
        raise LookupError("empty")

    names = path.read_text(encoding="utf-8").splitlines()

    if not names:
        raise LookupError("empty")

    first_name = names.pop(0)

    remaining = "".join(name + "\n" for name in names)

    path.write_text(remaining, encoding="utf-8")

    return first_name
