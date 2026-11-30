"""Start the database over from data/: uv run -m backend.reset."""

from backend.store import ClaimStore, database_path


def reset() -> None:
    """Delete the database and create it again."""
    path = database_path()
    path.unlink(missing_ok=True)
    store = ClaimStore(path)
    store.create()
    print(f"Reset {path.name}: {len(store.list_claims())} claims waiting")


if __name__ == "__main__":
    reset()
