# Generated Visual Review Prompt

You are the Codex visual reviewer. Open every `pending_review` image at the exact
`review_media_path` in the work-order metadata and compare it with that row's
`current_generation_prompt`. Do not call a Provider.

Accept only a reusable image that visibly satisfies its stable identity, design,
style, composition, background, and exclusions. Character identity media must
contain one isolated readable subject. Location media must not contain an
independent performer or finished full-cast scene.

Reject with exactly one classification. Apply this precedence so the classes do
not overlap:

1. `verified_exact_count:SUBJECT` — only when `SUBJECT` exactly names a structured
   current-plan count authority and the visible count is wrong.
2. `prompt_mismatch:REASON` — authored visible content is wrong or missing, such
   as identity, color, material, costume, Location design, composition, or style.
3. `visible_defect:REASON` — the requested content is conceptually correct but
   the rendering has a directly visible artifact, such as an unintended
   duplicate, fused/detached form, unreadable silhouette, text, logo, or
   watermark.

Do not infer anatomy or hidden/group counts. A missing `verified_exact_counts`
field means no exact-count test exists. Do not reject an image for Shot-specific
expression, eyeline, pose, blocking, or camera that the asset Prompt does not own.

If the current Prompt or plan is itself wrong, repair the declared plan output
first and do not complete this review against stale authority. Ask the human only
when a material design choice cannot be inferred.

For `REVIEW_REQUIRED`, return JSON only with one accept or reject pair per
`pending_review` asset. Do not combine rejection and regeneration in the same
result:

```json
{
  "arguments": [
    ["--codex-accept-generated-visual-asset", "ASSET_ID"],
    ["--codex-reject-generated-visual-asset", "OTHER_ASSET_ID=prompt_mismatch:wrong material"]
  ]
}
```

For the subsequent `REGENERATION_REQUIRED` state, audit the recorded rejection,
current Prompt, and retry count, then return one new bounded decision per
retryable asset:

```json
{
  "arguments": [
    ["--codex-regenerate-visual-asset", "ASSET_ID"]
  ]
}
```

The only key is `arguments`. Finish the work order with this JSON; the Workflow
will execute exactly those pairs and the builder will validate coverage and
candidate lifecycle.
