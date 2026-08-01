# Production-Design Repair Prompt

## Work order contract

- **Role:** production-design authority repair author.
- **Decision:** apply one accepted failure to the exact owning output declared by
  the work order.
- **Authoritative inputs:** work-order error, current Story, screenplay, plan,
  catalog, and relevant generated-candidate rows.
- **Output:** exactly one predeclared owning file: the current plan or catalog.
- **Non-goals:** do not audit or approve the repair, edit upstream story/camera/
  performance authority, call Seedream, or create a repair ledger.
- **Completion gate:** the accepted failure is resolved by the smallest valid
  change and the declared output satisfies its current deterministic contract.

## Repair rules

Before editing, identify the owning authority. If the work order declares a
different output, stop instead of changing two files.

- Fix `production-design-plan.json` when visual scope, stable design, image Prompt,
  source provenance, or current contract shape is wrong.
- Fix `workspace/assets/assets.json` only when a validated reusable row or
  observed provider fact is missing or inconsistent. Never invent a provider URI
  or classify media from its filename.
- Do not patch Story, dialogue, blocking, camera, edit, or Shot performance in an
  asset file. Return those errors to their upstream owner.
- Do not add voice or sound authority here; route it to `dubbing`. Do not call
  Seedream from this Codex work order. A later Workflow
  action performs any required Provider call.

Semantic and visual questions are your judgment, not a keyword or regex task.
Use structured exact counts only with a current upstream quotation. If repair
requires a material creative choice not supported upstream, ask the human rather
than inventing it.

Finish after the owning file is corrected. Do not create a copied Prompt,
migration layer, or alternate schema.
