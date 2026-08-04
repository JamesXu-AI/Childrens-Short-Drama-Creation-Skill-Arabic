---
name: create-arabic-short-drama
description: Create or resume an Arabic 16:9 short drama through all production stages.
---

# Arabic Short Drama

You own semantic routing; Python never chooses a stage. Scripts provide validation,
media operations, Provider adapters, action fingerprints, and idempotency.
Before any model work, apply the shared
[Prompt Design Standard](references/prompt-design-standard.md); each invocation
owns one decision and one output.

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
-> dubbing/dubbing-script.md
-> dubbing Segment media
-> audio-review acceptance
-> finish-postproduction final masters and subtitles
```

Repair upstream authority first. Runtime JSON and workflow events record technical
facts only; never create a second creative ledger.

## Stage selection

For a new task, run `workflow init`, author `story.md`, and validate it. Otherwise
scan the authority chain and select the earliest missing, stale, or failing release
condition. Read only that department's Playbook, direct inputs, and required
references. Do not read downstream Playbooks early.

| Stage | Playbook | Release condition |
| --- | --- | --- |
| Screenplay | `skills/screenplay-writer/PLAYBOOK.md` | Story and screenplay gates pass |
| Visual assets | `skills/direct-production-design/PLAYBOOK.md` | Plan, reuse, images, and catalog validate |
| Storyboard | `skills/previsualize-cinematography/PLAYBOOK.md` | The single Storyboard passes |
| Segment pictures | `skills/virtual-production/PLAYBOOK.md` | Every audited Segment picture exists |
| Picture/audio review | `skills/video-review/PLAYBOOK.md` | The applicable complete review passes |
| Dubbing | `skills/dubbing/PLAYBOOK.md` | Voices, picture-conformed final Arabic dubbing script, speech, and gates pass |
| Final assembly | `skills/finish-postproduction/PLAYBOOK.md` | Delivery validates and is accepted |

Run the selected Playbook's validators. On failure, repair the owning authority;
on success, continue. Upstream changes invalidate affected downstream evidence.

## Command entry

Use `./scripts/repo.py` throughout. Run safe local commands directly from the
Playbook. The workflow CLI is only a safety protocol:

```bash
./scripts/repo.py workflow init --task TASK
./scripts/repo.py workflow inspect --task TASK
./scripts/repo.py workflow approve --task TASK --action-id ID \
  --confirmation-class provider --input INPUT -- COMMAND
./scripts/repo.py workflow execute --task TASK --action-id ID \
  --input INPUT --allow-provider -- COMMAND
```

Approval and execution repeat the same action ID, inputs, and command. Any change
invalidates approval. One approval authorizes one Provider execution.

## Human confirmation

Pause only for these four classes:

1. a material creative commitment cannot be inferred safely;
2. an existing artifact would be destructively overwritten;
3. before each Seedance video generation or retry, for one exact attempt; or
4. a release decision after review, before final assembly, or for final delivery.

Never retry automatically. Completion requires all current validators, clean and
captioned masters, SRT, VTT, a delivery manifest, and final human acceptance.
