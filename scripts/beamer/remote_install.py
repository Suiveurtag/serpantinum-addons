#!/usr/bin/env python3
"""Install the Beamer compatibility files on another Hyprland machine."""

import argparse
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

import remote_hyprland
import setup

FILES = (
    "launcher.py", "setup.py", "hyprland_capture.py", "hyprland_inject.py",
    "hyprland_clipboard.py", "clipboard_bridge.py", "input_bridge.py", "effect_fix.py", "effect_overlay_helper.py", "overlay_place.py",
    "clipboard_offer.c", "build-clipboard.sh", "layershell.cpp",
    "REMOTE.md", "remote_install.py", "remote_hyprland.py",
)


def cleanup_copy(dest, directory_inode, copied):
    """Remove only files created by this invocation that still match their snapshots."""
    if directory_inode is None:
        return []
    if dest.is_symlink() or not dest.is_dir() or dest.stat().st_ino != directory_inode:
        return [f"Directory moved or replaced; kept: {dest}"]
    warnings = []
    for path, (inode, mode, data) in reversed(list(copied.items())):
        try:
            if path.is_symlink() or (path.exists() and
                    (not path.is_file() or path.stat().st_ino != inode or
                     stat.S_IMODE(path.stat().st_mode) != mode or path.read_bytes() != data)):
                warnings.append(f"File modified; kept: {path}")
            elif path.exists():
                path.unlink()
        except OSError as exc:
            warnings.append(f"File kept: {path} ({exc})")
    try:
        dest.rmdir()
    except FileNotFoundError:
        pass
    except OSError:
        warnings.append(f"Directory not empty or modified; kept: {dest}")
    return warnings


def copy_owned(source, dest):
    with source.open("rb") as src, dest.open("xb") as dst:
        shutil.copyfileobj(src, dst)
    shutil.copystat(source, dest, follow_symlinks=False)


def install():
    source = Path(__file__).resolve().parent
    for name in FILES:
        if not (source / name).is_file():
            raise RuntimeError(f"Package file is missing: {name}")
    root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    dest = root / "beamer-hyprland-compat"
    if dest.is_symlink() or (dest.exists() and not dest.is_dir()):
        raise RuntimeError(f"Destination is already occupied: {dest}")
    if dest.exists():
        for name in FILES:
            path = dest / name
            if path.is_symlink() or not path.is_file() or path.read_bytes() != (source / name).read_bytes():
                raise RuntimeError(f"Existing file differs; kept: {path}")
    setup.check_dependencies()
    desktop, state_path, cache = setup.paths()
    state = setup.read_state(state_path)
    if (desktop.exists() or desktop.is_symlink()) and not setup.owned(desktop, state.get("desktop")):
        raise RuntimeError(f"Existing launcher was kept: {desktop}")
    with tempfile.TemporaryDirectory(prefix="beamer-remote-check-") as tmp:
        subprocess.run([str(source / "build-clipboard.sh"), tmp], check=True)
        for name in setup.HELPERS:
            path = cache / name
            expected = state.get("helpers", {}).get(name) if state else setup.digest((Path(tmp) / name).read_bytes())
            if path.is_symlink() or (path.exists() and not setup.owned(path, expected)):
                raise RuntimeError(f"Existing helper was kept: {path}")
    receipt = remote_hyprland.install()
    if receipt is not None:
        print(f"Hyprland backup: {receipt.backup}")
    directory_inode = None
    copied = {}
    try:
        root.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            dest.mkdir(mode=0o700)
            directory_inode = dest.stat().st_ino
            for name in FILES:
                path = dest / name
                copy_owned(source / name, path)
                info = path.stat()
                copied[path] = (info.st_ino, stat.S_IMODE(info.st_mode), path.read_bytes())
        desktop = setup.install(dest)
        return dest, desktop
    except Exception as exc:
        warnings = cleanup_copy(dest, directory_inode, copied)
        if receipt is not None:
            warnings.extend(remote_hyprland.rollback(receipt))
        detail = "; ".join(warnings) if warnings else "Changes rolled back cleanly."
        backup_note = f" Hyprland backup: {receipt.backup}." if receipt is not None else ""
        raise RuntimeError(f"{exc}. {detail}{backup_note}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check without installing")
    args = parser.parse_args()
    try:
        if args.check:
            setup.check_dependencies()
            remote_hyprland.checked_config()
            print("Dependencies and Hyprland configuration verified; nothing was installed.")
        else:
            dest, desktop = install()
            print(f"Adapter copied to {dest}\nLauncher created: {desktop}")
            print("Use Beamer (Serpantinum) on both machines. Nothing was launched.")
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f"Installation interrupted: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
