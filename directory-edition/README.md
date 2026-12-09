# Production Planner

A plugin that keeps a video project on budget before anything is produced, and plans its pre-production. It takes a
project from the brief to a locked script and a production package, one stage at a time, and shows what each stage costs
before it starts.

## What it does

- **Stages:** brief, idea, script table, layout and timing, written storyboard, refinement, locked script, audio
  decision, hand-off.
- **Plan:** shot list with coverage, a continuity sheet for what repeats across shots, a schedule and the open
  decisions, in a `production-plan.md` in your project folder.
- **Budget:** one table per project, in the unit you count (money, credits, hours or the agent's tokens). Every
  estimate names its source, nothing is spent without your "ok" or outside the ceiling you set, and the running total
  stays in view.
- **Few tokens:** it asks only what blocks, works from one file and shows only what changed.

## What it does not do

It does not write prompts for image, video, voice or music generators, does not generate or render media, does not
run jobs on any service, and does not edit footage or publish. It hands you the locked plan to take to the crew or
tool you choose.

## Try it

- "Plan a 30-second institutional video for a school safety program, with a budget of 40 hours of editing."
- "Break my music video idea into stages and tell me what to test first."
- "Here is my script; make the shot list with coverage and a continuity sheet."

## License

MIT. See `LICENSE`.
