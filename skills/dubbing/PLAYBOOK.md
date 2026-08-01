# Dubbing

First apply the shared
[Prompt Design Standard](../../references/prompt-design-standard.md). Voice
casting, performance direction, candidate selection, and execution are distinct
work orders with distinct outputs.

## Work order router

| Invocation | Prompt | One output |
| --- | --- | --- |
| Voice-casting authoring or repair | `references/voice-casting-authoring.md` | canonical `voice-casting.json` |
| Voice-preview selection | `references/voice-preview-review.md` | one preview-selection receipt |
| Post-picture performance direction | `references/post-picture-performance-direction.md` | one cue-bundle receipt |
| Dubbing-candidate selection | `references/dubbing-candidate-review.md` | one candidate-selection receipt |
| Provider execution or publication | approved unchanged receipt plus department script | one exact attempt or publication |

Never combine rows. Selection never generates or publishes media, and execution
never changes an authored or reviewed decision.

Read the [Arabic Short Drama Production Standard](../../references/arabic-short-drama-production-standard.md),
the [Storyboard Contract](../previsualize-cinematography/references/storyboard-contract.md),
and the department's [Post-Picture ElevenLabs Dubbing Contract](references/elevenlabs-segment-audio-contract.md).
For Segment performance decisions and take selection, also read
[Post-Picture Performance Direction](references/post-picture-performance-direction.md)
and [Dubbing Candidate Review](references/dubbing-candidate-review.md).

This department owns `dubbing/voice-casting.json`,
`workspace/voices/voices.json`, `workspace/voices/<entity-id>/voice.wav`, all
ElevenLabs adapters and voice selection, `scripts/build_segment_audio.py`,
`scripts/dubbing/`, and the approved-reference acoustic voice gate configuration.
It starts only after `virtual-production` has generated every current Segment and
`video-review` has returned picture `NO_ISSUES` for every immutable
`seedance-source.mp4`.

## Authority and evidence

The Storyboard remains the sole authority for exact Arabic text, speaker, line
order, delivery mode, intended speech window, transition, reaction, and audio
handoff. Before generating any final speech, inspect:

- the complete `previsualize-cinematography/storyboard.md`;
- every actual `seedance-source.mp4` and `last-frame.png`;
- every matching `production-record.json`, including provider attempt, measured
  duration, generation mode, and actual media probe;
- the task-owned `dubbing/voice-casting.json` and approved reusable voice record
  in repository-root `workspace/voices/voices.json`.

The screenplay stage generates the correct narration wording from the story; the
Storyboard decides who says each exact line and its intended story window. The
dubbing department must not generate replacement narration. Its first Segment
step is the post-picture performance-direction work order: for every cue, convert
the Storyboard beat plus actual action, reaction, cut, breath, and landing into a
complete reviewed window/speed/stability/style bundle. Candidate synthesis is
blocked until every cue has that bundle.

Before Segment synthesis, author the casting file from the Story, screenplay,
Storyboard, and actual performances. Generate exactly three bounded Voice Design
previews for each speaker, listen to all three, select one, publish its Voice ID
and reference WAV to `workspace/voices`, and pass the voice-authority gate. The
production-design plan and visual asset catalog contain no voice or sound fields.

Use actual picture execution to choose natural phrasing, pause, energy, cue-local
speed, and exact placement. A visible action, reaction, breath, cut, mouth
performance, or landing may justify a reviewed technical timing override. It may
not justify paraphrasing, reordering, changing speakers, changing delivery mode,
or inventing a new line. Do not create a narration plan, dubbing plan, or creative
JSON sidecar; workflow events retain only action and input/command digests.

## Build

Voice casting and selection use the following department commands; every remote
call is separately bound by the workflow safety protocol:

```text
./scripts/repo.py run skills/dubbing/scripts/generate_elevenlabs_role_voices.py \
  --task-dir TASK_DIR --inspect

./scripts/repo.py run skills/dubbing/scripts/generate_elevenlabs_role_voices.py \
  --task-dir TASK_DIR --preview-only --entity-id ROLE --preview-dir REVIEW_DIR

./scripts/repo.py run skills/dubbing/scripts/generate_elevenlabs_role_voices.py \
  --task-dir TASK_DIR --select-preview REVIEW_DIR/selection.json --preview-index INDEX
```

For each Segment, use the immutable Seedance source. Generate exactly three fresh
speech candidates under `.pending/dubbing/speech-candidates/`, then watch and
listen to all three at normal speed against the Storyboard and actual picture.
Only the selected candidate may be atomically published to:

```text
TASK_DIR/.pending/virtual-production/generation-segments/segment-NNN/video.mp4
TASK_DIR/.pending/virtual-production/generation-segments/segment-NNN/arabic-embedding-record.json
```

Candidate generation runs only through an exact approved Provider action. It
must not receive `--production-record`, because an unreviewed take may not claim
`GENERATED`:

```bash
./scripts/repo.py run skills/dubbing/scripts/build_segment_audio.py \
  --task-dir TASK_DIR \
  --segment-id segment-NNN \
  --seedance-source .../seedance-source.mp4 \
  --output .../speech-candidates/.../candidate-0.mp4 \
  --record-out .../speech-candidates/.../candidate-0.json
```

After generating all three takes, run the department gate to measure every take against the
approved reference and write `candidate-voice-gates.json`. Candidate review may
select only an acoustically eligible index and must submit a complete normal-speed
playback receipt covering the picture, all three candidates, approved reference,
and adjacent continuity. There is no default candidate index.

```bash
./scripts/repo.py run skills/dubbing/scripts/prepare_voice_gates.py candidates \
  --task-dir TASK_DIR --segment-id segment-NNN \
  --candidate-video 0=CANDIDATE_0.mp4 --candidate-record 0=CANDIDATE_0.json \
  --candidate-video 1=CANDIDATE_1.mp4 --candidate-record 1=CANDIDATE_1.json \
  --candidate-video 2=CANDIDATE_2.mp4 --candidate-record 2=CANDIDATE_2.json \
  --output candidate-voice-gates.json
```

If all three takes fail, revise only bounded
cue windows, speeds, stability, style, or recorded retry seeds and generates a
new three-take round. Text, speaker, Voice ID, delivery mode, and picture stay
immutable. After three failed rounds, stop for authority or timing escalation.

The selected take is published by the safe local
`scripts/publish_dubbing_candidate.py` action. Publication records the selected
index and candidate hash, preserves the picture duration, writes the embedding
record, changes the production record to `GENERATED`, and initializes the voice
identity gate. Unselected candidates remain technical evidence and never enter
delivery.

Recheck the published result through the same consolidated gate:

```bash
./scripts/repo.py run skills/dubbing/scripts/prepare_voice_gates.py identity \
  --task-dir TASK_DIR --segment segment-NNN \
  --video SEGMENT_DIR/video.mp4 \
  --embedding-record SEGMENT_DIR/arabic-embedding-record.json \
  --production-record SEGMENT_DIR/production-record.json
```

For `narration`, keep Seedance picture-only, place the one invisible narrator's
exact ElevenLabs Arabic over digital silence, and place model-authored natural phrases inside
the reviewed story window without stretching short narration to fill it. Every
visible mouth remains closed. For
`non_narration`, detect actual disposable Seedance speech and mouth performance,
remove all generated character voice, preserve native non-dialogue audio outside
the bounded cuts, and insert the correct character's exact ElevenLabs Arabic.

Never retime picture, synthesize ambience, action effects, Foley, animal sound,
room tone, music, or silence as a repair for missing non-narration background.
Never resubmit Seedance for an audio-only problem. Rebuild speech from the same
immutable source.

## Department gates

After every candidate publication:

1. require one complete story/picture-driven performance bundle per cue, three
   complete fresh takes, acoustic eligibility evidence for all three, and one
   explicit normal-speed candidate selection receipt;
2. verify the output contains unchanged picture duration and one readable final
   audio stream;
3. validate exact Arabic text, model-authored pronunciation-only `tts_text`
   reversibility, model-authored phrase boundaries, speaker Voice ID,
   model/settings provenance, phrase timing, and mode-specific audio
   ownership;
4. run the same approved-reference voice gate before candidate selection and
   again against the published candidate;
5. require `PASS` or `NOT_APPLICABLE`, `blocks_acceptance=false`, and a separate
   normal-speed `video-review` audio/AV inspection;
6. on failure, retain `seedance-source.mp4`, change only the affected speech
   decision, and rerun every affected gate.

The department passes only when casting exactly covers every speaker, each speaker
has one distinct reviewed Voice ID and valid reference WAV, all current Segment records are `GENERATED`, all
`video.mp4` and embedding records exist, and every acoustic identity gate allows
downstream review.

## Stop conditions

Stop when a picture lacks complete picture-review `NO_ISSUES`, voice casting,
Storyboard text, or speaker authority is ambiguous, the actual action cannot fit
the exact speech naturally, the required voice-catalog record or reference WAV is
missing or stale, a non-narration source lacks usable native audio or mouth
performance, narration unexpectedly contains Seedance audio, or the voice
identity/accent cannot pass without changing story authority. Route picture defects
to `virtual-production`, dialogue/story authority defects to the owning upstream
department, and every voice/sound-only defect back to this department.
