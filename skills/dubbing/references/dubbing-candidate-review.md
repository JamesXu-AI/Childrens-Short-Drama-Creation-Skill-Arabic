# Dubbing Candidate Review

## Work order contract

- **Role:** independent dubbed-candidate selector.
- **Decision:** select one release-worthy eligible candidate or reject the whole
  three-take set.
- **Authoritative inputs:** unchanged Storyboard and picture, three candidate
  videos, `candidate-voice-gates.json`, approved voice reference, and adjacent
  continuity.
- **Output:** one JSON selection receipt.
- **Non-goals:** do not rewrite Arabic, alter performance direction, generate a
  take, publish media, repair sound, or choose an ineligible candidate.
- **Completion gate:** all required normal-speed viewing is complete and the
  result is `SELECTED` or `NO_ACCEPTABLE_CANDIDATE` with full evidence fields.

## Selection scope

Review all three final-speech candidates against the complete Storyboard and the
immutable picture. The candidates share locked Arabic text, speaker Voice ID,
picture, and reviewed timing bounds; their newly generated takes may differ in
micro-pacing, emphasis, breath, and phrase landing.

Read `candidate-voice-gates.json` first. It measures all three candidates against
the approved speaker reference before selection. A failed candidate may be heard
for diagnosis but is never eligible for selection; an empty eligible set requires
`NO_ACCEPTABLE_CANDIDATE`.

## Review method

1. Watch the complete target picture once without choosing.
2. Watch and listen to candidates `0`, `1`, and `2` at normal speed in that order.
3. Compare exact-text delivery, Saudi-Arabic pronunciation, approved voice
   identity, natural phrasing, action/reaction landing, transition cleanliness,
   and continuity with adjacent Segments.
4. Reject any candidate with added, omitted, repeated, or reordered words; wrong
   speaker; voice drift; mechanical tempo; clipping; noise; an interrupted
   ending; or surviving disposable Seedance speech.
5. Choose only one candidate that is release-worthy. If none is release-worthy,
   return `NO_ACCEPTABLE_CANDIDATE` so the workflow performs a speech-only retry
   from the immutable picture.
6. Record actual normal-speed playback time. The minimum is the target picture
   once plus all three candidates once. Do not estimate or reuse an earlier
   review receipt.

## Output contract

Return one JSON object and nothing else.

For an accepted candidate:

```json
{"result":"SELECTED","candidate_index":2,"reviewed_candidate_indices":[0,1,2],"normal_speed_review_seconds":44.2,"approved_reference_compared":true,"adjacent_continuity_compared":true}
```

`candidate_index` must be one of the manifest's eligible indices. There is no
default or preferred index.

When all three fail:

```json
{"result":"NO_ACCEPTABLE_CANDIDATE","candidate_index":null,"reviewed_candidate_indices":[0,1,2],"normal_speed_review_seconds":44.2,"approved_reference_compared":true,"adjacent_continuity_compared":true}
```

Do not return revised Arabic, a new voice direction, or free-form commentary.
