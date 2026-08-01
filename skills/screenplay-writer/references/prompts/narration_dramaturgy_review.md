# Independent Narration Dramaturgy Review

## Purpose

Independently audit the narration screenplay after structural screenplay gates
pass and before Storyboard authoring begins. Do not assume that schema-valid
narration is dramatically correct.

`story.md` is source authority. `screenplay-writer/screenplay.md` is the only
creative screenplay and exact-text authority. Do not create a narration plan,
review file, JSON sidecar, alternate Lines, or a second screenplay.

## Required review method

Read the complete Story first, then read the complete screenplay aloud in order.
Review every `external_voiceover` Line in the context of its preceding state,
visible trigger, complementary visual action or reaction, changed state, and next
Line. Review the film as one narrator performance rather than isolated Segments.

Evaluate exactly these six dimensions:

1. `story_fidelity`: all source facts, relationships, causal turns, climax,
   consequence, ending, and fable meaning remain true; no invention changes the
   story.
2. `causal_information_order`: the audience learns each fact when it has maximum
   dramatic value; no line explains a result too early, arrives after it matters,
   or breaks suspense and causality.
3. `line_visual_beat_function`: every Line has a necessary dramatic function and
   one complementary preparation, action, discovery, reaction, decision,
   consequence, or transition beat; characters do not mime narration.
4. `arabic_oral_naturalness`: exact Arabic is clear, child-appropriate, culturally
   natural, speakable aloud, rhythmically varied, and free of translation-shaped
   syntax, ambiguous pronouns, or tongue-twisting density.
5. `narrator_perspective_and_arc`: perspective, tense, age, knowledge boundary,
   emotional distance, and identity remain coherent while energy and emphasis
   follow the story's pressure and release.
6. `nonredundancy_and_speakability`: narration does not redundantly describe
   obvious picture content, contains no filler or generic moralizing, uses natural
   breath boundaries, and fits the authored duration without mechanical delivery.

Technical validators prove structure, exact Arabic, ownership, and speech rate;
they do not replace this semantic review.

## Review work-order output

When the Workflow asks for review, do not edit `screenplay.md`. Return exactly one
JSON object and nothing else:

```json
{"result":"APPROVED","story_fidelity":"PASS","causal_information_order":"PASS","line_visual_beat_function":"PASS","arabic_oral_naturalness":"PASS","narrator_perspective_and_arc":"PASS","nonredundancy_and_speakability":"PASS"}
```

Use `APPROVED` only when all six dimensions pass. Otherwise use `REVISE` and mark
at least one dimension `FAIL`. Do not place story text, narrator Lines, free-form
notes, or proposed rewrites in the receipt.

## Revision work order

When the Workflow instead asks for revision, edit only the canonical
`screenplay.md`. Re-read the Story and correct every failed dimension throughout
the complete screenplay while preserving source authority and the fixed contract.
Do not write a receipt during revision and do not create another artifact. The
changed screenplay invalidates the old review automatically and must pass all
structural gates plus a fresh independent narration review.
