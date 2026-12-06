#!/usr/bin/env python3
"""Release/update helpers for serpantinum-addons-v2 (stdlib only)."""
from __future__ import annotations

import json
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = "Suiveurtag/serpantinum-addons"
UPSTREAM_REPO = "ilyamiro/serpantinum"
CACHE_TTL = 3600
TIMEOUT = 5
UA = "serpantinum-addons-v2-updater"


# ---------------------------------------------------------------- paths
def _home() -> Path:
    return Path(os.path.expanduser("~"))


def _xdg_state() -> Path:
    return Path(os.environ.get("XDG_STATE_HOME") or _home() / ".local" / "state")


def _xdg_data() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or _home() / ".local" / "share")


def state_dir() -> Path:
    return _xdg_state() / "serpantinum-addons-v2"


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- versions
def parse_version(s) -> tuple:
    if not s:
        return ()
    m = re.match(r"\s*v?(\d+(?:\.\d+)*)", str(s))
    if not m:
        return ()
    return tuple(int(x) for x in m.group(1).split("."))


def compare(a, b) -> int:
    pa, pb = parse_version(a), parse_version(b)
    n = max(len(pa), len(pb))
    pa += (0,) * (n - len(pa))
    pb += (0,) * (n - len(pb))
    return (pa > pb) - (pa < pb)



def addons_version(s) -> str:
    m = re.fullmatch(r"v?(\d+\.\d+\.\d+)(?:-([1-9]\d*))?", str(s or ""))
    return (m.group(1) + ("-" + m.group(2) if m.group(2) else "")) if m else ""


def addons_key(value) -> tuple:
    version = addons_version(value)
    if not version:
        return (*parse_version(value), 0)
    base, _, suffix = version.partition("-")
    return (*parse_version(base), int(suffix or 0))


def compare_addons(a, b) -> int:
    pa, pb = addons_key(a), addons_key(b)
    n = max(len(pa), len(pb))
    pa += (0,) * (n - len(pa))
    pb += (0,) * (n - len(pb))
    return (pa > pb) - (pa < pb)


def serpantinum_state() -> dict:
    home = Path(os.environ.get("SERPANTINUM_HOME") or _xdg_data() / "serpantinum")
    version = commit = None
    try:
        for line in (_xdg_state() / "serpantinum" / "version").read_text().splitlines():
            m = re.match(r'\s*([A-Z_]+)=(["\']?)(.*?)\2\s*$', line)
            if not m:
                continue
            if m.group(1) == "SERPANTINUM_VERSION":
                version = m.group(3) or None
            elif m.group(1) == "SERPANTINUM_COMMIT":
                commit = m.group(3) or None
    except OSError:
        pass
    if not version:
        try:
            version = (home / "version.txt").read_text().strip() or None
        except OSError:
            pass
    return {"version": version, "commit": commit, "home": str(home)}


# ---------------------------------------------------------------- install state
def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def read_install_state():
    try:
        d = json.loads((state_dir() / "install.json").read_text())
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def write_install_state(d: dict) -> None:
    _atomic_write(state_dir() / "install.json", json.dumps(d, indent=2) + "\n")


# ---------------------------------------------------------------- compat
def load_compat(path=None) -> dict:
    candidates = [Path(path)] if path else [_repo_root() / "compat.json", state_dir() / "compat.json"]
    for p in candidates:
        try:
            d = json.loads(p.read_text())
            if isinstance(d, dict):
                return d
        except (OSError, ValueError):
            continue
    return {}


def compat_status(serpantinum_version, compat) -> str:
    sv = parse_version(serpantinum_version)
    s = (compat or {}).get("serpantinum") or {}
    mn, tested = s.get("min"), s.get("tested")
    if not sv or not (mn or tested):
        return "unknown"
    if mn and compare(serpantinum_version, mn) < 0:
        return "too_old"
    if tested and compare(serpantinum_version, tested) > 0:
        return "newer_than_tested"
    return "ok"


# ---------------------------------------------------------------- network
class NotFound(RuntimeError):
    """HTTP 404 from GitHub (e.g. no release published yet)."""


def _default_fetch(url: str) -> bytes:
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept": "application/vnd.github+json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise NotFound("HTTP error 404 while contacting GitHub") from e
        if e.code == 403 and e.headers.get("X-RateLimit-Remaining") == "0":
            raise RuntimeError("GitHub rate limit reached, try again later") from e
        raise RuntimeError(f"HTTP error {e.code} while contacting GitHub") from e
    except (urllib.error.URLError, OSError) as e:
        raise RuntimeError("Offline or GitHub unreachable") from e


def _cache_path() -> Path:
    return state_dir() / "release-cache.json"


def _read_cache() -> dict:
    try:
        d = json.loads(_cache_path().read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_cache(d: dict) -> None:
    try:
        _atomic_write(_cache_path(), json.dumps(d))
    except OSError:
        pass


def _fresh(entry, force) -> bool:
    return (
        not force
        and isinstance(entry, dict)
        and time.time() - entry.get("at", 0) < CACHE_TTL
    )


def latest_release(force=False, fetch=None) -> dict:
    cache = _read_cache()
    if _fresh(cache.get("release"), force):
        return cache["release"]["data"]
    fetch = fetch or _default_fetch
    try:
        raw = fetch(f"https://api.github.com/repos/{REPO}/releases/latest")
    except NotFound:
        raw = None
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raw = None
        else:
            raise RuntimeError(f"HTTP error {e.code} while contacting GitHub") from e
    if raw is None:
        data: dict = {}
    else:
        j = json.loads(raw)
        tag = j.get("tag_name") or ""
        try:
            compat = json.loads(
                fetch(f"https://raw.githubusercontent.com/{REPO}/{tag}/compat.json")
            )
        except Exception:
            compat = {}
        data = {
            "tag": tag,
            "version": addons_version(tag),
            "url": j.get("html_url"),
            "notes": j.get("body") or "",
            "compat": compat if isinstance(compat, dict) else {},
        }
    cache["release"] = {"at": time.time(), "data": data}
    _write_cache(cache)
    return data


def upstream_latest_version(fetch=None):
    cache = _read_cache()
    if _fresh(cache.get("upstream"), False):
        return cache["upstream"]["data"]
    fetch = fetch or _default_fetch
    try:
        v = fetch(
            f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/master/version.txt"
        ).decode().strip() or None
    except Exception:
        return None
    cache["upstream"] = {"at": time.time(), "data": v}
    _write_cache(cache)
    return v


# ---------------------------------------------------------------- check
def _local_version(inst):
    if inst and inst.get("version"):
        return inst["version"]
    try:
        return (_repo_root() / "VERSION").read_text().strip() or None
    except OSError:
        return None


def source_fingerprint(source) -> str | None:
    """Fingerprint tracked edits and untracked files in a checkout."""
    try:
        root = str(source)
        diff = subprocess.run(["git", "-C", root, "diff", "HEAD", "--binary"], capture_output=True, timeout=10, check=True).stdout
        untracked = subprocess.run(["git", "-C", root, "ls-files", "--others", "--exclude-standard", "-z"], capture_output=True, timeout=10, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    digest = hashlib.sha256(diff)
    for relative in untracked.split(b"\0"):
        if not relative:
            continue
        path = Path(source) / os.fsdecode(relative)
        digest.update(relative + b"\0")
        try:
            digest.update(path.read_bytes())
        except OSError:
            digest.update(b"<unreadable>")
    return digest.hexdigest()


def _has_local_changes(inst) -> bool:
    """Whether the dev checkout changed since its last successful install."""
    source = (inst or {}).get("source")
    if not source:
        return False
    current = source_fingerprint(source)
    baseline = (inst or {}).get("source_fingerprint")
    if current is None:
        return False
    if baseline is None:
        try:
            return bool(subprocess.run(
                ["git", "-C", source, "status", "--porcelain", "--untracked-files=normal"],
                capture_output=True, text=True, timeout=5, check=True,
            ).stdout.strip())
        except (OSError, subprocess.SubprocessError):
            return False
    return current != baseline


def check(force=False, fetch=None) -> dict:
    inst = read_install_state()
    ss = serpantinum_state()
    local = _local_version(inst)
    inst_sv = (inst or {}).get("serpantinum_version")
    out = {
        "state": "up_to_date",
        "local": local,
        "remote": None,
        "serpantinum": ss["version"],
        "compat": compat_status(ss["version"], load_compat()),
        "notes_url": None,
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "error": None,
        "local_changes": _has_local_changes(inst),
    }
    if not inst:
        out["state"] = "not_installed"
        return out
    out["compat"] = compat_status(ss["version"], load_compat(state_dir() / "compat.json")
                                  if (state_dir() / "compat.json").exists() else None)
    if (inst.get("serpantinum_version") != ss["version"]
            or inst.get("serpantinum_commit") != ss["commit"]):
        out["state"] = "reinstall_needed"
        return out
    # Keep dirty development checkouts on their local source. A clean checkout
    # can safely compare against releases and use the normal update flow.
    if inst.get("channel") == "dev" and out["local_changes"]:
        out["state"] = "dev"
        return out
    try:
        rel = latest_release(force=force, fetch=fetch)
    except Exception as e:
        out["state"] = "error"
        out["error"] = str(e) or e.__class__.__name__
        stale = _read_cache().get("release", {}).get("data") or {}
        out["remote"] = stale.get("version")
        out["notes_url"] = stale.get("url")
        return out
    out["remote"] = rel.get("version")
    out["notes_url"] = rel.get("url")
    newer = bool(rel) and compare_addons(rel.get("version"), local) > 0
    if newer:
        up = upstream_latest_version(fetch=fetch)
        rmin = ((rel.get("compat") or {}).get("serpantinum") or {}).get("min")
        if up and compare(up, inst_sv) > 0:
            out["state"] = "serpantinum_outdated"
        elif rmin and compare(rmin, inst_sv) > 0:
            out["state"] = "incompatible"
        else:
            out["state"] = "available"
    return out


# ---------------------------------------------------------------- what's new
# Release kinds, smallest first, with the most notes the pop-up can hold for each.
KINDS = ("fix", "minor", "major", "overhaul")
NOTE_LIMITS = {"fix": 3, "minor": 5, "major": 8, "overhaul": 8}
THEMES = ("christmas",)


def release_kind(version) -> str:
    """X.0.0 overhaul, X.Y.0 major, X.Y.Z minor, X.Y.Z-N automatic fix after a Serpantinum update."""
    _, minor, patch, revision = addons_key(version)
    if revision:
        return "fix"
    if patch:
        return "minor"
    return "major" if minor else "overhaul"


def load_whatsnew(path=None) -> list:
    """Release entries of whatsnew.json that are usable; a damaged file or entry is ignored."""
    try:
        data = json.loads(Path(path or state_dir() / "whatsnew.json").read_text(encoding="utf-8"))
        entries = data["releases"]
        return [e for e in entries if not whatsnew_problems(e)]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def whatsnew_problems(entry) -> list:
    if not isinstance(entry, dict) or not addons_version(entry.get("version")):
        return ["an entry needs a version"]
    problems = []
    kind = release_kind(entry["version"])
    notes = entry.get("notes")
    if not isinstance(notes, list) or not notes:
        problems.append("notes must be a non-empty list")
    elif not all(isinstance(n, dict) and all(isinstance(n.get(k), str) and n[k].strip() for k in ("addon", "text"))
                 for n in notes):
        problems.append('every note needs an "addon" and a "text"')
    elif len(notes) > NOTE_LIMITS[kind]:
        problems.append(f"a {kind} release holds at most {NOTE_LIMITS[kind]} notes, found {len(notes)}")
    if entry.get("theme") not in (None,) + THEMES:
        problems.append(f"unknown theme, expected one of {', '.join(THEMES)}")
    return problems


def _seen_path() -> Path:
    return state_dir() / "whatsnew.seen"


def welcome_due() -> bool:
    """First run after a fresh install: installed, never welcomed, and no "what's new" seen yet (an upgrade has one)."""
    return (read_install_state() is not None
            and not (state_dir() / "welcomed").exists() and not _seen_path().exists())


WELCOME_GROUPS = [
    {"addon": "Serpantinum Addons", "notes": [
        "Extra features on top of Serpantinum: Christmas, Snow Hush, Clawd, Calendar, AI Tokens and more",
        "Everything is set up in Addons, in the settings window: each addon has its own options there",
        "Each new option is highlighted once, the first time you see it",
    ]},
    {"addon": "Updates", "notes": [
        "The addons update from the settings window, and the update icon in the bar actions tells you when one is out",
    ]},
]


def welcome_release(current) -> dict:
    """The first-install card: explains the addons, then the Exit button of the pop-up opens their options."""
    return {"show": True, "welcome": True, "current": current, "previous": "", "kind": "overhaul",
            "title": "Welcome to Serpantinum Addons", "theme": "",
            "groups": [{"addon": g["addon"], "notes": list(g["notes"])} for g in WELCOME_GROUPS]}


def whats_new(force=False) -> dict:
    """What the pop-up shows: every release since the one last seen, up to the installed one."""
    if not force and welcome_due():
        return welcome_release((read_install_state() or {}).get("version"))
    entries = sorted(load_whatsnew(), key=lambda e: addons_key(e["version"]), reverse=True)
    inst = read_install_state() or {}
    current = inst.get("version")
    try:
        seen = _seen_path().read_text().strip() or None
    except OSError:
        seen = None
    since = seen or inst.get("previous_version")
    if force and entries:
        # Preview: the newest entry, released or not.
        pending, current = entries[:1], entries[0]["version"]
        since = since if since and compare_addons(since, current) < 0 else None
    elif not current or seen == current:
        pending = []
    else:
        if since and compare_addons(since, current) >= 0:
            since = None
        pending = [e for e in entries if compare_addons(e["version"], current) <= 0
                   and (compare_addons(e["version"], since) > 0 if since else compare_addons(e["version"], current) == 0)]
    if not pending:
        return {"show": False}
    # The biggest release among the pending ones sets the size and title, so a later fix never hides an update.
    head = max(pending, key=lambda e: (KINDS.index(release_kind(e["version"])), addons_key(e["version"])))
    kind = release_kind(head["version"])
    groups = {}
    for entry in [head] + [e for e in pending if e is not head]:
        for note in entry["notes"]:
            texts = groups.setdefault(note["addon"], [])
            if note["text"] not in texts and sum(map(len, groups.values())) < NOTE_LIMITS[kind]:
                texts.append(note["text"])
    return {"show": True, "current": current, "previous": since or "", "kind": kind,
            "title": head.get("title") or "", "theme": head.get("theme") or "",
            "groups": [{"addon": a, "notes": t} for a, t in groups.items() if t]}


def mark_seen(version) -> None:
    if addons_version(version):
        _atomic_write(_seen_path(), addons_version(version) + "\n")


# ---------------------------------------------------------------- CLI
def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        cmd = argv[0] if argv else "check"
        if cmd == "version":
            print(_local_version(read_install_state()) or "")
        elif cmd == "whats-new":
            print(json.dumps(whats_new(force="--force" in argv)))
        elif cmd == "seen":
            mark_seen(argv[1])
        elif cmd == "welcomed":
            _atomic_write(state_dir() / "welcomed", "1\n")
        elif cmd == "source":
            # Checkout the addons were installed from (dev clone or managed source).
            print((read_install_state() or {}).get("source") or "")
        else:
            print(json.dumps(check(force="--force" in argv)))
    except Exception as e:  # never a traceback: QML parses stdout
        print(json.dumps({"state": "error", "local": None, "remote": None,
                          "serpantinum": None, "compat": "unknown",
                          "notes_url": None, "checked_at": None,
                          "error": str(e) or e.__class__.__name__}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
