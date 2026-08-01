#!/usr/bin/env python3
"""Build one reviewed Seedance Segment's final exact ElevenLabs Arabic speech."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
SOURCE_ROOT = REPOSITORY_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from dubbing import (  # noqa: E402
    ArabicSegmentEmbeddingError,
    embed_arabic_segment,
)
from voice_casting import (  # noqa: E402
    MAX_REVIEWED_STABILITY,
    MAX_REVIEWED_STYLE,
    MIN_REVIEWED_STABILITY,
    MIN_REVIEWED_STYLE,
)

from arabic_short_drama.core.contract_ids import (  # noqa: E402
    VIDEO_REVIEW_VOICE_IDENTITY_GATE_CONTRACT,
)
from arabic_short_drama.core.json_io import (  # noqa: E402
    load_json_object,
    write_json_atomic,
)


def _parse_reviewed_cue_windows(
    values: list[str],
) -> dict[str, tuple[float, float]]:
    result: dict[str, tuple[float, float]] = {}
    for value in values:
        line_id, separator, raw_window = value.partition("=")
        start_text, comma, end_text = raw_window.partition(",")
        if (
            separator != "="
            or comma != ","
            or not line_id.strip()
            or line_id.strip() in result
        ):
            raise ValueError(
                "Each --reviewed-cue-window must be unique and use "
                "LINE_ID=START_SECONDS,END_SECONDS."
            )
        try:
            start = float(start_text)
            end = float(end_text)
        except ValueError as exc:
            raise ValueError(
                "Reviewed cue window bounds must be numeric seconds."
            ) from exc
        result[line_id.strip()] = (start, end)
    return result


def _parse_reviewed_cue_speeds(values: list[str]) -> dict[str, float]:
    result: dict[str, float] = {}
    for value in values:
        line_id, separator, speed_text = value.partition("=")
        if (
            separator != "="
            or not line_id.strip()
            or line_id.strip() in result
        ):
            raise ValueError(
                "Each --reviewed-cue-speed must be unique and use "
                "LINE_ID=SPEED."
            )
        try:
            speed = float(speed_text)
        except ValueError as exc:
            raise ValueError(
                "Reviewed cue speed must be a numeric ElevenLabs speed."
            ) from exc
        if speed < 0.7 or speed > 1.2:
            raise ValueError(
                "Reviewed cue speed must stay between 0.7 and 1.2."
            )
        result[line_id.strip()] = speed
    return result


def _parse_reviewed_cue_floats(
    values: list[str],
    *,
    option: str,
    minimum: float,
    maximum: float,
) -> dict[str, float]:
    result: dict[str, float] = {}
    for value in values:
        line_id, separator, number_text = value.partition("=")
        line_id = line_id.strip()
        if separator != "=" or not line_id or line_id in result:
            raise ValueError(
                f"Each {option} must be unique and use LINE_ID=VALUE."
            )
        try:
            number = float(number_text)
        except ValueError as exc:
            raise ValueError(f"{option} must use a numeric value.") from exc
        if number < minimum or number > maximum:
            raise ValueError(
                f"{option} must stay between {minimum} and {maximum}."
            )
        result[line_id] = number
    return result


def _parse_reviewed_cue_seeds(values: list[str]) -> dict[str, int]:
    result: dict[str, int] = {}
    for value in values:
        line_id, separator, seed_text = value.partition("=")
        if (
            separator != "="
            or not line_id.strip()
            or line_id.strip() in result
        ):
            raise ValueError(
                "Each --reviewed-cue-seed must be unique and use "
                "LINE_ID=SEED."
            )
        try:
            seed = int(seed_text)
        except ValueError as exc:
            raise ValueError(
                "Reviewed cue seed must be an integer."
            ) from exc
        if seed < 0 or seed > 4294967295:
            raise ValueError(
                "Reviewed cue seed must stay between 0 and 4294967295."
            )
        result[line_id.strip()] = seed
    return result


def _parse_reviewed_cue_texts(values: list[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    for value in values:
        line_id, separator, text = value.partition("=")
        line_id = line_id.strip()
        if separator != "=" or not line_id or line_id in result or not text.strip():
            raise ValueError(
                "Each --reviewed-cue-tts-text must be unique and use LINE_ID=TEXT."
            )
        result[line_id] = text.strip()
    return result


def _parse_reviewed_cue_phrase_breaks(values: list[str]) -> dict[str, list[int]]:
    result: dict[str, list[int]] = {}
    for value in values:
        line_id, separator, raw_breaks = value.partition("=")
        line_id = line_id.strip()
        if separator != "=" or not line_id or line_id in result or not raw_breaks:
            raise ValueError(
                "Each --reviewed-cue-phrase-breaks must be unique and use "
                "LINE_ID=END_WORD_INDEX[,END_WORD_INDEX...]."
            )
        try:
            breaks = [int(item.strip()) for item in raw_breaks.split(",")]
        except ValueError as exc:
            raise ValueError(
                "Reviewed cue phrase breaks must be integer word-end indices."
            ) from exc
        result[line_id] = breaks
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", required=True, type=Path)
    parser.add_argument("--segment-id", required=True)
    parser.add_argument("--seedance-source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--record-out", type=Path)
    parser.add_argument("--production-record", type=Path)
    parser.add_argument("--request-timeout", type=int, default=300)
    parser.add_argument(
        "--reviewed-cue-window",
        action="append",
        default=[],
        metavar="LINE_ID=START_SECONDS,END_SECONDS",
        help=(
            "Use one frame-reviewed mouth-performance window; repeat for "
            "additional cues."
        ),
    )
    parser.add_argument(
        "--reviewed-cue-speed",
        action="append",
        default=[],
        metavar="LINE_ID=SPEED",
        help=(
            "Use one frame-reviewed ElevenLabs speaking speed for a cue; "
            "repeat for additional cues."
        ),
    )
    parser.add_argument(
        "--reviewed-cue-seed",
        action="append",
        default=[],
        metavar="LINE_ID=SEED",
        help=(
            "Replay one previously recorded ElevenLabs seed for a cue; "
            "repeat for additional cues. Omit to create a fresh seed."
        ),
    )
    parser.add_argument(
        "--reviewed-cue-stability",
        action="append",
        default=[],
        metavar="LINE_ID=STABILITY",
        help=(
            "Use one story- and picture-reviewed ElevenLabs stability value; "
            "repeat for additional cues."
        ),
    )
    parser.add_argument(
        "--reviewed-cue-style",
        action="append",
        default=[],
        metavar="LINE_ID=STYLE",
        help=(
            "Use one story- and picture-reviewed ElevenLabs style value; "
            "repeat for additional cues."
        ),
    )
    parser.add_argument(
        "--reviewed-cue-tts-text",
        action="append",
        default=[],
        metavar="LINE_ID=TEXT",
        help="Use model-authored reversible Arabic TTS text for one cue.",
    )
    parser.add_argument(
        "--reviewed-cue-phrase-breaks",
        action="append",
        default=[],
        metavar="LINE_ID=END_WORD_INDEX[,END_WORD_INDEX...]",
        help="Use model-authored semantic phrase boundaries for one cue.",
    )
    args = parser.parse_args()
    output_path = args.output.expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    record_path = args.record_out.expanduser().resolve() if args.record_out else None
    if record_path is not None:
        record_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        reviewed_cue_windows = _parse_reviewed_cue_windows(
            args.reviewed_cue_window
        )
        reviewed_cue_speeds = _parse_reviewed_cue_speeds(
            args.reviewed_cue_speed
        )
        reviewed_cue_seeds = _parse_reviewed_cue_seeds(
            args.reviewed_cue_seed
        )
        reviewed_cue_stabilities = _parse_reviewed_cue_floats(
            args.reviewed_cue_stability,
            option="--reviewed-cue-stability",
            minimum=MIN_REVIEWED_STABILITY,
            maximum=MAX_REVIEWED_STABILITY,
        )
        reviewed_cue_styles = _parse_reviewed_cue_floats(
            args.reviewed_cue_style,
            option="--reviewed-cue-style",
            minimum=MIN_REVIEWED_STYLE,
            maximum=MAX_REVIEWED_STYLE,
        )
        reviewed_cue_tts_texts = _parse_reviewed_cue_texts(
            args.reviewed_cue_tts_text
        )
        reviewed_cue_phrase_breaks = _parse_reviewed_cue_phrase_breaks(
            args.reviewed_cue_phrase_breaks
        )
        record = embed_arabic_segment(
            task_dir=args.task_dir.expanduser().resolve(strict=True),
            segment_id=args.segment_id,
            seedance_background_video=args.seedance_source.expanduser().resolve(
                strict=True
            ),
            output_video=output_path,
            request_timeout=args.request_timeout,
            reviewed_cue_windows=reviewed_cue_windows,
            reviewed_cue_speeds=reviewed_cue_speeds,
            reviewed_cue_seeds=reviewed_cue_seeds,
            reviewed_cue_stabilities=reviewed_cue_stabilities,
            reviewed_cue_styles=reviewed_cue_styles,
            reviewed_cue_tts_texts=reviewed_cue_tts_texts,
            reviewed_cue_phrase_breaks=reviewed_cue_phrase_breaks,
            require_reviewed_performance=True,
        )
    except (ArabicSegmentEmbeddingError, OSError, ValueError) as exc:
        parser.error(str(exc))
    payload = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    if record_path is not None:
        write_json_atomic(record_path, record)
    if args.production_record:
        production_record_path = args.production_record.expanduser().resolve(
            strict=True
        )
        production_record = load_json_object(
            production_record_path,
            label="generated Segment production record",
            error_type=ArabicSegmentEmbeddingError,
        )
        if (
            production_record.get("segment_id") != args.segment_id
            or production_record.get("status")
            not in {"PICTURE_GENERATED", "GENERATED"}
        ):
            parser.error(
                "Production record does not identify the generated Segment"
            )
        production_record["status"] = "GENERATED"
        production_record["video_path"] = "video.mp4"
        production_record["dubbing"] = record
        production_record["media_probe"] = record["final_media_probe"]
        production_record["video_bytes"] = output_path.resolve(
            strict=True
        ).stat().st_size
        production_record["voice_identity_gate"] = {
            "contract": VIDEO_REVIEW_VOICE_IDENTITY_GATE_CONTRACT,
            "segment_id": args.segment_id,
            "language": "Arabic",
            "language_code": "ar",
            "status": "PENDING",
            "blocks_acceptance": True,
            "human_listening_review_required": True,
        }
        recovery = production_record.get("recovery")
        if not isinstance(recovery, dict):
            recovery = {}
        recovery["audio_alignment_rebuilt"] = True
        recovery["provider_retried_for_audio_alignment"] = False
        production_record["recovery"] = recovery
        write_json_atomic(
            production_record_path,
            production_record,
            sort_keys=True,
        )
    print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
