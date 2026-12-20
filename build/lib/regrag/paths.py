"""Where the bundled corpus lives, in a git checkout or in an installed package."""
from __future__ import annotations

from importlib import resources
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    """The repo's data/ folder if present (so `regrag-fetch` refreshes it), else the copy in the package."""
    repo = _REPO / "data"
    if (repo / "corpus").exists():
        return repo
    return Path(str(resources.files("regrag") / "data"))
