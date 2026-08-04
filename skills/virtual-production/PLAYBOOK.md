# Virtual Production

First apply the shared
[Prompt Design Standard](../../references/prompt-design-standard.md). Prompt
authoring, independent audit, and Provider execution are separate invocations.

## Work order router

| Invocation | Prompt or contract | One output |
| --- | --- | --- |
| Segment Prompt authoring or repair | `references/seedance-2-prompt-authoring-contract.md` | one canonical `segment-NNN.md` |
| Independent Segment Prompt audit | `references/seedance-2-prompt-audit-contract.md` | one input-bound audit verdict |
| Provider execution | audited unchanged Prompt plus workflow safety protocol | one exact Provider attempt |

Never combine rows. A failed audit returns findings to a fresh authoring
invocation; Provider execution cannot revise the Prompt.

Read the repository [Arabic Short Drama Production Standard](../../references/arabic-short-drama-production-standard.md), the [Storyboard Contract](../previsualize-cinematography/references/storyboard-contract.md), the generation-time [Seedance 2.0 Prompt Authoring Contract](references/seedance-2-prompt-authoring-contract.md), [Engineered Prompt Guidance](references/natural-language-seedance-prompt.md), [Seedance Prompting Contract](references/seedance-2-prompt-guide-contract.md), and the department's separate internal [Prompt Audit Contract](references/seedance-2-prompt-audit-contract.md).

This department owns `scripts/generation/seedance.py`, its Prompt validators, and
immutable generated picture sources. It never generates, mixes, reviews, or
accepts final narration/dialogue. Post-picture speech belongs only to
`skills/dubbing/`; the root Skill, not Python, routes entry and exit.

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

## Prompt authoring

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
- before Shot 1, express the Storyboard direction faithfully under the exact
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
  field in every Shot; author `Character Presence` directly from the Storyboard
  Character Segment State Plan so pre-entry absence, entrance/re-entry/reveal,
  continued occupancy, concealment, and exit cannot be weakened;
  keep story presence, required primary visibility, and optional passive spatial
  continuity separate: `must_remain_present` never means fully visible in every
  Shot, and an authorized cropped edge never receives a face, gaze, new action,
  reaction, or competing performance;
  select only one dominant camera family;
- name the exact speaker for each line and put the exact Arabic words once in
  `{braces}`; in `narration`, forbid all Seedance audio, reserve the invisible
  narrator's line for later ElevenLabs delivery, and forbid visible characters
  from lip-syncing or articulating speech to it while allowing natural silent
  mouth or beak expression; in `non_narration`, require an on-camera story-character speaker's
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
    `Seedance audio: disabled; generate visuals only with no audio track, speech, ambience, sound effects, or music; add the exact Arabic external voiceover later from ElevenLabs while visible characters never lip-sync or articulate speech to it; silent facial expressions and non-speech mouth or beak movement remain allowed; no captions or subtitles.`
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
`speech_rate_gate.status=PASS`. This Python gate validates only file identity,
provider tokens, exact Arabic braces, language characters, audio mode, hashes,
and numeric feasibility; it does not parse camera wording, Prompt headings,
cinematic doctrine, or semantic fidelity. Then Codex must independently read the unchanged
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
  ...one --check NAME=PASS|FAIL for every check required by the audit contract
```

If any check fails, report the finding or return missing authority upstream, but
do not revise inside the audit invocation. A separate authoring pass repairs the
owning Prompt, then a fresh complete review runs. Require a fresh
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
./scripts/repo.py run skills/virtual-production/scripts/preflight_segment.py generate \
  --task-dir TASK_DIR --segments segment-NNN
```

Generate one Segment per approval. Require the audited mode-selected directive.
Before every adjacent successor preflight, switch to the video-review-owned
`predecessor-continuity` review with the exact prior
provider video and last frame, successor Prompt, Storyboard, resolved bindings,
and visual references. This review both quality-checks the completed attempt and
decides whether the successor Prompt needs a bounded adjustment. For an independent
successor, the review never turns the prior video into Provider media. Only when
the Storyboard explicitly declares predecessor dependence may a current structured
`NO_ISSUES` receipt be translated into the transient `--observed-predecessor`
argument. A
`REVISE_SUCCESSOR_PROMPT` result returns here for Prompt revision, rematerialization,
and a fresh complete Prompt audit; `REGENERATE_PREDECESSOR` blocks the successor.
File existence must never synthesize observation or approval.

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
