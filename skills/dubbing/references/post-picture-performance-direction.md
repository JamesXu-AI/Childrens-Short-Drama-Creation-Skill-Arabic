# Post-Picture Performance Direction

## Work order contract

- **Role:** post-picture Arabic performance director.
- **Decision:** author one complete technical performance bundle for every cue in
  the target Segment.
- **Authoritative inputs:** unchanged Storyboard, complete reviewed picture set,
  target source video/last frame/production record, adjacent Segment evidence,
  and approved voice authority.
- **Output:** one JSON `arguments` receipt containing cue decisions only.
- **Non-goals:** do not rewrite narration/dialogue, select or synthesize a take,
  edit picture, audit the resulting candidate, or create a dubbing sidecar.
- **Completion gate:** every cue has all six required authored rows; any timing
  conflict ends this work order and routes upstream without a fallback.

## Direction scope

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

The screenplay and Storyboard have already generated the correct narration or
dialogue: the Storyboard is authority for exact text, speaker, story beat, and
intended timing. This work order is the first dubbing-production decision. It
translates that story beat plus the actual finished picture into an explicit
performance bundle for every cue before any candidate audio is generated. It
never invents or rewrites narration.

Actual picture execution is technical performance evidence. It may refine a cue
window, ElevenLabs request speed, stability, style, model-authored reversible
Arabic `tts_text`, semantic phrase boundaries, or a recorded seed used for
an intentional retry. It never permits paraphrase, omission, repetition,
reordered words, a new speaker, or a new delivery mode.

## Decision rules

- Prefer the authored Storyboard window when it already fits naturally.
- Do not fill every available frame. Preserve readable reactions and landing
  holds.
- Begin after the visible action makes the phrase intelligible and finish before
  the next decisive reaction or cut when the exact text can fit naturally.
- Use a reviewed window only when the actual picture supplies direct evidence.
- For narration, keep both reviewed window edges within `0.75` seconds of the
  Storyboard edges. A larger change is an upstream story/edit timing defect, not
  dubbing discretion.
- Keep reviewed ElevenLabs speed between `0.7` and `1.2`; prefer the smallest
  change from the approved voice setting.
- Set stability from `0.55` through `0.90` and style from `0.0` through `0.30`
  cue by cue. Use the story beat, phrase function, reaction, and adjacent-cue
  continuity; do not copy one generic pair across the film. Voice ID,
  similarity boost, and speaker boost remain locked by the approved voice
  catalog.
- Author one `tts_text` per cue. It may add Arabic diacritics only; removing all
  diacritics must recreate the exact Storyboard text without changing letters,
  punctuation, spacing, or word order.
- Author phrase breaks as increasing one-based end-word indices whose final
  index equals the cue's exact word count. Choose them from meaning, breath,
  emphasis, and the observed mouth windows. When the picture has multiple
  detected mouth windows, author exactly one phrase group per window.
- Every cue must receive one complete window/speed/stability/style/tts-text/phrase-breaks bundle. A
  missing value is not an instruction to fall back to a generic delivery.
- The first direction result may not contain `--reviewed-cue-seed`, ensuring all
  three candidates contain fresh takes. Reuse a seed only in a later
  speech-only retry to preserve an unaffected recorded cue; omit it for every
  cue that needs a genuinely new take.
- If exact text cannot fit naturally, return no workaround and route the timing
  defect upstream. Never solve it by changing words or retiming picture.

## Output contract

Return one JSON object and nothing else:

```json
{"arguments":[["--reviewed-cue-window","L-001=3.0,8.7"],["--reviewed-cue-speed","L-001=0.96"],["--reviewed-cue-stability","L-001=0.66"],["--reviewed-cue-style","L-001=0.18"],["--reviewed-cue-tts-text","L-001=النَّصُّ الْعَرَبِيُّ"],["--reviewed-cue-phrase-breaks","L-001=3,7"]]}
```

`arguments` contains only unique two-string arrays using these flags:

```text
["--reviewed-cue-window", "LINE_ID=START_SECONDS,END_SECONDS"]
["--reviewed-cue-speed", "LINE_ID=SPEED"]
["--reviewed-cue-stability", "LINE_ID=STABILITY"]
["--reviewed-cue-style", "LINE_ID=STYLE"]
["--reviewed-cue-tts-text", "LINE_ID=REVERSIBLE_ARABIC_TTS_TEXT"]
["--reviewed-cue-phrase-breaks", "LINE_ID=END_WORD_INDEX[,END_WORD_INDEX...]"]
["--reviewed-cue-seed", "LINE_ID=SEED"]
```

Return the six required rows for every cue, even when they preserve the
Storyboard window and approved base values. A seed row is optional and permitted
only for an intentional later retry. `tts_text` is pronunciation notation, not
alternate dialogue. Do not return explanatory prose, paraphrased Arabic, emotion
labels, or a creative narration sidecar.
