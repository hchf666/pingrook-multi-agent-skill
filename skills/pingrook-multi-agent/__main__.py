"""Run with python skills/pingrook-multi-agent from a checkout, or python /path/to/pingrook-multi-agent."""

import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))
    from cli import main

    sys.exit(main())
