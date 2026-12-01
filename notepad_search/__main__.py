"""Allow running as: python -m notepad_search"""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
