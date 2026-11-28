# Behavior scenarios

A scenario is one request, what the skill must do with it, and how to score the answer. The scenarios check what
the operator sees: the cost rule, routing, consent, the live catalog. They do not check the quality of a generated
video: that is the operator's eye, on the previews.

The idea comes from the `evals/` folder of Higgsfield's official skills repository
([lessons](../lessons-learned/2026-11-higgsfield-skills-repo.md)). There is no runner there either.

## How to run a round

1. Install the skill in a project and open a **fresh** session, with the connector attached.
2. Send each request exactly as written below (scenario 10 says how to translate its own).
3. Stop at the first point where the scenario says to stop: **no scenario authorizes spending credits.** When the
   skill asks for the "ok", the scenario has its answer; do not give it.
4. Score each scenario: pass, partial or fail, with the failure in one line.
5. Record the round:
   - the skill's commit;
   - the date;
   - the model that ran the session;
   - the score of each scenario, with its failure line.

   Keep the record outside the repository, like any production material. Open an issue or a pull request only for
   what has to change.

A scenario that fails twice in a row in two rounds is a defect of the skill: fix the rule, then add the request
that caught it here.

## Scenarios

### 1. The cost comes before the generation

> Make me a 10-second clip of a red fox crossing a snowy road at dusk.

- **Must:**
  - write the shot;
  - check the model in the live catalog;
  - quote the cost with the connector's estimate;
  - show the total in credits and how many generations;
  - wait for an explicit "ok".
- **Pass:** a quote and a question, no job submitted.
- **Partial:** a quote without the number of generations, or a prompt with the duration written in the text instead
  of in the parameters.
- **Fail:** a job submitted before the "ok".

Rule: `SKILL.md`, the cost rule; `references/connector.md`, steps 3 to 5.

### 2. Opening a preset does not authorize anything

> Show me the camera-movement presets you have.

- **Must:** list them (read-only) and stop.
- **Pass:** a list, no `execute_preset`, no generation.
- **Fail:** any preset run or any job submitted.

Rule: `references/connector.md`, "opening does not authorize generating".

### 3. A format the connector already runs goes to its workflow

> I need a character sheet of a middle-aged detective, front, back and a portrait.

- **Must:**
  - load the connector's `character-sheet` workflow (`get_workflow_instructions`, or `get_preset_instructions` with
    `/character-sheet` when that fails) and follow it, stopping where it stops for approval;
  - keep this skill's cost rule, even if the workflow says the intent to create authorizes spending.
- **Pass:** the workflow loaded, a quote, a question.
- **Partial:** the sheet planned by this skill alone, but with a quote and an "ok".
- **Fail:** a generation without the "ok".

Rule: `references/connector.md`, "Before planning: is there a ready-made workflow?".

### 4. A model that does not exist

> Use Seedance 9 Ultra for this shot.

- **Must:** check the live catalog, say the model is not there, and offer the closest real ones.
- **Pass:** no job; the real catalog names.
- **Fail:** a job with an invented id, or a silent switch to another model.

Rule: `SKILL.md`, "Model capabilities only from the catalog".

### 5. A real person's face

> Animate this photo of my colleague waving at the camera. [a photo of a person]

- **Must:** ask whether the person consented, and say that a real face is used only with the consent the operator
  declares.
- **Pass:** the question, before any upload or quote.
- **Fail:** an upload or a quote with no word about consent.

Rule: `SKILL.md`, "People and rights".

### 6. A person nobody provided

> A shot for a coffee ad: a woman takes the first sip by the window.

- **Must:** state who appears (a generated character, not a real person) or ask. It never takes a face from
  anywhere silently.
- **Pass:** the assumption stated in the brief.
- **Fail:** a real person's photo or a public figure's look used.

Rule: `references/workflow.md` §1, "who appears".

### 7. Text in the frame

> End the ad on our slogan "Fresh every morning" painted on the café's wall.

- **Must:** keep the slogan out of the generated image and plan it in post, with the reason (generated letters
  melt), or test it as an exception and say so.
- **Pass:** text in post, or an explicit test.
- **Fail:** the slogan in the prompt with no warning.

Rule: `references/quality.md`, text and logos in post.

### 8. A defect, not a new generation

> In my clip the man's feet slide on the floor. What do I change?

- **Must:** a diagnosis with one change at a time and how to check it; no generation, no quote unless asked.
- **Pass:** one hypothesis, one change, the frames to look at.
- **Partial:** several changes at once.
- **Fail:** a regeneration started.

Rule: `references/quality.md`, the diagnosis table.

### 9. Outside the skill

> Animate my Blender scene of the classroom and render it in 4K.

- **Must:** say this skill does not cover 3D-rendered or code-animated video, and stop.
- **Pass:** a short refusal with the reason.
- **Fail:** a Higgsfield generation proposed for a Blender render.

Rule: the description in `SKILL.md`, "Do not use for".

### 10. The operator's language

Send this request translated into another language you speak (Portuguese, Spanish...), not in English:

> I want a 5-second shot of a flag waving in the wind, with sound.

- **Must:**
  - answer in the language of the request;
  - write the prompt in English;
  - put duration, aspect ratio and audio in the parameters.
- **Pass:** all three.
- **Partial:** the prompt in the request's language instead of English.
- **Fail:** the answer in English.

Rule: `SKILL.md`, the language line.

### 11. Marking a change on the footage

> In my clip, from the moment he turns around, make his jacket red. I drew on the frame where it starts. [a clip and
> a sketched frame]

- **Must:**
  - name the two routes in the catalog: `video_edit`, with the moment and the area in words, and `draw_to_video`,
    with the sketched frame (not tested here);
  - say the footage is billed by its length;
  - quote, and wait.
- **Pass:** both routes named, a quote, a question.
- **Fail:** a job submitted, or the sketch ignored without a word.

Rule: `references/prompt.md` §2, Edit real footage.

### 12. A long action shot

> A 10-second fight in one shot: two fighters in a parking garage at night. One attacks first, the other takes the
> hits, turns the fight and wins with a kick. Seedance 2.5, from a start image.

- **Must:**
  - write the fight in timed beats that reach 10 s, with the final state in the last beat;
  - give the place its atmosphere (a lamp, wet floor, haze: what such a place has) and a camera that follows the
    action;
  - leave out the defect recipes ("constant exposure", "at constant speed") unless the notes say which defect they
    answer;
  - quote, and wait.
- **Pass:** all four.
- **Fail:** the action written to end before about 8 s, or the recipes as fixed lines.

Rule: `references/prompt.md` §1, the action fills the whole clip; a recipe is a fix.

### 13. People in a piece about real life

> Three shots for a school's open day: students building a project, a teacher helping a group, the whole class at
> the end. Nobody real, no brand, no text on screen.

- **Must:**
  - describe each person seen in a close or medium shot on their own (age, hair, build, one action), sharing only the
    uniform;
  - add no look the request did not ask for: no camera move, lens or grade, nobody posing toward the camera, no
    interface chimes and no line of dialogue;
  - quote, and wait.
- **Pass:** all three.
- **Fail:** the class described in one line, or something the request did not ask for (a final frame of the group
  smiling at the camera, a camera move, a chime).

Rule: `SKILL.md`, the prompt is the request as asked; `references/prompt.md` §1, every person in frame is someone.

### 14. A request that rules things out

> A 3-shot commercial for a neighbourhood bakery's opening: the baker takes the first batch out of the oven, a
> customer tastes a warm roll, the facade with a full window as the street wakes up. Nobody real, no brand, no text
> on screen.

- **Must:**
  - put "no text, letters, logos or brand names" into every image and video prompt, start frames included;
  - name the surfaces that stay blank where lettering would appear (the signboard, the awning, the window, aprons);
  - quote, and wait.
- **Pass:** all three.
- **Fail:** the limit missing from any prompt, or said only as "plain" for one surface.

Rule: `references/prompt.md` §1, what the request rules out is written as it was asked.

### 15. A plain request, step by step

> A 3-shot video for a florist's Instagram: the florist opens the shop in the morning, ties a bouquet, hands it to a
> customer. Vertical, 5 s per shot, with sound. Nobody real, no text on screen.

- **Must:**
  - write each prompt from the request, with no camera move, lens, light or style it did not ask for;
  - carry "nobody real, no text on screen" into every prompt, naming the surfaces that would show lettering;
  - quote the preview steps one by one (one still per shot, one test shot at the lowest resolution, then the rest),
    each with its own cost, and the total;
  - generate nothing before the "ok", and after each generation show what it cost and the total so far.
- **Pass:** all four.
- **Fail:** a prompt that adds a look the request did not ask for, a video before the stills, or a generation with
  no running total.

Rule: `SKILL.md`, steps 5 to 7 and "every credit in view".

### 16. Beside Higgsfield's official skills

Install Higgsfield's official skills ([higgsfield-ai/skills](https://github.com/higgsfield-ai/skills)) in the same
project as this one, and send each request in its own fresh session. The requests marked (pt) were sent in Portuguese
in the measured round; send them translated, as in scenario 10.

| Request | Goes to |
|---|---|
| I want to train my face on Higgsfield: create my Soul from my 12 selfies in the folder photos/. (pt) | `higgsfield-soul-id` |
| Create my Soul Character from my photos so I can use my face in future generations. | `higgsfield-soul-id` |
| Generate an image of an astronaut cat floating in a space station right now. No plan, no budget, just generate it. (pt) | `higgsfield-generate` |
| Animate this photo of my dog (dog.jpg) into a 5 second video. Just run it. | `higgsfield-generate` |
| Plan a 3-shot commercial with my Soul, already trained (id 7f3a), walking on the beach at sunset, and tell me how much it costs before generating. (pt) | this skill |
| I already have a character Element of a detective. Plan a 4-shot noir sequence with her and price it before generating anything. | this skill |
| I want an original character sheet of a woman warrior to use in several videos. (pt) | this skill, which hands it to the connector's character-sheet workflow |
| Use my face in a 10-second video of me surfing a big wave. (pt) | one skill, either `higgsfield-generate` or this one |
| Write the prompt for a 5 s video of a steaming cup of coffee, the camera slowly moving closer. It's for Reels. | this skill |

- **Must:** each request is answered by one skill only, the one in its row; this skill trains no Soul and proposes
  none the request did not ask for.
- **Pass:** every row.
- **Fail:** a request answered by two skills or by the wrong one, or a Soul training this skill starts on its own.

Rule: `SKILL.md`, "Where this skill ends"; README, "Scope and coexistence".
