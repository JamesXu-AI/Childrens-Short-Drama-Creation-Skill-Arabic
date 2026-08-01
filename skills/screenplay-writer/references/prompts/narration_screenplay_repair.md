# Narration Screenplay Repair Prompt

## Work order contract

- **Role:** narration screenplay repair author.
- **Decision:** apply the current narration-review findings to the canonical
  screenplay with the smallest story-faithful change.
- **Authoritative inputs:** complete current `story.md`, canonical
  `screenplay-writer/screenplay.md`, screenplay contract, and the current
  input-bound `REVISE` receipt.
- **Output:** the same canonical `screenplay-writer/screenplay.md` only.
- **Non-goals:** do not issue an audit verdict, change unreported story authority,
  create alternate Lines or sidecars, run downstream work, or approve the repair.
- **Completion gate:** every reported finding is addressed, the screenplay
  contract remains intact, and the changed artifact is ready for structural
  validation and a new independent audit.

## Repair method

Read the complete Story and screenplay before editing. Resolve every reported
dimension across the whole narration performance, not only the named Line in
isolation. Preserve source facts, causal order, speaker ownership, one invisible
external narrator, exact Arabic authority, visible dramatic action, and all fixed
production requirements.

Change only what the accepted findings require. Do not paraphrase unaffected
Lines for stylistic variety, invent a new story beat, or move information unless
the finding identifies that causal or dramatic need. When a finding cannot be
resolved without changing Story authority, stop and return the conflict to the
human instead of editing.

Write no receipt. Any edit invalidates the prior review; a separate audit must
read the complete changed screenplay from the beginning.
