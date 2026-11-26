# Automated emotional speech audit

User request: automate the previously supplied test texts to see which expressions
lose continuity during dialogue. Execute locally in this session.

- [x] Freeze the 24 most recent prompts, expected actions and controlled answers.
- [x] Exercise the real local director with conversation history; record routing separately from visuals.
- [x] Drive the real DesktopRuntime and PortraitPlayer on a virtual clock. Simulate hardware and playback timing only; keep the actual visual renderer.
- [x] Capture real local Kokoro output through its existing worker without playing through speakers; never call Groq or connected sources.
- [x] Export individual narrated MP4s, one combined video and a local HTML/JSON report. Record native speech fallback frame counts.
- [x] Inspect exported frames and verify the report, preserving all failed cases.

Limit: controlled answers isolate direction and playback. This does not evaluate
Groq's answer generation, microphone recognition, physical ESP32 output, or
human-perceived vocal emotion. Missing emotional clips are failures, not passes.

## Results

24/24 expected actions selected on controlled answers; 19/24 have neutral speech fallback during all articulating frames. The five remaining cases are fear (brief reaction), right gaze, upward gaze, neutral arithmetic and formatting. They are not automatically certified for naturalness. Existing 48 regressions passed. Exported real local Kokoro audio, 24 individual MP4s, a combined MP4 and HTML/JSON report under `tmp/speech-audit-2026-11-26`.
