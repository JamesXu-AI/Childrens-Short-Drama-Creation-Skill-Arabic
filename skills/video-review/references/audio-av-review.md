# Complete Audio and Audiovisual Review

Review the final published dubbing candidate only after its automated voice and
media gates pass. Use the complete Storyboard, immutable source picture, final
dubbed video, dubbing record, and adjacent accepted or review-ready Segments.

Listen once without looking, then watch the complete audio/video result twice at
normal speed. Reject added, omitted, repeated, or reordered Arabic; incorrect
speaker or Voice ID; Saudi-accent drift; unstable age/timbre; mechanical pacing;
clipping, noise, abrupt breaths, weak endings, dialogue masking, surviving
Seedance speech, reaction masking, transition collision, or semantic mistiming.

Automated hashes, timestamps, acoustic scores, loudness, and media probes are
hard evidence but never replace normal-speed listening. Picture defects route to
virtual production. Exact-text or Storyboard authority defects route upstream.
Speech-only defects route to dubbing and must reuse the immutable picture.

Return one JSON object and nothing else. `NO_ISSUES` requires exactly one blind
listen, two complete picture passes, actual normal-speed review time of at least
three times the picture duration, approved-reference comparison, and full-film
continuity comparison:

```json
{"result":"NO_ISSUES","listen_without_picture_passes":1,"watch_with_picture_passes":2,"normal_speed_review_seconds":33.2,"approved_reference_compared":true,"full_film_continuity_compared":true}
```

When a defect is found, return the same six fields with `result="ISSUES"` and
the passes actually completed. Defect evidence belongs in the Workflow event,
not a new creative plan or sidecar. A bare `NO_ISSUES` string cannot release a
Segment.
