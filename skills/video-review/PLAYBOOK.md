# Video Review

First apply the shared
[Prompt Design Standard](../../references/prompt-design-standard.md). Every review
invocation reports findings only and never edits the artifact under review.

## Work order router

| Review invocation | One decision | One output |
| --- | --- | --- |
| [`predecessor-continuity`](references/predecessor-continuity-review.md) | release handoff, repair successor Prompt, or regenerate predecessor | continuity receipt |
| [`picture-review`](references/picture-review.md) | accept the complete unchanged picture set or report routed defects | `NO_ISSUES` or issue list |
| [`audio-review`](references/audio-av-review.md) | accept the unchanged dubbed Segment or report routed defects | playback receipt |
| [final-delivery review](references/final-delivery-review.md) | assess unchanged clean/captioned masters for human acceptance | final review result |

Never combine two rows in one invocation. A failed row ends after reporting; the
owning department performs any repair.

Read the [Arabic Short Drama Production Standard](../../references/arabic-short-drama-production-standard.md)
and [Human-in-the-Loop Guided Workflow](../../references/human-in-the-loop-guided-workflow.md).
At the second checkpoint, also read the department's
[Complete Audio and Audiovisual Review](references/audio-av-review.md).

This department owns three distinct review modes: an embedded
`predecessor-continuity` review before every adjacent successor Seedance
preflight, `picture-review` after every current picture is generated, and
`audio-review` after the separate dubbing department produces final speech. Never
collapse their results. The embedded review uses
[`Predecessor-to-Successor Continuity Review Prompt`](references/predecessor-continuity-review.md)
and remains owned by video-review even though virtual-production consumes its
result.

Review the actual artifact or complete audiovisual clip, identify concrete
problems, name the owning department, and recheck only the affected result after
correction. Do not edit another department's work or create review JSON, approval
files, hashes, locks, or director-decision records. The root Skill routes the
result; only the thin workflow protocol may append a human decision to
`.pending/workflow/events.jsonl`.

## Artifact-first judgment

Video review is a release judgment on the generated result, not a literal
Storyboard-conformance audit. Watch the unchanged video first as an audience
member, without pausing to score individual Storyboard rows. Reconstruct what the
video actually communicates: setup, intention, action, reaction, consequence,
emotional turn, spatial logic, and edit handoff. Only then consult the Storyboard
and Prompt to distinguish immutable story/identity/continuity requirements from
one planned way of realizing them.

Treat a generated choice as semantically equivalent when a reasonable viewer can
follow the same causal beat and emotional result and the required downstream
state remains reachable, even if blocking, gesture, framing, timing, camera move,
cut placement, or last-frame composition differs. Such a choice passes. Do not
report preferences, cosmetic differences, or plan-versus-video wording mismatches
as defects.

Apply the Storyboard's three visual-role layers literally: story-space presence,
required primary picture subjects, and optional passive spatial continuity are
different facts. Do not reject an authorized faceless, actionless cropped
foreground edge as an extra performer, and do not require an optional edge to
appear. Reject it only if it gains a face, gaze, new action, reaction, or competes
with the authored primary subject.

Report only a concrete viewer-visible defect or a violated immutable fact that
materially harms comprehension, identity, causal action, emotional delivery,
spatial continuity, technical usability, exact speech ownership, or a required
successor state. Before routing any regeneration, decide whether Prompt repair,
successor adaptation, dubbing, editing, or another non-generative correction can
preserve the usable picture. Regeneration is the last resort, never the default
response to deviation.

## Required review

For scripts and Storyboards, check:

- story causality, cultural fit, exact speaker, exact words, and delivery mode;
- framing conversation versus embedded-story clarity;
- physical preparation, line delivery, listener reaction, changed state, and edit
  handoff;
- phrase/breath boundary, J-cut/L-cut or visual bridge, mouth ownership, voice
  continuity, and ambience bridge;
- positive image omission when an established storyteller is voice-only and
  visually absent.
- each Shot uses the fewest story-active visible characters, normally one subject
  or one speaker/listener pair, without decorative bystanders or default
  full-cast staging;
- every interaction names a stable eyeline axis, A/B screen sides, opposed look
  directions, and camera side;
- ECU/CU/MCU dominate, and every MWS/WS/EWS is a labeled, shortest-readable
  position-change exception followed by a tight Shot.

At `predecessor-continuity`, Codex must watch the complete exact prior provider
attempt and inspect its provider last frame, then read the adjacent successor
Segment Prompt, relevant Storyboard authority, resolved character/Location
bindings, and exact visual reference inputs. File existence, technical probing,
Prompt validation, and Prompt audit do not count as picture observation. Return
the exact structured receipt from the dedicated review Prompt. A usable
predecessor with insufficient successor instructions returns
`REVISE_SUCCESSOR_PROMPT`; a visibly defective predecessor returns
`REGENERATE_PREDECESSOR`. A coherent predecessor that fulfills the dramatic
function but lands differently is not defective; adapt an insufficient successor
Prompt when necessary. Only complete semantic review may return `NO_ISSUES`.
Video-review never edits the successor Prompt itself. When the successor is
independent, this review still checks the edit handoff, opening roles, references,
and Prompt sufficiency, but it must not authorize passing prior media to Seedance.

At `picture-review`, review every complete immutable `seedance-source.mp4` and
its exact last frame after virtual production has generated the full current set.
First judge the whole set's observed causal story, performance, rhythm, spatial
logic, and edit flow. Then use the Storyboard to verify immutable story action,
identity, continuity, required position-change outcome, and successor state—not
literal shot replication. Also check composition, eyeline axis, picture defects,
internal cuts, last-frame usability, and every incoming/outgoing visual seam.
Seedance native
audio and disposable guide speech, when `non_narration` enables them, are not
audio-acceptance evidence at this
stage. Picture `NO_ISSUES` releases that exact provider attempt only to dubbing.
Dubbing may not start until every current Segment has picture `NO_ISSUES`.

At `audio-review`, after dubbing, watch every completed `GENERATED` clip at normal
speed with sound.
First listen once without looking, then watch the complete result twice at normal
speed, and compare its voice and energy with the full dubbed set. Candidate
selection and acoustic gates are prerequisite evidence, not substitutes for this
independent review.
Check:

- the ElevenLabs track gives every exact Arabic line once to the correct visible
  or off-camera speaker;
- before returning `NO_ISSUES`, compare every speaking character with that
  character's approved voice reference and with the same character's nearest
  generated speech; check timbre, register, age, texture, accent, pace, energy,
  and forbidden effects such as squeak, helium pitch, buzzing distortion, or
  generic narrator replacement;
- only the intended speaker's mouth moves and the measured Seedance mouth
  performance aligns naturally with the ElevenLabs cue;
- in `narration`, no Seedance audio survives or is expected and only exact
  ElevenLabs narration plus digital silence is present; in `non_narration`,
  ambience and every Storyboard-authored action effect remain audible, and
  Seedance is the sole source of ambience, action
  sound, Foley, animal sounds, and other permitted non-dialogue audio; its
  non-dialogue sound remains unchanged outside the recorded cuts and no generated
  character voice may survive;
- ElevenLabs supplies exact Arabic character dialogue only and never ambience,
  action sound, Foley, animal sounds, music, room tone, or any other non-dialogue
  audio;
- an on-screen character remains the same recognizable voice when becoming an
  off-screen storyteller;
- the switch into or out of embedded-character dialogue feels motivated rather
  than abrupt;
- listener reaction and visual handoff land at the authored phrase or breath;
- no generic second narrator, duplicate storyteller, unplanned portrait,
  silhouette, reflection, or extra character appears;
- identity, costume/state, props, geography, light, color, action phase, and
  ambience remain continuous where the story requires;
- camera, action, internal cuts, safe ending, dubbed audio, and external seam are
  usable;
- the frame is not crowded with unnecessary characters; cropped but present roles
  remain spatially credible without forcing a full-cast master;
- speaker/listener gaze, screen-left/right assignment, reverse angle, and camera
  side preserve the authored eyeline axis, with no same-direction look or silent
  axis flip;
- close-ups remain the dominant experience; any wider interval exists only long
  enough to read the authored entrance, exit, crossing, approach, retreat,
  mark-transfer, or other consequential position change, then returns tight;
- no paraphrase, missing/extra words, clipped speech, voice mismatch, text,
  captions, logo, watermark, mismatch with the approved source-authored body
  design/topology, or extension replay appears. Do not judge a stylized character
  against real-world species anatomy.

Run the repository voice-identity evidence gate for every completed Segment that
contains speech. A technical `FAIL`, missing voice reference, unreadable audio, or
unmeasurable speech blocks Segment acceptance and postproduction, but does not
invalidate an already reviewed picture or stop an already authorized successor
Seedance job. A
technical `PASS` does not replace normal-speed human/model listening review.
The same gate must also bind every reviewed cue to `language=Arabic`,
`language_code=ar`, its exact Arabic text hash, and the speaker's assigned
ElevenLabs voice ID from the dubbing-owned voice catalog. Missing, English, transliterated,
mixed-Latin, stale, or differently voiced dialogue blocks acceptance before the
acoustic comparison.

For a final film, watch clean and captioned masters end to end. Check story order,
rhythm, framing/embedded-world readability, all speech transitions, subtitle
accuracy, mix, seams, and technical playback.

## Transition tolerance

Accept harmless variance when the complete action, exact speech, speaker
ownership, emotional beat, prop ownership, identity, and next-state continuity
remain clear. This includes a coherent alternative blocking, gesture, camera
choice, cut, timing, or landing composition. Reject only when the observed result
breaks a causal gate, phrase handoff, mouth state, voice continuity, exact line,
action completion, geography, reachable successor state, or basic viewing
quality.

Decorative extra characters, a reversed interaction axis, or wide coverage are
blocking only when they create ambiguity, contradict explicit story-active
presence, damage the dramatic focus, or break continuity. Do not fail an otherwise
clear and effective scene solely because its shot-size mix or staging differs
from the planned doctrine.

## Output

Predecessor-continuity review returns the exact structured receipt defined in
`references/predecessor-continuity-review.md`. Bind it to the predecessor Provider
attempt and every declared direct input. It is invalid after the
predecessor attempt, last frame, successor Prompt, Storyboard, Prompt audit, or
reference inputs change.

Picture review returns:

```text
NO_ISSUES
```

or a short list containing owner, Segment/time/location, observed problem,
material impact, expected result, and smallest correction. The expected result is
the required story or viewing outcome, not literal Storyboard staging. Picture
`NO_ISSUES` releases the exact attempt to dubbing only after the full picture set
passes.

Audio/AV review returns the exact structured playback receipt defined in
`references/audio-av-review.md`. A bare `NO_ISSUES`, an incomplete receipt, or
normal-speed review time below one blind listen plus two picture passes is
invalid. Audio/AV `NO_ISSUES` is not final acceptance; the user still chooses
accept, revise, retry, or stop for the current Segment. Only accepted dubbed
Segments enter final assembly.
