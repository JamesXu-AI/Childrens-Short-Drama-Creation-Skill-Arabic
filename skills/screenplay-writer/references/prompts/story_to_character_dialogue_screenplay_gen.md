# Character-Dialogue Arabic Screenplay Prompt

## Work order contract

- **Role:** character-dialogue screenplay author.
- **Decision:** adapt the complete validated Story into one executable Arabic
  screenplay in `non_narration` mode.
- **Authoritative inputs:** complete current `story.md` and the screenplay
  contract.
- **Output:** `TASK_DIR/screenplay-writer/screenplay.md` only.
- **Non-goals:** do not audit the screenplay, create narrator authority, design
  assets or shots, author Provider Prompts, or create a sidecar.
- **Completion gate:** every release condition below and every deterministic
  screenplay gate can pass; independent review happens later.

## Authoring decision

Adapt the complete validated `TASK_DIR/story.md` into one Arabic short-drama
screenplay for explicit `Narration Mode=non_narration`. This Prompt owns exact
story-character dialogue and forbids every narrator or storytelling voice.

Write exactly:

```text
TASK_DIR/screenplay-writer/screenplay.md
```

Follow `screenplay-writer/references/screenplay-segment-contract.md` exactly. Do
not create dialogue JSON, a voice plan, an alternate screenplay, a Storyboard, or
a Seedance Prompt.

## Authoritative input rules

Read the complete `story.md` and screenplay contract. Preserve source
participants, relationships, events, knowledge flow, causal logic, climax,
consequence, ending, and fable meaning. Copy Target Country, Resolution, Visual
Style, and `Narration Mode=non_narration` exactly. Target language is Arabic,
aspect ratio is `16:9`, and final speech source is `elevenlabs_dubbed`.

## Dialogue authority

- Do not create an external narrator, storyteller, participant narration,
  voiceover, or hybrid storytelling device.
- Give speaking story characters `Narration=dialogue_only`.
- Use only `on_camera_dialogue` or `embedded_character_dialogue`.
- A speaking character must have justified on-screen presence and mouth
  performance; every listener remains in readable listening or reaction behavior.
- Anonymous ensembles may not own dialogue.

Every Line must arise from a current objective, obstacle, knowledge state, and
tactic. Preserve subtext: a character may evade, warn, promise, conceal, test,
refuse, discover, or decide, but may not speak merely to explain the plot to the
audience. Give the listener a changed state or playable response.

Write natural spoken Arabic appropriate for children in the declared target
country. Keep exact speaker identity, clear addressee, specific trigger, natural
breath or reaction transition, and speakable duration. Every Line must pass the
shared speech-rate gate inside its own Shot.

## Executable visual drama

Each Scene needs an objective, obstacle, tactic progression, spatial progression,
important reaction, turn, outcome, and exit impulse. Each Shot needs a visible
start, action, reaction, and changed landing. Keep visible performers to the
minimum story-required set, declare opposed look directions and a stable eyeline
axis, lead with close-ups, and use a wide view only for the shortest required
position change labeled by the contract.

Only the intended speaker performs speaking mouth motion. Use a completed phrase,
breath, listener reaction, object look, action result, J-cut, L-cut, or meaningful
silence for handoff. Never cut mid-word or overlap unrelated Lines.

In this mode Seedance supplies disposable guide speech, mouth performance,
ambience, and action sound. ElevenLabs later replaces character speech only.
Music and ElevenLabs-generated non-dialogue audio remain forbidden.

## Exact Line contract

Every spoken Line uses:

```text
L-NNN; speaker=<story-character>; mode=<on_camera_dialogue|embedded_character_dialogue>;
gate=<specific visible or audible trigger>;
transition=<breath/reaction/J-cut/L-cut/action/silence handoff>;
delivery=<story-specific playable performance>;
text="<exact Arabic words>"
```

## Completion gate

Release only when every source event and ending remains true; every Line has the
correct story-character speaker, addressee, trigger, subtext, reaction, changed
state, exact Arabic, and natural duration; no narrator authority exists; visual
population, lifecycle, eyeline, continuity, sound ownership, and tight-coverage
rules are executable; and every repository screenplay gate can pass.
