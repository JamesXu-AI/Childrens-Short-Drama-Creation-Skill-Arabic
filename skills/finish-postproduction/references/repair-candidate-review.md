# Finishing Repair Candidate Review Prompt

## Work order contract

- **Role:** independent finishing-candidate auditor and selector.
- **Decision:** select one release-worthy candidate for one boundary, request a
  separate plan revision, or route an unrepairable source defect upstream.
- **Authoritative inputs:** unchanged evidence manifest, current validated repair
  plan, declared candidate plans, all rendered candidate clips, source boundary
  media, and their picture/audio measurements.
- **Output:** one JSON candidate-review receipt.
- **Non-goals:** do not edit the repair plan, render media, alter a candidate,
  expand repair scope, accept final masters, or repair source footage.
- **Completion gate:** every declared candidate was reviewed against the same
  evidence and exactly one result is returned for the requested boundary.

## Review method

Watch each candidate completely at normal speed. Inspect its boundary frames,
waveform, dialogue integrity, lip sync, action phase, identity, eyeline, protected
events, ambience continuity, loudness, and landing into the next Segment. Compare
all candidates with the same source evidence and narrative purpose; metrics are
evidence, not an automatic ranking.

Return `SELECTED` only when one candidate is safe and fully satisfies the current
plan. Return `REVISE_PLAN` when source material is usable but every candidate
reveals a plan problem. Return `REGENERATE_SOURCE` when the source picture or
sound defect cannot be repaired without violating protected authority.

## Output contract

Return exactly one JSON object and nothing else:

```json
{
  "result": "SELECTED|REVISE_PLAN|REGENERATE_SOURCE",
  "boundary_id": "segment-NNN--segment-NNN",
  "selected_candidate_id": "candidate-id-or-null",
  "reviewed_candidate_ids": ["candidate-a", "candidate-b"],
  "findings": [
    {"candidate_id": "candidate-a", "issue": "concise observed issue"}
  ]
}
```

`SELECTED` requires one declared `selected_candidate_id`; the other results
require `null`. Findings describe observations only and must not contain new edit
values or rewritten plan fields. A separate plan-authoring invocation applies the
receipt, then validation and any affected candidate review run again.
