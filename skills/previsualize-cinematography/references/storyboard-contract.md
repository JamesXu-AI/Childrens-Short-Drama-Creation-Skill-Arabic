# Single-File Cinematic Storyboard Contract

Cinematography releases exactly one UTF-8 file:

```text
previsualize-cinematography/storyboard.md
```

The Storyboard is human-readable production authority and the sole local
virtual-production source.
Do not create `storyboard-compile-manifest.json`, `storyboard.data.json`, a trace,
ledger, review object, or any second representation.

## Contents

- [Required order](#required-order)
- [Project Direction](#project-direction)
- [Generation Plan](#generation-plan)
- [Location State Plan](#location-state-plan)
- [Character Segment State Plan](#character-segment-state-plan)
- [Speech Transition Plan](#speech-transition-plan)
- [Generation Segment](#generation-segment)
- [Continuity Review](#continuity-review)
- [Acceptance](#acceptance)

## Required order

1. `# Cinematic Storyboard: <title>`
2. `## Project Direction`
3. `## Generation Plan`
4. `## Location State Plan`
5. `## Character Segment State Plan`
6. `## Speech Transition Plan`
7. consecutive `## Generation Segment N — <dramatic label>` sections
8. `## Continuity Review`

Use Markdown tables for exact mappings and concise prose for integrated direction.
Do not embed JSON or YAML.

## Project Direction

The `Field | Value` table preserves exact `Target Country`, `Target Language`,
`Visual Style`, `Aspect Ratio`, `Resolution`, and `Narration Mode` from screenplay
Production Information. Storyboard never resets them to defaults.

Use a `Field | Value` table that states target country, target language, runtime,
aspect ratio, audience point of view, visual progression, camera grammar,
shot-size/intimacy grammar, visible-character economy, eyeline-axis grammar,
lighting/color grammar, production-design motifs, performance grammar, Arabic-dubbing
grammar, and editorial rhythm. Use exact field names `Visible Character Economy`,
`Eyeline Axis Grammar`, and `Shot Size and Intimacy Grammar`. The values must state
the fewest-character composition baseline, how A/B screen sides and the camera side
of the axis remain stable, that ECU/CU/MCU dominate, and that a wider Shot exists
only for the shortest readable part of a story-required position change. Every
value must be a chosen production decision, not a menu, slogan, or generic
adjective such as `cinematic`, `epic`, or `beautiful`.
Use exact rows `Target Country`, `Target Language`, `Visual Style`, `Resolution`,
`Narration Mode`, and `Aspect Ratio`; Aspect Ratio is `16:9`. In
`narration`, every speech-transition row keeps the same external narrator
visually absent and directs all visible characters not to lip-sync or articulate
speech to the narrator. Silent non-speech mouth or beak expression remains
allowed. In
`non_narration`, every speech row is on-camera story-character dialogue and no
narrator/storytelling row is allowed.

For `narration`, direct a narration-led film rather than dialogue coverage with
muted mouths. First map each narrator phrase to the visual beat that complements
it: preparation, action, discovery, reaction, decision, consequence, or
transition. Then choose Shots around that visual change, not around an imaginary
character speaker. Replace shot/reverse-shot turn taking with expressive eyes,
posture, spatial distance, hands/paws, object interaction, hesitation, approach,
withdrawal, and changed state. The picture must remain dramatically legible when
muted and must not make characters mime the narrator's words. No visible character
may whisper, mutter, shout, sing, or perform conversational lip movement.

Use narrator breath and semantic phrase boundaries to place reactions, inserts,
J/L cuts, visual-world changes, and Segment boundaries. A continuous narrator
thought may bridge Shots or worlds while the body remains absent. Preserve one
coherent narrator perspective and emotional trajectory across the complete film;
do not restart tone independently in each Segment.

## Generation Plan

Use one row per future Seedance video task:

```text
Segment | Screenplay Range | Scene | Duration Seconds | Operation | Predecessor | Seam | Internal Shots | Packing Reason
```

The Segment ID is internal traceability. Duration is an integer from 4 through 15.
`Operation` is `multimodal_reference`, `video_extension`, or `text_to_video`.
Several compatible internal shots may belong to one Segment. Do not create one
Segment merely because the view, speaker, reaction, or scale changes.
Choose the number of internal Shots by cinematic judgment. No fixed quota and no
downstream Prompt paragraph count follows from this table.

## Location State Plan

Use one row per Generation Segment:

```text
Location State Chain | Segment | Relationship | State Source | Temporal Evidence | World and Population Evidence | Persistent Anchors | Allowed Changes
```

`Relationship` is `independent`, `adjacent_continuation`,
`adjacent_coverage_reset`, `nonadjacent_revisit`, or `reset_with_reason`. A location returning after an
insert, flashback, imagined sequence, or another location is not independent when
its diegetic set state continues. It must name the latest prior Segment in the same
state chain as `State Source`.

The two evidence columns separate facts that one image or video may not show
together:

- `Temporal Evidence` names the latest approved final state for current action
  phase, performance, gaze, character, and mutable-prop state;
- `World and Population Evidence` names the approved Location master and, after a
  visible set-state change, any latest approved readable wide state needed for
  furniture, fixed props, landmarks, embedded NPC roster, population density, and
  offscreen world objects.

For an independent opening, temporal evidence is `none` and world evidence is the
approved Location master. Every continuation and revisit retains that world
authority in addition to its temporal source. A predecessor video or close final
frame proves only the recently visible action state; it never owns the offscreen
set or complete population and never proves that an offscreen anchor or NPC
disappeared. When a visible change makes the original Location image stale, add the
latest approved readable wide state without dropping the Location identity.
For `adjacent_coverage_reset`, `Temporal Evidence` is exactly
`semantic_state_only_no_provider_media`: name the direct predecessor as State
Source for semantic review, but do not bind its image or video into the provider
request.
`Persistent Anchors` comes directly from the current production-design plan's
Location fields: `fixed_set_elements_en`, fixed obstacles, fixed-prop placements,
landmarks, and any screenplay-owned mutable prop that has not been moved or removed
on screen. Do not create or read a second location-continuity package. `Allowed
Changes` names only changes caused by an approved visible action or an explicit
reset reason.

## Character Segment State Plan

Use one row for every independently controlled character whose presence, absence,
occlusion, entrance, exit, or re-entry matters in a Generation Segment:

```text
Location State Chain | Segment | Screenplay Entity ID | Character Asset ID | State Source | Incoming Presence | Segment Presence Rule | Required Visible Shots | Allowed Occlusion | Position, Injury and Condition | Transition Cause | Outgoing Presence
```

`Incoming Presence` and `Outgoing Presence` are `visible`,
`present_offscreen`, `occluded`, or `absent`. `Segment Presence Rule` is exactly
one of:

```text
must_remain_visible | must_remain_present | enter | re_enter | reveal |
conceal | exit | remain_absent | reset_with_reason
```

`must_remain_visible` means the same character is readably present in every
internal Shot; camera crop, foreground action, or a new Segment may not erase it.
`must_remain_present` permits an authored crop or named occluder but not a physical
exit. A character can become `absent` only through an explicit `exit` or an
authored `reset_with_reason`. A later visible return from `absent` is `re_enter`,
never a silent new appearance. A character that remains in the same Location state
chain with non-absent outgoing presence must have a state row in every later
Segment until a valid exit occurs, even when the character has no dialogue or
primary action.

These fields encode three different questions and must never be collapsed:

1. `Incoming Presence`, `Segment Presence Rule`, and `Outgoing Presence` answer
   whether the character remains in the story space.
2. `Required Visible Shots` plus the Segment's `Visible Character Economy` answer
   which character performance the audience must read in each Shot.
3. `Allowed Occlusion` answers how a still-present but non-primary character may
   preserve spatial continuity: fully outside crop, behind one named occluder, or
   as an optional passive cropped foreground edge with exact placement.

For a passive partial edge, name the permitted body/wardrobe/prop fragment and
frame edge and forbid face, gaze, new action, reaction, or competing performance.
It does not satisfy a required-visible obligation and it is not an additional
story-active subject. The Prompt may choose the stricter completely off-crop
realization because the partial edge is permission, not a requirement. Conversely,
`must_remain_present` never means readably visible in every Shot; use
`must_remain_visible` when that is truly required.

`Screenplay Entity ID` traces the row to the exact upstream `Character Scene
States` authority. Cinematography must preserve that table's two axes:

- `present_in_location` remains non-absent even when the camera crops the subject;
- `visible_every_shot` compiles to `must_remain_visible` in every internal Shot;
- `visible_in_required_shots` compiles to internal Shots covering every named
  screenplay Shot;
- `may_be_offscreen` may use a named crop or occlusion but never physical absence;
  and
- `must_remain_absent` compiles to `remain_absent`.

These are minimum visibility obligations for individuals and NPC ensemble fields.
For a named/story-active individual, identity, injury, condition, and position are
strict. For an anonymous NPC ensemble, the row controls group-level presence,
visibility, allegiance, and motivated entrance/exit only. Exact generated member
count, species mix, and member-by-member identity are explicitly non-blocking so
long as the group does not abruptly pop in, vanish, duplicate as a second crowd, or
replace a story-active role.
Cinematography may show additional authorized roles, but it may not move a required role
off-screen to reduce reference load or generation risk. Every visually present,
provider-renderable role declared in the Segment state plan—including physically
present offscreen roles—must receive its asset-catalog identity/appearance-state
image in the downstream request; an internal ID or predecessor image cannot
substitute. A `remain_absent` role stays internal-only and contributes neither ID
nor positive image to the provider request. If all
required identity, world, temporal, and prop media exceed a verified provider
limit, repack the Generation Segment while preserving the visible composition.

`State Source` names that character's latest prior state row in the same Location
state chain. The current incoming presence must equal that source's outgoing
presence. `Required Visible Shots` names exact internal Shot numbers; for
`must_remain_visible` it contains every Shot. `Allowed Occlusion` is `none` or one
specific spatially stable per-Shot off-crop, occluder, or passive-partial rule.
When `must_remain_present` omits any internal Shot from `Required Visible Shots`,
`Allowed Occlusion` cannot be `none`. `Position, Injury and Condition`
carries identity state such as the injured elephant's bandaged leg, body side,
weight-bearing limit, and established mark. `Transition Cause` is `none` for a hold
and a concrete visible action, motivated cut, or declared ellipsis for every state
change.

The character row's `Location State Chain` must exactly equal its Segment's row
in `Location State Plan`; lifecycle continuity may never be carried on a parallel
character-only chain. Apply this complete transition truth table:

| Rule | Required transition |
| --- | --- |
| `must_remain_visible` | `visible -> visible`; every internal Shot is required |
| `must_remain_present` | same non-absent state -> same non-absent state; crop is not exit, and state changes use `reveal` or `conceal` |
| `enter` | first row for this chain/entity only; `absent -> non-absent`; visible Shot and cause required |
| `re_enter` | prior outgoing and current incoming are `absent`; outgoing becomes non-absent; visible Shot and cause required |
| `reveal` | `present_offscreen` or `occluded -> visible`; visible Shot and cause required |
| `conceal` | `visible -> present_offscreen` or `occluded`; visible transition Shot and cause required |
| `exit` | non-absent -> `absent`; visible transition Shot and cause required |
| `remain_absent` | `absent -> absent`; no visible Shot |
| `reset_with_reason` | any authored reset transition with a non-empty reason |

Required Shots remain in exact Shot order. Before an `enter`, `re_enter`, or
`reveal` trigger, the character may not leak into frame as a body part, shadow,
reflection, duplicate, or unexplained background figure. The transition Shot
must show an ordered path or occluder release; a completed state appearing on the
first frame is not evidence of a valid transition.

## Speech Transition Plan

Use one row per screenplay Line, in exact Line order:

```text
Transition ID | Segment | Line | Speaker and Mode | Trigger and Phrase Boundary | Listener and Mouth Behavior | J/L Cut and Visual Handoff | Voice and Ambience Continuity
```

`Transition ID` is consecutive from `T-001`. `Speaker and Mode` uses:

```text
<entity-id>; mode=<exact screenplay delivery mode>
```

Every remaining cell is concrete. State the completed phrase or breath point,
listener reaction, speaking and non-speaking mouth ownership, J/L cut or other
handoff, visual-world
change, voice identity, acoustic perspective, ambience crossfade, and music
behavior. In `narration`, every row keeps the one external narrator absent and
uses no positive narrator image/video reference. In `non_narration`, every row is
on-camera story-character dialogue and no narrator/storytelling handoff exists.

## Generation Segment

Each Segment contains these sections in order.

### Segment Direction

Use a `Field | Value` table with:

```text
Segment ID
Screenplay Scene and Units
Duration Seconds
Dramatic Change
Audience Point of View
Scene and Environment
Incoming State
Outgoing State
Operation
Predecessor and Evidence
Continuity Requirement
Coverage Reset Requirement
Location State Chain
Temporal Continuity Evidence
World and Population Evidence
Authorized Population
Character Segment States
Required Presence Locks
Visible Character Economy
Eyeline Axis and Screen Direction
Persistent Anchors
Anchor Visibility Requirement
Style and Image Quality
Concise Constraints
```

### Reference Plan

Use:

```text
Provider Token | Provider Role | Asset Namespace | Readable Subject | Purpose | Shot Scope | Forbidden Inheritance
```

Provider tokens use `@ImageN` or `@VideoN`; `@AudioN` remains forbidden.
Storyboard speech windows provide timing authority for final voice placement;
they are not wholesale audio-cut intervals. In `narration`, Seedance generation
must be picture-only with no narrator-synchronized or speech-like character
articulation, and ElevenLabs later owns
the sole external narration. In `non_narration`, only detected character speech
is removed, the mixed Seedance track is digitally silent inside those cuts and
unchanged elsewhere, and ElevenLabs owns only the final Arabic character voices;
silent Seedance generation is invalid only in that mode.
Each token gets one clear purpose stated in natural
language. `Asset Namespace` is internal runtime mapping;
`Readable Subject` is the human-facing character, place, or prop name virtual production
must use. A token may be repeated only when it has genuinely separate purposes.

The Location token owns the dressed set and its production-design-approved embedded
NPC population. Do not bind those NPC assets again. Bind every required
`independent_performer_asset_ids` character or ensemble separately for identity,
state, and performance. If an embedded NPC must speak, enter or exit on cue,
interact, change state, carry a directed gaze/reaction, or preserve individual
identity, stop and return the classification to production design.

Every Segment set in a Location binds that Location master across every internal
Shot, including a video extension. `Authorized Population` names the exact embedded
population already inside the Location plus the independent performers allowed in
this Segment. No predecessor frame or video may authorize a new person, animal,
silhouette, reflection, or distant bystander.

Every authorized independent performer has one Character Segment state row. Also
retain any prior non-absent character from the same Location state chain, even when
that character is temporarily offscreen or occluded. `Required Presence Locks`
translate those rows into readable, observable constraints: who must remain visible,
who remains physically present outside the crop, who may be hidden behind which
occluder, which non-primary role may contribute a passive cropped edge without a
face or performance, and which explicit event authorizes entrance, exit, reveal,
concealment, or re-entry.

`Visible Character Economy` names the minimum story-active subjects actually
visible in each Ordered Shot, normally one subject or one speaker/listener pair,
and names which still-present roles remain outside the crop or have an optional
passive-partial allowance. A passive edge never changes the named primary picture
subjects. `Eyeline Axis and
Screen Direction` states the interaction axis, A/B marks, A/B screen sides and
opposed look directions, camera side, and any motivated neutral move or
re-establishment. For a non-interaction Segment, state the single subject's screen
direction and the off-screen target that replaces a two-person axis.

For a serial successor, `Predecessor and Evidence` and `Temporal Continuity
Evidence` explicitly state that virtual production must inspect the actual approved
predecessor before submitting the successor and adapt the current Segment when its
real landing, action phase, prop position, character state, camera, or audio differs
from the plan. The successor's Reference Plan must make every character/Location
input auditable during that check. Every video extension, including the first, uses
the white-model quality reset: its `@Video` is structural/motion evidence only,
while the Location master and one current high-resolution identity/appearance image
for every declared role restores the final look; predecessor audio is stripped
before Seedance.

`Coverage Reset Requirement` is `not_required` unless the immediately prior
same-Scene boundary used either a soft last-frame reference or an extension. The
next Segment uses the exact value
`required: no_predecessor_media; opening=<first Shot Size>;
camera_break=new_angle_new_viewpoint_new_composition`. Its first Ordered Shot must be
`extreme_close_up`, `close_up`, or `medium_close_up`. This is a camera/coverage
reset, not a story-state reset, and its `Transition and Camera` cell must name the
decisive new angle, viewpoint, composition, or camera side. If the predecessor
action is unfinished, repack or finish it before this boundary.

### Ordered Shots

Use one row per ordered internal shot:

```text
Shot | Screenplay Shot | Shot Size | Transition and Camera | Subject Action and Expression | Space, Blocking and Gaze | Persistent Anchors | Lighting and Color | Dialogue and Dubbing Audio | Landing and Edit
```

For every Shot:

- set `Shot Size` to exactly one of `extreme_close_up`, `close_up`,
  `medium_close_up`, `medium`, `medium_wide`, `wide`, or `extreme_wide`;
- treat `extreme_close_up`, `close_up`, and `medium_close_up` as the normal scale
  for decisive faces, eye lines, breaths, paws/hands, wounds, clues, reactions,
  speech, listening, and story-critical details. These three sizes must outnumber
  all other sizes across the complete Storyboard. Use insert/reaction/POV intent
  inside the camera and action fields while retaining one physical Shot Size;
- use `medium` only when a small shared action or two-character relationship
  cannot read in MCU;
- use `medium_wide`, `wide`, or `extreme_wide` only for the shortest readable
  portion of a story-required entrance, exit, crossing, approach, retreat,
  transfer between marks, or other consequential position change. Prefix `Space,
  Blocking and Gaze` with `position-change exception:` and name the start mark,
  path, landing mark, changed relation, and tight attention target that follows.
  Never place two wider Shots consecutively;
- do not use a wide frame because a Scene or Segment begins, scenery or scale is
  attractive, several roles remain physically present, the set has not appeared
  recently, or variety is desired;
- preserve or tighten screenplay `close_up`, `extreme_close_up`, `insert`, and
  `reaction` intent. Compiling any of them to `medium_wide`, `wide`, or
  `extreme_wide` is forbidden;
- author the transition and camera behavior the event needs; keep a Shot locked or
  give it one dominant move. Put a motivated camera change in the next Shot instead
  of stacking push, pull, pan, tilt, crane, and orbit instructions together;
- name the readable subject and exact visible action;
- refine story-bearing movement by body part, range, speed, force, and causal
  transition or inertia when relevant;
- preserve entrances, landing positions, gaze, addressees, listener reactions,
  wounds, props, and action completion from the screenplay;
- preserve the Segment's declared eyeline axis and screen directions in every
  single, OTS, reaction, and reverse; the camera never becomes an addressee;
- name which persistent set/prop anchors remain visible, which are temporarily
  outside the frame or occluded, and which later Shot re-establishes them;
- place exact dialogue verbatim beside its speaker and trigger; virtual production converts it
  to Seedance `{exact words}` notation without changing the authority text. Prefix
  the cell with the exact Line ID, speaker, delivery mode, and Transition ID, and
  state the active mouth, listener mouth/reaction, and audio handoff;
- in `narration`, treat the exact text as external narrator audio rather than
  character dialogue: name the complementary silent visual beat, explicitly
  forbid narrator-driven lip sync or speech-like articulation while allowing
  natural non-speech mouth or beak expression, and never invent guide speech;
- begin every speech-bearing cell with this exact machine-readable prefix, followed
  by natural-language performance and sound direction:

```text
L-NNN; window=START-END; speaker=entity-id; mode=delivery_mode; transition=T-NNN; text="exact words"
```

  `START-END` is the Segment-local subtitle/edit window in seconds. Every speech
  window must pass the shared strict Arabic gate: the text contains Arabic
  script, contains no Latin letters, and uses no more than 2.6 Arabic
  words/second, with 0.25 seconds of line start/end allowance. The complete
  Storyboard blocks release if any Line fails.
  A cell with no speech begins with `none;` and describes intentional silence;
- state exact ElevenLabs voice continuity, silence, and the settled landing;
- use editorial timing descriptions when they clarify the event. Keep exact source
  timing in planning authority, but virtual production must translate it into event order and
  natural rhythm instead of model-facing ranges such as `0-3 seconds`.

### Prompt Translation Notes

Use a short prose paragraph that states what virtual production must prioritize and what may
be compressed. It must not introduce new story action or repeat every Shot row.
It must not prescribe Prompt headings, paragraphs, Shot labels/count, movement
count, word count, vocabulary, or timing syntax.
It must explicitly carry the Segment's minimum visible-character composition,
eyeline axis and screen directions, close-up dominance, and every labeled
position-change exception into the final Prompt.
It must also tell virtual production to keep every model-facing instruction in
English, preserve exact Arabic speech only inside literal braces, and copy each
model-authored per-Shot `Character Presence` direction without weakening the
Storyboard state authority.

Also state the media budget decision. Prefer four or five total provider references
when sufficient and order identity-critical references first, but treat those as
recommendations only. Bind an identity/appearance-state image for every
provider-renderable visible/present role. Keep `remain_absent` states and every
audio reference out of Seedance provider media. Repack only when the
complete required media set exceeds a verified provider capacity; never satisfy a
recommendation by dropping a role image.

## Continuity Review

Use one compact table covering adjacent edits and nonadjacent location revisits:

```text
Boundary or Revisit | From | To | Relationship | State Evidence | Persistent Inheritance | Audio Inheritance | Editorial Reason
```

Use a soft predecessor-last-frame image for one settled same-Scene cut or mandatory
white-model predecessor extension for one unfinished phase. After either, use
`adjacent_coverage_reset` on the next same-Scene boundary: semantic predecessor
review continues, but the provider receives no predecessor media and the new
Segment opens on strong tight coverage. Use independent generation only at a
genuine discontinuity. A nonadjacent revisit waits for its named state source
review even when the edit itself is a dissolve or a time-and-place return.
The return may choose a new camera, but it may not reset furniture, landmarks,
wardrobe, injury, mutable props, or character state without an authored cause.

## Acceptance

Accept only when:

- every approved screenplay Shot and Line appears exactly once;
- every screenplay Line appears once in Speech Transition Plan and once in its
  owning Ordered Shot with the same speaker, delivery mode, and exact text;
- every speaker or delivery-mode switch has a phrase/breath boundary, listener
  response, mouth behavior, edit handoff, and voice/ambience continuity;
- the narration-mode narrator stays absent with no positive image binding, while
  non-narration contains no narrator/storytelling cue;
- action, blocking, gaze, camera, light, sound, and landing describe one reachable
  event rather than separate checklists;
- entrances retain trigger, first visibility, path, landing, and witness response;
- injuries and consequences remain as clear as the screenplay requires;
- every camera behavior has a story reason and each Shot has at most one dominant
  camera move;
- every Ordered Shot declares one valid Shot Size; decisive faces, reactions,
  active body details, clues, and story-bearing information receive tight coverage,
  ECU/CU/MCU outnumber all other Shots, and every medium-wide or wider Shot is a
  labeled shortest-readable position-change exception followed directly by tight
  attention;
- each Segment states the minimum visible-character composition and a concrete
  eyeline axis/screen-direction contract; singles, OTS, reactions, and reverses
  preserve it;
- no screenplay `close_up`, `extreme_close_up`, `insert`, or `reaction` is widened
  to `medium_wide`, `wide`, or `extreme_wide`, and no Scene or Segment defaults to
  repeated frontal stage-tableau coverage;
- body action names the relevant part, degree, speed, force, and transition when
  those details matter, while emotion is visibly externalized;
- reference planning identifies one stable subject label and responsibility per
  token, puts the most identity-critical declaration first, normally stays within
  four or five references, and never independently references more than four
  performers;
- every Segment appears once in the Location State Plan;
- every Segment supplies Location-owned world/population evidence; every
  continuing or revisited location also names the latest earlier source in the
  same state chain and supplies temporal evidence;
- every authorized independent performer has one Character Segment state; every
  non-absent outgoing character continues into the next Segment in the same
  Location state chain until a visible exit or explicit reset, and no absent
  character reappears without `re_enter`;
- every Character Segment state traces to one screenplay Character Scene State,
  preserves diegetic presence, and meets or exceeds every upstream individual and
  closed-ensemble visibility obligation;
- no persistent anchor disappears across a revisit without a visible action,
  explicit reset reason, or a later re-establishing Shot after temporary occlusion;
- Generation packing serves the finished edit rather than bookkeeping;
- no field is mechanically filled, generic, repeated, or contradictory;
- the release directory contains only `storyboard.md`.
