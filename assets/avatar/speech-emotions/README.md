# Current continuity correction (2026-11-26)

The angry selection now uses 89 consecutive source frames (30..118), played
once. No modulo wrap and no forced jump to the rest pose on each audio pause.
After one passage it blends into ordinary speech. Segment changes own a local
clip clock, so a later angry phrase starts at the beginning of its own passage.
Mixed multi-line literal requests scope emotion to the exact matched answer
substring; greetings and farewells remain neutral. Ambiguous matches abstain.

The native passage includes softer/smiling mouth shapes; continuity takes
priority over extracting a tiny repetitive angry loop. This is a bounded facial
reaction rather than indefinitely sustained anger. Original background retained.
The bank now has 1276 frames and a 160-color shared palette (11,526,089 bytes).
Unused inverse keyframe payloads are omitted only from tracks that run forward;
reverse-native tracks retain them and keyframe seek bounds remain unchanged.

Previous trial notes below remain as history, superseded by this correction.

---

# Current supplied clip trial (2026-11-26)

Two reproducible full-face selections are now bundled: `angry.npz` (17 frames)
and `social-smile.npz` (41 frames). Their original sources, source hashes and
frame selections are in `supplied-selections.json`. Rebuild with
`python tools/avatar/prepare_supplied_emotions.py` using the authoring environment
with PyAV, Pillow and NumPy. Originals remain intact.

These are a working trial using available footage, not approved perfect acting.
Anger uses the firm passage before the stronger smiling section; occasional
wide mouth shapes remain, and the short loop can repeat visibly on long replies.
The social clip skips the closed-mouth lead-in, accompanies audio for 1.65 seconds
and blends back into normal speech. The desktop uses frame zero for closures
when the existing audio plan indicates a closed mouth. The ESP32 uses the same
selected sources on its local animation clock. Neither is phoneme synchronization.
No new synthetic images, facial patches or external voice calls are involved.

The firmware export uses 176 shared colors and 1204 frames, preserving the first
1146 frame IDs. Asset SHA256 is included in the assembly source so Arduino's
build cache cannot silently reuse the old embedded bank. Reset to the previous
firmware using `build/social-smile-output` if this trial is not preferred.

---

Historical notes below predate this supplied-clip trial.

# Full-face emotional speech clips

Current desktop focus (2026-11-26): neutral conversation first. Automatic
contextual emotions are paused in the production director. Explicit tools and
the contextual audit remain available for later work. Neutral speech now uses
whole native frames on the audio clock, with reviewed mouth closures during
silences and forward motion instead of reverse playback. This is activity
synchronization, not phoneme recognition; Isa's voice weights are not reused.

Status: **no approved emotional speech footage is bundled yet**. The existing
`tramo-04-hablar` bank is neutral. Gesture footage in tramos 02/03 is not dialogue.
Adding this loader alone does not make that footage emotional.

Optional files: `angry.npz`, `sad.npz`, `happy.npz`, `curious.npz`,
`suspicious.npz`, `proud.npz`, `shy.npz`, `playful.npz`, `bored.npz`.
Restart Aubar after adding or replacing a clip.

Each archive contains exactly `frames` (RGB565 `uint16`, shape N x 320 x 172,
2–480 frames) and `fps` (scalar 6–60). Match the existing portrait framing,
silhouette, background color and palette convention. Use complete moving faces,
natural blinks, jaw and cheek motion, a centered head, and a seamless forward loop.
Do not supply a held pose or a mouth patch over a still image. Export with
`numpy.savez_compressed(path, frames=frames, fps=numpy.array(24.0))`.

Full-frame clips retain priority. Missing/invalid clips now use the restored
historical composition for compatible emotional faces. Curiosity retains its
historical animated gaze without lip articulation. Inspect
`PortraitPlayer.speech_mode`: `clip`, `composite`, `pose`, `neutral`, or `idle`.
`speech_fallback` means an emotional request fell back to neutral speech; a
`pose` is separately reported as missing lip articulation in the audit.
Load errors are available in `PortraitPlayer.speech_clips.errors`.
Playback is not phoneme synchronization.
Speed/gain controls in Kokoro do not provide emotional intonation on their own.

Acting policy: sustained emotion is independent of gaze. Directional gestures
return to the center without losing the emotion. Surprise/confusion become
curiosity; excitement/celebration become mild happiness. Fear/laughter/sleep and
task states do not persist automatically as dialogue. Neutral dialogue clears
previous intent. These choices remain subject to video review by Nahuel.

## Comparing the restored and previous approaches

The user authorized restoring the old composition on 2026-11-26 after reviewing
the historical implementation. It preserves the emotional face as a held pose
with a softly blended moving mouth; it does not animate the whole emotional face.
Full-frame talking footage remains the preferred future replacement.

Use `PortraitPlayer(legacy_speech=False)` to compare the previous neutral-speech
behavior without deleting either implementation. For automated comparisons:

```
.venv/Scripts/python.exe tools/avatar/director/audit_speech.py --ffmpeg <ffmpeg.exe> --out tmp/audit-restored
.venv/Scripts/python.exe tools/avatar/director/audit_speech.py --ffmpeg <ffmpeg.exe> --out tmp/audit-neutral --neutral-speech
```

Both runs use the same 24 controlled prompts, real local Kokoro synthesis,
virtual playback clock and actual director/runtime/portrait renderer. They do
not call Groq or operate microphones, speakers, USB or the existing app window.
