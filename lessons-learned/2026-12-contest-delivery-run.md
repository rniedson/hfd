# Lessons from a contest delivery

Collected on 2026-12-18 from one production made with the skill through the Higgsfield connector: an animated short,
already cut and approved, finished for a contest. The contest asked for a duration between two limits, both included;
the organizer's watermark in the video's aspect ratio, whole and unaltered; a description under a character limit; and
posts of the film on a horizontal platform and on a vertical one. The last day went to the official watermark, the
final master and mix, the description, the captions, a vertical version and a vertical cover. This file keeps what it
taught.

**What comes here, and what never does.** The generic lesson only. Nothing of the production comes here: no story,
title, character, contest, prompt, image, clip, track or price. They stay in the operator's project folder.

```mermaid
flowchart LR
    W["Official watermark<br/>scaled, checked on crops"] --> M["Final master<br/>duration margin, loudness"]
    M --> D["Description<br/>counted by script"]
    D --> V["Vertical version<br/>and vertical cover"]
    V --> P["Project complete<br/>before submitting"]
```

Strength: **low** when it was seen once in this production; every lesson comes from one production and one reviewer
(the operator). A **dated record** is what was measured on 2026-12-18, not advice: a contest, a platform or the
connector can change it. A lesson that changed the skill names the file; the rest are recorded, with the reason.

## Watermark

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 1 | A watermark kept from an earlier contest by the same organizer looked alike and was applied to the master by mistake; the operator caught it. Take the overlay from the current contest's own files, in the delivery's aspect ratio, and say where it came from before applying it. | the operator's review of the master | low | `references/workflow.md` §7 (a paragraph) |
| 2 | The official overlay for the film's aspect ratio was not exactly the master's ratio (a few rows taller once scaled to the master's width). Scaling it to the width with Lanczos, then cutting only rows measured as fully transparent, kept the mark whole and unstretched. Apply the overlay last, over the graded picture. | the overlay's alpha read row by row before the crop; the mark's bounding box before and after | medium (measured) | `references/workflow.md` §7 |
| 3 | The mark sits over the picture for the whole film. A sheet of the watermark's corner cropped every few seconds (20 crops) showed in one look that it stayed whole and only covered sky, background or black, never a face or an action. | the contact sheet, seen by the operator | medium (measured) | `references/workflow.md` §7 |

## Master and mix

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 4 | The duration limit included its upper bound, and the master sat exactly on it. Removing its last frame (black) left a margin of one frame under the limit, with the sound trimmed and faded to the same length. A reading on another tool or a re-encode on the platform cannot push it over. | the container's duration and frame count before and after; picture and sound lengths compared | medium (measured) | `references/workflow.md` §7 |
| 5 | The final mix was measured after the limiter, with true peak: about −14 LUFS integrated and a true peak at or under −1 dBTP. The limiter alone did not guarantee the true peak; the measure of the file did. | an EBU R128 measure with true peak on the final file | medium (measured) | `references/workflow.md` §7 |

## Texts

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 6 | The first trimmed description was over the character limit by tens of characters, by eye it looked under. Count it by script, and count it twice: with each line break as one character and as two, since a form may count it either way. | the script's count on each draft | medium (measured) | `references/workflow.md` §7 |

## Vertical version and cover

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 7 | The film was horizontal and one platform is vertical. Three ways were weighed: the film letterboxed in the vertical frame; the film rotated by 90°, which fills the screen when the phone is turned, but puts the watermark at a corner the platform's own interface may cover; or a new vertical cut reframed shot by shot. The contest's wording on "the same video" decides between them, and its rules page needed a signed-in browser to be read in full. | one rotated test file; the rules, read by the operator | low | `references/workflow.md` §7 (read the choice from the rule itself) |
| 8 | A vertical cover made from the approved horizontal one was recomposed, not cropped: the horizontal cover as the reference, what stays the same named (faces, gesture, title, light) and what moves for the vertical frame. A low-resolution draft first; then the final at high quality with the same prompt, the draft as a second reference and one change. The final kept the draft's composition. A profile grid shows a vertical cover cropped to its centre at 3:4, so the face and the title stay in that band. | one draft and one final, approved by the operator | low | nothing: a cover is post-production; the route agrees with `references/workflow.md` §7 |

## Project and wrap-up

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 9 | Dated record (2026-12-18): the CLI's asset listing also returned fewer items a page than the limit asked while more existed; a loop that stopped at a short page saw 59 of 77 items. Loop on `has_more`. | the listing with and without the cursor loop | low | nothing new: `references/connector.md` says it for the connector |
| 10 | Submitting to the contest made the project public and closed it to new generations. The final film, the sounds made outside the project and a tidy folder structure have to be in the project before the operator submits. | the contest's rules | low (said) | `references/workflow.md` §7 |
| 11 | Once the final was approved, the intermediate renders were listed with their sizes and removed only after the operator's answer; several GB came back. | the disk before and after | low | nothing new: `references/workflow.md` §9 says it |

## Decisions

- **Changed the skill (lessons 1 to 7 and 10).** One paragraph at the end of `references/workflow.md` §7, next to what
  the skill already says about delivery; none adds a line to any prompt
  ([own runs, row 17](2026-11-own-runs.md#index)). The figures that can change (the loudness target, the page size of
  a listing) stay here as records dated 2026-12-18; the skill only says what to check
  ([No data that goes stale](../AGENTS.md#no-data-that-goes-stale)).
- **Checking the overlay, the duration and the loudness (lessons 2 to 5)** is work a script can do
  ([Scripts before the model](../AGENTS.md#scripts-before-the-model)): a `hfd.py` command that checks a delivery file
  against a contest's limits is a candidate for its own pull request. Until then the skill names the checks.
- **The cover (lesson 8)** stays here: the skill hands that work to other tools.
- **No reproduction card.** None of these lessons is about what a model generates.
