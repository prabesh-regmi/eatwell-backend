"""Backward-compatible entrypoint — prefer scripts/seed_demo.py. """

from pathlib import Path
import sys

# Allow `python scripts/seed_admin.py` without installing a scripts package.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from seed_demo import seed_demo  # noqa: E402


def seed_admin() -> None:
    seed_demo()


if __name__ == "__main__":
    seed_admin()
