# Dubbing

First apply the shared
[Prompt Design Standard](../../references/prompt-design-standard.md). Voice
casting, dubbing-script authoring, dubbing-script audit, Provider execution, and
final audio/AV review are distinct work orders with distinct outputs.

## Work order router

| Invocation | Prompt | One output |
| --- | --- | --- |
| Voice-casting authoring or repair | `references/voice-casting-authoring.md` | canonical `voice-casting.json` |
| Voice-preview selection | `references/voice-preview-review.md` | one preview-selection receipt |
| Post-picture dubbing-script authoring or repair | `references/dubbing-script-authoring.md` | canonical script draft with pending Prompt cells |
| Eleven v3 Prompt transcription or repair | `references/elevenlabs-prompt-transcription.md` | only the canonical script's Prompt cells |
| Dubbing-script audit | `references/dubbing-script-review.md` | one input-bound review receipt |
| Project Voice Master generation | approved unchanged receipt plus department script | one immutable project take per speaker |
| Segment publication | current project Voice Master plus conformed picture | one exact local Segment version |

Never combine rows. Execution never changes an authored or reviewed decision.

Read the [Arabic Short Drama Production Standard](../../references/arabic-short-drama-production-standard.md),
the [Storyboard Contract](../previsualize-cinematography/references/storyboard-contract.md),
and the department's [Post-Picture ElevenLabs Dubbing Contract](references/elevenlabs-segment-audio-contract.md).
For Segment performance decisions, also read
[Dubbing Script Authoring](references/dubbing-script-authoring.md),
[Eleven v3 Audio Prompt Transcription](references/elevenlabs-prompt-transcription.md),
[Dubbing Script Review](references/dubbing-script-review.md).

This department owns `dubbing/voice-casting.json`, the single canonical
`dubbing/dubbing-script.md`,
`workspace/voices/voices.json`, `workspace/voices/<entity-id>/voice.wav`, all
ElevenLabs adapters and voice selection, `scripts/build_segment_audio.py`,
`scripts/build_project_voice_master.py`, `scripts/dubbing/`, and the
approved-reference acoustic voice gate configuration.
It starts only after `virtual-production` has generated every current Segment and
`video-review` has returned picture `NO_ISSUES` for every immutable
`seedance-source.mp4`.

## Authority and evidence

The Storyboard remains upstream authority for story function, speaker, cue order,
delivery mode, reference Arabic, intended story window, transition, reaction, and
audio handoff. Its Arabic wording is adaptation reference, not final recording
copy. After picture approval, `dubbing/dubbing-script.md` becomes the sole
authority for final recording/subtitle text, picture-conformed TC In/Out,
pronunciation-only TTS text, semantic phrase breaks, performance direction, and
the exact cue-local Eleven v3 Audio-Tag Prompt.
Before generating any final speech, inspect:

- the complete `previsualize-cinematography/storyboard.md`;
- every actual `seedance-source.mp4` and `last-frame.png`;
- every matching `production-record.json`, including provider attempt, measured
  duration, generation mode, and actual media probe;
- the task-owned `dubbing/voice-casting.json` and approved reusable voice record
  in repository-root `workspace/voices/voices.json`; and
- the complete, current, validated, independently audited
  `dubbing/dubbing-script.md`.

The screenplay and Storyboard supply meaning, narrative function, speaker, mode,
reference wording, and intended story window. The dubbing model may adapt each
reference line after watching the actual picture so the final Arabic is natural,
performable, well timed, and synchronized. It must preserve story facts, causal
meaning, narrator perspective, cultural intent, speaker, mode, and cue order.
After all picture review passes, its first production artifact is the
industry-style dubbing script:
the model watches the complete current picture set and converts every Storyboard
cue plus actual action, reaction, cut, breath, mouth state, and landing into one
recording-ready cue sheet. Provider execution is blocked until the whole script
is current, validated, and independently audited.

Before Segment synthesis, author the casting file from the Story, screenplay,
Storyboard, and actual performances. Generate exactly three bounded Voice Design
previews for each speaker, listen to all three, select one, publish its Voice ID
and reference WAV to `workspace/voices`, and pass the voice-authority gate. The
production-design plan and visual asset catalog contain no voice or sound fields.

The model uses actual picture execution to author natural phrasing, pause, energy,
Audio Tags, punctuation, and exact placement in `dubbing-script.md`. The authored
`ElevenLabs Prompt` is the real Provider input; code must not derive it mechanically
from labels or director notes. For each speaker, execution joins every approved
Cue Prompt in full project order and sends that exact project Prompt with
`model_id=eleven_v3`, Robust stability, and one stable per-Voice-ID seed. These
two numeric fields are identity-continuity controls, never semantic performance
authoring. It sends no language code, speed, style, previous/next request IDs, or
text-normalization override. Eleven v3 Request Stitching is unsupported and must
not be simulated.
There is no fixed or mandatory performance Audio Tag: zero performance tags is
valid, and `[warmly]` may appear only when the current picture and performance
specifically justify it.
The sole exception is the production-level accent lock: the first Cue Prompt for
each speaker in the whole project begins once with
`[strong Saudi Arabic accent]`; all later Cues for that speaker must not repeat it.
The Saudi-Riyadh Voice asset remains the primary accent authority.
A visible action,
reaction, breath, cut, mouth performance, or landing may justify a conformed
technical timing override and a faithful wording adaptation. It may not justify
changing story facts, transferring meaning between cues, reordering cues, changing
speakers or delivery modes, or inventing a new narrative claim. Do not create any
second narration plan, cue bundle, candidate pool,
dubbing JSON, or creative sidecar; workflow events retain only action and
input/command digests.

## Build

After picture `NO_ISSUES`, inspect the deterministic current picture/cue facts,
watch the media in the authoring order, author the one dubbing script, and validate
the complete result:

```bash
./scripts/repo.py run skills/dubbing/scripts/dubbing_script.py inspect \
  --task-dir TASK_DIR

./scripts/repo.py run skills/dubbing/scripts/dubbing_script.py validate-draft \
  --task-dir TASK_DIR

./scripts/repo.py run skills/dubbing/scripts/dubbing_script.py validate \
  --task-dir TASK_DIR
```

The first authoring work order must stop after `validate-draft`. Run the separate
Eleven v3 Prompt-transcription work order to replace only pending Prompt cells,
then run final validation and the separate dubbing-script audit. Provider
execution may bind only the
unchanged audited `dubbing-script.md`; a changed script or picture hash invalidates
the audit and every unexecuted command derived from it.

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

Generate the immutable project Voice Master first. This is the only final-speech
Provider action: it makes exactly one Eleven v3 request per speaking entity and
stores the response audio, alignment, Request ID, Prompt hash, Voice ID, seed,
settings, and Cue word ranges together. A changed script, Voice ID, model, request
shape, audio file, or manifest invalidates the complete master.

```bash
./scripts/repo.py run skills/dubbing/scripts/build_project_voice_master.py \
  --task-dir TASK_DIR --inspect

./scripts/repo.py run skills/dubbing/scripts/build_project_voice_master.py \
  --task-dir TASK_DIR
```

Bind the inspected script hash, Voice IDs, complete request bodies, output path,
and exact execution command to the Provider approval. `--inspect` is read-only and
makes no network request; the second command is the approved Provider action.

Then use each immutable Seedance source and the same current Voice Master to
publish exactly one local dubbed version at:

```text
TASK_DIR/.pending/virtual-production/generation-segments/segment-NNN/video.mp4
TASK_DIR/.pending/virtual-production/generation-segments/segment-NNN/arabic-embedding-record.json
```

Segment publication reads every semantic and technical cue decision exclusively
from `dubbing/dubbing-script.md`, verifies the Voice Master against it, slices the
speaker's already-generated project take by Provider timestamps, and makes zero
Provider calls. The command publishes the version and updates the production
record:

```bash
./scripts/repo.py run skills/dubbing/scripts/build_segment_audio.py \
  --task-dir TASK_DIR \
  --segment-id segment-NNN \
  --seedance-source .../seedance-source.mp4 \
  --voice-master TASK_DIR/.pending/dubbing/project-voice-masters/SCRIPT_SHA/manifest.json \
  --output .../generation-segments/segment-NNN/video.mp4 \
  --record-out .../generation-segments/segment-NNN/arabic-embedding-record.json \
  --production-record .../generation-segments/segment-NNN/production-record.json
```

There is no Segment candidate pool, candidate index, comparison receipt, or manual
take selection. The single published version proceeds to acoustic identity and
normal-speed audio/AV review. If it fails, stop. A separate model repair may update
only the affected canonical script cues—final recording text, rationale, TC,
pronunciation, phrase boundaries, performance direction, or exact Audio Tags—then
revalidate and independently audit the complete script. Any script change
invalidates the project master and all derived Segment publications. Every new
project-master Provider run needs a new action approval; execution never retries
automatically.

Recheck the published result through the same consolidated gate:

```bash
./scripts/repo.py run skills/dubbing/scripts/prepare_voice_gates.py identity \
  --task-dir TASK_DIR --segment segment-NNN \
  --video SEGMENT_DIR/video.mp4 \
  --embedding-record SEGMENT_DIR/arabic-embedding-record.json \
  --production-record SEGMENT_DIR/production-record.json

./scripts/repo.py run skills/dubbing/scripts/prepare_voice_gates.py \
  project-continuity --task-dir TASK_DIR \
  --output TASK_DIR/.pending/dubbing/project-voice-continuity-gate.json
```

For `narration`, keep Seedance picture-only and use the narrator's single
whole-project Eleven v3 take. Project its timestamps back onto the exact final
Arabic and place each cue inside its conformed
TC window without stretching short narration to fill it. Script phrase indices
describe meaning and breath but may not trigger another Provider call. Visible
characters must not lip-sync or articulate speech to the external narration;
natural silent facial expressions and non-speech mouth or beak movement remain
allowed. For
`non_narration`, generate one whole-project master per speaking character, detect
actual disposable Seedance speech and mouth performance, remove all generated
character voice, preserve native non-dialogue audio outside the bounded cuts, and
insert the correct character's exact ElevenLabs Arabic slice.

Never retime picture, synthesize ambience, action effects, Foley, animal sound,
room tone, music, or silence as a repair for missing non-narration background.
Never resubmit Seedance for an audio-only problem. Rebuild speech from the same
immutable source.

## Department gates

After every direct Segment publication:

1. require one complete, current, validated and independently audited
   `dubbing-script.md`, including picture conform and a full director-readable cue
   for every Storyboard line; require one current immutable project Voice Master,
   exactly one Provider Request ID per speaking entity, and zero automatic retries;
2. verify the output contains unchanged picture duration and one readable final
   audio stream;
3. validate the persisted dubbing-script hash and cue hashes, final Arabic
   recording text and its Storyboard reference binding,
   model-authored pronunciation-only `tts_text` reversibility, model-authored
   phrase boundaries, speaker Voice ID,
   Eleven v3 project-Prompt/request provenance, Voice Master hash, phrase timing,
   and mode-specific audio ownership;
4. run the approved-reference voice-identity gate against the directly published
   Segment;
5. after all Segment identity gates pass, run the project voice-continuity gate
   and require every speaker to have exactly one observed Request ID matching the
   project Voice Master;
6. require `PASS` or `NOT_APPLICABLE`, `blocks_acceptance=false`, and a separate
   normal-speed `video-review` audio/AV inspection;
7. on failure, retain `seedance-source.mp4`, change only the affected speech
   decision, and rerun every affected gate.

The department passes only when casting exactly covers every speaker, the canonical
dubbing script covers and conforms every current Segment/cue, each speaker has one
distinct reviewed Voice ID and valid reference WAV, all current Segment records are `GENERATED`, all
`video.mp4` and embedding records exist, every acoustic identity gate allows
downstream review, and the project voice-continuity gate passes.

## Stop conditions

Stop when a picture lacks complete picture-review `NO_ISSUES`, the dubbing script
is missing/stale/fails audit, voice casting, Storyboard meaning/reference text, or
speaker authority is ambiguous, the actual action cannot carry the required story
meaning naturally even after faithful line adaptation, the required voice-catalog
record or reference WAV is
missing or stale, a non-narration source lacks usable native audio or mouth
performance, narration unexpectedly contains Seedance audio, or the voice
identity/accent cannot pass without changing story authority. Route picture defects
to `virtual-production`, dialogue/story authority defects to the owning upstream
department, and every voice/sound-only defect back to this department.
