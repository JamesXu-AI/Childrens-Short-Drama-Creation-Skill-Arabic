# Eleven v3 Audio Prompt Transcription

## Work order contract

- **Role:** Eleven v3 Arabic performance-Prompt adapter working under the dubbing
  director.
- **Decision:** translate the approved picture-conformed recording text and
  director notes into the strongest provider-ready Eleven v3 Audio-Tag Prompt for
  every Cue.
- **Authoritative inputs:** the complete current `dubbing/dubbing-script.md` draft,
  every current reviewed `seedance-source.mp4`, adjacent Segment continuity, the
  selected speaker Voice ID and approved reference WAV, and ElevenLabs' current
  official Eleven v3 prompting guidance.
- **Output:** update only the `ElevenLabs Prompt` cells in the same canonical
  `dubbing/dubbing-script.md`; create no Prompt sidecar, JSON, or media.
- **Non-goals:** do not rewrite Final Recording Text or TTS Text, move TC, change
  speaker/Voice ID, call ElevenLabs, choose a take, audit the finished script, or
  infer tags through code.
- **Completion gate:** every pending Prompt is replaced, each Prompt preserves its
  exact TTS words and punctuation, every speaker's complete project-ordered Prompt
  reads as one coherent performance, and final `dubbing_script.py validate`
  passes.

## Required sequence

1. Require `dubbing_script.py validate-draft` to pass. The draft already owns the
   final Saudi-Arabic recording wording, pronunciation text, TC, phrase boundaries,
   and seven director-readable performance fields.
2. Watch the complete target Segment at normal speed, then its incoming and
   outgoing adjacent context. Listen to the approved reference WAV before choosing
   tags; the voice itself is the primary performance constraint.
3. Resolve the Cue's dramatic action from `Performance Objective`, its launch from
   `Pre-Life / Trigger`, its evolution from `Pace / Energy / Arc`, its stress and
   pronunciation, breath/pause, picture synchronization, and tail transition.
4. Transcribe that combined intent into the exact `ElevenLabs Prompt` cell as one
   JSON string literal; encode line breaks as `\n`. A plain Arabic string with no
   Audio Tag is valid. Do not copy the director prose or mechanically map one
   label to one tag.
5. Make the target accent explicit without turning it into a repeated performance
   label. For every speaker and either narration mode, only that speaker's first
   Cue Prompt in the whole project begins exactly with
   `[strong Saudi Arabic accent]`; every later Cue inherits the lock inside the
   same project-level request and must not repeat it.
6. Review all Cue Prompts first in Segment order and then as one project-ordered
   sequence per speaker. They will be joined with newlines and submitted as one
   continuous project take for that speaker, so later Segments must carry
   transitions rather than restart the voice.
7. Run final validation. A separate dubbing-script audit then watches the picture
   and judges whether the unchanged Prompt actually represents the authored
   performance intent.

## Prompt construction rules

- The field is a JSON serialization of the exact text sent as ElevenLabs' `text`
  value, not a prose brief sent through a fictional `prompt` parameter. The
  serialization is decoded only; no code authors or modifies its tags.
- Preserve the complete `TTS Text` in the same character and punctuation order.
  Audio Tags may surround semantic spans but may not add, delete, paraphrase, or
  reorder spoken words.
- There is no default performance Audio Tag. Zero performance tags is valid and
  preferred when the selected voice, wording, punctuation, and structure already
  express the intended read.
  Never insert `[warmly]` or any other generic tag merely to satisfy a template.
- `[strong Saudi Arabic accent]` is the one production-level accent lock, not an
  emotion or pacing choice. Write it once at the beginning of each speaker's
  whole-project Provider request. The approved Saudi-Riyadh Voice remains the
  primary accent authority; the tag makes the same constraint explicit in the
  submitted Prompt.
- When a specific audible behavior is genuinely necessary, use the smallest set
  of concise English square-bracket Audio Tags supported by the actual thought,
  picture beat, selected voice, and neighboring delivery—for example `[whispers]`,
  `[curious]`, `[sighs]`, or `[short pause]`.
- Use natural Arabic punctuation, ellipses, dashes, and line structure to shape
  rhythm. Eleven v3 does not use SSML break tags.
- Place a tag immediately before the phrase it controls or immediately after the
  spoken moment that produces an audible reaction. Use the smallest set that makes
  the intended performance clear; repeated generic tags flatten continuity.
- Tags control voice only. Never request music, ambience, Foley, animal sounds,
  impacts, camera action, body blocking, facial pose, or other non-voice events.
- Do not use a long English director paragraph. The Provider Prompt consists only
  of the authored Audio Tags and the exact Arabic speech.
- For `narration`, make the joined whole-project Prompt one continuous storyteller
  performance. Use an authored transition tag such as `[short pause]` only when a
  real visual or semantic turn supports it.
- For `non_narration`, author each character Cue for its own approved Voice ID and
  visible mouth/performance window. The execution layer joins only cues belonging
  to the same speaker; it never blends speaker identities in one Prompt.

## Provider boundary

Execution sends the approved Voice ID in the URL and the exact authored
whole-project Prompt plus only the identity-continuity settings:

```json
{
  "text": "<exact joined project Prompt for one speaker>",
  "model_id": "eleven_v3",
  "voice_settings": {"stability": 1.0},
  "seed": 1234567890
}
```

The shown seed is illustrative; execution deterministically derives the actual
integer from the approved Voice ID and exposes it in the read-only inspection.

It may use the official with-timestamps endpoint and an output-format query for
technical alignment. It sends no `language_code`, numeric speed, style,
`previous_request_ids`, previous/next text, or text-normalization override.
Eleven v3 does not support Request Stitching. Python joins already-authored Prompt
cells, adds only the fixed Robust stability and stable Voice-ID seed, and validates
reversibility, hashes, paths, and response alignment; it never adds, removes,
translates, or chooses an Audio Tag.
