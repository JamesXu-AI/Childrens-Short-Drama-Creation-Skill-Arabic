# Narration-First Arabic Screenplay Prompt

## Work order contract

- **Role:** narration-first screenplay author.
- **Decision:** adapt the complete validated Story into one executable,
  narration-led Arabic screenplay.
- **Authoritative inputs:** complete current `story.md` and the screenplay
  contract.
- **Output:** `TASK_DIR/screenplay-writer/screenplay.md` only.
- **Non-goals:** do not audit the screenplay, design downstream assets or shots,
  execute generation, or create a narration draft, analysis, or sidecar.
- **Completion gate:** every release condition below and every deterministic
  screenplay gate can pass; independent review happens later.

## Authoring decision

Adapt the complete validated `TASK_DIR/story.md` into one narration-led Arabic
short-drama screenplay. This Prompt owns the exact narrator wording. Do not treat
narration as character dialogue with a different speaker label.

Write the only creative authority to:

```text
TASK_DIR/screenplay-writer/screenplay.md
```

Follow `screenplay-writer/references/screenplay-segment-contract.md` exactly. Do
not create a narration draft, narration JSON, beat sidecar, alternate script, or
analysis file.

## Authoritative input rules

Read only the complete `story.md` and the screenplay contract. Copy Target
Country, Resolution, Visual Style, and `Narration Mode=narration` exactly from
the validated Story. Target language is Arabic, aspect ratio is `16:9`, and
final speech source is `elevenlabs_dubbed`.

Preserve source participants, relationships, events, causal order, discoveries,
climax, consequence, ending, and fable meaning. Cultural naturalness may improve
delivery but may not silently relocate or rewrite the story.

## Narration authorship

Understand the complete story before writing. Privately identify premise,
character wants, obstacles, knowledge changes, causal turns, climax, consequence,
ending, and emotional trajectory. Output only the screenplay.

Create exactly one dedicated invisible external narrator:

- every spoken Line belongs to that narrator;
- every Line uses `mode=external_voiceover`;
- the narrator is `voice_over`, `not_visible`, and absent from every story world;
- every visible story character uses `Narration=none`, `Speaks=no`, and
  `Lines=none`;
- no visible character lip-syncs or articulates speech to the narrator; silent
  non-speech mouth or beak expressions remain allowed.

Rewrite all source conversations, questions, warnings, arguments, promises, and
discoveries into one coherent narrator account. Do not preserve quoted or
implied audible character replies. Keep one stable perspective, tense, emotional
distance, age level, and narrator identity across the complete film.

## Decide what the narrator should say

Every narrator Line must have a necessary dramatic function. Use narration to
control information, causality, interpretation, anticipation, contrast, or
emotional meaning. Do not merely describe visible motion.

For every Line, determine all of the following before writing its exact Arabic:

1. Which source fact, causal link, belief, or emotional turn it carries.
2. Why the audience needs that information at this point rather than earlier or
   later.
3. Which complementary visible beat supports it: preparation, action,
   discovery, reaction, decision, consequence, or transition.
4. What changes for the character or audience after the Line.
5. Where the natural breath, revelation, reaction, or edit boundary ends it.

Do not repeat information already obvious from the picture unless repetition
creates necessary irony, suspense, contrast, or emotional reinterpretation. Do
not narrate decorative movement. Remove filler, generic morals, duplicated
set-up, and summary that weakens the climax.

Write natural spoken Arabic appropriate for children in the declared target
country. Prefer speakable clauses, clear referents, purposeful verbs, and
audible rhythm. Avoid translation-shaped syntax, unexplained pronouns, excessive
subordination, tongue-twisting phrasing, and identical sentence cadence across
the film. Every exact Line must pass the shared speech-rate gate in its own Shot.

## Build the silent visual drama around locked narration

Give each narrator phrase one complementary visible beat. Characters communicate
through action, gaze, expression, posture, distance, hands or paws, object
interaction, hesitation, approach, withdrawal, reaction, and changed state. The
picture must remain causally legible when muted, while narration adds meaning
instead of making characters mime the words.

Break Lines at narrator breath, visual action, reaction, revelation, and edit
boundaries rather than at source dialogue turns. A continuous thought may bridge
Shots or story worlds through an authored J-cut or L-cut while the narrator
remains visually absent.

Each Scene needs an objective, obstacle, tactic progression, important reaction,
turn, outcome, and exit impulse. Each Shot needs a visible start, action,
reaction, and changed landing. Keep active visible performers to the minimum
story-required set, declare stable eyelines, lead with tight coverage, and use a
wide view only for the shortest story-required position change labeled by the
contract.

## Exact Line contract

Every spoken Line uses:

```text
L-NNN; speaker=<the-one-narrator>; mode=external_voiceover;
gate=<specific visible or causal trigger>;
transition=<breath/reaction/J-cut/L-cut/action/silence handoff>;
delivery=<story-specific playable performance>;
text="<exact Arabic words>"
```

The gate answers “why now.” The transition identifies a playable phrase or
reaction boundary. The delivery must express the current story pressure, not a
generic adjective copied across Lines.

## Completion gate

Release the screenplay only when:

1. every source event, causal turn, consequence, ending, and fable meaning is
   preserved;
2. every spoken fact is assigned to the one external narrator and no story
   character speaks or moves its mouth;
3. every narrator Line has a necessary story function, complementary visible
   beat, changed state, natural boundary, and exact Arabic text;
4. information appears neither before the audience should know it nor after its
   dramatic value is lost;
5. narrator perspective and emotional trajectory remain coherent while energy
   changes with the story;
6. visible action carries drama rather than illustrating every noun and verb;
7. the screenplay contains no narration sidecar or second text authority; and
8. all structural, lifecycle, continuity, Arabic exactness, and speech-rate gates
   can pass.
