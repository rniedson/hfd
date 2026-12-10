# Instructions for agents

These rules apply to every coding agent, and to every person, working in this repository.

## Every change goes through a pull request

- **Never push to `main`**, even with credentials that would allow it. Create a branch from an up-to-date `main`,
  commit there, push the branch and open a pull request.
- **Merge a pull request only when the maintainer asks you to merge that specific pull request**, in the current
  conversation and naming it (a general approval of the work is not a request to merge). Before merging, all required
  checks must pass and the PR must be mergeable without conflicts; merge with `gh pr merge` using the repository's
  normal merge method. Never use an admin override, never bypass a failing or pending check, and never merge a PR
  nobody asked you to merge. Otherwise the maintainer merges.
- Never force-push `main`, and never skip the hooks with `--no-verify`.
- Before opening the pull request, run the checks in [CONTRIBUTING.md](CONTRIBUTING.md#run-the-checks): the tests
  and `python3 tools/check_repo.py`.

## No data that goes stale

Question every piece of hard-coded data before adding it: a price, a list of models, a connector's workflow, a limit
copied from the catalog. If it can change without this repository noticing, it does not belong in a file here. Write
a routine instead (a command of `hfd.py` the agent runs on each day of use, or on request) that fetches it from the
live source and tells the user what changed since the last run, or that nothing changed. A figure that must stay is
written as a dated record of what was measured, never as a current fact. Hard-coded data is how a skill dies slowly.
The weekly price record in [`price-history/`](price-history/README.md) is such a record: the skill never reads it.

## Scripts before the model

What a script can do, a script does. The agent that runs this skill pays in tokens for every step it takes itself; a
step that `hfd.py` takes for it costs nothing. Before adding an instruction that asks the agent to work something out
(count, check, look up, convert, merge files, repeat a request), ask whether a command could do it. If it could, write
the command and make the instruction call it. Leave to the model only what needs judgement: the operator's request,
the plan, the prompt, reading a result.

## Block before generating

The maintainer's rule (2026-11-29). Before an image or a video of a scene is generated for this project, the scene
is blocked in the [blocking studio](blocking-studio/README.md): gray mannequins and blocks, the camera and the timing,
played and rendered on the machine with Three.js and the agent. Blocking costs no Higgsfield credit; only the
generation does. The operator sees the render before the quote, and the render goes with the generation as its
reference: the video as a video reference, a frame as an image reference. The skill states the same rule for its
users in [`SKILL.md`](higgsfield-director/SKILL.md#non-negotiable-rules).

## Validate cheap first

The maintainer's rule (2026-11-29). Before anything is generated for this project, the agent asks whether to make it
first on a cheaper model or at a lower resolution, and shows the options that exist, by model and resolution, with the
day's credits. The principle is to spend nothing, or little, to validate: the blocking costs nothing, a cheap draft
costs little, and the expensive model or resolution comes only after the cheap result is approved. Going straight to
the expensive option is the operator's choice, said in the conversation. The skill states the same rule for its users
in [`SKILL.md`](higgsfield-director/SKILL.md#non-negotiable-rules).

## Also

- Everything in the repository is in English, file names included
  ([CONTRIBUTING.md](CONTRIBUTING.md#everything-in-the-repository-is-in-english)).
- A production's material (briefs, characters, images, quotes, results) stays in the operator's project folder,
  outside this repository. The blocking studio's shared characters (`blocking-studio/assets/`) are not a production's
  material: one enters there only by the maintainer's decision.
