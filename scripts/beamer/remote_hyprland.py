"""Add an independently reversible Beamer overlay rule to Hyprland.

The Super+Shift+F12 emergency release bundle was retired in v2.1: this module
only installs the no-blur overlay rule now, but still recognises an include
written by an earlier version that also carried the rescue bind."""

import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
from datetime import datetime
from dataclasses import dataclass

BEGIN = "-- BEGIN beamer-hyprland-compat include"
END = "-- END beamer-hyprland-compat include"
RULE = ('hl.window_rule({ name = "beamer-hyprland-compat-overlay", '
        'match = { class = "^(effect_overlay_x11|effect_overlay_helper)[.]py$", xwayland = true }, '
        'no_blur = true, pin = true, move = "0 0" })\n')
# Retired in v2.1: never written again, kept only to recognise an include made by an earlier version.
BIND = ('hl.bind("SUPER + SHIFT + F12", hl.dsp.release_input_capture(), '
        '{ allow_input_capture = true, dont_inhibit = true, submap_universal = true })\n')


@dataclass(frozen=True)
class Receipt:
    config: Path
    backup: Path
    original: bytes
    updated: bytes
    mode: int
    included: Path
    contents: bytes
    created: bool


def call(*args):
    return subprocess.run(["hyprctl", *args], check=True, text=True,
                          capture_output=True, timeout=10).stdout


def checked_config():
    version = call("version")
    found = re.search(r"Hyprland (\d+)\.(\d+)\.(\d+)", version)
    if not found or tuple(map(int, found.groups())) < (0, 57, 0):
        raise RuntimeError("Hyprland 0.57 or newer is required for this Lua installation")
    if "configProvider: lua" not in call("systeminfo"):
        raise RuntimeError("This automatic installation requires a Lua Hyprland configuration")
    if call("configerrors").strip():
        raise RuntimeError("The Hyprland configuration already has an error; it was not modified")
    instances = json.loads(call("-j", "instances"))
    current = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
    active = [item for item in instances if item.get("instance") == current]
    if len(active) != 1:
        raise RuntimeError("Impossible d'identifier la session Hyprland active")
    process = Path(f"/proc/{int(active[0]['pid'])}")
    args = (process / "cmdline").read_bytes().split(b"\0")
    if any(arg in (b"--config", b"-c") or arg.startswith(b"--config=") for arg in args):
        raise RuntimeError("A custom Hyprland configuration is active; automatic installation was refused")
    process_env = dict(item.split(b"=", 1) for item in (process / "environ").read_bytes().split(b"\0") if b"=" in item)
    process_config = Path(os.fsdecode(process_env.get(b"XDG_CONFIG_HOME", os.fsencode(Path.home() / ".config"))))
    terminal_config = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    if process_config != terminal_config:
        raise RuntimeError("The terminal XDG_CONFIG_HOME differs from Hyprland's")
    config = process_config / "hypr/hyprland.lua"
    if config.is_symlink() or not config.is_file():
        raise RuntimeError(f"Standard Lua configuration is missing or is a symlink: {config}")
    return config


def atomic_replace(path, data, mode):
    fd, tmp = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def rollback(receipt):
    """Undo only unchanged files from this transaction; return warnings for anything retained."""
    problems = []
    config = receipt.config
    try:
        if config.is_symlink() or not config.is_file():
            return [f"Configuration moved or replaced; kept: {config}"]
        current = config.read_bytes()
        current_mode = stat.S_IMODE(config.stat().st_mode)
        if current == receipt.updated and current_mode == receipt.mode:
            atomic_replace(config, receipt.original, receipt.mode)
            try:
                call("reload", "config-only")
                if call("configerrors").strip():
                    problems.append("Restored configuration reports an error after reload")
            except (OSError, subprocess.SubprocessError):
                problems.append("Configuration restored on disk; verify the Hyprland reload")
        elif current != receipt.original or current_mode != receipt.mode:
            return [f"Configuration modified in the meantime; kept: {config}",
                    f"Include kept because it may still be in use: {receipt.included}"]
    except OSError as exc:
        return [f"Unable to restore {config}: {exc}",
                f"Include kept: {receipt.included}"]
    if receipt.created:
        try:
            included = receipt.included
            if included.is_symlink() or (included.exists() and
                                        (not included.is_file() or included.read_bytes() != receipt.contents)):
                problems.append(f"Include modified in the meantime; kept: {included}")
            elif included.exists():
                included.unlink()
        except OSError as exc:
            problems.append(f"Include kept: {receipt.included} ({exc})")
    return problems


def install():
    config = checked_config()
    old = config.read_bytes()
    mode = stat.S_IMODE(config.stat().st_mode)
    included = config.parent / "config/serpantinum_beamer_remote.lua"
    if included.is_symlink():
        raise RuntimeError(f"Symbolic link refused: {included}")
    include = (f"{BEGIN}\ndofile({json.dumps(str(included), ensure_ascii=False)})\n{END}\n").encode()
    if BEGIN.encode() in old or END.encode() in old:
        if include not in old:
            raise RuntimeError("A modified Beamer include marker already exists; it was kept")
        # the second and third shapes were written before the rescue bind was retired in v2.1 and still use the old header
        expected = (("-- Beamer: no blur on its animation\n" + RULE).encode(),
                    ("-- Beamer : absence de flou sur son animation\n" + RULE).encode(),
                    ("-- Beamer : secours InputCapture et absence de flou sur son animation\n" + RULE).encode(),
                    ("-- Beamer : secours InputCapture et absence de flou sur son animation\n" + BIND + RULE).encode())
        if not included.is_file() or included.read_bytes() not in expected:
            raise RuntimeError("The included Beamer file changed; manual intervention is required")
        return None
    contents = ("-- Beamer: no blur on its animation\n" + RULE).encode()
    if included.exists() and included.read_bytes() != contents:
        raise RuntimeError(f"Existing configuration file was kept: {included}")
    included.parent.mkdir(parents=True, exist_ok=True)
    created = not included.exists()
    if created:
        with included.open("xb") as stream:
            stream.write(contents)
    backup = config.with_name(config.name + ".before-beamer-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    updated = old + (b"\n" if old.endswith(b"\n") else b"\n\n") + include
    receipt = Receipt(config, backup, old, updated, mode, included, contents, created)
    try:
        shutil.copy2(config, backup)
        if config.read_bytes() != old:
            raise RuntimeError("The configuration changed during installation; no include was added")
        atomic_replace(config, updated, mode)
        call("reload", "config-only")
        if call("configerrors").strip():
            raise RuntimeError("The reloaded configuration reports an error")
    except Exception as exc:
        problems = rollback(receipt)
        if problems:
            raise RuntimeError(f"{exc}. " + "; ".join(problems) + f". Backup: {backup}") from exc
        raise
    return receipt
