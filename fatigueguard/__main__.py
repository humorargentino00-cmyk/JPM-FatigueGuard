"""Universal CLI entry; the legacy GUI is optional and never auto-started."""
from .cli import main

if __name__ == '__main__':
    raise SystemExit(main())
