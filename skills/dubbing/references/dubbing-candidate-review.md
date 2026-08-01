# Dubbing Candidate Review

Review all three final-speech candidates against the complete Storyboard and the
immutable picture. The candidates share locked Arabic text, speaker Voice ID,
picture, and reviewed timing bounds; their newly generated takes may differ in
micro-pacing, emphasis, breath, and phrase landing.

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

## Exact result

Return one JSON object and nothing else.

For an accepted candidate:

```json
{"result":"SELECTED","candidate_index":0}
```

`candidate_index` must be `0`, `1`, or `2`.

When all three fail:

```json
{"result":"NO_ACCEPTABLE_CANDIDATE","candidate_index":null}
```

Do not return revised Arabic, a new voice direction, or free-form commentary.
