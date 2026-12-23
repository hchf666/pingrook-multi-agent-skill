"""Short launcher for the self-contained skill in this checkout."""

import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(
        0, str(Path(__file__).resolve().parent / "skills" / "pingrook-multi-agent" / "scripts")
    )
    from cli import main

    sys.exit(main())
