# Goal Driver

This repository takes part in Goal Driver. Before acting on any GitHub issue, load the `goal-driver` skill and follow it exactly.

## This repository

- Verification: `python3 -m unittest discover -s tests`, and the full `python3 tools/workflow.py pipeline --expect <prefixes>` before merging a geometry change (AGENTS.md, The loop). CI (`.github/workflows/web-explorer.yml`) runs Unit tests, Build and export and the Browser checks on pushes to `claude/**` branches.
- Direct commits: Allowed for simple fixes that meet the goal-driver skill's direct-path conditions.
- Merge: Claude may squash-merge a pull request when all of its checks are green.
- Deploy: Every push to the default branch deploys to GitHub Pages, so every landed change is a public release.
- Protected paths: listed in `.github/goal-driver-protected-paths`. A change to any of them needs a pull request with the human's `authorized` label.
