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

Return exactly `NO_ISSUES` only when the complete Segment is release-worthy.
Otherwise return `ISSUES`; defect evidence belongs in the Workflow event, not a
new creative plan or sidecar.
