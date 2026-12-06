# ai-video-qa

A tiny pre-delivery checker for AI-generated short videos. It catches the
export mistakes that are easy to miss by eye — especially voiceover or music
that stops after the opening seconds because of a bad audio mix.

## What it checks

- The file has a video stream (and reports codec and resolution).
- An audio stream exists, unless you pass `--allow-silent`.
- Audio is actually present in the **start, middle and end thirds** of the
  video (mean volume per third via ffmpeg `volumedetect`). A silent final
  third usually means the mix was truncated.
- Duration matches `--expect-duration` within a tolerance.
- A subtitle stream exists, if you pass `--require-subtitles`.

## Requirements

- Python 3.10+
- `ffmpeg` and `ffprobe` on your PATH

No third-party Python packages.

## Usage

```bash
python3 ai_video_qa.py final.mp4
python3 ai_video_qa.py final.mp4 --expect-duration 30 --require-subtitles
python3 ai_video_qa.py silent.mp4 --allow-silent
python3 ai_video_qa.py final.mp4 --json
```

Exit code `0` means the checks passed, `1` means a problem was found,
`2` means the file could not be checked. That makes it easy to drop into a
render pipeline or CI step before publishing.

## Why

AI video pipelines stitch generated clips, voiceover, music and subtitles
from several tools. The most common silent failure is an audio mix that
ends early while the picture keeps going. Checking three points of the
timeline takes a second and saves re-uploading a broken video.

## Tests

```bash
python3 tests/test_parse.py
```

## License

MIT
