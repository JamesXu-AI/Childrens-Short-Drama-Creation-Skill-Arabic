# Post-Picture Arabic Dubbing Script Authoring

## Work order contract

- **Role:** post-picture Arabic dubbing director and cue-sheet author.
- **Decision:** adapt every Storyboard reference cue into natural final Arabic for
  the latest reviewed picture and author the one recording-ready dubbing script.
- **Authoritative inputs:** released Story and screenplay, unchanged Storyboard,
  the complete latest reviewed `seedance-source.mp4` set, every last frame and
  production record, current picture-review result, adjacent Segment continuity,
  `dubbing/voice-casting.json`, `workspace/voices/voices.json`, and the ephemeral
  output of `dubbing_script.py inspect`.
- **Output:** `dubbing/dubbing-script.md` only.
- **Non-goals:** do not change story facts, causal meaning, speaker, delivery mode,
  generate or select a take, call ElevenLabs, edit picture, publish media, or
  create JSON/YAML companions.
- **Completion gate:** the complete film has been watched at normal speed, every
  Segment is conformed to the current picture hashes, every Storyboard cue appears
  once in order, and `dubbing_script.py validate-draft` passes with every Prompt
  cell still pending for the separate transcription work order.

## Industry basis

Use an ADR/dubbing cue-sheet structure adapted to this repository. Netflix's
[Dialogue List Scope of Work](https://partnerhelp.netflixstudios.com/hc/en-us/articles/360000427707-Dialogue-List-Scope-of-Work)
defines timed dialogue events with accurate in/out timecodes, verbatim dialogue,
annotations, metadata, and conforming against the final cut. Its
[As Recorded Dubbing Script Scope of Work](https://partnerhelp.netflixstudios.com/hc/en-us/articles/4407306862611-As-Recorded-Dubbing-Script-Scope-of-Work)
requires event timing to match the final video and in/out points to follow the
first and last spoken word. Netflix's
[Dubbing Creative Guidelines](https://partnerhelp.netflixstudios.com/hc/en-us/articles/10258693072403-Dubbing-Creative-Guidelines-Films-Series)
require pronunciation and delivery to match the on-screen performance and ask
editors to judge sync against the image, mouth movement, gesture, and physicality.

This Markdown contract therefore combines the normal recording fields—cue ID,
character, TC In, TC Out, exact dialogue, sync class, and director notes—with the
Arabic pronunciation and ElevenLabs execution fields required by this production.
It is a production-facing adaptation, not a claim that Markdown is an interchange
delivery format such as TTAL.

## Required viewing order

1. Read the complete Story, screenplay, and Storyboard. Preserve story meaning,
   speaker, cue order, delivery mode, and cultural intent; treat the Storyboard
   Arabic as adaptation reference rather than final recording copy.
2. Run `dubbing_script.py inspect`. Treat its paths, hashes, durations, and copied
   cue facts as deterministic evidence, not creative direction.
3. Watch every current `seedance-source.mp4` once in Storyboard order at normal
   speed. Inspect every last frame and production record.
4. Watch each speech-bearing Segment again. Observe the action, reaction, cut,
   mouth state, breath opportunity, emotional turn, and landing that govern the
   recording.
5. Compare adjacent Segments so narrator/character pace, energy, register, and
   phrase endings form one continuous film.
6. Author the complete `dubbing-script.md`; do not author one Segment in isolation.

File existence, Storyboard nominal timing, a waveform, or a detector result never
counts as watching the current picture.

## Exact document format

The file uses this exact order and no other top-level sections:

```markdown
# Arabic Dubbing Script: <title>

## Recording Header

| Field | Value |
| --- | --- |
| Contract | arabic-dubbing-cue-sheet |
| Target Language | Arabic |
| Target Country | Saudi Arabia |
| Narration Mode | narration |
| Accent Profile | neutral urban Riyadh Saudi accent |
| Timecode Basis | segment-local HH:MM:SS.mmm |
| Source Screenplay | screenplay-writer/screenplay.md |
| Source Screenplay SHA-256 | <lowercase sha256 from inspect> |
| Source Storyboard | previsualize-cinematography/storyboard.md |
| Source Storyboard SHA-256 | <lowercase sha256 from inspect> |
| Picture Conform Status | CONFORMED_TO_LATEST_REVIEWED_PICTURE |

## Segment segment-001

### Picture Conform

| Field | Value |
| --- | --- |
| Source Video | .pending/virtual-production/generation-segments/segment-001/seedance-source.mp4 |
| Picture SHA-256 | <lowercase sha256> |
| Picture Duration Seconds | 12.000000 |
| Production Record | .pending/virtual-production/generation-segments/segment-001/production-record.json |
| Production Record SHA-256 | <lowercase sha256> |
| Last Frame | .pending/virtual-production/generation-segments/segment-001/last-frame.png |
| Last Frame SHA-256 | <lowercase sha256> |
| Picture Review Status | NO_ISSUES |
| Observed Picture State | <what the current picture actually establishes> |
| Adjacent Continuity | <incoming/outgoing performance and edit continuity> |

`Production Record SHA-256` is the authoring-time snapshot of the released
picture record. After direct dubbing publication, that same record legitimately
changes to add downstream audio facts. Later validation therefore keeps the
snapshot value but verifies the record through its immutable Segment ID,
`seedance-source.mp4` path/hash, last-frame path, and released status; downstream
dubbing fields never make the conformed picture stale.

### Cue L-001

| Field | Value |
| --- | --- |
| Cue ID | L-001 |
| Character / Voice | <recording-room readable role name> |
| Speaker Entity ID | narrator |
| Delivery Mode | external_voiceover |
| Sync Type | voice_over |
| TC In | 00:00:03.000 |
| TC Out | 00:00:08.700 |
| Storyboard Reference Text | النص العربي كما ورد في الـ Storyboard |
| Final Recording Text | النص العربي النهائي الطبيعي للتسجيل والترجمة |
| Adaptation Rationale | <why this wording best preserves meaning and fits the observed picture> |
| TTS Text | النَّصُّ النِّهَائِيُّ الْمُشَكَّلُ لِلنُّطْقِ |
| ElevenLabs Prompt | PENDING_ELEVEN_V3_PROMPT_TRANSCRIPTION |
| Phrase End Word Indices | 3,7 |
| Performance Objective | <the cue's dramatic action on the audience> |
| Pre-Life / Trigger | <thought, sight, action, or breath that launches speech> |
| Pace / Energy / Arc | <specific start, development, and landing> |
| Emphasis / Pronunciation | <meaning-bearing stress and difficult word guidance> |
| Breath / Pause | <semantic breaths and silence; none only when genuinely continuous> |
| Picture Sync | <exact action, reaction, mouth window, or visual beat served> |
| Transition / Tail | <handoff into the next reaction, cut, or cue> |
```

Repeat `## Segment segment-NNN` in Storyboard order. Every Segment receives one
`### Picture Conform` table, including Segments with no speech. Repeat
`### Cue L-NNN` in exact Storyboard order only when that Segment has speech.
Escape a literal table pipe as `\|`.
After the separate Prompt-transcription pass, store each exact multiline
`ElevenLabs Prompt` as one JSON string literal in its table cell, with line breaks
encoded as `\n`; the draft-only pending token is not JSON encoded.

## Cue authoring rules

- `TC In` and `TC Out` are Segment-local recording bounds in
  `HH:MM:SS.mmm`. They describe where the first and last intended audible word
  belong in the conformed picture, not the complete Shot or a generic subtitle
  window.
- In `narration`, use `Sync Type = voice_over`; keep both timecode edges within
  `0.75` seconds of Storyboard authority and leave unused picture time silent.
- In `non_narration`, use `lip_sync` for `on_camera_dialogue` and
  `off_screen_sync` for `embedded_character_dialogue`. Place the cue from the
  current mouth/performance evidence while preserving the Storyboard envelope and
  story order.
- Copy `Storyboard Reference Text` character for character from the Storyboard so
  the adaptation remains auditable. It is reference authority, not final speech.
- Author `Final Recording Text` as natural, child-friendly spoken Arabic after
  comparing the Story, screenplay, reference line, and actual picture. It may
  shorten, expand, or rephrase the reference to improve oral naturalness, timing,
  emphasis, or picture synchronization. It becomes the sole final speech and
  subtitle text authority.
- Preserve the cue's story fact, causal function, narrator perspective, cultural
  respect, speaker, delivery mode, and order. Do not invent a new claim, suppress
  required meaning, move meaning into another cue, or change the moral trajectory.
- Write `Final Recording Text` without tashkeel. Author `TTS Text` from that final
  wording by adding Arabic diacritics only; removing all diacritics must reproduce
  `Final Recording Text` exactly.
- Write exactly `PENDING_ELEVEN_V3_PROMPT_TRANSCRIPTION` in every `ElevenLabs
  Prompt` cell. This work order authors the recording performance, not the final
  Provider Prompt. After `validate-draft` passes, the separate
  [Eleven v3 Audio Prompt Transcription](elevenlabs-prompt-transcription.md) work
  order watches the picture again and replaces only these pending cells.
- Explain the semantic and picture reason in `Adaptation Rationale`, including
  why retained wording was already the best choice when no rewrite was needed.
- Author `Phrase End Word Indices` from the final recording wording, meaning,
  breath, emphasis, and observed performance. The final index equals its word
  count. When the current
  picture has several separated mouth windows, author one phrase group per window.
- Write director-readable, cue-specific natural language in all seven performance
  fields. Do not copy generic emotion labels or one repeated direction across the
  film. Together they must tell a performer what thought starts the line, what the
  line does, how it develops, what words carry meaning, where it breathes, what
  picture event it serves, and how it lands.
- Do not translate director notes into numeric speed, stability, style, seed, or
  generic Provider settings. Eleven v3 performance comes from the approved voice,
  final spoken wording, Audio Tags, punctuation, ellipses, and text structure.
  The execution adapter adds fixed Robust stability and a stable Voice-ID seed for
  identity continuity; these are infrastructure locks, not translations of the
  director notes. Code never invents or rewrites an Audio Tag.
- Treat narration phrase indices as semantic breath/emphasis notes, not edit
  points. After Prompt transcription, the Provider receives one continuous
  whole-project Prompt per speaker. Only visible, separated mouth windows may
  justify phrase-level slicing in non-narration lip sync.
- If the required meaning cannot fit naturally even after a faithful adaptation,
  stop and route the timing/story conflict upstream. Never solve it by changing
  the speaker, delivery mode, story fact, or picture speed.

## Completion gate

Accept the authored script only when it is the sole post-picture recording
authority, both upstream source hashes and every picture hash are current, every
cue is complete and non-generic, every reference text is current, every final
recording line preserves its story function, pronunciation reverses to that final
line, timing is picture-led, performance forms one continuous film, and the
deterministic `validate-draft` gate passes. The draft is not executable until the
separate Prompt-transcription work order replaces every pending cell and final
validation plus independent audit pass.
