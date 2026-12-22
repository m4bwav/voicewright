# Continue voicewright

Start in the folder that holds the `voicewright` clone. This prompt does not change between sessions; state lives in `ai-docs/HANDOFF.md`.

## Load state

Read `voicewright/ai-docs/HANDOFF.md`, `ai-docs/log/`, `ai-docs/research/2026-11-04-lab.md`, and the original brief at `prompts/2026-11-04-voicewright-plugin-kickoff.md` (success measures and stop points). Then `voicewright/skills/voicewright/SKILL.md`. Use `evergreen-test` for evals, `wikiwright` for the wiki, `comfyui-gen` rules for hosts.

## What waits on the owner

Any open listening page: `python askwright/skills/askwright/scripts/ask.py read voicewright-lab/<page>`; if it is down, `serve --detach`. Anything HANDOFF.md says waits on the owner. Installs, paid APIs, real voices, outward posts, directory or registry submissions, hooks outside these repos.

## Order of work

1. Read answers; unblind the picks; act on them. Answers that invalidate a rule change the rule.
2. Work the Owed list in HANDOFF.md in order, skipping what waits on the owner and queueing those on a new askwright page.
3. Bake-off, then pilot, once engines are approved.
4. Wiki, then release a new version when checks pass; pull the main clone and run `claude plugin update`.

## Stop early

If no page has new answers and every owed item needs the owner, nothing is workable. Say that in two lines, print the start command, and write nothing to the repo.

## Rules

Worktrees for shared clones. Kill by PID only. A refused permission check goes to the owner; do not route around it. Watch long renders by log progress, with a deadline for no new output. Lab audio stays out of the public repo until the owner clears it. No AI attribution. Merge your own PRs after checks pass; leave one open for the risk cases in the global rules. Thresholds change only with a calibration note.

## Hand over

Update HANDOFF.md and the log, then print the same start command, `Execute` followed by the full path of this file, with the folder to start in.
