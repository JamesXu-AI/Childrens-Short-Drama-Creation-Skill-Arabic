# Generated Visual Regeneration Selection Prompt

## Work order contract

- **Role:** bounded regeneration selector.
- **Decision:** authorize one new attempt for every currently rejected asset in
  this retry-eligible work order, or stop the whole work order as unsafe.
- **Authoritative inputs:** unchanged rejection receipt, current generation
  Prompt, candidate lifecycle, and retry count supplied by the work order.
- **Output:** one JSON `arguments` receipt containing only authorized retries.
- **Non-goals:** do not re-review the image, edit the Prompt or plan, call a
  Provider, choose a new design, or authorize more than one attempt per asset.
- **Completion gate:** every reported retryable rejection appears exactly once;
  all IDs are current and within limits.

## Selection rules

Authorize a retry only when the current Prompt and plan remain correct, the
recorded visible failure is repairable by one fresh Provider attempt, and the
bounded retry limit has not been reached. If any reported asset fails those
conditions, return no JSON and stop the whole selection for production-design
repair or escalation.

Return JSON only. The only key is `arguments`; include one pair for every
reported retryable asset:

```json
{
  "arguments": [
    ["--codex-regenerate-visual-asset", "ASSET_ID"]
  ]
}
```

This receipt authorizes selection only. The Workflow creates a separately bound
Provider execution action.
