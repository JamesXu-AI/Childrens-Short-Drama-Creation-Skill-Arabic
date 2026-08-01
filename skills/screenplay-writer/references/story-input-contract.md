# Story Input Contract

`TASK_DIR/story.md` is the sole intake authority. Use this exact UTF-8 Markdown
order:

```markdown
# <story title>

## Production Requirements

| Field | Value |
| --- | --- |
| Target Country | Saudi Arabia |
| Resolution | 1080p |
| Visual Style | 3D Healing Animation |
| Narration Mode | pure_narration |

## Story

<complete story in ordinary prose>
```

The four rows are required and must remain in that order.

- `Target Country` is exactly `Saudi Arabia`.
- `Resolution` is exactly one of `480p`, `720p`, `1080p`, or `4k`. Write
  `1080p` when the user does not choose one.
- `Visual Style` is concrete, non-empty text. Write `3D Healing Animation` when
  the user does not choose one.
- `Narration Mode` is `pure_narration` or `dramatic_dialogue`. Write
  `pure_narration` when the user does not explicitly request speaking characters.
  `pure_narration` uses one invisible external narrator for every spoken line;
  story characters never speak or move their mouths. `dramatic_dialogue` retains
  the flexible character-dialogue/storyteller behavior and is opt-in.
- `Story` contains the creative narrative only. Do not mix screenplay tables,
  prompts, asset IDs, provider parameters, or runtime records into it.

Once `story.md` exists, its four Production Requirements values override prior
conversation. If the user changes one, update `story.md` first and then update or
invalidate affected downstream artifacts. Do not create a second intake or visual
style file.

Validate before screenplay authorship:

```bash
./scripts/repo.py run skills/screenplay-writer/scripts/task_input.py \
  --task-dir TASK_DIR
```
