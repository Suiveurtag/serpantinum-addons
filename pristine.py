"""Rebuild the stock shell underneath whatever the addons (or a shell update) left behind.

Patches are only ever applied to stock files. The Serpantinum updater copies just the files its new release changed,
so after an update the installed shell is a mix of new stock files and old patched ones. Each addon-owned file is
therefore brought back to stock first, from (in order): the original saved when it was patched, the file itself when
it carries nothing of ours, or the installed upstream commit.
"""
import hashlib
import re
import shutil
from pathlib import Path

TREES = ('bin', 'src/quickshell', 'src/scripts')
# Anything one of our releases ever wrote into a shell file. Stock Serpantinum matches none of these.
MARKERS = re.compile(
    rb'serpantinum-addons|serpantinum-(?:capri|clawd|tokens|gcal|night|christmas)-v2|serpantinum-wallpaper-engine'
    rb'|\bAddon[A-Z]|addonsV2|\b1\.0 (?:capri|clawd|tokens|gcal|christmas|seasonal|snowhush|bootintro)/')


class Unresolved(Exception):
    """The stock content of a patched file cannot be established: the shell must be left as it is."""
    def __init__(self, relative, why):
        super().__init__(f'{relative}: {why}')
        self.relative, self.why = relative, why


def digest(data):
    return hashlib.sha256(data).hexdigest()


def marked(data):
    return MARKERS.search(data) is not None


def _read(path):
    return path.read_bytes() if path.is_file() else None


def copy_shell(live, stage):
    """A private copy of the parts of the shell the addons touch; the (large) assets are only linked."""
    for name in TREES:
        if (live/name).is_dir():
            shutil.copytree(live/name, stage/name, symlinks=True, ignore=shutil.ignore_patterns('__pycache__'))
    (stage/'src').mkdir(parents=True, exist_ok=True)
    if (live/'src/assets').is_dir():
        (stage/'src/assets').symlink_to(live/'src/assets')
    if (live/'src/version.txt').is_file():
        shutil.copy2(live/'src/version.txt', stage/'src/version.txt')


def candidates(stage, record):
    """(paths relative to the shell folder that may hold addon content, the subset only an old install record lists)."""
    record = record or {}
    written = set(record.get('written') or {})
    manifest = record.get('manifest') or {}
    legacy = set()
    if not written:
        for entry in list(manifest.get('patched') or []) + list(manifest.get('created') or []):
            legacy.add(_root_relative(entry))
    found = set()
    for name in TREES:
        if not (stage/name).is_dir():
            continue
        for path in (stage/name).rglob('*'):
            # Only files the shell loads: a hand-made "*.bak" copy is the user's, whatever it contains.
            if (path.suffix in ('', '.qml', '.js', '.sh') and path.is_file() and not path.is_symlink()
                    and marked(path.read_bytes())):
                found.add(path.relative_to(stage).as_posix())
    return written | legacy | found, legacy


def _root_relative(entry):
    """Manifest entries are relative to src/quickshell; convert to the shell folder."""
    parts = []
    for part in ('src/quickshell/' + entry).split('/'):
        if part == '..' and parts: parts.pop()
        elif part not in ('', '.'): parts.append(part)
    return '/'.join(parts)


def clean(stage, record, store, upstream):
    """Bring every addon-owned file of `stage` back to stock. `upstream` is a callable(relative) -> bytes or None that
    raises LookupError when it cannot tell. Returns the relative paths that changed."""
    written = (record or {}).get('written') or {}
    paths, legacy = candidates(stage, record)
    changed = set()
    for relative in sorted(paths):
        if relative.startswith('..') or relative.split('/')[0] not in ('bin', 'src'):
            continue
        path = stage/relative
        current = _read(path)
        entry = written.get(relative)
        if current is None:
            continue                                  # already gone (the updater removed it)
        original, known = None, False
        if entry and digest(current) == entry.get('sha'):
            saved = entry.get('original')
            if saved is None:
                known = True                          # we created it
            else:
                original = _read(store/saved)
                known = original is not None and digest(original) == saved
        if not known:
            if not marked(current) and relative not in legacy:
                continue                              # replaced by a shell update, or the user's own file
            try:
                original = upstream(relative)
            except LookupError as error:
                raise Unresolved(relative, str(error)) from error
        if original == current:
            continue
        if original is None:
            path.unlink()
        else:
            # Serpantinum 2.7+ installs its files read-only and hard-linked to its object store: replace, never write in place.
            mode = path.stat().st_mode
            path.unlink()
            path.write_bytes(original)
            path.chmod(mode)
        changed.add(relative)
    return changed


def remember(store, data):
    """Keep one stock original, addressed by content; returns its key."""
    key = digest(data)
    target = store/key
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name + '.tmp')
        temporary.write_bytes(data)
        temporary.replace(target)
    return key


def prune(store, written):
    wanted = {entry.get('original') for entry in written.values()}
    if store.is_dir():
        for path in store.iterdir():
            if path.name not in wanted:
                path.unlink(missing_ok=True)
