# Shared provider boundary

This is the only repository package that may implement remote provider calls.

- `runtime.py`: shared HTTP, Ark/TOS upload, configuration, and provider-neutral
  transport helpers.
- `seedream.py`: Seedream image generation.
- `seedance.py`: Seedance video creation, polling, and result retrieval.
- `seedaudio.py`: SeedAudio generation for retained voice-reference assets.
- `elevenlabs.py`: Voice Design/creation for character identity and exact Arabic
  dialogue synthesis with character timestamps. TTS is locked to
  `eleven_multilingual_v2`; the adapter sends a deterministic
  pronunciation-only tashkeel rendering while keeping authored dialogue
  unchanged, and it does not send the unsupported Multilingual v2
  `language_code` field. It must never generate ambience,
  action sound, Foley, animal sounds, music, room tone, or any other non-dialogue
  audio; those sounds come only from the Seedance-native track.

Department scripts may import these modules' public functions. They must keep
creative authority, validation, scheduling, local FFmpeg/FFprobe processing, and
task artifacts in their owning department, and must not duplicate credentials,
HTTP clients, remote SDK setup, upload logic, polling, or provider persistence.

The dependency direction is one-way:

```text
department scripts -> providers -> remote services
```

Provider modules never import a department and never author production artifacts.

ElevenLabs requires only `ELEVENLABS_API_KEY` from the host environment. Its TTS
model is repository-fixed, approved voice settings are passed explicitly, and the
complete role voice authority is read from each character's record in
`workspace/assets/assets.json`. Inspect the
effective non-secret configuration with:

```bash
./scripts/repo.py module narrated_fable_drama.providers.elevenlabs --pretty config
```
