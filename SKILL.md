---
name: create-arabic-short-drama
description: Create or resume an Arabic 16:9 short drama through screenplay, asset, storyboard, picture generation, dual review, dubbing, and postproduction stages.
---

# Arabic Short Drama

Use this sole public entrypoint. The workflow engine owns routing and
state. Execute only the current work order; never infer a stage. Transport
lives in `arabic_short_drama.providers`; each department owns its adapter.

## Authority

Preserve this creative authority chain:

```text
TASK_DIR/story.md
-> screenplay-writer/screenplay.md
-> direct-production-design/production-design-plan.json + workspace/assets/assets.json
-> previsualize-cinematography/storyboard.md
-> audited virtual-production Segment Prompt
-> generated Segment picture
-> picture-review acceptance
-> dubbing/voice-casting.json + workspace/voices/voices.json
-> dubbing Segment media
-> audio-review acceptance
-> finish-postproduction final masters and subtitles
```

Repair upstream authority first. Runtime JSON records technical state only; never
create a second creative ledger. Read the
[Production Standard](references/arabic-short-drama-production-standard.md) for
disputes and [Human Workflow](references/human-in-the-loop-guided-workflow.md) for
pause decisions, not at startup.

## Stage router

For every create, resume, or status request, run `workflow next` first. Execute
only its returned Playbook, inputs, and work order:

| Stage | Internal Playbook | Release condition |
| --- | --- | --- |
| 1. Intake and screenplay | `skills/screenplay-writer/PLAYBOOK.md` | `story.md` and screenplay gates pass |
| 2. Visual assets | `skills/direct-production-design/PLAYBOOK.md` | Visual role scope, reuse discovery, and image gates pass |
| 3. Storyboard | `skills/previsualize-cinematography/PLAYBOOK.md` | The single `storyboard.md` passes all gates |
| 4. Segment picture production | `skills/virtual-production/PLAYBOOK.md` | All immutable Segment pictures exist |
| 5. Complete picture review | `skills/video-review/PLAYBOOK.md` | Every full picture and last frame receives `NO_ISSUES` |
| 6. Voice casting and post-picture dubbing | `skills/dubbing/PLAYBOOK.md` | Reviewed voices and actual execution drive exact Arabic speech and voice gates |
| 7. Complete audio review | `skills/video-review/PLAYBOOK.md` | Every dubbed Segment passes sound/AV review and acceptance |
| 8. Final assembly | `skills/finish-postproduction/PLAYBOOK.md` | Accepted dubbed Segments produce validated delivery |

Do not read downstream Playbooks early or bypass an upstream release condition.

## Command entry

Use `./scripts/repo.py` for every operation. Start or resume through:

```bash
./scripts/repo.py bootstrap
./scripts/repo.py workflow init --task TASK
./scripts/repo.py workflow next --task TASK
./scripts/repo.py workflow continue --task TASK
```

`continue` runs safe local actions. Provider actions require their exact returned
`execute --allow-provider`; use `complete`, `approve`, or `reject` for decisions.

## Human confirmation

Pause only for these four classes:

1. a material creative commitment cannot be inferred safely;
2. an existing artifact would be destructively overwritten;
3. before each Seedance video generation or retry—one confirmation authorizes one
   exact attempt for one Segment; or
4. a release decision: accept/revise/retry/stop after complete Segment review,
   confirm final assembly, or accept the final deliverables.

Never retry automatically. Completion requires all current validators, clean and
captioned masters, SRT, VTT, a delivery manifest, and final human acceptance.
