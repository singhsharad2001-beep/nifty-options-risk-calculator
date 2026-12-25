"""Allow running the tool as ``python3 -m nifty_risk``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
