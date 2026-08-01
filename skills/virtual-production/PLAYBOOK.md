# Virtual Production

Read the repository [Arabic Short Drama Production Standard](../../references/arabic-short-drama-production-standard.md), the [Storyboard Contract](../previsualize-cinematography/references/storyboard-contract.md), the generation-time [Seedance 2.0 Prompt Authoring Contract](references/seedance-2-prompt-authoring-contract.md), [Engineered Prompt Guidance](references/natural-language-seedance-prompt.md), [Seedance Prompting Contract](references/seedance-2-prompt-guide-contract.md), and the department's separate internal [Prompt Audit Contract](references/seedance-2-prompt-audit-contract.md).

This department owns `workflow.py` and `scripts/generation/seedance.py`. It
delivers immutable generated picture sources and never generates, mixes, reviews,
or accepts final narration/dialogue. Post-picture speech belongs only to
`skills/dubbing/`.

## Authority

Compile each approved `Generation Segment` in:

```text
TASK_DIR/previsualize-cinematography/storyboard.md
```

to exactly one model-facing file:

```text
TASK_DIR/.pending/virtual-production/seedance-segment-scripts/segment-NNN.md
```

Do not create a companion creative JSON file. Provider requests, attempt records,
hashes, QC manifests, and delivery manifests may be JSON because they record
runtime facts rather than story meaning.

## Prompt compilation

Apply the Prompt Authoring Contract before and during composition. First resolve
the operation, map atomic references, and confirm all eight core elements from
Storyboard authority. Missing or conflicting information returns upstream; do
not draft around it or silently fill it.

The Segment Prompt is the complete instruction Seedance sees. Its entire
model-facing instruction prose must be English. Arabic is permitted only for
exact authored speech inside literal `{...}` braces. It must:

- use the ordered sections `Global Setup and Reference Map:`, exact per-Shot
  blocks, and `Quality and Constraints:`;
- declare every Storyboard reference token before first use and give each token one
  readable responsibility; write `@ImageN (readable subject)` or
  `@VideoN (readable subject)` and follow every later token use immediately with
  a readable noun in parentheses;
- reproduce the Storyboard operation, ordered internal shots, framing, action,
  blocking, gaze, light, narration-mode speech/mouth behavior, and landing state;
- before Shot 1, compile the Storyboard direction faithfully under the exact
  English labels `Visible Character Economy:`,
  `Eyeline Axis and Screen Direction:`, and
  `Close-up-led Coverage:`; keep the actual frame to the fewest story-active
  subjects and preserve A/B screen sides, opposed looks, axis line, and camera
  side;
- begin each beat `Shot N: <Storyboard-authorized English shot size>.`;
  ECU/CU/MCU must dominate,
  and any MWS/WS/EWS beat must repeat the literal
  `position-change exception:` with its start mark, path, landing mark, changed
  relation, and tight return;
- state exactly one `Dominant Camera Behavior:`, `Character Presence:`,
  `Subject and Action:`, `Setting and Environment:`, and `Lighting and Tone:`
  field in every Shot; copy the compiler-generated `Character Presence` value
  exactly so pre-entry absence, entrance/re-entry/reveal, continued occupancy,
  concealment, and exit cannot be weakened;
  select only one dominant camera family;
- name the exact speaker for each line and put the exact Arabic words once in
  `{braces}`; in `narration`, forbid all Seedance audio, reserve the invisible
  narrator's line for later ElevenLabs delivery, and keep every visible mouth
  closed; in `non_narration`, require an on-camera story-character speaker's
  disposable guide performance to drive authored mouth motion and forbid
  narrator/voiceover cues; remove every generated voice after generation;
- state whether the speaker is the absent external narrator in `narration` or a
  visible story character articulating dialogue in `non_narration`;
- carry the Storyboard transition trigger: phrase or breath boundary, listener
  reaction, mouth behavior, J-cut/L-cut or visual handoff, voice continuity, and
  later ElevenLabs dubbing bridge;
- in `narration`, keep the external narrator absent and bind no positive narrator
  image/video; in `non_narration`, include no narrator or storytelling transition;
- preserve exact 16:9 composition and use the exact mode-selected audio directive:
  - `narration`:
    `Seedance audio: disabled; generate visuals only with no audio track, speech, ambience, sound effects, or music; add the exact Arabic external voiceover later from ElevenLabs while every visible character keeps a closed mouth; no captions or subtitles.`
  - `non_narration`:
    `Seedance audio: generate the complete original ambience and action track, and make each visible speaking character articulate only the exact Arabic dialogue inside braces as a lip-motion guide; after generation, remove all character voices and replace them with the exact Arabic dialogue from ElevenLabs; no music, captions, or subtitles.`;
- state the screenplay's exact approved Visual Style; resolution is supplied as
  the selected provider parameter and defaults to 1080p only when not overridden;
- forbid generated captions, paraphrased speech, duplicate characters, identity
  drift, decorative bystanders, unauthorized full-cast composition, reversed or
  ambiguous eyelines, unmotivated widening, unexplained
  appearance/disappearance, logos, and watermarks.
- finish with the exact quality and anti-distortion fallback owned by
  the internal Prompt Audit Contract.
- contain no Arabic or Chinese instruction prose outside exact Arabic dialogue
  braces; headings, camera terms, character/location names, visual style,
  product names, and negative constraints remain English.

Use natural event order, not provider-facing second ranges. Internal timing remains
derived from the Storyboard for subtitle and edit math.

## Validate and execute

Author every Segment Prompt before opening the human loop. Then validate the
complete Prompt set:

```bash
./scripts/repo.py run skills/virtual-production/scripts/validate_segment_scripts.py validate \
  --task-dir TASK_DIR
```

Require `first_full_prompt_gate=PASS` and the full Segment-Prompt
`speech_rate_gate.status=PASS`. Then Codex must independently read the unchanged
Storyboard, Prompt, authoring contract, and audit contract. Python may bind hashes
and validate the record shape, but it must not infer or auto-fill any semantic
PASS. Record every explicit judgment for one Segment at a time before human
confirmation:

```bash
./scripts/repo.py run \
  skills/virtual-production/scripts/audit_segment_prompts.py \
  --task-dir TASK_DIR \
  --segment segment-NNN \
  --review-summary "concise independent review result" \
  --check three_section_structure=PASS \
  ...one --check NAME=PASS|FAIL for every required check reported by the work order
```

If any check fails, revise the owning Prompt or return missing authority upstream,
then perform a fresh complete review. Require a fresh
`seedance-prompt-internal-audit` PASS record for every Segment. Partial validation,
an auto-generated verdict, or a missing/stale audit never opens generation.

Preflight one Segment:

```bash
./scripts/repo.py run skills/virtual-production/scripts/preflight_segment.py \
  --task-dir TASK_DIR \
  --segment-script TASK_DIR/.pending/virtual-production/seedance-segment-scripts/segment-NNN.md
```

Preflight first reruns the asset department's visual-only production-design gate.
It blocks a Seedance request for missing or stale character, role-group, Location,
prop, costume, or appearance-state images. Voice casting and Voice ID validation do
not run here: after the complete picture set passes review, the dubbing department
creates and validates those authorities before any final speech is generated.

Only after that first full gate passes, begin the human-in-the-loop phase and
generate after the human approves that exact Segment Prompt:

```bash
./scripts/repo.py run skills/virtual-production/scripts/generate_segment_videos.py \
  --task-dir TASK_DIR --segments segment-NNN
```

Generate one Segment per approval. Require the audited mode-selected directive.
For `narration`, submit `generate_audio=false`, require a video-only Seedance
source, and reject any returned Seedance audio stream. For `non_narration`, submit
`generate_audio=true` and require the native audio stream.
retain the untouched provider result as `seedance-source.mp4` in the published
Segment directory,
and publish `PICTURE_GENERATED` as soon as that source plus its provider last
frame pass technical probing. Generate every current Storyboard Segment before
the formal picture-review stage opens. The source, last frame, and technical
record are the complete handoff; do not create `video.mp4`, an Arabic embedding
record, voice gate, narration, dialogue replacement, or final mix here.

After all sources exist, `video-review` watches every complete immutable picture
and last frame. Only when the entire set receives picture `NO_ISSUES` may the
separate `dubbing` department inspect the complete Storyboard, actual video
execution, and production records and build final Arabic speech. An audio-only
failure never causes this department to resubmit Seedance.

## Stop conditions

Stop and return upstream when Storyboard and screenplay disagree, reference media
cannot represent the required visible cast, a narrator transition lacks a concrete
performance bridge, exact speech cannot fit naturally, the prompt would need to
invent story information, the eyeline axis or position-change exception is
ambiguous, close-up dominance would be lost, or a generated source fails technical
picture probing. Picture-semantic defects discovered after the complete set exists
return here from `picture-review`; sound defects never do.
