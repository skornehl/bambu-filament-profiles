# AGENTS.md

Command line tool and app (`bfp.py`) that builds Bambu Studio filament
profiles, sorted by brand, from open filament databases on the user's own
computer and installs them into Bambu Studio. AGPL-3.0-or-later.

## Shared rules

The same in all of Sebastian's repositories.

- **Branches and commits:** Conventional Commits, branch `<type>/<slug>`,
  never push to the default branch. Every change is a pull request.
- **Author:** commits are authored and committed as Sebastian Kornehl with
  his private address. The address is not written in any file of the
  repository: set `user.name` and `user.email` repo-locally from your own
  configuration before the first commit, and ask if you do not have it.
- **No agent lines:** no `Co-Authored-By`, "Generated with" or session link
  in commits, pull request descriptions or comments. The "AI assisted" badge
  in the README says it once for the whole project.
- **Language:** English in code, comments, docs, commits and pull requests;
  other languages only in the translation files. Short, plain sentences: a
  pull request description says what changes and why, not the diff again.
- **Data:** tests, fixtures, examples, screenshots and docs use invented
  values only. Never real names, addresses, meter readings, prices, bills,
  serial numbers, MAC addresses or entity IDs of his home, not even rounded.
- **Automated code reviewers:** judge each finding. Fix real bugs and risks,
  decline the rest with one line, one round. Before a merge, read every
  review, comment and thread, also the ones that came in late.
- **Merge, release, install:** merge only when Sebastian allows it, after
  the checks are green and every review is read. A release, an install into
  his Home Assistant and anything posted in his name (comments, issues, pull
  requests in other repositories) need his explicit word every time.
- **Before pushing:** run the checks CI runs (see below).
- **Any machine:** the work moves between Linux and Windows. Line endings are
  LF (`.gitattributes`), paths in docs and scripts use forward slashes, and
  scripts are Python rather than shell-only tools. No absolute paths of one
  machine.

## This repository

- **Checks:** `python -m pip install -e ".[dev]"`, then `python -m pytest`.
  CI also runs `python bfp.py update` and `python bfp.py list`.
- The repository ships **no** built profiles; they are made locally and must
  stay out of git.
- **Release:** raise the version in `pyproject.toml` and
  `src/bambu_filament_profiles/__init__.py` with a pull request, then push
  the tag `v<version>` on `main`. The `Windows exe` workflow builds the exe
  and creates a draft release with it; write the notes there and publish the
  draft. Do not create the release by hand first.
- Do not scrape 3dfilamentprofiles.com: its terms forbid it.
- A vendor needs standalone presets. Cloud presets can only be deleted in
  Bambu Studio itself.
- Never install profiles into Sebastian's Bambu Studio without his word.
- `main` has required checks; `gh pr merge --auto` waits for them. The wiki
  is a separate git repository (`.wiki.git`).
