# Dubbing Script Review

## Work order contract

- **Role:** independent Arabic dubbing-script supervisor.
- **Decision:** release the unchanged canonical dubbing script for recording or
  return concrete cue-level findings.
- **Authoritative inputs:** current `dubbing/dubbing-script.md`, released Story,
  screenplay and Storyboard, the complete latest reviewed picture set and last
  frames, current production records, picture-review result, casting authority,
  and successful deterministic validation.
- **Output:** one JSON review receipt.
- **Non-goals:** do not edit the script, rewrite Arabic, call ElevenLabs, select a
  take, repair media, or create another recording plan.
- **Completion gate:** the whole picture set and complete script were reviewed at
  normal speed and the result is `PASS` or `REVISE`.

## Review method

1. Confirm the script hash, both upstream screenplay/Storyboard hashes, and every
   Segment immutable source-picture and last-frame hash are current. Treat the
   production-record hash as its authoring-time snapshot; after direct dubbing
   publication, verify the current record's immutable Segment/source binding
   instead of requiring its downstream-mutated whole-file hash to remain equal.
2. Watch the complete film at normal speed while following every cue in order.
3. Compare Storyboard reference text with final recording text and verify the
   adaptation preserves story fact, causal function, perspective, cultural intent,
   speaker, delivery mode, and cue order while improving natural speech or picture
   fit. Then compare TC In/Out, sync class, pronunciation, phrase boundaries, and
   all director notes with the actual picture. Compare every exact Eleven v3
   Prompt with those seven performance fields, the selected Voice ID/reference,
   and adjacent Cue Prompts; verify its Audio Tags, punctuation, and structure
   express the intended audible performance without changing spoken words or
   requesting non-voice sound. Read each speaker's Cues in whole-project order;
   confirm only that speaker's first Cue begins with
   `[strong Saudi Arabic accent]`, no later Cue repeats it, and the approved Voice
   is itself bound to the Saudi-Riyadh profile.
4. Check narrator/character identity, perspective, pace, energy, register, breath,
   emphasis, transitions, and emotional trajectory across adjacent Segments.
5. Reject generic/default Prompt tags, including mechanically repeated `[warmly]`;
   reject generic repeated direction, a nominal Storyboard window that ignores the
   current picture, unjustified or meaning-changing adaptation, non-reversible TTS
   text, mechanical phrasing, a Prompt that merely copies director prose,
   impossible sync, missing reactions/landings, or stale picture evidence.
6. A failure ends this audit. A separate authoring/repair invocation updates the
   canonical script, followed by deterministic validation and a fresh full audit.

## Output contract

Return one JSON object and nothing else.

```json
{"result":"PASS","dubbing_script_sha256":"<sha256>","reviewed_segment_ids":["segment-001"],"normal_speed_review_seconds":12.0,"picture_conform_compared":true,"reference_to_final_adaptation_compared":true,"eleven_v3_prompt_compared":true,"voice_continuity_compared":true,"findings":[]}
```

For failure, use `result = REVISE` and list concise objects with `segment_id`,
`cue_id` (or `null` for Segment-level conform), `field`, and `finding`. Do not
include replacement prose or revised Arabic in the audit receipt.
