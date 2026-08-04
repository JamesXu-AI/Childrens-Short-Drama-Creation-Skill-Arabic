# Arabic Short Drama Previsualization

First apply the shared
[Prompt Design Standard](../../references/prompt-design-standard.md). This
department authors one Storyboard; later review and execution remain separate.

## Work order contract

- **Role:** previsualization director and Storyboard author.
- **Decision:** translate released upstream authority into the one complete,
  executable Storyboard.
- **Authoritative inputs:** current Story, screenplay, production-design plan,
  and visual asset catalog.
- **Output:** `TASK_DIR/previsualize-cinematography/storyboard.md` only.
- **Non-goals:** do not audit the Storyboard, write Segment Provider Prompts,
  generate media, rewrite story meaning, or create a companion representation.
- **Completion gate:** the complete Storyboard validator passes and downstream
  independent review remains a separate invocation.

Follow
[Arabic Short Drama Production Standard](../../references/arabic-short-drama-production-standard.md)
and
[Human-in-the-Loop Guided Workflow](../../references/human-in-the-loop-guided-workflow.md).
When choosing shot size, lens, camera placement, composition, lighting, or movement,
read [Cinematography and Visual Design](references/cinematography-and-visual-design.md).

This department owns Storyboard semantics and validation. The root Skill selects
this department after upstream release; no Python stage registry routes it.

## Inputs and output

Read `TASK_DIR/story.md`, the approved screenplay, current production-design plan,
and `workspace/assets/assets.json`. Release exactly:

```text
TASK_DIR/previsualize-cinematography/storyboard.md
```

Do not create Storyboard JSON, compile manifests, narration plans, voice plans,
translation traces, or a second Storyboard representation.

## Authority

Preserve every screenplay event, Shot, exact line, speaker, delivery mode, natural
speech transition, listener reaction, mouth behavior, framing/embedded-world
boundary, character state, sound cue, and ending.

The Storyboard owns final direction, performance, camera, lighting, edit,
Generation Segment packing, reference inclusion/omission, and continuity. It does
not rewrite story meaning.

## Project visual doctrine

Direct the complete Storyboard around three linked priorities:

1. **Few visible characters:** normally isolate one story-active subject or one
   speaker/listener pair. Keep other physically present roles continuous outside
   the crop or, when it helps spatial continuity, as an explicitly authorized
   passive partial foreground edge; never widen just to display the roster.
2. **Explicit eyeline axis:** every interaction Segment states A/B screen sides,
   opposed look directions, the axis line, and the camera side. Preserve them in
   every reverse; cross only through a visible neutral move or motivated
   re-establishment.
3. **Close-up-led coverage:** ECU/CU/MCU must dominate. Medium is secondary.
   MWS/WS/EWS is legal only during the shortest readable portion of a
   story-required entrance, exit, crossing, approach, retreat, transfer between
   marks, or other consequential position change, and must be labeled
   `position-change exception:` before returning tight.

Keep three role layers separate in every internal Shot:

1. **Story presence:** the Character Segment State row says whether the character
   remains in the Location; it never implies current-frame visibility.
2. **Primary picture subject:** `Required Visible Shots` and `Visible Character
   Economy` name the performer or reaction the audience must read.
3. **Passive spatial continuity:** `Allowed Occlusion` may authorize an off-crop
   hold, named occluder, or cropped body/wardrobe/prop edge with exact placement.
   A partial edge has no face, gaze, new action, reaction, or competing
   performance and does not become another primary subject.

Never compile `must_remain_present` into full visibility in every Shot. Never
compile a permitted passive fragment into a required fragment: the downstream
Prompt may keep it completely outside the crop.

## Speech transition design

Author `## Speech Transition Plan` in `storyboard.md`. Cover every screenplay line
once and state:

- speaker and exact delivery mode;
- physical or audible trigger and phrase/breath boundary;
- listener reaction and every visible mouth state;
- J-cut, L-cut, action cut, reaction cut, or silence handoff;
- voice identity, acoustic perspective, ambience crossfade, and music behavior;
- framing-world/embedded-world visual handoff; and
- the exact Segment and Ordered Shot that execute the transition.

When `Narration Mode=narration`, copy that mode into Project Direction, keep
the sole external narrator visually absent in every Segment, omit any positive
narrator image binding, and direct every visible story character not to lip-sync
or articulate speech to the narrator while acting and reacting. Natural silent
smiles, surprise, breathing, crying, and other non-speech mouth or beak expression
remain allowed. Build coverage around the silent visual
beat that complements each narrator phrase—action, discovery, reaction, decision,
consequence, or transition—not around imaginary character speaker turns. Use
narrator breath and semantic boundaries to time reaction Shots, inserts, J/L cuts,
world changes, and Segment boundaries, while preserving one voice trajectory
across the complete film. When `Narration Mode=non_narration`,
omit any narrator and direct only on-camera story-character dialogue and mouth
performance. Storytelling and voiceover delivery modes are forbidden in that mode.

## Workflow

1. Read all upstream authorities and build one semantic model of the finished film.
2. Compile screenplay Character Scene States before choosing coverage.
3. Direct every spoken line as
   `trigger -> preparation -> exact line -> listener response -> changed state ->
   edit/audio handoff`.
4. Apply the project visual doctrine and keep tight attention dominant; wide Shots
   are only brief, labeled position-change exceptions.
5. Keep one dominant camera move per Shot.
6. Separate framing and embedded Location state chains.
7. Pack Shots into 4–15 second Generation Segments. Split when visible and absent
   reference requirements conflict or a natural speech boundary improves execution.
8. Bind every visible performer image. In `narration`, omit positive image/video
   references for the absent external narrator while retaining its entity ID for
   later ElevenLabs resolution; in `non_narration`, create no narrator binding.
9. Resolve every Segment boundary, audio bridge, ambience handoff, predecessor
   dependency, and return to a prior Location.
10. Validate:

```text
./scripts/repo.py run skills/previsualize-cinematography/scripts/validate_storyboard.py \
  --task-dir TASK_DIR
```

11. Reread the complete Storyboard as director, performer, editor, sound designer,
    continuity supervisor, and Seedance prompt author.

Require the returned full `speech_rate_gate.status=PASS`. It covers every
screenplay Line exactly once using the actual Segment-local speech window.

## Hard rules

- Fixed aspect ratio is `16:9`.
- Exact speech appears once in its owning Ordered Shot.
- Only the active on-camera speaker receives speaking mouth movement.
- Off-camera storytelling never drives an embedded character's mouth.
- Every speaker/mode switch has a playable trigger, phrase boundary, reaction, and
  sound/edit handoff.
- In `narration`, every speech cue's speaker ID is the sole external narrator and
  every story character remains `Speaks=no`; labeling a character line
  `external_voiceover` does not make it legal.
- The narration-mode external narrator receives no positive image binding.
- Frames use the fewest story-active visible characters; physical presence alone
  never forces full-cast coverage.
- Every `must_remain_present` role that is not required visible in all internal
  Shots has an explicit off-crop, occluder, or passive-partial allowance; story
  presence never silently becomes all-Shot visibility.
- Every interaction Segment declares and preserves one eyeline axis.
- ECU/CU/MCU dominate; every MWS/WS/EWS is a brief labeled
  `position-change exception:` and never decorative coverage.
- Every final Prompt requirement must already be legible in `storyboard.md`.
- Plans are not observations. Review generated video separately.

Stop after releasing and validating `storyboard.md`.
