# Post-Picture ElevenLabs Dubbing Contract

## Entry and ownership

The dubbing department starts only after every Storyboard Generation Segment has
an immutable `seedance-source.mp4`, technical `production-record.json`, and
`video-review` picture `NO_ISSUES`. It must inspect the complete Storyboard,
the actual generated pictures, and their execution records before selecting cue
placement, pace, phrasing, or reviewed timing overrides.

```text
Seedance narration -> picture only, no audio
Seedance non-narration -> picture, mouth performance, native ambience/action sound, disposable guide speech
ElevenLabs TTS -> exact Arabic narration/dialogue and approved voice only
Storyboard -> exact dialogue timing plus semantic ambience/action intent
```

ElevenLabs may not generate ambience, Foley, footsteps, impacts, animal sounds,
music, room tone, wind, or any other non-dialogue audio. The dubbing department
calls ElevenLabs voice-design/voice-creation APIs during voice casting and the
text-to-speech-with-timestamps API during Segment dubbing.

`narration` runs Seedance with `generate_audio=false`; any returned audio stream
fails the Segment. Exact ElevenLabs narration is mixed over digital silence, and
there is no ambience, Foley, action sound, animal sound, or music. `non_narration`
uses dialogue-replacement mode with `generate_audio=true`; Seedance owns native
ambience and action sound, and every generated character voice is disposable.
The Storyboard supplies hard speech bounds; detected Seedance speech is timing
evidence only for `non_narration`.

For each Segment, the Workflow first requires a complete, story-driven
window/speed/stability/style decision for every cue, then generates three fresh
takes. It measures all three against the approved voice reference before a
multimodal Codex work order watches and listens at normal speed. The work order
may select only an acoustically eligible take and must return a playback receipt;
it otherwise rejects the complete set. An unselected take may not update
`production-record.json`. If all three fail, retry only bounded speech parameters
from the same immutable picture; after three failed rounds, stop instead of
weakening exact-text, voice, or timing authority.

## Alignment method

```text
Narration: silent Seedance picture + Storyboard exact Arabic cue + start/end
    -> require reviewed story/picture performance settings for the cue
    -> require model-authored reversible pronunciation-only Arabic tts_text
    -> generate ElevenLabs Arabic narration
    -> place natural phrases inside the reviewed Storyboard-bounded window
       without stretching short narration to fill unused picture time
    -> mix over full-duration digital silence without changing picture

Non-narration: Seedance native audio + Storyboard exact Arabic cue + start/end
    -> require reviewed story/picture performance settings for the cue
    -> detect native character-speech intervals
    -> cut detected character-speech word intervals plus the final dialogue
       windows with bounded edge padding
    -> replace the complete mixed Seedance track with digital silence inside
       each removed interval
    -> verify the repaired Seedance-native background contains no speech
    -> require model-authored reversible pronunciation-only Arabic tts_text
    -> generate ElevenLabs Arabic dialogue with character timestamps
    -> derive word spans and bind model-authored semantic phrase boundaries
    -> apply uniform cue-local atempo in the detected mouth-performance window
    -> combine phrases into one voice bus, apply one gentle 2:1 compressor and
       normalize that voice bus to -20 LUFS, 11 LU LRA, and -3 dBFS true peak
    -> mix exact Arabic over the repaired Seedance-native track
    -> preserve the picture unchanged
```

No external ambience or sound-effect generator participates. No native interval
may be looped, no channel subtraction or center suppression may run, and no
filtered residual may sit under dialogue. The complete mixed Seedance track is
hard-muted only inside every character-voice replacement interval and is
preserved unchanged everywhere else.

## Timing constants

| Field | Value |
| --- | --- |
| Working sample rate | 48 kHz |
| Phrase boundary | Arabic punctuation, ElevenLabs pause ≥ 180 ms, or 5 words |
| Maximum edge padding | 30 ms |
| Edge fade | 12 ms |
| Native gap-fill crossfade | 25 ms |
| Dialogue-window Seedance gain | digital silence |
| Allowed cue tempo | 0.75–1.30 |
| Picture-duration tolerance | 250 ms |

The Storyboard window is the maximum envelope in which the complete cue may play;
it is not an instruction to stretch short speech across every available frame.
When the raw tempo factor is below `0.75`, use `0.75` and leave the remaining
window for the authored reaction or landing hold. A raw factor above `1.30` is an
upstream timing defect.

Post-picture review must set every cue's ElevenLabs request speed from `0.7`
through `1.2`, stability from `0.55` through `0.90`, style from `0.0` through
`0.30`, and reviewed window through the corresponding `build_segment_audio.py`
flags. Narration window edges may deviate from Storyboard authority by at most
`0.75` seconds. If an
already approved voice render still ends materially before a visibly slower
mouth performance, a cue-local, pitch-preserving tempo repair down to `0.65`
may be used only when its exact Arabic, final timing, unchanged voice ID, and
voice-identity gate all pass again. Other cues and all non-dialogue native audio
must remain unchanged.

Persist Storyboard bounds, detected native speech bounds, zero native-audio
loops, disabled center suppression, and the rendered ElevenLabs speech end so
review can detect visible-mouth drift or any mixed-track leakage.

## Exactness and speaker identity

- Read cues in Storyboard order.
- Keep Storyboard `exact_text` unvocalized, immutable, and authoritative for
  dialogue hashes and subtitles.
- The model authors a separate pronunciation-only `tts_text` from cue context:
  it may add Arabic diacritics only. Reject any rendering whose
  diacritic-stripped form differs from `exact_text`
  in letters, punctuation, spacing, or word order.
- Send only the validated model-authored `tts_text` to ElevenLabs with text normalization disabled.
- Reject timestamps whose characters do not reconstruct that exact `tts_text`;
  project word timing back onto the unchanged `exact_text`.
- Hard-lock TTS to `eleven_multilingual_v2`, one neutral urban Riyadh Saudi
  accent profile, similarity boost at least `0.80`, and the approved Voice ID.
  The catalog owns identity settings; bounded post-picture direction owns only
  cue stability `0.55`–`0.90` and style `0.0`–`0.30`.
- Do not send `language_code=ar` to Multilingual v2 or claim that it locks an
  accent. Persist `language_code=ar` only as project metadata; the Saudi voice
  asset and its accent Prompt are the accent authority.
- Resolve Voice IDs, Voice Design provenance, approved TTS settings, reference
  media, and word timing only through screenplay entity IDs, task-owned
  `dubbing/voice-casting.json`, and repository-root
  `workspace/voices/voices.json`. Production design supplies no voice authority.
- Create a fresh 32-bit ElevenLabs seed for each cue in every new audio build,
  persist it with the cue, and reuse that same seed only for cue-local speed-fit
  retries within the build. Use
  `build_segment_audio.py --reviewed-cue-seed LINE_ID=SEED` only to reproduce a
  recorded take intentionally.
- Hash both authoritative `exact_text` and model-authored `tts_text`, and persist the
  accent profile, model-authored-per-cue pronunciation policy, validation rule, model ID, and
  `language_code_sent=false` in the embedding record.
- Record `elevenlabs_usage_scope=arabic_dialogue_only` and
  `elevenlabs_non_dialogue_request_count=0`.

## Mix and delivery

Map the Seedance video stream unchanged. Preserve Seedance audio unchanged
outside dialogue-replacement intervals. Hard-mute the complete mixed Seedance
track inside every removed interval with short boundary fades. Never loop,
subtract channels, denoise, extract a residual, or generate replacement sound.
Place exact phrase-aligned ElevenLabs Arabic over the silent dialogue interval.
Combine all cue phrases into one voice bus and apply one gentle `-20 dB`, `2:1`
compressor with `15 ms` attack, `150 ms` release, and no makeup gain, followed by
a `-20 LUFS`, `11 LU` LRA, `-3 dBFS` true-peak target. Do not normalize each
phrase independently: story emphasis, breath, and energy differences must
survive. Mix the processed voice bus with Seedance-native background afterward,
so non-dialogue audio outside recorded cuts is not loudness-processed. Apply
final peak limiting only to avoid clipping. Music remains forbidden.

Downstream review and postproduction require these common fields:

```text
dubbing.tts_model_id = eleven_multilingual_v2
dubbing.accent_profile_id = saudi_arabic_neutral_urban_riyadh_v1
dubbing.pronunciation_authority_policy = model_authored_per_cue
dubbing.pronunciation_contract = arabic-exact-text-plus-model-authored-tashkeel
dubbing.language_code_sent = false
dubbing.speech_audio_source = elevenlabs_dubbed
dubbing.elevenlabs_usage_scope = arabic_dialogue_only
dubbing.elevenlabs_voice_settings_authority = dubbing_voice_catalog_identity_plus_post_picture_performance
dubbing.elevenlabs_seed_policy = fresh_per_audio_build_persisted_per_cue_with_reviewed_override
dubbing.dialogue_phrase_loudness_normalization.status = APPLIED | NOT_REQUIRED
dubbing.elevenlabs_non_dialogue_request_count = 0
dubbing.dialogue_gap_fill_source = digital_silence | not_required
dubbing.seedance_speech_forbidden = true
dubbing.seedance_speech_in_delivery = false
dubbing.picture_frames_retimed = false
dubbing.candidate_selection.candidate_index = 0 | 1 | 2
dubbing.candidate_selection.candidate_count = 3
dubbing.candidate_selection.selection_method = acoustic_eligibility_then_codex_normal_speed_audiovisual_comparison
```

Before selection, `.pending/dubbing/speech-candidates/.../candidate-voice-gates.json`
must cover indices `0`, `1`, and `2`; its eligible indices are the only legal
selection set. The selection work order must prove normal-speed playback of the
target picture and all three candidates plus approved-reference and adjacent-
continuity comparison.

For `narration`: contract is `seedance-silent-picture-elevenlabs-narration`,
sound effects source is `none`, alignment is
`storyboard_window_natural_phrase_atempo`, all three Seedance audio flags are
false, `seedance_audio_forbidden=true`, and both Seedance speech/audio-edit gates
are `NOT_APPLICABLE`. For `non_narration`: contract remains
`seedance-original-audio-dialogue-replacement`, sound effects source is
`seedance_native`, detected-or-Storyboard alignment is required, all three
Seedance audio flags are true, `seedance_audio_forbidden=false`, the cleaned
speech gate is `PASS`, and audio edit is `APPLIED` or `NOT_REQUIRED`.

Normal-speed review rejects any surviving Seedance character speech or
non-language vocalization, duplicated line, repeated background or character
sound, nonzero native-audio loop count, channel-subtraction noise, filtered
residual, background loss outside the cuts, dialogue masking, wrong mouth
movement, or unnatural ElevenLabs tempo.

## Failure policy

Fail the current Segment when:

- a `narration` Seedance result contains any audio stream;
- a `non_narration` Seedance result lacks a native audio stream;
- repaired Seedance-native background still contains detected speech;
- any Seedance mixed-track audio remains inside a replacement interval;
- exact Arabic character identity differs;
- the model, Saudi accent profile, model-authored pronunciation policy,
  `tts_text` hash, or reversibility evidence is stale;
- an ElevenLabs speaker binding is missing from `workspace/voices/voices.json`;
- any non-dialogue ElevenLabs request is attempted or recorded;
- cue tempo falls outside the natural range;
- the final output lacks video or mixed audio; or
- picture duration changes beyond tolerance.

Audio building starts only after every current Seedance source is
`PICTURE_GENERATED` and the complete picture-review checkpoint returns
`NO_ISSUES` for the full set. The dubbing department must inspect the complete
Storyboard, all actual videos, last frames, and execution records before authoring
any phrase-timing decision. Python may validate word counts, indices, timing, and
reversibility, but it never chooses tashkeel or semantic phrase boundaries. No Segment may enter postproduction until every
Arabic audio and voice-identity gate and the separate audio/AV review pass. If
dubbing fails, retain and reuse the immutable `seedance-source.mp4`; do not
resubmit Seedance for an audio-only failure.

Do not overlap final dubbing with unfinished picture generation or picture
review, batch uncleansed Segments into postproduction, replace missing
`non_narration` background with silence, or allow Seedance character voice into
delivery. Full-duration digital silence is the authored background for
`narration`, not a recovery fallback.
