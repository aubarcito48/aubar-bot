# Neutral speech implementation plan

Goal: polish desktop conversation before adding automatic emotional acting.
User approved speech-first scope on 2026-11-26. Reuse Aubar artwork and Kokoro.

Approach: adapt Isa's audio-master/full-frame principle, not Isa artwork or voice
weights. Offline RMS activity drives a bounded forward-only source-frame planner;
review closed-mouth source frames, allow small forward skips/holds, never reverse.
Use existing bank (native speech frames 36..215, 180 frames at 24 fps).
Keep whole-frame expression tools available explicitly; production contextual
emotion selection is paused. No claim of phoneme-level synchronization.

- [x] Add reviewed Aubar closures and bounded audio-driven forward planner.
- [x] Attach frame plan to existing local playback marker, expose current frame.
- [x] Pass frame clock to desktop portrait; hold closed pose across pauses/end.
- [x] Disable contextual emotions for normal production conversation.
- [x] Test long replies, pauses, replay/cancel, malformed metadata and plain chat.
- [x] Render real local Kokoro examples and inspect continuity/closure metrics.

Files: models/avatar/speech_motion.py, models/avatar/portrait.py,
services/speech/{kokoro_speech,speech}.py, services/desktop/runtime.py,
ui/desktop/window.py, services/assistant/director/aubar_director.py, pc/tests.
No new dependencies. USB firmware does not receive per-frame audio alignment in
this desktop phase. Visual naturalness remains a human review criterion.

Validation: 67 unittests passed. Offscreen Qt event integration passed. Whisper
accepted synthesized input "Guitarra" (no microphone used). Three real Groq chat
turns preserved the guitar context; final neutral replies were synthesized with
Kokoro and rendered as a 17-second video in tmp/neutral-conversation-final.
Each tested audio sample had closed frames on all detected silent intervals;
virtual playback showed zero source-frame clock mismatches across all three turns.
Reviewed rendered whole-frame contact sheets. These are technical checks on three
examples, not a general guarantee of naturalness or phoneme synchronization.
Longest closed-mouth run during active audio in these examples: 250 ms, 250 ms,
83 ms. More precise mouth shapes remain a separate refinement of neutral speech.
The first audit exposed poor closure on a short word and floating-point phase
rounding across turns; source-entry selection and clock epsilon now cover both.
Conversational style is now brief by default, with longer replies when requested.
Original image/video assets and existing explicit gesture controls are preserved.
