"""Absolute-import executable entry point for PyInstaller."""
import sys

if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--self-test':
        from fatigueguard.selftest import run
        raise SystemExit(run(sys.argv[2]))
    from fatigueguard.cli import main
    raise SystemExit(main())
