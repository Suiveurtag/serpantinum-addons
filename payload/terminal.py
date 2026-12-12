"""Manage only our own override, keeping Kitty's original opacity intact."""
import os
from pathlib import Path
import subprocess
import sys

BLOCK = b"\n# BEGIN serpantinum-addons-v2 terminal\ndynamic_background_opacity yes\nbackground_opacity 0.82\n# END serpantinum-addons-v2 terminal\n"


MODES = {"on": BLOCK, "clear": BLOCK.replace(b"0.82", b"0.65")}


def configure(path, action):
    original = path.read_bytes() if path.exists() else b""
    current = next((name for name, block in MODES.items() if block in original), "off")
    block = MODES.get(current, b"")
    if original.count(b"# BEGIN serpantinum-addons-v2 terminal") != int(bool(block)):
        raise ValueError("Modified terminal override")
    if action == "status":
        return current, False
    replacement = b"" if action == "off" else MODES[action]
    updated = original.replace(block, replacement) if block else original + replacement
    if updated != original:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(updated)
    return action, updated != original


if __name__ == "__main__":
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    mode, changed = configure(config / "kitty/kitty.conf", sys.argv[1])
    if changed:
        subprocess.run(["pkill", "-USR1", "-u", str(os.getuid()), "-x", "kitty"], check=False)
    print(mode)
