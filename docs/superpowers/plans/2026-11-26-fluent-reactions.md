# Fluent reaction correction

Goal: respond vocally to surprising news, then continue speaking facing the user.
Use existing Python/Kokoro playback timestamps and artwork. Preserve generated words
and explicit directional requests. Avoid separate silent staging for frontal surprise.
Changing only wording leaves the staging bug; shortening the timer still decouples
reaction from audio. Drive the brief reaction from the existing audio timeline.

- [x] Prompt natural short spoken reactions, preserving literal requests.
- [x] Split contextual surprise into opening reaction and neutral continuation.
- [x] Synchronize frontal surprise with playback; settle to front after 1.35 seconds.
- [x] Finish conversational speech facing the user; keep explicit gesture commands.
- [x] Test segmentation, audio staging, pose settlement and existing regressions.

Limit: Kokoro controls speed/energy/pauses, not native emotional intonation.

Validation: 58 tests passed. Real local Kokoro synthesis and virtual-clock runtime
render produced tmp/fluent-trip/viaje-corregido.mp4. Controlled response: vocal
reaction at audio start, neutral continuation at 0.667 s, front-facing finish at
4.083 s. Inspected rendered frame sequence. No live Groq/UI/USB test performed.
