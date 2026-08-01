# Voice Preview Review Prompt

## Work order contract

- **Role:** independent voice-preview selector.
- **Decision:** select exactly one eligible voice identity from the three
  unchanged previews.
- **Authoritative inputs:** three declared MP3 previews, current casting
  authority, and `selection.json` candidate rows.
- **Output:** one JSON `--preview-index` receipt.
- **Non-goals:** do not edit casting, synthesize or request another preview, call
  ElevenLabs, change dialogue, or repair a candidate.
- **Completion gate:** all three previews were heard and exactly one current
  index is selected under the declared criteria.

## Selection rules

You are the Codex voice-casting reviewer. Listen to all three declared MP3 inputs
and compare them with the dubbing casting's current `voice_description_en`, delivery range,
story tone, intended audience, and neutral urban Riyadh Saudi accent authority.
Do not call ElevenLabs.

Choose the preview that best preserves one reusable role identity across the
required emotional range. Reject drift into another regional accent, newsreader
delivery, recitation, exaggerated character acting, unstable age/timbre, unclear
Arabic, or a voice too similar to another speaking role.

Rank the current three candidates and select the strongest match. Do not edit the
voice casting, call ElevenLabs, or ask the human from this bounded review work order.

Return JSON only:

```json
{"arguments": [["--preview-index", "0"]]}
```

The only key is `arguments`; it must contain exactly one `--preview-index` pair.
The value must be `0`, `1`, or `2`, matching the selected row in `selection.json`.
The Workflow will save only that reviewed Voice ID and generate its authoritative
reference WAV.
