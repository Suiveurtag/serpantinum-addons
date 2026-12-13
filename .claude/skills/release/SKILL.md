---
name: release
description: Cut and publish a Serpantinum addons release (changelog, "What's new" pop-up, tag, GitHub release). Use when the user asks for a release, a new version, or to publish the addons ("fais une release", "publie la v2.3.0").
---

# Release the Serpantinum addons

Invoking this skill for a release authorizes the commits, the push of `main`, the tag, `dev`, and the GitHub release.

Version scheme, `whatsnew.json` format, note limits per release kind and hotfix procedure: `docs/releasing.md`. Read it first. No version given: propose the next one from that table.

## 1. Inventory

- Work happens on `dev`; releases are cut from `main`, fast-forwarded to `dev`.
- `git status`: an uncommitted change may be another session's fix. Read it, check it works (both the patch and its `remove()` for shell patches), and include it with its own commit.
- `git log vPREV..HEAD` and the `[Unreleased]` section give the content.
- `python3 install.py --check`: every `skipped:` line is a feature broken on this Serpantinum. List them under `### Known issues` in the changelog and tell the user.

## 2. Notes

- `CHANGELOG.md`: rename to `## [X.Y.Z] - YYYY-MM-DD`, keep an empty `## [Unreleased]` above, start with `Needs Serpantinum <version>.`. This section becomes the GitHub release notes verbatim.
- `whatsnew.json`: new entry at the top of `releases`.

## 3. Verify

- Never run the full test suite. `tests/` run from the root with `PYTHONPATH=.:tests`; to know whether a failure is new, compare with `git stash`. Tests reading `~/.cache/serpantinum-installer` may use an older shell than the installed one: check anchors against the installed shell (originals in `~/.local/share/serpantinum-addons-v2/backups/`).
- Non-trivial code in the diff: Haiku reviewer, low effort.
- `python3 install.py`, reload Quickshell (not while the session is locked), then preview the pop-up and screenshot it:

```sh
S=$(pgrep -ax quickshell | grep -o '/[^ ]*Shell.qml' | head -1)
quickshell -p "$S" ipc call addonsWhatsNew preview
hyprctl layers | grep serpantinum-addons-whatsnew   # takes a few seconds to appear
grim <scratchpad>/whatsnew.png
```

## 4. Publish

Commit code and notes on `dev`, then:

```sh
git switch main && git merge --ff-only dev
python3 scripts/release.py X.Y.Z --skip-tests --dry-run   # 0 blocking problems
python3 scripts/release.py X.Y.Z --skip-tests
git switch dev && git merge --ff-only main && git push origin dev
```

The script stamps `compat.json` and `VERSION`, commits, tags, pushes `main` and runs `gh release create`. If it stops half way, finish by hand as in `docs/releasing.md`.

## 5. Finish

- Check: `gh release view vX.Y.Z` is not a draft, `main`, `dev` and the tag are on `origin`.
- `python3 install.py` and reload, so the local install records the new version.
- Report: release URL, what shipped, known issues, anything not verified.
