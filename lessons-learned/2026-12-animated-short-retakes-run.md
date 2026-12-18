# Lessons from retakes, a local master and a cover on an animated short

Collected on 2026-12-17 from one production made with the skill through the Higgsfield connector: a 2D animated short
of under 90 s at 21:9 that already had a cut. In one day it gained a new action scene, three remade scenes, a new
backstory sequence, scores placed over stretches that had only effects, a rehearsal of the full-resolution master, a
local AI upscale of its low-resolution clips and a cover. This file keeps what that day taught.

**What comes here, and what never does.** The generic lesson only. Nothing of the production comes here: no story,
script, character, prop, place, prompt, image, clip, track or price. They stay in the operator's project folder.

Each lesson is marked **measured** (a count, a size or a time read from a file) or **seen** (looked at on a sheet, with
no number behind it).

## A shot added to a film that already exists

1. **The film's style is the rule for every added shot** (seen; the operator rejected two scenes for it). The viewer
   feels a change of line before being able to name it, and style consistency is often a judging criterion. *Changed
   the skill:* `references/quality.md`, diagnosis table.
2. **The keyframe of an added shot starts from an exact frame of the film, in the generator that made the film**
   (seen). A still from another image model carried the composition and lost the line.
3. **A character's references come from the part of the film where its design was set** (seen). A returning character
   rebuilt only from frames of a later act came back darker, shorter and with another face; the same request with
   frames of the earlier act held the design.
4. **A close frame is generated, not cropped from the wide still** (seen). A 2× crop of an approved wide keyframe,
   animated and then upscaled, gave lines visibly thicker than the film's.
5. **A rejected image does not go back in as a reference** (seen). Passed as the first image of the next request, it
   returned the rejected look twice; describing the composition in words and passing only film frames changed it.
6. **Do not write "matches the film" without the side-by-side sheet** (seen): a crop of the new shot beside a crop of
   the film, at the same scale. An agent that skipped the sheet called an off-style frame right.
7. **Generate the scene longer than its slot and cut the best beats** (measured). A 15 s take supplied six cuts, 6.7 s
   in all. A defect a few frames long (an extra arm for about 0.5 s) was removed by cutting around it, with no retake.

## Resolution

8. **A finalization at a higher resolution can be refused when the draft passed** (measured: two refusals with status
   `nsfw` on a fight whose draft had completed; neither was charged). Do not insist: an upscale of the approved draft
   reached the delivery size. *Changed the skill:* `references/quality.md`, diagnosis table.
9. **An AI upscaler changes drawn lines** (seen at 100%). On clips that were already sharp it darkened and thickened
   thin ink lines and wiped the paper texture; on low-resolution clips the gain was large. Use it on the low-resolution
   sources, keep plain resampling for the sharp ones, and decide on a sheet of crops at the delivery size. *Changed
   the skill:* `references/quality.md`, diagnosis table.
10. **Upscale the sources, not the assembled cut** (measured). The edit had already resampled the low-resolution clips;
    upscaling each source clip and assembling again kept the model working on original pixels. Frame counts stayed
    identical, so the edit list and the sound map did not move.
11. **Rehearse the delivery-size master early** (measured). Making the frame size a parameter of the assembly script
    and rendering once showed, two days before the deadline, that a title card existed only at the preview size.

## Colour

12. **Measure each shot before grading** (measured). Mean luma, low and high percentiles, mean saturation and the mean
    of each chroma plane, per shot and per source clip, showed that the acts already agreed and named the few outliers.
    A conservative correction per source and one fine grain over everything did more for unity than a look applied to
    the whole film.

## The cover

13. **A cover that starts from a film frame is an edit with a contract** (seen): say first what is preserved, then the
    one change, then the constraints. *Changed the skill:* `references/workflow.md` §7.
14. **Composition goes into the request as measures** (measured on the result). "Golden ratio" became fractions of the
    width and the height; a script then drew the grid over the result and read where the subject had landed.
15. **The title is set outside the generator** (seen), by a script with a named font and measures as fractions of the
    image, so it has no letter errors and is redone at any size. The request asks only for the clean area.
16. **A new idea for the cover is tried as a local mock-up first** (seen): cutting an element out and moving it, or
    changing the title's colour, decides the idea at no cost; the clean version then comes from the generator.

## The connector

17. **A folder a product creates inside a project may not be listed by the connector** (measured: the folder list, the
    folder search and the asset list of the project all returned nothing for it). When a required file lives there,
    ask the operator to download it from the site. *Changed the skill:* `references/connector.md`.
18. **A generation's default name in a project is its prompt** (measured). Name each attached asset for what it is, or
    the project lists paragraphs.
