# Direct Production Design

First apply the shared
[Prompt Design Standard](../../references/prompt-design-standard.md). Each row in
the Prompt router is a separate invocation and owns only its declared output.

This stage turns the released Story and screenplay into reusable visual authority.
It owns:

```text
TASK_DIR/direct-production-design/production-design-plan.json
REPOSITORY_ROOT/workspace/assets/assets.json
REPOSITORY_ROOT/workspace/assets/{characters,role-groups,locations,props,costumes}/
```

It does not own story facts, dialogue, blocking, eyelines, camera, editing, or
Shot-specific performance. It also owns no voice direction, casting, Voice ID,
reference audio, dialogue synthesis, or sound asset; all of those belong to
`dubbing`.

## Prompt router

Select the exact Prompt from the current evidence and action below. Read that
Prompt and only its declared inputs.

| Work order | Prompt | Codex decides |
| --- | --- | --- |
| Author or revise the plan | `references/production-design-authoring.md` | visual scope, stable design, and image Prompts |
| Review reusable assets | `references/asset-semantic-reuse-review.md` | one reuse-or-regenerate decision per target |
| Review generated images | `references/generated-visual-review.md` | accept or reject each visible candidate |
| Select a bounded image retry | `references/generated-visual-regeneration-selection.md` | authorize at most one new attempt per current retryable rejection |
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
- dependency-aware generation scheduling: ready independent assets run in
  parallel up to `--max-workers`, while referenced assets run only after every
  predecessor has completed.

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
palette, wardrobe detail, and set dressing—when they do not
change a story fact. It must not invent roles, actions, dialogue, narrative
relationships, camera choices, or Shot-specific expression, gaze, pose, or
blocking.

Use the screenplay's exact `Visual Style`. Character, prop, and costume identity
media use one isolated subject on pure white. Location masters are dressed 16:9
environments without independent performers or baked blocking.

When the screenplay requires multiple reusable states of the same prop,
costume, or Location, author one uniquely named asset record per state. Every
later state must declare the immediate prior state as
`state_predecessor_asset_id` and place that same ID last in
`generation_prompt.continuity.reference_asset_ids`. The resulting state chain
is generated serially; independent roots and independent chains remain
parallel. Do not use state variants for Shot-specific pose, expression,
blocking, or camera choices.

`Kind=individual` receives one standalone character identity even when silent.
Only `Kind=anonymous_ensemble` receives an ensemble roster. In `narration`, the
external narrator remains absent from every visual plan and catalog record.

An exact visible body-feature count or ensemble total exists only when Story or
screenplay explicitly states it. Codex makes that semantic judgment. When it
exists, record `verified_exact_counts` with the current upstream path and exact
quote and mirror it in the generation Prompt. Otherwise omit the field entirely.
Never infer counts or anatomy from a name, species, generic knowledge, or an
image.

## Execution boundary

A semantic review never calls Seedream. It writes the declared authority file or
returns the small JSON decision required by its Prompt. After that decision, bind
one explicit Provider action to its exact direct inputs through the workflow
safety protocol.

Deterministic commands are:

```text
./scripts/repo.py run skills/direct-production-design/scripts/build_initial_production_design.py \
  --task-dir TASK_DIR --inspect-semantic-reuse

./scripts/repo.py run skills/direct-production-design/scripts/build_initial_production_design.py \
  --task-dir TASK_DIR --max-workers 4 [review decisions]

./scripts/repo.py run skills/direct-production-design/scripts/validate_production_design.py \
  --task-dir TASK_DIR
```

Seedream does not require a human stop. One Codex regeneration decision permits
one bounded attempt. Ask the human only when the repair requires a material
creative choice absent from upstream authority. Never retry indefinitely.
