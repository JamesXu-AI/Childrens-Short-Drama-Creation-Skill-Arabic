---
name: create-narrated-fable-drama
description: Orchestrate the repository-local workflow when a user wants to turn a Story into an Arabic 16:9 narrated drama or fable, or resume its screenplay, asset, storyboard, generation, review, or postproduction stages.
---

# Narrated Fable Drama

Use this root Skill as the sole public entrypoint. Treat the conversation as the
director's control surface. Route each action to one current internal Playbook;
never invoke departments or their resources as parallel entries. Use
`narrated_fable_drama.providers` for remote access.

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
the [Production Standard](references/narrated-fable-drama-production-standard.md)
only for authority or release disputes, and the
[Human Workflow](references/human-in-the-loop-guided-workflow.md) only for pause
decisions. Do not load either document wholesale at startup.

## Stage router

Proceed in order. Load exactly the current Playbook, then only references it
explicitly requires:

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

Run every Python command, validator, test, provider adapter, and media operation
through `./scripts/repo.py`:

```bash
./scripts/repo.py bootstrap
./scripts/repo.py doctor
./scripts/repo.py run path/to/script.py ARGS
```

Never use bare Python or call a remote provider outside the repository adapters.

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
