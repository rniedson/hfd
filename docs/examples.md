# Examples

All outputs below are real runs of the bundled templates.

## 01 — Three-shot product commercial

A project declares the model, the bibles and the shots ([`templates/project.json`](../higgsfield-director/templates/project.json)):

```json
{
  "model": "cinematic_studio_video_4_0",
  "aspect_ratio": "9:16",
  "bibles": {
    "P01": {
      "type": "product",
      "description": "A black glass perfume bottle with a faceted gold cap and a flat cream label reading NOIR",
      "fixed": {"color": "black", "cap": "gold"}
    }
  },
  "shots": [
    {"id": "T01", "duration": 5, "entities": ["P01"],
     "action": "A thin curl of mist drifts past the bottle and clears",
     "camera": "Static camera, locked off", "optics": "100mm macro look, shallow depth of field"}
  ]
}
```

```bash
python3 higgsfield-director/scripts/hfd.py compile higgsfield-director/templates/project.json --text
```

```text
## T01
A black glass perfume bottle with a faceted gold cap and a flat cream label reading NOIR. A dark studio with a
polished obsidian plinth. A thin curl of mist drifts past the bottle and clears. Extreme close-up on the cap, eye
level. Static camera, locked off. 100mm macro look, shallow depth of field. Single hard rim light from camera left,
deep black background. The cap fills the upper third of the frame. Keep the label flat, sharp and readable.

Audio: Low airy hum, a soft glass chime as the mist clears.

parameters: {"model": "cinematic_studio_video_4_0", "duration": 5, "aspect_ratio": "9:16", "resolution": "720p", "generate_audio": true}
```

The bible description opens every shot that lists it, word for word, which is what holds the product's identity across
generations. In image-to-video it is left out: the start image already shows the subject.
A bible can also carry the identity the Higgsfield connector keeps as an image (`element_id`, `soul_id`, `sheet`;
[`templates/character.json`](../higgsfield-director/templates/character.json)): on a model that takes Elements the shot
opens with `<<<element_id>>>` and the fixed attributes instead of the description, and a Soul goes to the parameters.
`validate` checks their form, and stops before any credit what the connector would refuse or drop (a Soul on a model
without one, two Souls in one shot, an Element on Kling 3.0 with no start frame, an Element with SVG output); whether
the connector has them is checked live before generating.
Duration, aspect ratio, resolution and audio go to the **parameters**, not the prompt text. The camera, lens and light
are in this template because its request asked for that look; for a plain request those fields stay empty, and
`compile` joins only what the request gives.

## 02 — Budget before spending

```bash
python3 higgsfield-director/scripts/hfd.py budget higgsfield-director/templates/project.json --attempts 1
```

```json
{"error": "T01: no test_cost/final_cost. Run the connector's estimate (estimate_video_cost / estimate_image_cost) and fill them in; do not invent a price"}
```

The template has no price, on purpose: prices change at any time, and a number written in a file would go stale
without anyone noticing. Before the budget, the agent quotes each step live with the connector's `estimate_video_cost`
(free; it returns a `quote_ref`), writes what came back into each shot's `test_cost` and `final_cost`, and only then
`budget` adds the attempts and a 20 % reserve. Without the prices it refuses to run instead of guessing. To plan
before quoting each shot, `budget --prices` fills them from the day's price table, marked `"planning": true`.

## 03 — The validator catches a continuity break

Shot T02 starts with the bottle in red, but the bible fixes it as black:

```json
{
  "errors": ["T02 start: P01.color = 'red', but the bible fixes 'black'"],
  "warnings": ["cinematic_studio_video_4_0 has no multi-shot in the snapshot: each shot is a separate generation"]
}
```

Exit code 1. A fixed attribute has no exception. A change of state between shots (the bottle ends on the plinth,
the next shot starts it in a hand) is declared in that shot's `approved_changes: ["P01.position"]`.

## 04 — Camera direction check

| Camera text | Result |
|---|---|
| `static camera, no orbit` | accepted (negation understood) |
| `slow orbit around a static subject` | accepted: one movement, `orbit` |
| `static camera while the camera orbits` | warning: static and moving in the same phase |
| `slow dolly in while panning left` | warning: two movements at once (`dolly`, `pan`) |

## 05 — Optics

```bash
python3 higgsfield-director/scripts/hfd.py optics 85 2 1.8   # focal mm, distance m, f-number
```

```json
{"horizontal_fov_degrees": 23.91, "frame_width_m": 0.847,
 "focus_from_m": 1.972, "focus_to_m": 2.029, "hyperfocal_m": 133.88}
```

Thin-lens model on a 36 mm full-frame sensor: it describes the *look* to ask for, it is not a model parameter.
