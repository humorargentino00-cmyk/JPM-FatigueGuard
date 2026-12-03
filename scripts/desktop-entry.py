"""Windowed PyInstaller entry; MCP and CLI keep their separate stdio executable."""
from fatigueguard.desktop import main

if __name__ == '__main__':
    raise SystemExit(main())
