# Seedance Prompting Contract

## Select one operation

- `multimodal_reference`: make a new clip from named identity, location, state, or
  style references.
- `video_extension`: continue the approved predecessor in time.
- `text_to_video`: generate a deliberately reference-free shot when Storyboard
  authority is sufficiently explicit.

Do not blur these operations in one Segment.

## References

Declare every Storyboard provider token before its first use as
`@ImageN (English readable subject)` or `@VideoN (English readable subject)`.
All model-facing instructions are English; Arabic is permitted only for exact
spoken authority inside `{...}`. Follow every later token use immediately with
the same English readable noun in parentheses. Give each image or video a single
job: identity, appearance state, location, or recent temporal state. Internal
asset IDs mean nothing to the provider and are forbidden.

Do not treat a predecessor frame as identity authority. In `narration`, do not
submit a positive reference for the external narrator. In `non_narration`, no
narrator/storyteller reference may exist.

## Ordered guide-performance shots

Each Shot states exactly one English-labeled dominant camera behavior,
`Character Presence` lock, subject/action, setting/environment, and
lighting/tone, followed by disposable audible
guide-performance ownership, background ambience/action effects, listener response, and edit
landing. Never combine two camera-movement families in one Shot. Prefer natural
event order over exact time ranges.

Before Shot 1, state the exact visible-character economy, eyeline axis/screen
directions, and close-up-led policy from the Storyboard. Begin every beat
`Shot N: <Storyboard-authorized English shot size>.` Keep one story-active subject or one
speaker/listener pair visible whenever authority permits. Copy the exact
compiler-generated `Character Presence:` value into every Shot; never paraphrase
or weaken it. Preserve A/B screen
sides, opposed look directions, and the same camera side of the axis through
reverses. ECU/CU/MCU dominate. A medium-wide/wide/extreme-wide beat is legal only
as a literal `Position-change exception:` covering the shortest readable
entrance/exit/crossing/approach/retreat/mark-transfer interval before returning
tight.

Speech uses `{exact words}` and appears exactly once. The prompt must make these
facts unmistakable:

- speaker identity;
- absent external-narrator status in `narration`, or visible story-character
  status in `non_narration`;
- in `narration`, no Seedance audio and later ElevenLabs narration ownership; in
  `non_narration`, audible disposable guide-performance ownership and closed-mouth
  listeners;
- `external_voiceover` in `narration`, or on-camera/embedded-character dialogue in
  `non_narration`;
- the phrase/breath trigger and J-cut/L-cut or visual handoff;
- the exact ElevenLabs voice binding for the selected mode;
- how the later dubbed cue bridges the transition.

Never mix modes inside a Prompt: narration has one invisible narrator and no
speaking character; non-narration has visible character dialogue and no narrator.

## Seedance performance and downstream ElevenLabs dialogue

For `narration`, the audited Prompt runs with `generate_audio=false`; Seedance
produces picture only and exact ElevenLabs narration is added later over digital
silence. For `non_narration`, it runs with `generate_audio=true`: on-camera
speakers perform the exact Arabic guide line while Seedance creates original
ambience/action sound. After the complete picture set passes review, dubbing cuts
every generated character voice, verifies the cleaned native background, hard-mutes the complete mixed
Seedance track inside the dialogue cut, preserves it unchanged outside the cut,
and inserts the mapped ElevenLabs voice without retiming picture. ElevenLabs
generates speech only. The provider picture joins the later complete-set
`picture-review` checkpoint; it is not audiovisually reviewable or acceptable
before that set passes, dubbing finishes, and the audio gates complete. Generated
captions are forbidden.

## Extension safeguards

Use extension only for genuine continuous action or speech. Runtime may create a
white-model proxy from a predecessor solely for motion, pose, camera, timing, and
structure; current approved images continue to own identity, texture, costume,
location, and color. Strong coverage resets begin from current visual authorities
without predecessor media.

## Review

Before human confirmation, require the independent
virtual-production internal-audit record to match the exact Prompt, Storyboard,
and audit-ruleset hashes.

Reject wrong speaker, wrong mouth movement, narrator voice replacement after
dubbing, any surviving Seedance character voice, missing Seedance-native
dialogue-cut repair or authored native action effects, unnatural
dialogue-to-narration switching, clipped lines, paraphrase, duplicate subjects,
identity drift, text, logos, watermarks, continuity jumps, extension replay,
missing dubbing handoffs, decorative/extra characters, crowded full-cast staging,
ambiguous or reversed eyelines, lost close-up dominance, an unearned wider view,
or progressive quality degradation.
