# AI Video QA

Use this skill before delivering or publishing any AI-generated video.

1. Run `python3 ai_video_qa.py <file>` on the finished export.
2. If the brief specifies a length, add `--expect-duration <seconds>`.
3. If the video is intentionally silent, add `--allow-silent` instead of
   ignoring a failure.
4. If subtitles are burned in, the subtitle-stream check does not apply;
   verify burned-in subtitles visually. Use `--require-subtitles` only for
   soft-subtitle exports.
5. A silent middle or end third means the voiceover/music mix was likely
   truncated. Re-mix with the longest input governing the output duration,
   then re-run the check.
6. Report the actual result: duration, audio level per third, and any
   problem found. Do not claim a video passed from still frames alone.
