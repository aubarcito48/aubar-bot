# Emotional Speech Implementation Plan

**Goal:** Preserve the requested emotion through speech, distinguish brief reactions and directional gestures, and play complete emotional speech footage when available.

**Architecture:** One local policy maps every catalog action to a sustained emotion or a brief cue. Runtime keeps emotional segment metadata. The portrait player selects an optional validated RGB565 full-frame speech clip and falls back to the original native speech footage when missing. No pasted mouth, synthesized facial deformation, extra remote call, or new runtime dependency.

**Tech Stack:** Python, NumPy, existing portrait bank and Kokoro worker.

**Spec:** User-approved behavior in this conversation: sustain appropriate emotion, let surprise and fear subside, center directional poses before speaking, avoid frozen-face mouth compositing. Implementation delegated to this session.

## Global Constraints

- Preserve existing uncommitted work and original response text.
- Keep the 28 expression / 23 animation catalog unchanged.
- Existing footage has only neutral speech. Emotional footage is a separate outstanding asset requirement; do not claim it exists.
- Speed and amplitude controls are limited delivery adjustments, not an emotional voice model.
- Native implementation in this session; no additional approval or agent delegation.

## Review Focus

- Directional angry/curious requests retain their emotion after centering.
- Surprise and sleep never become sustained speech animations.
- Late segment changes do not reset the speaking clip on each tick.
- Missing or malformed external footage never crashes conversation.
- Cancel and subsequent neutral speech clear previous emotional intent.

### Task 1: Policy and direction

Files: `pc/aubar_control/models/avatar/speech_policy.py`, `catalog.py`, `services/assistant/director/aubar_director.py`, `services/desktop/runtime.py`, `pc/tests/test_speech_staging.py`.

- [x] Add `speech_emotion(action) -> str`, `speech_action(action) -> VoiceAction`, and `needs_gesture(action) -> bool`; cover every catalog ID.
- [x] Preserve sustained emotion in runtime and explicit director performance segments; retain brief gesture/center sequence for transient reactions and directional poses.
- [x] Verify angry/triste delivery, directional emotion, surprise, cancellation and neutral reset.

### Task 2: Full-frame footage playback

Files: `models/avatar/speech_clips.py`, `portrait.py`, `pc/tests/test_emotional_speech.py`, `assets/avatar/speech-emotions/README.md`.

- [x] Load optional `{emotion}.npz` full RGB565 frame clips using `allow_pickle=False`, bounded archive expansion, frame count and geometry checks.
- [x] Preserve emotion independently of head direction; choose full-frame speech footage with forward looping and blend transitions.
- [x] Test complete-frame playback, fallback, invalid files, segment changes and return to neutral.
- [x] Run existing regression suite and inspect preview from the real bank. Record outstanding emotional footage and phoneme sync limitations.

## Validation and remaining work

- `./.venv/Scripts/python.exe -m unittest discover -s pc/tests -q`: 48 tests passed.
- `git diff --check`: no whitespace errors.
- Inspected a contact sheet decoded from the real portrait bank: emotions have different complete facial shapes; they are not speech recordings.
- Runtime retains the previous gesture fallback when emotional speech footage is unavailable, so sustained anger does not silently lose even its initial cue.
- The desktop indicates missing emotional speech footage. `speech_fallback` exposes the actual renderer fallback.
- Remaining: produce and visually approve full-face speech clips, starting with angry and sad. No such clip was generated or substituted in this change. Sustained emotional visuals are therefore not complete, and visual emotion/voice quality needs user video review after the clips exist.
- Remaining: expressive voice prosody beyond the current limited speed/gain controls, per-sentence local emotion direction and phoneme-aligned articulation.

## Failed visual acceptance: unknown_2026.11.26-03.45.mp4

Reviewed extracted avatar frames from the 18.75-second user recording.
Request: "Aubar, respondeme enojado qu? pens?s de alguien que rompe algo prestado y no se hace cargo."
Around 6?8 seconds the avatar shows an angry face. Around 10?16 seconds it switches to native neutral speech, including relaxed/smiling facial shapes. This confirms the continuity failure; preserving emotional metadata and preparing a clip loader do not resolve the visible behavior without emotional dialogue footage.

Acceptance remains FAILED for sustained angry speech. Do not ask the user to repeat the same test expecting a fix until actual angry full-face dialogue playback is integrated and reviewed. A static angry face with a pasted mouth or a repeating angry gesture is not an acceptable substitute. No audio-intonation conclusion was made from these image samples.

## Superseding decision: restore historical composition

The user explicitly authorized integrating the earlier expressive speech approach
while retaining the new work. The no-composition restriction above is superseded
by that request. Compatible faces now use the historical rig when a full-frame
clip is absent; full-frame clips still have priority. Curiosity preserves the
historical gaze animation and is explicitly flagged as lacking lip articulation.
See `2026-11-26-restore-expression-speech.md` and the new controlled audit under
`tmp/speech-audit-restored-2026-11-26`.
