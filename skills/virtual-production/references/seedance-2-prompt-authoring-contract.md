# Seedance 2.0 Prompt Authoring Contract

## Work order contract

- **Role:** Seedance Segment Prompt author.
- **Decision:** translate one approved Storyboard Generation Segment into its
  complete provider-facing semantic Prompt.
- **Authoritative inputs:** unchanged Storyboard Segment, its deterministic
  per-Shot visual-role compilation, current resolved reference bindings, project
  settings, and this authoring contract.
- **Output:** one `segment-NNN.md` file only.
- **Non-goals:** do not audit the Prompt, repair upstream authority, call
  Seedance, approve a retry, or create a companion creative representation.
- **Completion gate:** the full deterministic Prompt validation can pass and the
  unchanged file is ready for a separate independent audit.

## Authoring scope

Apply the supplied Seedance 2.0 prompt-optimizer principles while authoring, not
only after the Prompt exists. This contract governs every
`segment-NNN.md` written by `virtual-production`. The approved Storyboard remains
the sole creative authority.

## Authoring sequence

### 1. Resolve intent before writing

Select exactly one authored operation:

- `multimodal_reference`: create a clip from approved image/video references;
- `video_extension`: continue the approved predecessor;
- `text_to_video`: create an intentionally reference-free clip.

Classify the Segment's dynamics from its Storyboard Shots. Preserve detailed
performance for static/emotional beats and the full authored action for dynamic
beats. Do not invent a camera move or suppress authored movement.

The upstream Storyboard replaces heuristic user questioning. If a subject,
action, environment, light, camera, style, quality requirement, constraint,
reference role, or left/right mapping is missing or contradictory, stop and
return the issue upstream. Never guess or silently modify it.

### 2. Map provider assets before prose

Read the Storyboard Reference Plan in provider-token order.

- Keep each assigned `@ImageN` or `@VideoN` token stable.
- Declare it before Shot 1 as `@ImageN (readable subject)` or
  `@VideoN (readable subject)`.
- Give it one readable job and one forbidden-inheritance rule.
- Follow every later occurrence immediately with a noun in parentheses.
- Never expose an internal `asset-...` identifier.
- Never bind reference audio in this Arabic branch.
- Return long images, contact sheets, or nine-grid composites to production
  design for splitting into atomic approved references.
- If left/right, first/last-frame, or subject identity is ambiguous, stop
  upstream; do not infer the mapping.

### 3. Complete the eight-element self-check

Before drafting, confirm all eight elements have Storyboard authority:

1. precise subject;
2. detailed action and expression;
3. setting, environment, space, and blocking;
4. lighting, color, and emotional tone;
5. one dominant camera behavior per Shot;
6. exact approved visual style;
7. image-quality requirement;
8. exclusions and anti-distortion fallback.

The production doctrine adds visible-character economy, eyeline axis/screen
direction, close-up dominance, mode-appropriate Arabic speech/mouth behavior, one explicit
Seedance audio mode, mandatory post-generation speech replacement when native
audio is enabled, and the landing/edit state.

### 4. Write the engineered Prompt

Use this exact English order. All model-facing instructions, headings, readable
reference nouns, names, camera terms, style terms, and prohibitions must be
English. Arabic is permitted only as exact spoken authority inside literal
`{...}` dialogue braces:

```text
Global Setup and Reference Map:
<operation, format, style, references, population, continuity, axis, framing,
audio ownership>

Shot 1: <Storyboard-authorized English shot size>.
Dominant Camera Behavior: <one family>
Storyboard Transition and Camera Authority: <exact authored meaning in English>
Character Presence: <model-authored occupancy direction from the Storyboard state plan>
Subject and Action: <visible action and expression>
Setting and Environment: <space, blocking, and gaze>
Persistent Anchors: <facts that must remain unchanged>
Lighting and Tone: <light, color, and mood>
Landing and Edit: <final state and edit point>
<mode-appropriate speech and mouth behavior, selected audio mode, reaction, landing>

...

Quality and Constraints:
<exact quality and anti-distortion directive plus project prohibitions>
```

Each Storyboard Shot is one time slice. Use natural event order and relative
pacing rather than provider-facing seconds. A Shot's dominant-camera line selects
exactly one family: locked/static, pan, tilt, dolly/push/pull,
track/truck/follow, pedestal, arc/orbit, crane/jib, or zoom. Cut and dissolve
instructions are edit transitions, not additional camera families.

Translate each Shot's authored Transition and Camera, Subject Action and Expression,
Space/Blocking/Gaze, Persistent Anchors, Lighting and Color, and Landing and Edit
authority into that Shot block without omission or semantic replacement. Add
model-readable connecting prose only when it does not change those facts.

For every `Character Presence:` line, preserve three distinct layers from the
Storyboard and deterministic visual-role compilation:

1. story-space presence and lifecycle state;
2. the required visible primary performer(s) for this Shot; and
3. any optional non-performing spatial-continuity allowance.

Never translate `must_remain_present` as “clearly/fully visible in this Shot”
unless this Shot is explicitly in `Required Visible Shots`. A permitted passive
partial foreground fragment must name the exact edge/fragment and forbid face,
gaze, new action, reaction, or competing performance. It is permission, not a
requirement, so a Prompt may keep that role completely outside crop. Do not use a
passive fragment to satisfy a required-visible role or count it as another
story-active reaction subject.

No Python compiler writes or judges this prose. Python preserves exact tokens,
dialogue, hashes, and execution facts; the separate model audit judges whether
the complete Prompt is faithful and operationally clear.

For video extension, state that `@VideoN (readable predecessor)` extends smoothly
forward and define only the authored continuity. For first/last-frame control,
state the approved token's role in the global section. Do not introduce editing
instructions unsupported by the selected operation.

### 5. Close with the mandatory fallback

Include this exact directive:

```text
High-detail cinematic clarity; stable character identity, face, clothing, and anatomy; readable facial features; no facial popping, extra limbs, object penetration, accidental cropping, distortion, logos, or watermarks.
```

Do not claim 4K when the verified provider parameter selects another resolution.
Also preserve all project exclusions: no duplicate or extra characters,
identity/style/costume drift, ambiguous eyelines, unauthorized widening,
captions, visible text, or music.

## Audio ownership and exact Arabic speech

In `narration`, use picture-only mode with `generate_audio=false`; Seedance must
produce no speech, ambience, effects, music, or other audio, the invisible
narrator's line is reserved for later ElevenLabs delivery, and visible characters
must not lip-sync or articulate speech to it. Natural silent facial expression
and non-speech mouth or beak movement remain allowed. In `non_narration`, use speech-replacement mode
with `generate_audio=true`; the visible story-character speaker performs dialogue
with authored mouth motion, while narrator, voiceover, and storytelling cues are
forbidden. After all pictures pass complete picture review, dubbing removes every
generated voice, preserves the original Seedance
audio unchanged outside the cut, hard-mutes the complete mixed Seedance track
inside the cut, and inserts exact ElevenLabs Arabic. ElevenLabs generates speech
only; it never generates
ambience, action sound, Foley, animal sounds, or music. That replacement procedure
applies only to `non_narration`; `narration` mixes ElevenLabs over digital silence.
Off-camera speech drives no visible mouth, and pure narration never drives any
visible mouth. Music remains forbidden.

Write every instruction in English. Keep only the exact authored Arabic spoken
line inside `{...}`. Arabic outside those braces, Chinese text, bilingual
directions, and transliterated instruction prose all fail before provider
submission.

## Completion gate

Run the complete virtual-production Prompt validation. Then hand the unchanged
Prompt to the department's separate internal audit. Do not revise it between
audit, human confirmation, and provider request construction.

The source optimizer's three user-facing modules map into this repository as
follows:

- **Optimized prompt** becomes the sole model-facing `segment-NNN.md`.
- **Optimization** becomes validator/audit failure output only; do not persist a
  second creative analysis file.
- **Relevant principles** live in this authoring contract and the audit contract;
  do not duplicate them per task.
