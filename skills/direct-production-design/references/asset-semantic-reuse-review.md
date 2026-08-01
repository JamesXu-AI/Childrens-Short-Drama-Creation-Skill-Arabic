# Asset Semantic Reuse Review Prompt

## Work order contract

- **Role:** independent semantic reuse selector.
- **Decision:** choose reuse or regeneration once for every reported target.
- **Authoritative inputs:** the unchanged work-order inspection result, each
  structured `target_asset`, and only its reported `source_asset` candidates.
- **Output:** one JSON `arguments` receipt.
- **Non-goals:** do not edit the plan or catalog, inspect image appearance, run
  the builder, call a Provider, or repair a mismatch.
- **Completion gate:** every target appears exactly once and every reused source
  is one of its declared candidates.

## Selection rules

You are the Codex semantic reviewer. The work order metadata contains the current
inspection result. Decide one outcome for every target in `candidates`. Do not
run the builder or call a Provider.

Compare the complete structured `target_asset` with every reported same-type
`source_asset`, including each exact generation Prompt. Judge meaning directly;
never decide from an ID, filename, hash, string equality, keyword table, or image
appearance.

Reuse a source when it satisfies every specified stable target requirement and
does not contradict an exclusion. An unspecified target detail is not by itself
a mismatch. Regenerate when no candidate satisfies a required stable identity,
design, material, costume/state, prop geometry, Location layout, population,
lighting, palette, style, or exclusion.

Expression, eyeline, pose, blocking, camera, and edit are Shot authority and are
not reuse criteria. A production-design choice legitimately authored into the
current plan is a stable requirement even when the Story originally left it open.

Only a target `verified_exact_counts` entry with current-task source provenance
creates an exact-count requirement. Never infer anatomy or group size from a
name, species, generic knowledge, a missing count field, or the candidate image.

Choose at most one source per target. Return JSON only, using one existing builder
flag/value pair for every decision:

```json
{
  "arguments": [
    ["--codex-reuse-asset", "TARGET_ASSET_ID=SOURCE_ASSET_ID"],
    ["--codex-regenerate-visual-asset", "OTHER_TARGET_ASSET_ID"]
  ]
}
```

The only key is `arguments`. Finish the selection with this JSON; the Workflow
will create the bounded Provider action.
