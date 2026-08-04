# Seedance Prompt Audit Contract

## Work order contract

- **Role:** independent Seedance Prompt auditor.
- **Decision:** pass or fail one unchanged Segment Prompt against unchanged
  Storyboard authority and the current authoring/audit contracts.
- **Authoritative inputs:** complete current Storyboard, exact `segment-NNN.md`,
  deterministic per-Shot visual-role compilation, resolved bindings, authoring
  contract, and this audit contract.
- **Output:** one complete explicit audit verdict consumed by
  `audit_segment_prompts.py`.
- **Non-goals:** do not edit the Prompt or Storyboard, fill missing authority,
  call Seedance, approve human confirmation, or repair a failed check.
- **Completion gate:** every required semantic check has an explicit `PASS` or
  `FAIL`; any failure ends this audit and routes to a separate owner.

## Audit scope

Independently verify that `virtual-production` followed the generation-time
[Seedance 2.0 Prompt Authoring Contract](seedance-2-prompt-authoring-contract.md).
The approved Storyboard supplies facts; the Segment Prompt expresses them;
the department's separate internal gate decides whether that unchanged Prompt is
safe to show for human confirmation and submit to Seedance.

## Required order

```text
Global Setup and Reference Map:
Shot 1: <Storyboard-authorized English shot size>.
...
Shot N: <Storyboard-authorized English shot size>.
Quality and Constraints:
```

The global section locks operation, approved style, identities, environment,
continuity, visible-character economy, eyeline axis, framing doctrine, and audio
ownership. Each Shot is one time slice in authored event order; model-facing
second ranges are forbidden.

Each Shot must state these labels exactly once:

```text
Dominant Camera Behavior:
Storyboard Transition and Camera Authority:
Character Presence:
Subject and Action:
Setting and Environment:
Persistent Anchors:
Lighting and Tone:
Landing and Edit:
```

The audit also requires the exact Storyboard camera, action/expression,
space/blocking/gaze, persistent-anchor, lighting/color, and landing/edit
authority inside its owning Shot block. A well-formed paraphrase that changes or
omits authority still fails.

`Character Presence:` is stricter than ordinary prose: the reviewer must compare
it directly with the Storyboard Character Segment State Plan and judge complete
semantic fidelity. There is no compiler-generated English answer to copy. The audit rejects a Prompt
that permits a character before an authored entrance/re-entry/reveal, silently
drops a present character, or omits the visible path of an entrance,
concealment, or exit.

Audit the three visual-role layers independently. Story presence does not require
current-frame visibility. Only `Required Visible Shots` identifies mandatory
readable performers. `Allowed Occlusion` may authorize a passive cropped
foreground fragment for spatial continuity; that fragment must have no face,
gaze, new action, reaction, or competing performance and does not count as a
primary subject. Because the allowance is optional, a stricter Prompt that keeps
the role entirely outside crop still passes. Fail any Prompt that upgrades
`must_remain_present` to all-Shot full visibility or turns a passive edge into an
extra reacting character.

## Eight core elements

| Element | Required authority |
| --- | --- |
| Precise subject | Readable reference map and visible-character direction |
| Action details | Storyboard Subject Action and Expression |
| Setting/environment | Location state, anchors, space, blocking, and gaze |
| Lighting/tone | Storyboard Lighting and Color |
| Camera | One dominant camera family in each Shot |
| Visual style | Exact approved project Visual Style |
| Image quality | Mandatory final quality directive |
| Constraints | Anti-distortion fallback plus project prohibitions |

Missing creative information is not an invitation to improvise. Fail and route
the issue to the owning upstream department.

## Reference mapping

- Use only the Storyboard tokens `@ImageN` and `@VideoN`; reference audio is
  forbidden in this Arabic branch.
- Declare every token before Shot 1 as
  `@ImageN (readable subject)` or `@VideoN (readable subject)`.
- Follow every later token occurrence immediately with a readable noun in
  parentheses, such as `@Image1 (Grandfather)`.
- Never expose an internal `asset-...` identifier to Seedance.
- Give every reference one declared job and preserve its forbidden-inheritance
  rule.
- Long images, contact sheets, and nine-grid composites are not atomic provider
  references. Return them to production design for splitting and approval.

## Camera gate

Every Shot declares exactly one dominant family: locked/static, pan, tilt,
dolly/push/pull, track/truck/follow, pedestal, arc/orbit, crane/jib, or zoom.
Cuts and dissolves are edit transitions, not simultaneous camera families.
Reject a Shot whose dominant-camera line names zero, two, or more families.

## Quality fallback

The final section must include this exact directive:

```text
High-detail cinematic clarity; stable character identity, face, clothing, and anatomy; readable facial features; no facial popping, extra limbs, object penetration, accidental cropping, distortion, logos, or watermarks.
```

Do not claim a resolution such as 4K when the verified provider parameter selects
another resolution.

## English model Prompt and Arabic speech ownership

The complete model-facing Prompt must be English except for exact authored
Arabic dialogue inside literal `{...}` braces. Every heading, reference noun,
name, camera term, style term, operation, constraint, and audio instruction must
remain English. It must use the sole audited speech-replacement mode, include the
exact directive selected by Narration Mode, and state the mode-selected audio
policy. In `narration`, it must forbid all Seedance audio, reserve the invisible
narrator for later exact ElevenLabs delivery, and forbid visible characters from
lip-syncing or articulating speech to it while allowing natural silent non-speech
mouth or beak expression. In `non_narration`, it must request native ambience/action sound and one
disposable guide performance, require later voice replacement, and allow no
narrator/voiceover/storytelling cue. The
immutable provider picture remains the sole virtual-production handoff. Complete
picture review precedes all dubbing work.
Music remains forbidden.

Every dialogue cue is an Arabic-only gate input, not generic target-language
text. It must contain Arabic script, contain no Latin letters, and appear exactly
once inside literal braces. An English line, bilingual line, transliteration, or
legacy English validation result fails the audit.

## Judgment boundary

Codex, not Python, owns the semantic audit. The reviewer must read the unchanged
Storyboard and complete Prompt and explicitly judge every required check. Python
may validate exact structure, hashes, language characters, IDs, and record shape;
it must never infer semantic equivalence from keywords or write default PASS
values for Storyboard fidelity, the eight elements, character presence, eyeline
direction, camera intent, mouth performance, or narrator ownership.

The record contains one explicit `PASS` or `FAIL` for every check named by the
current work order, including character lifecycle, eyeline/screen direction,
cue/mouth delivery, and off-camera narrator ownership. Any `FAIL` blocks human
confirmation and provider submission until the owning Prompt or upstream authority
is corrected by a separate work order and the complete review is performed again.

## PASS record

`seedance-prompt-internal-audit` records:

- exact Prompt SHA-256;
- source Storyboard SHA-256;
- `model_prompt_language=English`, `model_prompt_language_code=en`, spoken
  `language=Arabic`, `language_code=ar`, and each Arabic line's SHA-256;
- generation-time authoring and final-audit ruleset component hashes plus their
  combined SHA-256;
- each hard-check result;
- human-confirmation and provider-submission readiness.

Changing the Prompt, Storyboard, generation-time authoring contract, or this
audit contract makes the record stale. A stale record blocks preflight and
generation even if a human previously confirmed an older Prompt.
