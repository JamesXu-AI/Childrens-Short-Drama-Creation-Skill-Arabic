#!/usr/bin/env python3
"""Generate one exact English project narration master with SeedAudio."""

from __future__ import annotations

import argparse
import base64
import binascii
import difflib
import hashlib
import json
import os
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import uuid
import wave
from pathlib import Path
from typing import Any

from arabic_short_drama import provider_runtime as core
from arabic_short_drama.core.hashing import sha256_file
from arabic_short_drama.core.json_io import load_json_object, write_json_atomic

SEEDAUDIO_ENV = ("SEEDAUDIO_API", "SEEDAUDIO_API_KEY", "SEEDAUDIO_MODEL")
SRT_TIMING_RE = re.compile(
    r"^(\d{2}):(\d{2}):(\d{2}),(\d{3})\s+-->\s+"
    r"(\d{2}):(\d{2}):(\d{2}),(\d{3})$"
)


class SeedAudioHTTPError(core.SeedMediaError):
    """Structured SeedAudio failure without credentials."""

    def __init__(self, *, status: int, request_id: str, detail: Any) -> None:
        self.status = status
        self.request_id = request_id
        self.detail = core.redact(detail)
        self.retryable = status in {408, 429} or 500 <= status < 600
        super().__init__(
            json.dumps(
                {
                    "provider": "seedaudio",
                    "failure_kind": "provider_http_error",
                    "http_status": status,
                    "request_id": request_id,
                    "retryable": self.retryable,
                    "error": self.detail,
                },
                ensure_ascii=False,
            )
        )


def _api_url() -> str:
    value = str(core.env("SEEDAUDIO_API", required=True)).strip()
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise core.SeedMediaError("SEEDAUDIO_API must be a complete HTTPS URL")
    return value


def _api_key() -> str:
    return str(core.env("SEEDAUDIO_API_KEY", required=True))


def _model_id() -> str:
    return str(core.env("SEEDAUDIO_MODEL", required=True))


def _timestamp_seconds(groups: tuple[str, ...]) -> float:
    hours, minutes, seconds, milliseconds = (int(value) for value in groups)
    return hours * 3600 + minutes * 60 + seconds + milliseconds / 1000.0


def _read_srt(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise core.SeedMediaError(f"English subtitle authority is missing: {path}")
    raw = path.read_text(encoding="utf-8-sig").strip()
    blocks = re.split(r"\r?\n\s*\r?\n", raw)
    cues: list[dict[str, Any]] = []
    for expected_index, block in enumerate(blocks, start=1):
        lines = block.splitlines()
        if len(lines) < 3 or lines[0].strip() != str(expected_index):
            raise core.SeedMediaError(
                f"English SRT cue {expected_index} is malformed or out of order"
            )
        timing = SRT_TIMING_RE.fullmatch(lines[1].strip())
        if timing is None:
            raise core.SeedMediaError(
                f"English SRT cue {expected_index} has invalid timing"
            )
        text = " ".join(line.strip() for line in lines[2:] if line.strip())
        if not text:
            raise core.SeedMediaError(
                f"English SRT cue {expected_index} has no spoken text"
            )
        start = _timestamp_seconds(timing.groups()[:4])
        end = _timestamp_seconds(timing.groups()[4:])
        if end <= start:
            raise core.SeedMediaError(
                f"English SRT cue {expected_index} has non-positive duration"
            )
        cues.append(
            {
                "cue_id": f"L-{expected_index:03d}",
                "start_seconds": start,
                "end_seconds": end,
                "text": text,
            }
        )
    if not cues:
        raise core.SeedMediaError("English SRT contains no cues")
    return cues


def _prompt(
    cues: list[dict[str, Any]],
    *,
    voice_direction: str,
    delivery: str,
    exclusions: list[str],
) -> str:
    if not voice_direction.strip() or not delivery.strip() or not exclusions:
        raise core.SeedMediaError(
            "SeedAudio execution requires explicit voice direction, delivery, "
            "and exclusions"
        )
    if any(not value.strip() for value in exclusions):
        raise core.SeedMediaError("SeedAudio exclusions cannot be empty")
    value = json.dumps(
        {
            "text_en": "\n".join(str(cue["text"]) for cue in cues),
            "voice_direction_en": voice_direction,
            "delivery_en": delivery,
            "exclusions_en": exclusions,
        },
        ensure_ascii=False,
        indent=2,
    )
    if len(value) > 3000:
        raise core.SeedMediaError(
            "SeedAudio text_prompt must not exceed 3000 characters"
        )
    return value


def _native_performance_prompt(
    cues: list[dict[str, Any]],
    *,
    srt: Path,
    performance_plan: Path,
) -> tuple[str, dict[str, Any]]:
    plan = load_json_object(
        performance_plan, label="SeedAudio emotional performance plan"
    )
    if plan.get("contract") != "seedaudio-emotional-performance-plan":
        raise core.SeedMediaError("Unsupported SeedAudio performance plan")
    expected_srt_hash = str(plan.get("source_srt_sha256", ""))
    observed_srt_hash = sha256_file(srt)
    if expected_srt_hash != observed_srt_hash:
        raise core.SeedMediaError("SeedAudio performance plan source SRT changed")
    plan_cues = plan.get("cues")
    if not isinstance(plan_cues, list) or len(plan_cues) != len(cues):
        raise core.SeedMediaError(
            "SeedAudio performance plan must cover every English cue"
        )
    rendered = [
        "[Language: English only.]",
        f"[Audio: {str(plan.get('scene', '')).strip()}]",
        f"[Narrator voice: {str(plan.get('voice', '')).strip()}]",
        f"[Overall performance: {str(plan.get('performance_arc', '')).strip()}]",
        "[Speak only the quoted narration. Never speak bracketed directions.]",
    ]
    for expected, authored in zip(cues, plan_cues, strict=True):
        if not isinstance(authored, dict):
            raise core.SeedMediaError("Invalid SeedAudio cue direction")
        cue_id = str(expected["cue_id"])
        exact_text = str(expected["text"])
        if (
            authored.get("cue_id") != cue_id
            or authored.get("exact_text") != exact_text
        ):
            raise core.SeedMediaError(
                f"SeedAudio performance plan changed {cue_id} text authority"
            )
        direction = str(authored.get("direction", "")).strip()
        if not direction:
            raise core.SeedMediaError(
                f"SeedAudio performance plan has no direction for {cue_id}"
            )
        rendered.append(
            f'Narrator ({cue_id}; {direction}) says: "{exact_text}"'
        )
    ending = str(plan.get("ending", "")).strip()
    if not all(
        str(plan.get(key, "")).strip()
        for key in ("scene", "voice", "performance_arc")
    ) or not ending:
        raise core.SeedMediaError(
            "SeedAudio performance plan is missing global direction"
        )
    rendered.append(f"[Ending: {ending}]")
    prompt = "\n".join(rendered)
    if len(prompt) > 3000:
        raise core.SeedMediaError(
            "SeedAudio native performance prompt must not exceed 3000 characters: "
            f"observed={len(prompt)}"
        )
    return prompt, {
        "path": str(performance_plan),
        "sha256": sha256_file(performance_plan),
        "contract": plan["contract"],
    }


def _payload(prompt: str) -> dict[str, Any]:
    return {
        "model": _model_id(),
        "text_prompt": prompt,
        "audio_config": {
            "format": "wav",
            "sample_rate": 48000,
            "enable_subtitle": True,
        },
    }


def _request(body: dict[str, Any], *, timeout: int) -> dict[str, Any]:
    client_request_id = str(uuid.uuid4())
    request = urllib.request.Request(
        _api_url(),
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Api-Key": _api_key(),
            "X-Api-Request-Id": client_request_id,
            "User-Agent": "arabic-short-drama/1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            request_id = response.headers.get("X-Tt-Logid") or client_request_id
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        request_id = exc.headers.get("X-Tt-Logid") or client_request_id
        try:
            detail = json.loads(raw.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            detail = {"message": raw.decode("utf-8", errors="replace")[:1000]}
        raise SeedAudioHTTPError(
            status=exc.code,
            request_id=request_id,
            detail=detail,
        ) from exc
    except urllib.error.URLError as exc:
        raise core.SeedMediaError(
            f"SeedAudio network request failed: {exc.reason}"
        ) from exc
    try:
        result = json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise core.SeedMediaError("SeedAudio returned non-JSON data") from exc
    if not isinstance(result, dict):
        raise core.SeedMediaError("SeedAudio returned an unexpected JSON shape")
    if result.get("code") not in (None, 0):
        raise core.SeedMediaError(
            json.dumps(
                {
                    "request_id": request_id,
                    "code": result.get("code"),
                    "message": result.get("message"),
                },
                ensure_ascii=False,
            )
        )
    result["request_id"] = request_id
    return result


def _persist_audio(result: dict[str, Any], output: Path, *, timeout: int) -> None:
    if output.exists():
        raise core.SeedMediaError(f"SeedAudio output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    encoded = result.get("audio") or result.get("data")
    with tempfile.NamedTemporaryFile(
        mode="wb",
        delete=False,
        dir=output.parent,
        prefix=f".{output.name}.",
    ) as handle:
        temporary = Path(handle.name)
        if encoded:
            try:
                handle.write(base64.b64decode(encoded, validate=True))
            except (binascii.Error, ValueError) as exc:
                temporary.unlink(missing_ok=True)
                raise core.SeedMediaError(
                    "SeedAudio returned invalid Base64 audio data"
                ) from exc
    try:
        if not encoded:
            temporary.unlink(missing_ok=True)
            url = result.get("url")
            if not isinstance(url, str) or not url.startswith(("https://", "http://")):
                raise core.SeedMediaError(
                    "SeedAudio response did not include audio data or a URL"
                )
            core.download_url(url, temporary, timeout=timeout)
        if not temporary.is_file() or temporary.stat().st_size == 0:
            raise core.SeedMediaError("SeedAudio returned empty audio")
        temporary.replace(output)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def _normalized_word(value: str) -> str:
    return "".join(character.casefold() for character in value if character.isalnum())


def _expected_words(value: str) -> list[str]:
    return [
        match.group(0)
        for match in re.finditer(r"[^\W_]+(?:['’][^\W_]+)*", value, re.UNICODE)
    ]


def _provider_words(result: dict[str, Any]) -> list[dict[str, Any]]:
    subtitle = result.get("subtitle")
    if not isinstance(subtitle, dict) or not isinstance(
        subtitle.get("sentences"), list
    ):
        raise core.SeedMediaError(
            "SeedAudio returned no word-timing subtitle authority"
        )
    words: list[dict[str, Any]] = []
    for sentence in subtitle["sentences"]:
        if not isinstance(sentence, dict) or not isinstance(
            sentence.get("words"), list
        ):
            raise core.SeedMediaError("SeedAudio returned invalid subtitle timing")
        for raw in sentence["words"]:
            if not isinstance(raw, dict) or not isinstance(raw.get("text"), str):
                raise core.SeedMediaError("SeedAudio returned an invalid subtitle word")
            start_ms = raw.get("start_time")
            end_ms = raw.get("end_time")
            if (
                isinstance(start_ms, bool)
                or isinstance(end_ms, bool)
                or not isinstance(start_ms, (int, float))
                or not isinstance(end_ms, (int, float))
                or start_ms < 0
                or end_ms <= start_ms
            ):
                raise core.SeedMediaError(
                    "SeedAudio returned an invalid subtitle word interval"
                )
            normalized = _normalized_word(raw["text"])
            if normalized:
                words.append(
                    {
                        "text": raw["text"],
                        "normalized": normalized,
                        "start_seconds": round(float(start_ms) / 1000.0, 6),
                        "end_seconds": round(float(end_ms) / 1000.0, 6),
                    }
                )
    if not words:
        raise core.SeedMediaError("SeedAudio returned no spoken word timings")
    return words


def _cue_alignments(
    cues: list[dict[str, Any]], words: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    expected = "".join(
        _normalized_word(word)
        for cue in cues
        for word in _expected_words(str(cue["text"]))
    )
    observed = "".join(str(word["normalized"]) for word in words)
    if observed != expected:
        raise core.SeedMediaError(
            "SeedAudio spoken words differ from the exact English subtitle authority"
        )
    alignments: list[dict[str, Any]] = []
    cursor = 0
    for cue in cues:
        target = "".join(
            _normalized_word(word) for word in _expected_words(str(cue["text"]))
        )
        start_cursor = cursor
        collected = ""
        while cursor < len(words) and len(collected) < len(target):
            collected += str(words[cursor]["normalized"])
            cursor += 1
        if collected != target:
            raise core.SeedMediaError(
                f"SeedAudio word timing cannot be mapped to {cue['cue_id']}"
            )
        selected = words[start_cursor:cursor]
        alignments.append(
            {
                "cue_id": cue["cue_id"],
                "exact_text": cue["text"],
                "provider_start_seconds": selected[0]["start_seconds"],
                "provider_end_seconds": selected[-1]["end_seconds"],
                "provider_word_start_index": start_cursor,
                "provider_word_end_index": cursor - 1,
            }
        )
    if cursor != len(words):
        raise core.SeedMediaError("SeedAudio returned unmapped spoken words")
    return alignments


def _wav_evidence(path: Path) -> dict[str, Any]:
    try:
        with wave.open(str(path), "rb") as source:
            rate = source.getframerate()
            channels = source.getnchannels()
            frames = source.getnframes()
            width = source.getsampwidth()
    except (OSError, wave.Error) as exc:
        raise core.SeedMediaError(
            f"SeedAudio output is not a readable WAV: {path}"
        ) from exc
    if rate != 48000 or channels not in {1, 2} or frames <= 0:
        raise core.SeedMediaError(
            "SeedAudio WAV must be non-empty 48 kHz mono or stereo audio"
        )
    return {
        "duration_seconds": round(frames / float(rate), 6),
        "sample_rate_hz": rate,
        "channels": channels,
        "sample_width_bytes": width,
    }


def _request_summary(
    args: argparse.Namespace,
) -> tuple[list[dict[str, Any]], str, dict[str, Any], dict[str, Any] | None]:
    cues = _read_srt(args.srt.resolve())
    performance_evidence = None
    if args.performance_plan is not None:
        if args.voice_direction or args.delivery or args.exclusion:
            raise core.SeedMediaError(
                "Do not combine a SeedAudio performance plan with legacy directions"
            )
        prompt, performance_evidence = _native_performance_prompt(
            cues,
            srt=args.srt.resolve(),
            performance_plan=args.performance_plan.resolve(),
        )
    else:
        prompt = _prompt(
            cues,
            voice_direction=args.voice_direction or "",
            delivery=args.delivery or "",
            exclusions=args.exclusion or [],
        )
    return cues, prompt, _payload(prompt), performance_evidence


def command_config(_: argparse.Namespace) -> dict[str, Any]:
    missing = core.missing_environment(SEEDAUDIO_ENV)
    return {
        "provider": "seedaudio",
        "configured": not missing,
        "missing_environment_variables": missing,
        "endpoint": os.getenv("SEEDAUDIO_API"),
        "model": os.getenv("SEEDAUDIO_MODEL"),
        "credentials": bool(os.getenv("SEEDAUDIO_API_KEY")),
    }


def command_inspect(args: argparse.Namespace) -> dict[str, Any]:
    cues, prompt, body, performance_evidence = _request_summary(args)
    return {
        "contract": "seedaudio-english-project-voice-master-request",
        "provider": "seedaudio",
        "provider_configured": not core.missing_environment(SEEDAUDIO_ENV),
        "model": body["model"],
        "cue_count": len(cues),
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "prompt_characters": len(prompt),
        "output": str(args.output.resolve()),
        "manifest": str(args.manifest.resolve()),
        "audio_config": body["audio_config"],
        "prompt_strategy": (
            "SEEDAUDIO_NATIVE_PER_CUE_PERFORMANCE_SCRIPT"
            if performance_evidence
            else "LEGACY_STRUCTURED_DIRECTION"
        ),
        "performance_plan": performance_evidence,
    }


def command_generate(args: argparse.Namespace) -> dict[str, Any]:
    core.require_environment(*SEEDAUDIO_ENV)
    cues, prompt, body, performance_evidence = _request_summary(args)
    output = args.output.resolve()
    manifest_path = args.manifest.resolve()
    if manifest_path.exists():
        raise core.SeedMediaError(f"SeedAudio manifest already exists: {manifest_path}")
    result = _request(body, timeout=args.timeout)
    _persist_audio(result, output, timeout=args.timeout)
    evidence = _wav_evidence(output)
    words: list[dict[str, Any]] = []
    alignments: list[dict[str, Any]] = []
    alignment_status = "EXACT_PROVIDER_WORD_MATCH"
    alignment_error = None
    try:
        words = _provider_words(result)
        alignments = _cue_alignments(cues, words)
    except core.SeedMediaError as exc:
        # SeedAudio subtitle evidence is useful when exact, but it is not the
        # English text authority and must not discard an already-generated
        # immutable take. Persist the take for a separate local-ASR gate.
        alignment_status = "REQUIRES_LOCAL_ENGLISH_ASR"
        alignment_error = str(exc)
    manifest = {
        "contract": "seedaudio-english-project-voice-master",
        "provider": "seedaudio",
        "provider_request_id": result["request_id"],
        "provider_retry_count": 0,
        "model": body["model"],
        "target_language": "English",
        "source_srt": str(args.srt.resolve()),
        "source_srt_sha256": sha256_file(args.srt.resolve()),
        "cue_count": len(cues),
        "request_prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "prompt_strategy": (
            "SEEDAUDIO_NATIVE_PER_CUE_PERFORMANCE_SCRIPT"
            if performance_evidence
            else "LEGACY_STRUCTURED_DIRECTION"
        ),
        "performance_plan": performance_evidence,
        "voice_direction": args.voice_direction,
        "delivery": args.delivery,
        "exclusions": args.exclusion,
        "audio": {
            "path": str(output),
            "sha256": sha256_file(output),
            **evidence,
        },
        "provider_words": words,
        "cue_alignments": alignments,
        "provider_alignment_status": alignment_status,
        "provider_alignment_error": alignment_error,
    }
    try:
        write_json_atomic(manifest_path, manifest, sort_keys=True)
    except Exception:
        output.unlink(missing_ok=True)
        raise
    return {
        "status": (
            "GENERATED"
            if alignment_status == "EXACT_PROVIDER_WORD_MATCH"
            else "GENERATED_REQUIRES_LOCAL_ASR"
        ),
        "output": str(output),
        "manifest": str(manifest_path),
        "duration_seconds": evidence["duration_seconds"],
        "cue_count": len(cues),
        "request_id": result["request_id"],
    }


def command_transcribe(args: argparse.Namespace) -> dict[str, Any]:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise core.SeedMediaError(
            "faster-whisper is required for local English ASR"
        ) from exc
    audio = args.audio.resolve()
    output = args.output.resolve()
    if not audio.is_file():
        raise core.SeedMediaError(f"SeedAudio voice master is missing: {audio}")
    if output.exists():
        raise core.SeedMediaError(f"English ASR evidence already exists: {output}")
    cues = _read_srt(args.srt.resolve())
    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    raw_segments, info = model.transcribe(
        str(audio),
        language="en",
        beam_size=5,
        vad_filter=True,
        word_timestamps=True,
        condition_on_previous_text=True,
    )
    segments: list[dict[str, Any]] = []
    for raw_segment in raw_segments:
        words = [
            {
                "text": str(word.word).strip(),
                "start_seconds": round(float(word.start), 6),
                "end_seconds": round(float(word.end), 6),
                "probability": float(word.probability),
            }
            for word in (raw_segment.words or [])
            if str(word.word).strip()
        ]
        segments.append(
            {
                "start_seconds": round(float(raw_segment.start), 6),
                "end_seconds": round(float(raw_segment.end), 6),
                "text": str(raw_segment.text).strip(),
                "words": words,
            }
        )
    expected = "".join(
        _normalized_word(word)
        for cue in cues
        for word in _expected_words(str(cue["text"]))
    )
    observed = "".join(
        _normalized_word(word["text"])
        for segment in segments
        for word in segment["words"]
    )
    similarity = difflib.SequenceMatcher(None, expected, observed).ratio()
    evidence = {
        "contract": "local-english-asr-evidence",
        "audio_path": str(audio),
        "audio_sha256": sha256_file(audio),
        "source_srt": str(args.srt.resolve()),
        "source_srt_sha256": sha256_file(args.srt.resolve()),
        "model": args.model,
        "detected_language": info.language,
        "detected_language_probability": float(info.language_probability),
        "normalized_text_similarity": round(similarity, 6),
        "segments": segments,
    }
    write_json_atomic(output, evidence, sort_keys=False)
    return {
        "status": "TRANSCRIBED",
        "output": str(output),
        "detected_language": info.language,
        "detected_language_probability": float(info.language_probability),
        "normalized_text_similarity": round(similarity, 6),
        "segment_count": len(segments),
    }


def _add_request_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--srt", type=Path, required=True)
    parser.add_argument("--performance-plan", type=Path)
    parser.add_argument("--voice-direction")
    parser.add_argument("--delivery")
    parser.add_argument("--exclusion", action="append")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=core.DEFAULT_TIMEOUT)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pretty", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)
    config = commands.add_parser("config")
    config.set_defaults(handler=command_config)
    inspect = commands.add_parser("inspect")
    _add_request_args(inspect)
    inspect.set_defaults(handler=command_inspect)
    generate = commands.add_parser("generate")
    _add_request_args(generate)
    generate.set_defaults(handler=command_generate)
    transcribe = commands.add_parser("transcribe")
    transcribe.add_argument("--audio", type=Path, required=True)
    transcribe.add_argument("--srt", type=Path, required=True)
    transcribe.add_argument("--output", type=Path, required=True)
    transcribe.add_argument("--model", default="small.en")
    transcribe.set_defaults(handler=command_transcribe)
    return parser


def main(argv: list[str] | None = None) -> int:
    return core.run_cli(build_parser(), argv)


if __name__ == "__main__":
    raise SystemExit(main())
