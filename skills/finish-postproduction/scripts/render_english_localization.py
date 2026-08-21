#!/usr/bin/env python3
"""Render an exact SeedAudio English localization timeline and deliverables."""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

from arabic_short_drama.core.hashing import sha256_file
from arabic_short_drama.core.json_io import load_json_object, write_json_atomic


class EnglishLocalizationError(RuntimeError):
    """Raised when the exact localization plan cannot be rendered."""


MEDIA_FILENAME_RE = re.compile(
    r"(?i)(?<!\w)[^\s]+\.(?:mp4|mov|mkv|avi|webm)(?!\w)"
)


def _repository_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _run(command: list[str], *, label: str, cwd: Path) -> None:
    completed = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if completed.returncode:
        detail = completed.stderr.strip()[-4000:]
        raise EnglishLocalizationError(f"{label} failed: {detail}")


def _resolve(root: Path, value: str) -> Path:
    candidate = Path(value)
    return (
        candidate.resolve()
        if candidate.is_absolute()
        else (root / candidate).resolve()
    )


def _require_hash(path: Path, expected: str, *, label: str) -> None:
    if not path.is_file():
        raise EnglishLocalizationError(f"Missing {label}: {path}")
    actual = sha256_file(path)
    if actual != expected:
        raise EnglishLocalizationError(
            f"Changed {label}: expected {expected}, observed {actual}"
        )


def _wav_duration(path: Path) -> float:
    try:
        with wave.open(str(path), "rb") as source:
            return source.getnframes() / float(source.getframerate())
    except (OSError, wave.Error) as exc:
        raise EnglishLocalizationError(f"Unreadable WAV: {path}") from exc


def _media_probe(path: Path, *, cwd: Path) -> dict[str, Any]:
    completed = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration,size:stream=index,codec_type,codec_name,width,height,sample_rate,channels",
            "-of",
            "json",
            str(path),
        ],
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if completed.returncode:
        raise EnglishLocalizationError(
            f"Could not probe {path}: {completed.stderr.strip()}"
        )
    return json.loads(completed.stdout)


def _cue_filter(cue: dict[str, Any], edge_fade: float) -> tuple[str, float]:
    ranges = cue.get("source_ranges")
    if not isinstance(ranges, list) or not ranges:
        raise EnglishLocalizationError(f"{cue.get('cue_id')} has no source ranges")
    gap = float(cue["inserted_gap_seconds"])
    atempo = float(cue["atempo"])
    gain = float(cue["gain_db"])
    if gap < 0 or not 0.75 <= atempo <= 1.6 or not math.isfinite(gain):
        raise EnglishLocalizationError(f"Invalid audio values for {cue.get('cue_id')}")
    labels: list[str] = []
    filters: list[str] = []
    source_duration = 0.0
    for index, item in enumerate(ranges):
        start = float(item["start_seconds"])
        end = float(item["end_seconds"])
        if start < 0 or end <= start:
            raise EnglishLocalizationError(
                f"Invalid source range for {cue.get('cue_id')}"
            )
        source_duration += end - start
        label = f"r{index}"
        filters.append(
            f"[0:a]atrim=start={start:.6f}:end={end:.6f},"
            f"asetpts=PTS-STARTPTS[{label}]"
        )
        labels.append(f"[{label}]")
        if index < len(ranges) - 1 and gap > 0:
            gap_label = f"g{index}"
            filters.append(
                f"anullsrc=r=48000:cl=stereo:d={gap:.6f}[{gap_label}]"
            )
            labels.append(f"[{gap_label}]")
            source_duration += gap
    if len(labels) == 1:
        joined = f"{labels[0]}anull[joined]"
    else:
        joined = f"{''.join(labels)}concat=n={len(labels)}:v=0:a=1[joined]"
    filters.append(joined)
    output_duration = source_duration / atempo
    fade_out_start = max(0.0, output_duration - edge_fade)
    filters.append(
        f"[joined]atempo={atempo:.6f},volume={gain:.6f}dB,"
        f"afade=t=in:st=0:d={edge_fade:.6f},"
        f"afade=t=out:st={fade_out_start:.6f}:d={edge_fade:.6f}[out]"
    )
    return ";".join(filters), output_duration


def _render_cues(
    plan: dict[str, Any], source: Path, stage: Path, *, cwd: Path
) -> list[dict[str, Any]]:
    edge_fade = float(plan["edge_fade_seconds"])
    rendered: list[dict[str, Any]] = []
    cue_ids: set[str] = set()
    for cue in plan["cues"]:
        cue_id = str(cue["cue_id"])
        if cue_id in cue_ids:
            raise EnglishLocalizationError(f"Duplicate cue ID: {cue_id}")
        cue_ids.add(cue_id)
        filter_complex, planned_duration = _cue_filter(cue, edge_fade)
        output = stage / f"{cue_id}.wav"
        _run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(source),
                "-filter_complex",
                filter_complex,
                "-map",
                "[out]",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-c:a",
                "pcm_s16le",
                str(output),
            ],
            label=f"Render {cue_id}",
            cwd=cwd,
        )
        observed_duration = _wav_duration(output)
        if abs(observed_duration - planned_duration) > 0.03:
            raise EnglishLocalizationError(
                f"{cue_id} duration changed during rendering: "
                f"planned={planned_duration:.3f}, observed={observed_duration:.3f}"
            )
        window = float(cue["window_out_seconds"]) - float(
            cue["timeline_in_seconds"]
        )
        if observed_duration > window + 0.03:
            raise EnglishLocalizationError(
                f"{cue_id} does not fit its authored picture window: "
                f"audio={observed_duration:.3f}, window={window:.3f}"
            )
        rendered.append(
            {
                "cue_id": cue_id,
                "path": output,
                "duration_seconds": observed_duration,
                "timeline_in_seconds": float(cue["timeline_in_seconds"]),
                "timeline_out_seconds": float(cue["timeline_in_seconds"])
                + observed_duration,
                "window_out_seconds": float(cue["window_out_seconds"]),
            }
        )
    return rendered


def _render_timeline(
    plan: dict[str, Any], cues: list[dict[str, Any]], output: Path, *, cwd: Path
) -> None:
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    filters: list[str] = []
    delayed: list[str] = []
    for index, cue in enumerate(cues):
        command.extend(["-i", str(cue["path"])])
        delay_ms = round(float(cue["timeline_in_seconds"]) * 1000)
        filters.append(f"[{index}:a]adelay={delay_ms}:all=1[d{index}]")
        delayed.append(f"[d{index}]")
    voice_bus = plan["voice_bus"]
    threshold_linear = 10 ** (
        float(voice_bus["compressor_threshold_db"]) / 20.0
    )
    duration = float(plan["duration_seconds"])
    filters.append(
        f"{''.join(delayed)}amix=inputs={len(delayed)}:duration=longest:"
        "dropout_transition=0:normalize=0,"
        f"acompressor=threshold={threshold_linear:.9f}:"
        f"ratio={float(voice_bus['compressor_ratio']):.6f}:"
        f"attack={float(voice_bus['compressor_attack_ms']):.6f}:"
        f"release={float(voice_bus['compressor_release_ms']):.6f},"
        f"loudnorm=I={float(voice_bus['integrated_loudness_lufs']):.6f}:"
        f"LRA={float(voice_bus['loudness_range_lu']):.6f}:"
        f"TP={float(voice_bus['true_peak_dbfs']):.6f},"
        "asetpts=N/SR/TB,"
        f"apad=pad_dur={duration:.6f},atrim=start=0:end={duration:.6f}[out]"
    )
    command.extend(
        [
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[out]",
            "-ar",
            str(plan["sample_rate_hz"]),
            "-ac",
            str(plan["channels"]),
            "-c:a",
            "pcm_s16le",
            str(output),
        ]
    )
    _run(command, label="Render English narration timeline", cwd=cwd)


def _stage_path(target: Path) -> Path:
    return target.with_name(f".{target.stem}.tmp{target.suffix}")


def _render_clean_master(
    picture: Path, timeline: Path, output: Path, duration: float, *, cwd: Path
) -> None:
    _run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(picture),
            "-i",
            str(timeline),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-map_metadata",
            "-1",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-t",
            f"{duration:.6f}",
            "-movflags",
            "+faststart",
            str(output),
        ],
        label="Render English clean master",
        cwd=cwd,
    )


def _render_captioned_master(
    clean: Path,
    srt: Path,
    output: Path,
    style: dict[str, Any],
    expected_cue_count: int,
    *,
    cwd: Path,
) -> None:
    subtitle_text = srt.read_text(encoding="utf-8-sig")
    if MEDIA_FILENAME_RE.search(subtitle_text):
        raise EnglishLocalizationError(
            "English subtitle text contains a media filename"
        )
    observed_cue_count = subtitle_text.count(" --> ")
    if observed_cue_count != expected_cue_count:
        raise EnglishLocalizationError(
            "English subtitle cue count is invalid: "
            f"expected={expected_cue_count}, observed={observed_cue_count}"
        )
    font_name = str(style.get("font_name", ""))
    font_size = style.get("font_size")
    outline = style.get("outline")
    margin_v = style.get("margin_v")
    if font_name != "Noto Sans Arabic":
        raise EnglishLocalizationError("Unsupported English subtitle font")
    if (
        isinstance(font_size, bool)
        or not isinstance(font_size, (int, float))
        or not 18 <= float(font_size) <= 36
    ):
        raise EnglishLocalizationError(
            "English subtitle font size must be between 18 and 36"
        )
    if (
        isinstance(outline, bool)
        or not isinstance(outline, (int, float))
        or not 0.5 <= float(outline) <= 3
    ):
        raise EnglishLocalizationError("Invalid English subtitle outline")
    if (
        isinstance(margin_v, bool)
        or not isinstance(margin_v, (int, float))
        or not 30 <= float(margin_v) <= 120
    ):
        raise EnglishLocalizationError("Invalid English subtitle bottom margin")
    relative_srt = srt.relative_to(cwd).as_posix()
    fonts = Path("skills/finish-postproduction/assets/fonts").as_posix()
    subtitle_filter = (
        f"subtitles=filename='{relative_srt}':fontsdir='{fonts}':"
        f"force_style='FontName={font_name},FontSize={float(font_size):g},"
        "PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,"
        f"BorderStyle=1,Outline={float(outline):g},Shadow=0,"
        f"Alignment=2,MarginV={float(margin_v):g}'"
    )
    _run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(clean),
            "-vf",
            subtitle_filter,
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "copy",
            "-map_metadata",
            "-1",
            "-movflags",
            "+faststart",
            str(output),
        ],
        label="Render English captioned master",
        cwd=cwd,
    )


def _write_vtt(srt: Path, vtt: Path) -> None:
    lines = srt.read_text(encoding="utf-8-sig").splitlines()
    rendered = ["WEBVTT", ""]
    for line in lines:
        if " --> " in line:
            rendered.append(line.replace(",", "."))
        elif line.strip().isdigit():
            continue
        else:
            rendered.append(line)
    vtt.parent.mkdir(parents=True, exist_ok=True)
    vtt.write_text("\n".join(rendered).rstrip() + "\n", encoding="utf-8")


def render(plan_path: Path) -> dict[str, Any]:
    root = _repository_root()
    plan = load_json_object(plan_path, label="English localization timeline plan")
    if plan.get("contract") != "english-seedaudio-localization-timeline":
        raise EnglishLocalizationError("Unsupported English localization plan")
    picture = _resolve(root, str(plan["picture_lock"]))
    source = _resolve(root, str(plan["source_voice_master"]))
    asr = _resolve(root, str(plan["source_asr_evidence"]))
    srt = _resolve(root, str(plan["source_srt"]))
    _require_hash(picture, str(plan["picture_lock_sha256"]), label="picture lock")
    _require_hash(
        source,
        str(plan["source_voice_master_sha256"]),
        label="SeedAudio voice master",
    )
    _require_hash(
        asr,
        str(plan["source_asr_evidence_sha256"]),
        label="English ASR evidence",
    )
    _require_hash(srt, str(plan["source_srt_sha256"]), label="English SRT")
    outputs = {key: _resolve(root, value) for key, value in plan["outputs"].items()}
    for key, path in outputs.items():
        if key != "srt" and path.exists():
            raise EnglishLocalizationError(f"Output already exists: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
    duration = float(plan["duration_seconds"])
    with tempfile.TemporaryDirectory(prefix="english-localization-") as temporary:
        stage = Path(temporary)
        cues = _render_cues(plan, source, stage, cwd=root)
        timeline_stage = stage / "english-timeline.wav"
        clean_stage = stage / "final-clean-master-en.mp4"
        captioned_stage = stage / "final-captioned-master-en.mp4"
        _render_timeline(plan, cues, timeline_stage, cwd=root)
        observed_timeline_duration = _wav_duration(timeline_stage)
        if abs(observed_timeline_duration - duration) > 0.03:
            raise EnglishLocalizationError(
                "English timeline duration is invalid: "
                f"expected={duration:.6f}, observed={observed_timeline_duration:.6f}"
            )
        _render_clean_master(picture, timeline_stage, clean_stage, duration, cwd=root)
        _render_captioned_master(
            clean_stage,
            srt,
            captioned_stage,
            plan["subtitle_style"],
            len(cues),
            cwd=root,
        )
        _write_vtt(srt, outputs["vtt"])
        outputs["audio_timeline"].parent.mkdir(parents=True, exist_ok=True)
        timeline_stage.replace(outputs["audio_timeline"])
        clean_stage.replace(outputs["clean_master"])
        captioned_stage.replace(outputs["captioned_master"])
    clean_probe = _media_probe(outputs["clean_master"], cwd=root)
    captioned_probe = _media_probe(outputs["captioned_master"], cwd=root)
    manifest = {
        "contract": "english-seedaudio-final-delivery",
        "state": "FINAL_MASTER_READY",
        "target_language": "English",
        "voice": str(plan["voice_description"]),
        "ai_voice_disclosure_required": True,
        "provider": plan["provider"],
        "provider_model": plan["provider_model"],
        "provider_action_id": plan["provider_action_id"],
        "provider_retry_count": plan["provider_retry_count"],
        "provider_alignment_status": plan["provider_alignment_status"],
        "source_voice_master": {
            "path": str(source),
            "sha256": sha256_file(source),
        },
        "audio_timeline": {
            "path": str(outputs["audio_timeline"]),
            "sha256": sha256_file(outputs["audio_timeline"]),
            "duration_seconds": round(_wav_duration(outputs["audio_timeline"]), 6),
            "cue_count": len(cues),
            "cues": [
                {
                    key: value
                    for key, value in cue.items()
                    if key != "path"
                }
                for cue in cues
            ],
        },
        "clean_master": {
            "path": str(outputs["clean_master"]),
            "sha256": sha256_file(outputs["clean_master"]),
            "probe": clean_probe,
        },
        "captioned_master": {
            "path": str(outputs["captioned_master"]),
            "sha256": sha256_file(outputs["captioned_master"]),
            "probe": captioned_probe,
        },
        "subtitles": {
            "srt_path": str(srt),
            "srt_sha256": sha256_file(srt),
            "vtt_path": str(outputs["vtt"]),
            "vtt_sha256": sha256_file(outputs["vtt"]),
            "cue_count": len(cues),
            "style": dict(plan["subtitle_style"]),
            "media_filename_guard": "PASS",
        },
        "container_metadata": "STRIPPED",
    }
    write_json_atomic(outputs["delivery_manifest"], manifest, sort_keys=True)
    return manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        result = render(args.plan.resolve())
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (EnglishLocalizationError, OSError, ValueError, KeyError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
