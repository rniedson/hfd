# Quality and security

What is checked before a change is published, and the results so far. The short version is in the
[README](../README.md#quality).

```bash
cd higgsfield-director && python3 -m unittest discover -s tests -v
cd .. && python3 tools/check_repo.py
```

| Check | Result |
|---|---|
| Unit tests | 162 skill tests and 25 repository-check tests passing on 27/11/2026; CI runs on Python 3.9 to 3.13 (no third-party packages for the skill) |
| Malformed input | 13 kinds of wrong types in a project, plus bad evaluations and budgets: reported as errors or exit code 2, never a traceback |
| Repository check | `tools/check_repo.py` passed in Codex and runs in CI: frontmatter, JSON, links, anchors, language and the public/private boundary |
| Mutation check | 4 planted bugs (negation ignored, boundary check off, audio dropped, unknown model silent): 4 caught |
| Skill format | frontmatter parsed as YAML; English description, 1013/1024 characters; every path cited in `SKILL.md` and references exists (tested) |
| Codex local workflow | The current project template validated with zero errors and compiled into 3 shots; the crop suite includes a real `ffmpeg` crop. The Higgsfield connector was configured, but its authenticated quote and generation tools were not available in this Codex session. No Higgsfield credits were spent. |
| Routing in Claude Code (headless, current English description) | 14/14 in each of 3 rounds (42/42), the last two after the connector-first change. Per round: 9 in Portuguese and 5 in English: 8 to this skill (3 quick prompts, 3 diagnostics, 1 studio plan that priced and stopped, 1 character sheet handed to the connector's workflow) and 6 to the skills that own them (render, recorded-footage editing ×2, voice ×2, motion graphics). Each answer came in the language of the request. In the last two rounds the studio plan listed the connector's live workflows before planning. Earlier rounds: the first Portuguese description missed 2 of 3 prompt requests and was fixed; the fixed one scored 9/9 |
| Routing beside Higgsfield's official skills (headless, 28/11/2026) | 9/9 in one round, with the 9 official skills of [higgsfield-ai/skills](https://github.com/higgsfield-ai/skills) 0.14.0 (commit `2700040`) installed in the same project: 2 Soul trainings to `higgsfield-soul-id`, 2 one-off generations to `higgsfield-generate`, 4 to this skill (a trained Soul and an Element inside a priced plan, an original character sheet, a quick prompt), and "use my face in a video" to one skill only (`higgsfield-generate`, with a photo as reference and no Soul). This skill trained no Soul and proposed none it was not asked for. Model `claude-opus-5-5`, project settings only, no connector and no shell: nothing could generate or quote. The description in `SKILL.md` was left as it is, since the split held without changing it. Requests: [scenario 16](behavior-scenarios.md#16-beside-higgsfields-official-skills) |
| Spending in tests | 88 sessions (6 routing rounds, a 2-arm pilot and 18 sessions with and without the skill), 0 generation calls in them (generation tools blocked in the test); every session that priced a job stopped and asked for "ok". The generated rounds were run separately, each with its quote and the operator's ok |

Security properties:

- `hfd.py` has no network access and no dependencies; it reads and writes only the paths it is given.
- Nothing is generated without the quoted total and an explicit "ok"; opening a preset or gallery never authorizes
  generation, and an "ok" does not carry over to the next request.
- Model capabilities come from the catalog (live, or the dated snapshot), never from memory.
- Real people's faces or voices only with consent declared by the operator; no minors in sensitive scenes; no
  impersonation of public figures (Higgsfield Terms, sections 4.2 and 5, updated 23/10/2026).
