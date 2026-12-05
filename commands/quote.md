---
description: The credit cost of the shots planned in this project, from the connector's free quotes, with the cheaper options for each step. Generates nothing.
argument-hint: "[project file, default project.json]"
---

Use the higgsfield-director skill to quote the shots of this project: $ARGUMENTS

Read the day's price table first and make it when it is not from today, the cheapest way the skill describes (the
`quote-runner` agent of this plugin does it on a small model). Quote each step with the connector's free estimate,
total it with the skill's budget tool, and show what each step generates, its cost, the cheaper model or resolution
for it, the total and what was already spent in this session. Then stop: generation needs the operator's explicit "ok".
