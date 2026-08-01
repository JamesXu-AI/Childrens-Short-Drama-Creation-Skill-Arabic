# Arabic Short Drama

**English** · [中文](README.md)

> Turn a plain story you write into an AI narrated drama or fable short film,
> up to **240 seconds, 16:9**.

You need **zero filmmaking background** — no need to understand camera moves,
composition, lighting, editing, voice acting, or directing. You just tell the
story clearly; the professional cinematography, performance pacing, sound, and
finishing pipeline are all handled automatically.

---

## Choose Your Path

- [User Guide](#user-guide): write the story, understand the finished-film flow,
  and decide at the four human checkpoints;
- [Development and Operation](#development-and-operation): install the
  environment, run the six-stage commands, configure providers, and validate the
  repository.

Regular users can stop after the first part. Technical details, department
ownership, and troubleshooting live in the second part instead of a separate
developer document.

---

## User Guide

### You Only Do Three Things

1. **Write the story** — write it in plain language, or just tell it in the chat;
2. **State preferences** — pure narration is the default; mention if characters
   should speak, or if visual style/resolution should change;
3. **Decide at checkpoints** — approve material creative choices, destructive
   overwrites, each video attempt, and final release decisions.

> Everything else — rewriting the screenplay, designing characters and locations,
> planning shots, generating Seedance picture, mode-appropriate performance,
> native ambience/action sound, and disposable audible speech, then immediately
> replacing generated voices with mode-matched, phrase-aligned ElevenLabs Arabic,
> per-clip QC, seam
> repair, precise subtitles, and exporting the master — is done automatically by
> the project according to its built-in filmmaking standards.

---

### What Stories It Fits

- Humans, animals, fantasy characters, anthropomorphic objects, or hybrids;
- Default pure narration: one off-screen narrator and no speaking characters;
- Explicit `non_narration`: on-camera story-character dialogue with no narrator.

---

### Output Specs

> The defaults already produce high-quality masters, so you don't need to
> memorize these; only mention a change in the chat if you want one.

| Item          | Rule                                                        |
| :------------ | :---------------------------------------------------------- |
| You provide   | One story; the project writes its production requirements into `story.md` |
| Aspect ratio  | Fixed `16:9` (landscape)                                    |
| Visual style  | Required in `story.md`; defaults to "3D Healing Animation" |
| Resolution    | Required in `story.md`; defaults to `1080p`; choose `480p` / `720p` / `1080p` / `4K` |
| Narration mode | Defaults to `narration` (silent characters, one voiceover); explicit opt-in `non_narration` enables speaking characters |
| Max duration  | `240` seconds                                               |
| Country/language | `story.md` fixes `Saudi Arabia`; language is Arabic only |
| Audio         | Seedance generates disposable speaker voices plus native ambience/action audio; each clip removes generated voices, repairs the cuts, and inserts either the one narrator or mapped character Voice IDs required by the mode; ElevenLabs generates no non-speech sound |
| Subtitles     | External and burned-in subtitles generated automatically; no text forced into the frame |

---

### How It Works

```text
story.md (story + country + resolution + visual style + narration mode)
        │
        ▼
Auto: rewrite screenplay → design characters & locations → plan shots
        → independently audit every Seedance instruction
        → generate one Seedance clip with picture, mode-appropriate acting, disposable speech, and native ambience/action audio
        ├─ picture track: review immediately; after a fresh confirmation, a reviewed successor may start
        └─ audio track: immediately remove generated voices, retain Seedance ambience/action sound, and insert the mode-authorized ElevenLabs Arabic voices
        │
        ▼
Complete A/V review after current dubbing passes → Accept / Redo / Pause   ← you step in here
        │
        ▼
Auto: stitch → repair seams → add subtitles → export the master
```

The pipeline advances automatically. You participate only at the four human
checkpoint classes below; the project never hands filmmaking work to you or
generates/retries video without authorization.

---

### How You and the Project Collaborate

The project pauses only for these four classes; this is the repository's sole
human-confirmation taxonomy:

1. A material creative commitment cannot be inferred safely;
2. An existing artifact would be destructively overwritten;
3. Before each Seedance generation or retry — one confirmation authorizes one
   exact attempt for one Segment;
4. A release decision — accept/revise/retry/stop after complete review, confirm
   final assembly, or accept the final deliverables.

Once video generation begins, the loop is:

1. The project shows a summary for one clip;
2. You confirm "generate this one clip, once";
3. The project generates and immediately reviews the picture; once it passes,
   the next picture may start after your separate fresh confirmation without
   waiting for the current dubbing;
4. The current clip completes Arabic narration replacement and full audiovisual
   review; you then choose accept, redo with changes, retry as-is, or pause;
5. After all clips are accepted, you confirm the final assembly plan.

> **Important:** The project never batch-generates or auto-retries behind your
> back — every single video generation requires your explicit, on-the-spot
> authorization.

---

### Core Features

This is where the product is most valuable, and what fundamentally sets it apart
from "casually generating an AI clip." You **don't need to understand or configure
any of it** — the system executes professional film-crew shot design and quality
control for you behind the scenes.

#### 1. Cinematic Camera Language (Automatic Shot Design)

The system doesn't stitch random frames — it tells your story with a consistent
cinematic visual grammar, so the master looks "directed":

| Capability                | Description                                                   |
| :------------------------ | :------------------------------------------------------------ |
| Few characters on screen  | Only necessary characters appear, so the audience always knows where to look |
| Close-up-driven acting    | Favors ECU / CU / MCU to capture eyes, expression, mouth, and key actions |
| Consistent eyelines & axis | Who looks at whom, and who is on which side, stays consistent (the "180° axis / shot-reverse-shot"), so dialogue never breaks |
| Restrained wide shots     | Pulls out briefly only when the plot must show "who moved where," then returns to detail |
| Off-frame characters kept alive | A cropped-out character stays spatially connected via eyeline, sound, foreground, and later reactions |

> **Your benefit:** Without learning any camera, composition, or editing craft,
> you still get a master with deliberate framing, coherent eyelines, and the right
> emotional beats.

#### 2. End-to-End Automatic QC & Correction (Four Gates Guarding Quality)

The system automatically "inspects and signs off" at key checkpoints. Failing any
gate **blocks the flow from moving forward**, stopping common AI-video failures at
the source:

1. **Screenplay gate** — checks whether each line can be spoken naturally within
   its shot duration, avoiding "machine-gun pacing" or "subtitles that can't keep
   up." Hard limits: no more than **4 characters/second** for Chinese, no more than
   **2.6 words/second** for English and similar, plus a start/end breathing margin
   for every line.
2. **Shot gate** — checks whether the storyboard follows the camera language above
   (few characters, close-up dominance, correct eyeline axis, wide shots only when
   needed), and verifies the authoritative speaker, delivery mode, and mouth state
   segment by segment.
3. **Generation-instruction gate** — before video is actually generated, it
   reviews the shot order, framing, exact lines, and elements to exclude across all
   clips at once, ensuring a complete, self-consistent "shooting brief" is handed
   to generation.
4. **Independent prompt-audit gate** — a separate internal gate inside virtual
   production verifies the three-part structure, eight core elements, readable
   asset mapping, one dominant camera family per shot, anti-distortion fallback,
   and the audio ownership rule: Seedance supplies native ambience/action sound
   and disposable speaker voices, while ElevenLabs supplies only the exact
   Arabic voices authorized by the narration mode.
   Any prompt or storyboard change invalidates the old PASS.

In addition, each clip receives a separate picture review first; a passing picture
may serve as continuity evidence for the successor. After Arabic dialogue
replacement finishes, the system **watches the full clip at normal speed with
sound**, checking item by item:

- Whether every exact Arabic line appears once and is spoken by a speaker allowed
  by the authoritative mode;
- Whether `narration` has exactly one unseen external narrator and closed-mouth
  characters;
- Whether `non_narration` has no narrator and only authoritative speaking
  characters with matching Voice IDs and mouth performance;
- Whether identity, wardrobe, props, space, lighting, color, ambience, and action
  phase stay continuous;
- Whether eyeline direction and shot-reverse-shot stay on the same axis side;
- Whether close-up dominance holds and wide shots serve only necessary position
  changes;
- Whether there are extra characters, duplicated figures, subtitles, logos,
  watermarks, truncated speech, or replayed tail frames.

Any issue is reported explicitly, and it **never auto-retries and never fudges a
pass** — whether to accept is always your call.

> **Your benefit:** Runaway pacing, mismatched lips, character continuity breaks,
> text baked into the frame, and other typical AI failures are caught in bulk
> before you ever see them.

#### 3. One Explicit Binary Mode in `story.md`

The default `narration` mode uses one unseen narrator for the complete film.
Story characters act through movement, gaze, and expression but never speak or
mouth the narration. Only explicit `non_narration` mode lets a grandfather,
parent, teacher, protagonist, or other story character speak on camera. That mode
has no external narrator or character storyteller. The two modes never mix, and
`story.md` is the sole authority.

> **Your benefit:** narration mode never lets a character suddenly speak, and
> non-narration mode never invents an announcer.

#### 4. Automatic Editing (Cutting Clips into a Finished Master)

The clips you accept one by one are **automatically edited into a coherent, clean,
finished master** — seams, transitions, sound handoffs, and end-of-tail audio are
all handled for you, with **no editing software and no editing knowledge required**:

| Capability              | Description                                                   |
| :---------------------- | :------------------------------------------------------------ |
| Auto-assembled timeline | Stitches each accepted clip into one complete timeline, in the authoritative order of the screenplay and storyboard |
| Smart seams & transitions | Automatically decides and applies hard cuts, dissolves, or fades at each junction, so clips join naturally without jarring |
| Auto audio alignment    | Aligns sound to picture, bridges ambience, and fades the tail out to avoid end-of-clip pops or dropouts |
| AI-artifact removal     | Trims replayed tail frames, frozen/stuttering frames, repeated actions, extra footage, and truncated speech |
| Bounded picture smoothing | Applies only limited technical normalization of brightness / contrast / color — never altering characters, lines, or lip sync |

> All editing is **lossless and reversible**, performed only on clips **you have
> accepted**; it never silently changes or replaces your original clips. When a
> seam is uncertain, it pauses to let you look rather than fudging it.

> **Your benefit:** Without knowing how to edit, you still get a bunch of clips
> cut into one clean, coherent master with synchronized ElevenLabs Arabic speech
> and precise subtitles.

---

### What You Get in the End

A ready-to-use set of master files:

- A clean master (no subtitles);
- A captioned master;
- Standalone subtitle files (`SRT`, `VTT`);
- A delivery manifest.

> The project is only truly done after you **watch and accept** these files.

---

### When the Project Pauses to Ask You

| Situation                          | What you do                              |
| :--------------------------------- | :--------------------------------------- |
| You want a different style or resolution | Say so in chat; the project updates `story.md` first |
| A generated picture needs review | Review the picture; a pass may release the next separately confirmed picture attempt |
| A dubbed clip needs acceptance | Watch the complete clip with sound and reply *Accept / Redo / Pause* |
| It warns a line is too long / pacing too fast | Ask it to shorten the line, or spread it into a longer clip |
| A generation fails                 | It won't auto-retry; it reports the issue and asks you to authorize once more |
| Assembly or final delivery awaits release | Review the plan or master and explicitly answer *Accept / Revise / Stop* |

---

## Development and Operation

This part is for maintainers who need to set up the environment, run scripts,
configure remote services, or extend the project. The root [`SKILL.md`](SKILL.md)
is the sole triggerable entrypoint. This section is a human-readable runbook, not
a second system entry; stage details remain owned by the current `PLAYBOOK.md`
and its validators.

### Basic Commands and Environment

Requirements:

- Python 3.11 or higher;
- Media review and finishing require `ffmpeg` and `ffprobe` on `PATH`; subtitle
  burn-in also requires FFmpeg `movie` and `overlay` filters plus H.264 encoding;
- Arabic shaping requires Pillow RAQM and the FriBiDi host runtime. Subtitles use
  the repository-bundled, SHA-256-pinned OFL Noto Sans Arabic font and never fall
  back to a system font or unshaped text;
- Only image, sound, and video generation require remote services. Uploading
  local references or persisting results to TOS requires the official TOS Python
  package.

Every Python, test, validator, provider, and media operation has one command
entrypoint: `./scripts/repo.py`. Do not activate an ad-hoc environment, assemble
`PYTHONPATH`, invoke bare Python, or bypass repository adapters for remote calls.

```bash
./scripts/repo.py bootstrap
./scripts/repo.py doctor
./scripts/repo.py validate
```

`bootstrap` creates or repairs `.venv` and installs the current checkout in
editable mode together with runtime, TOS, and development dependencies. It
resynchronizes only when `pyproject.toml` changes, the checkout moves, or the
environment is invalid. `doctor` checks packages, RAQM, and FFmpeg/FFprobe. The
runner keeps Python, pytest, Ruff, pip, model, and temporary caches under the
repository's single `.cache/` directory. Every run removes `__pycache__` that
escaped into source directories and metadata for obsolete distribution names.
When Python paths move, it resets only the disposable `.cache/pycache`; it never
touches `.venv`, `workspace/`, or provider outputs.

Codex no longer discovers task state or selects departments manually. Creation,
resume, and recovery always begin in the deterministic Workflow Engine:

```bash
./scripts/repo.py workflow init --task my-fable
./scripts/repo.py workflow status --task my-fable
./scripts/repo.py workflow next --task my-fable
./scripts/repo.py workflow continue --task my-fable
```

`next` reads only the direct artifacts and validators declared by the six-stage
registry, then returns one current stage, Playbook, input set, output set, blocker,
and work order. `continue` executes safe local actions only. Use `complete` for a
Codex review result, `approve` / `reject` for human gates, and explicit
`execute --allow-provider` only for the exact current remote action. The six-stage
runbook below explains department contracts; it is no longer the runtime router.

### Creating a Task

Run `workflow init --task TASK` to create the task boundary; its first Codex work
order authors `story.md`. Tasks live under `workspace/tasks/`. After intake, the
task root contains only one non-empty, UTF-8 `story.md`; it must follow the fixed
title, Production Requirements table,
and Story body in
[`story-input-contract.md`](skills/screenplay-writer/references/story-input-contract.md).
Do not create a task form, narration JSON, or parallel creative metadata.

```text
workspace/tasks/my-fable/
└── story.md
```

### Authority Chain and Department Ownership

Creative facts move only through this chain. When a story fact changes, update
the upstream authority first and rebuild affected downstream work:

```text
TASK_DIR/story.md
-> screenplay-writer/screenplay.md
-> direct-production-design/production-design-plan.json + workspace/assets/assets.json
-> previsualize-cinematography/storyboard.md
-> audited virtual-production Segment Prompt
-> accepted Segment media
-> finish-postproduction final masters and subtitles
```

The six departments modify only the artifacts they own:

| Department | Input | Owned output and responsibility |
| --- | --- | --- |
| `screenplay-writer` | Fixed-format `story.md` | The single `screenplay.md`; adaptation, exact lines, narration mode, performance, and state changes |
| `direct-production-design` | Story, validated screenplay, shared assets | `production-design-plan.json`; characters, voices, wardrobe, props, locations, and the shared catalog |
| `previsualize-cinematography` | Screenplay, production design, catalog | The single `storyboard.md`; performance, camera, lighting, editing, Segment division, references, and continuity |
| `virtual-production` | Validated Storyboard | Author and audit Prompts; generate Seedance picture/native audio; replace voices and run internal audio gates |
| `video-review` | Authority documents or actual audiovisual clips | Independent review; return `NO_ISSUES` or a minimal fix routed to the owning department |
| `finish-postproduction` | Accepted Segments and real media evidence | Repair decisions, assembly, subtitles, clean/captioned masters, and delivery manifest |

Department rules load only for the current stage:

```text
skills/screenplay-writer/PLAYBOOK.md
skills/direct-production-design/PLAYBOOK.md
skills/previsualize-cinematography/PLAYBOOK.md
skills/virtual-production/PLAYBOOK.md
skills/video-review/PLAYBOOK.md
skills/finish-postproduction/PLAYBOOK.md
```

### Six-Stage Runbook

#### Stage 1: Intake and Screenplay

`story.md` is the task root's sole creative authority. Preserve the story's
premise, relationships, causal turns, climax, consequences, and ending; without
explicit rewrite permission, improve only performance, pacing, clarity, and
shootability. The file includes `Target Country = Saudi Arabia`, a supported
`Resolution`, non-empty `Visual Style`, and `Narration Mode`. Defaults are
`1080p`, `3D Healing Animation`, and `narration`; the other valid mode is
`non_narration`.

Validate intake first:

```bash
./scripts/repo.py run skills/screenplay-writer/scripts/task_input.py \
  --task-dir TASK_DIR
```

Codex then authors `TASK_DIR/screenplay-writer/screenplay.md`. It copies country,
style, resolution, and narration mode exactly and records `Arabic`, `16:9`,
estimated duration, and `elevenlabs_dubbed`. Every line must use Arabic script
without Latin letters and contain:

```text
L-NNN; speaker=<entity>; mode=<delivery-mode>;
gate=<visible/audible trigger>;
transition=<breath/reaction/J-cut/L-cut/action/silence handoff>;
delivery=<performance>; text="<exact target-language words>"
```

Allowed delivery modes are `on_camera_dialogue`, `external_voiceover`, and
`embedded_character_dialogue`. `narration` permits only `external_voiceover`;
`non_narration` permits only the other two. `build` and `check` read and validate
the screenplay Codex already authored; they do not create it:

```bash
./scripts/repo.py run skills/screenplay-writer/scripts/build_screenplay.py build \
  --task-dir TASK_DIR
./scripts/repo.py run skills/screenplay-writer/scripts/build_screenplay.py check \
  --task-dir TASK_DIR
./scripts/repo.py run skills/screenplay-writer/scripts/character_performance_map.py \
  role-asset-scope --task-dir TASK_DIR
```

Release condition: intake, full-screenplay speech-rate, and role/asset-scope gates
all pass.

#### Stage 2: Assets and Voices

Production design writes
`TASK_DIR/direct-production-design/production-design-plan.json`. Shared assets are
registered once in `workspace/assets/assets.json` and organized under
`characters/`, `role-groups/`, `locations/`, `props/`, and `costumes/`.
Every `Kind=individual` character has an individual identity image except the
voice-only external narrator in `narration`, which is cataloged as a visual-free
`type=voice_identity`. Only `Kind=anonymous_ensemble` uses a group image. Silent
roles retain visual identity but receive no voice; `non_narration` creates voices
only for speaking story characters.

Before any Seedream call, inspect semantic reuse and unregistered existing media:

```bash
./scripts/repo.py run skills/direct-production-design/scripts/build_initial_production_design.py \
  --task-dir TASK_DIR --inspect-semantic-reuse
```

After confirming reuse, regeneration, or acceptance of a new image, build with
repeatable decision flags:

```bash
./scripts/repo.py run skills/direct-production-design/scripts/build_initial_production_design.py \
  --task-dir TASK_DIR --max-workers 4 \
  --codex-reuse-asset TARGET_ASSET_ID=SOURCE_ASSET_ID \
  --codex-regenerate-visual-asset TARGET_ASSET_ID \
  --codex-reject-generated-visual-asset ASSET_ID=CLASS:DETAIL \
  --codex-accept-generated-visual-asset ASSET_ID
```

The only rejection forms are `visible_defect:REASON`,
`prompt_mismatch:REASON`, and `verified_exact_count:SUBJECT`, with the last form
allowed only when `SUBJECT` exactly matches that asset's structured
`verified_exact_counts` authority. General defect reasons must not infer
body-part counts or group headcounts, or use quantified completeness, occlusion,
or hidden anatomy to infer a count or topology. A source-authored Prompt-visible
feature being obscured remains a valid `prompt_mismatch`.

Initial construction creates visual assets and character catalog rows only; it
never creates a provisional voice. The Workflow inspects each speaker, generates
three ElevenLabs previews, and lets Codex listen and select before saving a unique
Voice ID, authoritative reference WAV, and word-level timing. The script exposes
the mutually exclusive `--inspect`, `--preview-only`, and `--select-preview`
actions; it never selects a preview implicitly:

```bash
./scripts/repo.py run skills/direct-production-design/scripts/generate_elevenlabs_role_voices.py \
  --task-dir TASK_DIR --inspect
```

```bash
./scripts/repo.py run skills/direct-production-design/scripts/validate_production_design.py \
  --task-dir TASK_DIR
```

If existing media is absent from `assets.json`, stop and restore its semantics
and persistent URI; never overwrite a disk file because an asset ID is missing.
Release condition: role scope, reuse discovery, and production-design gates pass.

#### Stage 3: Storyboard

Codex orchestrates upstream facts into the single
`TASK_DIR/previsualize-cinematography/storyboard.md`. It owns final performance,
cinematography, lighting, editing, ElevenLabs dubbing windows, inclusion/omission
of image references, Generation Segment division, and inter-segment continuity.
It must not bind audio references to Seedance. Line by line, it preserves exact
text, speaker, delivery mode, mouth state, listener reaction, and audio/picture
handoff.

```bash
./scripts/repo.py run skills/previsualize-cinematography/scripts/validate_storyboard.py \
  --task-dir TASK_DIR
```

Release condition: every line fits its actual Segment-local window, and reference
binding, few-character composition, eyeline axis, close-up dominance, and every
position-change exception pass.

#### Stage 4: Segment Prompts and Per-Segment Generation

Each Generation Segment compiles into the complete natural-language Prompt that
Seedance actually reads:

```text
TASK_DIR/.pending/virtual-production/seedance-segment-scripts/segment-NNN.md
```

The Prompt is self-contained with shot order, action, performance, exact Arabic,
mouth state, references, exclusions, entry/end state, and one audio policy:
Seedance creates native ambience/action sound plus disposable audible speaker
voices; the current Segment then immediately removes every generated voice,
repairs each cut with speech-free native sound, and inserts exact ElevenLabs
Arabic using the Voice IDs authorized by the narration mode. Creative meaning
must not move into JSON.

Finish every first-version Prompt, then run full validation **without
`--segments`**:

```bash
./scripts/repo.py run skills/virtual-production/scripts/validate_segment_scripts.py validate \
  --task-dir TASK_DIR
```

Only after both `first_full_prompt_gate=PASS` and
`speech_rate_gate.status=PASS`, run the independent internal audit:

```bash
./scripts/repo.py run \
  skills/virtual-production/scripts/audit_segment_prompts.py \
  --task-dir TASK_DIR --all
```

The audit requires Arabic model prompts except for `@ImageN/@VideoN` tokens and
checks the three-part structure, eight core elements, readable reference mapping,
one dominant camera family per shot, quality/anti-distortion fallback, Storyboard
authority, and audio ownership. A Prompt, Storyboard, reference, or ruleset change
invalidates its old PASS.

Preflight the current Segment:

```bash
./scripts/repo.py run skills/virtual-production/scripts/preflight_segment.py \
  --task-dir TASK_DIR \
  --segment-script TASK_DIR/.pending/virtual-production/seedance-segment-scripts/segment-NNN.md
```

After the Workflow Engine records one explicit confirmation for the current
Prompt digest, submit exactly one attempt for that Segment:

```bash
./scripts/repo.py run skills/virtual-production/scripts/generate_segment_videos.py \
  --task-dir TASK_DIR \
  --segments segment-NNN \
  --human-confirmed-segment segment-NNN
```

For a dependent Segment, pass
`--observed-predecessor SEGMENT_ID=PROVIDER_ATTEMPT_ID` only after direct review
of the exact predecessor provider picture returns `NO_ISSUES` and continuity
fixes are reflected downstream. Its dubbing may continue in parallel, but every
successor Seedance submission still requires fresh, immediate confirmation.

Success first publishes immutable `seedance-source.mp4`, the last frame, and a
`PICTURE_GENERATED` record, then starts independent picture and audio tracks. The
audio track is immediate and never batched: hard-mute the complete Seedance mix
inside character-speech windows, preserve native ambience/action sound unchanged
outside them, and insert exact Arabic against actual mouth timing without
retiming picture frames. ElevenLabs must not generate ambience, action sound,
Foley, animal sounds, music, or room tone.

```text
TASK_DIR/.pending/virtual-production/generation-segments/segment-NNN/
├── video.mp4
├── last-frame.png
└── production-record.json
```

Release condition: full Prompt gate, independent audit, current preflight,
single-attempt human confirmation, and picture/audio internal gates all pass.

#### Stage 5: Independent Review

The picture track reviews the exact attempt for story action, identity,
composition, continuity, last-frame usability, and visual seam; only
`NO_ISSUES` releases it as successor evidence. After audio completes,
`video-review` watches the full clip at normal speed with sound and checks mode,
speaker, Voice ID, mouth performance, native sound, continuity, and forbidden
elements against the User Guide checklist. Even `NO_ISSUES` still waits for the
user to accept, revise and redo, retry as-is, or pause. Never retry automatically.
An audio failure blocks current-Segment acceptance and finishing, but does not
invalidate reviewed picture or stop an independently authorized successor.

#### Stage 6: Final Assembly and Delivery

After every current Segment has an accepted `video.mp4` and matching
`production-record.json`, and the user confirms the assembly plan, generate real
media evidence:

```bash
./scripts/repo.py run skills/finish-postproduction/scripts/inspect_finish_media.py \
  --task-dir TASK_DIR
```

Codex reviews picture and sound for three seconds on each side of every adjacent
boundary, writes
`TASK_DIR/.pending/finish-postproduction/llm-repair-plan.json`, and validates it:

```bash
./scripts/repo.py run skills/finish-postproduction/scripts/validate_repair_plan.py \
  --task-dir TASK_DIR \
  --evidence-manifest \
    TASK_DIR/.pending/finish-postproduction/llm-evidence/evidence-manifest.json \
  --repair-plan TASK_DIR/.pending/finish-postproduction/llm-repair-plan.json
```

For uncertain cuts, dissolves, color, or sound handoffs, render short candidates
and inspect them manually; a script must not make the creative choice. Then run:

```bash
./scripts/repo.py run skills/finish-postproduction/scripts/finish_postproduction.py \
  --task-dir TASK_DIR \
  --evidence-manifest \
    TASK_DIR/.pending/finish-postproduction/llm-evidence/evidence-manifest.json \
  --repair-plan TASK_DIR/.pending/finish-postproduction/llm-repair-plan.json
```

Subtitle text comes directly from Storyboard Ordered Shots; ASR is not text
authority. Clean and captioned masters have equal duration and retain synchronized
ElevenLabs Arabic. Final release requires both masters, SRT, VTT, a delivery
manifest, and explicit human acceptance after viewing.

### Four Full Gates and the Runtime-Data Boundary

1. **Screenplay gate:** full screenplay, role scope, and each line's owning-shot
   duration;
2. **Storyboard gate:** full storyboard, local speaking windows, reference
   binding, composition, eyeline axis, close-up dominance, and position changes;
3. **Prompt gate:** after every first-version Prompt is complete, checks the set
   at once for shot framing, references, exact lines, exclusions, and local
   speaking windows;
4. **Independent Prompt audit:** checks the exact model Prompt's structure, core
   elements, reference mapping, dominant camera move, quality/anti-distortion
   fallback, Storyboard authority, and Arabic audio ownership.

Hard speech-rate limits are 4.0 characters/second for CJK and 2.6 words/second
for non-CJK, plus a 0.25-second start/end margin for each line. Any failure blocks
downstream work and cannot be ignored as a warning.

JSON may record only asset planning/lookup, current provider attempts, generated
media, technical QC/repair parameters, and the final delivery manifest. Do not
create a second screenplay, Storyboard JSON, narration/voice plan, translation
tracker, Prompt manifest, or private creative ledger. The sole exception is
`.pending/workflow/events.jsonl`: it stores only technical control facts such as
`action_id`, direct-input digest, execution result, and human decision. It never
copies story, dialogue, shots, or creative plans, and upstream input changes make
old decisions inapplicable.

### Repository and Task Layout

```text
arabic-short-drama/
├── AGENTS.md                         # Locating, search, and editing rules
├── README.md / README.en.md          # User guide + developer reference
├── SKILL.md                          # Sole entrypoint, stage router, confirmations
├── agents/                           # Root Skill interface metadata
├── references/                       # Project-wide standards
├── scripts/validate_repository.py    # Repository structure validation
├── src/arabic_short_drama/          # Control kernel, cross-department contracts, shared infrastructure
├── skills/                           # Six departments with workflow.py, Playbooks, and implementations
├── tests/unit/                       # Unit tests
└── workspace/
    ├── assets/                       # Cross-task shared asset library
    └── tasks/                        # Production tasks
```

`src/arabic_short_drama/` contains no department business implementation. The
central Workflow loads exactly six `skills/<department>/workflow.py` drivers from
its fixed registry. Single-department capabilities such as dubbing, Seedance, and
Seedream stay with their owner; shared ElevenLabs, provider transport, media
utilities, and artifact contracts remain under `src/`.

```text
TASK_DIR/
├── story.md
├── screenplay-writer/screenplay.md
├── direct-production-design/production-design-plan.json
├── previsualize-cinematography/storyboard.md
├── .pending/
│   ├── virtual-production/
│   │   ├── seedance-segment-scripts/
│   │   └── generation-segments/
│   └── finish-postproduction/
│       ├── llm-evidence/
│       └── llm-repair-plan.json
└── finish-postproduction/
    ├── final-clean-master.mp4
    ├── final-captioned-master.mp4
    ├── final-delivery-manifest.json
    └── subtitles/
        ├── subtitle-cues.json
        ├── master.srt
        └── master.vtt
```

### Provider Configuration

Providers read only the host process environment and never auto-load a repository
`.env`. Do not commit secrets.

| Capability | Required environment variables |
| --- | --- |
| Seedream images | `ARK_BASE_URL`, `SEEDREAM_API_KEY`, `SEEDREAM_MODEL` |
| Seedance video creation | `ARK_BASE_URL`, `SEEDANCE_API_KEY`, `SEEDANCE_MODEL` |
| Seedance query/cancel | `ARK_BASE_URL`, `SEEDANCE_API_KEY` |
| ElevenLabs Arabic speech | `ELEVENLABS_API_KEY` |
| TOS persistence | `STORAGE_TOS_REGION`, `STORAGE_TOS_ENDPOINT`, `STORAGE_TOS_BUCKET`, `STORAGE_TOS_ACCESS_KEY_ID`, `STORAGE_TOS_SECRET_ACCESS_KEY`, `STORAGE_TOS_KEY_PREFIX` |

`ARK_BASE_URL` must be HTTPS; Seedream accepts only the fixed model ID declared
in code. Voice ID, provenance, TTS settings, and word timing
come only from speaker-asset `voice` records in root
`workspace/assets/assets.json`: a visible speaker uses `type=character`, while the
external narrator uses visual-free `type=voice_identity`. They never come from a
task map, environment mapping, or character sidecar. The TTS model is fixed to
`eleven_multilingual_v2`. Optional `ELEVENLABS_OUTPUT_FORMAT` must be `mp3_*`
and defaults to `mp3_44100_128`. A role asset's neutral urban Riyadh Saudi voice
Prompt constrains Arabic accent; conservative diacritics may be added only to the
provider TTS rendering without changing authoritative dialogue.

Inspect configuration without printing secrets:

```bash
./scripts/repo.py run skills/direct-production-design/scripts/production_design/providers/seedream.py --pretty config
./scripts/repo.py run skills/virtual-production/scripts/generation/seedance.py --pretty config
./scripts/repo.py module arabic_short_drama.providers.elevenlabs --pretty config
```

Remote access is allowed only through shared provider modules or department-owned
provider adapters. Every adapter must reuse
`src/arabic_short_drama/providers/runtime.py`; business scripts may not duplicate
authentication, HTTP, upload, or persistence logic. To move the repository or
workspace, set `ARABIC_SHORT_DRAMA_ROOT` or `ARABIC_SHORT_DRAMA_WORKSPACE`; a
custom root must contain `pyproject.toml` and `SKILL.md`.

### Common Blockers

| Symptom | Cause and handling |
| --- | --- |
| Stops before screenplay authorship | `story.md` is missing or violates fixed Production Requirements; repair and revalidate it |
| `Cannot find the Arabic short-drama repository` | Run inside the repository, or set a valid `ARABIC_SHORT_DRAMA_ROOT` |
| Cannot import the shared package | Run `./scripts/repo.py bootstrap --force` to repair the editable install |
| `speech_rate_gate` fails | Shorten the exact line or add speaking time to its Shot/Segment |
| Role/asset scope fails | Check `Kind`, role definitions, and the eight-visual-type limit |
| Unregistered asset is found | Restore directory semantics and provider URI in `assets.json`; do not overwrite generation |
| `first_full_prompt_gate` is not `PASS` | Revalidate the complete first-version Prompt set without `--segments` |
| Provider environment is incomplete | Run its `--pretty config` and configure the host process |
| Generation or review fails | Do not auto-retry; report it and obtain one fresh authorization for the Segment |
| Finishing lacks current media | Confirm each Segment has matching `video.mp4` and `production-record.json` |
| FFmpeg is missing | Install `ffmpeg`/`ffprobe` and put both on `PATH` |
| Font is missing or hash differs | Restore pinned Noto Sans Arabic under `skills/finish-postproduction/assets/fonts/` |
| Pillow RAQM is unavailable | Install FriBiDi and an official Pillow wheel, then run `doctor` |
| Subtitle burn-in fails | Confirm FFmpeg supports `movie`, `overlay`, and H.264 encoding |

### Development and Validation

Run the closest test first, then broaden validation:

```bash
./scripts/repo.py test tests/unit/test_relevant_file.py -q
./scripts/repo.py test tests/unit -q
./scripts/repo.py validate
```

```bash
./scripts/repo.py lint src skills scripts tests
```

Follow [`AGENTS.md`](AGENTS.md) for locating and searching: narrow scope with the
path map, search symbols, and read only around hits. Do not recursively scan the
large `workspace/` by default.

### Further Reading

- [`SKILL.md`](SKILL.md): sole public entrypoint, authority chain, stage router,
  and human-confirmation classes;
- [`references/arabic-short-drama-production-standard.md`](references/arabic-short-drama-production-standard.md):
  project-wide production standard;
- [`references/human-in-the-loop-guided-workflow.md`](references/human-in-the-loop-guided-workflow.md):
  conversational directorial control and per-Segment authorization;
- [`src/arabic_short_drama/providers/README.md`](src/arabic_short_drama/providers/README.md):
  shared provider infrastructure and department-adapter boundary;
- `skills/<department>/PLAYBOOK.md`: current-stage inputs, outputs,
  responsibilities, and hard rules.
