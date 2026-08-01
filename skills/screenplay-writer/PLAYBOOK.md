# Arabic Short Drama Screenplay Writer

First apply the shared
[Prompt Design Standard](../../references/prompt-design-standard.md). This
Playbook adds only screenplay-specific responsibilities.

## Prompt router

| Invocation | Prompt | One output |
| --- | --- | --- |
| Narration screenplay authoring | `references/prompts/story_to_narration_screenplay_gen.md` | canonical `screenplay.md` |
| Character-dialogue screenplay authoring | `references/prompts/story_to_character_dialogue_screenplay_gen.md` | canonical `screenplay.md` |
| Narration dramaturgy audit | `references/prompts/narration_dramaturgy_review.md` | review receipt |
| Narration screenplay repair | `references/prompts/narration_screenplay_repair.md` | revised canonical `screenplay.md` |

Select one row per invocation. An author never approves its output; an auditor
never edits it.

Use only repository-local references, scripts, providers, and ordinary tools.
Follow
[Arabic Short Drama Production Standard](../../references/arabic-short-drama-production-standard.md)
and
[Human-in-the-Loop Guided Workflow](../../references/human-in-the-loop-guided-workflow.md).

This department owns the internal `scripts/story_contract.py` and its validators;
the shared package must not duplicate that implementation or route this stage.

## Input and output

Read:

```text
TASK_DIR/story.md
```

Before authoring, read
[Story Input Contract](references/story-input-contract.md) completely and validate
`story.md` with `scripts/build_screenplay.py input`. Read the story title, complete Story,
`Target Country`, `Resolution`, `Visual Style`, and `Narration Mode` only from
that file. Do not use conversation defaults or create a separate intake form.

Write exactly:

```text
TASK_DIR/screenplay-writer/screenplay.md
```

Select exactly one mode-owned authoring Prompt from validated `story.md`:

- for `narration`, read
  [Narration-First Arabic Screenplay Prompt](references/prompts/story_to_narration_screenplay_gen.md);
- for `non_narration`, read
  [Character-Dialogue Arabic Screenplay Prompt](references/prompts/story_to_character_dialogue_screenplay_gen.md).

Also read the
[production-script contract](references/screenplay-segment-contract.md) completely
before authoring. Never combine the two mode Prompts.

## Ownership

Own story-faithful dramatic adaptation, exact speech, delivery mode, natural speech
transition, character objectives, visible action and reaction, staging, gaze,
framing/embedded-world separation, sound events, timing, and continuity.

Do not choose asset IDs, appearance design, detailed cinematography, provider
parameters, Storyboard implementation, or Seedance Prompt wording.

## Visual writing doctrine

Write for few-character, explicit-axis, close-up-led execution:

- retain every story-required character, but keep each Shot's active visible
  performers to the minimum needed for its dramatic change—normally one character
  or one speaker/listener pair;
- do not invent decorative bystanders, gather the cast into a frontal master, or
  mark every physically present character `visible_every_shot`; a crop is not an
  exit;
- for every interaction, make `Gaze / Addressee` and `Blocking / Movement`
  sufficient for cinematography to lock A/B screen sides, opposed look directions,
  marks, and a stable eyeline axis;
- default `Scale / View` to `close_up`, `extreme_close_up`, `reaction`, `insert`,
  or `pov`; use `medium` only for an indispensable small shared action; and
- use `establishing` or `wide` only for the shortest beat that must show a
  story-required entrance, exit, crossing, approach, retreat, transfer between
  marks, or other consequential position change. Prefix its `Blocking / Movement`
  with `position-change exception:` and return the next dramatic attention to a
  tight view.

## Storyteller rules

Obey `Narration Mode` from `story.md`:

- `narration` is the default. Use exactly one invisible external narrator for
  every spoken Line. Stage that narrator only as `voice_over`; every visible story
  character uses `Narration=none`, `Speaks=no`, and no narrator-synchronized or
  speech-like articulation. Silent expressive mouth or beak movement is allowed
  when it reads as reaction rather than dialogue.
- `non_narration` is opt-in. Story characters may speak dialogue on camera, but
  no external narrator or character storyteller exists; storytelling delivery
  modes and `Narration=storyteller/both` are forbidden.

Every spoken line uses:

```text
L-NNN; speaker=<entity>; mode=<delivery-mode>; gate=<visible/audible trigger>;
transition=<breath/reaction/J-cut/L-cut/action/silence handoff>;
delivery=<performance>; text="<exact Arabic words>"
```

Valid modes:

```text
on_camera_dialogue
external_voiceover
embedded_character_dialogue
```

`narration` permits only `external_voiceover`; `non_narration` permits only
`on_camera_dialogue` and `embedded_character_dialogue`.

For `narration`, adapt the drama before filling tables; do not write character
dialogue and relabel it as narrator speech. Transfer all linguistic information to
one coherent narrator perspective, then rebuild every character exchange as
playable silent action, gaze, expression, object interaction, spatial behavior,
reaction, and changed state. Break narrator Lines at breath, visual action,
reaction, revelation, and edit boundaries rather than at source dialogue turns.
The film must remain dramatically legible with the picture muted, while narration
adds meaning instead of describing characters who mime the words.

Every transition must be playable and natural. Finish a phrase before a visual
world change unless the authored J/L cut deliberately carries the same voice.
Give the listener a readable reaction. State whose mouth is active and keep every
other visible character in listening or reaction behavior.

In `narration`, split Scene Units only at natural narrator phrase/action/world
boundaries; the narrator remains absent across every Segment.

## Narration authorship and independent review

For `narration`, exact narrator wording is a dedicated first-class screenplay
task. The narration Prompt must decide what information is spoken, why the
audience needs it at that point, which complementary visible beat supports it,
and what changes after it. TTS and dubbing never author narration.

After all structural screenplay gates pass, run the separate
[Independent Narration Dramaturgy Review](references/prompts/narration_dramaturgy_review.md).
It audits every Line for story fidelity, causal information order, line/visual-
beat function, Arabic oral naturalness, narrator perspective and arc, and
nonredundant speakability. `APPROVED` requires all six dimensions to pass.
`REVISE` returns concrete findings and ends the audit; it never rewrites. A
separate
[Narration Screenplay Repair](references/prompts/narration_screenplay_repair.md)
pass updates the same canonical `screenplay.md`; no
narration plan, review file, JSON sidecar, or alternate text authority may be
created. Any screenplay change invalidates the old receipt and requires fresh
structural and narration review.

## Workflow

1. Read the complete Story and determine premise, relationships, knowledge flow,
   causal turns, climax, consequence, ending, and implied fable meaning.
2. Preserve the source. Improve only performance, pacing, legibility, and
   filmability unless the user authorizes a rewrite.
3. Copy target country, Visual Style, Resolution, and Narration Mode exactly from
   `story.md`, and record fixed target language `Arabic`, `16:9`, and
   `elevenlabs_dubbed` speech in Production Information.
4. Define every character once. In `narration`, add one dedicated invisible
   narrator and give all story characters `Narration=none`; in
   `non_narration`, use `dialogue_only` for speakers and forbid narrator authority.
5. Separate framing and embedded story locations and population.
6. Author Scene-wide character lifecycles before Shot rows. A crop is not an exit.
7. Write only Shots that create or reveal a dramatic change, using the
   few-character, explicit-axis, close-up-led doctrine above.
8. Give every spoken line a trigger, delivery mode, natural transition, exact
   Arabic-script text without Latin letters, listener response, and changed state.
9. Use Continuity Boundary `Audio Handoff` cells to carry exact J/L cuts, breaths,
   ambience crossfades, and returns between narrative layers.
10. Keep project-wide visual role types at eight or fewer.
11. Run:

```text
./scripts/repo.py run skills/screenplay-writer/scripts/build_screenplay.py input --task-dir TASK_DIR
./scripts/repo.py run skills/screenplay-writer/scripts/build_screenplay.py build --task-dir TASK_DIR
./scripts/repo.py run skills/screenplay-writer/scripts/build_screenplay.py check --task-dir TASK_DIR
./scripts/repo.py run skills/screenplay-writer/scripts/build_screenplay.py role-asset-scope \
  --task-dir TASK_DIR
```

12. Require `speech_rate_gate.status=PASS` for the complete screenplay. A fast
    line must be shortened or given more Shot time before downstream work.
13. For `narration`, require the independent dramaturgy receipt after structural
    gates and before Storyboard release.
14. Reread the screenplay as one film. Validator success does not prove that a
    speech transition feels natural.

Release only after all checks pass and the screenplay has no filler, speaker
confusion, voice reset, unmotivated overlap, narration mouth error, or unexplained
world-state reset; no wide Shot lacks a position-change exception and tight
attention remains the dominant coverage.
