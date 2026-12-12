# Lessons on planning the whole film before the first credit

Collected on 2026-12-11 from one production made with the skill through the Higgsfield connector: a short with
several shots, from a locked script to keyframes and video clips. After it, the maintainer decided that every
production plans the whole film before its first credit, in a fixed order, and that every shot is blocked. This file
keeps why.

**What comes here, and what never does.** The generic lesson only. Nothing of the production comes here: no story,
script, character, prop, place, prompt, image, clip or price. They stay in the operator's project folder.

```mermaid
flowchart LR
    S["Locked script"] --> R["Reviews on paper<br/>and a context-free read"]
    R --> P["Production pack"]
    P --> B["Every shot blocked<br/>inserts included"]
    B --> V["Review page<br/>in film order"]
    V --> K["Sketch storyboard<br/>blocking frame = image 1"]
    K --> E["Execution plan<br/>in batches"]
    E --> C["Cheap proofs<br/>riskiest shots"]
    C --> G["Production"]
```

Strength: **low** for every lesson. Each comes from one production and one reviewer (the operator), and most rest on
the maintainer's decision rather than a measured comparison. A **dated record** is what the live catalog said on
2026-12-11, not advice: a model's media roles change without this repository noticing.

## The order

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 1 | Planning costs tokens and no credit; a generation costs credits every time, and a shot generated before it was thought through is often generated again. Plan the whole film before the first credit: locked script → reviews on paper → production pack → every shot blocked → a review page in film order → sketch storyboard → execution plan in batches → cheap proofs of the riskiest shots → production. | the maintainer's decision after one production | low (said) | `references/preproduction.md`, "Before the first credit"; `SKILL.md`, Workflow step 2 and "Block the scene before generating it" |
| 2 | Independent, skeptical reviews of each script version, and a read by a viewer with no context who sees only the shot descriptions, find story problems while they still cost nothing to fix. Stopping when two consecutive rounds find no story problem keeps the paper stage from running on. | the maintainer's decision; the stopping rule was not compared with another | low (said) | `references/preproduction.md`, "Before the first credit", step 2 |
| 3 | Block every shot, object inserts included. An insert takes minutes on the stage, and it fixes the camera, the lens and the screen direction (the axis) for the shots around it, which a generated insert would otherwise choose on its own. | the maintainer's decision | low (said) | `SKILL.md`, "Block the scene before generating it"; `references/preproduction.md`, step 4; `blocking-studio/README.md` |
| 4 | All blocked shots, in film order, on one review page before any quote, so the operator judges the film's flow and continuity, not one shot at a time. | the maintainer's decision | low (said) | `SKILL.md`, the same rule; `references/preproduction.md`, step 5 |
| 5 | An execution plan in batches (the order of the shots, each batch's credit estimate from the day's quotes, the approvals and the failure rules) settles before spending what happens when a take fails, instead of deciding it shot by shot under pressure. | the maintainer's decision | low (said) | `references/preproduction.md`, step 7 |

## The blocking's way into the video

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 6 | Some video models do not take reference media together with a start frame. On such a model the blocking reaches the video through the keyframe: the blocking frame is image 1 of the keyframe, with a role line that takes only where each piece sits, its size, the camera height and the lens, never its gray colors or shadows; the approved keyframe becomes the start frame; and the blocking's timing becomes the timed beats of the video prompt. | the route chosen in one production | low | `references/preproduction.md`, "When the start frame cannot take references"; the keyframe from a blocking frame is the [keyframes run's lesson 16](2026-12-animated-short-keyframes-run.md) |
| 7 | Dated record (2026-12-11): the live catalog states this per model, in the `medias` note of `models_explore get`. That day, MAGI-2's note said its `start_image` "cannot be combined with reference media"; Seedance 2.5's note set no such limit. The bundled snapshot keeps only the role names, so it cannot answer the question. | two `models_explore get` reads | a dated record | nothing: the skill says to read the note in the live catalog, never a list of models ([No data that goes stale](../AGENTS.md#no-data-that-goes-stale)) |

## Decisions

- **Changed the skill (lessons 1 to 6).** The order goes into `references/preproduction.md` as a new section, "Before
  the first credit", and `SKILL.md` keeps only the rule: every shot blocked, inserts included, all of them in film
  order before any quote, and the keyframe route when the start frame takes no references. `SKILL.md` stays within its
  200 lines.
- **The catalog check (lesson 7)** stays here as a dated record. Which models refuse references with a start frame
  changes, so the skill names no model; a candidate for `hfd.py`: keep each role's note when importing a
  `models_explore get` into the snapshot, so a command can answer it without the model.
- **No reproduction card.** The lessons rest on a decision, not on a comparison; a production that plans this way and
  measures the credits it saved, or finds a step that did not pay, is marked here.
