"""Subtitle style validation, wrapping, readability, and EDL timing helpers."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from arabic_short_drama.contracts.segment import SEGMENT_RE
from arabic_short_drama.core.contract_ids import FINISH_SUBTITLE_STYLE_CONTRACT
from arabic_short_drama.core.json_io import load_json_object
from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.core.project_domain import (
    TARGET_LANGUAGE,
    ProjectDomainError,
    validate_arabic_dialogue,
)

SKILL_ROOT = (
    ProjectPaths.resolve(Path(__file__)).repository_root
    / "skills/finish-postproduction"
)

DEFAULT_STYLE = SKILL_ROOT / "assets" / "subtitle-style.json"
STYLE_KEYS = {
    "contract",
    "text_authority",
    "timing_authority",
    "alignment_model_family",
    "alignment_device",
    "alignment_compute_type",
    "alignment_beam_size",
    "alignment_vad_filter",
    "minimum_alignment_token_coverage",
    "minimum_alignment_token_similarity",
    "alignment_token_lookahead",
    "alignment_outlier_gap_seconds",
    "alignment_outlier_probability_threshold",
    "subtitle_lead_in_seconds",
    "subtitle_trail_out_seconds",
    "max_lines",
    "max_characters_per_line_arabic",
    "minimum_cue_duration_seconds",
    "maximum_words_per_minute_arabic",
    "position",
    "bottom_margin_percent",
    "renderer",
    "font_asset",
    "font_sha256",
    "font_family",
    "font_size_percent_of_frame_height",
    "font_weight",
    "text_color",
    "outline_color",
    "outline_width_percent_of_frame_height",
    "shadow",
    "background_box",
    "speaker_labels",
    "burn_in_required",
    "external_srt_required",
    "external_vtt_required",
}


class SubtitleBuildError(RuntimeError):
    pass


def _load_json(path: Path) -> dict[str, Any]:
    return load_json_object(
        path,
        label=path.name,
        error_type=SubtitleBuildError,
    )


def _number(value: Any, label: str, *, minimum: float = 0.0) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or value < minimum
    ):
        raise SubtitleBuildError(f"{label} must be numeric and >= {minimum}.")
    return float(value)


def _validate_style(style: dict[str, Any]) -> None:
    if set(style) != STYLE_KEYS:
        raise SubtitleBuildError(
            f"Subtitle style must use exact keys: {sorted(STYLE_KEYS)}"
        )
    if style["contract"] != FINISH_SUBTITLE_STYLE_CONTRACT:
        raise SubtitleBuildError("Unsupported subtitle-style contract.")
    if style["text_authority"] != "dubbing_script_final_recording_text":
        raise SubtitleBuildError(
            "Subtitle text authority must be dubbing-script Final Recording Text."
        )
    if (
        style["timing_authority"]
        != "final_clean_master_word_alignment"
    ):
        raise SubtitleBuildError("Subtitle timing authority is invalid.")
    if style["renderer"] != "pillow_raqm":
        raise SubtitleBuildError(
            "Arabic hard subtitles must use the pillow_raqm renderer."
        )
    for field in (
        "alignment_model_family",
        "alignment_device",
        "alignment_compute_type",
        "font_asset",
        "font_sha256",
        "font_family",
        "font_weight",
    ):
        if not isinstance(style[field], str) or not style[field].strip():
            raise SubtitleBuildError(f"subtitle style {field} must be non-empty.")
    font_asset = Path(style["font_asset"])
    if (
        font_asset.is_absolute()
        or ".." in font_asset.parts
        or font_asset.suffix.casefold() not in {".ttf", ".otf"}
    ):
        raise SubtitleBuildError(
            "subtitle style font_asset must be a safe relative TTF/OTF path."
        )
    if re.fullmatch(r"[0-9a-f]{64}", style["font_sha256"]) is None:
        raise SubtitleBuildError(
            "subtitle style font_sha256 must be a lowercase SHA-256 digest."
        )
    for field in ("alignment_beam_size", "alignment_token_lookahead"):
        if (
            isinstance(style[field], bool)
            or not isinstance(style[field], int)
            or style[field] < 1
        ):
            raise SubtitleBuildError(
                f"subtitle style {field} must be a positive integer."
            )
    if (
        isinstance(style["max_characters_per_line_arabic"], bool)
        or not isinstance(style["max_characters_per_line_arabic"], int)
        or style["max_characters_per_line_arabic"] < 1
    ):
        raise SubtitleBuildError(
            "subtitle style max_characters_per_line_arabic must be a "
            "positive integer."
        )
    _number(
        style["maximum_words_per_minute_arabic"],
        "maximum_words_per_minute_arabic",
        minimum=1,
    )
    for field in (
        "minimum_alignment_token_coverage",
        "minimum_alignment_token_similarity",
        "alignment_outlier_probability_threshold",
    ):
        value = _number(style[field], field)
        if value > 1:
            raise SubtitleBuildError(f"subtitle style {field} must be <= 1.")
    for field in (
        "alignment_outlier_gap_seconds",
        "subtitle_lead_in_seconds",
        "subtitle_trail_out_seconds",
    ):
        _number(style[field], field)
    for field in (
        "alignment_vad_filter",
        "shadow",
        "background_box",
        "speaker_labels",
        "burn_in_required",
        "external_srt_required",
        "external_vtt_required",
    ):
        if not isinstance(style[field], bool):
            raise SubtitleBuildError(f"subtitle style {field} must be boolean.")


def _segment_name(value: Any) -> str:
    if isinstance(value, bool):
        raise SubtitleBuildError("EDL Segment ID cannot be boolean.")
    if isinstance(value, int):
        name = f"segment-{value:03d}"
    else:
        raw = str(value).strip()
        name = raw if raw.startswith("segment-") else f"segment-{int(raw):03d}"
    if not SEGMENT_RE.fullmatch(name):
        raise SubtitleBuildError(f"Invalid EDL Segment ID: {value!r}")
    return name


def _target_language(project_context: dict[str, Any]) -> str:
    value = project_context.get("target_language")
    if value != TARGET_LANGUAGE:
        raise SubtitleBuildError(
            f"Subtitle delivery is Arabic-only; screenplay.md Target Language "
            f"must be {TARGET_LANGUAGE}."
        )
    return TARGET_LANGUAGE


def _require_arabic_text(text: Any, *, context: str) -> str:
    try:
        return validate_arabic_dialogue(text, context=context)
    except ProjectDomainError as exc:
        raise SubtitleBuildError(str(exc)) from exc


def _wrap_words(text: str, limit: int, max_lines: int) -> str:
    normalized = " ".join(text.split())
    words = normalized.split(" ")
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = word if not current else f"{current} {word}"
        if len(candidate) <= limit or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    if len(lines) > max_lines or any(len(line) > limit for line in lines):
        raise SubtitleBuildError(
            f"Subtitle needs {len(lines)} lines; maximum is {max_lines}: {text!r}"
        )
    return "\n".join(lines)


def _authored_caption_chunks(
    text: str,
    *,
    authored_chunks: Any,
    line_limit: int,
    max_lines: int,
) -> list[tuple[str, str]]:
    """Validate model-authored semantic screens, then wrap only their layout."""

    normalized = " ".join(text.split())
    if (
        not isinstance(authored_chunks, list)
        or not authored_chunks
        or any(not isinstance(chunk, str) or not chunk.strip() for chunk in authored_chunks)
    ):
        raise SubtitleBuildError("Subtitle segmentation chunks must be non-empty text.")
    chunks = [" ".join(chunk.split()) for chunk in authored_chunks]
    if " ".join(chunks) != normalized:
        raise SubtitleBuildError(
            "Model-authored subtitle segmentation changed exact dialogue text."
        )
    return [
        (chunk, _wrap_words(chunk, line_limit, max_lines))
        for chunk in chunks
    ]


def _minimum_display_interval(
    start: float,
    end: float,
    *,
    previous_end: float,
    next_start: float,
    minimum_duration: float,
) -> tuple[float, float]:
    if end - start + 1e-6 >= minimum_duration:
        return start, end
    missing = minimum_duration - (end - start)
    extend_after = min(missing, max(0.0, next_start - end))
    end += extend_after
    missing -= extend_after
    extend_before = min(missing, max(0.0, start - previous_end))
    start -= extend_before
    missing -= extend_before
    if missing > 1e-6:
        raise SubtitleBuildError(
            "Short subtitle cannot reach the current minimum display time without "
            "overlap or crossing its Segment boundary."
        )
    return start, end


def _required_display_duration(
    text: str,
    chunks: list[tuple[str, str]],
    *,
    is_cjk: bool,
    minimum_duration: float,
    style: dict[str, Any],
) -> float:
    """Return the shortest proportional caption interval that passes every limit."""

    _require_arabic_text(text, context="subtitle readability gate")
    if is_cjk:
        raise SubtitleBuildError("Arabic subtitle text cannot use the CJK gate.")
    weights = [len(chunk_text.split()) for chunk_text, _ in chunks]
    total_weight = sum(weights)
    if not weights or any(weight <= 0 for weight in weights) or total_weight <= 0:
        raise SubtitleBuildError("Caption duration calculation produced an empty cue.")
    minimum_for_each_chunk = max(
        minimum_duration * total_weight / weight for weight in weights
    )
    words_per_minute = _number(
        style["maximum_words_per_minute_arabic"],
        "maximum_words_per_minute_arabic",
        minimum=1,
    )
    units_per_second = words_per_minute / 60.0
    minimum_for_readability = total_weight / units_per_second
    return max(
        minimum_duration,
        minimum_for_each_chunk,
        minimum_for_readability,
    )


def _readability(text: str, duration: float, style: dict[str, Any]) -> dict[str, Any]:
    if duration <= 0:
        raise SubtitleBuildError("Subtitle duration must be positive.")
    normalized = _require_arabic_text(
        text,
        context="subtitle readability gate",
    )
    count = len(normalized.split())
    rate = count / duration * 60.0
    limit = _number(
        style["maximum_words_per_minute_arabic"],
        "maximum_words_per_minute_arabic",
        minimum=1,
    )
    mode = "arabic_words_per_minute"
    if rate > limit + 1e-6:
        raise SubtitleBuildError(
            f"Exact subtitle exceeds reading-speed limit: {rate:.2f} {mode}, "
            f"limit {limit:.2f}; increase the authored cue interval upstream."
        )
    return {
        "mode": mode,
        "unit_count": count,
        "rate": round(rate, 3),
        "limit": round(limit, 3),
        "status": "PASS",
    }


def _format_srt(seconds: float) -> str:
    total_ms = round(seconds * 1000)
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _format_vtt(seconds: float) -> str:
    return _format_srt(seconds).replace(",", ".")


def _picture_events(edl: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = edl.get("picture_events")
    if not isinstance(raw, list) or not raw:
        raise SubtitleBuildError("picture-audio-edl.json has no picture events.")
    boundaries = edl.get("boundaries")
    if not isinstance(boundaries, list) or len(boundaries) != len(raw) - 1:
        raise SubtitleBuildError(
            "picture-audio-edl.json has invalid boundary coverage."
        )
    result: dict[str, dict[str, Any]] = {}
    previous_out = 0.0
    previous_segment_id: str | None = None
    for index, event in enumerate(raw):
        if not isinstance(event, dict):
            raise SubtitleBuildError("Picture event must be an object.")
        segment_id = _segment_name(event.get("segment_id"))
        if segment_id in result:
            raise SubtitleBuildError(f"EDL repeats {segment_id}.")
        start = _number(event.get("timeline_in_seconds"), f"{segment_id} EDL in")
        end = _number(event.get("timeline_out_seconds"), f"{segment_id} EDL out")
        if end <= start:
            raise SubtitleBuildError(f"EDL timing is invalid at {segment_id}.")
        overlap = 0.0
        if index == 0:
            if abs(start) > 0.001:
                raise SubtitleBuildError(
                    "The first EDL picture event must start at zero."
                )
        else:
            boundary = boundaries[index - 1]
            if not isinstance(boundary, dict):
                raise SubtitleBuildError(f"Invalid incoming boundary for {segment_id}.")
            if (
                boundary.get("from") != previous_segment_id
                or boundary.get("to") != segment_id
            ):
                raise SubtitleBuildError(
                    f"EDL boundary order is invalid before {segment_id}."
                )
            overlap = _number(
                boundary.get("overlap_seconds"),
                f"{segment_id} incoming overlap",
            )
            if overlap < 0 or overlap >= end - start:
                raise SubtitleBuildError(
                    f"EDL overlap is invalid before {segment_id}."
                )
            expected_start = previous_out - overlap
            if abs(start - expected_start) > 0.001:
                raise SubtitleBuildError(
                    f"EDL timing does not match its authored boundary at {segment_id}."
                )
        result[segment_id] = {
            **event,
            "start": start,
            "end": end,
            "incoming_overlap_seconds": overlap,
        }
        previous_out = end
        previous_segment_id = segment_id
    return result
