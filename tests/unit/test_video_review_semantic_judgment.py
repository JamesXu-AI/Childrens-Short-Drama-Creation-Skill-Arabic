from __future__ import annotations

from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def _read(relative: str) -> str:
    return (REPOSITORY_ROOT / relative).read_text(encoding="utf-8")


def _words(text: str) -> str:
    return " ".join(text.split())


def test_picture_review_is_artifact_first_not_storyboard_checklist() -> None:
    prompt = _words(_read("skills/video-review/references/picture-review.md"))

    audience_pass = prompt.index("Watch the complete picture set at normal speed")
    authority_pass = prompt.index("Only then compare the observed story")

    assert audience_pass < authority_pass
    assert "not a shot-by-shot acceptance checklist" in prompt
    assert "Accept semantic equivalence" in prompt
    assert "A deviation is not itself a defect" in prompt
    assert "Do not attach non-blocking notes" in prompt


def test_video_review_requires_material_impact_before_regeneration() -> None:
    playbook = _read("skills/video-review/PLAYBOOK.md")
    picture_prompt = _read("skills/video-review/references/picture-review.md")
    continuity_prompt = _read(
        "skills/video-review/references/predecessor-continuity-review.md"
    )

    assert "Regeneration is the last resort" in playbook
    assert "material_impact" in picture_prompt
    assert "rule out preserving the usable picture" in _words(picture_prompt)
    assert "reframing, transition editing" in picture_prompt
    assert "authorized passive cropped foreground edge" in picture_prompt
    assert "Prefer adapting the not-yet-generated successor" in continuity_prompt
    assert "does not by itself justify regenerating" in continuity_prompt
    assert "compiled visual-role layers separate" in continuity_prompt


def test_visual_role_contract_keeps_presence_primary_and_partial_separate() -> None:
    storyboard_contract = _words(
        _read(
            "skills/previsualize-cinematography/references/storyboard-contract.md"
        )
    )
    authoring_contract = _words(
        _read(
            "skills/virtual-production/references/"
            "seedance-2-prompt-authoring-contract.md"
        )
    )
    audit_contract = _words(
        _read(
            "skills/virtual-production/references/seedance-2-prompt-audit-contract.md"
        )
    )

    assert "three different questions" in storyboard_contract
    assert "permission, not a requirement" in storyboard_contract
    assert "Never translate `must_remain_present`" in authoring_contract
    assert "Story presence does not require current-frame visibility" in audit_contract


def test_audio_and_final_reviews_start_with_finished_viewing_experience() -> None:
    audio_prompt = _read("skills/video-review/references/audio-av-review.md")
    final_prompt = _read("skills/video-review/references/final-delivery-review.md")

    normalized_audio = _words(audio_prompt)
    assert "judge the finished scene's natural performance" in normalized_audio
    assert "before using Storyboard rows as a checklist" in normalized_audio
    assert "First watch each master end to end as an audience member" in final_prompt
