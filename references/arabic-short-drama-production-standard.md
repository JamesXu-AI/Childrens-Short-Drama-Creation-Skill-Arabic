# Arabic Short Drama Production Standard

## Mission

Create 16:9 narrated dramatic shorts and fables from one user-supplied `story.md`.
The default `narration` mode uses one invisible external narrator and silent
story characters. Explicit opt-in `non_narration` mode may use a framing
conversation and character dialogue but has no narrator or storyteller.
Preserve the supplied premise,
relationships, causal turns, climax, consequence, and ending unless the user asks
for a rewrite.

The user supplies the Story. Persist the Story and its fixed production
requirements in `story.md`; the agent, not the user, maintains the required
Markdown structure. Do not create separate task metadata.

## Creative authority

Creative authority exists only in:

```text
story.md
-> screenplay-writer/screenplay.md
-> direct-production-design/production-design-plan.json
   + workspace/assets/assets.json
-> previsualize-cinematography/storyboard.md
-> .pending/virtual-production/seedance-segment-scripts/segment-NNN.md
-> video-review approved picture set
-> dubbing/voice-casting.json
   + workspace/voices/voices.json
-> dubbing/dubbing-script.md
```

Do not create a task JSON, narration JSON, a second dubbing script or voice plan,
screenplay companion, Storyboard companion, translation trace, prompt manifest,
or private creative plan.
The production-design plan owns authored reusable asset design; the asset catalog
publishes that design with reusable lookup and observed provider facts. Other
runtime JSON may store only provider attempts, generated-media records, technical
QC, and final delivery facts. Runtime data never adds or changes story,
performance, speech, camera, or continuity authority.

## Project format

- Required aspect ratio: `16:9`.
- `story.md` contains the required `Visual Style`; write
  `3D Healing Animation` when the user does not choose one.
- `story.md` contains the required delivery `Resolution`; write `1080p` when the
  user does not choose one. Supported choices are `480p`, `720p`, `1080p`, and
  `4k`.
- `story.md` contains the required `Narration Mode`; write `narration` unless
  the user explicitly requests speaking characters. The only other value is the
  opt-in `non_narration` mode.
- Target language is fixed to `Arabic`; every spoken authority line uses Arabic
  script without Latin-letter dialogue.
- `story.md` contains `Target Country = Saudi Arabia`; dubbing voice records use one neutral
  urban Riyadh Saudi accent while dialogue wording remains authored MSA.
- In `narration`, every Segment Prompt uses `disabled_for_narration` and
  `generate_audio=false`; Seedance supplies picture only, any returned Seedance
  audio stream is forbidden, visible characters never lip-sync or articulate
  speech to the narrator, and exact ElevenLabs narration is added over digital
  silence. Silent smiles, surprise, breathing, crying, and other non-speech
  mouth or beak expression remain allowed when they are not synchronized to the
  narrator's syllables. In `non_narration`, use
  `original_audio_dialogue_replacement` and `generate_audio=true` so Seedance
  supplies picture, mouth performance, disposable guide speech, ambience, and
  action sound.
- Only after every current Segment picture exists and every complete picture has
  passed `video-review`, the separate `dubbing` department begins. For
  `non_narration`, it removes every Seedance generated-speech interval, preserves original
  Seedance audio unchanged outside those intervals, hard-mutes the complete
  mixed Seedance track inside each interval, and inserts the final ElevenLabs
  Arabic dialogue. Storyboard `exact_text` remains an immutable upstream reference;
  the post-picture dubbing model may faithfully adapt its wording for naturalness,
  picture timing, and synchronization while preserving story meaning, speaker,
  mode, and cue order. The canonical dubbing script owns the final recording text,
  and a separate Prompt-transcription work order converts the completed director
  intent into the exact provider-ready Audio-Tag Prompt. Its spoken Arabic strips
  back exactly to that final text. TTS is fixed to Eleven v3 and
  the neutral urban Riyadh Saudi voice profile.
  ElevenLabs never generates ambience, action sound, Foley, animal sounds, or
  music. For `narration`, dubbing skips Seedance speech detection and replacement
  and mixes only exact ElevenLabs narration over silence. Cue phrasing and timing
  come from the industry-style `dubbing/dubbing-script.md`, authored by the model
  after watching the complete Storyboard plus actual generated picture execution.
  Before direct Segment synthesis, every cue requires conformed TC In/Out,
  pronunciation, semantic phrases, director notes, and an independently authored
  Eleven v3 Prompt;
  dubbing never invents a new narrative claim or applies one generic performance
  setting to all Segments.
- The published Segment retains the untouched provider original as
  `seedance-source.mp4` beside the dubbed `video.mp4`; later audio, review, and
  finishing stages never overwrite or delete that original.
- Seedance reference audio and music remain disabled. Dubbing is a dedicated
  post-picture stage and never waits for the final-edit pass.
- Generated subtitles and on-screen transcription are forbidden. Captions belong
  to postproduction.
- Postproduction captions copy final text and cue order from the validated
  dubbing script; the Storyboard remains the upstream reference and speaker/order
  constraint,
  but derive their final appearance times from word-level alignment against the
  completed clean master's ElevenLabs-dubbed audio. Missing or low-coverage alignment blocks
  delivery; nominal Storyboard speech windows are never a release fallback.
- Total runtime must not exceed 240 seconds.

The Arabic branch rejects a missing or different target country and rejects a
missing, empty, or unsupported Production Requirements value. Defaults are
written into `story.md` when it is first created, never inferred later from
conversation.

## Project-wide visual doctrine

Apply this doctrine from screenplay through final review:

```text
few visible characters -> explicit eyeline axis -> close-up-led coverage ->
brief widening only for a story-required position change -> immediate return to
the tight dramatic subject
```

- Keep the visible composition economical. A Shot normally isolates one
  story-active character or a two-character speaker/listener relationship. Do not
  add decorative characters, gather the full cast, or keep every physically
  present role in frame merely to prove continuity. Cropped roles remain
  physically present and are carried by screen direction, gaze, foreground edge,
  off-screen sound, or a later reaction.
- Keep story-space presence, required primary visibility, and passive spatial
  continuity separate. A still-present non-primary role may remain fully off crop
  or, when explicitly authorized, contribute only a faceless, actionless cropped
  foreground edge. That edge is optional, does not become another performer, and
  never forces a wider frame.
- Before any interaction coverage, state the eyeline axis, each principal's
  screen side and look direction, and the camera side of the axis. Preserve those
  facts through singles, over-shoulders, reactions, and reverses. Cross the axis
  only through a visible neutral move or a motivated re-establishment.
- `extreme_close_up`, `close_up`, and `medium_close_up` are the baseline and must
  dominate the finished coverage. `medium` is secondary and exists only when a
  small shared action or two-person relation cannot read tighter.
- `medium_wide`, `wide`, and `extreme_wide` are exceptions. Use one only while the
  audience must see a story-required entrance, exit, crossing, approach, retreat,
  transfer between marks, or other consequential position change. Keep it to the
  shortest readable beat and return immediately to the decisive face, eyes,
  mouth, hand/paw, clue, or reaction.
- A new Scene, a new Segment, scenic atmosphere, scale, the existence of a
  Location, several characters being present, or a desire for “cinematic variety”
  never independently justifies widening.

## Four full release gates

1. After screenplay generation, validate the complete screenplay and every exact
   line against its owning Shot duration.
2. After Storyboard generation, validate the complete Storyboard, few-character
   composition, eyeline axes, close-up dominance, all position-change exceptions,
   and every exact line against its Segment-local speech window.
3. After all first-pass Segment Prompts are authored, validate the complete Prompt
   set, copied visual-doctrine declarations, exact per-Shot sizes, references,
   exact speech, and all speech windows again.
4. Within `virtual-production`, run the separate internal audit against every
   exact Prompt. Require the three-part structure, eight core elements, readable
   reference mapping, one dominant camera family per Shot,
   exact per-Shot character-presence locks, quality/anti-distortion fallback,
   Storyboard authority, English model-facing instructions, and Arabic audio
   ownership to PASS with current Prompt, Storyboard, and ruleset hashes.

The shared maximum is 4.0 CJK characters per second or 2.6 non-CJK words per
second, plus 0.25 seconds of line start/end allowance. Failure blocks downstream
work.

The Segment human-in-the-loop phase starts only after Gate 4 passes.

## Storytelling and speech

`narration` is the default and requires exactly one dedicated external
narrator. That narrator owns every spoken line, remains visually absent, and uses
`external_voiceover`; every story character is silent and performs no
narrator-synchronized or speech-like articulation. Natural silent facial
expression, including non-speech mouth or beak movement, remains allowed.
Dubbing casts and directs that narrator from the current Story and
validated screenplay: narrative perspective, tone, emotional arc, intended
audience, cultural context, and required delivery range determine gender, age,
register, timbre, pace, and emotional texture. No repository-wide narrator voice
profile supplies those choices. Explicit user voice direction takes priority;
only the neutral urban Riyadh Saudi accent remains fixed.

`non_narration` uses character dialogue only. It has no external narrator,
diegetic storyteller, participant narration, voiceover, or hybrid storytelling;
speakers use `Narration=dialogue_only` and on-camera character-dialogue modes.

Every spoken line must state in the screenplay:

1. speaker;
2. delivery mode;
3. visible or audible trigger;
4. natural speech transition;
5. delivery;
6. exact words.

Valid delivery modes are:

```text
on_camera_dialogue
external_voiceover
embedded_character_dialogue
```

`narration` permits only `external_voiceover`; `non_narration` permits only
`on_camera_dialogue` and `embedded_character_dialogue`.

Every speaker or delivery-mode change must be motivated by performance and edit.
Use a completed phrase, breath, listener reaction, action result, J-cut, L-cut, or
authored silence. Do not cut mid-word, overlap unrelated speech, or give narration
mouth movement to a visible character. Only a `non_narration` on-camera speaker
receives speaking mouth movement.

## Framing and embedded worlds

Treat framing and embedded worlds as separate location and population chains.
In `narration`, the same external voiceover may continue across a visual-world
cut but the narrator stays absent and receives no positive image/video reference.
In `non_narration`, no narrator voice crosses the cut; character dialogue remains
on camera.

## World and identity continuity

Production design owns reusable visual identities and dressed Location masters.
The screenplay and Storyboard own how those identities participate in the story.
Preserve each recurring character's source-authored visible form, face, scale, wardrobe,
accessories, and temporary state. Dubbing separately preserves the approved voice
identity from its own catalog. Preserve each Location's layout,
landmarks, fixed dressing, population, time, weather, light, and ambience.

No department or gate may infer body-part counts, proportions, or required
features from a character's species/name, or reject a stylized design for
biological or anatomical inaccuracy. Check only explicit upstream design
authority and directly visible generation defects such as unintended duplicates,
fused/detached forms, or an unreadable silhouette.

References are positive conditioning. Never bind a narrator image in `narration`;
resolve only its ElevenLabs voice from `workspace/voices/voices.json`. In
`non_narration`, bind each visible speaking character normally and create no
narrator binding.

## Department obligations

- `screenplay-writer` copies and enforces Narration Mode, then routes to one
  dedicated mode Prompt. In `narration`, the narration-first Prompt authors the
  exact narrator wording and complementary silent visual drama; a separate
  dramaturgy Prompt must approve story fidelity, causal information order,
  line/visual-beat function, Arabic oral naturalness, narrator perspective and
  arc, and nonredundant speakability before Storyboard release. In
  `non_narration`, a different Prompt authors story-character dialogue and
  forbids narrator authority. Both modes write only the canonical
  `screenplay.md`, which also owns delivery modes, natural speech transitions,
  framing/embedded-world separation, and state changes.
- `direct-production-design` supplies only reusable visual character, prop, costume,
  and Location assets without inventing narrative functions. It never authors a
  timbre, Voice ID, reference audio, or speech-generation setting.
- `previsualize-cinematography` turns the screenplay into one executable
  `storyboard.md`, including every speech handoff, mouth state, listener reaction,
  audio bridge, reference inclusion, and reference omission.
- `virtual-production` writes one self-contained English Seedance Prompt per
  Generation Segment directly from the Storyboard. All model-facing instruction
  prose is English; Arabic is allowed only for exact authored speech inside
  literal braces. The Prompt directs mode-appropriate Arabic speech performance, picture,
  transitions, and one explicit audio mode. In `narration`, every visible
  character remains non-speaking and performs no narrator-synchronized or
  speech-like articulation; natural silent mouth or beak expression remains
  allowed. Generated voices are disposable and forbidden in delivery. Its separate internal audit checks
  the compiled Prompt and emits the current technical PASS record required before
  human confirmation or provider submission; the audit never writes story
  content or silently repairs a failure.
- Virtual production publishes one immutable `PICTURE_GENERATED` source per
  Storyboard Segment and completes the full current picture set without producing
  final speech or a dubbed `video.mp4`.
- Before each dependent successor preflight, `video-review` watches the complete
  exact predecessor provider attempt and last frame, then reads the successor
  Prompt, Storyboard, resolved bindings, and visual references. Its input-bound
  structured result either releases that successor to preflight, returns its
  Prompt to virtual production for revision and fresh audit, or rejects the
  predecessor for a freshly authorized regeneration. File existence never
  constitutes observation.
- At the later full-picture checkpoint, `video-review` watches every complete
  immutable picture and last frame. It first judges the observed causal story,
  performance, spatial logic, rhythm, and seams as a finished viewing experience;
  only then does it use the Storyboard to verify immutable story functions,
  identity, required entrances/exits or other state changes, and downstream
  continuity. A coherent semantic equivalent passes even when its blocking,
  framing, timing, cut, or occupancy differs from the planned realization.
  The dubbing stage stays closed until the full current picture set receives
  picture `NO_ISSUES`.
- `dubbing` owns `dubbing/voice-casting.json`, the canonical
  `dubbing/dubbing-script.md`, `workspace/voices/voices.json`,
  reference WAVs, ElevenLabs adaptation, preview generation, listening-based timbre
  selection, and unique Voice IDs. It then reads the complete Storyboard, all actual
  videos, and all execution records; watches the latest reviewed picture set and
  authors the recording-ready dubbing script with exact cue IDs, conformed TC
  In/Out, speaker/sync class, immutable Storyboard reference text, model-authored
  final recording text plus its adaptation rationale, model-authored
  pronunciation-only Arabic, semantic phrase boundaries, performance direction,
  and the exact Eleven v3 Audio-Tag Prompt. Execution reads only that script and aligns the
  exact resulting speech to actual action, reaction, cut, breath, landing, or detected
  Seedance speech/mouth performance, records any
  deviation from the Storyboard timing for review, removes generated
  speech, preserves Seedance-native ambience and action sound outside the
  dialogue cuts, and leaves digital silence inside each cut before mixing the
  dialogue. ElevenLabs generates Arabic dialogue only and never non-dialogue
  audio. This stage emits the only audiovisually reviewable and acceptable
  Segment. It owns the voice-identity evidence gate and never changes picture.
  It directly publishes one Segment version, measures it against the approved
  voice reference, and requires a full normal-speed audio/AV review. There is no
  Segment candidate pool or manual take selection. Narration keeps native phrase pace inside
  its story window; it is never stretched merely to occupy the whole picture.
- `video-review` returns for a second, separate checkpoint after dubbing and
  reviews the completed picture/sound result. It rejects unnatural speech
  switches, voice drift, wrong mouth movement, unwanted storyteller appearances,
  missing reactions, crowded or full-cast staging, ambiguous/reversed eyelines,
  unearned wide coverage, or abrupt ambience changes.
- `finish-postproduction` starts only after complete audio/AV review and human
  Segment acceptance, assembles accepted ElevenLabs-dubbed Segments, executes
  authored J/L audio bridges and transitions, and builds exact captions.

## Release gates

Release a phase only when:

1. `story.md` passes its fixed input contract and the screenplay exactly matches
   its target country, resolution, visual style, and narration mode;
2. the screenplay and Storyboard both state `16:9`;
3. every Storyboard reference line has a delivery mode and natural transition,
   and every final spoken line is authored and validated in the dubbing script; in
   `narration`, every line belongs to the one invisible external narrator and
   no story character speaks;
4. narration mode has exactly one stable external voice and non-narration mode has
   no narrator/storyteller authority;
5. framing and embedded worlds have separate visual-population authority;
6. every Seedance Prompt uses English model-facing directions and contains the
   Storyboard's reference Arabic guide speech only inside braces, plus the exact speaker,
   visibility, audible disposable guide performance, listener mouth behavior,
   reaction, visual handoff, mandatory native-audio replacement directive, and
   exclusion instructions; every Shot reproduces its compiled character-presence
   lock exactly;
7. every interaction declares a stable eyeline axis, tight Shots dominate, and
   every wider Shot is the shortest readable coverage of a story-required
   position change;
8. every Segment has a current
   `seedance-prompt-internal-audit` PASS record matching its exact Prompt,
   Storyboard, and audit ruleset;
9. adjacent Segments preserve character, prop, environment, voice, and ambience
   state without replay or unexplained reset; and
10. the single dubbing script is conformed to every latest reviewed picture hash,
    passes deterministic validation and independent model audit, and every cue has
    complete TC, text, pronunciation, phrase, performance, sync, and bounded
    exact Eleven v3 Prompt before direct generation;
11. every directly published Segment has approved-reference acoustic eligibility
    evidence and records the minimal two-field request shape with zero automatic
    retries;
12. every ElevenLabs-dubbed Segment with speech has passed approved-reference
    acoustic voice-identity evidence and a structured normal-speed listening
    review for timbre, register, age, texture, accent, pace, energy, and forbidden
    voice effects before acceptance; and
13. generated video has been reviewed with sound before acceptance.
