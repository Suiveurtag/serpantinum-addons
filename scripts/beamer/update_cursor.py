#!/usr/bin/env python3
"""Replace the first experimental remote bridge with the corrected Lua dispatcher."""
import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile

OLD = '6d3cc12cabce57c139e6df877afcb9e2fb3a05fd781182c601934c25b50047c6'
NEW = '3b7b691eaa2c5f06d7dcd4bee19a4220829a0e6e07c0d2145367b88888aff0c8'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def update(target, source, socket):
    if socket.exists() or socket.is_symlink():
        raise RuntimeError('Stop Beamer (Serpantinum) before updating the bridge.')
    if target.is_symlink() or not target.is_file():
        raise RuntimeError(f'Bridge not found or is a symlink: {target}')
    old = target.read_bytes()
    if digest(old) == NEW:
        return 'The fix is already installed.'
    if digest(old) != OLD:
        raise RuntimeError('The existing bridge was modified; it was kept.')
    new = source.read_bytes()
    if digest(new) != NEW:
        raise RuntimeError('The update file does not match the expected fix.')
    backup = target.with_name(target.name + '.before-cursor-fix')
    if backup.is_symlink() or (backup.exists() and backup.read_bytes() != old):
        raise RuntimeError(f'Existing backup was kept: {backup}')
    if not backup.exists():
        with backup.open('xb') as f:
            f.write(old)
        os.chmod(backup, stat.S_IMODE(target.stat().st_mode))
    fd, name = tempfile.mkstemp(prefix='.input-bridge-', dir=target.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(new)
        os.chmod(name, stat.S_IMODE(target.stat().st_mode))
        if target.is_symlink() or target.read_bytes() != old:
            raise RuntimeError('The bridge changed during the update; it was kept.')
        os.replace(name, target)
    finally:
        if os.path.exists(name):
            os.unlink(name)
    return f'Fix installed; backup: {backup}'


def main():
    try:
        runtime = os.environ.get('XDG_RUNTIME_DIR')
        if not runtime:
            raise RuntimeError('XDG_RUNTIME_DIR is not set; use a terminal from the graphical session.')
        data = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share')
        print(update(data / 'beamer-hyprland-compat/input_bridge.py',
                     Path(__file__).with_name('input_bridge.py'),
                     Path(runtime) / 'beamer-addon/input.sock'))
    except (OSError, RuntimeError) as exc:
        print(f'Update interrupted: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
