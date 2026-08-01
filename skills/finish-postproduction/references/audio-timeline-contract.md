# Arabic Segment Soundtrack Timeline Contract

## Fixed source policy

The Arabic branch selects one per-Segment audio chain from Narration Mode:

```text
Narration: silent Seedance picture + exact ElevenLabs narration
    -> full-duration digital-silence base
    -> one mixed reviewable Segment
    -> unified final edit

Non-narration: Seedance picture + native ambience/action audio + disposable guide speech
    -> remove all Seedance character speech
    -> hard-mute the complete mixed Seedance track inside dialogue cuts
    -> add exact ElevenLabs Arabic dialogue
    -> one mixed reviewable Segment
    -> unified final edit
```

`narration` uses `generate_audio=false`; a returned Seedance audio stream is
invalid. `non_narration` uses `generate_audio=true`, but every generated character
voice is removed before review. ElevenLabs generates speech only; it never
supplies ambience, Foley, action effects, animal sounds, or music.

## Segment audio authority

`production-record.json` must contain:

```text
dubbing.contract: seedance-silent-picture-elevenlabs-narration | seedance-original-audio-dialogue-replacement
dubbing.narration_mode: narration | non_narration
dubbing.speech_audio_source: elevenlabs_dubbed
dubbing.sound_effects_audio_source: none | seedance_native
dubbing.elevenlabs_usage_scope: arabic_dialogue_only
dubbing.elevenlabs_non_dialogue_request_count: 0
dubbing.dialogue_gap_fill_source: digital_silence | not_required
dubbing.alignment_method: storyboard_window_natural_phrase_atempo | seedance_detected_or_storyboard_window_natural_phrase_atempo
dubbing.native_audio_full_duration: false | true
dubbing.seedance_generate_audio: false | true
dubbing.seedance_audio_forbidden: true | false
dubbing.seedance_audio_in_delivery: false | true
dubbing.seedance_background_audio_retained: false | true
dubbing.seedance_speech_forbidden: true
dubbing.seedance_speech_in_delivery: false
dubbing.seedance_clean_background_speech_gate.status: NOT_APPLICABLE | PASS
dubbing.seedance_audio_edit.status: NOT_APPLICABLE | APPLIED | NOT_REQUIRED
dubbing.picture_frames_retimed: false
```

Every cue record identifies its Storyboard line, speaker entity, ElevenLabs voice
ID, request identity, exact-text hash, source duration, and authoritative
Storyboard start/end. Phrase records contain source/target spans and bounded
tempo. The audio-edit record confirms digital silence, zero loops, and no
center-channel processing inside dialogue cuts.

## Final timeline

The final audio timeline uses one mixed event per accepted Segment. For
`narration`, the editor protects exact Arabic narration and the intentional silent
background. For `non_narration`, the editor also protects Seedance-native
ambience/action audio and every recorded dialogue-replacement interval. J/L cuts,
background bridges, gains, and fades require explicit model-authored values based
on real audio evidence.

The final event receives only the explicitly authored terminal fade. Automatic
silence padding, externally generated ambience, music generation, and voice
replacement are forbidden.

## Delivery declaration

The delivery manifest declares:

```text
voice_audio_source: elevenlabs_voice_id
dialogue_source: elevenlabs
elevenlabs_usage_scope: arabic_dialogue_only
native_background_audio_source: none | seedance_original_nondialogue_and_native_gap_fill
action_sound_effects_source: none | seedance_native
seedance_background_music: false
background_music_source: none
seedance_generate_audio: false | true
seedance_audio_use: none_seedance_audio_disabled_for_narration | non_dialogue_original_audio_after_character_speech_replacement
seedance_audio_in_delivery: false | true
seedance_speech_in_delivery: false
```

Clean and captioned masters use the same mixed audio timeline. The captioned
master adds subtitle pixels only.
