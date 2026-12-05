# Goal Driver

This repository takes part in Goal Driver. Before acting on any GitHub issue, load the `goal-driver` skill and follow it exactly.

## This repository

- Verification: `python3 -m unittest discover -s tests`, and the full `python3 tools/workflow.py pipeline --expect <prefixes>` before merging a geometry change (AGENTS.md, The loop). CI (`.github/workflows/web-explorer.yml`) runs Unit tests, Build and export and the Browser checks on pushes to `claude/**` branches.
- Merge: Claude may squash-merge when all required checks are green.
- Deploy: Merging to the default branch deploys to production; treat every merge as a release. Every push to `main` builds and deploys the site to GitHub Pages.
- Protected paths: listed in `.github/goal-driver-protected-paths`. A change to any of them needs the human's `authorized` label.
