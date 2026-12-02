"""Explicit persistent pipx installation, update, or removal; never starts camera."""
import argparse
import shutil
import subprocess
import sys

PACKAGE = 'jpm-fatigueguard'
SOURCE = 'git+https://github.com/humorargentino00-cmyk/JPM-FatigueGuard.git'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('install', 'update', 'uninstall'))
    parser.add_argument('--global', dest='global_install', action='store_true',
                        help='Explicit machine-wide pipx scope; administrator/root permissions required')
    parser.add_argument('--vision', action='store_true', help='Install optional webcam dependencies')
    parser.add_argument('--source', default=SOURCE, help='Trusted Git URL or local source path')
    args = parser.parse_args(argv)
    if args.global_install and sys.platform == 'win32':
        parser.error('For machine-wide Windows installation use the NSIS installer and choose All users.')
    pipx = shutil.which('pipx')
    if not pipx:
        parser.error('pipx is required. Install pipx for Python 3.12 and run pipx ensurepath first.')
    installed = shutil.which('fatigueguard')
    if installed and args.action in ('update', 'uninstall'):
        operations = [['autostart', 'disable']] if args.action == 'uninstall' else []
        operations.append(['daemon', '--stop'])
        for operation in operations:
            result = subprocess.run([installed, *operation], timeout=20, check=False)
            if result.returncode:
                parser.exit(result.returncode, 'Could not stop/disable the current user service; resolve this before removing files.\n')
    scope = ['--global'] if args.global_install else []
    if args.action == 'install':
        source = (f'{PACKAGE}[vision] @ {args.source}' if args.vision and args.source.startswith('git+')
                  else args.source + ('[vision]' if args.vision else ''))
        command = [pipx, 'install', *scope, '--python', sys.executable, source]
    elif args.action == 'update':
        command = [pipx, 'upgrade', *scope, PACKAGE]
    else:
        command = [pipx, 'uninstall', *scope, PACKAGE]
    # Argument arrays avoid shell interpretation of URLs, brackets, and paths.
    return subprocess.call(command)


if __name__ == '__main__':
    raise SystemExit(main())
