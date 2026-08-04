# Finishing Contract

## Authority

`screenplay.md` owns story order and target language. `storyboard.md` owns
Generation Segment order, reference speech, speaker/order/mode, intended
Segment-local speech windows, safe landings, and edit/audio handoffs.
The validated `dubbing/dubbing-script.md` owns the final recorded Arabic wording,
conformed speech windows, and subtitle text. Each `segment-NNN.md` is the exact instruction that
produced its accepted media.

`load_segment_handoff` reads the Storyboard and exposes timing and safe-cut facts
without creating a creative companion file. Runtime production records, EDL,
boundary-QC data, subtitle cues, and delivery manifests are technical records only.
The production record's immutable `submitted_prompt` plus its generation-time
hash is the Provider provenance for an accepted picture. A later standards-only
Prompt or Storyboard migration does not rewrite that history or invalidate media
already released by artifact-first picture and audio/AV review; finishing verifies
the actual submitted Prompt technically and leaves semantic release to the root
Skill and video-review.

## Timeline

Postproduction requires one accepted audiovisual Segment per Storyboard row. It
first measures the actual picture and sound and then requires a complete
`llm-postproduction-repair-plan` written by the Editor and Restoration Master
model. The model decides exact picture source points, cuts, overlaps, transitions,
retained source ranges and internal deletions, local visual repairs, independent
audio splices and placement, gains, fades, bridges, or regeneration. Python does
not translate an authored transition label into an operation or duration.

The EDL is:

```text
.pending/finish-postproduction/post-production/picture-audio-edl.json
```

Every external seam receives actual final-3-second/first-3-second picture-and-sound
evidence, reversible pre-assembly measurement, and final-timeline measurement.
Generated Segment files remain read-only. A picture or audio trim is legal only
when the model declares the exact interval and the validator proves that every
Storyboard dialogue window remains intact.

## ElevenLabs-dubbed sound

Each accepted clip keeps its synchronized exact Arabic ElevenLabs dialogue,
Seedance-native effects, and the validated mix of Seedance non-dialogue original
audio outside dialogue intervals plus digital silence inside the dialogue cuts.
ElevenLabs generates
dialogue only; Seedance character speech and music remain forbidden.
The edit preserves the same established character voice across on-camera and
off-camera storytelling. Before timeline compilation, require the current
dubbing project voice-continuity gate: every speaker must have exactly one
Request ID matching one shared project Voice Master hash across all Segments.
Every source window, timeline offset, gain, fade, and terminal fade is explicit in
the model plan. The renderer never pads silence, invents a de-click duration, or
adds a terminal fade.

## Subtitle chain

```text
Dubbing-script Final Recording Text + final clean master ElevenLabs-dubbed audio
-> model-authored semantic subtitle-segmentation.json
-> measured word-timestamp alignment
-> picture/audio EDL ownership validation
-> subtitle-cues.json + SRT + VTT
-> captioned master
```

The dubbing script is the sole final speech/subtitle-text authority; the Storyboard
remains the upstream meaning, speaker, delivery-mode, and line-order constraint.
ASR is timing evidence only. Every dubbing-script line appears once in order, and the
alignment record includes the clean-master path and content hash. Missing audio,
an unavailable model, low-confidence coverage, or a cue outside its owning
Segment blocks delivery; there is no fallback to nominal Storyboard speech
windows or source-window timing overrides. Display-time adjustments remain
inside the owning Segment and never change dubbed audio.

The finish-postproduction model owns subtitle screen boundaries in
`.pending/finish-postproduction/subtitle-segmentation.json`. Python validates
cue coverage, exact normalized reconstruction, physical wrapping, timing, and
readability only; it never decides semantic splits from punctuation or word
count.

Burned-in Arabic captions use the repository-bundled, SHA-256-pinned Noto Sans
Arabic variable font through Pillow RAQM. No system-font discovery or fallback is
allowed. The declared Pillow package, RAQM/FriBiDi shaping support, the bundled
font, and its expected hash must all pass before rendering.

## Delivery

Release clean and captioned 16:9 masters, subtitle files, and a technical delivery
manifest. Both masters have equal timing and synchronized sound; captioned output
adds subtitle pixels only. Final technical state is `FINAL_MASTER_READY`.
