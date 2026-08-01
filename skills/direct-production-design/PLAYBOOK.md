# Direct Production Design

This stage turns the released Story and screenplay into reusable asset authority.
It owns:

```text
TASK_DIR/direct-production-design/production-design-plan.json
REPOSITORY_ROOT/workspace/assets/assets.json
REPOSITORY_ROOT/workspace/assets/{characters,role-groups,locations,props,costumes}/
```

It does not own story facts, dialogue, blocking, eyelines, camera, editing, or
Shot-specific performance. Those remain in the screenplay and Storyboard.

## Prompt router

The current Workflow work order declares the exact Prompt to use. Read that
Prompt and only its declared inputs.

| Work order | Prompt | Codex decides |
| --- | --- | --- |
| Author or revise the plan | `references/production-design-authoring.md` | asset scope, stable design, image Prompts, and voice direction |
| Review reusable assets | `references/asset-semantic-reuse-review.md` | one reuse-or-regenerate decision per target |
| Review generated images | `references/generated-visual-review.md` | accept or reject each visible candidate and whether to regenerate |
| Review role voices | `references/voice-preview-review.md` | select one of three audible Voice Design candidates |
| Repair a failed gate | `references/production-design-repair.md` | which owning authority is wrong and the smallest valid repair |

The Prompt performs the semantic or visual judgment. Python must not replace it
with keyword matching, string similarity, inferred anatomy, or an automatic
reuse rule.

Python owns only deterministic mechanics:

- exact JSON shape, IDs, paths, and upstream quotation provenance;
- candidate discovery and media existence;
- one explicit decision for every reported target;
- provider-attempt limits, candidate lifecycle, atomic publication, and release
  validation.

## Authority rules

Use this order:

```text
story.md
-> screenplay-writer/screenplay.md
-> production-design-plan.json
-> workspace/assets/assets.json
```

The plan is authored design authority; the catalog is its published reusable
asset lookup plus observed provider facts. A runtime record never changes story
or design authority.

Codex may design unspecified reusable visual details—shape language, materials,
palette, wardrobe detail, set dressing, and voice character—when they do not
change a story fact. It must not invent roles, actions, dialogue, narrative
relationships, camera choices, or Shot-specific expression, gaze, pose, or
blocking.

Use the screenplay's exact `Visual Style`. Character, prop, and costume identity
media use one isolated subject on pure white. Location masters are dressed 16:9
environments without independent performers or baked blocking.

`Kind=individual` receives one standalone character identity even when silent.
Only `Kind=anonymous_ensemble` receives an ensemble roster. In `narration`, the
external narrator is voice-only and never appears in visual assets. Voice assets
exist only for speaking roles; every role has its own ElevenLabs Voice ID.

An exact visible body-feature count or ensemble total exists only when Story or
screenplay explicitly states it. Codex makes that semantic judgment. When it
exists, record `verified_exact_counts` with the current upstream path and exact
quote and mirror it in the generation Prompt. Otherwise omit the field entirely.
Never infer counts or anatomy from a name, species, generic knowledge, or an
image.

## Execution boundary

A Codex work order never calls Seedream or ElevenLabs. It writes the declared
authority file or returns the small JSON decision required by its Prompt. The
Workflow converts that decision into one explicit Provider action.

Deterministic commands are:

```text
./scripts/repo.py run skills/direct-production-design/scripts/build_initial_production_design.py \
  --task-dir TASK_DIR --inspect-semantic-reuse

./scripts/repo.py run skills/direct-production-design/scripts/build_initial_production_design.py \
  --task-dir TASK_DIR --max-workers 4 [review decisions]

./scripts/repo.py run skills/direct-production-design/scripts/generate_elevenlabs_role_voices.py \
  --task-dir TASK_DIR --inspect

./scripts/repo.py run skills/direct-production-design/scripts/generate_elevenlabs_role_voices.py \
  --task-dir TASK_DIR --preview-only --entity-id ROLE --preview-dir REVIEW_DIR

./scripts/repo.py run skills/direct-production-design/scripts/generate_elevenlabs_role_voices.py \
  --task-dir TASK_DIR --select-preview REVIEW_DIR/selection.json --preview-index INDEX

./scripts/repo.py run skills/direct-production-design/scripts/validate_production_design.py \
  --task-dir TASK_DIR
```

Seedream does not require a human stop. One Codex regeneration decision permits
one bounded attempt. Ask the human only when the repair requires a material
creative choice absent from upstream authority. Never retry indefinitely.
