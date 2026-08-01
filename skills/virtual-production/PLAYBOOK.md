# Virtual Production

Read the repository [Arabic Short Drama Production Standard](../../references/arabic-short-drama-production-standard.md), the [Storyboard Contract](../previsualize-cinematography/references/storyboard-contract.md), the generation-time [Seedance 2.0 Prompt Authoring Contract](references/seedance-2-prompt-authoring-contract.md), [Engineered Prompt Guidance](references/natural-language-seedance-prompt.md), [Seedance Prompting Contract](references/seedance-2-prompt-guide-contract.md), the department's separate internal [Prompt Audit Contract](references/seedance-2-prompt-audit-contract.md), and the internal [ElevenLabs Segment Audio Contract](references/elevenlabs-segment-audio-contract.md).

This department owns `workflow.py`, `scripts/generation/seedance.py`, and
`scripts/generation/dubbing/`. They may depend on shared contracts, Provider
transport, and ElevenLabs; the shared package must not contain their algorithms.

## Authority

Compile each approved `Generation Segment` in:

```text
TASK_DIR/previsualize-cinematography/storyboard.md
```

to exactly one model-facing file:

```text
TASK_DIR/.pending/virtual-production/seedance-segment-scripts/segment-NNN.md
```

Do not create a companion creative JSON file. Provider requests, attempt records,
hashes, QC manifests, and delivery manifests may be JSON because they record
runtime facts rather than story meaning.

## Prompt compilation

Apply the Prompt Authoring Contract before and during composition. First resolve
the operation, map atomic references, and confirm all eight core elements from
Storyboard authority. Missing or conflicting information returns upstream; do
not draft around it or silently fill it.

The Segment Prompt is the complete instruction Seedance sees. Its entire
model-facing prose must be Arabic. Latin letters are forbidden except inside the
provider's required `@ImageN` and `@VideoN` reference tokens. It must:

- use the ordered sections `الإعداد العام وخريطة المراجع:`, exact per-Shot
  blocks, and `الجودة والقيود:`;
- declare every Storyboard reference token before first use and give each token one
  readable responsibility; write `@ImageN (readable subject)` or
  `@VideoN (readable subject)` and follow every later token use immediately with
  a readable noun in parentheses;
- reproduce the Storyboard operation, ordered internal shots, framing, action,
  blocking, gaze, light, narration-mode speech/mouth behavior, and landing state;
- before Shot 1, translate the Storyboard direction faithfully under the exact
  Arabic labels `اقتصاد الشخصيات الظاهرة:`,
  `محور النظرات واتجاه الشاشة:`, and
  `تغطية تقودها اللقطات القريبة:`; keep the actual frame to the fewest story-active
  subjects and preserve A/B screen sides, opposed looks, axis line, and camera
  side;
- begin each beat `اللقطة N: <Arabic rendering of the exact Storyboard shot_size>.`;
  ECU/CU/MCU must dominate,
  and any MWS/WS/EWS beat must repeat the literal
  `position-change exception:` with its start mark, path, landing mark, changed
  relation, and tight return;
- state exactly one `سلوك الكاميرا المهيمن:`, `الشخصية والفعل:`,
  `المكان والبيئة:`, and `الإضاءة والنبرة:` field in every Shot;
  select only one dominant camera family;
- name the exact speaker for each line and put the exact Arabic words once in
  `{braces}`; in `narration`, forbid all Seedance audio, reserve the invisible
  narrator's line for later ElevenLabs delivery, and keep every visible mouth
  closed; in `non_narration`, require an on-camera story-character speaker's
  disposable guide performance to drive authored mouth motion and forbid
  narrator/voiceover cues; remove every generated voice after generation;
- state whether the speaker is the absent external narrator in `narration` or a
  visible story character articulating dialogue in `non_narration`;
- carry the Storyboard transition trigger: phrase or breath boundary, listener
  reaction, mouth behavior, J-cut/L-cut or visual handoff, voice continuity, and
  later ElevenLabs dubbing bridge;
- in `narration`, keep the external narrator absent and bind no positive narrator
  image/video; in `non_narration`, include no narrator or storytelling transition;
- preserve exact 16:9 composition and use the exact mode-selected audio directive:
  - `narration`:
    `صوت سيدانس: ممنوع؛ يولّد سيدانس الصورة فقط من دون أي مسار صوتي أو كلام أو أجواء أو مؤثرات أو موسيقى؛ يُضاف التعليق العربي الدقيق لاحقًا من إليفن لابز مع بقاء أفواه جميع الشخصيات المرئية مغلقة، وتُمنع الترجمات.`
  - `non_narration`:
    `صوت سيدانس: ينشئ المسار الصوتي الأصلي الكامل للأجواء والحركة، وتنطق الشخصية المرئية الحوار العربي لتوجيه حركة الفم؛ بعد التوليد يُحذف كل صوت شخصيات ويُستبدل بالحوار العربي الدقيق من إليفن لابز، وتُمنع الموسيقى والترجمات.`;
- state the screenplay's exact approved Visual Style; resolution is supplied as
  the selected provider parameter and defaults to 1080p only when not overridden;
- forbid generated captions, paraphrased speech, duplicate characters, identity
  drift, decorative bystanders, unauthorized full-cast composition, reversed or
  ambiguous eyelines, unmotivated widening, unexplained
  appearance/disappearance, logos, and watermarks.
- finish with the exact quality and anti-distortion fallback owned by
  the internal Prompt Audit Contract.
- contain no Latin prose, English headings, English camera terms, English
  character/location names, or English negative constraints; translate product
  names as `سيدانس` and `إليفن لابز`.

Use natural event order, not provider-facing second ranges. Internal timing remains
derived from the Storyboard for subtitle and edit math.

## Validate and execute

Author every Segment Prompt before opening the human loop. Then validate the
complete Prompt set:

```bash
./scripts/repo.py run skills/virtual-production/scripts/validate_segment_scripts.py validate \
  --task-dir TASK_DIR
```

Require `first_full_prompt_gate=PASS` and the full Segment-Prompt
`speech_rate_gate.status=PASS`. Then execute the independent internal gate before
showing any Prompt for human confirmation:

```bash
./scripts/repo.py run \
  skills/virtual-production/scripts/audit_segment_prompts.py \
  --task-dir TASK_DIR --all
```

Require a fresh `seedance-prompt-internal-audit` PASS record for every
Segment. Partial validation or a missing/stale audit never opens generation.

Preflight one Segment:

```bash
./scripts/repo.py run skills/virtual-production/scripts/preflight_segment.py \
  --task-dir TASK_DIR \
  --segment-script TASK_DIR/.pending/virtual-production/seedance-segment-scripts/segment-NNN.md
```

Preflight first reruns the asset department's complete production-design gate.
It must block before any Seedance request when a speaking role lacks a current
Voice Design provenance binding for the neutral urban Riyadh Saudi Prompt,
distinct Voice ID, Multilingual v2 reference, masculine pronunciation policy,
or stable voice settings. Existing audio made under an older Prompt is stale;
do not relabel it as compliant.

Only after that first full gate passes, begin the human-in-the-loop phase and
generate after the human approves that exact Segment Prompt:

```bash
./scripts/repo.py run skills/virtual-production/scripts/generate_segment_videos.py \
  --task-dir TASK_DIR --segments segment-NNN
```

Generate one Segment per approval. Require the audited mode-selected directive.
For `narration`, submit `generate_audio=false`, require a video-only Seedance
source, and reject any returned Seedance audio stream. For `non_narration`, submit
`generate_audio=true` and require the native audio stream.
retain the untouched provider result as `seedance-source.mp4` in the published
Segment directory,
and publish `PICTURE_GENERATED` as soon as that source plus its provider last
frame pass technical probing. This picture-ready state is not an accepted
Segment: it exists so virtual production can review the actual picture and tail
immediately. After that direct picture review returns `NO_ISSUES`, a different
Segment process may submit the reviewed successor while the current Segment
continues its ElevenLabs build and audio gates. Use Segment-scoped execution
locks; never run two provider or audio jobs for the same Segment.

For a `narration` Segment, add exact ElevenLabs narration over digital silence
without inventing ambience, action effects, Foley, or music. For a
`non_narration` Segment, remove only detected generated-speech intervals with
bounded edge padding,
verify the cleaned background contains no speech, preserve the original Seedance audio
unchanged outside the cuts, hard-mute the complete mixed Seedance track inside
every cut with short boundary fades, and
derive a pronunciation-only `tts_text` from immutable Storyboard `exact_text`;
insert the resulting ElevenLabs Arabic at natural phrase boundaries. The
derived text may add only approved tashkeel and must strip back exactly to the
Storyboard text. ElevenLabs is forbidden for ambience, action sound, Foley, animal
sounds, or music. Do not queue an unreviewed successor or postpone the current
audio build; only the reviewed picture-to-next-picture overlap above is allowed.
Then
review the complete dubbed clip with
sound and its incoming seam. Before the Segment can be
accepted or handed to postproduction, run the approved-reference voice-identity
gate for every dialogue cue,
then explicitly listen for the same timbre, register, age, texture, accent, pace,
and energy. Missing evidence or any voice-identity failure blocks acceptance and
postproduction, but does not invalidate an already reviewed Seedance picture or
stop its successor's Seedance provider job. If only dubbing fails, retain the
picture-ready source and retry audio without creating a new provider attempt. A
failed picture gets a new provider attempt; never rewrite the approved story
silently during generation.

## Stop conditions

Stop and return upstream when Storyboard and screenplay disagree, reference media
cannot represent the required visible cast, a narrator transition lacks a concrete
performance bridge, exact speech cannot fit naturally, the prompt would need to
invent story information, the eyeline axis or position-change exception is
ambiguous, close-up dominance would be lost, or a predecessor attempt has not
passed the direct picture review required for successor continuity.
