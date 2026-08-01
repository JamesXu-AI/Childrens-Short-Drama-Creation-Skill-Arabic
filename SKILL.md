---
name: create-arabic-short-drama
description: Create or resume an Arabic 16:9 short drama through the repository's deterministic screenplay, asset, storyboard, generation, review, and postproduction workflow.
---

# Arabic Short Drama

Use this root Skill as the sole public entrypoint. The workflow engine owns task
selection, stage state, routing, and resumable decisions. Codex executes only its
current work order; never infer a stage or search for another department. Use
`arabic_short_drama.providers` for remote access.

## Authority

Preserve this creative authority chain:

```text
TASK_DIR/story.md
-> screenplay-writer/screenplay.md
-> direct-production-design/production-design-plan.json + workspace/assets/assets.json
-> previsualize-cinematography/storyboard.md
-> audited virtual-production Segment Prompt
-> accepted Segment media
-> finish-postproduction final masters and subtitles
```

Update upstream authority before repairing affected downstream work. Runtime JSON
may record technical state only; never create a second creative ledger. Consult
the [Production Standard](references/arabic-short-drama-production-standard.md)
only for authority or release disputes, and the
[Human Workflow](references/human-in-the-loop-guided-workflow.md) only for pause
decisions. Do not load either document wholesale at startup.

## Stage router

For every create, resume, or status request, run `workflow next` first. Load only
the returned Playbook and declared inputs, then execute exactly that work order:

| Stage | Internal Playbook | Release condition |
| --- | --- | --- |
| 1. Intake and screenplay | `skills/screenplay-writer/PLAYBOOK.md` | `story.md` and screenplay gates pass |
| 2. Assets and voices | `skills/direct-production-design/PLAYBOOK.md` | Role scope, reuse discovery, and production-design gates pass |
| 3. Storyboard | `skills/previsualize-cinematography/PLAYBOOK.md` | The single `storyboard.md` passes all gates |
| 4. Segment production | `skills/virtual-production/PLAYBOOK.md` | Prompts are current and audited; Segment gates pass |
| 5. Independent review | `skills/video-review/PLAYBOOK.md` | Actual picture or audiovisual result is reviewed |
| 6. Final assembly | `skills/finish-postproduction/PLAYBOOK.md` | Segments are accepted; final delivery validates |

Do not read downstream Playbooks early or bypass an upstream release condition.

## Command entry

Run every operation through `./scripts/repo.py`. Start or resume only through the
control plane:

```bash
./scripts/repo.py bootstrap
./scripts/repo.py workflow init --task TASK
./scripts/repo.py workflow next --task TASK
./scripts/repo.py workflow continue --task TASK
```

`continue` executes safe local actions only. Use `execute --allow-provider` only
for the exact returned provider action. Record Codex review with `complete` and
human gates with `approve` or `reject`. Never use bare Python.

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
