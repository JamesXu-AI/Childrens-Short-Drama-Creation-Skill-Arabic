# Post-Picture ElevenLabs Dubbing Contract

## Entry and ownership

The dubbing department starts only after every Storyboard Generation Segment has
an immutable `seedance-source.mp4`, technical `production-record.json`, and
`video-review` picture `NO_ISSUES`. It must inspect the complete Storyboard,
the actual generated pictures, and their execution records before selecting cue
placement, pace, phrasing, or conformed timing. It first authors and validates the
single industry-style `dubbing/dubbing-script.md`; no speech Provider call may run
before that script passes its independent audit.

```text
Seedance narration -> picture only, no audio
Seedance non-narration -> picture, mouth performance, native ambience/action sound, disposable guide speech
ElevenLabs TTS -> final dubbing-script Arabic narration/dialogue and approved voice only
Storyboard -> reference wording, speaker/order/mode, story window, and semantic intent
Dubbing script -> final recording/subtitle text plus picture-conformed execution
```

ElevenLabs may not generate ambience, Foley, footsteps, impacts, animal sounds,
music, room tone, wind, or any other non-dialogue audio. The dubbing department
calls ElevenLabs voice-design/voice-creation APIs during voice casting and the
text-to-speech-with-timestamps API only while generating the project Voice
Master. Segment publication is local and makes no Provider call.

`narration` runs Seedance with `generate_audio=false`; any returned audio stream
fails the Segment. Exact ElevenLabs narration is mixed over digital silence, and
there is no ambience, Foley, action sound, animal sound, or music. `non_narration`
uses dialogue-replacement mode with `generate_audio=true`; Seedance owns native
ambience and action sound, and every generated character voice is disposable.
The Storyboard supplies hard speech bounds; detected Seedance speech is timing
evidence only for `non_narration`.

For each Segment, the canonical dubbing script first supplies complete,
story/picture-driven TC In/Out, pronunciation, phrase, director notes, and an exact
Eleven v3 Audio-Tag Prompt for every cue. Provider execution first joins all Cues
for each speaker across the project and generates one immutable project take per
speaker. Local execution then slices those takes and directly publishes one
Segment version. There is no candidate pool, take index, comparison
receipt, or manual take selection. The published version is measured against the
approved voice reference and reviewed at normal speed. If it fails, a separate
script-repair work order may faithfully revise the affected final recording text,
timing, pronunciation, phrase boundaries, or Audio Tags against the same immutable
picture. Revalidate and audit the full changed script before separately approving
one new project-master Provider run; never retry automatically.

## Alignment method

```text
Narration: silent Seedance picture + conformed dubbing-script cue
    -> require script TC In/Out and director-readable performance direction
    -> require script-authored reversible pronunciation-only Arabic tts_text
    -> require an exact script-authored Eleven v3 Audio-Tag Prompt for every cue
    -> use the narrator's one continuous whole-project Eleven v3 take
    -> project Prompt alignment back to the exact authored Arabic
    -> place each cue span inside its reviewed Storyboard-bounded window
       without stretching short narration to fill unused picture time
    -> mix over full-duration digital silence without changing picture

Non-narration: Seedance native audio + conformed dubbing-script cue
    -> require script TC In/Out and director-readable performance direction
    -> detect native character-speech intervals
    -> cut detected character-speech word intervals plus the final dialogue
       windows with bounded edge padding
    -> replace the complete mixed Seedance track with digital silence inside
       each removed interval
    -> verify the repaired Seedance-native background contains no speech
    -> require script-authored reversible pronunciation-only Arabic tts_text
    -> require one exact voice-only Eleven v3 Audio-Tag Prompt per character cue
    -> use that character's one continuous whole-project Eleven v3 take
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
| Narration phrase boundary | semantic direction only; never an audio splice point |
| Lip-sync phrase boundary | model-authored end-word indices bound to visible mouth windows |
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

The conformed dubbing script must set every cue's TC In/Out in
`HH:MM:SS.mmm` and exact Audio-Tag Prompt. Narration window edges may
deviate from Storyboard authority by at most
`0.75` seconds. If an
approved direct render needs picture-conform adjustment, a cue-local,
pitch-preserving post-render tempo within the table bounds may be used only when
its exact Arabic, final timing, unchanged voice ID, and voice-identity gate all
pass. The Provider request remains the unchanged project-master body; code never
sends a numeric speed or retries. Other cues and all non-dialogue native audio remain
unchanged.

Persist Storyboard bounds, detected native speech bounds, zero native-audio
loops, disabled center suppression, and the rendered ElevenLabs speech end so
review can detect visible-mouth drift or any mixed-track leakage.

## Final-text exactness and speaker identity

- Read cues in canonical dubbing-script order, which must exactly equal
  Storyboard order.
- Copy Storyboard `exact_text` unchanged into `Storyboard Reference Text`; it is
  the upstream meaning/reference binding, not the final recording copy.
- Let the dubbing model author `Final Recording Text` from the reference plus the
  latest picture. It may shorten, expand, or rephrase for natural Arabic, timing,
  and synchronization only while preserving story facts, causal function,
  perspective, cultural intent, speaker, delivery mode, and cue order.
- Once the canonical script passes audit, `Final Recording Text` is authoritative
  for dialogue hashes, Provider execution, audio review, and subtitles.
- The dubbing-script model authors a separate pronunciation-only `tts_text` from
  the final recording text and current-picture context:
  it may add Arabic diacritics only. Reject any rendering whose
  diacritic-stripped form differs from the final recording text
  in letters, punctuation, spacing, or word order.
- After the script draft passes, run the separate Eleven v3 Prompt-transcription
  work order. It watches the actual picture and converts the seven authored
  performance fields into the exact provider-ready Audio-Tag Prompt; code never
  performs that semantic translation.
- Join every exact approved Cue Prompt belonging to one speaker in project order
  and send it as `text` with `eleven_v3` as `model_id`, Robust stability, and the
  stable seed derived from the approved Voice ID. The Voice ID stays in the URL.
  Do not send `language_code`, speed, style, `previous_request_ids`,
  `previous_text`, `next_text`, or text-normalization overrides.
- Validate that removing Audio Tags and collapsing presentation whitespace
  reconstructs the exact `tts_text`. Reject timestamps whose characters do not
  reconstruct the exact Prompt; then remove tag-character timing and project word
  timing back onto the locked final recording text.
- Hard-lock TTS to `eleven_v3`, one neutral urban Riyadh Saudi accent profile,
  Robust stability, the stable Voice-ID seed, and the approved Voice ID. The
  catalog owns identity; the canonical script owns every exact Cue Prompt. The
  first project Cue for each speaker contains the accent tag exactly once.
- Do not send `language_code=ar` or claim that it locks an
  accent. Persist `language_code=ar` only as project metadata; the Saudi voice
  asset and its accent Prompt are the accent authority.
- Resolve Voice IDs, Voice Design provenance, reference
  media, and word timing only through screenplay entity IDs, task-owned
  `dubbing/voice-casting.json`, and repository-root
  `workspace/voices/voices.json`. Production design supplies no voice authority.
- Hash the Storyboard reference text, authoritative final recording text, and
  model-authored `tts_text` and exact Eleven v3 Prompt, and persist the
  accent profile, model-authored-per-cue pronunciation policy, validation rule, model ID, and
  `language_code_sent=false` in the embedding record.
- Record `elevenlabs_usage_scope=arabic_dialogue_only` and
  `elevenlabs_non_dialogue_request_count=0`.

## Mix and delivery

Map the Seedance video stream unchanged. Preserve Seedance audio unchanged
outside dialogue-replacement intervals. Hard-mute the complete mixed Seedance
track inside every removed interval with short boundary fades. Never loop,
subtract channels, denoise, extract a residual, or generate replacement sound.
For narration, use one continuous whole-project narrator take and place each exact
cue's aligned source span; authored phrase indices remain director-readable semantic
evidence and must not trigger another Provider call or manufactured pause. For
lip-sync, place exact phrase-aligned
ElevenLabs Arabic over the silent dialogue interval only when distinct visible
mouth windows require it.
Combine all cue phrases into one voice bus and apply one gentle `-20 dB`, `2:1`
compressor with `15 ms` attack, `150 ms` release, and no makeup gain, followed by
a `-20 LUFS`, `11 LU` LRA, `-3 dBFS` true-peak target. Do not normalize each
phrase independently: story emphasis, breath, and energy differences must
survive. Mix the processed voice bus with Seedance-native background afterward,
so non-dialogue audio outside recorded cuts is not loudness-processed. Apply
final peak limiting only to avoid clipping. Music remains forbidden.

Downstream review and postproduction require these common fields:

```text
dubbing.tts_model_id = eleven_v3
dubbing.accent_profile_id = saudi_arabic_neutral_urban_riyadh_v1
dubbing.pronunciation_authority_policy = model_authored_per_cue
dubbing.pronunciation_contract = arabic-exact-text-plus-model-authored-tashkeel
dubbing.dubbing_script_contract = arabic-dubbing-cue-sheet
dubbing.dubbing_script_sha256 = <current canonical script hash>
dubbing.language_code_sent = false
dubbing.speech_audio_source = elevenlabs_dubbed
dubbing.elevenlabs_usage_scope = arabic_dialogue_only
dubbing.elevenlabs_request_shape = fixed_voice_id_robust_seed_project_take_v1
dubbing.elevenlabs_prompt_authority = dubbing_script
dubbing.elevenlabs_optional_request_fields_sent = [seed, voice_settings]
dubbing.elevenlabs_voice_continuity_policy = one_project_take_per_speaker_v1
dubbing.elevenlabs_generation_policy = one_request_per_project_speaker
dubbing.elevenlabs_segment_request_count = 0
dubbing.elevenlabs_provider_requests = []
dubbing.project_voice_master_contract = dubbing-project-voice-master
dubbing.project_voice_master_path = <task-relative current manifest>
dubbing.project_voice_master_sha256 = <current manifest hash>
dubbing.elevenlabs_segment_voice_bindings = <speaker/Voice ID/Request ID/master Prompt hash>
dubbing.elevenlabs_retry_count = 0
dubbing.dialogue_phrase_loudness_normalization.status = APPLIED | NOT_REQUIRED
dubbing.elevenlabs_non_dialogue_request_count = 0
dubbing.dialogue_gap_fill_source = digital_silence | not_required
dubbing.seedance_speech_forbidden = true
dubbing.seedance_speech_in_delivery = false
dubbing.picture_frames_retimed = false
```

The directly published Segment must pass approved-reference voice identity and a
separate normal-speed audio/AV review. After all Segment gates pass, the project
voice-continuity gate must prove that every delivered cue for a speaker resolves
to the single Request ID in that speaker's Voice Master. There is no candidate
manifest or selection receipt.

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
- the model, project-master request shape, Saudi accent profile, model-authored
  pronunciation policy, dubbing-script hash, cue hash, `tts_text` hash, exact
  Prompt hash, or reversibility evidence is stale;
- an ElevenLabs speaker binding is missing from `workspace/voices/voices.json`;
- one speaker has more than one Request ID, a different project-master hash, or a
  Segment-level Provider request;
- any non-dialogue ElevenLabs request is attempted or recorded;
- cue tempo falls outside the natural range;
- the final output lacks video or mixed audio; or
- picture duration changes beyond tolerance.

Audio building starts only after every current Seedance source is
`PICTURE_GENERATED` and the complete picture-review checkpoint returns
`NO_ISSUES` for the full set. The dubbing department must inspect the complete
Storyboard, all actual videos, last frames, and execution records before authoring
the canonical dubbing script. Python may validate word counts, indices, timing,
picture hashes, Audio-Tag syntax, and reversibility, but it never chooses
performance, tashkeel, semantic phrase boundaries, or Audio Tags.
`build_project_voice_master.py` is the only final TTS Provider boundary.
`build_segment_audio.py` reads those decisions and the current immutable Voice
Master only, accepts no semantic cue flags, and makes zero Provider calls. No
Segment may enter postproduction until every Arabic audio and voice-identity gate,
the project voice-continuity gate, and the separate audio/AV review pass. If
dubbing fails, retain and reuse the immutable `seedance-source.mp4`; do not
resubmit Seedance for an audio-only failure.

Do not overlap final dubbing with unfinished picture generation or picture
review, batch uncleansed Segments into postproduction, replace missing
`non_narration` background with silence, or allow Seedance character voice into
delivery. Full-duration digital silence is the authored background for
`narration`, not a recovery fallback.
