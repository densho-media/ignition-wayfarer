# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

@AGENTS.md

# Claude Code

Follow the loop in AGENTS.md. The parent Densho application's CLAUDE.md and
tooling don't apply to this Blender project. There are no project skills or hooks.
Work on a task branch (AGENTS.md step 5): `local/<task>` on the workstation,
`claude/<task>` in Claude Code Cloud. Never commit to `main` directly. Open no
pull requests or issues and create no tags; after the owner's approval, squash the branch onto `main`.
Folders follow AGENTS.md "Where things go": a task's studies, notes and its one REVIEW file live in
`work/<task>/`, never in `src/` or a new top-level folder. Kept variants, studies and problem maps live in `lab/` (`lab/README.md`).

## Development flow

Apply AGENTS.md's development-flow controls. Start a change with
`python3 tools/workflow.py checks` when its scope is unclear, use
`pipeline --quick` (selected tests, draft previews) while iterating, add
`--inspect auto` for clearances, pressure boundaries, mechanisms and interfaces,
and keep the full pipeline as the pre-commit gate. Use `runtime-check` for
Godot-only work and `runtime-export` when it reports STALE. Keep Python and
physical-invariant coverage; report measured savings rather than estimates.

## Self-expressive code

Apply AGENTS.md "Self-expressive code" in every change: write new code comment-free and self-expressive, improve only
what the authorized work already touches, and report larger refactoring as a separate candidate.

## Web graphics

Apply AGENTS.md "Web Graphics Engineering". Before graphics-related work (Blender visual detail and export, Godot
scenes and rendering, the three.js viewer, materials, lighting, textures and shaders, browser delivery and loading,
graphics performance, or the CI and runtime checks around them), read TODO section W for the current state and the
relevant section of `docs/WEB_GRAPHICS.md`; `.claude/rules/web-graphics.md` is the step list. Continue from the last
accepted GFX task instead of restarting the roadmap, take one GFX task per session unless the owner asks for more, and
never start the next phase without the owner's go. Record measurements with their evidence class (HW, EMU, SW); the
cloud container renders in software, so its frame times are relative only. When an ordinary task touches graphics,
apply the rules to what it touches and note any later opportunity in TODO W rather than widening the task.

## Wayfarer Operating System

Apply AGENTS.md "Wayfarer Operating System". Before changing a web page, its navigation, layout or any value shown in the shell,
read the relevant section of `docs/WOS.md` and TODO section O. New web functionality joins a module of the registry in `tools/wos.py`
and must work on every layout profile; never add a page with its own navigation, a device-specific copy of a feature, or a typed ship value.
Keep pages picture-first and short (WOS section 6): one primary action, one-sentence cards, detail behind disclosures, thumbnails from
`tools/thumbs.py` with their class chip, icons from `wos.ICONS` only.

## Drive delegation

Use `wayfarer-drive-reader` (Sonnet) for substantial Drive retrieval and owner-row
discovery. Batch related reads into one bounded request; a tiny known-range read
may stay in the main conversation when delegation would add overhead. Supply the
question, known file IDs/ranges, and the required evidence. Keep the main agent
responsible for interpreting canon, engineering decisions, parameter/source-map
edits, and the build/check loop. Do not delegate the entire modeling task.

Use `wayfarer-drive-writer` (Sonnet) only for exact Drive edits already authorized
by the user. Supply the authorization scope, target file/tab/range or document
anchor, expected current contents, exact replacement, and verification criteria.
Existing authorization remains valid within its scope; configuring these agents
does not authorize future Drive writes. Only one writer may touch a given file at
a time. The worker checks current contents and reads back its changes; the main
agent reviews the receipt before claiming completion.

Both workers return source evidence, uncertainties and incomplete results, not
new canon. On missing tools, ambiguous sources, stale write preconditions or a
failed verification, bring the issue back to the main agent; do not broaden tool
access or silently fall back to another source. Read their definitions under
`.claude/agents/` for the handoff contract. They use the connected Claude Drive,
Sheets and Docs tools; Codex connections are not a substitute.

Start with Sonnet. Before enabling Haiku for exact-range retrieval, compare a few
representative reads against direct source evidence for values, units, formulas,
status, provenance and omissions; record elapsed time, usage and any retries.
Use existing captures for mechanical processing rather than asking a model to
transcribe whole workbooks. Do not claim cost or speed gains without measurements.

Parallel detail work follows `docs/MODULES.md`: start with `python3 tools/workflow.py module show <pack>` and edit only the files it
lists as owned. Commands and architecture are in `docs/IMPLEMENTATION.md`; read only the section
you need. Run everything from the project root. System `python3` runs the pure
modules and tests; anything that imports `bpy` runs under `/snap/bin/blender`.
A single test runs by name substring:
`python3 -m unittest discover -s tests -k <substring>`.

## Goal Driver

Work that arrives as a GitHub issue labeled go or resume follows the goal-driver skill. Under it, simple fixes are still squashed straight onto the default branch, and larger or sensitive work uses a claude/ branch and a pull request. For that work, the "no pull requests, no issues" rule above does not apply. All other work keeps the rules above.
