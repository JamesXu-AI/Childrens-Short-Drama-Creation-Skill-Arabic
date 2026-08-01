# Arabic Short Drama Screenplay Prompt

## Task

Adapt the complete fixed-format `TASK_DIR/story.md` into one 16:9 dramatic
production screenplay for its declared target country. Preserve source participants,
relationships, events, causal logic, climax, consequence, and ending.

Obey the declared `Narration Mode`. In the default `narration` mode, create
one invisible external narrator who speaks every line while all story characters
remain silent and closed-mouth. Explicit `non_narration` mode uses character
dialogue only; it forbids an external narrator, character storyteller,
participant narration, and all storytelling delivery modes.

## Inputs

Read only:

- `TASK_DIR/story.md`;
- the title, complete Story, target country, visual style, resolution, and
  narration mode declared in that file's fixed contract;
- `screenplay-writer/references/screenplay-segment-contract.md`.

Do not take production requirements from conversation, and do not read or create
task metadata, a narrator JSON, a voice plan, a Storyboard, or a Seedance Prompt.

## Authoring decisions

### Preserve the story

Understand the premise, characters, wants, obstacles, beliefs, knowledge flow,
turns, climax, consequence, ending, and fable meaning before writing tables. Do not
output the analysis.

The target language is fixed to Arabic. The target country controls regional
naturalness, pronunciation, and cultural safety. It does not relocate or culturally rewrite the story unless
the source or user requests that change.

### Obey the narration mode

For `narration`:

- declare exactly one dedicated external narrator with `Narration=storyteller`;
- set every story character to `Narration=none`, `Speaks=no`, and `Lines=none`;
- author every spoken Line with the same narrator entity and
  `mode=external_voiceover`;
- stage that narrator as `Presence=voice_over`, `Appearance=not_visible`, never
  list the narrator as a visible Shot performer, and never bind visible mouth
  motion to narration; keep its Character Scene States `must_remain_absent` with
  absent incoming/outgoing diegetic presence; and
- make the silent characters communicate through action, gaze, expression, and
  reaction while their mouths remain closed.

For explicit `non_narration`, give every speaking story character
`Narration=dialogue_only` and use only `on_camera_dialogue` or
`embedded_character_dialogue`. Do not create a narrator, assign `storyteller` or
`both`, or use on/off-camera storytelling or external voiceover.

### Design narration as its own dramatic form

In `narration`, do not write a conventional dialogue screenplay and merely change
the speaker label to `narrator`. Recompose the source as a narration-led film:

1. Move every piece of spoken information—including source conversations,
   questions, warnings, arguments, promises, and discoveries—into the single
   external narrator's natural Arabic account. No story character retains a
   quoted or implied audible reply.
2. Give each narrator phrase one complementary visible beat: preparation,
   action, discovery, reaction, decision, consequence, or transition. The picture
   should add dramatic evidence instead of making a character mime the words.
3. Replace conversational speaker coverage with silent visual storytelling:
   eyes, posture, distance, hands/paws, object interaction, hesitation, approach,
   withdrawal, and changed state. Do not stage lip movement, whispering,
   muttering, shouting, singing, or turn-taking speech behavior.
4. Break Lines at narrator breath, visual action, reaction, revelation, and edit
   boundaries—not at the original characters' dialogue turns. A narrator Line may
   bridge Shots or worlds when one continuous thought benefits the finished edit.
5. Preserve character intention and conflict through playable behavior. A silent
   character must still pursue a tactic, receive information visually, react, and
   change the situation; silence must never reduce the Scene to decorative
   illustration.
6. Keep the narrator's perspective, tense, emotional distance, and voice identity
   coherent across the complete film. Vary energy with the action without turning
   the narrator into an on-screen participant or a second character.

Before writing tables, perform this narration adaptation mentally for the whole
story. Output only the resulting screenplay, not the analysis or a separate
narration plan.

### Separate narrative worlds

Treat framing and embedded story worlds as separate Environments and Scene chains.
In `narration`, the same invisible external narrator may continue across the
visual cut without any narrator body/reference. In `non_narration`, no narrator or
storytelling voice crosses the cut; character dialogue remains on camera.

### Author natural speech transitions

For every spoken line, author:

- exact speaker;
- delivery mode;
- visible or audible gate;
- natural transition from the preceding speech or silence;
- performance delivery;
- exact Arabic text.

Valid delivery modes:

```text
on_camera_dialogue
external_voiceover
embedded_character_dialogue
```

`narration` uses only `external_voiceover`. `non_narration` uses only
`on_camera_dialogue` or `embedded_character_dialogue`.

Use a completed phrase, breath, listener reaction, object look, action result,
J-cut, L-cut, or meaningful silence to change lines or speakers. Never cut in the
middle of a word or let unrelated lines overlap.

Only a `non_narration` on-camera speaker receives speaking mouth movement. During
`narration`, every visible character performs action or reaction with a closed
mouth.

The Storyboard will later implement these decisions, so write observable behavior:

```text
The external narrator begins after the fox settles at the gate. The fox keeps its
mouth closed, raises its eyes, and reacts to the narration. At the phrase boundary,
an L-cut carries the same invisible voice into the next world without introducing
any narrator image.
```

### Build executable drama

Each Scene has an objective, obstacle, tactic progression, spatial progression,
important reaction, turn, outcome, and exit impulse. Each Shot has a visible start,
action, reaction, and changed landing.

For `narration`, test every Scene with the picture muted: character objectives,
conflict, cause, reaction, and changed state must remain visually legible even
though the exact narrative explanation will later come from the external voice.

Apply one non-negotiable visual grammar to the whole screenplay:

1. **Few visible characters.** Keep the active frame to the minimum
   story-required performer set, normally one character or one speaker/listener
   pair. Preserve physically present cropped characters in lifecycle tables; do
   not crowd the Shot to prove they still exist. Do not invent decorative
   bystanders or full-cast reaction rows.
2. **Explicit eyeline axis.** For every interaction, write concrete marks,
   opposing facing/look directions, and addressee gaze so downstream direction can
   lock A/B screen sides and one camera side of the axis. The camera is never the
   addressee.
3. **Close-up-led coverage.** `close_up`, `extreme_close_up`, `reaction`, `insert`,
   and `pov` own speech, listening, recognition, hesitation, decision, emotion,
   breath, hands/paws, clues, wounds, and other story-bearing detail. Use `medium`
   only when a small shared action or two-person relationship cannot read tighter.
4. **One narrow widening exception.** `establishing` or `wide` is legal only for
   the shortest readable beat of a story-required entrance, exit, crossing,
   approach, retreat, handoff between marks, or other consequential position
   change. Prefix `Blocking / Movement` with `position-change exception:` and
   identify the start mark, path, landing mark, and the tight attention target
   that follows.

A Scene opening, new Segment, attractive environment, scale, atmosphere, number of
characters physically present, continuity proof, or desire for visual variety does
not justify a wider view.

### Timing and sound

A Scene Unit is 4–15 seconds. Total runtime is at most 240 seconds. Every exact
line must fit the strict shared speech-rate gate in its own Shot, not merely in the
total Scene Unit. Allow time for
preparation, exact speech, listener reaction, and transition.

Author exact Arabic speech for immediate replacement with mandatory ElevenLabs
final speech. In `non_narration`, character lines also direct Seedance mouth
performance, Seedance owns ambience and action sound, and the mixed track is
muted in dialogue intervals and preserved elsewhere. In `narration`, every
visible character remains closed-mouth, Seedance generates no audio, `Sound
Effects Audio Source` is `none`, and exact ElevenLabs narration plays over digital
silence.
Every spoken line must contain Arabic
script and no Latin letters. Only for `non_narration`, author one continuous
Seedance-native ambience design and every story-motivated native action effect. In
replacement mode,
Seedance guide speech is disposable and must be removed; ElevenLabs generates
dialogue only and music remains forbidden.
Continuity Boundary `Audio Handoff` cells own cross-Segment ElevenLabs voice
handoffs and the return from an embedded tale.

### Character lifecycle

Author the complete Character Scene States lifecycle before release. Separate
physical presence from current frame visibility. Carry a present character through
later Units until an explicit exit. In `narration`, the external narrator remains
`absent_from_location` in every world while its voice remains authoritative.

Keep all `Kind=individual` characters plus all `Kind=anonymous_ensemble` closed
roster groups within eight visual role types; one ensemble entity counts once
regardless of its member-type count. Never turn a silent individual into a group or
a speaking individual into a different class merely because of dialogue; `Kind`
alone owns that classification. Preserve source-required and speaking roles first.

## Output

Write exactly:

```text
TASK_DIR/screenplay-writer/screenplay.md
```

Follow `screenplay-segment-contract.md` exactly. Do not emit JSON, YAML, analysis,
or a second screenplay representation.

## Release gate

Release only when:

1. every source event and ending remains true;
2. target country, Resolution, Visual Style, and Narration Mode exactly match
   `story.md`, while fixed target language `Arabic`, `16:9`, and
   `elevenlabs_dubbed` speech are explicit;
3. every line has one speaker, valid delivery mode, natural transition, exact text,
   listener response, and changed state;
4. `narration` keeps one external narrator identity/voice, while
   `non_narration` contains no narrator/storyteller authority;
5. framing and embedded worlds are spatially and causally distinct;
6. no off-camera narration drives a visible character's mouth;
7. all entrances, exits, gaze, action, sound, duration, and boundaries are
   reachable; and
8. the complete screenplay reads naturally aloud in the target language; and
9. the few-character, eyeline-axis, close-up-led grammar is explicit, tight views
   dominate, and every wide view carries a concrete position-change exception; and
10. the full screenplay speech-rate gate passes every Line before release.

In `narration`, additionally require exactly one visually absent narrator,
only `external_voiceover` Lines from that narrator, and no speaking story
character or visible mouth performance.
