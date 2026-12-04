import asyncio
import hashlib
import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import tempfile
import wave
import zlib
from typing import Any

from app.providers.base import (
    AudioGenerationProvider,
    GenerationRequest,
    GenerationResult,
    ImageGenerationProvider,
    LLMProvider,
    ProviderCapabilities,
    VideoGenerationProvider,
)

_ASPECT_DIMENSIONS: dict[str, tuple[int, int]] = {
    "1:1": (512, 512),
    "16:9": (640, 360),
    "9:16": (360, 640),
    "4:3": (512, 384),
    "3:4": (384, 512),
}

_VOICE_ROOT_HZ: dict[str, float] = {
    "kore": 261.63,
    "puck": 293.66,
    "charon": 220.00,
    "aoede": 329.63,
}


def _prompt_seed_bytes(prompt: str) -> bytes:
    return hashlib.sha256(prompt.encode("utf-8")).digest()


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _generate_gradient_png(prompt: str, aspect_ratio: str) -> bytes:
    """Create a deterministic, valid RGB PNG card using only Python stdlib."""
    width, height = _ASPECT_DIMENSIONS.get(aspect_ratio, (512, 512))
    digest = _prompt_seed_bytes(prompt)

    c1 = (40 + digest[0] % 140, 50 + digest[1] % 140, 90 + digest[2] % 150)
    c2 = (80 + digest[3] % 150, 40 + digest[4] % 130, 100 + digest[5] % 140)
    accent = (180 + digest[6] % 70, 180 + digest[7] % 70, 210 + digest[8] % 45)

    border = 10
    stripe_mod = 32 + (digest[9] % 24)

    raw_rows = bytearray()
    for y in range(height):
        raw_rows.append(0)  # PNG filter type 0 (None)
        yf = y / max(height - 1, 1)
        row = bytearray(width * 3)
        is_y_border = y < border or y >= height - border
        for x in range(width):
            xf = x / max(width - 1, 1)
            idx = x * 3
            if is_y_border or x < border or x >= width - border:
                row[idx : idx + 3] = bytes(accent)
                continue

            blend = 0.65 * xf + 0.35 * yf
            r = int(c1[0] * (1.0 - blend) + c2[0] * blend)
            g = int(c1[1] * (1.0 - blend) + c2[1] * blend)
            b = int(c1[2] * (1.0 - blend) + c2[2] * blend)

            # Subtle diagonal studio grid accent in center region
            if (x + y) % stripe_mod < 2 and 0.15 < xf < 0.85 and 0.15 < yf < 0.85:
                r = min(255, r + 32)
                g = min(255, g + 32)
                b = min(255, b + 36)

            row[idx] = r
            row[idx + 1] = g
            row[idx + 2] = b
        raw_rows.extend(row)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=6)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


def _generate_chord_wav(prompt: str, *, is_music: bool, voice: str) -> bytes:
    """Synthesize a clean, audible 16-bit PCM WAV sample for TTS/music testing."""
    sample_rate = 22050
    duration_seconds = 3.5 if is_music else 2.5
    total_samples = int(sample_rate * duration_seconds)
    digest = _prompt_seed_bytes(prompt)

    base_hz = _VOICE_ROOT_HZ.get(voice.strip().lower(), 246.94)
    semitone_shift = (digest[0] % 7) - 3
    root = base_hz * (2.0 ** (semitone_shift / 12.0))
    freqs = [root, root * 1.25, root * 1.5] if is_music else [root, root * 1.189]

    frames = bytearray()
    attack = int(sample_rate * 0.08)
    release = int(sample_rate * 0.18)

    for i in range(total_samples):
        t = i / sample_rate
        env = 1.0
        if i < attack:
            env = i / max(attack, 1)
        elif i > total_samples - release:
            env = max(0.0, (total_samples - i) / max(release, 1))

        if is_music:
            step = int(t * 2) % len(freqs)
            tone = math.sin(2.0 * math.pi * freqs[step] * t)
            pad = 0.45 * math.sin(2.0 * math.pi * (root * 0.5) * t)
            sample_val = 0.35 * env * (0.65 * tone + 0.35 * pad)
        else:
            # Gentle modulated cadence mimicking speech syllables
            cadence = 0.55 + 0.45 * abs(math.sin(2.0 * math.pi * 2.2 * t))
            tone = sum(math.sin(2.0 * math.pi * f * t) for f in freqs) / len(freqs)
            sample_val = 0.35 * env * cadence * tone

        pcm = max(-32767, min(32767, int(sample_val * 32767)))
        frames.extend(struct.pack("<h", pcm))

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(bytes(frames))
    return buf.getvalue()


def _generate_ffmpeg_mp4(prompt: str, *, duration: int, aspect_ratio: str) -> bytes:
    """Render a short browser-playable H.264/AAC MP4 using local ffmpeg."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError(
            "Local ffmpeg binary is not installed; run inside Docker or install ffmpeg for mock video generation."
        )

    width, height = _ASPECT_DIMENSIONS.get(aspect_ratio, (640, 360))
    clamped_duration = max(2, min(int(duration), 10))
    digest = _prompt_seed_bytes(prompt)
    hue_speed = 18 + (digest[0] % 30)
    tone_hz = 220 + (digest[1] % 180)

    fd, out_path = tempfile.mkstemp(prefix="creatorstudio-mock-", suffix=".mp4")
    os.close(fd)
    try:
        cmd = [
            ffmpeg_bin,
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"testsrc2=size={width}x{height}:rate=24:duration={clamped_duration}",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency={tone_hz}:duration={clamped_duration}",
            "-vf",
            f"hue=h=t*{hue_speed}",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            "-movflags",
            "+faststart",
            out_path,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg mock render failed: {proc.stderr[-300:]}")
        with open(out_path, "rb") as f:
            return f.read()
    finally:
        if os.path.exists(out_path):
            os.unlink(out_path)


def _build_storyboard_json(prompt: str) -> str:
    count_match = re.search(r"(\d+)-scene\s+storyboard", prompt, flags=re.IGNORECASE)
    scene_count = max(2, min(int(count_match.group(1)), 6)) if count_match else 3

    concept_match = re.search(r"Concept:\s*(.+)", prompt)
    concept = concept_match.group(1).strip() if concept_match else prompt.strip()
    short_topic = concept[:90]

    templates = [
        ("Opening Hook", f"Wide cinematic establishing shot introducing {short_topic}, dramatic lighting"),
        ("Rising Action", f"Medium dynamic tracking shot exploring details of {short_topic}"),
        ("Hero Reveal", f"Close-up hero angle highlighting the climax of {short_topic}"),
        ("Turning Point", f"Atmospheric transition frame shifting perspective on {short_topic}"),
        ("Resolution", f"Golden-hour wide shot wrapping up {short_topic}"),
        ("Closing Frame", f"Minimalist end card inspired by {short_topic}"),
    ]

    scenes: list[dict[str, Any]] = []
    for idx in range(scene_count):
        title, visual = templates[idx % len(templates)]
        scenes.append(
            {
                "title": title,
                "visual_prompt": visual,
                "narration_text": f"Scene {idx + 1}: {concept[:140]}",
                "duration_seconds": 4,
            }
        )
    return json.dumps(scenes)


class MockStudioAdapter(
    LLMProvider,
    ImageGenerationProvider,
    AudioGenerationProvider,
    VideoGenerationProvider,
):
    """Zero-cost local mock provider for end-to-end testing without external API keys."""

    slug = "mock-studio"
    display_name = "Local Mock Studio (Free)"

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(modality="multimodal", supports_streaming=False)

    async def health_check(self) -> bool:
        return True

    async def generate_text(self, request: GenerationRequest) -> GenerationResult:
        lowered = f"{request.prompt}\n{request.parameters.get('system_instruction', '')}".lower()
        if "storyboard" in lowered and "json" in lowered:
            text = _build_storyboard_json(request.prompt)
        else:
            text = (
                f"[Local Mock Studio Free Response — model: {request.model_key}]\n\n"
                f"Prompt received:\n{request.prompt.strip()}\n\n"
                "Draft Creative Output:\n"
                "1. Hook: Open on an atmospheric visual establishing the core idea.\n"
                "2. Beat: Highlight the main subject with crisp pacing and clear narration.\n"
                "3. Payoff: Close with a memorable final frame ready for storyboard rendering."
            )

        return GenerationResult(
            provider_slug=self.slug,
            model_key=request.model_key,
            status="completed",
            external_job_id=f"mock-llm-{request.correlation_id or 'local'}",
            usage={
                "total_tokens": max(24, len(request.prompt.split()) + len(text.split())),
                "input_tokens": max(8, len(request.prompt.split())),
                "output_tokens": max(16, len(text.split())),
            },
            raw_metadata={"text": text},
        )

    async def generate_image(self, request: GenerationRequest) -> GenerationResult:
        aspect_ratio = str(request.parameters.get("aspect_ratio") or "1:1")
        png_bytes = await asyncio.to_thread(_generate_gradient_png, request.prompt, aspect_ratio)
        return GenerationResult(
            provider_slug=self.slug,
            model_key=request.model_key,
            status="completed",
            external_job_id=f"mock-image-{request.correlation_id or 'local'}",
            artifacts=[{"bytes": png_bytes, "mime_type": "image/png"}],
        )

    async def generate_audio(self, request: GenerationRequest) -> GenerationResult:
        is_music = "music" in request.model_key.lower()
        voice = str(request.parameters.get("voice") or "Kore")
        wav_bytes = await asyncio.to_thread(
            _generate_chord_wav,
            request.prompt,
            is_music=is_music,
            voice=voice,
        )
        return GenerationResult(
            provider_slug=self.slug,
            model_key=request.model_key,
            status="completed",
            external_job_id=f"mock-audio-{request.correlation_id or 'local'}",
            artifacts=[{"bytes": wav_bytes, "mime_type": "audio/wav"}],
        )

    async def generate_video(self, request: GenerationRequest) -> GenerationResult:
        duration = int(request.parameters.get("duration_seconds") or 4)
        aspect_ratio = str(request.parameters.get("aspect_ratio") or "16:9")
        mp4_bytes = await asyncio.to_thread(
            _generate_ffmpeg_mp4,
            request.prompt,
            duration=duration,
            aspect_ratio=aspect_ratio,
        )
        return GenerationResult(
            provider_slug=self.slug,
            model_key=request.model_key,
            status="completed",
            external_job_id=f"mock-video-{request.correlation_id or 'local'}",
            artifacts=[{"bytes": mp4_bytes, "mime_type": "video/mp4"}],
        )
