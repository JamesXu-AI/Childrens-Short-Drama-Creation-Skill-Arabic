# Post-Picture Performance Direction

Use this instruction only after every current picture has been generated and the
complete picture-review checkpoint has returned `NO_ISSUES`.

## Required viewing order

1. Read the complete Storyboard without changing its Arabic text, speaker,
   delivery mode, line order, or authored meaning.
2. Watch every immutable `seedance-source.mp4` once in Storyboard order at normal
   speed. Inspect every last frame and production record.
3. Watch the target Segment again with sound policy, action, reaction, mouth
   performance, breath, transition, and semantic landing in view.
4. Compare its energy, pace, and phrase endings with the preceding and following
   Segments so one narrator or character does not drift across the film.

The Storyboard is creative authority. Actual picture execution is technical
timing evidence. It may change only a cue window, ElevenLabs request speed, or a
recorded seed used for an intentional retry. It never permits paraphrase,
omission, repetition, reordered words, a new speaker, or a new delivery mode.

## Decision rules

- Prefer the authored Storyboard window when it already fits naturally.
- Do not fill every available frame. Preserve readable reactions and landing
  holds.
- Begin after the visible action makes the phrase intelligible and finish before
  the next decisive reaction or cut when the exact text can fit naturally.
- Use a reviewed window only when the actual picture supplies direct evidence.
- Keep reviewed ElevenLabs speed between `0.7` and `1.2`; prefer the smallest
  change from the approved voice setting.
- The first direction result may not contain `--reviewed-cue-seed`, ensuring all
  three candidates contain fresh takes. Reuse a seed only in a later
  speech-only retry to preserve an unaffected recorded cue; omit it for every
  cue that needs a genuinely new take.
- If exact text cannot fit naturally, return no workaround and route the timing
  defect upstream. Never solve it by changing words or retiming picture.

## Exact result

Return one JSON object and nothing else:

```json
{"arguments": []}
```

`arguments` contains only unique two-string arrays using these flags:

```text
["--reviewed-cue-window", "LINE_ID=START_SECONDS,END_SECONDS"]
["--reviewed-cue-speed", "LINE_ID=SPEED"]
["--reviewed-cue-seed", "LINE_ID=SEED"]
```

An empty array means the authored timing already fits. Do not return explanatory
prose, alternate Arabic text, emotion labels, or a creative narration sidecar.
