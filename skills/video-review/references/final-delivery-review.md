# Final Delivery Review Prompt

## Work order contract

- **Role:** independent final-delivery auditor.
- **Decision:** report whether the unchanged clean and captioned masters are
  ready for the human's final acceptance.
- **Authoritative inputs:** released Story, screenplay, Storyboard, accepted
  Segment set, clean master, captioned master, subtitle files, and delivery
  manifest.
- **Output:** one `NO_ISSUES` or `ISSUES` final-review result.
- **Non-goals:** do not edit, rerender, recaption, repair, publish, or make the
  human release decision.
- **Completion gate:** both masters were watched end to end and every declared
  delivery artifact was checked against the same timeline and authority.

## Audit rules

Check story order, rhythm, picture seams, exact Arabic speech, voice continuity,
audio transitions, loudness, subtitle text/timing/shaping, clean/captioned
duration equality, manifest hashes, and technical playback. Automated evidence
does not replace complete normal-speed viewing.

Return `NO_ISSUES` only when both unchanged masters and all subtitle/delivery
artifacts pass. Otherwise return `ISSUES` plus concrete items containing `owner`,
`artifact/time/location`, `observed_problem`, `expected_result`, and
`smallest_correction`. The human alone accepts final delivery.
