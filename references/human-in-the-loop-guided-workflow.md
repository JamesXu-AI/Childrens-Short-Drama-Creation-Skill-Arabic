# Human-in-the-Loop Guided Workflow

## Interaction model

Treat the conversation as the director's control surface. The human describes
creative intent in ordinary language; the agent writes it into the fixed
`story.md` contract and translates it into Story,
Screenplay, production-design, Storyboard, Segment Prompt, reference, continuity,
review, and postproduction changes internally.

Do not turn the collaboration into a form-filling exercise or ask the human to
edit the `story.md` table. Internal formatting, validation, dependency repair, and
artifact maintenance should remain quiet unless they produce a blocker or require
a real creative choice.

When reporting progress, use one compact pattern:

```text
当前结果：
下一步建议：
你可以修改：
请确认：
```

Before all first-pass Segment Prompts exist, the full Prompt/speech-rate gate
passes, and the independent Prompt audit records are current, pause only when:

1. a material creative choice cannot safely be inferred; or
2. a destructive overwrite is about to occur.

The formal Segment human loop begins only after that full gate. From then on,
pause before each video attempt and after each completed attempt.

Do not require a separate approval for every internal document, validator, JSON
file, or department handoff.

## Workflow discipline

The declared production sequence is executable authority, not a user preference
that must be reconfirmed. When a requested downstream result is missing an upstream
artifact, create and validate the missing non-media prerequisites in sequence.
Never bypass screenplay, production-design, Storyboard, Prompt-materialization,
virtual-production's separate internal Prompt audit, or their release gates.

Keep the task isolated to the current repository, its explicit `TASK_DIR`, and the
current repository's `assets/`. Never search another project, prior project copy,
sibling runtime, or Git recovery data for a creative artifact, even when the title
or story matches. Codex may reuse an existing current-repository asset after its
semantic-review Prompt confirms that it satisfies the current task authority. No
separate human approval is required unless reuse would introduce a material
creative choice absent from upstream authority.

Do not ask the human to repeat or reconfirm a workflow rule or direction already
established in the conversation or this repository. Continue through deterministic
non-media prerequisites automatically. Pause only at the gates listed below or when
a genuinely material creative choice cannot be inferred safely.

## Natural-language direction

Accept directions such as:

> 第二个视频从小鹿从树后走出开始，开头淡化一点，所有角色都要在场。

Translate that request internally into the affected opening transition, Shot
action, staging, character-presence requirements, story-world continuity, references,
and Segment Prompt. Repair only affected downstream artifacts, validate them, and
return a revised compact next-step plan. Never ask the human to edit a JSON field,
hash, ledger, or internal artifact path.
Interpret “all characters remain present” as diegetic presence unless the user
explicitly requires simultaneous visibility. Preserve off-screen continuity and
the declared eyeline axis; do not widen into a full-cast composition. When spatial
continuity benefits, the Storyboard may authorize a faceless, actionless cropped
foreground edge without turning that role into a primary performer; the Prompt
may still choose the stricter fully off-crop result. A visible
entrance may use only the shortest labeled `position-change exception:` before
returning to tight coverage.

The human may change story, dialogue, character appearance, performance, story-world
design, population, camera, lighting, sound, transition, duration, reference,
Segment order, or delivery at any point.

## Before every video attempt

Before each new Segment, regeneration, or retry, state only what the human needs
to direct it:

```text
生成前
要生成：第几个视频 / Segment
怎么开始：转场、起始画面和角色在场情况
这段发生什么：动作、对白、叙述方式和场景状态
怎么结束：落点和与下一段的衔接
生成成功后下一步：
你可以修改：
请确认是否生成这一个视频：
```

Mention any auxiliary generated continuity proxy if it causes another provider
call. Keep exact prompts, hashes, validation records, and provider payloads
internal unless the human asks to inspect them.

“Internal” does not mean “persist everything.” Virtual production keeps only the
authored Prompt before generation. It derives the resolved transport plan from the Storyboard
execution plan in memory, keeps one mutable submission record only while a provider
attempt is active, and reduces a successful Segment to `video.mp4`,
`last-frame.png`, and `production-record.json`. Do not create request/response/poll
sidecars, copied Prompts, artifacts manifests, generation state, or summary files.
The deterministic
`.pending/virtual-production/prompt-audits/segment-NNN.json` PASS record is the
single exception needed to prove that the exact Prompt passed the independent
internal gate; it is technical state, not human approval or creative authority.

Pause. One confirmation authorizes exactly one attempt for one not-yet-generated
Segment. It does not authorize a later Segment or a retry. “继续到结束” also does
not pre-authorize future video calls.

The execution command must name the confirmed Segment through
`--human-confirmed-segment SEGMENT_ID`. This is an ephemeral runtime assertion,
not a persisted approval record.

## After every video attempt

After each Seedance provider result succeeds, publish its immutable source and last
frame as `PICTURE_GENERATED`. Virtual production creates no final speech. Before
every adjacent successor enters preflight, issue the video-review-owned
`predecessor-continuity` Codex work order. Codex must watch the complete exact prior
attempt, inspect its last frame, then read the successor Prompt, Storyboard,
resolved bindings, and visual references. File existence or a technical probe
never counts as observation. `NO_ISSUES` unlocks only that successor attempt;
`REVISE_SUCCESSOR_PROMPT` requires Prompt revision, rematerialization, and fresh
audit; `REGENERATE_PREDECESSOR` blocks the successor and requires a freshly
confirmed retry. An independent successor still receives this quality and handoff
review, but the prior picture is not passed to Seedance unless the Storyboard
explicitly declares predecessor media. Continue the one-attempt human loop until
every current Storyboard Segment has a technically valid picture source.

Then let the root Skill run the declared departments in this exact order:

1. **Complete picture review.** `video-review` watches every full immutable source,
   every last frame, and every visual seam. It first judges the observed story,
   action/reaction logic, performance, rhythm, space, and edit flow as an audience
   experience; it then compares only immutable story, identity, continuity, and
   successor-state requirements with the Storyboard. Semantically equivalent
   blocking, framing, timing, cuts, and landing compositions pass. Only a material
   picture defect that cannot be preserved through a cheaper downstream repair
   returns to virtual production. Dubbing remains closed until the complete set
   receives `NO_ISSUES`.
2. **Dubbing.** The separate `dubbing` department reads the complete Storyboard,
   all actual pictures, and all execution records before selecting final phrase
   wording, placement, pace, pauses, and evidence-backed timing overrides. The
   Storyboard words are reference text; the model may faithfully adapt them for
   natural Arabic and the latest picture while preserving story meaning, speaker,
   mode, and cue order. The validated dubbing script then owns final recording and
   subtitle text. In `narration`,
   require a video-only Seedance source,
   reject any Seedance audio stream, and align final ElevenLabs Arabic natural
   phrases to the real action and Storyboard windows over digital silence. In
   `non_narration`, require
   Seedance native audio, remove the union of detected character speech and
   complete Storyboard dialogue windows, hard-mute the mixed track in those
   intervals, preserve Seedance-native ambience and action sound unchanged
   outside them, and align final ElevenLabs Arabic natural phrases to the detected
   Seedance mouth-performance window.
   ElevenLabs generates Arabic dialogue only. It may not generate ambience,
   action sound, Foley, animal sounds, music, room tone, or other non-dialogue
   audio. Record every reference-to-final wording adaptation and every deviation
   from Storyboard timing for review. Never change story facts, speaker, delivery
   mode, line order, or picture.
3. **Complete audio/AV review.** `video-review` watches every dubbed clip at normal
   speed, checks exact speech, voice identity, pace, synchronization, mouth
   ownership, silence/native-background policy, and seams, then opens the Segment
   acceptance decision.

After the audio and voice-identity gates pass, inspect the complete dubbed video
with sound, run the applicable technical and audiovisual review, then report:

```text
生成后
已生成：
结果和检查：
与计划的差异：
下一步建议：
你可以选择：接受 / 修改后重做 / 原样重试 / 暂停
请确认下一步：
```

For every Segment containing speech, the audiovisual review must compare
each ElevenLabs-dubbed speaker against the approved character voice reference. Report and
block on timbre/register/age/texture/accent drift, forbidden squeak or helium
effects, missing reference media, unreadable speech evidence, or a failed
voice-identity gate. Technical PASS never replaces listening at normal speed.

Pause for the current Segment's acceptance decision even when its complete
audiovisual review returns `NO_ISSUES`. Audio failure, missing voice evidence, or
rejected dubbing blocks current-Segment acceptance and final assembly, but does
not invalidate an already reviewed picture. Picture failure returns only the
affected attempt to virtual production and requires a freshly confirmed retry.

## No automatic retry

Never automatically retry a create failure, moderation failure, terminal provider
failure, missing output, review failure, or continuity failure. Explain the
problem briefly, propose the smallest repair or an unchanged retry, and ask for a
fresh confirmation.

## Minimal internal state

Retain only current creative authorities, reusable final assets, accepted Segment
media, compact resume records, the thin protocol's append-only technical event
stream, and final deliverables. Use command output for validation and `story.md`
for story and production-input authority. The protocol may persist only action ID,
direct-input digest, command digest, technical exit status, and human decision in
`.pending/workflow/events.jsonl`; an input or command change makes an older
decision inapplicable. Do not create other approval JSON, confirmation receipts,
review reports, compatibility packets, visual-spec companions,
location-continuity copies, or extra checkpoints. The event stream never stores
story, dialogue, shots, Prompts, command output, or a parallel creative plan.

For a pending Segment, retain one exact Prompt and its current deterministic Prompt
audit record; Storyboard remains its plan.
For a successful image, keep the final image and its one reuse brief; do not keep
duplicate Prompt/request/response sidecars. Provider polling and diagnostic files
may remain only for an active or failed attempt when they are needed to resume or
diagnose it.

## Completion

After every accepted clip, propose the next clip or the final assembly plan. Render
final masters only after the human confirms that plan. Work is complete only when
the human accepts the verified deliverables or explicitly stops; `PASS`,
`NO_ISSUES`, `GENERATED`, and `FINAL_MASTER_READY` never replace human acceptance.
