#!/usr/bin/env python3
"""Pre-delivery QA for AI-generated short videos.

Catches the failures that are easy to miss by eye: voiceover or music that
stops after the opening seconds, a missing audio track, an unexpected
duration, or a subtitle track that never made it into the export.

Requires ffmpeg and ffprobe on PATH. No third-party Python packages.

Examples:
    python3 ai_video_qa.py final.mp4
    python3 ai_video_qa.py final.mp4 --expect-duration 30 --require-subtitles
    python3 ai_video_qa.py silent.mp4 --allow-silent
    python3 ai_video_qa.py final.mp4 --json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path: Path) -> dict:
    result = run(
        [
            "ffprobe", "-v", "error",
            "-show_format", "-show_streams",
            "-of", "json", str(path),
        ]
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {result.stderr.strip()}")
    return json.loads(result.stdout)


def parse_mean_volume(ffmpeg_stderr: str) -> float | None:
    """Return mean volume in dB from volumedetect output, or None."""
    match = re.search(r"mean_volume:\s*(-inf|-?\d+(?:\.\d+)?)\s*dB", ffmpeg_stderr)
    if not match:
        return None
    if match.group(1) == "-inf":
        return float("-inf")
    return float(match.group(1))


def segment_mean_volume(path: Path, start: float, length: float) -> float | None:
    result = run(
        [
            "ffmpeg", "-v", "info",
            "-ss", f"{start:.3f}", "-t", f"{length:.3f}",
            "-i", str(path),
            "-vn", "-af", "volumedetect",
            "-f", "null", "-",
        ]
    )
    return parse_mean_volume(result.stderr)


def segment_problem(
    name: str, level: float | None, silence_threshold: float, allow_silent: bool
) -> str | None:
    """Return a problem for one timeline third, or None if it is acceptable.

    A missing measurement is not a pass: when the audio stream itself ends
    early (a truncated mix), ffmpeg has no samples to measure in the later
    thirds and volumedetect reports no mean volume at all.
    """
    if allow_silent:
        return None
    if level is None:
        return (
            f"no measurable audio in {name} third; "
            "the audio stream may end before the video does"
        )
    if level < silence_threshold:
        return (
            f"{name} third is effectively silent "
            f"(mean {level:.1f} dB < {silence_threshold:.1f} dB); "
            "voiceover/music may have been truncated"
        )
    return None


def check(path: Path, args: argparse.Namespace) -> dict:
    info = probe(path)
    streams = info.get("streams", [])
    fmt = info.get("format", {})
    duration = float(fmt.get("duration", 0) or 0)

    video = [s for s in streams if s.get("codec_type") == "video"]
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    subtitles = [s for s in streams if s.get("codec_type") == "subtitle"]

    problems: list[str] = []
    warnings: list[str] = []

    if not video:
        problems.append("no video stream")
    if not audio and not args.allow_silent:
        problems.append("no audio stream (pass --allow-silent for silent videos)")
    if args.require_subtitles and not subtitles:
        problems.append("no subtitle stream, but --require-subtitles was given")
    if args.expect_duration is not None and duration:
        drift = abs(duration - args.expect_duration)
        if drift > args.duration_tolerance:
            problems.append(
                f"duration {duration:.2f}s differs from expected "
                f"{args.expect_duration:.2f}s by {drift:.2f}s"
            )

    segments: dict[str, float | None] = {}
    if audio and duration > 0:
        third = duration / 3.0
        for name, start in (("start", 0.0), ("middle", third), ("end", 2 * third)):
            level = segment_mean_volume(path, start, third)
            segments[name] = level
            problem = segment_problem(
                name, level, args.silence_threshold, args.allow_silent
            )
            if problem:
                problems.append(problem)

    return {
        "file": str(path),
        "duration_seconds": round(duration, 3),
        "video_streams": [
            {
                "codec": s.get("codec_name"),
                "width": s.get("width"),
                "height": s.get("height"),
            }
            for s in video
        ],
        "audio_streams": [{"codec": s.get("codec_name")} for s in audio],
        "subtitle_streams": len(subtitles),
        "audio_mean_volume_db_by_third": {
            k: (None if v is None or v == float("-inf") else round(v, 1))
            for k, v in segments.items()
        },
        "problems": problems,
        "warnings": warnings,
        "ok": not problems,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", type=Path)
    parser.add_argument("--expect-duration", type=float, default=None,
                        help="expected duration in seconds")
    parser.add_argument("--duration-tolerance", type=float, default=1.0)
    parser.add_argument("--silence-threshold", type=float, default=-50.0,
                        help="mean volume (dB) below which a third counts as silent")
    parser.add_argument("--allow-silent", action="store_true",
                        help="do not fail on missing/silent audio")
    parser.add_argument("--require-subtitles", action="store_true")
    parser.add_argument("--json", action="store_true", help="print JSON report")
    args = parser.parse_args(argv)

    if not args.file.is_file():
        print(f"error: no such file: {args.file}", file=sys.stderr)
        return 2
    try:
        report = check(args.file, args)
    except (RuntimeError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"{report['file']}: {report['duration_seconds']}s, "
              f"audio by third (dB): {report['audio_mean_volume_db_by_third']}")
        for warning in report["warnings"]:
            print(f"  warning: {warning}")
        for problem in report["problems"]:
            print(f"  PROBLEM: {problem}")
        print("  OK" if report["ok"] else "  FAILED")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
