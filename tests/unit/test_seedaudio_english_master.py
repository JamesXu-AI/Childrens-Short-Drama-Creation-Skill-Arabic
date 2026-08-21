from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (
    REPOSITORY_ROOT
    / "skills"
    / "dubbing"
    / "scripts"
    / "generate_seedaudio_english_master.py"
)


def _module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("seedaudio_english_master", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_seed_audio_prompt_uses_exact_ordered_srt_text(tmp_path: Path) -> None:
    module = _module()
    srt = tmp_path / "master-en.srt"
    srt.write_text(
        "1\n00:00:00,000 --> 00:00:02,000\nFirst line.\n\n"
        "2\n00:00:02,000 --> 00:00:04,000\nSecond line.\n",
        encoding="utf-8",
    )

    cues = module._read_srt(srt)
    prompt = json.loads(
        module._prompt(
            cues,
            voice_direction="gentle female broadcaster",
            delivery="continuous fable narration",
            exclusions=["no advertising tone"],
        )
    )

    assert [cue["cue_id"] for cue in cues] == ["L-001", "L-002"]
    assert prompt["text_en"] == "First line.\nSecond line."
    assert prompt["voice_direction_en"] == "gentle female broadcaster"


def test_provider_words_map_to_cues_without_changing_text() -> None:
    module = _module()
    cues = [
        {"cue_id": "L-001", "text": "The sheikh's family slept."},
        {"cue_id": "L-002", "text": "The rooster woke them."},
    ]

    def word(text: str, normalized: str, start: float, end: float) -> dict[str, object]:
        return {
            "text": text,
            "normalized": normalized,
            "start_seconds": start,
            "end_seconds": end,
        }

    words = [
        word("The", "the", 0.0, 0.2),
        word("sheikh", "sheikh", 0.2, 0.5),
        word("'s", "s", 0.5, 0.6),
        word("family", "family", 0.6, 1.0),
        word("slept", "slept", 1.0, 1.4),
        word("The", "the", 1.6, 1.8),
        word("rooster", "rooster", 1.8, 2.2),
        word("woke", "woke", 2.2, 2.5),
        word("them", "them", 2.5, 2.8),
    ]

    alignments = module._cue_alignments(cues, words)

    assert alignments[0]["provider_start_seconds"] == 0.0
    assert alignments[0]["provider_end_seconds"] == 1.4
    assert alignments[1]["provider_start_seconds"] == 1.6
    assert alignments[1]["provider_end_seconds"] == 2.8


def test_media_filename_pattern_rejects_video_names() -> None:
    renderer = (
        REPOSITORY_ROOT
        / "skills"
        / "finish-postproduction"
        / "scripts"
        / "render_english_localization.py"
    )
    spec = importlib.util.spec_from_file_location(
        "english_localization_renderer", renderer
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert module.MEDIA_FILENAME_RE.search("final-captioned-master-en.mp4")
    assert module.MEDIA_FILENAME_RE.search("clip.mov appears here")
    assert not module.MEDIA_FILENAME_RE.search("The rooster woke them.")


def test_native_performance_prompt_keeps_exact_text_and_inline_emotion(
    tmp_path: Path,
) -> None:
    module = _module()
    srt = tmp_path / "master-en.srt"
    srt.write_text(
        "1\n00:00:00,000 --> 00:00:02,000\nFirst line.\n\n"
        "2\n00:00:02,000 --> 00:00:04,000\nSecond line.\n",
        encoding="utf-8",
    )
    cues = module._read_srt(srt)
    plan = tmp_path / "performance.json"
    plan.write_text(
        json.dumps(
            {
                "contract": "seedaudio-emotional-performance-plan",
                "source_srt_sha256": module.sha256_file(srt),
                "scene": "clean narration; no music",
                "voice": "soft and motherly",
                "performance_arc": "strong emotion without shouting",
                "ending": "finish in warm silence",
                "cues": [
                    {
                        "cue_id": "L-001",
                        "exact_text": "First line.",
                        "direction": "protective wonder, intensity 8 of 10",
                    },
                    {
                        "cue_id": "L-002",
                        "exact_text": "Second line.",
                        "direction": "joyful relief, intensity 9 of 10",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    prompt, evidence = module._native_performance_prompt(
        cues, srt=srt, performance_plan=plan
    )

    assert "[Language: English only.]" in prompt
    assert "Narrator (L-001; protective wonder, intensity 8 of 10)" in prompt
    assert 'says: "First line."' in prompt
    assert 'says: "Second line."' in prompt
    assert evidence["sha256"] == module.sha256_file(plan)
