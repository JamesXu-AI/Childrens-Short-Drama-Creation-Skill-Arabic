"""Dubbing-owned ElevenLabs adapter for exact Arabic dialogue."""

from __future__ import annotations

import argparse
import base64
import json
import math
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from arabic_short_drama import provider_runtime as core
from arabic_short_drama.contracts.dubbing import (
    ACCENT_PROFILE_ID,
    AUDIO_TAG_RE,
    ELEVENLABS_CONTINUITY_POLICY,
    ELEVENLABS_OPTIONAL_REQUEST_FIELDS,
    ELEVENLABS_REQUEST_SHAPE,
    ELEVENLABS_VOICE_STABILITY,
    LANGUAGE_CODE,
    PRONUNCIATION_AUTHORITY_POLICY,
    TTS_MODEL_ID,
    elevenlabs_voice_seed,
    validate_arabic_tts_text,
    validate_eleven_v3_prompt,
)
from arabic_short_drama.core.contract_ids import ARABIC_PRONUNCIATION_CONTRACT

ELEVENLABS_ENV = (
    "ELEVENLABS_API_KEY",
)
DEFAULT_BASE_URL = "https://api.elevenlabs.io"
DEFAULT_OUTPUT_FORMAT = "mp3_44100_128"
DEFAULT_VOICE_DESIGN_MODEL_ID = "eleven_multilingual_ttv_v2"


def _base_url() -> str:
    value = (
        core.env("ELEVENLABS_BASE_URL") or DEFAULT_BASE_URL
    ).strip().rstrip("/")
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise core.SeedMediaError("ELEVENLABS_BASE_URL must be an https URL")
    return value


def _api_key() -> str:
    value = core.env("ELEVENLABS_API_KEY", required=True)
    assert value is not None
    value = value.strip()
    if not value:
        raise core.MissingEnvironmentError(["ELEVENLABS_API_KEY"])
    return value


def _output_format() -> str:
    value = (
        core.env("ELEVENLABS_OUTPUT_FORMAT") or DEFAULT_OUTPUT_FORMAT
    ).strip()
    if not value.startswith("mp3_"):
        raise core.SeedMediaError(
            "Arabic dubbing currently requires an ElevenLabs mp3_* output format"
        )
    return value


def _http_error(exc: urllib.error.HTTPError) -> core.SeedMediaError:
    raw = exc.read().decode("utf-8", errors="replace")
    return core.SeedMediaError(
        json.dumps(
            {
                "http_status": exc.code,
                "request_id": exc.headers.get("request-id"),
                "error": raw[:1000],
            },
            ensure_ascii=False,
        )
    )


def _post_json(
    *,
    path: str,
    body: dict[str, Any],
    timeout: int,
) -> tuple[dict[str, Any], dict[str, str | None]]:
    request = urllib.request.Request(
        f"{_base_url()}{path}",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers={
            "xi-api-key": _api_key(),
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "arabic-short-drama/1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw_response = response.read()
            headers = {
                "request_id": (
                    response.headers.get("request-id")
                    or response.headers.get("x-trace-id")
                ),
                "character_cost": response.headers.get("character-cost"),
                "content_type": response.headers.get("content-type"),
            }
    except urllib.error.HTTPError as exc:
        raise _http_error(exc) from exc
    except urllib.error.URLError as exc:
        raise core.SeedMediaError(
            f"ElevenLabs network request failed: {exc.reason}"
        ) from exc
    try:
        payload = json.loads(raw_response.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise core.SeedMediaError(
            "ElevenLabs returned an invalid JSON response"
        ) from exc
    if not isinstance(payload, dict):
        raise core.SeedMediaError("ElevenLabs returned an unexpected JSON response")
    return payload, headers


def design_voice_previews(
    *,
    voice_description: str,
    text: str,
    seed: int,
    timeout: int = core.DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    """Design three Arabic-capable voice previews without saving a voice."""

    core.require_environment("ELEVENLABS_API_KEY")
    description = voice_description.strip()
    if not 20 <= len(description) <= 1000:
        raise core.SeedMediaError(
            "ElevenLabs voice description must be 20..1000 characters"
        )
    if not 100 <= len(text) <= 1000:
        raise core.SeedMediaError(
            "ElevenLabs voice-design preview text must be 100..1000 characters"
        )
    if (
        isinstance(seed, bool)
        or not isinstance(seed, int)
        or not 0 <= seed <= 2147483647
    ):
        raise core.SeedMediaError(
            "ElevenLabs voice-design seed must be an integer in 0..2147483647"
        )
    payload, headers = _post_json(
        path=("/v1/text-to-voice/design?output_format=mp3_44100_128"),
        body={
            "voice_description": description,
            "model_id": DEFAULT_VOICE_DESIGN_MODEL_ID,
            "text": text,
            "auto_generate_text": False,
            "seed": seed,
            "guidance_scale": 5.0,
            "stream_previews": False,
            "should_enhance": False,
        },
        timeout=timeout,
    )
    raw_previews = payload.get("previews")
    if not isinstance(raw_previews, list) or len(raw_previews) != 3:
        raise core.SeedMediaError(
            "ElevenLabs Voice Design did not return exactly three previews"
        )
    previews: list[dict[str, Any]] = []
    for index, raw in enumerate(raw_previews):
        if not isinstance(raw, dict):
            raise core.SeedMediaError(
                f"ElevenLabs Voice Design preview {index} is invalid"
            )
        generated_voice_id = raw.get("generated_voice_id")
        encoded_audio = raw.get("audio_base_64")
        if (
            not isinstance(generated_voice_id, str)
            or not generated_voice_id.strip()
            or not isinstance(encoded_audio, str)
            or not encoded_audio
        ):
            raise core.SeedMediaError(
                f"ElevenLabs Voice Design preview {index} lacks voice/audio data"
            )
        try:
            audio = base64.b64decode(encoded_audio, validate=True)
        except ValueError as exc:
            raise core.SeedMediaError(
                f"ElevenLabs Voice Design preview {index} has invalid audio"
            ) from exc
        if not audio:
            raise core.SeedMediaError(
                f"ElevenLabs Voice Design preview {index} has empty audio"
            )
        previews.append(
            {
                "generated_voice_id": generated_voice_id.strip(),
                "audio": audio,
                "media_type": raw.get("media_type"),
                "duration_seconds": raw.get("duration_secs"),
                "language": raw.get("language"),
            }
        )
    return {
        "previews": previews,
        "text": payload.get("text"),
        "model_id": DEFAULT_VOICE_DESIGN_MODEL_ID,
        "seed": seed,
        **headers,
    }


def create_voice_from_preview(
    *,
    voice_name: str,
    voice_description: str,
    generated_voice_id: str,
    labels: dict[str, str],
    timeout: int = core.DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    """Save one explicitly selected Voice Design preview as a reusable voice."""

    core.require_environment("ELEVENLABS_API_KEY")
    name = voice_name.strip()
    description = voice_description.strip()
    preview_id = generated_voice_id.strip()
    if not name:
        raise core.SeedMediaError("ElevenLabs voice name must not be empty")
    if not 20 <= len(description) <= 1000:
        raise core.SeedMediaError(
            "ElevenLabs voice description must be 20..1000 characters"
        )
    if not preview_id:
        raise core.SeedMediaError("ElevenLabs generated voice ID must not be empty")
    if any(
        not isinstance(key, str)
        or not key.strip()
        or not isinstance(value, str)
        or not value.strip()
        for key, value in labels.items()
    ):
        raise core.SeedMediaError(
            "ElevenLabs voice labels must contain non-empty strings"
        )
    payload, headers = _post_json(
        path="/v1/text-to-voice",
        body={
            "voice_name": name,
            "voice_description": description,
            "generated_voice_id": preview_id,
            "labels": labels,
        },
        timeout=timeout,
    )
    voice_id = payload.get("voice_id")
    if not isinstance(voice_id, str) or not voice_id.strip():
        raise core.SeedMediaError("ElevenLabs create-voice response lacks a voice ID")
    return {
        "voice_id": voice_id.strip(),
        "name": payload.get("name"),
        **headers,
    }


def _validated_character_alignment(
    value: Any,
    *,
    text: str,
) -> dict[str, list[Any]]:
    if not isinstance(value, dict):
        raise core.SeedMediaError(
            "ElevenLabs timestamp response lacks character alignment"
        )
    characters = value.get("characters")
    starts = value.get("character_start_times_seconds")
    ends = value.get("character_end_times_seconds")
    if (
        not isinstance(characters, list)
        or not isinstance(starts, list)
        or not isinstance(ends, list)
        or not characters
        or len(characters) != len(starts)
        or len(characters) != len(ends)
        or any(not isinstance(item, str) for item in characters)
        or "".join(characters) != text
    ):
        raise core.SeedMediaError(
            "ElevenLabs timestamps do not preserve the exact locked Arabic text"
        )
    try:
        numeric_starts = [float(item) for item in starts]
        numeric_ends = [float(item) for item in ends]
    except (TypeError, ValueError) as exc:
        raise core.SeedMediaError(
            "ElevenLabs returned invalid character timestamps"
        ) from exc
    if any(
        not math.isfinite(start)
        or not math.isfinite(end)
        or start < 0
        or end < start
        for start, end in zip(numeric_starts, numeric_ends, strict=True)
    ):
        raise core.SeedMediaError(
            "ElevenLabs returned invalid character timestamp spans"
        )
    if any(
        later < earlier
        for earlier, later in zip(numeric_starts, numeric_starts[1:])
    ) or any(
        later < earlier
        for earlier, later in zip(numeric_ends, numeric_ends[1:])
    ):
        raise core.SeedMediaError(
            "ElevenLabs returned non-monotonic character timestamps"
        )
    return {
        "characters": characters,
        "character_start_times_seconds": numeric_starts,
        "character_end_times_seconds": numeric_ends,
    }


def _spoken_alignment_from_prompt(
    *,
    prompt_text: str,
    tts_text: str,
    alignment: dict[str, list[Any]],
) -> dict[str, list[Any]]:
    """Project prompt-character timestamps onto the exact Arabic spoken text."""

    prompt_characters = alignment["characters"]
    prompt_starts = alignment["character_start_times_seconds"]
    prompt_ends = alignment["character_end_times_seconds"]
    tag_indexes = {
        index
        for match in AUDIO_TAG_RE.finditer(prompt_text)
        for index in range(match.start(), match.end())
    }
    outside = [
        (character, index)
        for index, character in enumerate(prompt_characters)
        if index not in tag_indexes
    ]
    while outside and outside[0][0].isspace():
        outside.pop(0)
    while outside and outside[-1][0].isspace():
        outside.pop()

    def units(
        indexed: list[tuple[str, int]],
    ) -> list[tuple[str, list[int]]]:
        result: list[tuple[str, list[int]]] = []
        cursor = 0
        while cursor < len(indexed):
            character, source_index = indexed[cursor]
            if character.isspace():
                indexes = [source_index]
                cursor += 1
                while cursor < len(indexed) and indexed[cursor][0].isspace():
                    indexes.append(indexed[cursor][1])
                    cursor += 1
                result.append((" ", indexes))
                continue
            result.append((character, [source_index]))
            cursor += 1
        return result

    prompt_units = units(outside)
    target_units = units(list(zip(tts_text, range(len(tts_text)), strict=True)))
    if [value for value, _ in prompt_units] != [
        value for value, _ in target_units
    ]:
        raise core.SeedMediaError(
            "ElevenLabs Prompt timestamps cannot be projected onto the authored "
            "Arabic TTS text"
        )
    starts = [0.0] * len(tts_text)
    ends = [0.0] * len(tts_text)
    for (_, prompt_indexes), (_, target_indexes) in zip(
        prompt_units,
        target_units,
        strict=True,
    ):
        source_start = float(prompt_starts[prompt_indexes[0]])
        source_end = float(prompt_ends[prompt_indexes[-1]])
        for target_index in target_indexes:
            starts[target_index] = source_start
            ends[target_index] = source_end
    for match in re.finditer(r"\S+", tts_text):
        spoken_indexes = [
            index
            for index in range(match.start(), match.end())
            if tts_text[index].isalnum()
        ]
        if (
            spoken_indexes
            and ends[spoken_indexes[-1]] <= starts[spoken_indexes[0]]
        ):
            raise core.SeedMediaError(
                "ElevenLabs returned a non-positive spoken-word timestamp span"
            )
    return {
        "characters": list(tts_text),
        "character_start_times_seconds": starts,
        "character_end_times_seconds": ends,
    }


def synthesize_arabic_speech(
    *,
    exact_text: str,
    tts_text: str,
    prompt_text: str | None = None,
    voice_id: str,
    timeout: int = core.DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    """Submit one project-level, voice-locked Eleven v3 Prompt."""

    core.require_environment(*ELEVENLABS_ENV)
    prepared = prepare_arabic_speech_request(
        exact_text=exact_text,
        tts_text=tts_text,
        prompt_text=prompt_text,
        voice_id=voice_id,
    )
    pronunciation = prepared["pronunciation"]
    provider_prompt = prepared["provider_prompt"]
    output_format = str(prepared["output_format"])
    voice_seed = int(prepared["seed"])
    body = prepared["body"]
    url = str(prepared["url"])
    request = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers={
            "xi-api-key": _api_key(),
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "arabic-short-drama/1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw_response = response.read()
            request_id = response.headers.get("request-id") or response.headers.get(
                "x-trace-id"
            )
            character_cost = response.headers.get("character-cost")
            content_type = response.headers.get("content-type")
    except urllib.error.HTTPError as exc:
        raise _http_error(exc) from exc
    except urllib.error.URLError as exc:
        raise core.SeedMediaError(
            f"ElevenLabs network request failed: {exc.reason}"
        ) from exc
    try:
        payload = json.loads(raw_response.decode("utf-8"))
        encoded_audio = payload["audio_base64"]
        audio = base64.b64decode(encoded_audio, validate=True)
    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
    ) as exc:
        raise core.SeedMediaError(
            "ElevenLabs returned an invalid speech-with-timestamps response"
        ) from exc
    if not audio:
        raise core.SeedMediaError("ElevenLabs returned empty audio")
    prompt_alignment = _validated_character_alignment(
        payload.get("alignment"),
        text=provider_prompt["prompt_text"],
    )
    alignment = _spoken_alignment_from_prompt(
        prompt_text=provider_prompt["prompt_text"],
        tts_text=pronunciation["tts_text"],
        alignment=prompt_alignment,
    )
    return {
        "audio": audio,
        "alignment": alignment,
        "request_id": request_id,
        "character_cost": character_cost,
        "content_type": content_type,
        "model_id": TTS_MODEL_ID,
        "voice_id": voice_id,
        "language_code": LANGUAGE_CODE,
        "language_code_sent": False,
        "accent_profile_id": ACCENT_PROFILE_ID,
        "pronunciation_authority": PRONUNCIATION_AUTHORITY_POLICY,
        "pronunciation_contract": ARABIC_PRONUNCIATION_CONTRACT,
        "exact_text": pronunciation["exact_text"],
        "tts_text": pronunciation["tts_text"],
        "exact_text_sha256": pronunciation["exact_text_sha256"],
        "tts_text_sha256": pronunciation["tts_text_sha256"],
        "tts_text_diacritic_count": pronunciation[
            "tts_text_diacritic_count"
        ],
        "pronunciation_rules": pronunciation["applied_rules"],
        "elevenlabs_prompt": provider_prompt["prompt_text"],
        "elevenlabs_prompt_sha256": provider_prompt["prompt_sha256"],
        "elevenlabs_audio_tags": provider_prompt["audio_tags"],
        "elevenlabs_request_shape": ELEVENLABS_REQUEST_SHAPE,
        "elevenlabs_voice_continuity_policy": ELEVENLABS_CONTINUITY_POLICY,
        "elevenlabs_optional_request_fields_sent": list(
            ELEVENLABS_OPTIONAL_REQUEST_FIELDS
        ),
        "voice_settings": {"stability": ELEVENLABS_VOICE_STABILITY},
        "seed": voice_seed,
        "output_format": output_format,
    }


def prepare_arabic_speech_request(
    *,
    exact_text: str,
    tts_text: str,
    prompt_text: str | None = None,
    voice_id: str,
) -> dict[str, Any]:
    """Build and validate the exact non-secret project-level v3 request."""

    if not voice_id.strip():
        raise core.SeedMediaError("ElevenLabs voice ID must not be empty")
    output_format = _output_format()
    pronunciation = validate_arabic_tts_text(
        exact_text=exact_text,
        tts_text=tts_text,
        context="ElevenLabs Arabic cue",
    )
    provider_prompt = validate_eleven_v3_prompt(
        tts_text=pronunciation["tts_text"],
        prompt_text=(
            pronunciation["tts_text"] if prompt_text is None else prompt_text
        ),
        context="ElevenLabs Arabic cue",
    )
    voice_seed = elevenlabs_voice_seed(voice_id)
    body = {
        "text": provider_prompt["prompt_text"],
        "model_id": TTS_MODEL_ID,
        "voice_settings": {"stability": ELEVENLABS_VOICE_STABILITY},
        "seed": voice_seed,
    }
    url = (
        f"{_base_url()}/v1/text-to-speech/"
        f"{urllib.parse.quote(voice_id, safe='')}"
        "/with-timestamps"
        f"?output_format={urllib.parse.quote(output_format, safe='')}"
    )
    return {
        "voice_id": voice_id,
        "url": url,
        "body": body,
        "pronunciation": pronunciation,
        "provider_prompt": provider_prompt,
        "seed": voice_seed,
        "output_format": output_format,
    }


def command_config(_: argparse.Namespace) -> dict[str, Any]:
    """Return non-secret ElevenLabs configuration status."""

    missing = sorted(
        name
        for name in ELEVENLABS_ENV
        if not (core.env(name) or "").strip()
    )
    return {
        "environment_source": "host_process_environment",
        "configured": not missing,
        "missing_environment_variables": missing,
        "capabilities": {
            "voice_design": {
                "configured": not missing,
                "missing_environment_variables": missing,
            },
            "arabic_tts": {
                "configured": not missing,
                "missing_environment_variables": missing,
            },
        },
        "elevenlabs": {
            "base_url": _base_url(),
            "credentials": bool(
                (core.env("ELEVENLABS_API_KEY") or "").strip()
            ),
            "tts_model_id": TTS_MODEL_ID,
            "voice_design_model_id": DEFAULT_VOICE_DESIGN_MODEL_ID,
            "output_format": _output_format(),
            "voice_authority_source": "workspace/voices/voices.json",
        },
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pretty", action="store_true")
    root = parser.add_subparsers(dest="command", required=True)
    config = root.add_parser(
        "config",
        help="Show non-secret ElevenLabs configuration status",
    )
    config.set_defaults(handler=command_config)
    return parser


main = core.cli_entrypoint(build_parser)


if __name__ == "__main__":
    raise SystemExit(main())
