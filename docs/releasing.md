# Releasing (maintainer guide)

## Version scheme

The current version lives in `VERSION`; tags are `v` + the version. The number sets the size of the release and of its "What's new" pop-up:

| Version | Kind | When | Pop-up |
|---|---|---|---|
| `X.0.0` | overhaul | a rewrite (v2, shipped for the Serpantinum release) | largest version number, decorated hero, 8 notes |
| `X.Y.0` | major | a big update (the Christmas update) | decorated hero, 8 notes |
| `X.Y.Z` | minor | small fixes and small features | plain hero, 5 notes |
| `X.Y.Z-N` | fix | compatibility release after a Serpantinum update, `N` starting at 1 | compact card, 3 notes |

## "What's new" notes (write them before releasing)

`whatsnew.json` holds the pop-up shown once after users install an update. Before running the release script, the releasing agent adds the entry for the new version at the top of `releases`, based on that version's `CHANGELOG.md` section (or `[Unreleased]`):

```json
{
  "version": "2.2.0",
  "title": "Christmas update",
  "theme": "christmas",
  "notes": [{"addon": "Clawd", "text": "Throw him across the screen"}]
}
```

- Not the changelog verbatim: the highlights a user notices, one short plain-English sentence each, within the note limit above.
- `addon` is the addon's name as shown in Settings (`All addons` for shared changes). Notes with the same name are grouped.
- `title` is optional (default: the kind's title). `theme` is optional; only `christmas` exists.
- Fix releases need nothing: the script writes both the changelog section and the pop-up entry if they are missing.

Preview the newest entry in the running shell, after installing: `quickshell -p ~/.local/share/serpantinum/src/quickshell/Shell.qml ipc call addonsWhatsNew preview`.

A user who skipped releases sees one pop-up, sized by the biggest of them.

## Changelog workflow

`CHANGELOG.md` follows Keep a Changelog. While working, add entries under `## [Unreleased]` (Added / Changed / Fixed / Removed). At release time the section must be named `## [X.Y.Z] - YYYY-MM-DD`: either rename it by hand, or let the script do it with `--from-unreleased`. The GitHub release notes are this section, verbatim.

## Compatibility policy

Always the latest Serpantinum release. Each addons release records the Serpantinum version it was tested on, as both `serpantinum.min` and `serpantinum.tested` in `compat.json`. The release script stamps them from the Serpantinum installed on the maintainer machine (`~/.local/state/serpantinum/version`), so install and test on the newest Serpantinum before releasing. Other keys (`policy`, `hyprland_min`, `quickshell_min`) are kept; edit them by hand when requirements change.

For users: a newer Serpantinum than `tested` gives a warning; an older one than `min` is refused unless `--force`.

## Cutting a release

1. Be on `main` with a clean tree, `gh auth login` done, newest Serpantinum installed.
2. Make sure the changelog section exists (or use `--from-unreleased`).
   Add the `whatsnew.json` entry (see above) and commit it.
3. Rehearse: `python3 scripts/release.py 2.0.1 --dry-run` prints every check, file change and command without executing or writing anything.
4. Release: `python3 scripts/release.py 2.0.1`. It validates (including the pop-up notes), runs the tests (`--skip-tests` to bypass), stamps `compat.json` and `VERSION`, commits `release: v2.0.1`, tags, pushes `main` and the tag (never forced), and runs `gh release create` with the changelog section as notes.

If a step fails the script stops with the reason. Nothing is rolled back automatically: if it fails after the commit, fix the cause and finish by hand (`git push origin main vX.Y.Z`, `gh release create ...`).

## What users see

- The Serpantinum shell checks for a new release about every hour and shows the peach "Addons update" button at the bottom of the Settings sidebar.
- Settings → About shows the addons card: version, compatibility, changelog, hold-to-update.
- Terminal: `bash -c "$(curl -fsSL https://raw.githubusercontent.com/Suiveurtag/serpantinum-addons/main/install/install.sh)" _ update`.

## Hotfix and rollback

Ship a hotfix as a normal PATCH release. To roll a user back to a known-good release, reinstall that tag:

```sh
python3 addons.py reinstall --ref vX.Y.Z
```

(or pass `_ reinstall --ref vX.Y.Z` to the bootstrap command). Delete a bad GitHub release only after publishing the fix.

## Serpantinum updates

A Serpantinum update replaces the shell files the addons patch, so the addons must be reinstalled afterwards. The shell shows this in Settings as "Reinstall addons". If the new Serpantinum is newer than `tested`, ship a new addons release stamped on it.
